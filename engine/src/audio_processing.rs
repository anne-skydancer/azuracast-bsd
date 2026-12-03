//! Audio post-processing: the engine's replacement for the historical
//! Liquidsoap integration's `writePostProcessingSection` (SPEC.md), which
//! dispatched on `AudioProcessingMethods` to one of three `.liq` chains --
//! `nrj` (built-in `normalize`/`compress.exponential` DSP), `master_me` (a
//! LADSPA mastering plugin), or `stereo_tool` (a piped external binary).
//!
//! **`master_me` has no equivalent here and never will.** It required
//! Liquidsoap's LADSPA plugin host calling into `ladspa.master_me`, a
//! complex multiband mastering chain with ~60 tunable parameters. There is
//! no LADSPA host in this engine, and the algorithm itself is not
//! documented anywhere available to reimplement against -- porting it would
//! mean reverse-engineering a proprietary-grade mastering algorithm from
//! scratch, not writing new code from a spec. This was dropped at the
//! PHP/UI layer (`AudioProcessingMethods::MasterMe`, `MasterMePresets`, and
//! the associated station form fields no longer exist) rather than faked
//! here.
//!
//! `nrj` and `stereo_tool` are implemented below, in [`NrjProcessor`] and
//! [`StereoToolProcessor`] respectively -- see each type's doc for exactly
//! what is and isn't a faithful port of the original.

use std::process::Stdio;

use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::process::{Child, ChildStdin, ChildStdout, Command};

use crate::config::AudioProcessingConfig;
use crate::decode::{PIPELINE_CHANNELS, PIPELINE_SAMPLE_RATE};

/// Dispatches to whichever post-processing method (if any) the station has
/// configured. `Pipeline` holds one of these for its whole lifetime (see
/// `pipeline.rs`) and calls `process()` on every chunk it's about to emit,
/// gated by `AudioProcessingConfig::include_live` at the call site.
pub enum AudioProcessor {
    None,
    Nrj(NrjProcessor),
    StereoTool(StereoToolProcessor),
}

impl AudioProcessor {
    /// Builds the configured processor. Never fails outright: an
    /// unrecognized `method`, a `stereo_tool` config missing its
    /// binary/preset path, or a `stereo_tool` subprocess that fails to
    /// spawn all fall back to `AudioProcessor::None` (logged), rather than
    /// aborting engine startup over a post-processing misconfiguration.
    pub fn from_config(cfg: &AudioProcessingConfig) -> Self {
        match cfg.method.as_str() {
            "nrj" => {
                tracing::info!("audio post-processing: nrj (normalize + compress)");
                AudioProcessor::Nrj(NrjProcessor::new(PIPELINE_SAMPLE_RATE))
            }
            "stereo_tool" => {
                let (binary, preset) = match (&cfg.stereo_tool_binary, &cfg.stereo_tool_preset_path)
                {
                    (Some(b), Some(p)) => (b, p),
                    _ => {
                        tracing::warn!(
                            "audio_processing.method = \"stereo_tool\" but binary/preset path \
                                 missing from config; disabling post-processing"
                        );
                        return AudioProcessor::None;
                    }
                };

                match StereoToolProcessor::spawn(
                    binary,
                    preset,
                    cfg.stereo_tool_license_key.as_deref(),
                ) {
                    Ok(proc) => {
                        tracing::info!("audio post-processing: stereo_tool ({binary})");
                        AudioProcessor::StereoTool(proc)
                    }
                    Err(e) => {
                        tracing::error!(
                            "failed to start stereo_tool subprocess, disabling post-processing: {e}"
                        );
                        AudioProcessor::None
                    }
                }
            }
            "none" => AudioProcessor::None,
            other => {
                tracing::warn!(
                    "unrecognized audio_processing.method \"{other}\"; treating as \"none\""
                );
                AudioProcessor::None
            }
        }
    }

    /// Applies this processor's transform to `samples` (interleaved stereo
    /// `f32`) in place. A no-op for `AudioProcessor::None`. May await
    /// briefly for `StereoTool` (subprocess I/O) -- see that type's doc.
    pub async fn process(&mut self, samples: &mut [f32]) {
        match self {
            AudioProcessor::None => {}
            AudioProcessor::Nrj(p) => p.process(samples),
            AudioProcessor::StereoTool(p) => {
                if tokio::time::timeout(std::time::Duration::from_millis(250), p.process(samples))
                    .await
                    .is_err()
                {
                    tracing::error!("external processor deadline exceeded; bypassing processor");
                    *self = AudioProcessor::None;
                }
            }
        }
    }
}

// --- nrj: normalize + compress ---------------------------------------------
//
// The historical chain (upstream ConfigWriter::writePostProcessingSection,
// verified verbatim against AzuraCast main):
//
//     radio = normalize(target = 0., window = 0.03, gain_min = -16., gain_max = 0., radio)
//     radio = compress.exponential(radio, mu = 1.0)
//
// against Liquidsoap 2.x, whose actual operators (verified against the
// Liquidsoap source, not the docs) are:
//
// - `normalize` (src/libs/audio.liq): a windowed-RMS AGC updated once per
//   output frame. Where `v` is the current linear gain: if `rms >=
//   threshold` (default -40 dB), `v += k * (target/rms - v)` with `k = 1 -
//   exp(-frame_duration / tau)`, `tau` being `up` (default 10s) when the
//   gain needs to rise and `down` (default 0.1s) when it needs to fall;
//   then clamp `v` to `[gain_min, gain_max]`. Below `threshold` the gain is
//   FROZEN (silence is never chased). With the historical parameters
//   (target 0 dBFS RMS, gain clamped to [-16 dB, 0 dB] i.e. attenuate-only)
//   this is a protective attenuator: unity gain for all real-world program
//   material, engaging only when the 30ms RMS climbs above full scale.
//
// - `compress.exponential` (src/core/operators/compress_exp.ml): a
//   MEMORYLESS per-sample waveshaper, `sign(x) * (1 - (1 - |x|)^mu)`. It
//   has no envelope, no state, and no time constant -- `mu` is a
//   dimensionless companding exponent. At the historical chain's `mu =
//   1.0` the curve is exactly the identity function.
//
// The first implementation of this module got `compress.exponential`
// structurally wrong: it modeled it as an envelope follower with `mu`
// misread as a 1-second time constant, applying `1/envelope` gain whenever
// tracked chunk peaks exceeded unity. Crossfade transition mixes (two
// faded sources summed, per crossfade.rs) routinely peak above 1.0, so
// every crossfade tripped it into ducking the whole stream by several dB
// and recovering over seconds -- audible pumping ("normalization is
// broken" on a real station) that the real chain never produces.

/// Target RMS level for the normalizer, in dBFS (`target = 0.`).
const NRJ_TARGET_DB: f64 = 0.0;
/// RMS analysis window (`window = 0.03`).
const NRJ_WINDOW_SECS: f64 = 0.03;
/// Gain range: attenuate-only, never boosts above unity (`gain_min = -16.`
/// / `gain_max = 0.`).
const NRJ_GAIN_MIN_DB: f64 = -16.0;
const NRJ_GAIN_MAX_DB: f64 = 0.0;
/// Liquidsoap `normalize` defaults the historical call did not override:
/// characteristic time for the gain to rise (`up`), to fall (`down`), and
/// the RMS floor below which the gain is frozen entirely (`threshold`).
const NRJ_UP_SECS: f64 = 10.0;
const NRJ_DOWN_SECS: f64 = 0.1;
const NRJ_THRESHOLD_DB: f64 = -40.0;
/// `compress.exponential`'s `mu`: a dimensionless companding exponent (NOT
/// a time constant -- see this section's header comment). The historical
/// chain pins it at 1.0, which makes the curve the identity; the general
/// formula is still implemented (and tested) so the constant stays an
/// honest knob rather than dead configuration.
const NRJ_COMPRESS_MU: f32 = 1.0;

fn db_to_linear(db: f64) -> f64 {
    10f64.powf(db / 20.0)
}

/// Pure: one Liquidsoap-`normalize` gain update covering `dt_secs` of
/// audio. `gain` is the current LINEAR gain `v`; returns the new one.
/// Mirrors audio.liq's `update()` exactly (see the section header
/// comment): freeze below threshold, one-pole step toward `target/rms`
/// with `up`/`down` asymmetry, clamp to the gain range.
fn nrj_gain_update(gain: f64, rms: f64, dt_secs: f64) -> f64 {
    let target = db_to_linear(NRJ_TARGET_DB);
    let threshold = db_to_linear(NRJ_THRESHOLD_DB);
    if rms < threshold {
        return gain;
    }
    let tau = if gain * rms <= target {
        NRJ_UP_SECS
    } else {
        NRJ_DOWN_SECS
    };
    let k = 1.0 - (-dt_secs / tau).exp();
    let next = gain + k * ((target / rms) - gain);
    next.clamp(db_to_linear(NRJ_GAIN_MIN_DB), db_to_linear(NRJ_GAIN_MAX_DB))
}

/// Pure: Liquidsoap's `compress.exponential` transfer curve, `sign(x) *
/// (1 - (1 - |x|)^mu)`, applied per sample with no state. At `mu = 1.0`
/// this is exactly `x`. Samples with `|x| >= 1` pass through unchanged:
/// the OCaml original's `(1 - |x|)^mu` goes NaN there for non-integral
/// `mu` (a flaw it genuinely has), and at the one shipped value `mu =
/// 1.0` passthrough IS the original's behavior -- so this is bit-faithful
/// where it matters and NaN-free everywhere.
fn compress_exponential(x: f32, mu: f32) -> f32 {
    let ax = x.abs();
    if ax >= 1.0 {
        return x;
    }
    let sign = if x < 0.0 { -1.0f32 } else { 1.0f32 };
    sign * (1.0 - (1.0 - ax).powf(mu))
}

/// Faithful port of the historical `normalize(target=0., window=0.03,
/// gain_min=-16., gain_max=0.)` + `compress.exponential(mu=1.0)` chain --
/// see this section's header comment for the verified semantics of both
/// operators. Net audible effect, matching real Liquidsoap: unity
/// passthrough for normal program material, with the normalizer engaging
/// only as a protective attenuator when the 30ms RMS climbs above full
/// scale. It never ducks crossfade transients (the compressor stage is
/// memoryless) and never chases silence (the -40 dB threshold freeze).
///
/// **Known deviations, all analysis-cadence, none audible:**
/// - Liquidsoap updates the AGC gain once per output frame (~40ms);
///   this updates once per pipeline chunk (~100ms) with the same
///   time-constant math (the one-pole step is computed from the actual
///   `dt`, so cadence doesn't change the trajectory), and applies the
///   result as a per-sample linear ramp from the previous chunk's gain
///   (Liquidsoap steps its gain discretely per frame; ramping is strictly
///   smoother, kept from the earlier stepped-fade fix).
/// - Liquidsoap's `window=0.03` feeds `rms.smooth`; this keeps an exact
///   30ms sliding window rather than a smoothed estimator.
/// - `normalize(track_sensitive=true)` (the default) resets its gain to
///   unity at every track boundary; the pipeline deliberately never
///   resets this processor (see `Pipeline::audio_processor`'s doc). The
///   difference is only observable after material hot enough to have
///   engaged the attenuator at all (30ms RMS above 0 dBFS), where the
///   engine releases over ~10s instead of snapping to unity at the next
///   track -- accepted rather than plumbing a per-track reset through
///   the pipeline for a state that is pinned at unity for real content.
pub struct NrjProcessor {
    sample_rate: u32,
    window_frames: usize,
    window: std::collections::VecDeque<f64>,
    window_sum_sq: f64,
    /// The normalizer's current LINEAR gain (`v` in audio.liq's
    /// `normalize`). Clamped to `[lin(NRJ_GAIN_MIN_DB), lin(NRJ_GAIN_MAX_DB)]`.
    gain: f64,
    /// The normalize gain actually applied at the END of the previous
    /// chunk -- the starting point for this chunk's per-sample gain ramp
    /// (see `process`'s doc for why ramping exists).
    applied_gain: f32,
}

impl NrjProcessor {
    pub fn new(sample_rate: u32) -> Self {
        let window_frames = ((NRJ_WINDOW_SECS * sample_rate as f64).round() as usize).max(1);
        Self {
            sample_rate,
            window_frames,
            window: std::collections::VecDeque::with_capacity(window_frames),
            window_sum_sq: 0.0,
            // Liquidsoap's `normalize` initializes `v = 1.` (unity) --
            // with an attenuate-only gain range that's also `gain_max`, so
            // playback opens transparent rather than unexpectedly quiet.
            gain: 1.0,
            applied_gain: 1.0,
        }
    }

    /// Applies normalize+compress to `samples` (interleaved stereo `f32`)
    /// in place. The AGC gain is ANALYZED once per chunk (sliding-window
    /// RMS) but APPLIED as a per-sample linear ramp from the previous
    /// chunk's final gain to this chunk's computed gain: uniform-per-chunk
    /// application produced an audible ~10-steps/second gain staircase
    /// whenever the gain moved -- confirmed live as "fade-in is in steps"
    /// on a real station. The compressor stage is a per-sample memoryless
    /// curve (identity at the shipped `mu = 1.0`) applied after the gain,
    /// matching the historical chain's operator order.
    pub fn process(&mut self, samples: &mut [f32]) {
        if samples.is_empty() {
            return;
        }

        let channels = PIPELINE_CHANNELS as usize;
        let frames = samples.len() / channels;

        for frame in samples.chunks_exact(channels) {
            let mag_sq: f64 =
                frame.iter().map(|s| (*s as f64) * (*s as f64)).sum::<f64>() / channels as f64;
            self.window.push_back(mag_sq);
            self.window_sum_sq += mag_sq;
            if self.window.len() > self.window_frames {
                if let Some(old) = self.window.pop_front() {
                    self.window_sum_sq -= old;
                }
            }
        }

        let rms = if self.window.is_empty() {
            0.0
        } else {
            (self.window_sum_sq / self.window.len() as f64)
                .max(0.0)
                .sqrt()
        };

        let dt_secs = frames as f64 / self.sample_rate as f64;
        self.gain = nrj_gain_update(self.gain, rms, dt_secs);
        let normalize_gain = self.gain as f32;

        // Per-sample ramp from last chunk's final gain to this chunk's
        // target, then the memoryless compress curve -- see this method's
        // doc.
        let start_gain = self.applied_gain;
        let step = (normalize_gain - start_gain) / frames as f32;
        for (f, frame) in samples.chunks_exact_mut(channels).enumerate() {
            let g = start_gain + step * (f + 1) as f32;
            for s in frame.iter_mut() {
                *s = compress_exponential(*s * g, NRJ_COMPRESS_MU);
            }
        }
        self.applied_gain = normalize_gain;
    }
}

// --- stereo_tool: external subprocess pipe ----------------------------------

/// Pipes audio through an operator-installed, separately-licensed
/// `stereo_tool` CLI binary as a persistent subprocess, mirroring the
/// invocation Liquidsoap's own `pipe()` operator used historically:
/// `<binary> --silent - - -s <preset_path> [-k <license_key>]` (`-` `-`
/// meaning "read from stdin, write to stdout"; `--silent` suppresses the
/// tool's own log chatter). The engine does not reimplement Stereo Tool's
/// processing -- only plumbing audio through the operator's own binary.
///
/// **Format assumption, not independently verified.** This pipes raw
/// interleaved stereo `f32` LE PCM at the pipeline's native sample rate --
/// the same format already used for ffmpeg's stdin in `output.rs` -- on the
/// assumption Stereo Tool's CLI accepts/produces the same raw format
/// Liquidsoap fed it internally (the historical `.liq` `pipe()` call passed
/// no explicit format flags to the binary, consistent with a raw-PCM
/// passthrough). Stereo Tool is closed-source; its exact wire format isn't
/// confirmed against real documentation here. If the true format differs,
/// audio will come out corrupted or silent rather than merely unprocessed --
/// **verify against the real binary during jail integration testing** before
/// relying on this in production.
pub struct StereoToolProcessor {
    child: Child,
    stdin: ChildStdin,
    stdout: ChildStdout,
}

impl StereoToolProcessor {
    pub fn spawn(
        binary: &str,
        preset_path: &str,
        license_key: Option<&str>,
    ) -> Result<Self, String> {
        let mut cmd = Command::new(binary);
        cmd.kill_on_drop(true);
        cmd.arg("--silent")
            .arg("-")
            .arg("-")
            .arg("-s")
            .arg(preset_path);

        if let Some(key) = license_key {
            if !key.is_empty() {
                cmd.arg("-k").arg(key);
            }
        }

        cmd.stdin(Stdio::piped());
        cmd.stdout(Stdio::piped());
        cmd.stderr(Stdio::null());

        let mut child = cmd
            .spawn()
            .map_err(|e| format!("failed to spawn '{binary}': {e}"))?;

        let stdin = child
            .stdin
            .take()
            .ok_or_else(|| "spawned stereo_tool process has no stdin handle".to_string())?;
        let stdout = child
            .stdout
            .take()
            .ok_or_else(|| "spawned stereo_tool process has no stdout handle".to_string())?;

        tracing::info!(
            "stereo_tool subprocess started (pid {})",
            child.id().unwrap_or(0)
        );

        Ok(Self {
            child,
            stdin,
            stdout,
        })
    }

    /// Writes `samples` to the subprocess's stdin as raw `f32` LE bytes,
    /// then reads back exactly as many bytes from stdout, overwriting
    /// `samples` in place. Blocks (via `.await`) until the subprocess
    /// produces that much output -- if the tool buffers internally (e.g.
    /// lookahead), this applies natural backpressure to the pipeline rather
    /// than desyncing frame counts. It does **not** time out or fall back:
    /// a hung or crashed subprocess stalls the whole pipeline. Acceptable
    /// for this phase; a watchdog/restart policy is a reasonable follow-up
    /// once this is exercised against the real binary.
    pub async fn process(&mut self, samples: &mut [f32]) {
        if samples.is_empty() {
            return;
        }

        let out_bytes = samples_to_le_bytes(samples);

        if let Err(e) = self.stdin.write_all(&out_bytes).await {
            tracing::error!("stereo_tool: failed writing to subprocess stdin: {e}");
            return;
        }
        if let Err(e) = self.stdin.flush().await {
            tracing::error!("stereo_tool: failed flushing subprocess stdin: {e}");
            return;
        }

        let mut in_bytes = vec![0u8; samples.len() * 4];
        if let Err(e) = self.stdout.read_exact(&mut in_bytes).await {
            tracing::error!(
                "stereo_tool: failed reading from subprocess stdout (process pid {}): {e}",
                self.child.id().unwrap_or(0)
            );
            return;
        }

        le_bytes_into_samples(&in_bytes, samples);
    }
}

/// Pure: interleaved `f32` samples -> raw little-endian bytes (4 bytes per
/// sample). Split out from `StereoToolProcessor::process` so the
/// byte-marshalling itself is unit-testable without spawning anything.
fn samples_to_le_bytes(samples: &[f32]) -> Vec<u8> {
    let mut out = vec![0u8; samples.len() * 4];
    for (i, s) in samples.iter().enumerate() {
        out[i * 4..i * 4 + 4].copy_from_slice(&s.to_le_bytes());
    }
    out
}

/// Pure: raw little-endian bytes (4 bytes per sample) -> overwrites `out`
/// in place with the decoded `f32` samples. `bytes.len()` must equal
/// `out.len() * 4` (the only caller, `process`, guarantees this by
/// construction).
fn le_bytes_into_samples(bytes: &[u8], out: &mut [f32]) {
    for (i, s) in out.iter_mut().enumerate() {
        let chunk: [u8; 4] = bytes[i * 4..i * 4 + 4]
            .try_into()
            .expect("chunk is exactly 4 bytes");
        *s = f32::from_le_bytes(chunk);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    // --- pure gain-math functions -------------------------------------

    #[test]
    fn compress_exponential_is_exactly_identity_at_mu_one() {
        // The shipped chain's `mu = 1.0` makes the curve `sign(x) * (1 -
        // (1 - |x|))` = x. IEEE `pow(x, 1.0)` returns x exactly, so this
        // holds bit-for-bit, in and out of the [-1, 1] range.
        for x in [0.0f32, 0.25, -0.5, 0.999, -0.999, 1.0, -1.0, 1.5, -2.0] {
            assert_eq!(compress_exponential(x, 1.0), x);
        }
    }

    #[test]
    fn compress_exponential_mu_two_matches_the_formula() {
        // f(x) = sign(x) * (1 - (1 - |x|)^2): f(0.5) = 1 - 0.25 = 0.75.
        assert!((compress_exponential(0.5, 2.0) - 0.75).abs() < 1e-6);
        assert!((compress_exponential(-0.5, 2.0) + 0.75).abs() < 1e-6);
        // Preserves the endpoints: f(0) = 0, f(1) = 1.
        assert_eq!(compress_exponential(0.0, 2.0), 0.0);
        assert_eq!(compress_exponential(1.0, 2.0), 1.0);
    }

    #[test]
    fn compress_exponential_out_of_range_samples_pass_through_nan_free() {
        // |x| >= 1 with non-integral mu would NaN through powf's
        // negative base; the guard passes such samples through instead.
        let y = compress_exponential(1.5, 2.5);
        assert_eq!(y, 1.5);
        assert!(!compress_exponential(-1.2, 0.7).is_nan());
    }

    #[test]
    fn nrj_gain_update_is_frozen_below_the_rms_threshold() {
        // Liquidsoap freezes the AGC below threshold (-40 dB RMS) rather
        // than chasing silence: an attenuated gain must stay put through
        // quiet passages, not creep anywhere.
        let attenuated = 0.5;
        let next = nrj_gain_update(attenuated, 0.001, 0.1);
        assert_eq!(next, attenuated);
    }

    #[test]
    fn nrj_gain_update_never_boosts_above_unity() {
        // Quiet-but-audible signal demands a big positive gain toward the
        // 0 dBFS RMS target, but gain_max = 0 dB means "never boost."
        let next = nrj_gain_update(1.0, 0.1, 0.1);
        assert_eq!(next, 1.0);
    }

    #[test]
    fn nrj_gain_update_attenuates_hot_rms_on_the_fast_time_constant() {
        // RMS above full scale engages the protective attenuator via the
        // `down = 0.1s` branch: one 100ms step covers one full time
        // constant, so the gain must move most of the way toward
        // target/rms = 1/1.5, not linger near unity.
        let next = nrj_gain_update(1.0, 1.5, 0.1);
        assert!(next < 0.85, "expected fast attenuation, got {next}");
        assert!(next > db_to_linear(NRJ_GAIN_MIN_DB));
    }

    #[test]
    fn nrj_gain_update_releases_on_the_slow_time_constant() {
        // Recovery (gain rising back toward unity) uses `up = 10s`: a
        // 100ms step is 1% of the time constant, so the gain must rise
        // only slightly.
        let next = nrj_gain_update(0.5, 0.5, 0.1);
        assert!(next > 0.5, "gain should be releasing upward");
        assert!(next < 0.55, "release must be slow (10s tau), got {next}");
    }

    #[test]
    fn nrj_gain_update_clamps_at_gain_min() {
        // Absurdly hot RMS demands more than 16 dB of attenuation; the
        // clamp holds at gain_min.
        let gain_min = db_to_linear(NRJ_GAIN_MIN_DB);
        let next = nrj_gain_update(gain_min, 100.0, 0.1);
        assert!((next - gain_min).abs() < 1e-12);
    }

    // --- NrjProcessor integration-style tests (synthetic PCM, no I/O) --

    /// Constant-amplitude "square" frames: RMS == amplitude, the easiest
    /// way to place the 30ms window RMS exactly.
    fn constant_amplitude_chunk(amplitude: f32, frames: usize) -> Vec<f32> {
        let mut v = Vec::with_capacity(frames * 2);
        for _ in 0..frames {
            v.push(amplitude);
            v.push(-amplitude);
        }
        v
    }

    /// A 440Hz sine at the given peak, both channels identical, phase
    /// continuing from `start_frame` -- RMS == peak / sqrt(2), like real
    /// program material (peaks well above RMS).
    fn sine_chunk(peak: f32, frames: usize, start_frame: usize) -> Vec<f32> {
        let mut v = Vec::with_capacity(frames * 2);
        for n in 0..frames {
            let t = (start_frame + n) as f32 / 44_100.0;
            let s = peak * (2.0 * std::f32::consts::PI * 440.0 * t).sin();
            v.push(s);
            v.push(s);
        }
        v
    }

    #[test]
    fn nrj_processor_leaves_silence_untouched() {
        let mut proc = NrjProcessor::new(44_100);
        let mut chunk = vec![0.0f32; 2048];
        proc.process(&mut chunk);
        assert!(chunk.iter().all(|s| *s == 0.0));
    }

    #[test]
    fn nrj_processor_leaves_a_signal_exactly_at_target_untouched() {
        // A signal exactly at 0dBFS RMS with target=0dB/gain_max=0dB is
        // already at the ceiling with no headroom to give up or reclaim:
        // the AGC's would-be gain is target/rms = 1.0 (no change), and the
        // compress curve at mu=1.0 is the identity. This pins down that
        // "at the ceiling" isn't itself treated as an overshoot.
        let mut proc = NrjProcessor::new(44_100);
        let mut last_peak = 0.0f32;
        for _ in 0..200 {
            let mut chunk = constant_amplitude_chunk(1.0, 512);
            proc.process(&mut chunk);
            last_peak = chunk.iter().fold(0.0f32, |acc, s| acc.max(s.abs()));
        }
        assert!(
            (last_peak - 1.0).abs() < 1e-4,
            "expected a signal already at the target ceiling to be left alone, got peak {last_peak}"
        );
    }

    #[test]
    fn nrj_processor_attenuates_sustained_above_full_scale_rms() {
        // 30ms RMS sustained ABOVE full scale is the one condition the
        // historical normalize(target=0., gain_max=0.) chain actually
        // engages on: the protective attenuator must pull the level back
        // toward 0 dBFS RMS (gain -> 1/1.5) on the fast `down` constant.
        let mut proc = NrjProcessor::new(44_100);
        let mut last_peak = 1.5f32;
        for _ in 0..200 {
            let mut chunk = constant_amplitude_chunk(1.5, 512);
            proc.process(&mut chunk);
            last_peak = chunk.iter().fold(0.0f32, |acc, s| acc.max(s.abs()));
        }
        assert!(
            (last_peak - 1.0).abs() < 0.05,
            "expected over-full-scale RMS pulled back to ~0 dBFS, got peak {last_peak}"
        );
    }

    #[test]
    fn nrj_processor_does_not_duck_after_a_crossfade_style_peak_transient() {
        // THE regression test for the misport this module used to ship: a
        // crossfade transition mix has PEAKS well above 1.0 (two faded
        // sources summed) while its 30ms RMS stays below full scale. The
        // old envelope-follower "compressor" tracked chunk peaks, so such
        // a transient tripped it into ducking the whole stream by several
        // dB and releasing over seconds -- audible pumping at every
        // crossfade. The faithful chain (RMS-driven attenuator + memoryless
        // identity curve) must pass the material after the transient at
        // unity gain.
        let mut proc = NrjProcessor::new(44_100);
        let chunk_frames = 4410; // ~100ms, the pipeline's real cadence
        let mut frame_pos = 0usize;

        // Normal program material...
        for _ in 0..20 {
            let mut chunk = sine_chunk(0.5, chunk_frames, frame_pos);
            frame_pos += chunk_frames;
            proc.process(&mut chunk);
        }
        // ...a ~300ms crossfade-style transient: peaks 1.4, RMS ~0.99...
        for _ in 0..3 {
            let mut chunk = sine_chunk(1.4, chunk_frames, frame_pos);
            frame_pos += chunk_frames;
            proc.process(&mut chunk);
        }
        // ...then normal material again, which must NOT come out ducked.
        let mut after = sine_chunk(0.5, chunk_frames, frame_pos);
        let before = after.clone();
        proc.process(&mut after);

        let max_dev = after
            .iter()
            .zip(before.iter())
            .map(|(a, b)| (a - b).abs())
            .fold(0.0f32, f32::max);
        assert!(
            max_dev < 1e-3,
            "post-transient material was modified (max deviation {max_dev}); \
             the processor is ducking crossfade transients again"
        );
    }

    #[test]
    fn nrj_processor_empty_chunk_is_a_no_op() {
        let mut proc = NrjProcessor::new(44_100);
        let mut chunk: Vec<f32> = vec![];
        proc.process(&mut chunk);
        assert!(chunk.is_empty());
    }

    // --- StereoToolProcessor byte marshalling (pure, no subprocess) ----
    //
    // The subprocess pipe itself (spawn/write/read against a real
    // `stereo_tool` binary) isn't exercised by any test here -- there's no
    // generic identity-pipe binary whose CLI grammar matches the fixed
    // `--silent - - -s <preset>` argument list `spawn` always passes (e.g.
    // `cat` would just error on those flags), so faking that integration
    // with a substitute binary would test the wrong thing. What's
    // unit-testable without spawning anything is the byte marshalling on
    // either side of the pipe, below. The real pipe needs a real binary --
    // see this module's doc for why that has to happen during jail
    // integration testing.

    #[test]
    fn samples_to_le_bytes_round_trips_through_le_bytes_into_samples() {
        let original = vec![0.25f32, -0.5, 0.75, -1.0, 0.0];
        let bytes = samples_to_le_bytes(&original);
        assert_eq!(bytes.len(), original.len() * 4);

        let mut decoded = vec![0.0f32; original.len()];
        le_bytes_into_samples(&bytes, &mut decoded);
        assert_eq!(decoded, original);
    }

    #[test]
    fn samples_to_le_bytes_matches_manual_encoding_for_one_sample() {
        let bytes = samples_to_le_bytes(&[1.0f32]);
        assert_eq!(bytes, 1.0f32.to_le_bytes().to_vec());
    }
}
