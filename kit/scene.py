"""EpisodeScene: the base class every part's scene extends.

What it does for you:
- Reads the voice timing (durations.json, subs.json) that kit/voice.py wrote
  next to lines.txt, and gives each line of lines.txt one beat.
- Calls b00(), b01(), ... in order. Beat i must fit inside line i's audio;
  self.seq() squeezes your animations to fit and waits out the rest.
- Draws subtitles at the bottom (keep that strip empty).
- Optional meter row (users / requests / wait ...) and CPU bars.
- Guardrails: after every animation it checks that nothing visible is off
  screen and that no two texts overlap. Problems are printed; with
  KIT_STRICT=1 (CI) the render fails, naming the beat.
"""
import inspect
import json
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from manim import (
    BOLD, DOWN, LEFT, RIGHT, UP, AnimationGroup, Dot, Line, ManimColor,
    MoveAlongPath, Rectangle, RoundedRectangle, Scene, Succession, Text, VGroup, VMobject,
    ValueTracker, always_redraw, interpolate_color, linear, smooth,
)

from kit.icons import label, mono
from kit.look import (
    BG, DIM, GREEN, GREY, INK, MONO, ORANGE, PANEL, RED, SAFE_BOTTOM, SAFE_TOP,
    SAFE_X, SUB_Y,
)

STRICT = os.environ.get("KIT_STRICT") == "1"
FPS_STEP = 1 / 30


@dataclass
class Meter:
    key: str            # used in meters_to(key=value)
    label: str          # shown above the number
    start: float
    fmt: str = "int"    # "int" -> 2,500   "ms" -> 40 ms / 4.0 s   "pct" -> 90%


class EpisodeScene(Scene):
    # ---------------- setup ----------------
    def part_dir(self):
        return Path(inspect.getfile(type(self))).resolve().parent

    def load_timing(self):
        d = self.part_dir()
        rows = [x for x in (d / "lines.txt").read_text().splitlines() if x.strip()]
        try:
            self.durs = json.loads((d / "durations.json").read_text())
            self.subs = json.loads((d / "subs.json").read_text())
        except FileNotFoundError:
            raise SystemExit("no durations.json: run kit/voice.py on this part first")
        if len(self.durs) != len(rows):
            raise SystemExit(f"durations.json has {len(self.durs)} lines, lines.txt has {len(rows)}: re-run voice")
        self.n_beats = len(rows)
        self.starts = list(np.cumsum([0] + self.durs[:-1]))

    def construct(self):
        self.load_timing()
        missing = [f"b{i:02d}" for i in range(self.n_beats) if not hasattr(self, f"b{i:02d}")]
        extra = [n for n in dir(self) if n.startswith("b") and n[1:].isdigit() and int(n[1:]) >= self.n_beats]
        if missing or extra:
            raise SystemExit(f"beat methods must be b00..b{self.n_beats - 1:02d}; missing {missing}, extra {extra}")
        self.problems = []
        self.add_subtitles()
        for i in range(self.n_beats):
            self.cur_beat = i
            self.t_end = self.starts[i] + self.durs[i]
            getattr(self, f"b{i:02d}")()
            if self.renderer.time < self.t_end - FPS_STEP:
                self.wait(self.t_end - self.renderer.time)
            self.check_frame()
        self.wait(0.6)
        self.report()

    # ---------------- timing ----------------
    def left(self):
        """Seconds left in the current beat."""
        return self.t_end - self.renderer.time

    def seq(self, steps, tail=0.08):
        """steps: list of (make_anims, run_time). make_anims is a lambda returning
        one animation or a list. Run times shrink to fit the beat, never grow."""
        want = sum(rt for _, rt in steps)
        k = min(1.0, max(0.05, (self.left() - tail) / want)) if want else 1.0
        for make, rt in steps:
            anims = make()
            if not isinstance(anims, (list, tuple)):
                anims = [anims]
            self.play(*anims, run_time=max(FPS_STEP, rt * k))
            self.check_frame()
        if self.left() > FPS_STEP:
            self.wait(self.left())

    # ---------------- subtitles ----------------
    def add_subtitles(self):
        self.sub_text = None
        holder = VGroup()

        def make(text):
            if not text:
                return VGroup()
            t = Text(text, font_size=25, color=INK)
            bg = Rectangle(width=t.width + 0.5, height=t.height + 0.24, stroke_width=0,
                           fill_color="#000000", fill_opacity=0.8)
            return VGroup(bg, t.move_to(bg)).move_to(UP * SUB_Y)

        def update(m):
            now = self.renderer.time
            text = next((s[2] for s in self.subs if s[0] <= now < s[1]), "")
            if text != self.sub_text:
                self.sub_text = text
                m.become(make(text))

        holder.add_updater(update)
        self.add(holder)
        self.sub_holder = holder

    def subs_front(self):
        """Call after adding big things so subtitles stay on top."""
        self.remove(self.sub_holder)
        self.add(self.sub_holder)

    # ---------------- meters ----------------
    def build_meters(self, meters, color_by=None, center=None):
        """meters: list of Meter. color_by: key of a "ms" meter that colors all
        numbers green -> orange -> red. Returns (frames, values); FadeIn both."""
        self.meter = {m.key: ValueTracker(m.start) for m in meters}
        frames, panels = VGroup(), []
        for m in meters:
            panel = RoundedRectangle(corner_radius=0.1, width=2.3, height=0.72, stroke_color=DIM,
                                     stroke_width=2, fill_color=PANEL, fill_opacity=1)
            t = label(m.label, GREY, 14).move_to(panel.get_top() + DOWN * 0.15)
            panels.append(panel)
            frames.add(VGroup(panel, t))
        frames.arrange(RIGHT, buff=0.3)
        frames.move_to(center if center is not None else UP * 3.3 + RIGHT * (SAFE_X - frames.width / 2))

        def color():
            if color_by is None:
                return INK
            ms = self.meter[color_by].get_value()
            if ms < 300:
                return GREEN
            if ms < 1500:
                return interpolate_color(ManimColor(GREEN), ManimColor(ORANGE), (ms - 300) / 1200)
            return interpolate_color(ManimColor(ORANGE), ManimColor(RED), min(1, (ms - 1500) / 2000))

        def drawer(i, m):
            def draw():
                v = self.meter[m.key].get_value()
                if m.fmt == "ms":
                    s = f"{v:.0f} ms" if v < 1000 else f"{v / 1000:.1f} s"
                elif m.fmt == "pct":
                    s = f"{v:.0f}%"
                else:
                    s = f"{int(round(v)):,}"
                return Text(s, font_size=24, color=color(), weight=BOLD, font=MONO).move_to(
                    panels[i].get_center() + DOWN * 0.1)
            return draw

        values = VGroup(*[always_redraw(drawer(i, m)) for i, m in enumerate(meters)])
        self.meter_frames, self.meter_values = frames, values
        return frames, values

    def meters_to(self, **values):
        """meters_to(users=2000, wait=4000) -> list of animations."""
        return [self.meter[k].animate.set_value(v) for k, v in values.items()]

    def add_cpu_bar(self, anchor, tracker, text=True, name="cpu"):
        """Live bar under anchor, driven by tracker (0..1). Returns the bar."""
        def draw():
            w = anchor.width
            frame = Rectangle(width=w, height=0.1, stroke_color=DIM, stroke_width=1.5)
            frame.next_to(anchor, DOWN, buff=0.12)
            u = max(0.0, min(1.0, tracker.get_value()))
            col = interpolate_color(ManimColor(GREEN), ManimColor(RED), max(0, (u - 0.5) * 2))
            fill = Rectangle(width=max(0.001, w * u), height=0.1, stroke_width=0, fill_color=col,
                             fill_opacity=1).align_to(frame, LEFT).move_to(frame, coor_mask=np.array([0, 1, 0]))
            if not text:
                return VGroup(frame, fill)
            t = mono(f"{name} {int(u * 100)}%", col, 13).next_to(frame, DOWN, buff=0.06)
            return VGroup(frame, fill, t)
        bar = always_redraw(draw)
        self.add(bar)
        return bar

    # ---------------- motion ----------------
    def travel(self, mob, a, b):
        """Move mob from point a to point b (use with FadeIn(mob))."""
        mob.move_to(a)
        return MoveAlongPath(mob, Line(a, b), rate_func=smooth)

    def stream(self, path_pts, n, color, radius=0.05):
        """Dots flowing along a polyline. Returns (dots, animation); remove dots after."""
        dots = VGroup(*[Dot(path_pts[0], radius=radius, color=color) for _ in range(n)])
        segs = [Line(path_pts[k], path_pts[k + 1]) for k in range(len(path_pts) - 1)]
        moves = [Succession(*[MoveAlongPath(d, s, rate_func=linear) for s in segs]) for d in dots]
        return dots, AnimationGroup(*moves, lag_ratio=0.12)

    # ---------------- guardrails ----------------
    def _ordered_leaves(self):
        """Visible leaf shapes in draw order (later = on top), skipping subtitles."""
        skip = set(self.sub_holder.get_family())
        out, seen = [], set()
        for top in self.mobjects:
            for m in top.get_family():
                if id(m) in seen or m in skip or not isinstance(m, VMobject):
                    continue
                seen.add(id(m))
                out.append(m)
        return out

    @staticmethod
    def _box(m):
        lo, hi = m.get_critical_point(DOWN + LEFT), m.get_critical_point(UP + RIGHT)
        return lo[0], lo[1], hi[0], hi[1]

    @staticmethod
    def _is_backdrop(m):
        """A solid black panel used to hide what is behind it (e.g. a recap card)."""
        return (not m.submobjects and len(m.points) > 0 and m.get_fill_opacity() >= 0.85
                and m.get_stroke_width() == 0 and m.get_fill_color().to_hex().lower() == BG.lower())

    def check_frame(self):
        where = f"beat b{self.cur_beat:02d}"
        items = self._ordered_leaves()
        backdrops = [(i, self._box(m)) for i, m in enumerate(items) if self._is_backdrop(m)]

        def hidden(i, box):
            x0, y0, x1, y1 = box
            return any(j > i and b[0] <= x0 and b[1] <= y0 and b[2] >= x1 and b[3] >= y1
                       for j, b in backdrops)

        texts = []
        for i, m in enumerate(items):
            if isinstance(m, Text):
                if not m.text.strip() or max(m.get_fill_opacity(), m.get_stroke_opacity()) < 0.3:
                    continue
                box = self._box(m)
                if not hidden(i, box):
                    texts.append((m, box))
            elif m.submobjects or len(m.points) == 0 or self._is_backdrop(m):
                continue
            elif max(m.get_stroke_opacity(), m.get_fill_opacity()) < 0.05:
                continue
            elif any(m in t.get_family() for t, _ in texts):
                continue
            x0, y0, x1, y1 = self._box(m)
            if x0 < -SAFE_X - 0.05 or x1 > SAFE_X + 0.05 or y1 > SAFE_TOP + 0.05:
                self._flag(f"{where}: {type(m).__name__} off screen x[{x0:.2f},{x1:.2f}] y[{y0:.2f},{y1:.2f}]")
            elif y0 < SAFE_BOTTOM - 0.05 and not hidden(i, (x0, y0, x1, y1)):
                self._flag(f"{where}: {type(m).__name__} enters the subtitle strip (y < {SAFE_BOTTOM})")
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                (a, (ax0, ay0, ax1, ay1)), (b, (bx0, by0, bx1, by1)) = texts[i], texts[j]
                if a.text == b.text:
                    continue  # copies of one card flying together
                w = min(ax1, bx1) - max(ax0, bx0)
                h = min(ay1, by1) - max(ay0, by0)
                if w <= 0 or h <= 0:
                    continue
                small = min((ax1 - ax0) * (ay1 - ay0), (bx1 - bx0) * (by1 - by0))
                if small > 0 and w * h > 0.25 * small:
                    self._flag(f"{where}: texts overlap: {a.text!r} and {b.text!r}")

    def _flag(self, msg):
        if msg not in self.problems:
            self.problems.append(msg)
            print("KIT CHECK:", msg, flush=True)

    def report(self):
        if not self.problems:
            print("KIT CHECK: frame checks passed", flush=True)
            return
        print(f"KIT CHECK: {len(self.problems)} problem(s)", flush=True)
        if STRICT:
            raise SystemExit("KIT CHECK failed:\n" + "\n".join(self.problems))
