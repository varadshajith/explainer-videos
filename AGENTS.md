# Rules for coding agents (Codex, Claude, anyone)

This repo turns a written script into a 1440p30 explainer video with
ManimCE 0.22.1 + Kokoro voice (af_heart) + FFmpeg. GitHub Actions does all real renders.
Your job is almost always one thing: **turn one issue into one part.**

## The task: one issue -> one part

An issue titled `ep01 part02: ...` gives you:
- `lines.txt`: the exact narration, one line per beat. **Copy it word for word.**
  Do not reword, merge, split or reorder lines. If a line is impossible to
  animate, say so in the PR; don't change it.
- a "what is on screen" note per line.

Make exactly these files and nothing else:
```
episodes/ep01/part02/lines.txt   # from the issue, unchanged
episodes/ep01/part02/scene.py    # your animation
```
Never edit `kit/`, `render/`, `.github/` or other parts in the same PR.
If the kit is missing something you need, write a small helper inside your
own scene.py and mention it in the PR.

## scene.py shape

```python
import numpy as np
from manim import FadeIn, Create, ...
from kit.icons import server, cylinder, card, link, ...
from kit.look import BLUE, TEAL, YELLOW, SERIF, ...
from kit.scene import EpisodeScene, Meter


class Part(EpisodeScene):
    def b00(self):          # line 1 of lines.txt
        ...
        self.seq([
            (lambda: FadeIn(thing), 0.6),
            (lambda: [Create(a), Create(b)], 0.8),
        ])

    def b01(self):          # line 2
        ...
```
- One class named `Part`, extending `EpisodeScene`. Do not write `construct()`.
- One method per line: `b00` for line 1, `b01` for line 2, ... no gaps, no extras.
- Animate through `self.seq([...])`: each step is `(lambda: animations, seconds)`.
  It squeezes the steps to fit the voice line and waits out the rest, so the
  picture always matches what is being said. Don't call `self.wait()` yourself.
- Keep objects you need later on `self` (e.g. `self.db = ...`).
- Read `examples/part1/scene.py` first for the basics, then
  `episodes/ep01/part02/scene.py` for the dense look (camera, live graphs, queues).

## Kit helpers worth using

- Camera: `self.zoom_to(mob, width=8)` flies into a part of the stage,
  `self.zoom_reset()` flies back. `self.pin(mob)` keeps a label fixed on
  screen while the camera moves. Subtitles and meters are pinned already.
- `kit.icons.text(s, color, size, font)` is a cached `Text`. Use it for any text
  you rebuild often (live numbers): building a Text is slow, copying is fast.
- Live pictures: build a fixed set of shapes once, then move or recolor them
  in place with one updater `def upd(m, dt)`. `always_redraw` + `become()`
  every frame is very slow at 1440p30. Never `FadeIn`/`FadeOut` an
  `always_redraw` object whose number of parts changes: fade its opacity
  with a `ValueTracker` instead.

## Hard rules (CI fails if you break them)

- **No LaTeX**: no `MathTex`, `Tex`, `DecimalNumber`, `Integer`, `Title`,
  `BulletedList`. Use `Text`. For a live number use `ValueTracker` +
  `always_redraw(lambda: Text(...))`, or the kit meters.
- Imports only from `manim`, `numpy`, `kit`, `math`, `random`, `itertools`, `functools`.
- No files: no `open`, no images, no SVGs. Draw everything with shapes.
- Colors and fonts only from `kit.look`. Background stays black.
- Stay inside the safe area: |x| <= 6.9, y <= 3.75, y >= -3.2.
  The strip below y = -3.2 is for subtitles (the kit draws them).
- Texts must not overlap each other.
- The frame checks run after every animation and fail the build with the
  beat number, e.g. `beat b07: texts overlap: 'cache' and 'miss'`.

## Style

- Thin neon lines on black, serif titles, mono for numbers and HTTP.
- Show the idea, don't write it: if the line says "the queue grows", make a
  queue grow. Words on screen are short labels, never sentences.
- Real details beat vague ones: `GET /chats/42`, `200 OK`, `cpu 97%`, `4.0 s`.
- Every beat moves something. No beat is a still picture.
- Reuse one stage across the part (fixed positions at the top of scene.py),
  so the viewer watches one system grow instead of new slides.

## Check before you open the PR

```bash
pip install -r requirements.txt          # needs libcairo2-dev libpango1.0-dev ffmpeg
python -m kit.check episodes/ep01/part02
FAKE_VOICE=1 KIT_STRICT=1 render/render_part.sh episodes/ep01/part02 preview
```
`FAKE_VOICE=1` makes silent audio with guessed timing, so you don't need the
voice model. If you can't install Manim, run at least `kit.check` and say so
in the PR. CI runs the real voice and the strict render on every PR.

## When CI fails

Open the failed `check` run, read the last `KIT CHECK` / Python error lines,
fix scene.py, push again. Same PR, same branch.
