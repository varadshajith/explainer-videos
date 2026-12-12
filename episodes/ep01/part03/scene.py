import numpy as np
from manim import (
    DOWN, LEFT, RIGHT, UP, AnimationGroup, Arc, Arrow, Create, Dot,
    FadeIn, FadeOut, Flash, GrowFromCenter, GrowFromEdge, Indicate, LaggedStart, Line,
    Rectangle, ReplacementTransform, RoundedRectangle, Text, Transform,
    ValueTracker, VGroup, VMobject, Write, linear,
)

from kit.icons import badge, card, cross, crowd, cylinder, link, mono, server
from kit.look import BLUE, DIM, GREEN, GREY, INK, ORANGE, PANEL, RED, SERIF, TEAL, YELLOW
from kit.scene import EpisodeScene, Meter


CROWD = np.array([-5.6, 0, 0])
SERVER = np.array([-0.5, 0.2, 0])
DATABASE = np.array([5.0, 0.2, 0])
PRICE = np.array([2.5, 2.0, 0])
SMALL, UPGRADED, LARGE, LIMIT = 300, 800, 830, 833
CORES = (4, 16, 64)
MONTHLY_PRICES = (8000, 32000, 128000)


def point(x, y):
    return np.array([x, y, 0])


def heading(text, size=30, color=INK):
    return Text(text, font=SERIF, font_size=size, color=color)


def fill(width, height, color, opacity=1):
    return Rectangle(width=width, height=height, stroke_width=0,
                     fill_color=color, fill_opacity=opacity)


def panel(width, height, color=DIM):
    return RoundedRectangle(width=width, height=height, corner_radius=0.1,
                            stroke_color=color, stroke_width=2,
                            fill_color=PANEL, fill_opacity=1)


def trace(points, color):
    return VMobject().set_points_as_corners(points).set_stroke(color, 3)


class Part(EpisodeScene):
    def stage_links(self, machine):
        racks = machine[0]
        return VGroup(link(self.people.get_right(), racks.get_left()),
                      link(racks.get_right(), self.db[1].get_left()))

    def price_tag(self, rows, color=YELLOW):
        frame = panel(3.15, 0.94, color).move_to(PRICE)
        labels = VGroup(*[mono(text, color if i else INK, 17)
                          for i, text in enumerate(rows)])
        labels.arrange(DOWN, buff=0.14)
        if labels.width > frame.width - 0.32:
            labels.scale_to_fit_width(frame.width - 0.32)
        return VGroup(frame, labels.move_to(frame))

    def capacity_bar(self):
        bar = panel(3.25, 0.18).move_to(point(-4.7, 2.62))
        have = fill(bar.width * SMALL / 715, 0.14, BLUE)
        have.move_to(bar.get_left() + RIGHT * (have.width / 2))
        return VGroup(bar, have,
                      mono("need 715 / have 300", YELLOW, 17).next_to(bar, UP, buff=0.1))

    def graph_point(self, cores, rps):
        return point(-5.05 + cores * 0.084, -1.87 + rps * 0.003)

    def speed_axes(self):
        o = self.graph_point(0, 0)
        ticks = VGroup(*[
            VGroup(link(self.graph_point(n, 0), self.graph_point(n, 0) + DOWN * 0.08),
                   mono(str(n), GREY, 15).next_to(self.graph_point(n, 0), DOWN, buff=0.16))
            for n in CORES
        ])
        grid = VGroup(*[
            VGroup(link(self.graph_point(0, rps), self.graph_point(68, rps), DIM, 1)
                   .set_opacity(0.36),
                   mono(f"{rps:,}", GREY, 13).next_to(self.graph_point(0, rps), LEFT, buff=0.12))
            for rps in (400, 1200)
        ])
        frame = panel(6.75, 5.35).move_to(point(-2.51, -0.18)).set_stroke(opacity=0.5)
        return VGroup(
            frame, grid,
            link(o, self.graph_point(68, 0)),
            link(o, self.graph_point(0, 1320)),
            mono("requests/s", BLUE, 15).move_to(point(-4.45, 2.18)),
            mono("cores", GREY, 15).move_to(point(-2.45, -2.52)),
            ticks,
        )

    def graph_line(self, rps, color):
        return link(self.graph_point(0, rps), self.graph_point(68, rps), color, 2, dashed=True)

    def lock(self, color=ORANGE):
        shackle = Arc(radius=0.14, start_angle=0, angle=np.pi, stroke_color=color, stroke_width=3)
        body = panel(0.4, 0.28, color).move_to(DOWN * 0.12)
        keyhole = Dot(body.get_center(), radius=0.032, color=color)
        return VGroup(shackle, body, keyhole)

    def power_icon(self):
        ring = Arc(radius=0.24, start_angle=2 * np.pi / 3, angle=5 * np.pi / 3,
                   stroke_color=INK, stroke_width=3)
        stem = Line(UP * 0.05, UP * 0.29, stroke_color=INK, stroke_width=3)
        return VGroup(ring, stem).move_to(self.machine[0])

    def countdown(self, total, y, display):
        time = ValueTracker(total)
        center = point(-0.5, y)
        number = mono(display(total), RED, 24).move_to(center)

        def update(mob):
            value = display(int(round(time.get_value())))
            if value != mob.text:
                mob.become(mono(value, RED, 24).move_to(center))
                mob.text = value

        number.add_updater(update)
        return time, number

    def recap_item(self, number, text, color):
        return VGroup(badge(number, color), mono(text, color, 17)).arrange(RIGHT, buff=0.14)

    # Scale up and measure.
    def b00(self):
        self.people = crowd(CROWD, n=60, color=GREY)
        self.machine = server().move_to(SERVER)
        self.db = cylinder("database", TEAL).move_to(DATABASE)
        self.edges = self.stage_links(self.machine)
        self.stage = VGroup(self.edges, self.people, self.machine, self.db)
        self.capacity = self.capacity_bar()
        frames, values = self.build_meters([
            Meter("users", "users", 2000),
            Meter("rps", "requests / sec", 500),
            Meter("wait", "wait", 4000, "ms"),
        ], color_by="wait")
        self.hud = VGroup(frames, values)
        dots, traffic = self.stream([self.people.get_right(), self.machine[0].get_left()], 7, YELLOW)
        self.seq([
            (lambda: [FadeIn(self.stage), FadeIn(self.hud)], 0.7),
            (lambda: [FadeIn(self.capacity, shift=DOWN * 0.28), traffic], 1.4),
        ])
        self.remove(*dots)

    def b01(self):
        arrow = Arrow(point(-0.5, 0.98), point(-0.5, 2.12), buff=0, color=YELLOW)
        glow = arrow.copy().set_stroke(width=12, opacity=0.23)
        self.upgrade = VGroup(glow, arrow, mono("upgrade", YELLOW, 17).next_to(arrow, UP, buff=0.12))
        self.seq([
            (lambda: FadeIn(self.upgrade, shift=UP * 0.23), 0.65),
            (lambda: Flash(arrow.get_end(), color=YELLOW, flash_radius=0.32, line_length=0.15), 0.5),
        ])

    def b02(self):
        title = VGroup(heading("Episode 1 · Part 3", 25, YELLOW),
                       heading("Just buy a bigger server?", 46)).arrange(DOWN, buff=0.3)
        rule = link(point(-6.6, 3.12), point(-4.62, 3.12), YELLOW, 1.5)
        corner = heading("Episode 1 · Part 3", 20, GREY).move_to(point(-5.55, 3.42))
        self.corner = self.pin(VGroup(rule, corner))
        self.seq([
            (lambda: [FadeOut(m) for m in (self.stage, self.hud, self.capacity, self.upgrade)], 0.45),
            (lambda: Write(title), 1.25),
            (lambda: [FadeOut(title), FadeIn(self.corner, shift=UP * 0.12)], 0.6),
        ])

    def b03(self):
        arrow = Arrow(point(0.85, -0.38), point(0.85, 0.96), buff=0, color=BLUE)
        self.vertical = VGroup(arrow, mono("scale up (vertical)", BLUE, 17).next_to(arrow, RIGHT, buff=0.2))
        self.seq([
            (lambda: [FadeIn(self.stage), FadeIn(self.hud)], 0.55),
            (lambda: [Create(arrow), FadeIn(self.vertical[1], shift=UP * 0.15)], 0.65),
        ])

    def b04(self):
        self.price = self.price_tag(("4 cores · 16 GB", "Rs 8,000/mo · 300 req/s"))
        self.seq([
            (lambda: FadeIn(self.price, shift=LEFT * 0.25), 0.6),
            (lambda: Indicate(self.price[1][1], color=YELLOW, scale_factor=1.06), 0.6),
        ])

    def b05(self):
        larger = self.machine.copy().scale(1.55)
        self.seq([
            (lambda: [FadeOut(self.vertical), Transform(self.machine, larger),
                      Transform(self.edges, self.stage_links(larger))], 0.85),
            (lambda: Transform(self.price, self.price_tag(("16 cores · 64 GB", "Rs 32,000/mo"))), 0.65),
        ])

    def b06(self):
        self.question = VGroup(heading("?", 65, YELLOW), mono("requests/s: ?", INK, 24))
        self.question.arrange(RIGHT, buff=0.36).move_to(point(-2.5, 0.45))
        self.stage.save_state()
        self.seq([
            (lambda: [self.stage.animate.fade(0.82), FadeIn(self.question, scale=0.8)], 0.7),
            (lambda: Indicate(self.question[0], color=YELLOW, scale_factor=1.15), 0.55),
        ])

    def b07(self):
        self.axes = self.speed_axes()
        target = self.graph_line(1200, YELLOW)
        self.target = VGroup(target, mono("1,200?", YELLOW, 17).move_to(point(0.22, 1.95)))
        self.seq([
            (lambda: [FadeOut(self.question), FadeOut(self.stage), FadeIn(self.axes)], 0.55),
            (lambda: [Create(target), FadeIn(self.target[1])], 0.7),
        ])
        self.stage.restore()

    def b08(self):
        base = self.graph_point(16, 0)
        actual = self.graph_point(16, UPGRADED)
        target = self.graph_point(16, 1200)
        bar = fill(0.58, actual[1] - base[1], BLUE).move_to((base + actual) / 2)
        gap = fill(0.58, target[1] - actual[1], YELLOW, 0.22).move_to((actual + target) / 2)
        result = mono("800", BLUE, 20).next_to(actual, RIGHT, buff=0.4).shift(DOWN * 0.22)
        self.measurement = VGroup(bar, gap, result)
        self.seq([
            (lambda: GrowFromEdge(bar, DOWN), 0.8),
            (lambda: [FadeIn(gap), FadeIn(result, shift=RIGHT * 0.18)], 0.55),
        ])

    # Open one request and follow the lock.
    def b09(self):
        start = point(-4.9, 0.2)
        blue_width = 5.9
        serial_width = 0.6
        blue = fill(blue_width, 0.46, BLUE).move_to(start + RIGHT * blue_width / 2)
        self.serial_center = start + RIGHT * (blue_width + serial_width / 2)
        remainder = fill(serial_width, 0.46, DIM).move_to(self.serial_center)
        total = mono("one request · 13 ms", INK, 23).move_to(point(-1.65, 1.22))
        parallel = mono("11.8 ms · can run side by side", BLUE, 17).next_to(blue, DOWN, buff=0.25)
        ticks = VGroup(*[
            link(start + RIGHT * i * 0.5 + DOWN * 0.25,
                 start + RIGHT * i * 0.5 + DOWN * 0.34, DIM, 1.5)
            for i in range(14)
        ])
        edge = start + RIGHT * (blue_width + serial_width)
        caps = VGroup(mono("0", GREY, 14).move_to(start + DOWN * 0.57),
                      mono("13 ms", GREY, 14).move_to(edge + DOWN * 0.57))
        self.request = VGroup(blue, remainder, total, parallel, ticks, caps)
        self.seq([
            (lambda: [FadeOut(m) for m in (self.axes, self.target, self.measurement, self.price)], 0.45),
            (lambda: [Write(total), FadeIn(ticks, lag_ratio=0.07), FadeIn(caps)], 0.65),
            (lambda: [GrowFromEdge(blue, LEFT), FadeIn(remainder)], 0.85),
            (lambda: FadeIn(parallel, shift=DOWN * 0.12), 0.55),
        ])

    def b10(self):
        bend = self.serial_center + DOWN * 1.24
        serial = mono("1.2 ms · one at a time", ORANGE, 17).next_to(bend, RIGHT, buff=0.16)
        leader = trace([self.serial_center + DOWN * 0.38, bend, serial.get_left() + LEFT * 0.06], ORANGE)
        shared = mono("online users", ORANGE, 16).move_to(point(4.33, 0.64))
        rows = VGroup(*[
            VGroup(Dot(point(3.64, y), radius=0.045, color=GREEN),
                   link(point(3.84, y), point(4.94, y), DIM, 2.5))
            for y in (0.3, 0.05, -0.2)
        ])
        frame = panel(1.9, 1.34, ORANGE).move_to(point(4.33, 0.24))
        shared_list = VGroup(frame, shared, rows)
        list_link = link(self.request[1].get_right() + RIGHT * 0.1, frame.get_left(), ORANGE, 2, dashed=True)
        self.serial_label = VGroup(leader, serial, shared_list, list_link)
        self.seq([
            (lambda: [self.request[1].animate.set_fill(ORANGE), Create(leader), FadeIn(serial)], 0.65),
            (lambda: [Create(list_link), FadeIn(shared_list, shift=RIGHT * 0.2)], 0.75),
            (lambda: [Indicate(self.request[1], color=ORANGE, scale_factor=1.14),
                      Indicate(rows[1], color=GREEN, scale_factor=1)], 0.55),
        ])

    def b11(self):
        ys = (1.3, 0.35, -0.6, -1.55)
        rails = VGroup(*[link(point(-3.8, y), point(3.8, y)) for y in ys])
        labels = VGroup(*[mono(f"core {i}", GREY, 16).move_to(point(-4.65, y))
                          for i, y in enumerate(ys, 1)])
        gate = fill(0.64, 3.56, ORANGE, 0.22).move_to(point(0.4, -0.125))
        lock = self.lock().move_to(point(0.4, 2.02))
        status = VGroup(*[mono("waiting", ORANGE, 14).move_to(point(2.0, y + 0.25)) for y in ys[1:]])
        self.lanes = VGroup(rails, labels, gate, lock, status)
        self.queue = VGroup(*[card("req", YELLOW, 14).move_to(point(-3.3, y)) for y in ys])
        self.seq([
            (lambda: [FadeOut(self.request), FadeOut(self.serial_label),
                      FadeIn(VGroup(rails, labels, gate, lock))], 0.65),
            (lambda: FadeIn(self.queue, lag_ratio=0.15), 0.5),
            (lambda: [c.animate.move_to(point(-0.35, y)) for c, y in zip(self.queue, ys)], 0.75),
            (lambda: [self.queue[0].animate.move_to(point(3.25, ys[0])),
                      FadeIn(status, lag_ratio=0.24),
                      Flash(lock.get_center(), color=ORANGE, flash_radius=0.32)], 0.65),
        ])

    def b12(self):
        gate = panel(1.25, 1.5, ORANGE).move_to(point(0, 0.2))
        window = fill(1.25, 0.36, ORANGE, 0.25).move_to(gate)
        lock = self.lock().move_to(point(0, 0.66))
        rail = link(point(-5.18, 0.2), point(4.55, 0.2))
        tick = mono("1.2 ms per request", ORANGE, 19).move_to(point(0, -1.0))
        marks = VGroup(*[Dot(point(x, -1.44), radius=0.058, color=ORANGE).set_opacity(0.22)
                         for x in (-0.25, 0, 0.25)])
        tunnel = VGroup(gate, window, lock, tick, marks)
        self.gate_closeup = VGroup(rail, tunnel)
        requests = [card("req", YELLOW).move_to(point(-3.25 - i * 0.85, 0.2)) for i in range(3)]
        steps = [
            (lambda: [FadeOut(self.lanes), FadeOut(self.queue), Create(rail),
                      GrowFromCenter(tunnel), FadeIn(VGroup(*requests)),
                      self.zoom_to(point(-0.3, 0.15), width=11.4)], 0.8),
        ]
        for i, req in enumerate(requests):
            steps.extend([
                (lambda req=req: req.animate.move_to(point(0, 0.2)), 0.38),
                (lambda req=req, i=i: [
                    req.animate.move_to(point(4.15 - i * 0.85, 0.2)),
                    marks[i].animate.set_opacity(1),
                    Flash(lock.get_center(), color=ORANGE, flash_radius=0.28, line_length=0.12),
                ], 0.44),
            ])
        self.gate_closeup.add(*requests)
        self.seq(steps)

    # The throughput ceiling and the price curve.
    def b13(self):
        self.ceiling = self.graph_line(LIMIT, RED)
        self.limit_label = mono("833 req/s", RED, 17).next_to(self.ceiling.get_end(), RIGHT, buff=0.16)
        self.limit_math = mono("1,000 ms ÷ 1.2 ms", ORANGE, 23).move_to(point(-1.75, 0.22))
        self.seq([
            (lambda: [FadeOut(self.gate_closeup), FadeIn(self.axes), self.zoom_reset()], 0.75),
            (lambda: Write(self.limit_math), 0.8),
            (lambda: [Create(self.ceiling), FadeIn(self.limit_label)], 0.7),
        ])

    def b14(self):
        self.law = heading("Amdahl's law", 25, RED).move_to(point(-1.55, 0.26))
        self.seq([
            (lambda: [FadeOut(self.limit_math), Write(self.law)], 0.8),
            (lambda: Indicate(self.ceiling, color=RED, scale_factor=1), 0.6),
        ])

    def b15(self):
        samples = [self.graph_point(x, y) for x, y in zip(CORES, (SMALL, UPGRADED, LARGE))]
        guide = [self.graph_point(x, y) for x, y in
                 ((0, 0), (2, 150), (4, SMALL), (8, 545), (12, 715),
                  (16, UPGRADED), (22, 819), (32, 827), (48, 829), (64, LARGE))]
        curve = VMobject().set_points_smoothly(guide).set_stroke(BLUE, 3)
        dots = VGroup(*[Dot(p, radius=0.065, color=BLUE) for p in samples])
        tags = VGroup(mono("300", BLUE, 16).next_to(samples[0], RIGHT, buff=0.22),
                      mono("800", BLUE, 16).next_to(samples[1], DOWN, buff=0.22),
                      mono("830", BLUE, 16).next_to(samples[2], DOWN, buff=0.22))
        self.speed = VGroup(curve, dots, tags)
        self.seq([
            (lambda: [FadeOut(self.law), Create(curve)], 1.05),
            (lambda: [FadeIn(dots, lag_ratio=0.18), FadeIn(tags, lag_ratio=0.18)], 0.7),
        ])

    def b16(self):
        prices = [self.graph_point(x, 0) + UP * (3.75 * cost / MONTHLY_PRICES[-1])
                  for x, cost in zip(CORES, MONTHLY_PRICES)]
        line = trace(prices, YELLOW)
        dots = VGroup(*[Dot(p, radius=0.06, color=YELLOW) for p in prices])
        labels = VGroup(*[
            mono(text, YELLOW, 16).next_to(p, RIGHT, buff=0.15).shift(UP * 0.14)
            for p, text in zip(prices, ("8,000", "32,000", "1,28,000"))
        ])
        axis = mono("Rs / month", YELLOW, 15).move_to(point(0.15, 2.28))
        self.price_curve = VGroup(line, dots, labels, axis)
        self.chart = VGroup(self.axes, self.ceiling, self.limit_label, self.speed, self.price_curve)
        self.seq([
            (lambda: [Create(line), FadeIn(axis)], 0.9),
            (lambda: [FadeIn(dots, lag_ratio=0.16), FadeIn(labels, lag_ratio=0.16)], 0.7),
        ])

    def b17(self):
        title = mono("Rs per (req/s)", INK, 22).move_to(point(-1.1, 2.18))
        baseline = link(point(-4.65, -1.72), point(2.45, -1.72))
        columns = VGroup()
        for x, cores, value, color in zip((-3.65, -1.1, 1.45), CORES, (27, 40, 154), (YELLOW, ORANGE, RED)):
            h = value * 0.02
            bar = fill(0.82, h, color, 0.85).move_to(point(x, -1.72 + h / 2))
            columns.add(VGroup(bar, mono(str(value), color, 21).next_to(bar, UP, buff=0.14),
                               mono(f"{cores} cores", GREY, 17).move_to(point(x, -2.04))))
        self.cost = VGroup(title, baseline, columns)
        self.seq([
            (lambda: [FadeOut(self.chart), FadeIn(title), Create(baseline)], 0.55),
            (lambda: LaggedStart(*[FadeIn(c, shift=UP * 0.22) for c in columns], lag_ratio=0.3), 1.1),
        ])

    def b18(self):
        gate = VGroup(panel(1.4, 1.28, ORANGE), self.lock()).move_to(point(-0.5, 0.25))
        gates = VGroup(*[
            VGroup(panel(0.94, 0.94, ORANGE), self.lock().scale(0.75)).move_to(point(x, 0.25))
            for x in (-2.45, -1.15, 0.15, 1.45)
        ])
        names = VGroup(*[mono(f"shard {i}", GREY, 15).next_to(g, DOWN, buff=0.16)
                         for i, g in enumerate(gates, 1)])
        self.shards = VGroup(gates, names)
        self.seq([
            (lambda: [FadeOut(self.cost), GrowFromCenter(gate)], 0.55),
            (lambda: [ReplacementTransform(gate, gates), FadeIn(names, lag_ratio=0.16)], 0.85),
        ])

    def b19(self):
        higher = self.ceiling.copy().shift(UP * 1.0)
        still = mono("new ceiling", RED, 18).next_to(higher.get_end(), RIGHT, buff=0.18)
        self.higher_limit = VGroup(higher, still)
        self.seq([
            (lambda: Create(higher.shift(DOWN * 1.0)), 0.45),
            (lambda: [higher.animate.shift(UP * 1.0), FadeIn(still, shift=UP * 0.18)], 0.85),
        ])

    # Resize, deploy and lose the only server.
    def b20(self):
        axis = VGroup(link(point(3.65, 1.5), point(6.5, 1.5)),
                      link(point(3.65, 1.5), point(3.65, 2.68)))
        curve = VMobject().set_points_smoothly([point(x, y) for x, y in
            ((3.65, 1.63), (4.45, 1.65), (5.22, 1.74), (5.65, 1.88), (6.03, 2.15), (6.42, 2.62))]
        ).set_stroke(GREEN, 2.5)
        dot = Dot(point(5.36, 1.77), radius=0.07, color=GREEN)
        marker = VGroup(link(dot.get_center(), point(5.36, 1.5), GREEN, dashed=True),
                        dot, mono("62%", GREEN, 16).move_to(point(5.2, 2.05)))
        labels = VGroup(mono("wait", GREY, 13).move_to(point(3.98, 2.56)),
                        mono("busy", GREY, 13).move_to(point(6.21, 1.27)))
        self.wait_chart = VGroup(axis, curve, marker, labels)
        self.seq([
            (lambda: [FadeOut(self.shards), FadeOut(self.higher_limit), FadeIn(self.stage)], 0.65),
            (lambda: [FadeIn(axis), Create(curve), FadeIn(labels)] + self.meters_to(wait=60), 0.8),
            (lambda: FadeIn(marker, scale=0.8), 0.55),
        ])

    def b21(self):
        self.power = self.power_icon()
        self.resizing = mono("resizing", GREY, 21).move_to(point(-0.5, -1.15))
        self.machine.save_state()
        self.seq([
            (lambda: [FadeOut(self.wait_chart), self.machine[0].animate.set_stroke(GREY),
                      self.machine[1].animate.set_color(DIM), self.machine[3].animate.set_color(GREY),
                      FadeIn(self.power), FadeIn(self.resizing)] + self.meters_to(wait=5000), 0.75),
        ])

    def b22(self):
        time, timer = self.countdown(300, -1.68, lambda s: f"{s // 60}:{s % 60:02d}")
        self.seq([
            (lambda: FadeIn(timer), 0.4),
            (lambda: [time.animate(rate_func=linear).set_value(0),
                      LaggedStart(*[d.animate.set_color(RED) for d in self.people], lag_ratio=0.22)], 2.6),
            (lambda: [FadeOut(timer), FadeOut(self.power), FadeOut(self.resizing),
                      self.people.animate.set_color(GREY), Transform(self.machine, self.machine.saved_state.copy())]
                     + self.meters_to(wait=60), 0.65),
        ])

    def b23(self):
        deploy = card("deploy", YELLOW, 17).move_to(point(-3.96, 0.2))
        time, timer = self.countdown(20, -1.68, lambda s: f"{s:02d} s")
        racks = self.machine[0]
        lights = self.machine[1]
        steps = [
            (lambda: FadeIn(deploy), 0.35),
            (lambda: deploy.animate.move_to(racks), 0.55),
            (lambda: [FadeOut(deploy), FadeIn(timer), racks.animate.set_stroke(RED),
                      lights.animate.set_color(RED)], 0.35),
        ]
        for remaining, color in ((15, DIM), (10, RED), (5, DIM), (0, RED)):
            steps.append((lambda remaining=remaining, color=color: [
                time.animate(rate_func=linear).set_value(remaining), racks.animate.set_stroke(color),
            ], 0.45))
        steps.append((lambda: [FadeOut(timer), racks.animate.set_stroke(BLUE),
                              lights.animate.set_color(GREEN)], 0.45))
        self.seq(steps)

    def b24(self):
        self.calculation = mono("20 s × 2/day × 365 days ≈ 4 hours/year", ORANGE, 23)
        self.calculation.move_to(point(-0.5, -1.68))
        self.seq([(lambda: Write(self.calculation), 1.35)])

    def b25(self):
        width = 8.0
        year = fill(width, 0.23, GREEN).move_to(point(-0.5, -1.62))
        sliver = fill(width * 0.001, 0.23, RED).move_to(year).align_to(year, RIGHT)
        labels = VGroup(mono("1 year", GREY, 16).next_to(year, DOWN, buff=0.16),
                        mono("99.9% up", GREEN, 18).next_to(year, UP, buff=0.13))
        months = VGroup(*[
            link(year.get_left() + RIGHT * (width * month / 12) + DOWN * 0.12,
                 year.get_left() + RIGHT * (width * month / 12) + DOWN * 0.23, GREY, 1.5)
            for month in range(1, 12)
        ])
        self.year = VGroup(year, sliver, labels, months)
        self.seq([
            (lambda: [FadeOut(self.calculation), GrowFromEdge(year, LEFT), FadeIn(labels),
                      FadeIn(months, lag_ratio=0.06)], 0.75),
            (lambda: FadeIn(sliver), 0.45),
        ])

    def b26(self):
        sliver = self.year[1]
        zoom = panel(2.22, 0.56, RED).move_to(point(3.45, -2.57))
        hours = mono("8.8 hours", RED, 21).move_to(zoom)
        leaders = VGroup(link(sliver.get_bottom(), zoom.get_top() + LEFT * 0.9, RED, 1.5),
                         link(sliver.get_bottom(), zoom.get_top() + RIGHT * 0.9, RED, 1.5))
        self.inset = VGroup(leaders, zoom, hours)
        self.seq([
            (lambda: [Flash(sliver.get_top(), color=RED, flash_radius=0.22), Create(leaders)], 0.55),
            (lambda: [GrowFromCenter(zoom), FadeIn(hours)], 0.65),
        ])

    def b27(self):
        mark = cross(self.machine[0])
        name = mono("single point of failure", RED, 23).move_to(point(-0.5, -1.42))
        self.failure = VGroup(mark, name)
        self.seq([
            (lambda: [FadeOut(self.year), FadeOut(self.inset), Create(mark),
                      self.edges.animate.set_stroke(RED), self.machine[1].animate.set_color(RED),
                      self.people.animate.set_color(RED)] + self.meters_to(wait=5000), 0.7),
            (lambda: FadeIn(name, shift=DOWN * 0.16), 0.6),
        ])

    def b28(self):
        bottom = 0.65
        x = 2.85
        height = 1.9
        frame = panel(0.46, height).move_to(point(x, bottom + height / 2))
        load = fill(0.34, height, YELLOW).move_to(frame)
        ceiling_y = bottom + height * LIMIT / 2500
        self.future_ceiling = link(point(-2.2, ceiling_y), point(3.6, ceiling_y), RED, 2, dashed=True)
        limit = mono("833 req/s", RED, 17).next_to(self.future_ceiling, DOWN, buff=0.12).shift(RIGHT * 1.6)
        need = mono("need 2,500", YELLOW, 17).next_to(frame, UP, buff=0.18)
        self.demand = VGroup(frame, load, limit, need, self.future_ceiling)
        self.seq([
            (lambda: [FadeOut(self.failure[1]), Create(self.future_ceiling), FadeIn(limit), FadeIn(frame)]
                     + self.meters_to(users=10000, rps=2500), 0.8),
            (lambda: [GrowFromEdge(load, DOWN), FadeIn(need)], 0.85),
        ])

    def b29(self):
        biggest = server("64 cores").stretch_to_fit_height(2.06).stretch(1.35, 0).move_to(SERVER)
        self.machine.save_state()
        self.seq([
            (lambda: [Transform(self.machine, biggest),
                      Transform(self.edges, self.stage_links(biggest).set_stroke(RED))], 0.85),
            (lambda: Indicate(self.future_ceiling, color=RED, scale_factor=1), 0.55),
        ])

    # Start simple, then split the server.
    def b30(self):
        check = trace([point(-2.02, -1.63), point(-1.84, -1.82), point(-1.52, -1.42)], GREEN)
        text = mono("scale up first", GREEN, 23).next_to(check, RIGHT, buff=0.22)
        self.first = VGroup(check, text)
        recovered = self.machine.saved_state.copy()
        recovered[1].set_color(GREEN)
        self.seq([
            (lambda: [FadeOut(self.demand), FadeOut(self.failure[0]), Transform(self.machine, recovered),
                      Transform(self.edges, self.stage_links(recovered)), self.people.animate.set_color(GREY)]
                     + self.meters_to(users=2000, rps=500, wait=60), 0.75),
            (lambda: [Create(check), FadeIn(text)], 0.55),
        ])

    def b31(self):
        box = panel(1.25, 0.75, GREEN).move_to(point(-2.9, 0.4))
        one = mono("one machine", GREEN, 17).move_to(point(-2.9, -0.65))
        nodes = VGroup(*[panel(0.55, 0.38, BLUE).move_to(point(x, y))
                         for x, y in ((0.4, 0.6), (1.55, 1.05), (2.7, 0.6), (1.55, -0.05))])
        wires = VGroup(*[link(nodes[i], nodes[j], DIM, 2)
                         for i, j in ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))])
        many = mono("many moving parts", GREY, 17).move_to(point(1.55, -0.65))
        self.comparison = VGroup(box, one, wires, nodes, many)
        self.seq([
            (lambda: [FadeOut(self.first), FadeOut(self.stage), FadeIn(self.comparison)], 0.7),
            (lambda: Indicate(box, color=GREEN, scale_factor=1.12), 0.65),
        ])

    def b32(self):
        self.tradeoffs = VGroup(*[VGroup(panel(w, 0.62, c), mono(t, c, 17)) for w, c, t in
            ((1.55, RED, "ceiling"), (1.42, YELLOW, "price"), (3.2, ORANGE, "single point of failure"))
        ]).arrange(RIGHT, buff=0.24).move_to(point(-0.5, -1.84))
        self.seq([(lambda: FadeIn(self.tradeoffs, lag_ratio=0.24, shift=UP * 0.15), 1.1)])

    def b33(self):
        self.small_servers = VGroup(*[
            server(f"server {i}").scale(0.78).move_to(SERVER + UP * y)
            for i, y in enumerate((1.18, 0, -1.18), 1)
        ])
        self.fan = VGroup(*[self.stage_links(s) for s in self.small_servers])
        copies = VGroup(self.machine, self.machine.copy(), self.machine.copy())
        self.seq([
            (lambda: [FadeOut(self.comparison), FadeOut(self.tradeoffs),
                      FadeIn(self.people), FadeIn(self.db), FadeIn(copies)], 0.65),
            (lambda: [ReplacementTransform(copies, self.small_servers), Create(self.fan)], 0.95),
        ])

    def b34(self):
        self.three_price = self.price_tag(("3 × Rs 8,000 = Rs 24,000", "900 req/s"), GREEN)
        self.seq([
            (lambda: FadeIn(self.three_price, shift=LEFT * 0.25), 0.65),
            (lambda: Indicate(self.three_price[1][1], color=GREEN, scale_factor=1.08), 0.55),
        ])

    def b35(self):
        failed = self.small_servers[2]
        self.small_failure = cross(failed[0], size=0.34)
        arrow = Arrow(point(-2.0, -1.95), point(1.0, -1.95), buff=0, color=BLUE)
        text = mono("scale out (horizontal)", BLUE, 19).next_to(arrow, DOWN, buff=0.16)
        self.horizontal = VGroup(arrow, text)
        paths = [[self.people.get_right(), s[0].get_left(), s[0].get_right(), self.db[1].get_left()]
                 for s in self.small_servers[:2]]
        flows = [self.stream(path, 4, GREEN) for path in paths]
        self.seq([
            (lambda: [FadeOut(self.three_price), Create(self.small_failure),
                      self.fan[2].animate.set_stroke(RED), failed[1].animate.set_color(RED)], 0.5),
            (lambda: [Create(arrow), FadeIn(text), *[edge.animate.set_stroke(GREEN) for edge in self.fan[:2]],
                      AnimationGroup(*[motion for _, motion in flows], lag_ratio=0.16)], 1.5),
        ])
        for dots, _ in flows:
            self.remove(*dots)

    def b36(self):
        rows = VGroup(self.recap_item(1, "scale up first", GREEN),
                      self.recap_item(2, "hard ceiling", RED),
                      self.recap_item(3, "price outruns speed", YELLOW),
                      self.recap_item(4, "single point of failure", ORANGE))
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.34).move_to(point(-0.5, 0.18))
        self.recap = rows
        self.seq([
            (lambda: [FadeOut(m) for m in (self.people, self.db, self.fan, self.small_servers,
                                          self.small_failure, self.horizontal)], 0.55),
            (lambda: FadeIn(rows[0], shift=UP * 0.16), 0.6),
        ])

    def b37(self):
        self.seq([(lambda: FadeIn(self.recap[1:3], lag_ratio=0.4, shift=UP * 0.16), 0.95)])

    def b38(self):
        self.seq([(lambda: FadeIn(self.recap[3], shift=UP * 0.16), 0.65)])

    def b39(self):
        q = heading("?", 76, YELLOW).move_to(point(-3.15, 0.2))
        routes = VGroup(*[link(self.people.get_right(), s[0].get_left(), DIM, dashed=True)
                          for s in self.small_servers])
        next_part = heading("Next · Part 4", 38).move_to(point(-0.5, -2.07))
        self.small_servers[2][1].set_color(GREEN)
        self.seq([
            (lambda: [FadeOut(self.recap), FadeIn(self.people), FadeIn(self.small_servers), Create(routes)], 0.8),
            (lambda: FadeIn(q, scale=0.65), 0.55),
            (lambda: Write(next_part), 0.9),
        ])
