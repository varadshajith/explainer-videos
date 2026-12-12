"""Episode 1, Part 10: eviction, expiry, and cache stampedes."""

import numpy as np
from manim import (
    DOWN, LEFT, RIGHT, UP, Arrow, Circle, Create, Dot, FadeIn,
    FadeOut, Flash, Indicate, LaggedStart, Line, Rectangle, ReplacementTransform,
    Rotate, RoundedRectangle, Text, VGroup, VMobject, ValueTracker, Write,
)

from kit.icons import badge, card, cross, cylinder, link, mono, server
from kit.look import BG, BLUE, DIM, GREEN, GREY, INK, ORANGE, PANEL, RED, SERIF, TEAL, YELLOW
from kit.scene import EpisodeScene, Meter

CACHE = np.array([0.5, 0, 0])
CACHE_IN = np.array([-1.66, 0, 0])
CACHE_OUT = np.array([2.66, 0, 0])
DB = np.array([5.0, 0, 0])
DB_IN = np.array([4.4, 0, 0])
SERVERS = [np.array([-4.25, y, 0]) for y in (1.15, 0, -1.15)]
ROW = [np.array([x, 0, 0]) for x in np.linspace(-1.27, 2.27, 8)]
TOTAL_READS, BASE_HITS, BASE_READS, CACHE_GB = 2500, 90, 250, 4
POLLUTED_HITS, POLLUTED_READS = 40, 1500
SIZE_CURVE = ((1, 75), (2, 90), (4, 94), (8, 96))


class Part(EpisodeScene):
    def caption(self, text, color=GREY, y=1.76, size=19):
        return mono(text, color, size).move_to([CACHE[0], y, 0])

    def key(self, name, color, point):
        body = RoundedRectangle(
            width=0.46, height=0.48, corner_radius=0.06, stroke_width=1.7,
            stroke_color=color, fill_color=PANEL, fill_opacity=1,
        ).move_to(point)
        return VGroup(body, mono(name, color, 11).move_to(body))

    def row(self, names, colors):
        return [self.key(name, color, pos) for name, color, pos in zip(names, colors, ROW)]

    def overlay(self):
        return Rectangle(
            width=13.7, height=5.8, stroke_width=0, fill_color=BG, fill_opacity=1,
        ).move_to(DOWN * 0.08)

    def arrow(self, start, end, color, width=2.3):
        return Arrow(start, end, buff=0, color=color, stroke_width=width, tip_length=0.12)

    def clock(self, key, time):
        face = Circle(radius=0.105, stroke_width=1.5, stroke_color=TEAL)
        hand = Line(face.get_center(), UP * 0.065, color=TEAL, stroke_width=1.5)
        clock = VGroup(face, hand).move_to(key.get_top() + UP * 0.24)
        value = mono(time, TEAL, 10).next_to(clock, UP, buff=0.065)
        return VGroup(clock, value)

    def count(self, key, value, color=GREY):
        return mono(value, color, 12).next_to(key, UP, buff=0.13)

    def recap_item(self, number, text, color, x, y):
        return VGroup(badge(number, color), mono(text, INK, 19)).arrange(
            RIGHT, buff=0.16,
        ).move_to([x, y, 0], aligned_edge=LEFT)

    # Capacity and random eviction.
    def b00(self):
        self.servers = [server(f"server {i}", BLUE).scale(0.68).move_to(p)
                        for i, p in enumerate(SERVERS, 1)]
        self.db = cylinder("database", TEAL).move_to(DB)
        self.cache = RoundedRectangle(
            width=4.32, height=2.32, corner_radius=0.13, stroke_color=YELLOW,
            stroke_width=2.5, fill_color=PANEL, fill_opacity=1,
        ).move_to(CACHE)
        self.cache_label = mono("cache", YELLOW, 18).next_to(self.cache, DOWN, buff=0.13)
        self.links = VGroup(
            *[link(s[0].get_right(), CACHE_IN + UP * y) for s, y in
              zip(self.servers, (0.7, 0, -0.7))],
            link(CACHE_OUT, DB_IN, DIM, dashed=True),
        )
        frames, values = self.build_meters([
            Meter("hits", "hit rate (%)", BASE_HITS, "pct"),
            Meter("reads", "db reads/s", BASE_READS),
            Meter("used", "cache used (GB)", 1),
        ])
        self.load = ValueTracker(0.20)
        self.load_bar = self.add_cpu_bar(self.db, self.load, name="load")
        self.keys = self.row(
            ["big", "42", "16", "7", "18", "21", "58", "83"], [YELLOW] * 8,
        )
        for key in self.keys:
            key.shift(UP * 0.43)
        self.lower = [self.key(n, TEAL, p + DOWN * 0.38)
                      for n, p in zip(("70", "51", "61", "10", "15", "26", "71", "90"), ROW)]
        self.read_rate = mono(f"{TOTAL_READS:,} reads/s", GREEN, 16).move_to([-4.25, -1.75, 0])
        dots, reads = self.stream([self.servers[1][0].get_right(), CACHE_IN], 8, GREEN)
        self.seq([
            (lambda: [FadeIn(s) for s in self.servers] + [FadeIn(self.db),
                       Create(self.cache), FadeIn(self.cache_label), FadeIn(frames), FadeIn(values)], 0.8),
            (lambda: [Create(self.links), reads, FadeIn(self.read_rate), FadeIn(VGroup(*self.keys), lag_ratio=0.12)]
             + self.meters_to(used=3), 1.3),
        ])
        self.remove(*dots)

    def b01(self):
        # Ten equal units show the storage ratio without implying a 100x area.
        small = Rectangle(width=0.66, height=0.39, stroke_color=YELLOW)
        large = VGroup(*[Rectangle(width=0.66, height=0.39, stroke_color=TEAL)
                         for _ in range(10)]).arrange(RIGHT, buff=0)
        small.move_to([-3.75, -2.16, 0])
        large.move_to([1.0, -2.16, 0])
        labels = VGroup(
            mono("4 GB · ~200,000 chats", YELLOW, 17).next_to(small, DOWN, buff=0.15),
            mono("40 GB · 2 million chats", TEAL, 17).next_to(large, DOWN, buff=0.15),
        )
        self.capacity = VGroup(small, large, labels)
        self.seq([
            (lambda: [FadeOut(self.read_rate), Create(small), FadeIn(labels[0])], 0.55),
            (lambda: [Create(large, lag_ratio=0.08), FadeIn(labels[1])], 1.15),
        ])

    def b02(self):
        fresh = self.key("91", TEAL, ROW[-1] + DOWN * 0.38)
        self.full = self.caption("FULL", YELLOW)
        self.seq([
            (lambda: [FadeOut(self.capacity), FadeIn(VGroup(*self.lower), lag_ratio=0.14, shift=RIGHT * 0.28)]
             + self.meters_to(used=CACHE_GB), 0.9),
            (lambda: [FadeIn(self.full), Indicate(self.cache, color=ORANGE, scale_factor=1.02)], 0.45),
            (lambda: [FadeOut(self.lower[-1], shift=DOWN * 0.6),
                      FadeIn(fresh, shift=DOWN * 0.6)], 0.65),
        ])
        self.lower[-1] = fresh

    def b03(self):
        panel = self.overlay()
        title = Text("When the cache is full", font=SERIF, font_size=51, color=INK)
        subtitle = self.caption("Episode 1 · Part 10", YELLOW, y=-0.63, size=20).set_x(0)
        self.corner = Text("Episode 1 · Part 10", font=SERIF, font_size=21, color=GREY)
        self.corner.move_to([-6.65, 3.32, 0], aligned_edge=LEFT)
        self.pin(self.corner)
        self.seq([
            (lambda: [FadeIn(panel), FadeOut(self.full)], 0.35),
            (lambda: [Write(title), FadeIn(subtitle, shift=UP * 0.15)], 0.85),
            (lambda: [FadeOut(panel), FadeOut(title), FadeOut(subtitle), FadeIn(self.corner)], 0.45),
        ])

    def b04(self):
        self.policy = self.caption("random eviction", ORANGE)
        self.big = self.keys[0]
        self.seq([
            (lambda: FadeIn(self.policy), 0.35),
            (lambda: Flash(self.big, color=ORANGE, flash_radius=0.31, line_length=0.11), 0.6),
            (lambda: FadeOut(self.big, shift=DOWN * 0.76), 0.6),
        ])

    def b05(self):
        dropped = card("big group chat", YELLOW, size=15).move_to([-2.9, -2.1, 0])
        miss = self.caption("cache miss", RED, y=-1.94).set_x(3.6)
        packet = Dot(CACHE_OUT, color=RED, radius=0.08)
        self.seq([
            (lambda: [FadeIn(dropped, shift=DOWN * 0.2), FadeIn(miss)], 0.55),
            (lambda: self.travel(packet, CACHE_OUT, DB_IN), 0.65),
            (lambda: [FadeOut(packet), FadeOut(dropped), FadeOut(miss),
                      Flash(DB_IN, color=RED, flash_radius=0.23, line_length=0.12)], 0.48),
        ])

    # LRU and the lookup table.
    def b06(self):
        lru = self.caption("LRU", YELLOW, size=26)
        refill = self.key("big", YELLOW, ROW[0] + UP * 0.43)
        self.seq([
            (lambda: [ReplacementTransform(self.policy, lru), FadeIn(refill, shift=RIGHT * 0.2)], 0.6),
            (lambda: Indicate(self.cache, color=YELLOW, scale_factor=1.02), 0.52),
        ])
        self.policy = lru
        self.keys[0] = refill

    def b07(self):
        oldest = self.key("83", GREY, self.keys[-1].get_center())
        self.dust = mono("last used 3 h ago", GREY, 14).move_to([2.0, 0.91, 0])
        self.seq([
            (lambda: [ReplacementTransform(self.keys[-1], oldest), FadeIn(self.dust, shift=UP * 0.12)], 0.6),
            (lambda: Indicate(oldest, color=GREY), 0.6),
        ])
        self.keys[-1] = oldest

    def b08(self):
        self.question = self.caption("200,000 keys: which is oldest?", YELLOW, y=-2.05, size=24)
        self.dim = Rectangle(width=13.7, height=4.28, stroke_width=0, fill_color=BG,
                             fill_opacity=0.72).move_to(UP * 0.21)
        self.seq([
            (lambda: [FadeIn(self.dim), FadeIn(self.question, scale=0.92)], 0.65),
            (lambda: Indicate(self.question, color=YELLOW, scale_factor=1.06), 0.55),
        ])

    def b09(self):
        self.order = VGroup(
            mono("newest", YELLOW, 14).move_to([-1.16, -0.73, 0]),
            self.arrow(np.array([-0.59, -0.73, 0]), np.array([1.55, -0.73, 0]), DIM),
            mono("oldest", GREY, 14).move_to([2.0, -0.73, 0]),
        )
        self.seq([
            (lambda: [FadeOut(m) for m in (self.dim, self.question, self.dust, *self.lower)], 0.5),
            (lambda: [key.animate.move_to(pos) for key, pos in zip(self.keys, ROW)]
             + [FadeIn(self.order), self.zoom_to(CACHE + UP * 0.22 + LEFT * 0.1, width=7.9)], 0.95),
        ])

    def b10(self):
        hit = self.keys[3]
        tag = self.caption("hit: chat:7", GREEN, y=0.78, size=16)
        self.seq([
            (lambda: [FadeIn(tag), Indicate(hit, color=GREEN)], 0.55),
            (lambda: hit.animate.shift(UP * 0.42), 0.3),
            (lambda: [hit.animate.move_to(ROW[0] + UP * 0.42)]
             + [key.animate.move_to(ROW[i + 1]) for i, key in enumerate(self.keys[:3])], 0.68),
            (lambda: [hit.animate.move_to(ROW[0]), FadeOut(self.keys[-1], shift=DOWN * 0.62),
                      FadeOut(tag)], 0.45),
        ])
        self.keys = [hit, *self.keys[:3], *self.keys[4:-1]]

    def b11(self):
        slots = (0, 3, 5)
        entries = VGroup(*[card(f"chat:{self.keys[i][1].text}", BLUE, size=13) for i in slots])
        for entry, i in zip(entries, slots):
            entry.move_to(ROW[i] + UP * 1.06)
        lookup = self.caption("lookup table", BLUE, y=1.38, size=14)
        pointers = VGroup(*[self.arrow(entry.get_bottom(), self.keys[i].get_top(), BLUE)
                            for entry, i in zip(entries, slots)])
        fresh = self.key("91", GREY, ROW[-1])
        self.table = VGroup(entries, pointers, lookup)
        self.seq([
            (lambda: [FadeIn(entries), FadeIn(lookup), FadeIn(fresh)], 0.5),
            (lambda: Create(pointers, lag_ratio=0.25), 0.7),
            (lambda: Indicate(self.keys[0], color=BLUE), 0.45),
        ])
        self.keys.append(fresh)

    def b12(self):
        self.redis = self.caption("Redis · sample 5", BLUE)
        self.sample_slots = (0, 2, 3, 4, 6)
        oldest = self.sample_slots[-1]
        self.seq([
            (lambda: [FadeOut(self.table), FadeOut(self.policy), FadeIn(self.redis)], 0.55),
            (lambda: LaggedStart(*[Flash(self.keys[i], color=YELLOW, flash_radius=0.29,
                                             line_length=0.08) for i in self.sample_slots],
                                  lag_ratio=0.1), 0.8),
            (lambda: FadeOut(self.keys[oldest], shift=DOWN * 0.65), 0.55),
        ])

    def b13(self):
        dice = VGroup()
        for pips in ([[-0.09, 0.09, 0], [0.09, -0.09, 0]],
                     [[-0.09, 0.09, 0], [0, 0, 0], [0.09, -0.09, 0]]):
            face = RoundedRectangle(width=0.38, height=0.38, corner_radius=0.06,
                                    stroke_color=BLUE, stroke_width=2)
            dice.add(VGroup(face, *[Dot(p, radius=0.032, color=BLUE) for p in pips]))
        dice.arrange(RIGHT, buff=0.1)
        self.part_six = VGroup(dice, mono("part 6", BLUE, 15)).arrange(RIGHT, buff=0.17)
        self.part_six.move_to([0.5, 0.81, 0])
        pips = [Flash(self.keys[i], color=BLUE, flash_radius=0.28, line_length=0.08)
                for i in self.sample_slots[:-1]]
        self.seq([
            (lambda: [FadeIn(self.part_six, shift=UP * 0.19),
                      Flash(ROW[self.sample_slots[-1]], color=ORANGE,
                            flash_radius=0.28, line_length=0.08), *pips], 0.75),
            (lambda: Indicate(dice, color=BLUE), 0.56),
        ])

    # Size curve, then the overnight export.
    def b14(self):
        self.chart_panel = self.overlay()
        origin = np.array([-4.6, -1.79, 0])

        def point(gb, hit_rate):
            return origin + np.array([gb * 1.08, (hit_rate - 67) * 0.125, 0])

        dots = [Dot(point(gb, rate), radius=0.065, color=YELLOW) for gb, rate in SIZE_CURVE]
        axes = VGroup(
            self.arrow(origin, origin + RIGHT * 9.86, DIM),
            self.arrow(origin, origin + UP * 4.06, DIM),
            mono("hit rate", GREY, 17).move_to([-5.37, 2.14, 0]),
            mono("cache size", GREY, 17).move_to([4.80, -2.12, 0]),
        )
        curve = VMobject(stroke_color=TEAL, stroke_width=3)
        curve.set_points_smoothly([point(0, 67), *[dot.get_center() for dot in dots], point(8.8, 96.15)])
        labels = []
        for (gb, rate), dot in zip(SIZE_CURVE, dots):
            label = mono(f"{gb} GB · {rate}%", YELLOW, 16)
            if gb <= 2:
                label.next_to(dot, RIGHT, buff=0.16).shift(DOWN * 0.16)
            else:
                label.next_to(dot, UP, buff=0.17)
            labels.append(label)
        points = VGroup(*[VGroup(dot, label) for dot, label in zip(dots, labels)])
        self.chart = VGroup(axes, curve, points)
        self.seq([
            (lambda: [FadeOut(self.redis), FadeOut(self.part_six), self.zoom_reset()], 0.72),
            (lambda: FadeIn(self.chart_panel), 0.4),
            (lambda: Create(axes), 0.65),
            (lambda: Create(curve), 0.9),
            (lambda: FadeIn(points, lag_ratio=0.23, shift=UP * 0.12), 1.35),
        ])
        self.chart_tail = VGroup(
            Rectangle(width=5.05, height=3.96, stroke_width=0, fill_color=ORANGE,
                      fill_opacity=0.14).move_to([2.63, 0.31, 0]),
            mono("pay a lot, gain a little", ORANGE, 18).move_to([2.61, -0.85, 0]),
        )

    def b15(self):
        self.seq([
            (lambda: FadeIn(self.chart_tail), 0.7),
            (lambda: Indicate(self.chart[-1][-1], color=ORANGE), 0.64),
        ])

    def b16(self):
        vacant = self.sample_slots[-1]
        self.keys[vacant] = self.key("65", YELLOW, ROW[vacant])
        robot_body = RoundedRectangle(
            width=0.7, height=0.47, corner_radius=0.07, stroke_color=GREY,
            stroke_width=2, fill_color=PANEL, fill_opacity=1,
        ).move_to([-4.24, -2.13, 0])
        eyes = VGroup(*[Dot(robot_body.get_center() + RIGHT * x, color=GREY, radius=0.045)
                        for x in (-0.13, 0.13)])
        robot = VGroup(robot_body, eyes, mono("export job", GREY, 15).next_to(robot_body, DOWN, buff=0.11))
        self.job = robot
        self.export = self.caption("500,000 old chats · one read each", GREY, y=-2.62)
        dots, flow = self.stream([robot_body.get_right(), np.array([-2.28, -2.13, 0]), CACHE_IN],
                                 18, GREY, radius=0.043)
        self.seq([
            (lambda: [FadeOut(self.chart), FadeOut(self.chart_tail), FadeOut(self.chart_panel),
                      FadeIn(self.keys[vacant])], 0.55),
            (lambda: [FadeIn(robot, shift=UP * 0.2), FadeIn(self.export)], 0.6),
            (lambda: flow, 1.7),
        ])
        self.remove(*dots)

    def b17(self):
        self.scan_dim = Rectangle(width=13.7, height=4.9, fill_color=BG, fill_opacity=0.72,
                                  stroke_width=0).move_to(DOWN * 0.1)
        highlight = VGroup(*[key.copy() for key in self.keys[:3]])
        question = Text("?", font=SERIF, font_size=57, color=YELLOW).move_to([-0.77, 0.81, 0])
        self.hot_question = VGroup(highlight, question)
        self.seq([
            (lambda: [FadeIn(self.scan_dim), FadeIn(self.hot_question, scale=0.96)], 0.55),
            (lambda: Indicate(question, color=YELLOW, scale_factor=1.13), 0.5),
        ])

    def b18(self):
        steps = [(lambda: [FadeOut(self.scan_dim), FadeOut(self.hot_question)], 0.45)]
        for batch in range(4):
            incoming = [self.key(str(96 + i - 2 * batch), GREY, ROW[i])
                        for i in range(2)]
            keep, evicted = self.keys[:-2], self.keys[-2:]

            def push(incoming=incoming, keep=keep, evicted=evicted):
                return ([FadeIn(key, shift=RIGHT * 1.01) for key in incoming]
                        + [key.animate.move_to(pos) for key, pos in zip(keep, ROW[2:])]
                        + [FadeOut(key, shift=RIGHT * 0.5 + DOWN * 0.45) for key in evicted])

            steps.append((push, 0.62))
            self.keys = incoming + keep
        self.seq(steps)

    def b19(self):
        self.morning = self.caption("morning after the export", ORANGE)
        dots, flow = self.stream([CACHE_OUT, DB_IN], 14, ORANGE, radius=0.055)
        self.seq([
            (lambda: [FadeOut(self.job), FadeOut(self.export), FadeIn(self.morning)], 0.58),
            (lambda: [flow, self.load.animate.set_value(0.84), self.db[3].animate.set_stroke(ORANGE),
                      self.db[5].animate.set_stroke(ORANGE)]
             + self.meters_to(hits=POLLUTED_HITS, reads=POLLUTED_READS), 1.32),
        ])
        self.remove(*dots)

    def b20(self):
        self.cliff = mono("near saturation", ORANGE, 15).next_to(self.load_bar, DOWN, buff=0.32)
        dots, flow = self.stream([CACHE_OUT, DB_IN], 18, ORANGE, radius=0.048)
        self.seq([
            (lambda: [FadeIn(self.cliff), flow, self.load.animate.set_value(0.94)], 1.1),
            (lambda: Flash(DB_IN, color=ORANGE, flash_radius=0.32, line_length=0.15), 0.55),
        ])
        self.remove(*dots)

    def b21(self):
        pollution = self.caption("cache pollution: recent ≠ popular", ORANGE, size=22)
        self.seq([
            (lambda: ReplacementTransform(self.morning, pollution), 0.6),
            (lambda: LaggedStart(*[Indicate(key, color=GREY, scale_factor=1.08)
                                    for key in self.keys], lag_ratio=0.11), 0.94),
        ])
        self.policy = pollution

    # Frequency admits hot keys and leaves the export in a small trial area.
    def b22(self):
        lfu = self.caption("LFU · count uses", YELLOW, size=23)
        names = ["big", "7", "42", "16", "18", "21", "91", "96"]
        new = self.row(names, [YELLOW] * 3 + [GREY] * 5)
        self.counts = [
            self.count(key, value, YELLOW if i < 3 else GREY)
            for i, (key, value) in enumerate(zip(new, ("10,000", "2,408", "903", "6", "4", "3", "1", "1")))
        ]
        self.counts[0].shift(LEFT * 0.11)
        self.seq([
            (lambda: [ReplacementTransform(self.policy, lfu), FadeOut(self.cliff)], 0.5),
            (lambda: [ReplacementTransform(old, fresh) for old, fresh in zip(self.keys, new)], 0.6),
            (lambda: FadeIn(VGroup(*self.counts), lag_ratio=0.16, shift=UP * 0.17), 0.85),
        ])
        self.keys, self.policy = new, lfu

    def b23(self):
        incoming = self.key("97", GREY, ROW[-1])
        once = self.count(incoming, "1")
        self.seq([
            (lambda: [FadeOut(self.keys[-1], shift=DOWN * 0.47), FadeOut(self.counts[-1]),
                      FadeIn(incoming, shift=LEFT * 0.48), FadeIn(once)], 0.67),
            (lambda: [Indicate(incoming, color=GREY), *[Flash(key, color=YELLOW, flash_radius=0.30,
                      line_length=0.1) for key in self.keys[:3]]], 0.65),
            (lambda: [FadeOut(incoming, shift=RIGHT * 0.52 + DOWN * 0.34), FadeOut(once)], 0.5),
        ])
        self.keys.pop()
        self.counts.pop()

    def b24(self):
        trial_frame = RoundedRectangle(
            width=1.48, height=0.94, corner_radius=0.09, stroke_color=BLUE,
            stroke_width=2, fill_color=PANEL, fill_opacity=1,
        ).move_to([-2.59, 0, 0])
        trial_label = mono("trial", BLUE, 15).next_to(trial_frame, UP, buff=0.1)
        self.trial = VGroup(trial_frame, trial_label)
        one = self.key("97", GREY, trial_frame.get_center())
        repeat = self.key("99", BLUE, trial_frame.get_center())
        self.repeat_count = self.count(repeat, "1", BLUE)
        twice = self.count(repeat, "2", GREEN)
        self.seq([
            (lambda: [FadeIn(self.trial), FadeOut(self.order)], 0.55),
            (lambda: FadeIn(one, shift=RIGHT * 0.47), 0.42),
            (lambda: FadeOut(one, shift=DOWN * 0.58), 0.42),
            (lambda: [FadeIn(repeat, shift=RIGHT * 0.47), FadeIn(self.repeat_count)], 0.49),
            (lambda: [ReplacementTransform(self.repeat_count, twice), Indicate(repeat, color=GREEN)], 0.58),
            (lambda: [repeat.animate.move_to(ROW[-1]), twice.animate.move_to(ROW[-1] + UP * 0.4)], 0.74),
        ])
        self.keys.append(repeat)
        self.counts.append(twice)

    def b25(self):
        viral = self.key("viral", BLUE, ROW[-1])
        use_label = self.caption("viral chat", BLUE, y=0.95, size=15)
        one = self.count(viral, "1", BLUE)
        self.viral_uses = ValueTracker(1)

        previous_uses = 1

        def update(m):
            nonlocal previous_uses
            uses = int(self.viral_uses.get_value())
            if uses != previous_uses:
                m.become(self.count(viral, str(uses), GREEN if uses == 8 else BLUE))
                previous_uses = uses

        live = one.copy().add_updater(update)
        self.seq([
            (lambda: [ReplacementTransform(self.keys[-1], viral), FadeIn(use_label),
                      ReplacementTransform(self.counts[-1], one)], 0.52),
            (lambda: self.count_viral(one, live), 1.18),
            (lambda: Indicate(viral, color=GREEN, scale_factor=1.08), 0.48),
        ])
        live.clear_updaters()
        self.keys[-1] = viral
        self.counts[-1] = live
        self.viral_label = use_label

    def count_viral(self, one, live):
        self.remove(one)
        self.add(live)
        return self.viral_uses.animate.set_value(8)

    # Expiry and a staggered warm-up.
    def b26(self):
        ttl = self.caption("TTL · 10 min", TEAL, size=23)
        first_time = ("09:55", "08:09", "03:03", "05:10", "02:25", "06:08", "00:04", "09:40")
        self.clocks = [self.clock(key, value) for key, value in zip(self.keys, first_time)]
        expired = 6
        after = ("09:51", "08:05", "02:59", "05:06", "02:21", "06:04", "00:00", "09:36")
        next_clocks = [self.clock(key, value) for key, value in zip(self.keys, after)]
        self.seq([
            (lambda: [ReplacementTransform(self.policy, ttl), FadeOut(self.trial),
                      FadeOut(self.viral_label), *[FadeOut(count) for count in self.counts]], 0.55),
            (lambda: FadeIn(VGroup(*self.clocks), lag_ratio=0.11, shift=UP * 0.12), 0.9),
            (lambda: [ReplacementTransform(old, new) for old, new in zip(self.clocks, next_clocks)], 0.58),
            (lambda: [FadeOut(self.keys[expired], scale=0.75), FadeOut(next_clocks[expired])], 0.55),
        ])
        self.policy = ttl
        self.keys.pop(expired)
        self.clocks = [clock for i, clock in enumerate(next_clocks) if i != expired]

    def b27(self):
        stale = self.keys[1]
        delete = self.arrow(DB_IN, CACHE_OUT + RIGHT * 0.6, RED)
        fail = cross(delete.get_end(), size=0.12, width=2.5)
        tag = mono("missed delete", RED, 13).move_to([3.65, 0.68, 0])
        zero = self.clock(stale, "00:00")
        self.seq([
            (lambda: [Create(delete), FadeIn(tag)], 0.65),
            (lambda: [Create(fail), Indicate(stale, color=ORANGE)], 0.61),
            (lambda: ReplacementTransform(self.clocks[1], zero), 0.57),
            (lambda: [FadeOut(stale), FadeOut(zero), FadeOut(delete), FadeOut(fail), FadeOut(tag)], 0.65),
        ])
        self.keys.pop(1)
        self.clocks.pop(1)

    def b28(self):
        warm = self.caption("warm-up · preload hot keys", YELLOW)
        new = self.row(["big", "7", "42", "16", "18", "21", "91", "99"], [YELLOW] * 8)
        clocks = [self.clock(key, "10:00") for key in new]
        dots, fill = self.stream([DB_IN, CACHE_OUT], 12, TEAL, radius=0.047)
        self.seq([
            (lambda: [FadeOut(m) for m in (*self.keys, *self.clocks, self.policy)] + [FadeIn(warm)], 0.57),
            (lambda: [fill, FadeIn(VGroup(*new), lag_ratio=0.12, shift=LEFT * 0.25)], 1.17),
            (lambda: FadeIn(VGroup(*clocks), lag_ratio=0.10), 0.66),
        ])
        self.remove(*dots)
        self.keys, self.clocks, self.policy = new, clocks, warm

    def b29(self):
        zero = [self.clock(key, "00:00") for key in self.keys]
        misses = VGroup(*[self.arrow(CACHE_OUT + UP * y, DB_IN + UP * y, RED)
                          for y in np.linspace(-0.42, 0.42, 9)])
        self.seq([
            (lambda: [ReplacementTransform(old, new) for old, new in zip(self.clocks, zero)], 0.64),
            (lambda: [*[FadeOut(m) for m in (*self.keys, *zero)], Create(misses),
                      self.load.animate.set_value(0.99)], 0.78),
            (lambda: [FadeOut(misses), Flash(DB_IN, color=RED, flash_radius=0.36, line_length=0.14)], 0.59),
        ])

    def b30(self):
        jitter = self.caption("TTL · 10 min ± 1 min", TEAL, size=22)
        clocks = [self.clock(key, value) for key, value in zip(
            self.keys, ("10:48", "09:10", "10:21", "09:34", "10:57", "09:42", "10:10", "09:55"),
        )]
        steps = [
            (lambda: [ReplacementTransform(self.policy, jitter),
                      *[FadeIn(key) for key in self.keys], FadeIn(VGroup(*clocks))], 0.78),
        ]
        for index in (1, 3, 5):
            packet = Dot(CACHE_OUT, radius=0.06, color=TEAL)
            key, clock = self.keys[index], clocks[index]
            steps.extend([
                (lambda key=key, clock=clock, packet=packet: [
                    FadeOut(key), FadeOut(clock), self.travel(packet, CACHE_OUT, DB_IN),
                ], 0.55),
                (lambda packet=packet: FadeOut(packet), 0.17),
            ])
        steps.append((lambda: [self.load.animate.set_value(0.25),
                              self.db[3].animate.set_stroke(TEAL), self.db[5].animate.set_stroke(TEAL)]
                      + self.meters_to(hits=BASE_HITS, reads=BASE_READS), 0.55))
        self.seq(steps)
        self.keys = [key for i, key in enumerate(self.keys) if i not in (1, 3, 5)]
        self.clocks = [clock for i, clock in enumerate(clocks) if i not in (1, 3, 5)]
        self.policy = jitter

    # One hot key expires, then the same event with two protections.
    def b31(self):
        self.hot = card("chat:big", YELLOW, size=30).move_to(CACHE)
        self.hot_stats = self.caption("1,000 reads/s", YELLOW, y=0.8, size=22)
        self.rebuild = self.caption("500 members · 30 ms rebuild", TEAL, y=-0.73, size=16)
        self.glow = RoundedRectangle(
            width=2.22, height=0.86, corner_radius=0.15, stroke_color=YELLOW,
            stroke_width=2.5, stroke_opacity=0.6,
        ).move_to(self.hot)
        dots, flow = self.stream([self.servers[1][0].get_right(), CACHE_IN], 14, YELLOW,
                                 radius=0.049)
        self.seq([
            (lambda: [*[FadeOut(m) for m in (*self.keys, *self.clocks, self.policy)],
                      FadeIn(self.hot, scale=0.8), FadeIn(self.hot_stats), FadeIn(self.rebuild)], 0.78),
            (lambda: [Create(self.glow), flow], 1.3),
            (lambda: Indicate(self.hot, color=YELLOW, scale_factor=1.06), 0.55),
        ])
        self.remove(*dots)

    def b32(self):
        count = self.caption("30 identical queries", RED, y=1.75, size=25).set_x(3.5)
        offsets = np.linspace(-0.87, 0.87, 30)
        self.request_offsets = offsets
        self.burst = VGroup(*[self.arrow(CACHE_OUT + UP * y, DB_IN + UP * y * 0.42, RED, 1.2)
                              for y in offsets])
        self.stampede = count
        self.seq([
            (lambda: [FadeOut(self.hot), FadeOut(self.glow), FadeOut(self.rebuild),
                      FadeIn(self.stampede)], 0.65),
            (lambda: [Create(self.burst, lag_ratio=0), self.load.animate.set_value(0.98),
                      self.db[3].animate.set_stroke(RED), self.db[5].animate.set_stroke(RED)], 0.71),
            (lambda: Flash(DB_IN, color=RED, flash_radius=0.33, line_length=0.12), 0.59),
        ])

    def b33(self):
        solve = self.caption("one rebuild · 29 wait", GREEN, y=1.75, size=23)
        gate_x = 3.25
        gate = Line([gate_x, -0.95, 0], [gate_x, 0.95, 0], color=YELLOW, stroke_width=3)
        waiting = VGroup(*[
            self.arrow(CACHE_OUT + UP * dy, np.array([gate_x - 0.08, dy, 0]), GREY, 1.15)
            for i, dy in enumerate(self.request_offsets) if i != 14
        ])
        fetch = self.arrow(CACHE_OUT, DB_IN, TEAL)
        answer = self.arrow(DB_IN, CACHE_OUT, GREEN)
        replies = VGroup(*[
            self.arrow(np.array([gate_x - 0.08, dy, 0]), CACHE_OUT + UP * dy, GREEN, 1.15)
            for dy in self.request_offsets
        ])
        self.coalesce = solve
        self.seq([
            (lambda: [FadeOut(self.burst), ReplacementTransform(self.stampede, solve)], 0.5),
            (lambda: [Create(gate), Create(waiting, lag_ratio=0), Create(fetch)], 0.73),
            (lambda: [FadeOut(fetch), Create(answer), self.load.animate.set_value(0.26),
                      self.db[3].animate.set_stroke(TEAL), self.db[5].animate.set_stroke(TEAL)], 0.65),
            (lambda: [FadeOut(answer), FadeOut(gate), FadeOut(waiting),
                      Create(replies, lag_ratio=0), FadeIn(self.hot)], 0.6),
            (lambda: FadeOut(replies), 0.25),
        ])

    def b34(self):
        old = card("chat:big · old", YELLOW, size=27).move_to(CACHE)
        fresh = card("chat:big · fresh", TEAL, size=27).move_to(CACHE)
        refreshing = mono("refreshing", TEAL, 15).move_to([0.64, -0.66, 0])
        spinner = Circle(radius=0.105, color=TEAL, stroke_width=1.4)
        spinner.add(Dot(spinner.get_top(), radius=0.036, color=TEAL))
        spinner.next_to(refreshing, LEFT, buff=0.12)
        fetch = self.arrow(CACHE_OUT, DB_IN, TEAL)
        self.seq([
            (lambda: [FadeOut(self.coalesce), ReplacementTransform(self.hot, old),
                      FadeIn(refreshing), FadeIn(spinner)], 0.6),
            (lambda: [Rotate(spinner, angle=2 * np.pi), Create(fetch)], 1.17),
            (lambda: [ReplacementTransform(old, fresh), FadeOut(spinner), FadeOut(refreshing), FadeOut(fetch)], 0.65),
        ])
        self.hot = fresh

    def b35(self):
        heading = Text("Recap", font=SERIF, font_size=34, color=INK).move_to(UP * 2.13)
        self.recap_panel = self.overlay()
        self.recap = VGroup(
            heading,
            self.recap_item(1, "Evict least recently used", YELLOW, -5.22, 0.66),
            self.recap_item(2, "Count uses to resist scans", ORANGE, -5.22, -0.58),
            self.recap_item(3, "Expire keys with jitter", TEAL, 0.52, 0.66),
            self.recap_item(4, "One rebuild for hot keys", GREEN, 0.52, -0.58),
        )
        self.seq([
            (lambda: [FadeIn(self.recap_panel), Write(heading)], 0.7),
            (lambda: FadeIn(self.recap[1], shift=RIGHT * 0.25), 0.7),
        ])

    def b36(self):
        self.seq([
            (lambda: FadeIn(self.recap[2], shift=RIGHT * 0.25), 0.65),
            (lambda: Indicate(self.recap[2][0], color=ORANGE, scale_factor=1.16), 0.55),
        ])

    def b37(self):
        self.seq([
            (lambda: FadeIn(self.recap[3], shift=RIGHT * 0.25), 0.68),
            (lambda: FadeIn(self.recap[4], shift=RIGHT * 0.25), 0.71),
        ])

    def b38(self):
        cached = card("Riya: hi", YELLOW, size=23).move_to(CACHE)
        database = card("Riya: hello", TEAL, size=21).move_to(DB + UP * 1.24)
        stale = self.caption("up to 10 min stale", ORANGE, y=0.78, size=18)
        teaser = Text("Next · Part 11", font=SERIF, font_size=35, color=INK).move_to(DOWN * 2.24)
        self.seq([
            (lambda: [FadeOut(self.recap_panel), FadeOut(self.recap), FadeOut(self.hot),
                      FadeOut(self.hot_stats), FadeIn(cached)], 0.72),
            (lambda: [FadeIn(database, shift=UP * 0.15), Flash(DB, color=TEAL,
                      flash_radius=0.59, line_length=0.12)], 0.65),
            (lambda: [FadeIn(stale), Indicate(cached, color=ORANGE, scale_factor=1.09)], 0.62),
            (lambda: Write(teaser), 0.86),
        ])
