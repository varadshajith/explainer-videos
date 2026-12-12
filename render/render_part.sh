#!/usr/bin/env bash
# Render one part: checks -> voice -> Manim -> FFmpeg merge.
# Usage: render/render_part.sh <part dir> [preview|final]
#   preview = 480p15 (fast, for PR checks)    final = 1440p30
# Env: VOICE=af_heart (Kokoro name) or <piper .onnx>  SPEED=1.2  FAKE_VOICE=1 (silent, timing guessed)
#      OUT=<dir for mp4/srt> (default ./out)
# Output: $OUT/<name>[_preview].mp4 and $OUT/<name>.srt, where <name> is
#         ep01_part02 for episodes/ep01/part02.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PART="$(cd "$1" && pwd)"
MODE="${2:-preview}"
SPEED="${SPEED:-1.2}"
VOICE="${VOICE:-af_heart}"
OUT="${OUT:-$ROOT/out}"
mkdir -p "$OUT"
NAME="$(basename "$(dirname "$PART")")_$(basename "$PART")"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
cd "$ROOT"

echo "== 1/4 static checks"
python -m kit.check "$PART"

echo "== 2/4 voice (speed $SPEED)"
if [ "${FAKE_VOICE:-0}" = "1" ]; then
  python -m kit.voice "$PART" --fake
else
    python -m kit.voice "$PART" --voice "$VOICE" --speed "$SPEED"
fi

echo "== 3/4 animation ($MODE)"
if [ "$MODE" = "final" ]; then Q=(-qp --fps 30); SUF=""; else Q=(-ql); SUF="_preview"; fi
cd "$PART"
rm -rf media
TIMER=(); [ -x /usr/bin/time ] && TIMER=(/usr/bin/time -f "render: %E wall, %M KB peak")
"${TIMER[@]}" manim "${Q[@]}" --progress_bar none --disable_caching scene.py Part
VIDEO="$(find media/videos -name Part.mp4 | head -1)"

echo "== 4/4 merge"
ffmpeg -y -loglevel error -i "$VIDEO" -i narration.wav -c:v copy -c:a aac -b:a 192k -ar 48000 -ac 2 \
  -shortest "$OUT/$NAME$SUF.mp4"
if [ "$MODE" = "final" ]; then
  spec=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate \
    -of csv=p=0 "$OUT/$NAME$SUF.mp4")
  if [ "$spec" != "2560,1440,30/1" ]; then
    echo "Expected 2560×1440 at 30 fps for $NAME, got ${spec:-no video stream}" >&2
    exit 1
  fi
  echo "Verified $NAME: 2560×1440 at 30 fps"
fi
cp subtitles.srt "$OUT/$NAME.srt"
echo "done: $OUT/$NAME$SUF.mp4"
