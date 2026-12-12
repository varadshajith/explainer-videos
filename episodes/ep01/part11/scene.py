"""Episode 1, Part 11: when the cache lies (stale data, races, versions, recap)."""

import numpy as np
from manim import (
    DOWN, LEFT, RIGHT, UP, Arrow, Circle, Create, DashedLine, FadeIn, FadeOut, Flash,
    GrowFromEdge, Indicate, Line, Rectangle, RoundedRectangle, Text, Transform, VGroup,
    ValueTracker, Write, always_redraw, linear,
)

from kit.icons import badge, card, cross, cylinder, link, load_balancer, mono, phone, server
from kit.look import (
    BG, BLUE, DIM, GREEN, GREY, INK, ORANGE, PANEL, PURPLE, RED, SERIF, TEAL, YELLOW,
)
from kit.scene import EpisodeScene, Meter

ARJUN = np.array([-5.7, 1.4, 0])
RIYA = np.array([-5.7, -1.0, 0])
SERVER = np.array([-2.0, 0.2, 0])
CACHE = np.array([1.4, 1.6, 0])
DB = np.array([4.8, -0.2, 0])
LANE_Y = {"writer": -2.2, "reader": -2.8}
LANE_X0, LANE_X1 = -5.0, 6.2
BADGE_X = 6.45
TTL_S = 600


class Part(EpisodeScene):
    # ---------------- small builders ----------------
    def value_text(self, s, color):
        return mono(s, color, 20).move_to(self.cache_box.get_center() + DOWN * 0.18)

    def db_text(self, s, color):
        return mono(s, color, 15).move_to(self.db_panel)

    def set_cache(self, s, color):
        new = self.value_text(s, color)
        old = self.cache_val
        self.cache_val = new
        return Transform(old, new, replace_mobject_with_target_in_scene=True)

    def set_db(self, s, color):
        new = self.db_text(s, color)
        old = self.db_val
        self.db_val = new
        return Transform(old, new, replace_mobject_with_target_in_scene=True)

    def fly(self, label, color, a, b, size=13):
        c = card(label, color, size).move_to(a)
        return c, c.animate(rate_func=linear).move_to(b)

    def event(self, lane, x, s, color, w=None):
        t = mono(s, color, 13)
        box = RoundedRectangle(corner_radius=0.07, width=w or t.width + 0.24, height=0.38,
                               stroke_color=color, stroke_width=1.8, fill_color=PANEL,
                               fill_opacity=1)
        box.move_to([x, LANE_Y[lane], 0])
        if w:
            box.align_to(np.array([x, 0, 0]), LEFT)
        return VGroup(box, t.move_to(box))

    def lanes(self, names=("writer", "reader")):
        g = VGroup()
        for name in names:
            y = LANE_Y["writer" if name == names[0] else "reader"]
            g.add(Line([LANE_X0, y, 0], [LANE_X1, y, 0], stroke_color=DIM, stroke_width=1.5))
            g.add(mono(name, GREY, 14).move_to([-5.95, y, 0]))
        arrow = Arrow([LANE_X1 - 1.2, -3.08, 0], [LANE_X1, -3.08, 0], buff=0, stroke_width=1.5,
                      color=DIM, tip_length=0.1)
        g.add(arrow, mono("time", DIM, 11).next_to(arrow, LEFT, buff=0.1))
        return g

    def ttl_clock(self, start):
        self.ttl = ValueTracker(start)

        def draw():
            v = max(0, int(round(self.ttl.get_value())))
            col = ORANGE if v > 0 else GREEN
            return mono(f"TTL {v // 60}:{v % 60:02d}", col, 15).next_to(self.cache_box, RIGHT,
                                                                       buff=0.18)
        return always_redraw(draw)

    def bubble(self, who, s, color):
        p = self.riya if who == "riya" else self.arjun
        t = mono(s, color, 14)
        box = RoundedRectangle(corner_radius=0.12, width=t.width + 0.3, height=0.36,
                               stroke_color=color, stroke_width=1.6, fill_color=PANEL,
                               fill_opacity=1)
        g = VGroup(box, t.move_to(box))
        return g.next_to(p[0], RIGHT, buff=0.15).shift(UP * 0.35)

    def swap_bubble(self, who, s, color):
        new = self.bubble(who, s, color)
        attr = f"{who}_bub"
        old = getattr(self, attr, None)
        setattr(self, attr, new)
        if old is None:
            return FadeIn(new, shift=LEFT * 0.15)
        return Transform(old, new, replace_mobject_with_target_in_scene=True)

    def focus(self, n):
        """Highlight way n on the right-hand badge column."""
        anims = []
        for i, b in enumerate(self.ways, 1):
            col = YELLOW if i == n else DIM
            anims.append(b.animate.set_opacity(1 if i == n else 0.45))
            anims.append(b[0].animate.set_stroke(col))
        return anims + [Indicate(self.ways[n - 1], color=YELLOW, scale_factor=1.25)]

    def clear_timeline(self):
        mobs = [m for m in getattr(self, "tl", []) if m is not None]
        self.tl = []
        return [FadeOut(m) for m in mobs]

    def keep(self, *mobs):
        self.tl.extend(mobs)
        return mobs

    # ---------------- 1. the lie ----------------
    def b00(self):
        self.arjun = phone("Arjun", 0.62).move_to(ARJUN)
        self.riya = phone("Riya", 0.62).move_to(RIYA)
        self.server = server("server", BLUE).scale(0.8).move_to(SERVER)
        box = RoundedRectangle(corner_radius=0.12, width=2.5, height=1.0, stroke_color=YELLOW,
                               stroke_width=2.5, fill_color=PANEL, fill_opacity=1).move_to(CACHE)
        self.cache_box = box
        key = mono("chat:42:latest", YELLOW, 14).move_to(box.get_center() + UP * 0.24)
        self.cache_name = mono("cache", YELLOW, 16).next_to(box, UP, buff=0.1)
        self.db = cylinder("database", TEAL, w=1.5, h=1.1).move_to(DB)
        self.db_panel = RoundedRectangle(corner_radius=0.06, width=1.32, height=0.34,
                                         stroke_width=0, fill_color=BG, fill_opacity=0.9)
        self.db_panel.move_to(self.db[1].get_center() + DOWN * 0.05)
        self.cache_val = self.value_text("hi", INK)
        self.db_val = self.db_text("881: hi", INK)
        self.links = VGroup(
            link(self.arjun[0].get_right(), self.server[0].get_left() + UP * 0.1),
            link(self.riya[0].get_right(), self.server[0].get_left() + DOWN * 0.1),
            link(self.server[0].get_right() + UP * 0.1, box.get_left()),
            link(self.server[0].get_right() + DOWN * 0.1, self.db[1].get_left()),
        )
        self.cache_group = VGroup(box, key, self.cache_name)
        edit, go1 = self.fly("edit → hello", ORANGE, self.riya[0].get_right(),
                             self.server[0].get_left())
        self.seq([
            (lambda: [FadeIn(self.arjun), FadeIn(self.riya), FadeIn(self.server),
                      FadeIn(self.cache_group), FadeIn(self.db), FadeIn(self.db_panel),
                      FadeIn(self.cache_val), FadeIn(self.db_val), Create(self.links)], 0.9),
            (lambda: [FadeIn(edit), self.swap_bubble("riya", "hi", INK)], 0.3),
            (lambda: go1, 0.8),
            (lambda: edit.animate.move_to(self.db[1].get_left() + LEFT * 0.95), 0.7),
            (lambda: [FadeOut(edit), self.set_db("881: hello", GREEN),
                      Flash(self.db[1], color=GREEN, line_length=0.15)], 0.6),
        ])

    def b01(self):
        poll, go = self.fly("GET /chats/42", BLUE, self.arjun[0].get_right(),
                            self.server[0].get_left())
        back, ret = self.fly("hi", INK, self.cache_box.get_left(), self.arjun[0].get_right())
        self.seq([
            (lambda: Indicate(self.cache_val, color=ORANGE, scale_factor=1.3), 0.6),
            (lambda: [FadeIn(poll), go], 0.8),
            (lambda: poll.animate.move_to(self.cache_box.get_left() + LEFT * 0.5), 0.6),
            (lambda: [FadeOut(poll), FadeIn(back)], 0.2),
            (lambda: ret, 0.9),
            (lambda: [FadeOut(back), self.swap_bubble("arjun", "hi", ORANGE)], 0.4),
        ])

    def b02(self):
        panel = Rectangle(width=14.4, height=6.9, stroke_width=0, fill_color=BG,
                          fill_opacity=1).move_to(UP * 0.35)
        title = Text("When the cache lies", font=SERIF, font_size=52, color=INK)
        sub = mono("Episode 1 · Part 11", YELLOW, 20).next_to(title, DOWN, buff=0.35)
        self.corner = Text("Episode 1 · Part 11", font=SERIF, font_size=21, color=GREY)
        self.corner.move_to([-6.65, 3.4, 0], aligned_edge=LEFT)
        self.pin(self.corner)
        self.add(panel)
        panel.set_opacity(0)
        self.subs_front()
        self.seq([
            (lambda: panel.animate.set_fill(opacity=1), 0.35),
            (lambda: [Write(title), FadeIn(sub, shift=UP * 0.15)], 0.9),
            (lambda: [FadeOut(title), FadeOut(sub), FadeIn(self.corner)], 0.5),
            (lambda: panel.animate.set_fill(opacity=0), 0.4),
        ])
        self.remove(panel)

    def b03(self):
        self.stale = card("stale", ORANGE, 13).next_to(self.cache_box, DOWN, buff=0.12)
        db_note = mono("fresh", GREEN, 13).next_to(self.db, RIGHT, buff=0.12).shift(UP * 0.1)
        self.seq([
            (lambda: [self.set_cache("hi", ORANGE), self.cache_box.animate.set_stroke(ORANGE)], 0.5),
            (lambda: [FadeIn(self.stale, shift=UP * 0.15), FadeIn(db_note)], 0.6),
            (lambda: Indicate(self.stale, color=ORANGE), 0.6),
            (lambda: FadeOut(db_note), 0.4),
        ])

    def b04(self):
        w, gw = self.fly("write hello", ORANGE, self.server[0].get_right(),
                         self.db[1].get_left() + LEFT * 0.35)
        d = Arrow(self.server[0].get_right() + UP * 0.1, self.cache_box.get_left(), buff=0.05,
                  color=RED, stroke_width=3, tip_length=0.14)
        dl = mono("DEL", RED, 13).next_to(d.get_center(), UP, buff=0.08)
        miss = mono("miss", ORANGE, 14).next_to(self.cache_box, DOWN, buff=0.12)
        load, gl = self.fly("hello", GREEN, self.db[1].get_left() + LEFT * 0.35,
                            self.cache_box.get_left() + LEFT * 0.3)
        self.seq([
            (lambda: [FadeOut(self.stale), FadeIn(w)], 0.3),
            (lambda: gw, 0.7),
            (lambda: [FadeOut(w), GrowFromEdge(d, LEFT), FadeIn(dl)], 0.6),
            (lambda: [self.set_cache("—", DIM), self.cache_box.animate.set_stroke(YELLOW)], 0.4),
            (lambda: [FadeOut(d), FadeOut(dl), FadeIn(miss)], 0.4),
            (lambda: [FadeIn(load), gl], 0.9),
            (lambda: [FadeOut(load), FadeOut(miss), self.set_cache("hello", GREEN),
                      self.swap_bubble("arjun", "hello", GREEN)], 0.5),
        ])

    def b05(self):
        self.ways = VGroup(*[badge(i, DIM) for i in range(1, 5)])
        for i, b in enumerate(self.ways):
            b.move_to([BADGE_X, 2.4 - i * 0.55, 0])
        self.seq([
            (lambda: FadeIn(self.ways, lag_ratio=0.25, shift=LEFT * 0.2), 1.0),
            (lambda: [self.set_cache("hi", INK), self.set_db("881: hi", INK),
                      self.swap_bubble("arjun", "hi", INK)], 0.6),
        ])

    # ---------------- way 1: crash before the delete ----------------
    def b06(self):
        w, gw = self.fly("write hello", ORANGE, self.server[0].get_right(),
                         self.db[1].get_left() + LEFT * 0.35)
        d = Line(self.server[0].get_right() + UP * 0.1, self.cache_box.get_left(),
                 stroke_color=RED, stroke_width=3)
        self.crash = cross(self.server[0], size=0.35)
        self.seq([
            (lambda: self.focus(1), 0.5),
            (lambda: [FadeIn(w), gw], 0.8),
            (lambda: [FadeOut(w), self.set_db("881: hello", GREEN)], 0.4),
            (lambda: Create(d, rate_func=lambda t: 0.45 * t), 0.6),
            (lambda: [Create(self.crash), self.server[0].animate.set_stroke(RED)], 0.4),
            (lambda: FadeOut(d), 0.3),
        ])

    def b07(self):
        self.clock = self.ttl_clock(TTL_S)
        p1, g1 = self.fly("hi", ORANGE, self.cache_box.get_left(), self.arjun[0].get_right())
        p2, g2 = self.fly("hi", ORANGE, self.cache_box.get_left(), self.arjun[0].get_right())
        self.seq([
            (lambda: [FadeIn(self.clock), self.set_cache("hi", ORANGE)], 0.4),
            (lambda: [self.ttl.animate(rate_func=linear).set_value(TTL_S - 120), FadeIn(p1), g1], 1.0),
            (lambda: [FadeOut(p1), self.swap_bubble("arjun", "hi", ORANGE)], 0.3),
            (lambda: [self.ttl.animate(rate_func=linear).set_value(TTL_S - 240), FadeIn(p2), g2], 1.0),
            (lambda: [FadeOut(p2), self.ttl.animate(rate_func=linear).set_value(TTL_S - 300)], 0.5),
        ])

    def b08(self):
        load, gl = self.fly("hello", GREEN, self.db[1].get_left() + LEFT * 0.35,
                            self.cache_box.get_left() + LEFT * 0.3)
        self.net = mono("TTL = time limit on a lie", TEAL, 15).next_to(self.cache_box, DOWN,
                                                                     buff=0.14)
        self.seq([
            (lambda: self.ttl.animate.set_value(0), 1.0),
            (lambda: [self.set_cache("—", DIM), FadeOut(self.crash),
                      self.server[0].animate.set_stroke(BLUE)], 0.4),
            (lambda: [FadeIn(load), gl], 0.8),
            (lambda: [FadeOut(load), self.set_cache("hello", GREEN), FadeIn(self.net),
                      self.swap_bubble("arjun", "hello", GREEN)], 0.6),
        ])

    # ---------------- way 2: delete first ----------------
    def b09(self):
        self.tl = []
        lanes = self.lanes()
        self.keep(lanes)
        self.seq([
            (lambda: [FadeOut(self.clock), FadeOut(self.net)] + self.focus(2), 0.5),
            (lambda: [self.set_cache("hi", INK), self.set_db("881: hi", INK),
                      self.swap_bubble("arjun", "hi", INK)], 0.4),
            (lambda: Create(lanes, lag_ratio=0.1), 1.0),
        ])

    def b10(self):
        e1 = self.event("writer", -3.6, "delete key", RED)
        e2 = self.event("reader", -2.1, "GET", BLUE)
        self.keep(e1, e2)
        self.seq([
            (lambda: FadeIn(e1, shift=DOWN * 0.15), 0.5),
            (lambda: self.set_cache("—", DIM), 0.4),
            (lambda: FadeIn(e2, shift=UP * 0.15), 0.5),
        ])

    def b11(self):
        e1 = self.event("reader", -0.9, "miss", ORANGE)
        e2 = self.event("reader", 0.7, "read db: hi", TEAL)
        e3 = self.event("reader", 2.5, "cache = hi", ORANGE)
        self.keep(e1, e2, e3)
        self.seq([
            (lambda: FadeIn(e1, shift=RIGHT * 0.2), 0.5),
            (lambda: [FadeIn(e2, shift=RIGHT * 0.2), Indicate(self.db_val, color=TEAL)], 0.6),
            (lambda: [FadeIn(e3, shift=RIGHT * 0.2), self.set_cache("hi", ORANGE)], 0.6),
        ])

    def b12(self):
        e = self.event("writer", 4.4, "write db: hello", GREEN)
        self.keep(e)
        self.seq([
            (lambda: FadeIn(e, shift=DOWN * 0.15), 0.5),
            (lambda: self.set_db("881: hello", GREEN), 0.4),
            (lambda: [self.set_cache("hi", RED), self.cache_box.animate.set_stroke(RED)], 0.4),
            (lambda: Indicate(self.cache_box, color=RED, scale_factor=1.05), 0.5),
        ])

    def b13(self):
        e1 = self.event("writer", -2.4, "1. write db", GREEN)
        e2 = self.event("writer", 0.2, "2. delete key", RED)
        ok = mono("✓", GREEN, 26).next_to(e2, RIGHT, buff=0.25)
        rule = mono("database first, then delete", GREEN, 16).move_to([0.6, LANE_Y["reader"], 0])
        self.seq([
            (lambda: self.clear_timeline(), 0.4),
            (lambda: [self.cache_box.animate.set_stroke(YELLOW), self.set_cache("—", DIM)], 0.3),
            (lambda: [FadeIn(e1, shift=RIGHT * 0.2)], 0.4),
            (lambda: [FadeIn(e2, shift=RIGHT * 0.2)], 0.4),
            (lambda: [FadeIn(ok, scale=1.5), FadeIn(rule)], 0.6),
        ])
        self.tl = [e1, e2, ok, rule]

    # ---------------- way 3: the slow reader ----------------
    def b14(self):
        lanes = self.lanes()
        self.watch = mono("watch", YELLOW, 16).move_to([0.6, -1.65, 0])
        self.seq([
            (lambda: self.clear_timeline() + self.focus(3), 0.5),
            (lambda: [self.set_db("881: hi", INK), self.swap_bubble("arjun", "hi", INK)], 0.3),
            (lambda: [Create(lanes, lag_ratio=0.1), FadeIn(self.watch)], 0.9),
        ])
        self.tl = [lanes, self.watch]

    def b15(self):
        miss = self.event("reader", -4.1, "miss", ORANGE)
        bar = self.event("reader", -3.35, "read db (slow, 50 ms)", TEAL, w=5.2)
        hold = card("hi", INK, 12).next_to(bar, UP, buff=0.04).align_to(bar, RIGHT)
        self.keep(miss, bar, hold)
        self.seq([
            (lambda: FadeIn(miss, shift=RIGHT * 0.2), 0.4),
            (lambda: GrowFromEdge(bar, LEFT), 1.6),
            (lambda: [FadeIn(hold, shift=DOWN * 0.1), Indicate(self.db_val, color=TEAL)], 0.5),
        ])

    def b16(self):
        e1 = self.event("writer", -2.6, "write db: hello", GREEN)
        e2 = self.event("writer", -0.3, "delete key", RED)
        ok = mono("✓", GREEN, 22).next_to(e2, RIGHT, buff=0.15)
        self.keep(e1, e2, ok)
        self.seq([
            (lambda: [FadeOut(self.watch), FadeIn(e1, shift=DOWN * 0.15)], 0.5),
            (lambda: self.set_db("881: hello", GREEN), 0.3),
            (lambda: FadeIn(e2, shift=DOWN * 0.15), 0.5),
            (lambda: [self.set_cache("—", DIM), FadeIn(ok)], 0.4),
        ])

    def b17(self):
        e = self.event("reader", 3.2, "cache = hi", RED)
        self.keep(e)
        tick = DashedLine([-0.3 + 0.75, -1.95, 0], [-0.3 + 0.75, -3.0, 0], stroke_color=DIM,
                          stroke_width=1.5, dash_length=0.08)
        self.keep(tick)
        self.seq([
            (lambda: Create(tick), 0.3),
            (lambda: FadeIn(e, shift=RIGHT * 0.25), 0.6),
            (lambda: [self.set_cache("hi", RED), self.cache_box.animate.set_stroke(RED)], 0.5),
        ])

    def b18(self):
        self.dim = Rectangle(width=14.4, height=6.9, stroke_width=0, fill_color=BG,
                             fill_opacity=1).move_to(UP * 0.35)
        self.q = mono("?", YELLOW, 56).next_to(self.cache_box, UP, buff=0.1)
        hole = VGroup(self.cache_box.copy(), self.cache_val.copy())
        self.add(self.dim)
        self.dim.set_opacity(0)
        self.subs_front()
        self.seq([
            (lambda: self.dim.animate.set_fill(opacity=0.88), 0.6),
            (lambda: [FadeIn(hole), FadeIn(self.q, scale=1.6)], 0.6),
        ])
        self.hole = hole

    def b19(self):
        self.clock = self.ttl_clock(TTL_S)
        self.seq([
            (lambda: [FadeOut(self.q), FadeOut(self.hole), self.dim.animate.set_fill(opacity=0)], 0.5),
            (lambda: [FadeIn(self.clock), Indicate(self.cache_val, color=RED, scale_factor=1.4),
                      Indicate(self.db_val, color=GREEN, scale_factor=1.3)], 0.7),
            (lambda: self.ttl.animate(rate_func=linear).set_value(TTL_S - 90), 1.4),
        ])
        self.remove(self.dim)

    def b20(self):
        e = self.event("writer", 4.6, "delete again (+1 s)", RED)
        self.keep(e)
        self.seq([
            (lambda: FadeIn(e, shift=DOWN * 0.15), 0.6),
            (lambda: [self.set_cache("—", DIM), FadeOut(self.clock),
                      self.cache_box.animate.set_stroke(YELLOW)], 0.5),
            (lambda: Flash(self.cache_box, color=GREEN, line_length=0.2), 0.5),
        ])

    def b21(self):
        self.v7 = card("v7  hi", GREY, 13).move_to([4.15, -1.55, 0])
        self.v8 = card("v8  hello", GREEN, 13).move_to([5.55, -1.55, 0])
        self.seq([
            (lambda: self.clear_timeline(), 0.4),
            (lambda: FadeIn(self.v7, shift=UP * 0.15), 0.5),
            (lambda: FadeIn(self.v8, shift=UP * 0.15), 0.5),
            (lambda: [self.set_db("881: hello v8", GREEN)], 0.4),
        ])

    def b22(self):
        rule = mono("v7 < v8 → refused", RED, 15).next_to(self.cache_box, DOWN, buff=0.14)
        slow, go = self.fly("hi v7", GREY, self.server[0].get_right() + UP * 0.1,
                            self.cache_box.get_left() + LEFT * 0.45)
        no = cross(size=0.15, width=5)
        self.seq([
            (lambda: self.set_cache("hello v8", GREEN), 0.5),
            (lambda: [FadeIn(slow), go], 0.9),
            (lambda: [Create(no.move_to(slow)), FadeIn(rule)], 0.4),
            (lambda: [slow.animate.shift(LEFT * 1.0 + DOWN * 0.4).set_opacity(0),
                      no.animate.shift(LEFT * 1.0 + DOWN * 0.4).set_opacity(0)], 0.8),
        ])
        self.rule = rule

    # ---------------- way 4: update instead of delete ----------------
    def b23(self):
        ask = mono("update the cache instead?", YELLOW, 16).move_to([0.6, -1.65, 0])
        self.seq([
            (lambda: [FadeOut(self.v7), FadeOut(self.v8), FadeOut(self.rule)] + self.focus(4), 0.5),
            (lambda: [self.set_db("881: hello", INK), self.set_cache("hello", INK)], 0.4),
            (lambda: FadeIn(ask, shift=UP * 0.15), 0.6),
        ])
        self.tl = [ask]

    def b24(self):
        lanes = self.lanes(("edit A", "edit B"))
        a = self.event("writer", -3.2, "db: hello", TEAL)
        b = self.event("reader", -1.4, "db: hey", TEAL)
        self.seq([
            (lambda: self.clear_timeline() + [Create(lanes, lag_ratio=0.1)], 0.7),
            (lambda: FadeIn(a, shift=RIGHT * 0.2), 0.5),
            (lambda: FadeIn(b, shift=RIGHT * 0.2), 0.5),
            (lambda: self.set_db("881: hey", GREEN), 0.4),
        ])
        self.tl = [lanes, a, b]

    def b25(self):
        cb = self.event("reader", 1.0, "cache: hey", ORANGE)
        ca = self.event("writer", 3.2, "cache: hello", ORANGE)
        cross_lines = VGroup(
            Line([-2.3, LANE_Y["writer"] - 0.2, 0], [3.2, LANE_Y["writer"] - 0.2, 0]),
            Line([-0.5, LANE_Y["reader"] + 0.2, 0], [1.0, LANE_Y["reader"] + 0.2, 0]),
        ).set_stroke(DIM, 1.2)
        self.keep(cb, ca, cross_lines)
        self.seq([
            (lambda: [FadeIn(cb, shift=RIGHT * 0.2), self.set_cache("hey", INK)], 0.6),
            (lambda: [FadeIn(ca, shift=RIGHT * 0.2), Create(cross_lines)], 0.6),
            (lambda: [self.set_cache("hello", RED), self.cache_box.animate.set_stroke(RED)], 0.5),
            (lambda: Indicate(self.db_val, color=GREEN, scale_factor=1.3), 0.5),
        ])

    def b26(self):
        d1 = self.event("writer", -2.0, "delete", RED)
        d2 = self.event("reader", -0.6, "delete", RED)
        d3 = self.event("writer", 2.2, "delete", RED)
        d4 = self.event("reader", 0.9, "delete", RED)
        sep = Line([0.15, -1.95, 0], [0.15, -3.0, 0], stroke_color=DIM, stroke_width=1.5)
        e1 = mono("empty", GREEN, 13).move_to([-1.3, -1.7, 0])
        e2 = mono("empty", GREEN, 13).move_to([1.55, -1.7, 0])
        load, gl = self.fly("hey", GREEN, self.db[1].get_left() + LEFT * 0.35,
                            self.cache_box.get_left() + LEFT * 0.3)
        self.seq([
            (lambda: self.clear_timeline() + [self.cache_box.animate.set_stroke(YELLOW)], 0.4),
            (lambda: [FadeIn(d1), FadeIn(d2), Create(sep), self.set_cache("—", DIM)], 0.5),
            (lambda: FadeIn(e1), 0.3),
            (lambda: [FadeIn(d4), FadeIn(d3)], 0.5),
            (lambda: FadeIn(e2), 0.3),
            (lambda: [FadeIn(load), gl], 0.7),
            (lambda: [FadeOut(load), self.set_cache("hey", GREEN)], 0.3),
        ])
        self.tl = [d1, d2, d3, d4, sep, e1, e2]

    def b27(self):
        start = self.server[0].get_right()
        w = card("write hey", ORANGE, 13).move_to(start)
        a = card("hey", ORANGE, 13).move_to(start)
        b = card("hey", ORANGE, 13).move_to(start)
        self.wt = mono("write-through", YELLOW, 16).move_to([0.6, -1.65, 0])
        self.seq([
            (lambda: self.clear_timeline() + [FadeIn(self.wt)], 0.5),
            (lambda: FadeIn(w, scale=0.8), 0.3),
            (lambda: [FadeOut(w), FadeIn(a), FadeIn(b)], 0.2),
            (lambda: [a.animate(rate_func=linear).move_to(self.cache_box.get_left() + LEFT * 0.3),
                      b.animate(rate_func=linear).move_to(self.db[1].get_left() + LEFT * 0.35)], 1.0),
            (lambda: [FadeOut(a), FadeOut(b), self.set_cache("hey", GREEN),
                      self.set_db("881: hey", GREEN)], 0.4),
        ])

    def b28(self):
        frame = Rectangle(width=3.2, height=0.22, stroke_color=DIM, stroke_width=1.5)
        frame.move_to([-0.2, -2.35, 0])
        fill = Rectangle(width=0.01, height=0.22, stroke_width=0, fill_color=ORANGE,
                         fill_opacity=1).align_to(frame, LEFT).move_to(frame, coor_mask=[0, 1, 0])
        lab = mono("write time", GREY, 13).next_to(frame, LEFT, buff=0.2)
        ms = mono("5 ms → 7 ms", ORANGE, 13).next_to(frame, RIGHT, buff=0.2)
        junk = VGroup(*[card(k, DIM, 11) for k in ("chat:9", "chat:77", "chat:310")])
        junk.arrange(RIGHT, buff=0.12).next_to(self.cache_box, DOWN, buff=0.16)
        nr = mono("never read", DIM, 12).next_to(junk, DOWN, buff=0.08)
        self.seq([
            (lambda: [Create(frame), FadeIn(lab)], 0.4),
            (lambda: fill.animate.stretch_to_fit_width(2.2, about_edge=LEFT), 1.0),
            (lambda: FadeIn(ms), 0.3),
            (lambda: [FadeIn(junk, lag_ratio=0.3, shift=DOWN * 0.1), FadeIn(nr)], 0.9),
        ])
        self.tl = [frame, fill, lab, ms, junk, nr, self.wt]

    # ---------------- how stale is okay ----------------
    def b29(self):
        rows = ["edited typo", "like count", "unsent private msg"]
        self.table = VGroup()
        head = VGroup(mono("data", GREY, 14).move_to([-0.9, -1.55, 0]),
                      mono("how stale is OK?", GREY, 14).move_to([2.6, -1.55, 0]))
        rule = Line([-2.6, -1.75, 0], [4.3, -1.75, 0], stroke_color=DIM, stroke_width=1.5)
        self.table.add(head, rule)
        self.rows = []
        for i, r in enumerate(rows):
            t = mono(r, INK, 15).move_to([-0.9, -2.05 - i * 0.38, 0])
            self.rows.append(t)
            self.table.add(t)
        self.seq([
            (lambda: self.clear_timeline() + [self.set_cache("hello", INK),
                                              self.set_db("881: hello", INK)], 0.5),
            (lambda: [FadeIn(head), Create(rule)], 0.5),
            (lambda: FadeIn(VGroup(*self.rows), lag_ratio=0.3, shift=RIGHT * 0.15), 1.0),
        ])

    def b30(self):
        a = mono("seconds: OK", GREEN, 15).move_to([2.6, self.rows[0].get_y(), 0])
        b = mono("a minute: OK", GREEN, 15).move_to([2.6, self.rows[1].get_y(), 0])
        self.table.add(a, b)
        self.seq([
            (lambda: FadeIn(a, shift=LEFT * 0.2), 0.6),
            (lambda: FadeIn(b, shift=LEFT * 0.2), 0.6),
        ])

    def b31(self):
        c = mono("never stale", RED, 15).move_to([2.6, self.rows[2].get_y(), 0])
        nc = card("no cache", RED, 12).next_to(self.cache_box, DOWN, buff=0.14)
        self.table.add(c)
        self.seq([
            (lambda: [FadeIn(c, shift=LEFT * 0.2), self.rows[2].animate.set_color(RED)], 0.6),
            (lambda: [self.set_cache("—", DIM), FadeIn(nc, shift=UP * 0.1)], 0.6),
            (lambda: Indicate(nc, color=RED), 0.5),
        ])
        self.nc = nc

    # ---------------- read your own writes ----------------
    def b32(self):
        face = VGroup(Circle(radius=0.16, stroke_color=ORANGE, stroke_width=2),
                      mono("?", ORANGE, 16))
        self.face = face
        self.seq([
            (lambda: [FadeOut(self.table), FadeOut(self.nc), self.set_cache("hi", ORANGE),
                      self.set_db("881: hello", GREEN)], 0.5),
            (lambda: self.swap_bubble("riya", "hi", ORANGE), 0.5),
            (lambda: FadeIn(face.next_to(self.riya_bub, RIGHT, buff=0.12), scale=1.4), 0.5),
        ])

    def b33(self):
        path = VGroup(
            DashedLine(self.riya[0].get_right(), self.server[0].get_left() + DOWN * 0.1,
                       dash_length=0.08),
            DashedLine(self.server[0].get_right() + DOWN * 0.1, self.db[1].get_left(),
                       dash_length=0.08),
        ).set_stroke(GREEN, 3)
        skip = mono("skip cache · 5 s after you write", GREEN, 15).move_to([0.9, -1.6, 0])
        back, ret = self.fly("hello", GREEN, self.db[1].get_left() + LEFT * 0.3,
                             self.riya[0].get_right() + RIGHT * 0.4)
        self.seq([
            (lambda: [FadeOut(self.face), Create(path, lag_ratio=0.5), FadeIn(skip)], 0.9),
            (lambda: [FadeIn(back), ret], 1.0),
            (lambda: [FadeOut(back), self.swap_bubble("riya", "hello", GREEN)], 0.4),
            (lambda: FadeOut(path), 0.4),
        ])
        self.skip = skip

    def b34(self):
        self.cover = Rectangle(width=14.4, height=6.9, stroke_width=0, fill_color=BG,
                               fill_opacity=1).move_to(UP * 0.35)
        q1 = Text("There are only two hard things in computer science:", font=SERIF,
                  font_size=30, color=INK)
        q2 = Text("cache invalidation and naming things.", font=SERIF, font_size=30,
                  color=YELLOW)
        quote = VGroup(q1, q2).arrange(DOWN, buff=0.25).move_to(UP * 0.4)
        who = mono("— Phil Karlton", GREY, 16).next_to(quote, DOWN, buff=0.4).align_to(quote, RIGHT)
        self.add(self.cover)
        self.cover.set_opacity(0)
        self.subs_front()
        self.quote = VGroup(quote, who)
        self.seq([
            (lambda: [self.cover.animate.set_fill(opacity=1), FadeOut(self.skip)], 0.4),
            (lambda: Write(q1), 1.2),
            (lambda: Write(q2), 1.0),
            (lambda: FadeIn(who, shift=UP * 0.1), 0.4),
        ])

    # ---------------- recap ----------------
    def recap_row(self, n, s, color, y):
        return VGroup(badge(n, color), mono(s, INK, 19)).arrange(RIGHT, buff=0.2).move_to(
            [-4.8, y, 0], aligned_edge=LEFT)

    def b35(self):
        head = Text("Today you learned", font=SERIF, font_size=34, color=INK).move_to([0, 2.4, 0])
        r1 = self.recap_row(1, "stale data = a copy that's out of date", ORANGE, 1.3)
        r2 = self.recap_row(2, "write the database first, then delete · TTL = safety net",
                            GREEN, 0.6)
        self.recap = VGroup(head, r1, r2)
        self.seq([
            (lambda: [FadeOut(self.quote), FadeIn(head)], 0.6),
            (lambda: FadeIn(r1, shift=RIGHT * 0.2), 0.7),
            (lambda: FadeIn(r2, shift=RIGHT * 0.2), 0.7),
        ])

    def b36(self):
        r3 = self.recap_row(3, "slow readers bring old data back: delete twice or use versions",
                            BLUE, -0.1)
        r4 = self.recap_row(4, "delete beats update · decide how stale is OK per data", PURPLE,
                            -0.8)
        self.recap.add(r3, r4)
        self.seq([
            (lambda: FadeIn(r3, shift=RIGHT * 0.2), 0.8),
            (lambda: FadeIn(r4, shift=RIGHT * 0.2), 0.8),
        ])

    # ---------------- the whole episode ----------------
    def b37(self):
        for m in [self.arjun, self.riya, self.server, self.cache_group, self.db, self.db_panel,
                  self.cache_val, self.db_val, self.links, self.ways,
                  getattr(self, "riya_bub", None), getattr(self, "arjun_bub", None)]:
            if m is not None:
                self.remove(m)
        phones = VGroup(*[phone("", 0.38) for _ in range(3)]).arrange(DOWN, buff=0.2)
        phones.move_to([-5.6, 0.1, 0])
        lb = load_balancer().scale(0.85).move_to([-3.2, 0.1, 0])
        srv = VGroup(*[server(f"server {i}", BLUE).scale(0.5) for i in (1, 2, 3)])
        srv.arrange(DOWN, buff=0.25).move_to([-0.6, 0.1, 0])
        token = card("token", PURPLE, 12).next_to(srv, UP, buff=0.15)
        cache = RoundedRectangle(corner_radius=0.1, width=1.5, height=0.7, stroke_color=YELLOW,
                                 stroke_width=2.5, fill_color=PANEL, fill_opacity=1)
        cache.move_to([2.2, 1.25, 0])
        cache_t = mono("cache", YELLOW, 15).move_to(cache)
        db = cylinder("database", TEAL, w=1.3, h=1.0).move_to([4.6, -0.3, 0])
        idx = mono("indexes", TEAL, 12).next_to(db, RIGHT, buff=0.1).shift(UP * 0.2)
        wires = VGroup(
            *[link(p[0].get_right(), lb[0].get_left()) for p in phones],
            *[link(lb[0].get_right(), s[0].get_left()) for s in srv],
            *[link(s[0].get_right(), cache.get_left()) for s in srv],
            *[link(s[0].get_right(), db[1].get_left()) for s in srv],
        )
        tags = VGroup(
            badge(1, BLUE).next_to(phones, UP, buff=0.12),
            badge(4, YELLOW).next_to(lb, UP, buff=0.1),
            badge(7, PURPLE).next_to(token, LEFT, buff=0.12),
            badge(9, YELLOW).next_to(cache, UP, buff=0.1),
            badge(8, TEAL).next_to(db, UP, buff=0.1),
        )
        self.arch = VGroup(phones, lb, srv, token, cache, cache_t, db, idx, wires, tags)
        self.arch_db, self.arch_wires = db, wires
        self.seq([
            (lambda: [FadeOut(self.recap), self.cover.animate.set_fill(opacity=0)], 0.5),
            (lambda: [FadeIn(phones, lag_ratio=0.2), FadeIn(tags[0])], 0.5),
            (lambda: [FadeIn(lb), FadeIn(tags[1]), Create(wires[:3])], 0.5),
            (lambda: [FadeIn(srv, lag_ratio=0.2), Create(wires[3:6]), FadeIn(token),
                      FadeIn(tags[2])], 0.6),
            (lambda: [FadeIn(db), FadeIn(idx), Create(wires[9:]), FadeIn(tags[4])], 0.5),
            (lambda: [FadeIn(cache), FadeIn(cache_t), Create(wires[6:9]), FadeIn(tags[3])], 0.5),
        ])
        self.remove(self.cover)

    def b38(self):
        frames, values = self.build_meters([
            Meter("users", "users", 2000),
            Meter("rps", "requests / sec", 500),
            Meter("wait", "wait", 4000, "ms"),
        ], color_by="wait")
        flow = VGroup(*[w.copy().set_stroke(GREEN, 3) for w in self.arch_wires])
        self.seq([
            (lambda: [FadeIn(frames), FadeIn(values)], 0.4),
            (lambda: self.meters_to(users=10000, rps=2500, wait=40) + [Create(flow, lag_ratio=0.05)], 1.6),
            (lambda: FadeOut(flow), 0.4),
        ])

    def b39(self):
        others = VGroup(*[m for m in self.arch if m is not self.arch_db])
        self.seq([
            (lambda: others.animate.set_opacity(0.2), 0.6),
            (lambda: self.arch_db.animate.scale(1.15), 0.35),
            (lambda: self.arch_db.animate.scale(1 / 1.15), 0.35),
            (lambda: self.arch_db.animate.scale(1.15), 0.35),
            (lambda: self.arch_db.animate.scale(1 / 1.15), 0.35),
        ])

    def b40(self):
        x = cross(self.arch_db[1], size=0.45)
        self.seq([
            (lambda: [Create(x), self.arch_db.animate.set_opacity(0.5)], 0.5),
            (lambda: [self.arch_wires.animate.set_opacity(1).set_stroke(RED)]
             + self.meters_to(wait=30000), 0.8),
            (lambda: Indicate(x, color=RED), 0.5),
        ])
        self.dead = x

    def b41(self):
        panel = Rectangle(width=14.4, height=6.9, stroke_width=0, fill_color=BG,
                          fill_opacity=1).move_to(UP * 0.35)
        a = cylinder("database", TEAL, w=1.3, h=1.0).move_to([-1.9, 0.3, 0])
        b = cylinder("copy", TEAL, w=1.3, h=1.0).move_to([1.9, 0.3, 0])
        q = mono("?", YELLOW, 48).move_to([0, 0.3, 0])
        nxt = Text("Next · Episode 2", font=SERIF, font_size=40, color=INK).move_to([0, 2.2, 0])
        self.add(panel)
        panel.set_opacity(0)
        self.subs_front()
        self.seq([
            (lambda: [panel.animate.set_fill(opacity=1), FadeOut(self.meter_frames),
                      FadeOut(self.meter_values)], 0.5),
            (lambda: [FadeIn(a, shift=RIGHT * 0.3), FadeIn(b, shift=LEFT * 0.3)], 0.7),
            (lambda: FadeIn(q, scale=1.5), 0.4),
            (lambda: Write(nxt), 0.9),
        ])
