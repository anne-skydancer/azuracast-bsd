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
//! The measurement is BS.1770-4 gated integrated loudness via the
//! `ebur128` crate (the pure-Rust libebur128 port already in this tree --
//! `crossfade.rs` uses its short-term mode for `cross.smart`'s dB
//! comparisons; this is the same meter in integrated mode). Validated
//! against the standard's anchor: a 997 Hz sine at -N dBFS in both
//! channels measures -N LUFS -- see the tests.

use ebur128::{EbuR128, Mode};

/// Ceiling the leveling gain must never push sample peaks past, in dBFS.
/// -1 dBFS leaves headroom for codec/resampler overshoot downstream.
const LEVELING_PEAK_CEILING_DB: f64 = -1.0;
/// Bounds on the leveling gain itself: a near-silent field recording
/// demanding +40 dB is a mastering problem, not something to "fix" by
/// amplifying noise floor; equally, no sane track needs more than this
/// much attenuation to reach any reasonable target.
const LEVELING_MAX_BOOST_DB: f64 = 12.0;
const LEVELING_MAX_CUT_DB: f64 = -24.0;

/// BS.1770-4 gated integrated loudness of interleaved PCM, in LUFS, via
/// the `ebur128` crate (`Mode::I`). `None` when the signal can't be
/// measured -- shorter than one 400ms gating block, or nothing survives
/// the absolute gate (effective silence). Callers should treat `None` as
/// "cannot measure", never as "very quiet".
pub fn integrated_lufs(samples: &[f32], channels: u16, sample_rate: u32) -> Option<f64> {
    if channels == 0 || sample_rate == 0 || samples.len() < channels as usize {
        return None;
    }
    let mut meter = EbuR128::new(channels as u32, sample_rate, Mode::I).ok()?;
    meter.add_frames_f32(samples).ok()?;
    match meter.loudness_global() {
        // Unmeasurable input comes back as -inf, not an Err.
        Ok(lufs) if lufs.is_finite() => Some(lufs),
        _ => None,
    }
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
