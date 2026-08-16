//! Integrated-loudness measurement (ITU-R BS.1770-4) and the per-track
//! leveling gain derived from it -- the engine's actual "make every track
//! play at the same output level" mechanism.
//!
//! **This is a deliberate fork addition, not part of the historical
//! Liquidsoap chain.** Upstream's "nrj" post-processing
//! (`normalize(target=0., gain_max=0.)` + `compress.exponential(mu=1.0)`)
//! is mathematically a protective attenuator plus an identity curve -- it
//! never leveled track-to-track loudness (see `audio_processing.rs`). The
//! operator-facing expectation of the "normalization" switch, confirmed on
//! a real station, is equal perceived loudness across tracks. The engine
//! can deliver that *exactly* where Liquidsoap could only approximate it
//! with a runtime AGC: every AutoDJ track is fully decoded in memory
//! before playback (see `decode.rs`/`pipeline.rs` prefetch), so we measure
//! the whole track's integrated loudness once and apply a single static
//! gain -- deterministic, pump-free, and artifact-free by construction.
//!
//! The measurement is BS.1770-4 integrated loudness: K-weighting (a
//! high-shelf then a high-pass biquad, coefficients designed at the
//! pipeline sample rate from the ITU filter parameters, same
//! parameterization libebur128 uses), 400ms blocks with 75% overlap, a
//! -70 LUFS absolute gate, then a -10 LU relative gate. Validated against
//! the standard's anchor: a 997 Hz sine at -N dBFS in both channels
//! measures -N LUFS (the -0.691 constant exists precisely to make that
//! round trip exact) -- see the tests.

/// Length of one gating block (BS.1770-4: 400ms).
const BLOCK_SECS: f64 = 0.4;
/// Overlap step: 75% overlap = 100ms hop.
const HOP_SECS: f64 = 0.1;
/// Absolute gating threshold (LUFS).
const ABSOLUTE_GATE_LUFS: f64 = -70.0;
/// Relative gating offset below the ungated mean (LU).
const RELATIVE_GATE_LU: f64 = 10.0;
/// The `-0.691` offset from BS.1770's loudness equation.
const LOUDNESS_OFFSET: f64 = -0.691;

/// Ceiling the leveling gain must never push sample peaks past, in dBFS.
/// -1 dBFS leaves headroom for codec/resampler overshoot downstream.
const LEVELING_PEAK_CEILING_DB: f64 = -1.0;
/// Bounds on the leveling gain itself: a near-silent field recording
/// demanding +40 dB is a mastering problem, not something to "fix" by
/// amplifying noise floor; equally, no sane track needs more than this
/// much attenuation to reach any reasonable target.
const LEVELING_MAX_BOOST_DB: f64 = 12.0;
const LEVELING_MAX_CUT_DB: f64 = -24.0;

/// One direct-form-I biquad with per-channel state.
#[derive(Clone, Copy)]
struct Biquad {
    b0: f64,
    b1: f64,
    b2: f64,
    a1: f64,
    a2: f64,
    x1: f64,
    x2: f64,
    y1: f64,
    y2: f64,
}

impl Biquad {
    fn process(&mut self, x: f64) -> f64 {
        let y = self.b0 * x + self.b1 * self.x1 + self.b2 * self.x2
            - self.a1 * self.y1
            - self.a2 * self.y2;
        self.x2 = self.x1;
        self.x1 = x;
        self.y2 = self.y1;
        self.y1 = y;
        y
    }
}

/// The K-weighting pre-filter: stage 1 models the acoustic effect of the
/// head (high-shelf, ~+4 dB above ~2 kHz), stage 2 is the RLB high-pass
/// (~38 Hz). Coefficients are designed at `sample_rate` from the ITU
/// filter parameters (the published 48 kHz coefficient table is exactly
/// this design evaluated at 48 kHz).
fn k_weighting_stages(sample_rate: u32) -> (Biquad, Biquad) {
    let fs = sample_rate as f64;

    // Stage 1: spherical-head high shelf.
    let f0 = 1681.974450955533;
    let g_db = 3.999843853973347;
    let q = 0.7071752369554196;

    let k = (std::f64::consts::PI * f0 / fs).tan();
    let vh = 10f64.powf(g_db / 20.0);
    let vb = vh.powf(0.4996667741545416);
    let a0 = 1.0 + k / q + k * k;
    let shelf = Biquad {
        b0: (vh + vb * k / q + k * k) / a0,
        b1: 2.0 * (k * k - vh) / a0,
        b2: (vh - vb * k / q + k * k) / a0,
        a1: 2.0 * (k * k - 1.0) / a0,
        a2: (1.0 - k / q + k * k) / a0,
        x1: 0.0,
        x2: 0.0,
        y1: 0.0,
        y2: 0.0,
    };

    // Stage 2: RLB high-pass.
    let f0 = 38.13547087602444;
    let q = 0.5003270373238773;
    let k = (std::f64::consts::PI * f0 / fs).tan();
    let a0 = 1.0 + k / q + k * k;
    let highpass = Biquad {
        // Per the ITU table (and libebur128), the high-pass numerator is
        // NOT normalized by a0 -- at 48 kHz it is exactly {1, -2, 1}.
        b0: 1.0,
        b1: -2.0,
        b2: 1.0,
        a1: 2.0 * (k * k - 1.0) / a0,
        a2: (1.0 - k / q + k * k) / a0,
        x1: 0.0,
        x2: 0.0,
        y1: 0.0,
        y2: 0.0,
    };

    (shelf, highpass)
}

/// BS.1770-4 integrated loudness of interleaved PCM, in LUFS. `None` when
/// the signal is too short for a single 400ms gating block or no block
/// survives the absolute gate (i.e. effective silence) -- callers should
/// treat that as "cannot measure", never as "very quiet".
pub fn integrated_lufs(samples: &[f32], channels: u16, sample_rate: u32) -> Option<f64> {
    let channels = channels as usize;
    if channels == 0 || sample_rate == 0 || samples.len() < channels {
        return None;
    }
    let frames = samples.len() / channels;

    let hop_frames = ((HOP_SECS * sample_rate as f64).round() as usize).max(1);
    let hops_per_block = (BLOCK_SECS / HOP_SECS).round() as usize; // 4
    if frames < hop_frames * hops_per_block {
        return None;
    }

    // One K-weighting filter chain per channel, single pass over the
    // interleaved samples, accumulating per-hop mean-square power summed
    // across channels (BS.1770's z_i are per-channel; with unity channel
    // weights the block power is the plain sum of per-channel means, so
    // the channel sum can be folded into one accumulator).
    let mut stages: Vec<(Biquad, Biquad)> =
        (0..channels).map(|_| k_weighting_stages(sample_rate)).collect();

    let full_hops = frames / hop_frames;
    let mut hop_powers: Vec<f64> = Vec::with_capacity(full_hops);
    let mut acc = 0.0f64;

    for frame_idx in 0..full_hops * hop_frames {
        let base = frame_idx * channels;
        for (ch, stage) in stages.iter_mut().enumerate() {
            let x = samples[base + ch] as f64;
            let z = stage.1.process(stage.0.process(x));
            acc += z * z;
        }
        if (frame_idx + 1) % hop_frames == 0 {
            hop_powers.push(acc / hop_frames as f64);
            acc = 0.0;
        }
    }

    // 400ms gating blocks = mean of 4 consecutive (equal-length) hops.
    let block_count = hop_powers.len().saturating_sub(hops_per_block - 1);
    if block_count == 0 {
        return None;
    }
    let block_power = |j: usize| -> f64 {
        hop_powers[j..j + hops_per_block].iter().sum::<f64>() / hops_per_block as f64
    };
    let power_to_lufs = |p: f64| -> f64 {
        if p <= 0.0 {
            f64::NEG_INFINITY
        } else {
            LOUDNESS_OFFSET + 10.0 * p.log10()
        }
    };

    // Absolute gate.
    let above_absolute: Vec<f64> = (0..block_count)
        .map(block_power)
        .filter(|&p| power_to_lufs(p) > ABSOLUTE_GATE_LUFS)
        .collect();
    if above_absolute.is_empty() {
        return None;
    }

    // Relative gate: -10 LU below the mean power of the absolutely-gated
    // set, then the integrated result is the mean power of what survives.
    let mean_power = above_absolute.iter().sum::<f64>() / above_absolute.len() as f64;
    let relative_gate = power_to_lufs(mean_power) - RELATIVE_GATE_LU;
    let survivors: Vec<f64> = above_absolute
        .into_iter()
        .filter(|&p| power_to_lufs(p) > relative_gate)
        .collect();
    if survivors.is_empty() {
        return None;
    }
    let integrated = survivors.iter().sum::<f64>() / survivors.len() as f64;
    Some(power_to_lufs(integrated))
}

/// The static gain (dB) that levels `samples` to `target_lufs`, or `None`
/// when the track can't be measured (see `integrated_lufs`) and should be
/// left untouched. The gain is bounded to
/// [`LEVELING_MAX_CUT_DB`, `LEVELING_MAX_BOOST_DB`] and then capped so no
/// sample peak lands above `LEVELING_PEAK_CEILING_DB` -- leveling must
/// never introduce clipping the source didn't have.
pub fn leveling_gain_db(
    samples: &[f32],
    channels: u16,
    sample_rate: u32,
    target_lufs: f64,
) -> Option<f64> {
    let lufs = integrated_lufs(samples, channels, sample_rate)?;
    let mut gain = (target_lufs - lufs).clamp(LEVELING_MAX_CUT_DB, LEVELING_MAX_BOOST_DB);

    let peak = samples.iter().fold(0.0f32, |acc, s| acc.max(s.abs())) as f64;
    if peak > 0.0 {
        let peak_db = 20.0 * peak.log10();
        let headroom = LEVELING_PEAK_CEILING_DB - peak_db;
        if gain > headroom {
            gain = headroom.max(0.0);
        }
    }

    Some(gain)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Interleaved stereo 997 Hz sine at `amp_dbfs` peak amplitude in both
    /// channels -- the BS.1770 anchor stimulus.
    fn stereo_sine_997(amp_dbfs: f64, secs: f64, sample_rate: u32) -> Vec<f32> {
        let amp = 10f64.powf(amp_dbfs / 20.0);
        let frames = (secs * sample_rate as f64) as usize;
        let mut v = Vec::with_capacity(frames * 2);
        for n in 0..frames {
            let s = (amp
                * (2.0 * std::f64::consts::PI * 997.0 * n as f64 / sample_rate as f64).sin())
                as f32;
            v.push(s);
            v.push(s);
        }
        v
    }

    #[test]
    fn anchor_sine_at_minus_23_dbfs_measures_minus_23_lufs() {
        // BS.1770's calibration identity: a 997 Hz sine at -23 dBFS in
        // both channels reads -23.0 LUFS (the -0.691 offset makes the
        // K-filter's +0.69 dB gain at 997 Hz cancel exactly). This pins
        // the filter design at the pipeline's 44.1 kHz, not just the
        // standard's published 48 kHz table.
        let samples = stereo_sine_997(-23.0, 5.0, 44_100);
        let lufs = integrated_lufs(&samples, 2, 44_100).expect("measurable");
        assert!(
            (lufs - (-23.0)).abs() < 0.15,
            "expected ~-23 LUFS, got {lufs}"
        );
    }

    #[test]
    fn measurement_is_linear_in_level() {
        let samples = stereo_sine_997(-33.0, 5.0, 44_100);
        let lufs = integrated_lufs(&samples, 2, 44_100).expect("measurable");
        assert!(
            (lufs - (-33.0)).abs() < 0.15,
            "expected ~-33 LUFS, got {lufs}"
        );
    }

    #[test]
    fn also_calibrated_at_48k() {
        let samples = stereo_sine_997(-23.0, 5.0, 48_000);
        let lufs = integrated_lufs(&samples, 2, 48_000).expect("measurable");
        assert!(
            (lufs - (-23.0)).abs() < 0.15,
            "expected ~-23 LUFS at 48k, got {lufs}"
        );
    }

    #[test]
    fn silence_is_unmeasurable_not_negative_infinity() {
        let samples = vec![0.0f32; 44_100 * 2 * 5];
        assert_eq!(integrated_lufs(&samples, 2, 44_100), None);
    }

    #[test]
    fn too_short_for_one_block_is_unmeasurable() {
        // 300ms < one 400ms gating block.
        let samples = stereo_sine_997(-23.0, 0.3, 44_100);
        assert_eq!(integrated_lufs(&samples, 2, 44_100), None);
    }

    #[test]
    fn gating_ignores_long_silent_stretches() {
        // 5s of -23 dBFS sine followed by 5s of silence: the absolute
        // gate must drop the silent blocks, so the integrated result
        // stays ~-23, not ~-26 (which averaging silence in would give).
        let mut samples = stereo_sine_997(-23.0, 5.0, 44_100);
        samples.extend(std::iter::repeat(0.0f32).take(44_100 * 2 * 5));
        let lufs = integrated_lufs(&samples, 2, 44_100).expect("measurable");
        assert!(
            (lufs - (-23.0)).abs() < 0.4,
            "expected gated ~-23 LUFS, got {lufs}"
        );
    }

    #[test]
    fn leveling_gain_boosts_quiet_material_toward_target() {
        let samples = stereo_sine_997(-23.0, 5.0, 44_100);
        let gain = leveling_gain_db(&samples, 2, 44_100, -14.0).expect("measurable");
        assert!(
            (gain - 9.0).abs() < 0.3,
            "expected ~+9 dB toward -14 LUFS, got {gain}"
        );
    }

    #[test]
    fn leveling_gain_attenuates_hot_material_toward_target() {
        let samples = stereo_sine_997(-8.0, 5.0, 44_100);
        let gain = leveling_gain_db(&samples, 2, 44_100, -14.0).expect("measurable");
        assert!(
            (gain - (-6.0)).abs() < 0.3,
            "expected ~-6 dB toward -14 LUFS, got {gain}"
        );
    }

    #[test]
    fn leveling_gain_caps_boost_at_the_peak_ceiling() {
        // A quiet bed with one near-full-scale transient: loudness says
        // "boost a lot", the peak says "you have no headroom". The clip
        // guard must win.
        let mut samples = stereo_sine_997(-30.0, 5.0, 44_100);
        samples[1000] = 0.99;
        samples[1001] = 0.99;
        let gain = leveling_gain_db(&samples, 2, 44_100, -14.0).expect("measurable");
        // Headroom above a 0.99 peak to -1 dBFS is ~-0.9 dB -> capped to 0
        // (never forced negative purely by the ceiling).
        assert!(
            (0.0..=0.1).contains(&gain),
            "expected clip guard to cap the boost at ~0 dB, got {gain}"
        );
    }

    #[test]
    fn leveling_gain_is_bounded() {
        // Extremely quiet but measurable material must clamp at the boost
        // bound, not chase the target arbitrarily.
        let samples = stereo_sine_997(-55.0, 5.0, 44_100);
        let gain = leveling_gain_db(&samples, 2, 44_100, -14.0).expect("measurable");
        assert!(
            (gain - LEVELING_MAX_BOOST_DB).abs() < 1e-9,
            "expected clamp at +{LEVELING_MAX_BOOST_DB} dB, got {gain}"
        );
    }
}
