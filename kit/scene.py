"""EpisodeScene: the base class every part's scene extends.

What it does for you:
- Reads the voice timing (durations.json, subs.json) that kit/voice.py wrote
  next to lines.txt, and gives each line of lines.txt one beat.
- Calls b00(), b01(), ... in order. Beat i must fit inside line i's audio;
  self.seq() squeezes your animations to fit and waits out the rest.
- Draws subtitles at the bottom (keep that strip empty).
- Optional meter row (users / requests / wait ...) and CPU bars.
- Camera: it is a MovingCameraScene. Zoom/pan with self.zoom_to(...) or
  self.camera.frame.animate...; subtitles, meters and anything passed to
  self.pin() stay fixed on screen while the camera moves.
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
    MoveAlongPath, MovingCameraScene, Rectangle, RoundedRectangle, Succession, Text, VGroup, VMobject,
    ValueTracker, always_redraw, config, interpolate_color, linear, smooth,
)

from kit.icons import label, mono, text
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


class EpisodeScene(MovingCameraScene):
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

    # ---------------- camera ----------------
    def k(self):
        """Current zoom factor: 1 at the normal view, 0.5 when zoomed in 2x."""
        return self.camera.frame.width / config.frame_width

    def screen(self, x, y):
        """World point that shows at screen position (x, y) right now."""
        return self.camera.frame.get_center() + self.k() * np.array([x, y, 0])

    def pin(self, mob):
        """Keep mob fixed on screen (same place, same size) while the camera moves.
        Call it with the camera where mob should be seen from."""
        f = self.camera.frame
        mob._pin_off = (mob.get_center() - f.get_center()) / f.width
        mob._pin_w = f.width
        mob._pin_k = 1.0

        def follow(m):
            k = f.width / m._pin_w
            if abs(k - m._pin_k) > 1e-9:
                m.scale(k / m._pin_k)
                m._pin_k = k
            m.move_to(f.get_center() + m._pin_off * f.width)
        mob.add_updater(follow)
        return mob

    def zoom_to(self, target, width=None, scale=None):
        """Camera animation: center on target (point or mobject), and either set
        the visible width or scale the view (0.5 = zoom in 2x). Use inside seq."""
        a = self.camera.frame.animate.move_to(target)
        if width is not None:
            a = a.set(width=width)
        elif scale is not None:
            a = a.scale(scale)
        return a

    def zoom_reset(self):
        return self.camera.frame.animate.move_to(np.array([0, 0, 0])).set(width=config.frame_width)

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
            return VGroup(bg, t.move_to(bg))

        def update(m, dt):  # dt makes it time-based, so waits keep rendering frames
            now = self.renderer.time
            text = next((s[2] for s in self.subs if s[0] <= now < s[1]), "")
            k = self.k()
            key = (text, round(k, 4), tuple(np.round(self.camera.frame.get_center(), 4)))
            if key != self.sub_text:
                self.sub_text = key
                m.become(make(text).scale(k).move_to(self.screen(0, SUB_Y)))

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
        self.pin(frames)

        def color():
            if color_by is None:
                return INK
            ms = self.meter[color_by].get_value()
            if ms < 300:
                return GREEN
            if ms < 1500:
                return interpolate_color(ManimColor(GREEN), ManimColor(ORANGE), round((ms - 300) / 1200, 1))
            return interpolate_color(ManimColor(ORANGE), ManimColor(RED), round(min(1, (ms - 1500) / 2000), 1))

        def drawer(i, m):
            def draw():
                v = self.meter[m.key].get_value()
                if m.fmt == "ms":
                    s = f"{v:.0f} ms" if v < 1000 else f"{v / 1000:.1f} s"
                elif m.fmt == "pct":
                    s = f"{v:.0f}%"
                else:
                    s = f"{int(round(v)):,}"
                return text(s, color(), 24, MONO, BOLD).scale(
                    self.k()).move_to(panels[i].get_center() + DOWN * 0.1 * self.k())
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
    @staticmethod
    def _redrawn(mob):
        """True for always_redraw-style mobjects: their parts are rebuilt every frame,
        so a part's identity (which Text it is) can't be trusted, only its points."""
        return any(getattr(u, "__name__", "") not in ("follow", "update") for u in mob.get_updaters())

    def _ordered_leaves(self):
        """Visible leaf shapes in draw order (later = on top), skipping subtitles."""
        skip = set(self.sub_holder.get_family())
        self._redrawn_parts = set()
        for top in self.mobjects:
            for m in top.get_family():
                if self._redrawn(m):
                    self._redrawn_parts.update(id(x) for x in m.get_family())
        out, seen = [], set()
        for top in self.mobjects:
            for m in top.get_family():
                if id(m) in seen or m in skip or not isinstance(m, VMobject):
                    continue
                seen.add(id(m))
                out.append(m)
        return out

    def _box(self, m):
        """Bounding box in screen units (as if the camera were at the normal view)."""
        c, k = self.camera.frame.get_center(), self.k()
        lo = (m.get_critical_point(DOWN + LEFT) - c) / k
        hi = (m.get_critical_point(UP + RIGHT) - c) / k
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

        hw, hh = config.frame_width / 2, config.frame_height / 2
        zoomed = self.k() < 0.99

        def outside(box):
            # wholly outside the visible frame = deliberately off camera, not a mistake
            return box[2] < -hw or box[0] > hw or box[3] < -hh or box[1] > hh

        texts = []
        for i, m in enumerate(items):
            if isinstance(m, Text):
                if not m.text.strip() or max(m.get_fill_opacity(), m.get_stroke_opacity()) < 0.3:
                    continue
                box = self._box(m)
                if outside(box):
                    continue
                if not hidden(i, box) and id(m) not in self._redrawn_parts:
                    texts.append((m, box))
            elif m.submobjects or len(m.points) == 0 or self._is_backdrop(m) or m is self.camera.frame:
                continue
            elif zoomed and not getattr(m, "_pin_w", None):
                continue  # zoomed in: shapes running past the edge are normal; texts still checked
            elif max(m.get_stroke_opacity(), m.get_fill_opacity()) < 0.05:
                continue
            elif any(m in t.get_family() for t, _ in texts):
                continue
            x0, y0, x1, y1 = self._box(m)
            if outside((x0, y0, x1, y1)):
                continue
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
