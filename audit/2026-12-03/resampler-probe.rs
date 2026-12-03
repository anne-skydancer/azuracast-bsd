// Audit probe against the actual engine wrapper, compiled with the locked
// dependencies already built by `cargo build --locked`.
#[path = "../../engine/src/decode.rs"]
mod decode;

fn main() {
    for chunk_frames in [512usize, 1024, 2048] {
        let mut resampler = decode::StreamResampler::new(48000, 44100, 2).unwrap();
        let mut output_frames = 0;
        // All three cases supply exactly 49,152 input frames.
        for _ in 0..(49152 / chunk_frames) {
            let out = resampler.process(vec![vec![0.1; chunk_frames]; 2]).unwrap();
            output_frames += out[0].len();
        }
        println!("input_frames=49152 chunk_frames={chunk_frames} output_frames={output_frames}");
    }
}
