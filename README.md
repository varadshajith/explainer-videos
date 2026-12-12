# explainer-videos

Explainer videos (system design, noob to advanced), made from code.

```
issue (script) -> Codex PR (scene.py) -> check: 480p preview -> merge -> 1440p30 render -> GitHub Release
```

- `kit/` shared look, icons, timing, subtitles, voice, checks, join
- `examples/part1/` the reference part (look + pacing)
- `episodes/epNN/partNN/` one folder per part: `lines.txt` + `scene.py`
- `render/render_part.sh` render one part locally or in CI
- `docs/WRITING.md` how to write a script with depth
- `AGENTS.md` rules for the coding agent

## Where the videos go

- PR preview (480p): the PR's `check` run -> Summary -> Artifacts.
- Final (2560×1440 at 30 fps): see the part MP4s on the episode’s GitHub Release.
  The release workflow verifies each new MP4 before upload. It publishes
  `ep01_full.mp4` and `ep01_full.srt` once all parts share a resolution and
  frame rate. Older parts may need to be re-rendered before joining.
- Re-render one part: Actions -> render -> Run workflow -> `episodes/ep01/part02`.

## Run locally

```bash
sudo apt install libcairo2-dev libpango1.0-dev pkg-config ffmpeg
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
VOICE=~/.exocortex/models/piper/en_GB-cori-medium.onnx render/render_part.sh examples/part1 preview
```
Voice: Piper `en_GB-cori-medium`, speed 1.15 (`SPEED=1.2` to change).
