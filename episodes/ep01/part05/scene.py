"""Episode 1, Part 5: how the load balancer detects a failed server."""

import numpy as np
from manim import (
    DOWN, LEFT, RIGHT, UP, AnimationGroup, Arc, Circle, Create, Dot, FadeIn,
    FadeOut, Flash, Indicate, Rectangle, RoundedRectangle, Text, Transform,
    UpdateFromAlphaFunc, ValueTracker, VGroup, VMobject, Write, linear,
)

from kit.icons import badge, card, cross, crowd, cylinder, link, load_balancer, mono, server
from kit.look import BG, BLUE, DIM, GREEN, GREY, INK, ORANGE, PANEL, RED, SERIF, TEAL, YELLOW
from kit.scene import EpisodeScene, Meter


def point(x, y):
    return np.array([x, y, 0.0])


CLIENTS = point(-5.8, 0)
LB = point(-2.8, 0)
SERVERS = tuple(point(0.2, y) for y in (1.8, 0, -1.8))
DB = point(5.0, 0)
DETAIL = point(3.56, -2.57)
NORMAL_LOAD, FAILOVER_LOAD = 0.56, 0.83
NORMAL_WAIT, FAILOVER_WAIT = 17, 63


class Part(EpisodeScene):
    def panel(self, width, height, center, color=DIM):
        return RoundedRectangle(
            width=width, height=height, corner_radius=0.12, stroke_color=color,
            stroke_width=1.5, fill_color=PANEL, fill_opacity=1,
        ).move_to(center)

    def heading(self, name, size, color, center):
        return Text(name, font=SERIF, font_size=size, color=color).move_to(center)

    def note(self, name, color=INK, size=23, center=DETAIL):
        return mono(name, color, size).move_to(center)

    def build_stage(self):
        self.clients = crowd(CLIENTS, n=50, radius=0.69, color=GREEN)
        client_label = mono("clients", GREY, 16).move_to(CLIENTS + DOWN)
        self.lb = load_balancer().scale(0.85)
        self.lb.shift(LB - self.lb[0].get_center())
        self.racks = [server(f"server {i + 1}").scale(0.82) for i in range(3)]
        for rack, center in zip(self.racks, SERVERS):
            rack.shift(center - rack[0].get_center())
        self.db = cylinder("database", TEAL).scale(0.9)
        self.db.shift(DB - self.db[1].get_center())

        incoming = link(self.clients.get_right(), self.lb[0].get_left())
        self.fork = self.lb[0].get_right() + RIGHT * 0.28
        self.ports = [rack[0].get_left() + LEFT * 0.24 for rack in self.racks]
        self.routes = [link(self.lb[0].get_right(), rack[0].get_left(), BLUE, 2)
                       for rack in self.racks]
        self.db_routes = VGroup()
        for rack, dy in zip(self.racks, (0.28, 0.0, -0.28)):
            start = rack[0].get_right()
            port = self.db[1].get_left() + UP * dy
            self.db_routes.add(self.trace((start, point(2.14, start[1]), port), DIM))
        self.wiring = VGroup(incoming, *self.routes, self.db_routes).set_z_index(-1)
        self.stage = VGroup(self.clients, client_label, self.lb, *self.racks, self.db)
        self.dead = cross(self.racks[2][0], size=0.29, width=5).set_z_index(2)

        self.cpu = [ValueTracker(NORMAL_LOAD), ValueTracker(NORMAL_LOAD), ValueTracker(0)]
        self.bars = VGroup(*[self.add_cpu_bar(rack[0], load) for rack, load in zip(self.racks, self.cpu)])
        self.remove(*self.bars)

        self.status_table = VGroup(self.panel(2.95, 1.46, point(-4.6, 2.45)))
        self.status_table.add(self.note("SERVER", GREY, 13, point(-5.31, 2.99)),
                              self.note("STREAK", GREY, 13, point(-3.85, 2.99)),
                              link(point(-5.92, 2.83), point(-3.27, 2.83), DIM, 1))
        self.dots, self.streaks = [], []
        for i in range(3):
            y = 2.59 - i * 0.33
            color = GREEN if i < 2 else GREY
            dot = Dot(point(-4.52, y), radius=0.072, color=color)
            state = self.note("0 fails", GREY, 15, point(-3.85, y))
            self.dots.append(dot)
            self.streaks.append(state)
            self.status_table.add(dot, state, self.note(f"server {i + 1}", INK, 15, point(-5.31, y)))

        self.frames, self.values = self.build_meters([
            Meter("rps", "requests/s", 500),
            Meter("failed", "failed/s", 167),
            Meter("wait", "wait", NORMAL_WAIT, "ms"),
        ], center=point(2.98, 3.31))
        self.values[1].add_updater(
            lambda m: m.set_color(RED if self.meter["failed"].get_value() >= 0.5 else GREEN)
        )
        self.values[2].add_updater(lambda m: m.set_color(self.wait_color()))

    def wait_color(self):
        wait = self.meter["wait"].get_value()
        if wait >= 1000:
            return RED
        if wait >= FAILOVER_WAIT - 0.5:
            return YELLOW
        return GREEN

    def trace(self, points, color, width=1.7):
        return VMobject(stroke_color=color, stroke_width=width).set_points_as_corners(points)

    def status(self, i, health=GREEN, streak="0 fails", color=GREY):
        target = mono(streak, color, 15).move_to(self.streaks[i])
        return [self.dots[i].animate.set_color(health), Transform(self.streaks[i], target)]

    def route(self, i, color):
        return self.routes[i].animate.set_stroke(color)

    def loads(self, *levels):
        return [cpu.animate.set_value(level) for cpu, level in zip(self.cpu, levels)]

    def reset_routes(self):
        return [anim for i in range(3) for anim in (*self.status(i), self.route(i, BLUE))]

    def flight(self, label, color, points, arrival=None):
        """Advance a packet along a route and optionally change its color on arrival."""
        path = self.trace(points, color)
        packet = card(label, color, 15).move_to(points[0]).set_z_index(4).set_opacity(0)

        def fly(mob, alpha):
            distance = min(1, alpha / 0.79)
            opacity = min(1, alpha / 0.12, (1 - alpha) / 0.13)
            mob.move_to(path.point_from_proportion(distance)).set_opacity(opacity)
            mob[0].set_fill(arrival if arrival and distance == 1 else color, opacity=opacity)

        return UpdateFromAlphaFunc(packet, fly, rate_func=linear, remover=True)

    def branch(self, i, name="req", color=YELLOW, *, reply=False, arrival=None):
        path = (self.fork, self.ports[i])
        return self.flight(name, color, path[::-1] if reply else path, arrival)

    def dispatch(self, indices, failed=None, *, numbered=False):
        return AnimationGroup(*[
            self.branch(i, str(i + 1) if numbered else "req", arrival=RED if i == failed else None)
            for i in indices
        ], lag_ratio=0.61)

    def probes(self, indices, name, color, *, reply=False, lag=0.18):
        return AnimationGroup(*[self.branch(i, name, color, reply=reply) for i in indices],
                              lag_ratio=lag)

    def ping(self, position, color):
        return Flash(position, color=color, flash_radius=0.20, line_length=0.13)

    def live_label(self, label, position, size):
        first, first_color = label()
        display = self.note(first, first_color, size, position)
        last = (first, first_color)

        def update(m):
            nonlocal last
            current = label()
            if current != last:
                value, color = current
                m.become(self.note(value, color, size, position))
                m.text = value
                last = current

        display.add_updater(update)
        return display

    # Cold open and active polling.
    def b00(self):
        self.build_stage()
        self.racks[2][1].set_color(RED)
        self.racks[2][0].set_stroke(DIM)
        self.seq([
            (lambda: [FadeIn(self.stage, lag_ratio=0.08), Create(self.wiring),
                      FadeIn(self.status_table), FadeIn(self.frames), FadeIn(self.values),
                      FadeIn(self.bars), Create(self.dead)], 0.95),
            (lambda: self.dispatch((0, 1, 2, 0, 1, 2), failed=2), 2.85),
        ])

    def b01(self):
        self.question = self.heading("?", 58, YELLOW, LB + UP * 1.1)
        self.seq([
            (lambda: FadeIn(self.question, scale=0.60), 0.42),
            (lambda: Indicate(self.lb[0], color=YELLOW, scale_factor=1.09), 0.72),
        ])

    def b02(self):
        shade = Rectangle(width=13.8, height=7.0, fill_color=BG, fill_opacity=1,
                          stroke_width=0).move_to(point(0, 0.25)).set_z_index(3)
        kicker = mono("Episode 1 · Part 5", YELLOW, 20).move_to(point(0, 0.76))
        title = self.heading("How it knows a server died", 50, INK, point(0, -0.02))
        rules = VGroup(*[link(point(side * 1.67, 0.76), point(side * 2.23, 0.76), DIM, 1.5)
                         for side in (-1, 1)])
        title_card = VGroup(kicker, title, rules).set_z_index(4)
        self.corner = mono("Episode 1 · Part 5", GREY, 16).move_to(point(-5.42, 3.51))
        self.pin(self.corner)
        self.seq([
            (lambda: [FadeOut(self.question), FadeIn(shade)], 0.45),
            (lambda: [FadeIn(kicker, shift=UP * 0.10), Create(rules), Write(title)], 1.35),
            (lambda: [FadeOut(shade), FadeOut(title_card), FadeIn(self.corner),
                      FadeOut(self.dead), self.racks[2][1].animate.set_color(GREEN),
                      self.racks[2][0].animate.set_stroke(BLUE), *self.status(2),
                      *self.loads(NORMAL_LOAD, NORMAL_LOAD, NORMAL_LOAD),
                      *self.meters_to(failed=0)], 0.55),
        ])

    def b03(self):
        self.cadence = VGroup(
            self.panel(3.47, 0.64, DETAIL),
            self.note("GET /health", INK, 20, DETAIL + LEFT * 0.43),
            self.note("2 s", GREY, 19, DETAIL + RIGHT * 1.10),
        )
        self.seq([
            (lambda: FadeIn(self.cadence, shift=UP * 0.12), 0.36),
            (lambda: self.probes(range(3), "/health", GREY), 0.84),
            (lambda: Indicate(self.cadence[2], color=YELLOW, scale_factor=1.14), 1.16),
            (lambda: self.probes(range(3), "/health", GREY), 0.84),
        ])

    def b04(self):
        self.seq([
            (lambda: self.probes(range(3), "200", GREEN, reply=True), 1.12),
            (lambda: [Indicate(dot, color=GREEN, scale_factor=1.55) for dot in self.dots], 0.58),
        ])

    def timer(self, clock, center):
        track = Circle(radius=0.53, stroke_color=DIM, stroke_width=2).move_to(center)
        arc = Arc(radius=0.53, start_angle=np.pi / 2, angle=-2 * np.pi, arc_center=center,
                  color=YELLOW, stroke_width=3)
        whole = arc.copy()
        arc.add_updater(lambda m: m.pointwise_become_partial(whole, 0, max(0.001, clock.get_value())))

        def read_clock():
            value = clock.get_value()
            return f"{value:.1f} s", YELLOW if value >= 0.05 else RED

        return VGroup(track, arc, self.live_label(read_clock, center, 21))

    def b05(self):
        clock = ValueTracker(1)
        timer = self.timer(clock, point(3.65, -1.15))
        self.seq([
            (lambda: [FadeOut(self.cadence), FadeIn(timer), self.branch(2, "/health", GREY)], 0.66),
            (lambda: clock.animate(rate_func=linear).set_value(0), 1.00),
            (lambda: [FadeOut(timer), *self.status(2, GREEN, "1 fail", RED)], 0.46),
        ])

    def b06(self):
        self.quiz = self.heading("?", 61, YELLOW, point(-1.77, 1.83))
        self.seq([
            (lambda: [FadeIn(self.quiz, scale=0.65), self.clients.animate.set_opacity(0.27),
                      self.lb[1].animate.set_stroke(opacity=0.35)], 0.56),
            (lambda: Indicate(self.streaks[2], color=RED, scale_factor=1.14), 0.68),
        ])

    def b07(self):
        middle = (self.fork + self.ports[0]) / 2
        self.seq([
            (lambda: [FadeOut(self.quiz), self.clients.animate.set_opacity(1),
                      self.lb[1].animate.set_stroke(opacity=1), *self.status(2)], 0.46),
            (lambda: self.flight("/health", GREY, (self.fork, middle, middle + DOWN * 0.70)), 1.12),
            (lambda: [self.branch(0, "200", GREEN, reply=True),
                      Indicate(self.racks[0][1], color=GREEN, scale_factor=1.10)], 0.84),
        ])

    def b08(self):
        self.false_alarm = self.note("false alarm", RED)
        self.seq([
            (lambda: [FadeIn(self.false_alarm), *self.status(0, RED, "1 fail", RED),
                      self.route(0, DIM), *self.loads(0, FAILOVER_LOAD, FAILOVER_LOAD)], 0.68),
            (lambda: self.dispatch((1, 2, 1, 2, 1, 2)), 2.0),
        ])

    # Consecutive failures and consecutive passes.
    def b09(self):
        self.out_rule = self.note("3 fails in a row → out", RED)
        self.seq([
            (lambda: [FadeOut(self.false_alarm), FadeIn(self.out_rule), *self.status(0),
                      self.route(0, BLUE), FadeIn(self.dead), self.racks[2][1].animate.set_color(RED),
                      *self.loads(NORMAL_LOAD, NORMAL_LOAD, 0), *self.meters_to(failed=167)], 0.51),
            *[(lambda n=n: [*self.status(2, GREEN, "1 fail" if n == 1 else "2 fails", RED),
                             self.branch(2, "/health", GREY, arrival=RED)], 0.68) for n in (1, 2)],
            (lambda: [*self.status(2, RED, "3 fails", RED), self.route(2, DIM),
                      self.ping(self.ports[2], RED), *self.loads(FAILOVER_LOAD, FAILOVER_LOAD, 0),
                      *self.meters_to(failed=0)], 0.64),
        ])

    def b10(self):
        self.in_rule = self.note("2 passes in a row → back in", GREEN)
        self.seq([
            (lambda: [FadeOut(self.out_rule), FadeIn(self.in_rule), FadeOut(self.dead),
                      self.racks[2][1].animate.set_color(GREEN)], 0.46),
            (lambda: [*self.status(2, RED, "1 pass", GREEN), self.branch(2, "200", GREEN, reply=True)], 0.74),
            (lambda: [*self.status(2, GREEN, "2 passes", GREEN), self.branch(2, "200", GREEN, reply=True),
                      self.route(2, BLUE), *self.loads(NORMAL_LOAD, NORMAL_LOAD, NORMAL_LOAD)], 0.79),
        ])

    def result_strip(self, results, center, spacing=0.78):
        strip = VGroup(*[card(name, color, 16) for name, color in results])
        for i, item in enumerate(strip):
            item.move_to(center + RIGHT * spacing * (i - (len(strip) - 1) / 2))
        return strip

    def b11(self):
        results = (("fail", RED), ("pass", GREEN), ("fail", RED), ("pass", GREEN))
        self.flap = self.result_strip(results, DETAIL, 1.00)
        steps = [(lambda: [FadeOut(self.in_rule), *self.status(2)], 0.33)]
        for index, (name, color) in enumerate(results):
            passed = color == GREEN
            steps.append((lambda i=index, ok=passed, c=color: [
                FadeIn(self.flap[i], shift=UP * 0.10),
                *self.status(1, c, "1 pass" if ok else "1 fail", c),
                self.route(1, BLUE if ok else DIM),
                self.branch(1, "req", c, reply=not ok),
            ], 0.61))
        self.seq(steps)

    def b12(self):
        guard = self.note("2 passes to return", GREEN)
        self.seq([
            (lambda: [FadeOut(self.flap), FadeIn(guard), *self.status(1, RED, "1 fail", RED),
                      self.route(1, DIM), self.branch(1, "timeout", RED, reply=True)], 0.62),
            (lambda: [*self.status(1, RED, "1 pass", GREEN),
                      self.branch(1, "200", GREEN, reply=True)], 0.72),
            (lambda: [*self.status(1, GREEN, "2 passes", GREEN), self.route(1, BLUE),
                      self.branch(1, "200", GREEN, reply=True)], 0.75),
            (lambda: FadeOut(guard), 0.28),
        ])

    def b13(self):
        start = point(1.65, -2.40)
        slots = [start + RIGHT * (1.43 * i) for i in range(4)]
        rail = link(slots[0], slots[-1], DIM, 2)
        cursor = Dot(slots[0], radius=0.08, color=YELLOW)
        marks = [VGroup(link(p + DOWN * 0.12, p + UP * 0.17, RED if i else GREY, 3),
                        self.note(f"{i * 2} s", RED if i else GREY, 17, p + DOWN * 0.37))
                 for i, p in enumerate(slots)]
        self.timeline = VGroup(rail, cursor, *marks)
        self.seq([
            (lambda: [Create(rail), FadeIn(cursor), FadeIn(marks[0]), FadeIn(self.dead),
                      self.racks[2][1].animate.set_color(RED), *self.status(1),
                      *self.loads(NORMAL_LOAD, NORMAL_LOAD, 0), *self.meters_to(failed=167)], 0.48),
            *[(lambda i=i: [cursor.animate.move_to(slots[i]), FadeIn(marks[i]),
                            self.ping(slots[i], RED)], 0.68) for i in (1, 2, 3)],
        ])

    def b14(self):
        lost = ValueTracker(0)
        total = self.live_label(lambda: (f"{round(lost.get_value()):,}", RED),
                                point(3.56, -1.72), 46)
        caption = self.note("failed requests", GREY, 17, point(3.56, -2.29))
        self.impact = VGroup(total, caption)
        self.seq([
            (lambda: [FadeOut(self.timeline), FadeIn(self.impact)], 0.46),
            (lambda: [lost.animate(rate_func=linear).set_value(1000),
                      self.dispatch((0, 1, 2, 0, 1, 2), failed=2)], 1.95),
            (lambda: [*self.status(2, RED, "3 fails", RED), self.route(2, DIM),
                      *self.meters_to(failed=0), *self.loads(FAILOVER_LOAD, FAILOVER_LOAD, 0)], 0.51),
        ])
        total.clear_updaters()

    def b15(self):
        sender = point(-4.28, 0.09)
        self.seq([
            (lambda: [FadeOut(self.impact),
                      self.flight("#42", RED, (self.ports[2], self.fork, sender))], 1.16),
            (lambda: self.flight("#42 retry", YELLOW, (sender, self.fork, self.ports[0]), GREEN), 1.44),
            (lambda: [self.ping(self.ports[0], GREEN),
                      self.flight("#42", GREEN, (self.ports[0], self.fork, sender))], 0.86),
        ])

    def b16(self):
        waiting = VGroup(*self.clients[::9])
        self.seq([
            (lambda: waiting.animate.set_color(YELLOW), 0.57),
            (lambda: waiting.animate.set_color(GREEN), 0.70),
        ])

    # Passive detection observes errors on the request path.
    def b17(self):
        self.traffic_view = self.note("real traffic", YELLOW)
        self.seq([
            (lambda: [FadeIn(self.traffic_view), self.route(2, BLUE), *self.status(2),
                      *self.meters_to(failed=167)], 0.48),
            (lambda: self.dispatch((0, 1, 2)), 1.23),
            (lambda: self.probes([2], "500", RED, reply=True), 0.79),
        ])

    def b18(self):
        self.passive_clock = self.note("< 1 s", RED, 33, point(3.56, -1.57))
        self.errors = self.result_strip([("500", RED)] * 5, DETAIL, 0.71)
        self.seq([
            (lambda: [FadeOut(self.traffic_view), FadeIn(self.passive_clock)], 0.41),
            (lambda: AnimationGroup(*[AnimationGroup(
                self.branch(2, "500", RED, reply=True), FadeIn(error, shift=UP * 0.16),
                lag_ratio=0.53,
            ) for error in self.errors], lag_ratio=0.62), 1.53),
            (lambda: [*self.status(2, RED, "5 errors", RED), self.route(2, DIM),
                      *self.meters_to(failed=0), self.ping(self.fork, RED)], 0.48),
        ])

    def b19(self):
        center = point(3.43, -2.21)
        panel = self.panel(4.56, 1.30, center)
        names = VGroup(self.note("passive: fast when busy", GREEN, 19, center + UP * 0.31),
                       self.note("active: works when quiet", GREY, 19, center + DOWN * 0.31))
        self.modes = VGroup(panel, *names)
        self.seq([
            (lambda: [FadeOut(VGroup(self.errors, self.passive_clock)), FadeIn(panel), FadeIn(names[0])], 0.56),
            (lambda: [FadeIn(names[1]), self.probes((0, 1), "/health", GREY)], 0.93),
        ])

    # Follow the health probe into the app and its shared dependency.
    def b20(self):
        self.checklist_heading = self.note("GET /health", GREY, 21, point(2.18, 1.77))
        self.checklist_rule = link(point(0.86, 1.49), point(3.50, 1.49), DIM, 1.5)
        self.checklist = VGroup(self.panel(3.14, 1.72, point(2.18, 1.22)),
                                self.checklist_heading, self.checklist_rule)
        socket = point(0.94, 1.21)
        self.seq([
            (lambda: [FadeOut(self.modes), FadeOut(self.dead),
                      self.racks[2][1].animate.set_color(GREEN), *self.status(2), self.route(2, BLUE),
                      *self.loads(NORMAL_LOAD, NORMAL_LOAD, NORMAL_LOAD)], 0.53),
            (lambda: [self.zoom_to(point(1.54, 1.30), width=9.9), FadeOut(self.status_table),
                      FadeOut(self.lb[2]), FadeOut(self.racks[2][3])], 0.85),
            (lambda: [FadeIn(self.checklist, shift=RIGHT * 0.13),
                      self.flight("/health", GREY, (self.racks[0][0].get_right(), socket))], 0.70),
        ])

    def b21(self):
        self.app_check = self.note("app running ✓", GREEN, 19, point(2.18, 1.20))
        self.db_check = self.note("database reachable ✓", GREEN, 16, point(2.18, 0.77))
        self.seq([
            (lambda: FadeIn(self.app_check, shift=RIGHT * 0.13), 0.60),
            (lambda: [FadeIn(self.db_check, shift=RIGHT * 0.13),
                      self.flight("ping", TEAL, (point(3.7, 1.02), point(3.94, 0.62),
                                                  self.db[1].get_left()))], 0.90),
        ])

    def b22(self):
        self.hiccup = self.note("3 s hiccup", RED, 22, point(5.0, 1.21))
        self.seq([
            (lambda: [FadeOut(VGroup(self.checklist, self.app_check, self.db_check)),
                      self.zoom_reset(), FadeIn(self.status_table),
                      FadeIn(self.lb[2]), FadeIn(self.racks[2][3])], 0.78),
            (lambda: [FadeIn(self.hiccup), self.db_routes.animate.set_stroke(RED),
                      Indicate(self.db[5], color=RED, scale_factor=1.11)], 0.75),
            (lambda: [self.probes(range(3), "timeout", RED, reply=True, lag=0.0),
                      *[anim for i in range(3) for anim in self.status(i, GREEN, "1 fail", RED)]], 1.15),
        ])

    def b23(self):
        stopped = self.note("0 serving", RED, 28)
        bounces = [
            self.flight("req", YELLOW, (point(-4.08, y), self.fork, point(-4.08, y)), RED)
            for y in (-0.13, 0.0, 0.13)
        ]
        self.seq([
            (lambda: [FadeOut(self.hiccup), FadeIn(stopped), self.db_routes.animate.set_stroke(DIM),
                      *[anim for i in range(3) for anim in (*self.status(i, RED, "3 fails", RED),
                                                          self.route(i, DIM))],
                      *self.loads(0, 0, 0), *self.meters_to(failed=500)], 0.58),
            (lambda: AnimationGroup(*bounces, lag_ratio=0.47), 1.45),
            (lambda: FadeOut(stopped), 0.26),
        ])

    def b24(self):
        lesson = VGroup(self.checklist, self.app_check, self.db_check)
        strike = link(self.db_check.get_left(), self.db_check.get_right(), RED, 2.4)
        self.seq([
            (lambda: FadeIn(lesson, shift=UP * 0.12), 0.54),
            (lambda: [self.db_check.animate.set_color(GREY), Create(strike)], 0.68),
            (lambda: [FadeOut(self.db_check, shift=DOWN * 0.13), FadeOut(strike),
                      Indicate(self.app_check, color=GREEN, scale_factor=1.10)], 0.79),
        ])

    def b25(self):
        self.fail_open = self.note("fail open", YELLOW, 29)
        self.seq([
            (lambda: [FadeOut(VGroup(self.checklist, self.app_check)), FadeIn(self.fail_open),
                      *[self.route(i, YELLOW) for i in range(3)],
                      *self.loads(NORMAL_LOAD, NORMAL_LOAD, NORMAL_LOAD),
                      *self.meters_to(failed=0)], 0.66),
            (lambda: self.dispatch((0, 1, 2, 0, 1, 2)), 2.18),
        ])

    # Avoid an overload cascade by leaving room for failover.
    def b26(self):
        clock = ValueTracker(1)
        timer = self.timer(clock, point(3.51, 0.87))
        self.seq([
            (lambda: [FadeOut(self.fail_open), FadeIn(timer), *self.reset_routes(),
                      *self.loads(NORMAL_LOAD, 0.99, NORMAL_LOAD),
                      self.branch(1, "/health", GREY)], 0.63),
            (lambda: clock.animate(rate_func=linear).set_value(0), 1.00),
            (lambda: [self.branch(1, "200", GREEN, reply=True), self.ping(self.fork, RED)], 0.69),
            (lambda: FadeOut(timer), 0.31),
        ])

    def b27(self):
        self.seq([
            (lambda: [*self.status(1, RED, "3 fails", RED), self.route(1, DIM)], 0.56),
            (lambda: self.dispatch((0, 2, 0, 2, 0, 2)), 2.03),
        ])

    def b28(self):
        self.capacity = VGroup(self.panel(4.72, 0.64, DETAIL),
                               self.note("500 ÷ 2 = 250 req/s each", INK, 21))
        self.seq([
            (lambda: [FadeIn(self.capacity, shift=UP * 0.12), *self.loads(FAILOVER_LOAD, 0, FAILOVER_LOAD),
                      *self.meters_to(wait=FAILOVER_WAIT)], 0.95),
            (lambda: [Indicate(self.racks[i][0], color=GREEN, scale_factor=1.05) for i in (0, 2)], 0.74),
        ])

    def b29(self):
        rail = link(point(1.32, -1.8), point(1.32, 1.8), YELLOW, 1.6)
        tips = [link(point(1.32, y), point(1.05, y), YELLOW, 1.6) for y in (-1.8, 1.8)]
        label = self.note("N + 1", YELLOW, 30, point(2.07, 0.17))
        self.spare = VGroup(rail, *tips, label)
        self.seq([
            (lambda: [FadeOut(self.capacity), Create(rail), *[Create(tip) for tip in tips]], 0.58),
            (lambda: [FadeIn(label, shift=RIGHT * 0.12), self.dispatch((0, 2, 0, 2))], 1.32),
        ])

    def b30(self):
        self.cascade = self.note("too little room", RED)
        self.seq([
            (lambda: [FadeOut(self.spare), FadeIn(self.cascade), *self.status(1),
                      self.route(1, BLUE), *self.loads(0.92, 0.92, 0.92)], 0.52),
            (lambda: [*self.status(1, RED, "3 fails", RED), self.route(1, DIM),
                      self.racks[1][1].animate.set_color(RED), *self.loads(1, 0, 1),
                      *self.meters_to(wait=1300), self.ping(self.ports[1], RED)], 0.59),
            (lambda: [*self.status(0, RED, "3 fails", RED), self.route(0, DIM),
                      self.racks[0][1].animate.set_color(RED), self.cpu[0].animate.set_value(0),
                      self.ping(self.ports[0], RED)], 0.59),
            (lambda: [*self.status(2, RED, "3 fails", RED), self.route(2, DIM),
                      self.racks[2][1].animate.set_color(RED), self.cpu[2].animate.set_value(0),
                      *self.meters_to(failed=500), self.ping(self.ports[2], RED)], 0.59),
        ])

    # A deploy deliberately drains its connection before stopping the server.
    def b31(self):
        self.deploy = card("deploy", TEAL, 17).move_to(point(3.6, 1.8))
        self.seq([
            (lambda: [FadeOut(self.cascade), *self.reset_routes(),
                      *[rack[1].animate.set_color(GREEN) for rack in self.racks],
                      *self.loads(NORMAL_LOAD, NORMAL_LOAD, NORMAL_LOAD),
                      *self.meters_to(wait=NORMAL_WAIT, failed=0)], 0.48),
            (lambda: FadeIn(self.deploy, shift=LEFT * 0.15), 0.45),
            (lambda: self.deploy.animate.move_to(point(1.41, 1.8)), 0.88),
        ])

    def b32(self):
        self.dashed = link(self.routes[0].get_start(), self.routes[0].get_end(),
                           YELLOW, 2, dashed=True).set_z_index(-1)
        self.drain = self.note("drain · ≤30 s", YELLOW)
        self.inflight = VGroup(*[
            RoundedRectangle(width=0.17, height=0.11, corner_radius=0.025,
                             stroke_width=0, fill_color=YELLOW, fill_opacity=1)
            .move_to(row.get_center()) for row in self.racks[0][0]
        ]).set_z_index(2)
        self.seq([
            (lambda: [FadeOut(self.deploy), FadeIn(self.drain), FadeOut(self.routes[0]),
                      Create(self.dashed), *self.status(0, YELLOW, "drain", YELLOW),
                      FadeIn(self.inflight)], 0.67),
            (lambda: AnimationGroup(*[FadeOut(job, shift=RIGHT * 0.29)
                                      for job in self.inflight], lag_ratio=0.84), 1.37),
            (lambda: [*self.loads(0, FAILOVER_LOAD, FAILOVER_LOAD), *self.meters_to(wait=FAILOVER_WAIT)],
             0.54),
        ])

    def b33(self):
        restart = self.note("restart", GREY)
        self.seq([
            (lambda: [FadeOut(self.drain), FadeIn(restart), self.racks[0][0].animate.set_stroke(DIM),
                      self.racks[0][1].animate.set_color(DIM), *self.status(0, RED)], 0.58),
            (lambda: [self.racks[0][0].animate.set_stroke(BLUE),
                      self.racks[0][1].animate.set_color(GREEN), *self.status(0, RED, "1 pass", GREEN),
                      self.branch(0, "200", GREEN, reply=True)], 0.75),
            (lambda: [FadeOut(self.dashed), FadeIn(self.routes[0]), *self.status(0, GREEN, "2 passes", GREEN),
                      self.branch(0, "200", GREEN, reply=True), *self.meters_to(wait=NORMAL_WAIT),
                      *self.loads(NORMAL_LOAD, NORMAL_LOAD, NORMAL_LOAD)], 0.79),
            (lambda: [FadeOut(restart), self.dispatch((0, 1, 2))], 0.84),
        ])

    def b34(self):
        previous = self.note("≈ 4 hours/year", ORANGE, 27, point(3.55, -1.74))
        self.deploy_cost = VGroup(previous, self.note("deploy errors", GREY, 17, DETAIL))
        strike = link(previous.get_left() + LEFT * 0.11, previous.get_right() + RIGHT * 0.11, RED, 2.4)
        zero = self.note("0", GREEN, 43, point(3.55, -1.74))
        self.seq([
            (lambda: FadeIn(self.deploy_cost), 0.48),
            (lambda: Create(strike), 0.57),
            (lambda: [FadeOut(strike), Transform(previous, zero), *self.status(0)], 0.77),
        ])

    def b35(self):
        left, right = point(1.19, -2.36), point(5.99, -2.36)
        center = (left + right) / 2
        track = link(left, right, DIM, 3)
        ticks = VGroup(*[link(p + DOWN * 0.11, p + UP * 0.11, DIM, 2)
                         for p in np.linspace(left, right, 7)])
        knob = Dot(center, radius=0.103, color=YELLOW)
        fast = self.note("fast to notice", GREY, 17, left + RIGHT * 0.71 + DOWN * 0.40)
        calm = self.note("few false alarms", GREY, 17, right + LEFT * 0.79 + DOWN * 0.40)
        self.slider = VGroup(track, ticks, knob, fast, calm)
        self.seq([
            (lambda: [FadeOut(self.deploy_cost), FadeIn(self.slider)], 0.53),
            (lambda: [knob.animate.move_to(left), fast.animate.set_color(YELLOW)], 0.70),
            (lambda: [knob.animate.move_to(right), fast.animate.set_color(GREY),
                      calm.animate.set_color(YELLOW)], 0.70),
            (lambda: [knob.animate.move_to(center), calm.animate.set_color(GREY)], 0.55),
        ])

    def recap_row(self, number, words, color, y):
        row = VGroup(badge(number, color), mono(words, INK, 16)).arrange(RIGHT, buff=0.18)
        return row.move_to(point(1.47, y), aligned_edge=LEFT)

    def b36(self):
        panel = self.panel(5.54, 2.85, point(3.93, -1.23))
        title = self.heading("Recap", 27, YELLOW, point(3.93, -0.16))
        self.recap = VGroup(
            panel, title,
            self.recap_row(1, "Active · 3 fails out, 2 passes in", YELLOW, -0.67),
            self.recap_row(2, "Passive · watch real traffic", RED, -1.17),
            self.recap_row(3, "Probe the server itself", TEAL, -1.67),
            self.recap_row(4, "Keep spare room · drain first", GREEN, -2.17),
        )
        self.seq([
            (lambda: [FadeOut(self.slider), FadeOut(self.db), FadeOut(self.db_routes),
                      FadeIn(panel), Write(title)], 0.56),
            (lambda: [FadeIn(self.recap[2], shift=RIGHT * 0.13),
                      self.probes(range(3), "/health", GREY)], 1.04),
        ])

    def b37(self):
        self.seq([
            (lambda: [FadeIn(self.recap[3], shift=RIGHT * 0.13),
                      self.branch(2, "500", RED, reply=True)], 1.06),
        ])

    def b38(self):
        self.seq([
            (lambda: [FadeIn(self.recap[4], shift=RIGHT * 0.13),
                      Indicate(self.racks[1][0], color=TEAL, scale_factor=1.05)], 0.76),
            (lambda: [FadeIn(self.recap[5], shift=RIGHT * 0.13),
                      self.dispatch((0, 2, 0, 2))], 1.20),
        ])

    def b39(self):
        self.upload = card("large upload", ORANGE, 16).move_to(point(2.34, 0.22))
        self.queue_label = self.note("server 2 queue", GREY, 17, point(2.44, -0.83))
        self.queue = VGroup(*[
            RoundedRectangle(width=0.25, height=0.26, corner_radius=0.04,
                             stroke_color=YELLOW, stroke_width=1.7,
                             fill_color=YELLOW, fill_opacity=0.12)
            for _ in range(8)
        ]).arrange(RIGHT, buff=0.11).move_to(point(2.46, -0.30))
        self.seq([
            (lambda: [FadeOut(self.recap), FadeIn(self.db), FadeIn(self.db_routes),
                      FadeIn(self.upload), FadeIn(self.queue_label),
                      *self.status(1, GREEN, "2 passes", GREEN)], 0.53),
            (lambda: [self.branch(1, "200", GREEN, reply=True),
                      FadeIn(self.queue[:5], shift=RIGHT * 0.13, lag_ratio=0.32)], 1.18),
        ])

    def b40(self):
        next_part = self.heading("Next · Part 6", 40, INK, point(3.65, -2.44))
        self.seq([
            (lambda: self.dispatch((0, 1, 2), numbered=True), 1.42),
            (lambda: [self.dispatch((0, 1, 2), numbered=True),
                      FadeIn(self.queue[5:], shift=RIGHT * 0.18, lag_ratio=0.45),
                      *self.meters_to(wait=320)], 1.42),
            (lambda: Write(next_part), 0.98),
        ])
