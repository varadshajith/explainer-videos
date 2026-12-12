"""Episode 1, Part 9: Caching, and the math of hits."""

import numpy as np
from manim import (
    DOWN, LEFT, RIGHT, UP, Arc, Arrow, Create, DashedLine, Dot, FadeIn, FadeOut,
    Flash, Indicate, Line, Rectangle, Rotate, RoundedRectangle, VGroup, VMobject,
    ValueTracker, Write, linear,
)

from kit.icons import badge, cache_box, card, cylinder, label, mono, server, text
from kit.look import BG, BLUE, DIM, GREEN, GREY, INK, ORANGE, PANEL, RED, SERIF, TEAL, YELLOW
from kit.scene import EpisodeScene, Meter


def point(x, y):
    return np.array([x, y, 0.0])


CACHE = point(2.3, 1.6)
DATABASE = point(5.0, -0.3)
PANEL_CENTER = point(-3.45, -1.85)
CACHE_IN = point(1.65, 1.62)
CACHE_OUT = point(1.65, 1.15)
DB_IN = point(4.23, -0.14)
DB_OUT = point(4.23, -0.49)
SERVER_CACHE = point(0.36, 1.2)
SERVER_DB = point(0.36, 0.18)
SERVER_RETURN = point(0.36, -0.22)
TRAFFIC_IN = point(-3.72, 1.06)
TRAFFIC_OUT = point(-2.26, 1.06)
READS = 2500
CORES = 8
CPU_SECONDS_PER_READ = 0.003


def database_busy(reads):
    return 100 * reads * CPU_SECONDS_PER_READ / CORES


def arrow(start, end, color=DIM, width=2.4):
    return Arrow(start, end, buff=0, stroke_width=width, tip_length=0.13, color=color)


def panel(width=5.2, height=1.85):
    return RoundedRectangle(
        width=width, height=height, corner_radius=0.12, stroke_color=DIM,
        stroke_width=1.6, fill_color=PANEL, fill_opacity=1,
    ).move_to(PANEL_CENTER)


def key_card(key, slot):
    return card(key, YELLOW, 10).scale(0.72).move_to(slot)


def recap(number, text, y):
    return VGroup(badge(number), label(text, INK, 19)).arrange(
        RIGHT, buff=0.16,
    ).move_to(point(-5.85, y), aligned_edge=LEFT)


class Part(EpisodeScene):
    def b00(self):
        racks = server("server")
        self.servers = VGroup(*[
            VGroup(*racks[:3]).copy().scale(0.37).move_to(point(x, y))
            for y in (1.57, 1.06, 0.55, 0.04)
            for x in (-1.96, -1.13, -0.30)
        ])
        self.server_label = label("12 servers", BLUE, 17).move_to(point(-1.13, 2.02))
        self.db = cylinder("database", ORANGE, w=1.37, h=0.92)
        self.db.shift(DATABASE - self.db[1].get_center())
        self.db_lane = arrow(SERVER_DB, DB_IN)
        self.db_return = arrow(DB_OUT, SERVER_RETURN)
        frames, values = self.build_meters([
            Meter("reads", "reads/s", READS),
            Meter("hits", "hit rate", 0, "pct"),
            Meter("busy", "db busy", database_busy(READS), "pct"),
        ])
        self.hit_frame = frames[1].set_opacity(0)
        self.hit_opacity = ValueTracker(0)
        meter_opacity = ValueTracker(0)
        for value, opacity in zip(values, (meter_opacity, self.hit_opacity, meter_opacity)):
            value.add_updater(lambda mob, opacity=opacity: mob.set_opacity(opacity.get_value()))
        self.add(frames, values)
        self.seq([
            (lambda: FadeIn(VGroup(self.servers, self.server_label, self.db, self.db_lane)), 0.75),
            (lambda: [FadeIn(frames), meter_opacity.animate.set_value(1)], 0.45),
            (lambda: Indicate(self.db[5], color=ORANGE, scale_factor=1.09), 0.7),
        ])

    def b01(self):
        self.cache = cache_box()
        self.cache.shift(CACHE - self.cache[1].get_center())
        self.cache_lane = arrow(SERVER_CACHE, CACHE_IN)
        self.cache_return = arrow(CACHE_OUT, SERVER_CACHE + DOWN * 0.37)
        self.seq([
            (lambda: [FadeIn(self.cache, scale=0.8), Create(self.cache_lane)], 0.85),
            (lambda: Indicate(self.cache[-1], color=YELLOW, scale_factor=1.17), 0.5),
        ])

    def b02(self):
        backdrop = Rectangle(width=13.8, height=6.9, stroke_width=0,
                             fill_color=BG, fill_opacity=1).move_to(point(0, 0.28))
        title = text("Caching, and the math of hits", INK, 46, SERIF)
        kicker = text("Episode 1 · Part 9", YELLOW, 25, SERIF)
        title_card = VGroup(title, kicker).arrange(DOWN, buff=0.26).move_to(point(0, 0.4))
        corner = text("Episode 1 · Part 9", GREY, 20, SERIF)
        corner.move_to(point(-6.45, 3.36), aligned_edge=LEFT)
        self.pin(corner)
        self.seq([
            (lambda: FadeIn(backdrop), 0.3),
            (lambda: [FadeIn(kicker), Write(title)], 1.25),
            (lambda: [FadeOut(backdrop), FadeOut(title_card), FadeIn(corner)], 0.65),
        ])

    def b03(self):
        self.memory = label("in memory", YELLOW, 16).move_to(CACHE + UP * 0.76)
        self.chat42 = key_card("chat:42", CACHE + UP * 0.16)
        self.chat7 = key_card("chat:7", CACHE + DOWN * 0.15)
        self.seq([
            (lambda: [FadeOut(self.cache[-1]), FadeIn(self.memory)], 0.4),
            (lambda: FadeIn(VGroup(self.chat42, self.chat7), lag_ratio=0.3, shift=UP * 0.12), 0.75),
        ])

    def b04(self):
        key = mono('"chat:42:latest"', YELLOW, 24).move_to(PANEL_CENTER + UP * 0.56)
        rows = VGroup(*[
            VGroup(Dot(radius=0.045, color=BLUE),
                   Line(LEFT * length / 2, RIGHT * length / 2, color=TEAL, stroke_width=2.5))
            .arrange(RIGHT, buff=0.13)
            for length in (2.3, 3.35, 1.72)
        ]).arrange(DOWN, aligned_edge=LEFT, buff=0.15).move_to(PANEL_CENTER + DOWN * 0.22)
        frame = panel()
        self.messages = VGroup(frame, key, rows)
        leader = DashedLine(point(1.72, 1.35), frame.get_corner(UP + RIGHT),
                            color=YELLOW, stroke_width=1.5)
        self.seq([
            (lambda: [Indicate(self.chat42, color=YELLOW), Create(leader)], 0.6),
            (lambda: [FadeOut(self.memory), self.zoom_to(point(-2.20, -0.20), width=11.55)], 0.7),
            (lambda: [FadeIn(frame), FadeIn(key), Create(rows, lag_ratio=0.2)], 0.85),
            (lambda: FadeOut(leader), 0.35),
        ])

    def b05(self):
        query = card("GET", YELLOW, 14)
        answer = card("hit", GREEN, 14)
        latency = mono("hit  0.5 ms", GREEN, 24).move_to(PANEL_CENTER)
        self.hit_label = latency
        self.seq([
            (lambda: [FadeOut(self.messages), self.zoom_reset()], 0.6),
            (lambda: [FadeIn(self.memory), self.travel(query, SERVER_CACHE, CACHE_IN)], 0.7),
            (lambda: [FadeOut(query), Flash(CACHE_IN, color=GREEN, flash_radius=0.22,
                                           line_length=0.12), FadeIn(latency)], 0.35),
            (lambda: [Create(self.cache_return),
                      self.travel(answer, CACHE_OUT, SERVER_CACHE + DOWN * 0.37)], 0.65),
            (lambda: FadeOut(answer), 0.35),
        ])

    def b06(self):
        query = card("GET", YELLOW, 14)
        miss = card("miss", RED, 14).move_to(point(1.67, 0.53))
        lookup = card("GET", RED, 14)
        response = card("rows", TEAL, 14)
        latency = mono("db read  ~5 ms", RED, 24).move_to(PANEL_CENTER)
        self.miss_label = latency
        self.chat18 = key_card("chat:18", CACHE + DOWN * 0.43)
        copy = card("copy", YELLOW, 12)
        self.seq([
            (lambda: [FadeOut(self.hit_label), self.travel(query, SERVER_CACHE, CACHE_IN)], 0.6),
            (lambda: [FadeOut(query), FadeIn(miss), FadeIn(latency)], 0.35),
            (lambda: self.travel(lookup, SERVER_DB, DB_IN), 0.65),
            (lambda: [FadeOut(lookup), Create(self.db_return),
                      self.travel(response, DB_OUT, SERVER_RETURN)], 0.7),
            (lambda: [FadeOut(miss), FadeOut(response),
                      self.travel(copy, SERVER_CACHE, CACHE_IN)], 0.65),
            (lambda: [FadeOut(copy), FadeIn(self.chat18, shift=DOWN * 0.12)], 0.4),
        ])

    def b07(self):
        self.pattern = mono("cache-aside", YELLOW, 23).move_to(PANEL_CENTER)
        routes = [self.cache_lane, self.db_lane, self.db_return, self.cache_return]
        self.seq([
            (lambda: [FadeOut(self.miss_label), Write(self.pattern)], 0.6),
            *[
                (lambda route=route, color=color: Indicate(route, color=color, scale_factor=1), 0.38)
                for route, color in zip(routes, (YELLOW, RED, TEAL, YELLOW))
            ],
        ])

    def b08(self):
        self.seq([
            (lambda: [FadeOut(self.pattern), self.hit_frame.animate.set_opacity(1),
                      self.hit_opacity.animate.set_value(1)], 0.65),
            (lambda: Indicate(self.hit_frame[0], color=YELLOW, scale_factor=1.02), 0.6),
        ])

    def b09(self):
        frame = panel(width=6.1)
        title = label("average read time", GREY, 16).move_to(PANEL_CENTER + UP * 0.52)
        formula = VGroup(mono("hit × 0.5 ms", GREEN, 20), mono("+", INK, 20),
                         mono("miss × (0.5 + 5) ms", RED, 20))
        formula.arrange(RIGHT, buff=0.18)
        if formula.width > frame.width - 0.40:
            formula.scale_to_fit_width(frame.width - 0.40)
        formula.move_to(PANEL_CENTER + DOWN * 0.13)
        self.formula = VGroup(frame, title, formula)
        self.seq([
            (lambda: [FadeIn(frame), FadeIn(title)], 0.4),
            (lambda: Write(formula[0]), 0.7),
            (lambda: Write(VGroup(formula[1], formula[2])), 0.9),
        ])

    def b10(self):
        frame = panel()
        headers = VGroup(mono("hit rate", GREY, 16).move_to(point(-4.53, -1.2)),
                         mono("avg read", GREY, 16).move_to(point(-2.30, -1.2)))
        rows = [
            VGroup(mono(hit, GREEN, 20).move_to(point(-4.53, y)),
                   mono(latency, INK, 20).move_to(point(-2.30, y)))
            for y, hit, latency in (
                (-1.63, "50%", "3.0 ms"), (-2.04, "90%", "1.0 ms"), (-2.45, "99%", "0.55 ms"),
            )
        ]
        self.latency_table = VGroup(frame, headers, *rows)
        self.seq([
            (lambda: [FadeOut(self.formula), FadeIn(frame), FadeIn(headers)], 0.55),
            *[(lambda row=row: FadeIn(row, shift=UP * 0.1), 0.6) for row in rows],
        ])

    def b11(self):
        self.miss_lane_label = mono("misses only", RED, 17).move_to(point(2.82, -0.42))
        dots, flow = self.stream([SERVER_DB, DB_IN], 9, RED)
        self.seq([
            (lambda: [FadeOut(self.latency_table), FadeIn(self.miss_lane_label),
                      self.db_lane.animate.set_color(RED)], 0.55),
            (lambda: flow, 1.65),
            (lambda: FadeOut(dots), 0.3),
        ])

    def b12(self):
        frame = panel()
        heading = mono("db reads = miss × 2,500", GREY, 19).move_to(PANEL_CENTER + UP * 0.57)
        db_reads = mono("2,500/s", RED, 32).move_to(PANEL_CENTER + DOWN * 0.12)
        half = mono("1,250/s", ORANGE, 32).move_to(db_reads)
        tenth = mono("250/s", GREEN, 32).move_to(db_reads)
        self.seq([
            (lambda: [FadeIn(VGroup(frame, heading, db_reads)), FadeOut(self.miss_lane_label)], 0.5),
            (lambda: [FadeOut(db_reads), FadeIn(half)]
             + self.meters_to(hits=50, busy=database_busy(1250)), 0.85),
            (lambda: [FadeOut(half), FadeIn(tenth), *self.database_color(TEAL),
                      self.db_lane.animate.set_color(DIM)]
             + self.meters_to(hits=90, busy=database_busy(250)), 0.85),
        ])
        self.load_math = VGroup(frame, heading, tenth)

    def database_color(self, color):
        return [self.db[2:6].animate.set_stroke(color), self.db[6].animate.set_color(color)]

    def b13(self):
        origin = point(-5.32, -2.40)
        x_axis = arrow(origin, origin + RIGHT * 3.86)
        y_axis = arrow(origin, origin + UP * 1.33)

        def cliff(busy):
            wait = busy / (1 - busy)
            return origin + RIGHT * (3.66 * busy) + UP * (1.02 * wait / 24)

        curve = VMobject(color=YELLOW, stroke_width=3)
        curve.set_points_smoothly([cliff(busy) for busy in np.linspace(0, 0.96, 72)])
        safe = Rectangle(width=3.66 * 0.70, height=1.04, stroke_width=0,
                         fill_color=GREEN, fill_opacity=0.12)
        safe.move_to(origin, aligned_edge=DOWN + LEFT)
        danger = Rectangle(width=3.66 * 0.10, height=1.04, stroke_width=0,
                           fill_color=RED, fill_opacity=0.18)
        danger.move_to(origin + RIGHT * (3.66 * 0.9), aligned_edge=DOWN + LEFT)
        captions = VGroup(mono("wait in line", GREY, 14).move_to(point(-5.27, -1.00)),
                          mono("busy %", GREY, 14).move_to(point(-1.88, -2.69)),
                          mono("94%", ORANGE, 15).move_to(point(-1.60, -1.45)),
                          mono("9%", GREEN, 15).move_to(point(-4.99, -2.12)))
        busy = ValueTracker(0.94)
        dot = Dot(cliff(0.94), color=ORANGE, radius=0.078)
        dot.add_updater(lambda mob: mob.move_to(cliff(busy.get_value())))
        self.cliff = VGroup(safe, danger, x_axis, y_axis, curve, captions, dot)
        self.seq([
            (lambda: [FadeOut(self.load_math), Create(x_axis), Create(y_axis), FadeIn(captions)], 0.55),
            (lambda: [FadeIn(safe), FadeIn(danger), Create(curve), FadeIn(dot)], 0.8),
            (lambda: busy.animate.set_value(0.09), 0.75),
            (lambda: dot.animate.set_color(GREEN), 0.25),
        ])

    def b14(self):
        self.shade = Rectangle(width=13.8, height=6.85, stroke_width=0,
                               fill_color=BG, fill_opacity=0.86).move_to(point(0, 0.27))
        self.question = text("90% → 99%: ?", YELLOW, 49, SERIF)
        self.seq([
            (lambda: [FadeOut(self.cliff), FadeIn(self.shade)], 0.55),
            (lambda: Write(self.question), 0.95),
        ])

    def b15(self):
        left = point(-5.62, -1.90)
        bar = Rectangle(width=3.65, height=0.29, stroke_width=0,
                        fill_color=ORANGE, fill_opacity=1).move_to(left, aligned_edge=LEFT)
        tenth = bar.copy().stretch(0.1, dim=0, about_point=left).set_fill(GREEN)
        before = mono("250/s", ORANGE, 18).move_to(point(-5.10, -1.48))
        after = mono("25/s", GREEN, 18).move_to(before)
        percent = mono("9%", GREY, 23).move_to(point(-1.50, -1.94))
        strike = Line(percent.get_left() + LEFT * 0.08, percent.get_right() + RIGHT * 0.08,
                      color=RED, stroke_width=3).rotate(0.25)
        times = mono("10×", GREEN, 31).move_to(point(-1.48, -2.47))
        self.answer = VGroup(bar, after, percent, strike, times)
        self.seq([
            (lambda: [FadeOut(self.shade), FadeOut(self.question), Create(bar), FadeIn(before),
                      FadeIn(percent)], 0.65),
            (lambda: [bar.animate.become(tenth), FadeOut(before), FadeIn(after)]
             + self.meters_to(hits=99, busy=database_busy(25)), 0.95),
            (lambda: [Create(strike), Write(times)], 0.7),
        ])

    def b16(self):
        self.misses = VGroup(label("think in misses", YELLOW, 23), mono("10% → 1%", INK, 30))
        self.misses.arrange(DOWN, buff=0.26).move_to(PANEL_CENTER)
        self.seq([
            (lambda: [FadeOut(self.answer), FadeIn(self.misses[0])], 0.55),
            (lambda: Write(self.misses[1]), 0.7),
        ])

    def b17(self):
        self.chat_ticks = VGroup(*[
            Line(point(-5.9 + 0.061 * i, -2.35), point(-5.9 + 0.061 * i, -2.15),
                 color=GREY, stroke_width=1.5)
            for i in range(81)
        ])
        self.population = mono("2,000,000 chats", INK, 23).move_to(point(-3.45, -1.50))
        self.seq([
            (lambda: [FadeOut(self.misses), FadeIn(self.population)], 0.5),
            (lambda: Create(self.chat_ticks, lag_ratio=0.018), 1.1),
        ])

    def b18(self):
        # Four of the 80 bars mark the hottest 5%; heights show the skew.
        hot_heights = np.array([1.34, 0.98, 0.73, 0.55])
        tail_weights = np.exp(-np.arange(76) / 8) + 0.12
        tail_heights = hot_heights.sum() / 9 * tail_weights / tail_weights.sum()
        self.chat_bars = VGroup(*[
            Rectangle(width=0.038, height=height + 0.032, stroke_width=0,
                      fill_color=BLUE, fill_opacity=0.9)
            .move_to(point(-5.96 + 0.064 * i, -2.64), aligned_edge=DOWN)
            for i, height in enumerate(np.concatenate((hot_heights, tail_heights)))
        ])
        self.tail_axis = Line(point(-6.03, -2.64), point(-0.84, -2.64),
                              color=DIM, stroke_width=1.5)
        self.seq([
            (lambda: [FadeOut(self.chat_ticks), self.population.animate.shift(UP * 0.35)], 0.45),
            (lambda: [Create(self.tail_axis), FadeIn(self.chat_bars, lag_ratio=0.023, shift=UP * 0.1)], 1.35),
        ])

    def b19(self):
        self.hot = VGroup(*self.chat_bars[:4])
        self.hot_caption = VGroup(mono("hottest 5%", YELLOW, 18), mono("~90% of reads", YELLOW, 22))
        self.hot_caption.arrange(DOWN, aligned_edge=LEFT, buff=0.12).move_to(point(-4.95, -1.77), aligned_edge=LEFT)
        leader = Line(point(-5.68, -1.79), point(-5.10, -1.79), color=YELLOW, stroke_width=1.7)
        self.hot_caption.add(leader)
        self.seq([
            (lambda: [self.hot.animate.set_fill(YELLOW, opacity=1), Create(leader)], 0.65),
            (lambda: FadeIn(VGroup(*self.hot_caption[:2])), 0.55),
            (lambda: Flash(point(-5.86, -1.3), color=YELLOW, flash_radius=0.22,
                           line_length=0.12), 0.55),
        ])

    def b20(self):
        slice_copy = self.hot.copy().scale(0.65)
        self.size_math = mono("100,000 × 20 KB ≈ 2 GB", YELLOW, 22).move_to(PANEL_CENTER)
        self.size_label = mono("2 GB", YELLOW, 17).move_to(point(3.34, 1.63))
        self.seq([
            (lambda: self.travel(slice_copy, self.hot.get_center(), CACHE_IN), 1.05),
            (lambda: [FadeOut(slice_copy), FadeOut(self.population), FadeOut(self.chat_bars),
                      FadeOut(self.hot_caption), FadeOut(self.tail_axis), FadeIn(self.size_label)], 0.55),
            (lambda: Write(self.size_math), 0.7),
        ])

    def b21(self):
        cache_price = VGroup(label("4 GB cache", YELLOW, 17),
                             mono("Rs 3,000 / month", YELLOW, 20))
        cache_price.arrange(DOWN, buff=0.15).move_to(point(-3.8, -1.95))
        db_price = VGroup(label("database upgrade", ORANGE, 19),
                          mono("≈ Rs 30,000 / month", ORANGE, 25))
        db_price.arrange(DOWN, buff=0.15).move_to(point(3.85, -1.95))
        strike = Line(db_price.get_corner(DOWN + LEFT), db_price.get_corner(UP + RIGHT),
                      color=RED, stroke_width=4)
        self.prices = VGroup(cache_price, db_price, strike)
        self.seq([
            (lambda: [FadeOut(self.size_math), FadeOut(self.size_label), FadeIn(cache_price)], 0.7),
            (lambda: FadeIn(db_price, scale=0.82), 0.6),
            (lambda: Create(strike), 0.55),
        ])

    def b22(self):
        write = card("write", GREEN, 14)
        query = card("GET", YELLOW, 14)
        db_read = card("miss", RED, 14)
        fresh = card("fresh", TEAL, 14)
        refill = card("copy", YELLOW, 12)
        delete = arrow(point(3.85, 0.73), point(2.84, 1.48), RED)
        delete_label = mono("delete key", RED, 16).move_to(point(3.84, 1.27))
        self.invalidation = VGroup(delete, delete_label)
        self.seq([
            (lambda: [FadeOut(self.prices), self.travel(write, SERVER_DB, DB_IN)], 0.65),
            (lambda: [FadeOut(write), Create(delete), FadeIn(delete_label)], 0.4),
            (lambda: [FadeOut(self.chat42, scale=0.5), self.travel(query, SERVER_CACHE, CACHE_IN)], 0.55),
            (lambda: [FadeOut(query), self.travel(db_read, SERVER_DB, DB_IN)], 0.6),
            (lambda: [FadeOut(db_read), self.travel(fresh, DB_OUT, SERVER_RETURN)], 0.6),
            (lambda: [FadeOut(fresh), self.travel(refill, SERVER_CACHE, CACHE_IN)], 0.55),
            (lambda: [FadeOut(refill), FadeIn(self.chat42, shift=DOWN * 0.10)], 0.35),
        ])

    def b23(self):
        self.part11 = VGroup(badge(11, YELLOW), label("Part 11", YELLOW, 15))
        self.part11.arrange(RIGHT, buff=0.12).move_to(point(3.8, 1.84))
        self.seq([
            (lambda: FadeIn(self.part11, shift=UP * 0.12), 0.55),
            (lambda: Indicate(self.invalidation[1], color=RED, scale_factor=1.07), 0.6),
        ])

    def b24(self):
        self.seq([
            (lambda: [FadeOut(self.part11), FadeOut(self.invalidation),
                      Flash(CACHE, color=YELLOW, flash_radius=0.66, line_length=0.16)], 0.65),
            (lambda: FadeOut(VGroup(self.chat42, self.chat7, self.chat18),
                             lag_ratio=0.12, scale=0.45), 0.6),
        ])

    def b25(self):
        self.overload = mono("2,500/s → database", RED, 25).move_to(PANEL_CENTER)
        self.waiting = VGroup(*[
            RoundedRectangle(width=0.16, height=0.13, corner_radius=0.025,
                             stroke_width=0, fill_color=RED, fill_opacity=0.88)
            .move_to(point(4.13 - (i % 6) * 0.20, 0.16 + (i // 6) * 0.16))
            for i in range(12)
        ])
        dots, flood = self.stream([SERVER_DB, DB_IN], 22, RED, radius=0.06)
        self.seq([
            (lambda: [FadeIn(self.overload), self.db_lane.animate.set_stroke(color=RED, width=5),
                      *self.database_color(ORANGE)] + self.meters_to(hits=0, busy=database_busy(READS)), 0.65),
            (lambda: [flood, FadeIn(self.waiting, lag_ratio=0.24), *self.meters_to(busy=100)], 1.55),
            (lambda: FadeOut(dots), 0.35),
        ])

    def b26(self):
        center = PANEL_CENTER
        self.retry_loop = VGroup(*[
            Arc(radius=0.77, start_angle=start, angle=2.35, arc_center=center,
                color=RED, stroke_width=3).add_tip(tip_length=0.16)
            for start in (0.39, 0.39 + np.pi)
        ])
        self.retry_labels = VGroup(mono("slow", ORANGE, 20).move_to(center + LEFT * 1.43),
                                   mono("retry", RED, 20).move_to(center + RIGHT * 1.43))
        self.seq([
            (lambda: [FadeOut(self.overload), Create(self.retry_loop), FadeIn(self.retry_labels),
                      *self.database_color(RED)], 0.6),
            (lambda: Rotate(self.retry_loop, angle=-np.pi, about_point=center, rate_func=linear), 0.8),
            (lambda: Rotate(self.retry_loop, angle=-2 * np.pi, about_point=center, rate_func=linear), 0.55),
        ])

    def b27(self):
        title = text("cold cache", RED, 35, SERIF).move_to(PANEL_CENTER)
        chain = VGroup(*[
            RoundedRectangle(width=0.53, height=0.24, corner_radius=0.11,
                             stroke_color=ORANGE, stroke_width=2)
            .move_to(point(2.95 + i * 0.31, 1.22 - i * 0.27)).rotate(-0.72)
            for i in range(5)
        ])
        self.cold_cache = VGroup(title, chain)
        self.seq([
            (lambda: [FadeOut(self.retry_loop), FadeOut(self.retry_labels), Write(title)], 0.65),
            (lambda: Create(chain, lag_ratio=0.21), 0.75),
        ])

    def b28(self):
        self.gate = Line(point(-2.94, 0.83), point(-2.94, 1.29), color=ORANGE, stroke_width=4)
        self.traffic = arrow(TRAFFIC_IN, TRAFFIC_OUT, YELLOW, 1.5)
        self.warm_label = mono("preload hot keys", YELLOW, 23).move_to(PANEL_CENTER)
        self.seq([
            (lambda: [FadeOut(self.cold_cache), FadeOut(self.waiting), FadeIn(self.gate), Write(self.warm_label),
                      self.db_lane.animate.set_stroke(color=DIM, width=2.4)]
             + self.meters_to(reads=0, busy=0), 0.55),
            (lambda: FadeIn(VGroup(self.chat42, self.chat7, self.chat18),
                            lag_ratio=0.38, shift=DOWN * 0.18), 0.85),
            (lambda: [FadeOut(self.gate), Create(self.traffic)]
             + self.meters_to(reads=250, busy=database_busy(250)), 0.55),
            (lambda: [self.traffic.animate.set_stroke(width=3)]
             + self.meters_to(reads=750, busy=database_busy(750)), 0.55),
            (lambda: [self.traffic.animate.set_stroke(width=5)]
             + self.meters_to(reads=1500, busy=database_busy(1500)), 0.55),
        ])

    def b29(self):
        under = mono("db busy < 70%", GREEN, 24).move_to(PANEL_CENTER)
        self.safe_label = under
        self.seq([
            (lambda: [FadeOut(self.warm_label), FadeIn(under), *self.database_color(TEAL)]
             + self.meters_to(hits=50, reads=2000, busy=database_busy(1000)), 0.75),
            (lambda: [self.traffic.animate.set_stroke(width=7)]
             + self.meters_to(hits=90, reads=READS, busy=database_busy(250)), 0.9),
        ])

    def b30(self):
        self.costs = VGroup(*[
            VGroup(badge(i, ORANGE), label(text, INK, 18)).arrange(RIGHT, buff=0.17)
            .move_to(point(-5.85, y), aligned_edge=LEFT)
            for i, y, text in (
                (1, -1.15, "one more machine"),
                (2, -1.78, "can be stale"),
                (3, -2.41, "database depends on it"),
            )
        ])
        self.seq([
            (lambda: [FadeOut(self.safe_label), FadeIn(self.costs, lag_ratio=0.36, shift=RIGHT * 0.12)], 1.6),
        ])

    def b31(self):
        once = card("read once", BLUE, 17).move_to(point(-5.0, -1.70))
        exit_arrow = arrow(point(-4.27, -1.70), point(-3.30, -1.70), BLUE)
        bank = self.bank_icon()
        exact = label("must be exact", GREEN, 18).move_to(point(-1.25, -2.45))
        self.exceptions = VGroup(once, exit_arrow, bank, exact)
        self.seq([
            (lambda: [FadeOut(self.costs), FadeIn(once), Create(exit_arrow)], 0.7),
            (lambda: [Create(bank), FadeIn(exact)], 0.8),
        ])

    def bank_icon(self):
        center = point(-1.25, -1.63)
        roof = VMobject(color=GREEN, stroke_width=2.4)
        roof.set_points_as_corners([
            center + point(-0.48, 0.16), center + point(0, 0.44),
            center + point(0.48, 0.16), center + point(-0.48, 0.16),
        ])
        columns = VGroup(*[
            Line(center + point(x, -0.21), center + point(x, 0.06),
                 color=GREEN, stroke_width=3)
            for x in (-0.29, 0, 0.29)
        ])
        base = Line(center + point(-0.51, -0.30), center + point(0.51, -0.30),
                    color=GREEN, stroke_width=2.4)
        return VGroup(roof, columns, base)

    def b32(self):
        self.recap1 = recap(1, "Check the cache · fill on a miss", -0.92)
        self.seq([
            (lambda: [FadeOut(self.exceptions), FadeIn(self.recap1, shift=RIGHT * 0.16)], 0.75),
            (lambda: Indicate(self.cache[5], color=YELLOW, scale_factor=1.04), 0.55),
        ])

    def b33(self):
        self.recap2 = recap(2, "Think in misses · 10× less db work", -1.51)
        self.seq([
            (lambda: FadeIn(self.recap2, shift=RIGHT * 0.16), 0.7),
            (lambda: Indicate(self.recap2[0], color=YELLOW, scale_factor=1.12), 0.5),
        ])

    def b34(self):
        self.recap3 = recap(3, "Hot chats get most reads", -2.10)
        self.recap4 = recap(4, "Warm a cold cache first", -2.69)
        self.seq([
            (lambda: FadeIn(self.recap3, shift=RIGHT * 0.16), 0.65),
            (lambda: FadeIn(self.recap4, shift=RIGHT * 0.16), 0.65),
        ])

    def b35(self):
        full = VGroup(*[
            RoundedRectangle(width=0.35, height=0.11, corner_radius=0.024,
                             stroke_width=0, fill_color=YELLOW, fill_opacity=1)
            .move_to(CACHE + point(x, y))
            for y in (0.25, 0.07, -0.11, -0.29)
            for x in (-0.23, 0.23)
        ])
        ejected = key_card("chat:7", CACHE + DOWN * 0.15)
        next_title = text("Next · Part 10", INK, 37, SERIF)
        next_title.move_to(PANEL_CENTER + UP * 0.22)
        self.seq([
            (lambda: [FadeOut(VGroup(self.recap1, self.recap2, self.recap3, self.recap4,
                                     self.chat42, self.chat7, self.chat18)),
                      FadeIn(full, lag_ratio=0.13, shift=DOWN * 0.1)], 0.9),
            (lambda: self.travel(ejected, CACHE + RIGHT * 0.34, point(3.53, 1.60)), 0.7),
            (lambda: [FadeOut(ejected, shift=RIGHT * 0.24), Write(next_title)], 0.85),
        ])
