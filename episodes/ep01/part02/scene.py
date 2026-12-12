"""Episode 1, Part 2: why the wait explodes near 100% busy.

Story: 500 req/s hits one server -> measure it (4 cores x 77/s = ~300/s) ->
naive straight-line belief -> the real wait curve and its cliff -> why: random
bunches (live queue simulations, perfect vs real arrivals) -> the formula ->
four cores, same cliff -> over 100%: the line grows forever -> retry storm ->
Little's law -> what real systems do (70% rule, backoff + jitter, load
shedding) -> the cost of headroom -> recap -> part 3.

The two lanes in b12-b16 are a real single-worker queue simulation, drawn
from the scene clock, so dots wait, bunch and drain exactly as the math says.
"""
import math
import random

import numpy as np
from manim import (
    DOWN, LEFT, ORIGIN, RIGHT, UP, Arc, Axes, Circle, Create, DashedLine, Dot,
    FadeIn, FadeOut, Flash, GrowFromCenter, Indicate, Line, Polygon, Rectangle,
    Rotate, RoundedRectangle, Text, Transform, VGroup, VMobject, ValueTracker, Write,
    always_redraw, interpolate_color, linear, ManimColor, rate_functions,
)

from kit.icons import badge, card, crowd, cylinder, label, link, mono, phone, server
from kit.look import (
    BLUE, DIM, GREEN, GREY, INK, ORANGE, PANEL, PURPLE, RED, SERIF, TEAL, YELLOW,
)
from kit.scene import EpisodeScene, Meter

# ---------------- numbers (from the script) ----------------
WORK_MS = 13.0                 # average work per request
CORES = 4
PER_CORE = 1000 / WORK_MS      # ~77 per second
CAPACITY = 300                 # ~4 x 77, rounded as in the script
LOAD = 500


def wait_one(u):
    """Wait in line (ms) for one worker: work x busy / (1 - busy)."""
    return WORK_MS * u / (1 - u)


def wait_four(u):
    """Wait in line (ms) for four workers (Erlang C), same busy level."""
    c, a = CORES, CORES * u
    s = sum(a ** k / math.factorial(k) for k in range(c))
    top = a ** c / math.factorial(c) / (1 - u)
    p_wait = top / (s + top)
    return 1000 * p_wait / (c * PER_CORE * (1 - u))


# ---------------- stage ----------------
P_CROWD = np.array([-5.4, -0.2, 0])
P_SRV = np.array([0.0, -0.2, 0])
P_DB = np.array([4.9, -0.2, 0])

# graph placement
G_ORIGIN = np.array([-5.2, -2.45, 0])
G_W, G_H = 8.6, 4.9


def smoothstep(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def polyline_point(pts, s):
    """Point at arc length s along a polyline."""
    for a, b in zip(pts[:-1], pts[1:]):
        seg = np.linalg.norm(b - a)
        if s <= seg:
            return a + (b - a) * (s / seg)
        s -= seg
    return pts[-1]


def polyline_len(pts):
    return sum(np.linalg.norm(b - a) for a, b in zip(pts[:-1], pts[1:]))


class Lane:
    """One worker with a queue. Customers: (arrival, work, size). Times in seconds."""

    def __init__(self, customers):
        self.c = []
        free = 0.0
        for a, w, size in sorted(customers):
            start = max(a, free)
            free = start + w
            self.c.append((a, start, free, size))

    def busy(self, t):
        return any(s <= t < e for _, s, e, _ in self.c)

    def waiting(self, t):
        return sum(1 for a, s, _, _ in self.c if a <= t < s)


class Part(EpisodeScene):
    # ================= helpers =================
    def clock_run(self, *anims, tail=0.1):
        """Play anims over the rest of the beat (used when the scene clock drives motion)."""
        rt = max(1 / 30, self.left() - tail)
        if anims:
            self.play(*anims, run_time=rt, rate_func=linear)
        else:
            self.wait(rt)

    def flow(self, pts, n, color, speed=2.2, radius=0.045, seed=0):
        """Dots streaming along a polyline forever, driven by the scene clock."""
        pts = [np.array(p, dtype=float) for p in pts]
        total = polyline_len(pts)
        rng = random.Random(seed)
        offsets = [(i + rng.uniform(-0.3, 0.3)) * total / n for i in range(n)]

        def draw():
            t = self.renderer.time
            g = VGroup()
            for off in offsets:
                s = (speed * t + off) % total
                fade = min(1.0, s / 0.4, (total - s) / 0.4)
                g.add(Dot(polyline_point(pts, s), radius=radius, color=color).set_opacity(fade))
            return g
        return always_redraw(draw)

    def live(self, fn):
        """always_redraw with its own fade tracker (FadeIn/FadeOut break on
        mobjects that rebuild every frame). Show with appear(), hide with vanish()."""
        a = ValueTracker(0)

        def draw():
            g = fn()
            k = a.get_value()
            if k < 0.999:
                for m in g.get_family():
                    if isinstance(m, VMobject):
                        m.set_stroke(opacity=m.get_stroke_opacity() * k, family=False)
                        m.set_fill(opacity=m.get_fill_opacity() * k, family=False)
            return g
        m = always_redraw(draw)
        m.alpha = a
        return m

    def appear(self, m):
        if m not in self.mobjects:
            self.add(m)
        return m.alpha.animate.set_value(1)

    def vanish(self, m):
        return m.alpha.animate.set_value(0)

    def drop(self, *ms):
        """Remove faded live mobjects so they stop redrawing."""
        for m in ms:
            m.clear_updaters()
            self.remove(m)

    def title_card(self, title, sub):
        t = Text(title, font=SERIF, font_size=44, color=INK)
        s = VGroup(Text("Episode 1 · Part 2", font=SERIF, font_size=28, color=YELLOW),
                   Text("·  " + sub, font=SERIF, font_size=28, color=GREY)).arrange(RIGHT, buff=0.2)
        return VGroup(t, s).arrange(DOWN, buff=0.35)

    # ---------- the wait graph (fixed shapes, updated in place from trackers) ----------
    def graph(self, ymax, umax, show_points=(), naive=None, four=None, cliff=None, zone=None,
              origin=G_ORIGIN, w=G_W, h=G_H, small=False):
        fs = 13 if small else 17

        def make_axes(ym):
            ax = Axes(x_range=[0, 1, 0.25], y_range=[0, ym, ym / 4], x_length=w, y_length=h,
                      tips=False, axis_config={"stroke_color": DIM, "stroke_width": 2,
                                               "include_ticks": True, "tick_size": 0.05})
            ax.move_to(origin + np.array([w / 2, h / 2, 0]))
            g = VGroup(ax)
            for u, txt in ((0, "0%"), (0.25, "25%"), (0.5, "50%"), (0.75, "75%"), (1, "100%")):
                g.add(mono(txt, GREY, fs - 2).next_to(ax.c2p(u, 0), DOWN, buff=0.12))
            for k in range(1, 5):
                v = ym * k / 4
                t = f"{v:.0f} ms" if v < 1000 else f"{v / 1000:.1f} s"
                g.add(mono(t, GREY, fs - 3).next_to(ax.c2p(0, v), LEFT, buff=0.1))
            g.add(label("busy", GREY, fs).next_to(ax.c2p(1, 0), RIGHT, buff=0.55))
            g.add(label("wait in line", GREY, fs).next_to(ax.c2p(0, ym), UP, buff=0.12))
            return ax, g

        ax0, axes_g = make_axes(ymax.get_value())
        zone_p = Polygon(ORIGIN, RIGHT, UP, stroke_width=0, fill_color=GREEN, fill_opacity=0)
        zone_t = label("stay here", GREEN, fs).set_opacity(0)
        cliff_p = Polygon(ORIGIN, RIGHT, UP, stroke_width=0, fill_color=RED, fill_opacity=0)
        cliff_t = Text("the cliff", font=SERIF, font_size=fs + 5, color=RED).set_opacity(0)
        naive_l = DashedLine(ORIGIN, RIGHT, stroke_color=GREY, stroke_width=3, dash_length=0.12).set_opacity(0)
        curve = VMobject().set_stroke(YELLOW, 4)
        curve4 = VMobject().set_stroke(TEAL, 4)
        t4 = label("4 cores", TEAL, fs).set_opacity(0)
        pdots = VGroup(*[Dot(radius=0.07, color=INK).set_opacity(0) for _ in show_points])
        plabels = VGroup(*[mono(txt, INK, fs).set_opacity(0) for _, txt in show_points])
        g = VGroup(axes_g, zone_p, zone_t, cliff_p, cliff_t, naive_l, curve, curve4, t4, pdots, plabels)
        g.alpha = ValueTracker(0)
        st = {"ym": round(ymax.get_value(), 1), "ax": ax0}

        def path(fn, top, ax, ym):
            xs = np.linspace(0, min(top, 0.995), 200)
            return [ax.c2p(x, fn(x)) for x in xs if fn(x) <= ym * 1.02]

        def update(m, dt):
            al = g.alpha.get_value()
            ym = ymax.get_value()
            if round(ym, 1) != st["ym"]:
                st["ym"] = round(ym, 1)
                st["ax"], new = make_axes(ym)
                axes_g.become(new)
            ax = st["ax"]
            axes_g.set_opacity(al)
            z = zone.get_value() if zone is not None else 0
            zone_p.become(Polygon(ax.c2p(0, 0), ax.c2p(0.7, 0), ax.c2p(0.7, ym), ax.c2p(0, ym), stroke_width=0,
                                  fill_color=GREEN, fill_opacity=0.12 * z * al))
            zone_t.move_to(ax.c2p(0.35, ym * 0.9)).set_opacity(z * al)
            c = cliff.get_value() if cliff is not None else 0
            cliff_p.become(Polygon(ax.c2p(0.9, 0), ax.c2p(1, 0), ax.c2p(1, ym), ax.c2p(0.9, ym), stroke_width=0,
                                   fill_color=RED, fill_opacity=0.22 * c * al))
            cliff_t.next_to(ax.c2p(0.9, ym * 0.6), LEFT, buff=0.15).set_opacity(c * al)
            n = naive.get_value() if naive is not None else 0
            naive_l.become(DashedLine(ax.c2p(0, 0), ax.c2p(1, min(ym, 60)), stroke_color=GREY, stroke_width=3,
                                      dash_length=0.12)).set_opacity(n * al)
            um = umax.get_value()
            pts = path(wait_one, um, ax, ym) if um > 0.01 else []
            if len(pts) > 1:
                curve.set_points_as_corners(pts).set_stroke(YELLOW, 4, opacity=al)
            else:
                curve.set_stroke(opacity=0)
            f4 = four.get_value() if four is not None else 0
            pts4 = path(wait_four, f4, ax, ym) if f4 > 0.01 else []
            if len(pts4) > 1:
                curve4.set_points_as_corners(pts4).set_stroke(TEAL, 4, opacity=al)
                t4.next_to(pts4[-1], LEFT, buff=0.25).shift(DOWN * 0.3).set_opacity(al)
            else:
                curve4.set_stroke(opacity=0)
                t4.set_opacity(0)
            for (u, _), d, lb in zip(show_points, pdots, plabels):
                on = um >= u - 1e-6 and wait_one(u) <= ym * 1.02
                txt_on = on and (ym < 400 or wait_one(u) > ym * 0.12)
                if on:
                    p = ax.c2p(u, wait_one(u))
                    d.move_to(p)
                    lb.next_to(p, LEFT, buff=0.15)
                d.set_opacity(al if on else 0)
                lb.set_opacity(al if txt_on else 0)
        g.add_updater(update)
        return g

    # ---------- queue lanes (b12-b16) ----------
    def lane_view(self, lane, y, t0, title, color, x0=-6.4, door=1.2, work_x=2.2, x1=6.6,
                  travel=1.1, spacing=0.34):
        """One simulated lane at height y; scene time t0 = simulation time 0.
        Fixed set of shapes moved by one updater (much faster than rebuilding)."""
        static = VGroup(
            Line([x0, y - 0.45, 0], [x1, y - 0.45, 0], stroke_color=DIM, stroke_width=1.5),
            label(title, GREY, 18).move_to([x0 + 1.3, y + 0.62, 0]),
        )
        box = RoundedRectangle(corner_radius=0.12, width=1.0, height=0.8, stroke_width=3, stroke_color=DIM,
                               fill_color=PANEL, fill_opacity=1).move_to([work_x, y, 0])
        tag = mono("worker", GREY, 13).next_to(box, UP, buff=0.08)
        idle = mono("idle", GREY, 15).move_to(box)
        ring = Arc(radius=0.3, start_angle=np.pi / 2, angle=-0.01, stroke_color=GREEN,
                   stroke_width=4).move_arc_center_to([work_x, y, 0])
        dots = VGroup(*[Dot([x0, y, 0], radius=0.085 * c[3], color=color) for c in lane.c])
        count = mono("line: 0", INK, 17).move_to([x0 + 4.2, y + 0.62, 0])
        g = VGroup(box, tag, idle, ring, dots, count)
        g.alpha = ValueTracker(0)
        state = {"n": -1, "busy": None}

        def rank_at(i, tt):
            r = 0.0
            for j in range(i):
                aj, sj, _, _ = lane.c[j]
                if aj <= tt:
                    r += (1 - smoothstep((tt - sj) / 0.2)) if tt >= sj else 1.0
            return r

        def update(m, dt):
            t = self.renderer.time - t0
            al = g.alpha.get_value()
            busy = lane.busy(t)
            if busy != state["busy"]:
                state["busy"] = busy
                box.set_stroke(GREEN if busy else DIM)
                tag.set_color(GREEN if busy else GREY)
            box.set_stroke(opacity=al)
            box.set_fill(opacity=al)
            tag.set_opacity(al)
            idle.set_opacity(al if (not busy and t > 0.3) else 0)
            ring_on = 0
            for i, (a, s0, e, size) in enumerate(lane.c):
                d = dots[i]
                if t < a - travel or t > e + 1.4:
                    d.set_opacity(0)
                    continue
                op = 1.0
                if t < a:
                    target = door - spacing * rank_at(i, a)
                    x = x0 + (target - x0) * smoothstep((t - (a - travel)) / travel)
                    col = color
                elif t < s0:
                    x, col = door - spacing * rank_at(i, t), color
                elif t < e:
                    x = door + (work_x - door) * smoothstep((t - s0) / 0.15)
                    col = GREEN
                    ring_on = (t - s0) / (e - s0)
                else:
                    k = (t - e) / 1.4
                    x, col, op = work_x + (x1 - work_x) * k, GREY, max(0.0, 1 - k)
                d.move_to([x, y, 0]).set_color(col).set_opacity(op * al)
            ring.become(Arc(radius=0.3, start_angle=np.pi / 2, angle=-2 * np.pi * max(0.01, ring_on),
                            stroke_color=GREEN, stroke_width=4).move_arc_center_to([work_x, y, 0]))
            ring.set_stroke(opacity=al if ring_on else 0)
            n = lane.waiting(t)
            if n != state["n"]:
                state["n"] = n
                count.become(mono(f"line: {n}", ORANGE if n >= 3 else INK, 17).move_to([x0 + 4.2, y + 0.62, 0]))
            count.set_opacity(al)
        g.add_updater(update)
        return static, g

    # ================= cold open =================
    def b00(self):
        self.crowd = crowd(P_CROWD, n=120, radius=1.05, seed=5, color=GREY)
        self.srv = server("server").move_to(P_SRV)
        self.db = cylinder("database", TEAL).move_to(P_DB)
        self.e_in = link(self.crowd.get_right() + RIGHT * 0.1, self.srv[0].get_left() + LEFT * 0.1)
        self.e_db = link(self.srv[0].get_right() + RIGHT * 0.1, self.db[1].get_left() + LEFT * 0.05)
        self.mframes, self.mvalues = self.build_meters([
            Meter("users", "users", 10),
            Meter("rps", "requests / sec", 2.5),
            Meter("wait", "wait", 15, "ms"),
        ], color_by="wait")
        poll = VGroup(*[mono("anything new?", YELLOW, 13) for _ in range(3)])
        for k, p in enumerate(poll):
            p.move_to(P_CROWD + np.array([0.2 + 0.5 * k, 1.45 - 0.3 * k, 0]))
        self.stage = VGroup(self.e_in, self.e_db, self.crowd, self.srv, self.db)
        self.seq([
            (lambda: FadeIn(self.stage, lag_ratio=0.1), 1.0),
            (lambda: [FadeIn(self.mframes, shift=DOWN * 0.2), FadeIn(self.mvalues)], 0.5),
            (lambda: FadeIn(poll, lag_ratio=0.3, shift=UP * 0.15), 0.8),
            (lambda: self.meters_to(users=2000, rps=500, wait=20) + [FadeOut(poll, shift=UP * 0.2)], 2.0),
        ])
        self.add(self.mvalues)

    def b01(self):
        a = self.crowd.get_right() + RIGHT * 0.1
        b = self.srv[0].get_left() + LEFT * 0.1
        self.stream_in = self.flow([a, b], 14, YELLOW, speed=2.4, seed=1)
        self.add(self.stream_in)
        q = VGroup(mono("capacity:", GREY, 18), Text("?", font=SERIF, font_size=36, color=YELLOW)
                   ).arrange(RIGHT, buff=0.15).next_to(self.srv, UP, buff=0.3)
        self.cap_q = q
        self.subs_front()
        self.seq([
            (lambda: Indicate(self.mframes[1], color=YELLOW, scale_factor=1.08), 0.8),
            (lambda: FadeIn(q, shift=DOWN * 0.15), 0.5),
            (lambda: Indicate(q[1], color=ORANGE, scale_factor=1.3), 0.8),
        ])

    def b02(self):
        title = self.title_card("Why the wait explodes near 100%", "how much can one server take?")
        title.move_to(UP * 0.3)
        backdrop = Rectangle(width=16, height=9, stroke_width=0, fill_color="#000000", fill_opacity=0.92)
        self.corner = Text("Part 2 · why the wait explodes", font=SERIF, font_size=20, color=GREY)
        self.corner.to_corner(UP + LEFT, buff=0.35)
        self.pin(self.corner)
        self.seq([
            (lambda: [FadeIn(backdrop), FadeIn(title[0], shift=UP * 0.2)], 0.8),
            (lambda: FadeIn(title[1], shift=UP * 0.15), 0.6),
            (lambda: Indicate(title[0], color=YELLOW, scale_factor=1.03), 0.8),
        ])
        self.title_g = VGroup(backdrop, title)

    # ================= measure the server =================
    def b03(self):
        self.remove(self.stream_in)
        inner = RoundedRectangle(corner_radius=0.15, width=4.6, height=3.0, stroke_color=BLUE,
                                 stroke_width=2.5, fill_color=PANEL, fill_opacity=1).move_to(P_SRV)
        rows = VGroup()
        for k in range(CORES):
            slot = RoundedRectangle(corner_radius=0.06, width=3.0, height=0.48, stroke_color=DIM,
                                    stroke_width=2, fill_color="#0a0e12", fill_opacity=1)
            b = badge(k + 1, BLUE).scale(0.9)
            rows.add(VGroup(b, slot).arrange(RIGHT, buff=0.15))
        rows.arrange(DOWN, buff=0.16).move_to(inner).shift(DOWN * 0.15)
        head = label("4 cores = 4 workers", BLUE, 16).next_to(rows, UP, buff=0.14)
        self.inner = VGroup(inner, head, rows)
        self.slots = [r[1] for r in rows]
        self.seq([
            (lambda: [FadeOut(self.title_g), FadeOut(self.cap_q), FadeOut(self.crowd), FadeOut(self.db),
                      FadeOut(self.e_in), FadeOut(self.e_db)], 0.5),
            (lambda: self.zoom_to(P_SRV + DOWN * 0.1 + RIGHT * 0.5, width=8.6), 1.2),
            (lambda: [FadeOut(self.srv), GrowFromCenter(inner)], 0.6),
            (lambda: [FadeIn(head), FadeIn(rows, lag_ratio=0.25, shift=RIGHT * 0.1)], 1.0),
        ])
        self.add(self.corner)

    def fill_slot(self, k, color=YELLOW, txt="13 ms"):
        slot = self.slots[k]
        bar = Rectangle(width=0.01, height=slot.height - 0.14, stroke_width=0, fill_color=color,
                        fill_opacity=0.85).align_to(slot, LEFT).shift(RIGHT * 0.07)
        bar.move_to(slot, coor_mask=np.array([0, 1, 0]))
        full = bar.copy().stretch_to_fit_width(slot.width - 0.14).align_to(slot, LEFT).shift(RIGHT * 0.07)
        t = mono(txt, "#0b0f13", 12).move_to(slot)
        return bar, full, t

    def b04(self):
        req = card("GET /messages", YELLOW, 12).move_to(self.slots[0].get_left() + LEFT * 1.4)
        bar, full, t = self.fill_slot(0)
        steps = [
            (lambda: FadeIn(req, shift=RIGHT * 0.3), 0.4),
            (lambda: [req.animate.scale(0.6).move_to(self.slots[0].get_left() + RIGHT * 0.25)], 0.5),
            (lambda: [FadeOut(req), Transform(bar, full, rate_func=linear)], 1.4),
            (lambda: FadeIn(t), 0.3),
        ]
        others = []
        for k in range(1, 4):
            ob, of, ot = self.fill_slot(k)
            others.append((ob, of, ot))
        steps.append((lambda: [Transform(ob, of, rate_func=linear) for ob, of, _ in others] +
                      [FadeIn(ot) for _, _, ot in others], 1.2))
        self.seq(steps)
        self.bars = VGroup(bar, t, *[VGroup(ob, ot) for ob, _, ot in others])

    def b05(self):
        rates = VGroup(*[mono("77 / s", GREEN, 14).next_to(s, RIGHT, buff=0.15) for s in self.slots])
        top, bot = self.slots[0].get_right() + RIGHT * 1.05, self.slots[-1].get_right() + RIGHT * 1.05
        bracket = VGroup(Line(top + UP * 0.2, top + UP * 0.2 + RIGHT * 0.15),
                         Line(top + UP * 0.2 + RIGHT * 0.15, bot + DOWN * 0.2 + RIGHT * 0.15),
                         Line(bot + DOWN * 0.2 + RIGHT * 0.15, bot + DOWN * 0.2)).set_stroke(YELLOW, 2.5)
        total = VGroup(mono("≈ 300", YELLOW, 20), mono("requests / s", YELLOW, 12)
                       ).arrange(DOWN, buff=0.05).next_to(bracket, RIGHT, buff=0.12)
        cap = VGroup(mono("capacity", GREY, 15), mono("≈ 300 / s", YELLOW, 20)).arrange(DOWN, buff=0.05)
        cap.next_to(P_SRV + UP * 0.75, UP, buff=0.2)
        self.seq([
            (lambda: FadeIn(rates, lag_ratio=0.2), 0.9),
            (lambda: [Create(bracket), FadeIn(total, shift=LEFT * 0.1)], 0.8),
            (lambda: Indicate(total[0], color=YELLOW, scale_factor=1.15), 0.5),
            (lambda: [FadeOut(VGroup(rates, bracket, total, self.bars, self.inner)), FadeIn(self.srv),
                      self.zoom_reset()], 1.1),
            (lambda: [FadeIn(self.crowd), FadeIn(self.db), FadeIn(self.e_in), FadeIn(self.e_db)], 0.5),
            (lambda: FadeIn(cap, shift=DOWN * 0.1), 0.4),
        ])
        self.cap = cap

    # ================= the curve =================
    def b06(self):
        self.ymax = ValueTracker(160)
        self.umax = ValueTracker(0)
        self.naive = ValueTracker(0)
        self.cliff = ValueTracker(0)
        self.four = ValueTracker(0)
        self.zone = ValueTracker(0)
        pts = ((0.5, "13 ms"), (0.8, "52 ms"), (0.9, "117 ms"), (0.95, "0.25 s"), (0.99, "1.3 s"))
        self.g = self.graph(self.ymax, self.umax, show_points=pts, naive=self.naive, cliff=self.cliff,
                            four=self.four, zone=self.zone)
        expect = label("what people expect", GREY, 17).move_to(G_ORIGIN + np.array([6.6, 2.15, 0]))
        notes = VGroup(mono("100 req/s → 33% busy", GREY, 16), mono("300 req/s → 100% busy", GREY, 16),
                       mono("…a bit slow?", GREY, 16)).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        notes.move_to(np.array([5.0, 0.3, 0]))
        self.expect, self.notes = expect, notes
        self.seq([
            (lambda: [FadeOut(self.stage), FadeOut(self.cap), FadeOut(self.mframes), FadeOut(self.mvalues)], 0.6),
            (lambda: self.appear(self.g), 0.6),
            (lambda: self.naive.animate.set_value(1), 0.9),
            (lambda: [FadeIn(expect), FadeIn(notes[0])], 0.6),
            (lambda: FadeIn(notes[1]), 0.6),
            (lambda: FadeIn(notes[2]), 0.6),
        ])
        self.remove(self.mvalues)

    def b07(self):
        x = VGroup(Line(UP + LEFT, DOWN + RIGHT), Line(UP + RIGHT, DOWN + LEFT)).scale(0.4).set_stroke(RED, 8)
        x.move_to(G_ORIGIN + np.array([G_W * 0.5, 1.1, 0]))
        self.seq([
            (lambda: Create(x), 0.4),
            (lambda: [self.naive.animate.set_value(0), FadeOut(self.expect), FadeOut(x), FadeOut(self.notes)], 0.8),
        ])

    def b08(self):
        self.seq([(lambda: self.umax.animate.set_value(0.5), 2.2)])

    def b09(self):
        self.seq([
            (lambda: self.umax.animate.set_value(0.8), 1.4),
            (lambda: self.umax.animate.set_value(0.9), 1.4),
        ])

    def b10(self):
        self.seq([
            (lambda: self.ymax.animate.set_value(1400), 1.4),
            (lambda: self.umax.animate.set_value(0.95), 0.9),
            (lambda: self.umax.animate(rate_func=rate_functions.ease_in_quad).set_value(0.99), 1.2),
        ])

    def b11(self):
        self.seq([
            (lambda: self.cliff.animate.set_value(1), 0.9),
            (lambda: Flash(G_ORIGIN + np.array([G_W * 0.99, G_H * 0.9, 0]), color=RED, flash_radius=0.5), 0.6),
        ])

    # ================= why: random bunches =================
    def build_lanes(self):
        """Two simulated lanes for b12-b16, on one shared clock."""
        t0 = self.starts[12]
        work = 0.42                       # one request = 0.42 s of video time
        u = 0.9
        gap = work / u                    # perfect spacing for 90% busy
        end = self.starts[17] - t0 + 2
        perfect = [(0.6 + k * gap, work, 1.0) for k in range(int(end / gap) + 2)]
        # real life: random arrivals, 90% busy, then 97% from b15 on, plus one "family" in b16
        # real life: people arrive in bunches (3-6 at once), then nobody for a while.
        # Same average as the top lane (90% busy), then 97% from b15 on.
        rng = random.Random(4)
        t15 = self.starts[15] - t0
        t16 = self.starts[16] - t0
        real, t = [], self.starts[13] - t0 + 0.3
        while t < end:
            size = rng.randint(3, 6)
            for _ in range(size):
                real.append((t + rng.uniform(0, 0.25), work, 1.0))
            busy = 0.9 if t < t15 else 0.97
            t += size * work / busy * rng.uniform(0.6, 1.4)
        real = [c for c in real if not (t16 + 0.1 < c[0] < t16 + 0.6)]
        real.append((t16 + 0.35, work * 6, 1.9))
        return t0, Lane(perfect), Lane(real)

    def b12(self):
        t0, perfect, real = self.build_lanes()
        self.top_s, self.top_l = self.lane_view(perfect, 1.25, t0, "perfect timing", BLUE)
        self.bot_s, self.bot_l = self.lane_view(real, -1.5, t0, "real life", YELLOW)
        busy_t = mono("busy 90%", GREY, 18).move_to([4.6, 1.87, 0])
        self.busy_bot = mono("busy 90%", GREY, 18).move_to([4.6, -0.88, 0])
        no_line = label("no line, ever", BLUE, 18).move_to([-1.2, 0.35, 0])
        self.seq([
            (lambda: self.vanish(self.g), 0.4),
            (lambda: [FadeIn(self.top_s), self.appear(self.top_l), FadeIn(busy_t)], 0.5),
        ])
        self.drop(self.g)
        self.subs_front()
        self.wait(max(1 / 30, self.left() - 1.2))
        self.play(FadeIn(no_line), run_time=0.5)
        self.busy_top, self.no_line = busy_t, no_line

    def b13(self):
        self.seq([
            (lambda: [FadeIn(self.bot_s), self.appear(self.bot_l), FadeIn(self.busy_bot)], 0.6),
        ])
        self.subs_front()

    def b14(self):
        lost = label("idle time is lost", GREY, 18).move_to([4.6, -2.25, 0])
        self.clock_run()
        self.add(lost)
        self.lost = lost

    def b15(self):
        new = mono("busy 97%", ORANGE, 18).move_to(self.busy_bot)
        self.seq([
            (lambda: Transform(self.busy_bot, new), 0.6),
        ])

    def b16(self):
        family = label("one big family", YELLOW, 18).move_to([-1.0, -2.3, 0])
        cashier = label("checkout", GREY, 15).move_to([2.2, -2.15, 0])
        self.seq([
            (lambda: [FadeOut(self.top_s), self.vanish(self.top_l), FadeOut(self.busy_top), FadeOut(self.no_line),
                      FadeOut(self.lost), FadeIn(cashier)], 0.6),
            (lambda: FadeIn(family, shift=UP * 0.1), 0.5),
        ])
        self.family, self.cashier = family, cashier

    # ================= the formula =================
    def b17(self):
        parts = [("wait", INK), ("≈", GREY), ("work", BLUE), ("×", GREY), ("busy", YELLOW),
                 ("÷", GREY), ("(1 − busy)", ORANGE)]
        f = VGroup(*[Text(t, font_size=40, color=c, font=SERIF) for t, c in parts]).arrange(RIGHT, buff=0.25)
        f.move_to(UP * 1.6)
        self.formula = f
        self.seq([
            (lambda: [FadeOut(self.bot_s), self.vanish(self.bot_l), FadeOut(self.busy_bot),
                      FadeOut(self.family), FadeOut(self.cashier)], 0.5),
            (lambda: FadeIn(f[0:2], shift=UP * 0.1), 0.5),
            (lambda: FadeIn(f[2], shift=UP * 0.1), 0.6),
            (lambda: FadeIn(f[3:5], shift=UP * 0.1), 0.6),
            (lambda: FadeIn(f[5:7], shift=UP * 0.1), 0.8),
        ])
        self.drop(self.top_l, self.bot_l)

    def b18(self):
        u = ValueTracker(0.5)
        self.u_live = u

        def live():
            v = u.get_value()
            not_busy = 1 - v
            res = wait_one(v)
            col = interpolate_color(ManimColor(GREEN), ManimColor(RED), min(1, v ** 6))
            row = VGroup(
                mono(f"busy = {v:.2f}", YELLOW, 24),
                mono(f"1 − busy = {not_busy:.2f}", ORANGE, 24),
            ).arrange(RIGHT, buff=0.8).move_to(UP * 0.2)
            out = mono(f"wait ≈ {res:,.0f} ms" if res < 1000 else f"wait ≈ {res / 1000:.1f} s", col, 34)
            out.move_to(DOWN * 0.9)
            bar_w = min(11.0, 11.0 * res / 1300)
            bar = Rectangle(width=max(0.02, bar_w), height=0.3, stroke_width=0, fill_color=col,
                            fill_opacity=0.9).move_to(DOWN * 1.9).align_to(np.array([-5.5, 0, 0]), LEFT)
            shrink = Rectangle(width=max(0.02, 3.0 * not_busy * 2), height=0.18, stroke_width=0,
                               fill_color=ORANGE, fill_opacity=0.9).next_to(self.formula[6], DOWN, buff=0.15)
            return VGroup(row, out, bar, shrink)
        self.live_f = self.live(live)
        self.seq([
            (lambda: self.appear(self.live_f), 0.4),
            (lambda: [u.animate(rate_func=linear).set_value(0.9), Indicate(self.formula[6], color=RED)], 2.2),
            (lambda: u.animate(rate_func=rate_functions.ease_in_quad).set_value(0.99), 2.5),
        ])

    def b19(self):
        self.ymax.set_value(400)
        self.umax.set_value(0)
        self.cliff.set_value(0)
        g2 = self.graph(self.ymax, self.umax, four=self.four, origin=np.array([-4.6, -2.5, 0]),
                        w=8.6, h=4.6)
        one = label("1 worker", YELLOW, 18).move_to(np.array([2.6, 1.9, 0]))
        self.g2 = g2
        self.seq([
            (lambda: [self.vanish(self.live_f), FadeOut(self.formula)], 0.5),
            (lambda: self.drop(self.live_f) or self.appear(g2), 0.4),
            (lambda: [self.umax.animate.set_value(0.99), FadeIn(one)], 1.5),
            (lambda: self.four.animate.set_value(0.99), 1.6),
        ])
        self.one = one

    # ================= over 100% =================
    def b20(self):
        a = np.array([self.crowd.get_right()[0] + 0.1, 0.75, 0])
        b = np.array([self.srv[0].get_left()[0] - 0.25, 0.75, 0])
        arr_in = VGroup(Line(a, b, stroke_color=YELLOW, stroke_width=10),
                        mono("500 / s in", YELLOW, 18))
        arr_in[1].next_to(arr_in[0], UP, buff=0.1)
        out_a = np.array([self.srv[0].get_right()[0] + 0.15, 0.75, 0])
        arr_out = VGroup(Line(out_a, out_a + RIGHT * 2.4, stroke_color=GREEN, stroke_width=6),
                         mono("300 / s out", GREEN, 18))
        arr_out[1].next_to(arr_out[0], UP, buff=0.1)
        self.q_frame = RoundedRectangle(corner_radius=0.1, width=3.1, height=2.0, stroke_color=DIM,
                                        stroke_width=2).move_to(np.array([-2.55, -0.9, 0]))
        q_lab = label("waiting", GREY, 15).next_to(self.q_frame, DOWN, buff=0.08)
        over = mono("> 100% busy", RED, 22).next_to(self.srv, DOWN, buff=0.55).shift(RIGHT * 0.7)
        self.arr_in, self.arr_out, self.q_lab, self.over = arr_in, arr_out, q_lab, over
        self.seq([
            (lambda: [self.vanish(self.g2), FadeOut(self.one)], 0.4),
            (lambda: [FadeIn(self.stage), FadeIn(self.mframes), FadeIn(self.mvalues)], 0.7),
            (lambda: [Create(arr_in[0]), FadeIn(arr_in[1])], 0.6),
            (lambda: [Create(arr_out[0]), FadeIn(arr_out[1])], 0.6),
            (lambda: [Create(self.q_frame), FadeIn(q_lab)], 0.4),
            (lambda: FadeIn(over, scale=1.2), 0.5),
        ])
        self.drop(self.g2)
        self.add(self.mvalues)

    def queue_grid(self, n_tracker):
        """Waiting requests as small squares (1 square = 20 requests), fixed pool."""
        frame = self.q_frame
        cols, size, step = 20, 0.11, 0.145
        x0 = frame.get_left()[0] + 0.12 + size / 2
        y0 = frame.get_bottom()[1] + 0.12 + size / 2
        sq = VGroup(*[Rectangle(width=size, height=size, stroke_width=0, fill_color=ORANGE, fill_opacity=0)
                      .move_to([x0 + (k % cols) * step, y0 + (k // cols) * step, 0]) for k in range(260)])
        count = mono("0 waiting", ORANGE, 20).next_to(frame, UP, buff=0.1)
        g = VGroup(sq, count)
        g.alpha = ValueTracker(1)
        top = frame.get_top()[1] - 0.05
        st = {"n": -1}

        def update(m, dt):
            n = int(n_tracker.get_value())
            if n == st["n"]:
                return
            st["n"] = n
            on = n // 20
            for k, r in enumerate(sq):
                r.set_fill(RED if r.get_y() > top else ORANGE, opacity=0.9 if k < on else 0)
            count.become(mono(f"{n:,} waiting", ORANGE if n < 3000 else RED, 20).next_to(frame, UP, buff=0.1))
        g.add_updater(update)
        return g

    def b21(self):
        self.waiting = ValueTracker(0)
        self.secs = ValueTracker(0)
        self.qgrid = self.queue_grid(self.waiting)
        clock = self.live(lambda: mono(f"t = {self.secs.get_value():.0f} s", INK, 20)
                              .move_to(np.array([-5.4, 2.0, 0])))
        self.clock = clock
        self.qgrid.alpha.set_value(1)
        clock.alpha.set_value(1)
        self.add(self.qgrid, clock)
        self.subs_front()
        rt = self.left() - 0.2
        self.play(self.waiting.animate(rate_func=linear).set_value(600),
                  self.secs.animate(rate_func=linear).set_value(3), run_time=rt)

    def b22(self):
        self.seq([
            (lambda: [self.waiting.animate(rate_func=linear).set_value(2000),
                      self.secs.animate(rate_func=linear).set_value(10)] + self.meters_to(wait=6700), 3.0),
            (lambda: Indicate(self.mframes[2], color=ORANGE, scale_factor=1.06), 0.6),
        ])

    def b23(self):
        self.seq([
            (lambda: [self.waiting.animate(rate_func=linear).set_value(4000),
                      self.secs.animate(rate_func=linear).set_value(20),
                      self.q_frame.animate.set_stroke(RED)] + self.meters_to(wait=13300), 3.2),
            (lambda: Indicate(self.q_frame, color=RED, scale_factor=1.03), 0.6),
        ])

    # ================= retry storm =================
    def b24(self):
        dim = Rectangle(width=16, height=9, stroke_width=0, fill_color="#000000", fill_opacity=0.9)
        q = Text("?", font=SERIF, font_size=110, color=YELLOW)
        p1 = badge("1", GREY).scale(1.4).next_to(q, RIGHT, buff=0.3).shift(UP * 0.6)
        p1_t = label("part 1", GREY, 16).next_to(p1, DOWN, buff=0.1)
        self.dim_g = VGroup(dim, q, p1, p1_t)
        dim.set_fill(opacity=0)
        self.add(dim)
        self.subs_front()
        self.seq([
            (lambda: dim.animate.set_fill(opacity=0.9), 0.4),
            (lambda: [GrowFromCenter(q), FadeIn(p1), FadeIn(p1_t)], 0.6),
        ])

    def b25(self):
        cards = []
        steps = [(lambda: FadeOut(self.dim_g), 0.4)]
        src = self.q_frame.get_left() + RIGHT * 0.3
        for k in range(5):
            c = card("timeout", RED, 12).move_to(src + UP * (0.5 - 0.25 * k))
            cards.append(c)
        back = self.crowd.get_right() + LEFT * 0.2
        steps.append((lambda: [FadeIn(c) for c in cards], 0.3))
        steps.append((lambda: [self.travel(c, c.get_center(), back + UP * (0.5 - 0.25 * k))
                               for k, c in enumerate(cards)], 0.8))
        retry = [card("retry", YELLOW, 12) for _ in cards]
        steps.append((lambda: [FadeOut(c) for c in cards] +
                      [FadeIn(r.move_to(back + UP * (0.5 - 0.25 * k))) for k, r in enumerate(retry)], 0.3))
        steps.append((lambda: [self.travel(r, r.get_center(), self.q_frame.get_left() + RIGHT * 0.4 + UP * (0.4 - 0.2 * k))
                               for k, r in enumerate(retry)] +
                      [self.arr_in[0].animate.set_stroke(width=18), self.arr_in[1].animate.become(
                          mono("500 / s + retries", YELLOW, 18).move_to(self.arr_in[1]))], 0.9))
        steps.append((lambda: [FadeOut(r) for r in retry] + [self.waiting.animate.set_value(4800)], 0.5))
        self.seq(steps)

    def b26(self):
        c = Circle(radius=0.8, stroke_color=RED, stroke_width=3).move_to(np.array([3.2, -2.05, 0]))
        a1 = label("slow", RED, 22).next_to(c, RIGHT, buff=0.2)
        a2 = label("retry", YELLOW, 22).next_to(c, LEFT, buff=0.2)
        heads = VGroup(*[Polygon([0, 0.13, 0], [0.22, 0, 0], [0, -0.13, 0], stroke_width=0, fill_color=RED,
                                 fill_opacity=1) for _ in range(2)])
        heads[0].move_to(c.get_top())
        heads[1].move_to(c.get_bottom())
        heads[1].rotate(np.pi)
        loop = VGroup(c, heads)
        bg = RoundedRectangle(corner_radius=0.2, width=3.9, height=2.1, stroke_width=0, fill_color="#000000",
                              fill_opacity=0.9).move_to(c)
        name = Text("retry storm", font=SERIF, font_size=26, color=RED).next_to(bg, UP, buff=0.05)
        self.storm = VGroup(bg, loop, a1, a2, name)
        self.seq([
            (lambda: [FadeIn(bg), Create(c), FadeIn(heads), FadeIn(a1), FadeIn(a2)], 0.7),
            (lambda: Rotate(loop, angle=-np.pi, about_point=c.get_center(), rate_func=rate_functions.ease_in_quad), 1.2),
            (lambda: [Rotate(loop, angle=-3 * np.pi, about_point=c.get_center(), rate_func=linear), FadeIn(name)], 1.4),
        ])

    # ================= Little's law =================
    def b27(self):
        f = VGroup(Text("in line", font=SERIF, font_size=38, color=ORANGE),
                   Text("=", font=SERIF, font_size=38, color=GREY),
                   Text("arrivals per second", font=SERIF, font_size=38, color=YELLOW),
                   Text("×", font=SERIF, font_size=38, color=GREY),
                   Text("wait", font=SERIF, font_size=38, color=BLUE)).arrange(RIGHT, buff=0.25)
        f.move_to(UP * 1.7)
        name = label("Little's law", GREY, 20).next_to(f, DOWN, buff=0.25)
        everything = VGroup(self.stage, self.arr_in, self.arr_out, self.q_frame, self.q_lab, self.over,
                            self.storm)
        self.little = VGroup(f, name)
        self.seq([
            (lambda: [FadeOut(everything), FadeOut(self.qgrid), self.vanish(self.clock), FadeOut(self.mframes),
                      FadeOut(self.mvalues)], 0.6),
            (lambda: [self.drop(self.clock), FadeIn(f[0], shift=UP * 0.1)][1], 0.5),
            (lambda: FadeIn(f[1:3], shift=UP * 0.1), 0.7),
            (lambda: FadeIn(f[3:5], shift=UP * 0.1), 0.7),
            (lambda: FadeIn(name), 0.4),
        ])
        self.remove(self.mvalues)

    def b28(self):
        ex = VGroup(mono("270 / s", YELLOW, 26), mono("×", GREY, 26), mono("0.117 s", BLUE, 26),
                    mono("≈", GREY, 26), mono("32", ORANGE, 30)).arrange(RIGHT, buff=0.3).move_to(UP * 0.35)
        grid = VGroup(*[RoundedRectangle(corner_radius=0.04, width=0.32, height=0.42, stroke_color=ORANGE,
                                         stroke_width=2, fill_color=PANEL, fill_opacity=1) for _ in range(32)])
        grid.arrange_in_grid(rows=2, cols=16, buff=0.08).move_to(DOWN * 1.4)
        self.ex, self.grid32 = ex, grid
        self.seq([
            (lambda: FadeIn(ex[0:3], lag_ratio=0.3), 1.2),
            (lambda: FadeIn(ex[3:5], shift=LEFT * 0.1), 0.6),
            (lambda: FadeIn(grid, lag_ratio=0.05), 1.6),
        ])

    def b29(self):
        panel = RoundedRectangle(corner_radius=0.12, width=5.6, height=2.6, stroke_color=DIM, stroke_width=2,
                                 fill_color=PANEL, fill_opacity=1).move_to(np.array([3.4, -1.0, 0]))
        title = label("queue length", GREY, 16).move_to(panel.get_corner(UP + LEFT) + np.array([1.0, -0.28, 0]))
        val = mono("32", GREEN, 30).move_to(panel.get_corner(UP + RIGHT) + np.array([-0.6, -0.38, 0]))
        rng = random.Random(3)
        xs = np.linspace(panel.get_left()[0] + 0.3, panel.get_right()[0] - 0.3, 40)
        base = panel.get_bottom()[1] + 0.45
        ys = [base + 0.9 + 0.35 * math.sin(i / 4) + rng.uniform(-0.15, 0.15) for i in range(40)]
        line = VGroup(*[Line([xs[i], ys[i], 0], [xs[i + 1], ys[i + 1], 0]) for i in range(39)]).set_stroke(GREEN, 3)
        dash = VGroup(panel, title, val, line)
        self.dash = dash
        self.seq([
            (lambda: [self.little.animate.scale(0.75).move_to(UP * 2.4), self.ex.animate.scale(0.8).move_to(
                np.array([-3.3, 0.9, 0])), self.grid32.animate.scale(0.6).move_to(np.array([-3.3, -0.9, 0]))], 0.8),
            (lambda: FadeIn(panel), 0.4),
            (lambda: [FadeIn(title), FadeIn(val), Create(line, lag_ratio=1)], 1.6),
            (lambda: Indicate(val, color=GREEN, scale_factor=1.2), 0.6),
        ])

    # ================= what real systems do =================
    def b30(self):
        items = [("stay under 70%", GREEN), ("back off + jitter", BLUE), ("say no fast", ORANGE)]
        rows = VGroup(*[VGroup(badge(k + 1, c).scale(1.2), label(t, c, 22)).arrange(RIGHT, buff=0.2)
                        for k, (t, c) in enumerate(items)]).arrange(DOWN, aligned_edge=LEFT, buff=0.35)
        rows.move_to(np.array([0, 0.2, 0]))
        rows.set_opacity(0.3)
        self.fixes = rows
        self.seq([
            (lambda: [FadeOut(VGroup(self.little, self.ex, self.grid32, self.dash))], 0.5),
            (lambda: FadeIn(rows, lag_ratio=0.2), 0.8),
            (lambda: rows[0].animate.set_opacity(1), 0.4),
            (lambda: Indicate(rows[0], color=GREEN, scale_factor=1.06), 0.6),
        ])

    def b31(self):
        self.ymax.set_value(400)
        self.umax.set_value(0)
        self.zone.set_value(0)
        self.four.set_value(0)
        g3 = self.graph(self.ymax, self.umax, show_points=((0.7, "30 ms"),), zone=self.zone,
                        origin=np.array([-6.0, -2.5, 0]), w=6.6, h=4.0, small=True)
        self.g3 = g3
        self.seq([
            (lambda: [self.appear(g3), self.fixes.animate.scale(0.8).move_to(np.array([4.4, 2.2, 0]))], 0.6),
            (lambda: self.umax.animate.set_value(0.95), 1.5),
            (lambda: self.zone.animate.set_value(1), 0.8),
        ])

    def b32(self):
        x0 = 1.6
        need = Rectangle(width=4.6, height=0.42, stroke_width=0, fill_color=RED, fill_opacity=0.25)
        have = Rectangle(width=4.6 * 300 / 715, height=0.42, stroke_width=0, fill_color=GREEN, fill_opacity=0.9)
        need.move_to(np.array([x0, -0.5, 0]), aligned_edge=LEFT)
        have.move_to(np.array([x0, -1.3, 0]), aligned_edge=LEFT)
        need_t = mono("need ≈ 715 / s", RED, 18).next_to(need, UP, buff=0.08).align_to(need, LEFT)
        have_t = mono("have 300 / s", GREEN, 18).next_to(have, UP, buff=0.08).align_to(have, LEFT)
        calc = mono("500 ÷ 0.7 ≈ 715", GREY, 18).next_to(have, DOWN, buff=0.35).align_to(have, LEFT)
        self.bars2 = VGroup(need, have, need_t, have_t, calc)
        self.seq([
            (lambda: [GrowFromCenter(need), FadeIn(need_t)], 0.6),
            (lambda: FadeIn(calc), 0.6),
            (lambda: [GrowFromCenter(have), FadeIn(have_t)], 0.6),
            (lambda: Indicate(need, color=RED, scale_factor=1.03), 0.6),
        ])

    def b33(self):
        y = -0.4
        axis = Line([-5.8, y, 0], [3.0, y, 0], stroke_color=DIM, stroke_width=2)
        ticks = VGroup()
        for s in range(0, 9):
            x = -5.8 + s * 1.1
            ticks.add(Line([x, y - 0.06, 0], [x, y + 0.06, 0], stroke_color=DIM, stroke_width=2))
            ticks.add(mono(f"{s} s", GREY, 13).move_to([x, y - 0.3, 0]))
        ph = phone("", 0.45).move_to([-6.3, y + 0.9, 0])
        tries, fuzz = VGroup(), VGroup()
        for at, txt in ((0, "send"), (1, "+1 s"), (3, "+2 s"), (7, "+4 s")):
            x = -5.8 + at * 1.1
            col = RED if at < 7 else GREEN
            tries.add(VGroup(card("try" if at else "send", col, 12).move_to([x, y + 0.9, 0]),
                             mono(txt, INK, 13).move_to([x, y + 0.45, 0])))
            if at:
                fuzz.add(Rectangle(width=0.5, height=0.12, stroke_width=0, fill_color=BLUE,
                                   fill_opacity=0.35).move_to([x, y + 0.2, 0]))
        rand = label("+ a little random each time", BLUE, 16).move_to([-1.4, y + 1.6, 0])
        self.back = VGroup(axis, ticks, ph, tries, fuzz, rand)
        self.seq([
            (lambda: [self.vanish(self.g3), FadeOut(self.bars2), self.fixes[0].animate.set_opacity(0.3),
                      self.fixes[1].animate.set_opacity(1)], 0.6),
            (lambda: [self.drop(self.g3), Create(axis), FadeIn(ticks), FadeIn(ph)][1:], 0.6),
            (lambda: FadeIn(tries[0]), 0.3),
            (lambda: FadeIn(tries[1]), 0.5),
            (lambda: FadeIn(tries[2]), 0.5),
            (lambda: FadeIn(tries[3]), 0.5),
            (lambda: [FadeIn(fuzz, lag_ratio=0.2), FadeIn(rand)], 0.7),
        ])

    def histo(self, values, x0, y0, color, title):
        bins = np.zeros(16)
        for v in values:
            bins[min(15, int(v / 0.125))] += 1
        g = VGroup()
        for k, n in enumerate(bins):
            h = 0.06 + 0.11 * n
            g.add(Rectangle(width=0.26, height=h, stroke_width=0, fill_color=color, fill_opacity=0.9)
                  .move_to([x0 + k * 0.3, y0 + h / 2, 0]))
        g.add(Line([x0 - 0.2, y0, 0], [x0 + 16 * 0.3, y0, 0], stroke_color=DIM, stroke_width=2))
        g.add(label(title, color, 17).move_to([x0 + 2.3, y0 - 0.32, 0]))
        return g

    def b34(self):
        rng = random.Random(11)
        no_j = [1.06 + rng.uniform(-0.03, 0.03) for _ in range(24)]
        jit = [1.0 + rng.uniform(-0.9, 0.9) for _ in range(24)]
        h1 = self.histo(no_j, -6.0, -2.3, RED, "no jitter: one new rush")
        h2 = self.histo(jit, 0.8, -2.3, GREEN, "with jitter: spread out")
        name = VGroup(Text("exponential backoff + jitter", font=SERIF, font_size=26, color=BLUE))
        name.move_to(np.array([-1.3, 1.25, 0]))
        self.h = VGroup(h1, h2, name)
        self.seq([
            (lambda: [FadeOut(self.back[5]), self.back[:5].animate.scale(0.75).move_to(np.array([-1.6, 0.3, 0])),
                      FadeIn(name)], 0.7),
            (lambda: FadeIn(h1, lag_ratio=0.05), 1.0),
            (lambda: FadeIn(h2, lag_ratio=0.05), 1.0),
            (lambda: Indicate(h1[7], color=RED, scale_factor=1.15), 0.6),
        ])

    def b35(self):
        srv = server("server").move_to(np.array([2.6, -0.6, 0]))
        q = VGroup(*[RoundedRectangle(corner_radius=0.04, width=0.28, height=0.38, stroke_color=ORANGE,
                                      stroke_width=2, fill_color=PANEL, fill_opacity=1) for _ in range(8)])
        q.arrange(LEFT, buff=0.06).next_to(srv[0], LEFT, buff=0.3)
        gate = VGroup(Line(UP * 0.55, DOWN * 0.55, stroke_color=ORANGE, stroke_width=5),
                      mono("limit", ORANGE, 14)).arrange(DOWN, buff=0.08)
        gate.next_to(q, LEFT, buff=0.15)
        self.shed = VGroup(srv, q, gate)
        steps = [
            (lambda: [FadeOut(self.back), FadeOut(self.h), self.fixes[1].animate.set_opacity(0.3),
                      self.fixes[2].animate.set_opacity(1)], 0.6),
            (lambda: [FadeIn(srv), FadeIn(q, lag_ratio=0.1)], 0.6),
            (lambda: GrowFromCenter(gate), 0.4),
        ]
        start = gate.get_left() + LEFT * 3.2
        for k in range(4):
            c = card("GET", YELLOW, 11).move_to(start)
            r = card("503", ORANGE, 11)
            steps.append((lambda c=c: [FadeIn(c), self.travel(c, start + UP * 0.0, gate.get_left() + LEFT * 0.2)], 0.4))
            steps.append((lambda c=c, r=r: [FadeOut(c), FadeIn(r.move_to(gate.get_left() + LEFT * 0.2)),
                                            self.travel(r, gate.get_left() + LEFT * 0.2,
                                                        start + UP * (0.5 - 0.3 * k))], 0.35))
            steps.append((lambda r=r: FadeOut(r), 0.1))
        ms1 = mono("1 ms", ORANGE, 16).next_to(gate, UP, buff=0.12)
        self.shed.add(ms1)
        steps.append((lambda: FadeIn(ms1), 0.3))
        self.seq(steps)

    def b36(self):
        name = Text("load shedding", font=SERIF, font_size=30, color=ORANGE).move_to(np.array([-1.5, 1.6, 0]))
        fast = mono("inside: short line, fast answers", GREEN, 16).next_to(self.shed[0], DOWN, buff=0.4)
        self.seq([
            (lambda: [FadeIn(name), self.shed[1][4:].animate.set_opacity(0.15)], 0.7),
            (lambda: [self.shed[1][:4].animate.set_stroke(GREEN), FadeIn(fast)], 0.7),
        ])
        self.shed.add(name, fast)

    def b37(self):
        def slot_row(title, color, frac, time_txt, y):
            slot = RoundedRectangle(corner_radius=0.06, width=4.2, height=0.5, stroke_color=DIM, stroke_width=2,
                                    fill_color=PANEL, fill_opacity=1).move_to([0.3, y, 0])
            fill = Rectangle(width=max(0.03, 4.06 * frac), height=0.36, stroke_width=0, fill_color=color,
                             fill_opacity=0.9).align_to(slot, LEFT).shift(RIGHT * 0.07)
            fill.move_to(slot, coor_mask=np.array([0, 1, 0]))
            t = label(title, color, 20).next_to(slot, LEFT, buff=0.3)
            tt = mono(time_txt, color, 16).next_to(slot, RIGHT, buff=0.2)
            return VGroup(slot, fill, t, tt)
        slow = slot_row("slow yes", RED, 1.0, "holds a worker 13 s", 0.6)
        fast = slot_row("fast no", GREEN, 0.01, "frees it in 1 ms", -0.6)
        behind = VGroup(*[Dot(radius=0.07, color=YELLOW) for _ in range(6)]).arrange(LEFT, buff=0.12)
        behind.next_to(slow[0], DOWN, buff=0.08).align_to(slow[0], LEFT).shift(UP * 0.0)
        flow = self.flow([np.array([-1.7, -0.6, 0]), np.array([2.4, -0.6, 0])], 7, YELLOW, speed=2.6, seed=4)
        self.cmp = VGroup(slow, fast)
        self.seq([
            (lambda: [FadeOut(self.shed), self.fixes.animate.set_opacity(0.3)], 0.5),
            (lambda: FadeIn(slow[0], slow[2]), 0.3),
            (lambda: [GrowFromCenter(slow[1]), FadeIn(slow[3])], 0.9),
            (lambda: FadeIn(fast[0], fast[2], fast[1], fast[3]), 0.6),
        ])
        self.add(flow)
        self.flow_b37 = flow

    # ================= the cost =================
    def b38(self):
        self.remove(self.flow_b37)
        frame = RoundedRectangle(corner_radius=0.08, width=9.0, height=0.8, stroke_color=DIM, stroke_width=2)
        frame.move_to(np.array([-0.3, 0.2, 0]))
        self.load_frac = ValueTracker(0)

        def fill():
            f = self.load_frac.get_value()
            col = GREEN if f <= 0.72 else interpolate_color(ManimColor(GREEN), ManimColor(ORANGE), min(1, (f - 0.72) / 0.2))
            return Rectangle(width=max(0.02, 8.86 * f), height=0.66, stroke_width=0, fill_color=col,
                             fill_opacity=0.9).align_to(frame, LEFT).shift(RIGHT * 0.07).move_to(
                frame, coor_mask=np.array([0, 1, 0]))
        bar = self.live(fill)
        idle = Rectangle(width=8.86 * 0.3, height=0.66, stroke_width=0, fill_color=GREY, fill_opacity=0.25)
        idle.align_to(frame, RIGHT).shift(LEFT * 0.07).move_to(frame, coor_mask=np.array([0, 1, 0]))
        t70 = mono("70% used", GREEN, 18).next_to(frame, UP, buff=0.12).align_to(frame, LEFT)
        t30 = label("30% paid for, idle on purpose", GREY, 18).next_to(idle, DOWN, buff=0.15)
        self.cost = VGroup(frame, idle, t70, t30)
        self.cost_bar = bar
        self.seq([
            (lambda: [FadeOut(self.cmp), FadeOut(self.fixes)], 0.5),
            (lambda: [Create(frame), self.appear(bar)], 0.5),
            (lambda: [self.load_frac.animate.set_value(0.7), FadeIn(t70)], 1.0),
            (lambda: [FadeIn(idle), FadeIn(t30)], 0.6),
        ])

    def b39(self):
        rush = label("rush!", ORANGE, 22).next_to(self.cost[0], UP, buff=0.12).align_to(self.cost[0], RIGHT)
        w = ValueTracker(30)
        wt = self.live(lambda: mono(f"wait in line: {w.get_value():.0f} ms",
                                        GREEN if w.get_value() < 120 else ORANGE, 20).move_to(np.array([-0.3, -1.6, 0])))
        wt.alpha.set_value(1)
        self.add(wt)
        self.seq([
            (lambda: [FadeIn(rush), self.load_frac.animate.set_value(0.88), w.animate.set_value(95)], 1.2),
            (lambda: Indicate(self.cost[1], color=GREEN, scale_factor=1.05), 0.6),
            (lambda: [self.load_frac.animate.set_value(0.7), w.animate.set_value(30), FadeOut(rush)], 1.2),
        ])
        self.wt = wt

    def b40(self):
        moon = VGroup(Circle(radius=0.6, stroke_width=0, fill_color=INK, fill_opacity=0.9),
                      Circle(radius=0.55, stroke_width=0, fill_color="#000000", fill_opacity=1).shift(RIGHT * 0.3 + UP * 0.12))
        moon.move_to(np.array([-4.8, 1.6, 0]))
        job = card("nightly report", PURPLE, 15).move_to(np.array([-2.6, 1.6, 0]))
        nob = label("nobody waiting", PURPLE, 20).move_to(np.array([1.6, 1.6, 0]))
        self.night = VGroup(moon, job, nob)
        self.seq([
            (lambda: [self.vanish(self.wt), FadeOut(self.cost[2:]), FadeIn(moon)], 0.6),
            (lambda: FadeIn(job, shift=RIGHT * 0.2), 0.5),
            (lambda: [self.load_frac.animate.set_value(1.0), self.cost[1].animate.set_opacity(0)], 1.2),
            (lambda: FadeIn(nob), 0.5),
        ])

    # ================= recap =================
    def recap_item(self, n, text, color):
        return VGroup(badge(n, color).scale(1.2), label(text, color, 22)).arrange(RIGHT, buff=0.2)

    def b41(self):
        today = Text("Today you learned", font=SERIF, font_size=30, color=GREY).move_to(UP * 2.3)
        items = VGroup(
            self.recap_item(1, "wait explodes near 100%, not in a straight line", YELLOW),
            self.recap_item(2, "random bunches make lines even when the average is fine", BLUE),
            self.recap_item(3, "past 100%, the line grows forever", RED),
            self.recap_item(4, "stay under 70% · back off with jitter · say no fast", GREEN),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.38).move_to(DOWN * 0.15)
        self.recap = VGroup(today, items)
        self.seq([
            (lambda: [FadeOut(self.night), FadeOut(self.cost[:2]), self.vanish(self.cost_bar), FadeIn(today)], 0.6),
            (lambda: FadeIn(items[0], shift=RIGHT * 0.2), 0.6),
        ])

    def b42(self):
        items = self.recap[1]
        self.seq([
            (lambda: FadeIn(items[1], shift=RIGHT * 0.2), 0.6),
            (lambda: FadeIn(items[2], shift=RIGHT * 0.2), 0.6),
        ])

    def b43(self):
        items = self.recap[1]
        self.seq([
            (lambda: FadeIn(items[3], shift=RIGHT * 0.2), 0.6),
            (lambda: Indicate(items[3], color=GREEN, scale_factor=1.03), 0.8),
        ])

    def b44(self):
        small = server("").scale(0.8).move_to(np.array([-1.6, 0.2, 0]))
        big = server("").scale(1.6).move_to(np.array([1.6, 0.4, 0]))
        need = mono("need ≈ 715 / s", YELLOW, 20).next_to(big, UP, buff=0.25)
        nxt = Text("Next · Part 3: Just buy a bigger server?", font=SERIF, font_size=32, color=INK)
        nxt.move_to(DOWN * 2.3)
        self.seq([
            (lambda: FadeOut(self.recap), 0.5),
            (lambda: FadeIn(small), 0.4),
            (lambda: Transform(small, big), 1.0),
            (lambda: FadeIn(need), 0.4),
            (lambda: Write(nxt), 1.2),
        ])
