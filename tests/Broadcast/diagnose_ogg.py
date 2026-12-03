#!/usr/bin/env python3
"""Compare listener warnings with an independent FFmpeg-produced Ogg chain."""
import argparse
import json
from pathlib import Path
import subprocess

p=argparse.ArgumentParser();p.add_argument("cache",type=Path);args=p.parse_args()
cache=args.cache.resolve();folder=cache/"ogg-chain-reference";folder.mkdir(exist_ok=True)
ffmpeg=cache/"bin/ffmpeg"
for index,frequency in [(1,440),(2,660)]:
    subprocess.run([str(ffmpeg),"-hide_banner","-loglevel","warning","-y","-f","lavfi","-i",f"sine=frequency={frequency}:sample_rate=44100:duration=6","-ac","2","-c:a","libvorbis","-b:a","128k","-metadata",f"title=Reference {index}","-serial_offset",str(index),str(folder/f"link{index}.ogg")],check=True)
(folder/"chain.ogg").write_bytes((folder/"link1.ogg").read_bytes()+(folder/"link2.ogg").read_bytes())
with (folder/"decode.log").open("wb") as log:
    r=subprocess.run([str(ffmpeg),"-hide_banner","-loglevel","warning","-y","-analyzeduration","1000000","-probesize","65536","-i",str(folder/"chain.ogg"),"-t","12","-vn","-ac","1","-ar","8000","-f","f32le",str(folder/"decoded.pcm")],stderr=log)
text=(folder/"decode.log").read_text()
result=dict(decoder_exit=r.returncode,decoded_seconds=(folder/"decoded.pcm").stat().st_size/32000,nonmonotonic_messages=text.count("non monotonically"),discontinuity_messages=text.count("timestamp discontinuity"),scope="Two independent FFmpeg Vorbis encodes concatenated with unique serial offsets; no Rust engine")
(folder/"result.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result))
raise SystemExit(r.returncode)
