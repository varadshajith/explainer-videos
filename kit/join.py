"""Join the finished parts of one episode into one video + one subtitle file.

Usage: python -m kit.join <episode dir> <dir with part mp4/srt files>
Needs every part of the episode (episodes/ep01/part01, part02, ...) to have
<dir>/ep01_part01.mp4 and .srt. Writes <dir>/ep01_full.mp4 and ep01_full.srt.
Exit 2 (not an error) when some parts are missing or use different video formats.
When resolution and frame rate match, FFmpeg's concat step copies the streams.
"""
import re
import subprocess
import sys
from pathlib import Path

TIME = re.compile(r"(\d\d):(\d\d):(\d\d),(\d\d\d)")


def secs(m):
    h, mi, s, ms = map(int, m.groups())
    return h * 3600 + mi * 60 + s + ms / 1000


def fmt(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def duration(mp4):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(mp4)], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def video_format(mp4):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height,r_frame_rate",
                        "-of", "csv=p=0", str(mp4)],
                       capture_output=True, text=True, check=True)
    width, height, fps = r.stdout.strip().split(",")
    return f"{width}×{height} at {fps} fps"


def main(ep_dir, out_dir):
    ep = ep_dir.name
    parts = sorted(p.name for p in ep_dir.iterdir() if p.is_dir() and re.fullmatch(r"part\d\d", p.name))
    if not parts:
        print(f"{ep}: no parts")
        return 2
    vids = [out_dir / f"{ep}_{p}.mp4" for p in parts]
    missing = [v.name for v in vids if not v.exists()]
    if missing:
        print(f"{ep}: waiting for {missing}")
        return 2
    formats = {v.name: video_format(v) for v in vids}
    if len(set(formats.values())) != 1:
        print(f"{ep}: skipping join until part resolutions and frame rates match")
        for name, spec in formats.items():
            print(f"  {name}: {spec}")
        return 2
    lst = out_dir / f"{ep}_list.txt"
    lst.write_text("".join(f"file '{v.resolve()}'\n" for v in vids))
    full = out_dir / f"{ep}_full.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(full)], check=True)
    blocks, offset, n = [], 0.0, 0
    for p, v in zip(parts, vids):
        srt = out_dir / f"{ep}_{p}.srt"
        if srt.exists():
            for block in srt.read_text().strip().split("\n\n"):
                lines = block.splitlines()
                if len(lines) < 3:
                    continue
                times = TIME.findall(lines[1])
                if len(times) != 2:
                    continue
                a, b = (secs(TIME.match(":".join(t[:3]) + "," + t[3])) + offset for t in times)
                n += 1
                blocks.append(f"{n}\n{fmt(a)} --> {fmt(b)}\n" + "\n".join(lines[2:]) + "\n")
        offset += duration(v)
    (out_dir / f"{ep}_full.srt").write_text("\n".join(blocks))
    print(f"{ep}: joined {len(parts)} parts, {offset / 60:.1f} min -> {full}")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2])))
