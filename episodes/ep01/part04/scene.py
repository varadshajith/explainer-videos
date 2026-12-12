"""Episode 1, Part 4: Many servers, one load balancer."""
import numpy as np
from manim import (
    DOWN, LEFT, RIGHT, UP, AnimationGroup, Arc, Circle, Create, DashedVMobject,
    Dot, FadeIn, FadeOut, Flash, GrowFromCenter, GrowFromEdge, Indicate, Line, MoveAlongPath,
    Rectangle, RoundedRectangle, Text, Transform, UpdateFromAlphaFunc, ValueTracker, VGroup,
    VMobject, Write, always_redraw, linear,
)

from kit.icons import (
    badge, card, cross, crowd, cylinder, link, load_balancer, mono, phone,
    server, store_box,
)
from kit.look import BG, BLUE, DIM, GREEN, GREY, INK, ORANGE, PANEL, PURPLE, RED, SERIF, TEAL, YELLOW
from kit.scene import EpisodeScene, Meter


def point(x, y):
    return np.array([x, y, 0.0])


CROWD = point(-5.8, 0)
BALANCER = point(-2.8, 0)
SERVERS = (point(0.2, 1.8), point(0.2, 0), point(0.2, -1.8), point(0.2, -2.77))
DATABASE = point(5.0, 0)
DNS = point(-2.8, 2.6)
PUBLIC = "13.234.10.7"
PRIVATE = tuple(f"10.0.0.{11 + i}" for i in range(4))
DETAIL = point(3.65, -1.95)


class Part(EpisodeScene):
    def panel(self, rows, center=DETAIL, width=4.6):
        content = VGroup(*[mono(text, color, size) for text, color, size in rows])
        content.arrange(DOWN, buff=0.16, aligned_edge=LEFT)
        if content.width > width - 0.4:
            content.scale_to_fit_width(width - 0.4)
        box = RoundedRectangle(
            width=width, height=content.height + 0.38, corner_radius=0.12,
            stroke_color=DIM, stroke_width=1.5, fill_color=PANEL, fill_opacity=1,
        ).move_to(center)
        content.move_to(box.get_left() + RIGHT * 0.2, aligned_edge=LEFT)
        return VGroup(box, content)

    def travel_path(self, obj, *points):
        path = VMobject().set_points_as_corners(points)
        obj.move_to(points[0])
        return MoveAlongPath(obj, path, rate_func=linear)

    def packets(self, routes):
        """Give each packet its own path and remove it on arrival."""
        flights = []
        for text, color, points, arrival in routes:
            path = VMobject().set_points_as_corners(points)
            packet = card(text, color, 13).move_to(points[0]).set_z_index(4).set_opacity(0)

            def fly(mob, alpha, path=path, color=color, arrival=arrival):
                distance = min(1, alpha / 0.73)
                opacity = min(1, alpha / 0.07, (1 - alpha) / 0.12)
                mob.move_to(path.point_from_proportion(distance))
                mob.set_opacity(opacity)
                mob[0].set_fill(arrival if arrival and distance == 1 else color, opacity=opacity)

            flights.append(UpdateFromAlphaFunc(packet, fly, rate_func=linear, remover=True))
        return AnimationGroup(*flights, lag_ratio=0.44)

    def branch(self, index, label_text="req", color=YELLOW, arrival=None):
        path = [self.lb[0].get_right(), self.srv[index][0].get_left()]
        if index == 3:
            path.insert(1, point(-1.78, -0.62))
        return label_text, color, path, arrival

    def set_loads(self, *levels):
        return [tracker.animate.set_value(level) for tracker, level in zip(self.cpu, levels)]

    def outbound(self, index, color=DIM, width=2.5):
        _, _, points, _ = self.branch(index)
        return VGroup(*[link(a, b, color, width) for a, b in zip(points, points[1:])])

    def padlock(self, center, unlocked=False):
        body = RoundedRectangle(
            width=0.39, height=0.28, corner_radius=0.04,
            stroke_color=YELLOW, stroke_width=2, fill_color=PANEL, fill_opacity=1,
        )
        shackle = Arc(radius=0.13, start_angle=0, angle=np.pi, color=YELLOW, stroke_width=2)
        shackle.move_to(body.get_top() + UP * 0.06)
        if unlocked:
            shackle.rotate(-0.6, about_point=shackle.get_left()).shift(UP * 0.07)
        return VGroup(shackle, body, Dot(body.get_center(), radius=0.026, color=YELLOW)).move_to(center)

    def b00(self):
        self.users = crowd(CROWD, n=50, radius=0.69, color=BLUE)
        self.users.add(mono("clients", BLUE, 16).move_to(CROWD + DOWN * 1.04))
        self.srv = [server(f"server {i + 1}").scale(0.78) for i in range(3)]
        for rack, center in zip(self.srv, SERVERS):
            rack.shift(center - rack[0].get_center())
        self.db = cylinder("database", TEAL).scale(0.88)
        self.db.shift(DATABASE - self.db[1].get_center())
        self.db_links = VGroup()
        for rack in self.srv:
            start = rack[0].get_right() + UP * 0.22
            bend = point(2.20, start[1])
            port = self.db[1].get_left() + UP * (0.19 * np.sign(start[1] - 0.22))
            trace = VMobject(stroke_color=DIM, stroke_width=1.8)
            trace.set_points_as_corners([start, bend, port])
            self.db_links.add(trace)
        self.db_links.set_z_index(-1)
        self.counts = [
            mono("300/s", BLUE, 17).move_to(center + RIGHT * 1.14)
            for center in SERVERS[:3]
        ]
        self.cpu = [ValueTracker(0) for _ in SERVERS]
        self.cpu_bars = [self.add_cpu_bar(s[0], tracker) for s, tracker in zip(self.srv, self.cpu)]
        frames, values = self.build_meters(
            [Meter("rps", "requests/s", 500), Meter("wait", "wait", 0, "ms")],
            color_by="wait", center=point(4.24, 3.32),
        )
        # The wait reading only appears once all three servers share the load.
        self.seq([
            (lambda: [FadeIn(self.users), FadeIn(frames), FadeIn(values[0])], 0.6),
            (lambda: [FadeIn(self.db), Create(self.db_links), *[FadeIn(s, shift=RIGHT * 0.12) for s in self.srv]], 0.8),
            (lambda: [FadeIn(t, shift=UP * 0.12) for t in self.counts], 0.55),
        ])

    def b01(self):
        self.client = phone("your phone", 0.72)
        self.client.shift(CROWD - self.client[0].get_center())
        thought = store_box(f"{PUBLIC} ?", YELLOW).scale(1.26).move_to(point(-5.58, 1.25))
        tail = VGroup(Dot(point(-5.76, 0.82), radius=0.04, color=YELLOW),
                      Dot(point(-5.70, 0.93), radius=0.06, color=YELLOW))
        self.thought = VGroup(thought, tail)
        self.questions = VGroup(*[
            Text("?", font=SERIF, font_size=30, color=YELLOW).move_to(p + LEFT * 1.02)
            for p in SERVERS[:3]
        ])
        self.seq([
            (lambda: [FadeOut(self.users), FadeIn(self.client), GrowFromCenter(self.thought)], 0.65),
            (lambda: FadeIn(self.questions, lag_ratio=0.25), 0.6),
        ])

    def b02(self):
        heading = Text("Many servers, one load balancer", font=SERIF, font_size=44, color=INK)
        kicker = mono("Episode 1 · Part 4", YELLOW, 19)
        title = VGroup(kicker, heading).arrange(DOWN, buff=0.34)
        rules = VGroup(*[
            link(point(side * 1.32, kicker.get_y()), point(side * 2.03, kicker.get_y()), DIM, 1.5)
            for side in (-1, 1)
        ])
        title.add(rules)
        cover = Rectangle(width=13.8, height=6.86, fill_color=BG, fill_opacity=1, stroke_width=0)
        cover.move_to(point(0, 0.32))
        self.corner = mono("Episode 1 · Part 4", GREY, 16).move_to(point(-5.42, 3.42))
        self.pin(self.corner)
        cover.set_z_index(1)
        title.set_z_index(2)
        self.seq([
            (lambda: [FadeIn(cover), FadeOut(self.questions), FadeOut(self.thought)], 0.36),
            (lambda: [FadeIn(kicker, shift=UP * 0.12), Create(rules), Write(heading)], 1.5),
            (lambda: [FadeOut(cover), FadeOut(title), FadeIn(self.corner)], 0.55),
        ])

    def b03(self):
        self.dns = store_box("DNS", PURPLE).move_to(DNS)
        self.answers = self.panel(
            [("DNS answer", PURPLE, 15),
             *((f"13.234.10.{7 + i}", color, 15) for i, color in enumerate((BLUE, TEAL, YELLOW)))],
            center=point(-4.95, 1.99), width=2.15,
        )
        self.dns_in = link(self.client[0].get_top(), self.dns[0].get_left(), PURPLE, dashed=True)
        colors = (BLUE, TEAL, YELLOW)
        self.direct = [
            link(point(-5.08, y), rack[0].get_left(), color, 1.8)
            for y, rack, color in zip((0.45, 0, -0.45), self.srv, colors)
        ]
        routes = [(f".{7 + i}", colors[i], [path.get_start(), path.get_end()], None)
                  for i, path in enumerate(self.direct)]
        self.seq([
            (lambda: [GrowFromCenter(self.dns), Create(self.dns_in)], 0.6),
            (lambda: FadeIn(self.answers, shift=LEFT * 0.35), 0.6),
            (lambda: [FadeOut(self.client), FadeIn(self.users), *[Create(p) for p in self.direct]], 0.7),
            (lambda: self.packets(routes), 1.35),
        ])

    def b04(self):
        self.dns_rule = mono("DNS round robin", PURPLE, 16).move_to(point(-2.8, 2.07))
        self.seq([
            (lambda: FadeIn(self.dns_rule, shift=DOWN * 0.13), 0.5),
            (lambda: self.packets([
                ("req", color, [p.get_start(), p.get_end()], None)
                for color, p in zip((BLUE, TEAL, YELLOW), self.direct)
            ]), 1.4),
        ])

    def b05(self):
        dead = self.srv[2]
        self.failed = cross(dead[0], size=0.27, width=5)
        remaining = ValueTracker(300)

        def clock_text():
            minutes, seconds = divmod(round(remaining.get_value()), 60)
            return mono(f"{minutes}:{seconds:02d}", ORANGE, 33).move_to(point(3.65, -1.77))

        self.ttl_caption = self.panel(
            [("cached DNS answer", GREY, 16), ("TTL 300 s", ORANGE, 15)],
            width=3.25, center=point(3.65, -2.56),
        )
        self.cache_clock = clock_text()

        def update_clock(clock):
            remaining_seconds = round(remaining.get_value())
            minutes, seconds = divmod(remaining_seconds, 60)
            display = f"{minutes}:{seconds:02d}"
            if display != clock.text:
                clock.become(mono(display, ORANGE, 33).move_to(clock))
                clock.text = display

        self.cache_clock.add_updater(update_clock)
        clock_center = point(3.65, -1.77)
        track = Circle(radius=0.51, color=DIM, stroke_width=2).move_to(clock_center)

        def sweep():
            angle = max(0.001, 2 * np.pi * remaining.get_value() / 300)
            return Arc(radius=0.51, start_angle=np.pi / 2, angle=-angle,
                       color=ORANGE, stroke_width=3, arc_center=clock_center)

        hand = always_redraw(sweep)
        self.clock_ring = VGroup(track, hand)
        self.seq([
            (lambda: [Create(self.failed), dead[1].animate.set_color(RED),
                      self.direct[2].animate.set_color(RED)], 0.55),
            (lambda: [FadeIn(self.cache_clock), FadeIn(self.clock_ring), FadeIn(self.ttl_caption)], 0.45),
            (lambda: [remaining.animate.set_value(0), self.dead_dns(4)], 2.4),
        ])
        self.cache_clock.clear_updaters()
        hand.clear_updaters()

    def dead_dns(self, count):
        p = self.direct[2]
        return self.packets([(".9", RED, [p.get_start(), p.get_end()], None)] * count)

    def b06(self):
        self.stale = mono("stale answer", RED, 17).move_to(point(3.65, -1.26))
        self.seq([
            (lambda: [Indicate(self.cache_clock, color=RED), FadeIn(self.stale)], 0.55),
            (lambda: self.dead_dns(3), 1.7),
        ])

    def b07(self):
        self.wifi_clients = crowd(point(-5.84, -0.16), n=300, radius=0.76, color=BLUE)
        for dot in self.wifi_clients:
            dot.scale(0.43)
        router = RoundedRectangle(
            width=0.56, height=0.23, corner_radius=0.04, stroke_color=PURPLE,
            stroke_width=2, fill_color=PANEL, fill_opacity=1,
        ).move_to(point(-4.69, 0.18))
        waves = VGroup(*[
            Arc(radius=r, start_angle=np.pi / 4, angle=np.pi / 2, color=PURPLE, stroke_width=2,
                arc_center=router.get_top())
            for r in (0.15, 0.27, 0.39)
        ])
        self.wifi = VGroup(router, waves, mono("300 phones", BLUE, 16).move_to(point(-5.65, -1.29)))
        self.wifi_route = link(router.get_right(), self.srv[0][0].get_left(), BLUE, 3)
        origin = [dot.get_center() for dot in self.wifi_clients]
        gateway = router.get_center()
        target = self.srv[0][0].get_left()

        def share_address(dots, alpha):
            for i, (dot, start) in enumerate(zip(dots, origin)):
                progress = max(0.0, min(1.0, (alpha - 0.37 * i / len(origin)) / 0.63))
                if progress < 0.37:
                    k = progress / 0.37
                    destination = start + k * (gateway - start)
                else:
                    k = (progress - 0.37) / 0.63
                    destination = gateway + k * (target - gateway)
                    destination += UP * 0.045 * np.sin(i) * np.sin(np.pi * k)
                dot.move_to(destination)
                dot.set_opacity(1 if progress < 0.97 else 0)

        self.saved_answer = card("13.234.10.7", BLUE, 12).move_to(point(-4.1, 0.87))
        self.seq([
            (lambda: [FadeOut(self.failed), FadeOut(self.cache_clock), FadeOut(self.clock_ring), FadeOut(self.ttl_caption),
                      FadeOut(self.stale), FadeOut(self.users), *[FadeOut(p) for p in self.direct],
                      self.srv[2][1].animate.set_color(GREEN)], 0.5),
            (lambda: [FadeIn(self.wifi_clients), GrowFromCenter(self.wifi), Create(self.wifi_route),
                      FadeIn(self.saved_answer, shift=UP * 0.12)], 0.65),
            (lambda: [UpdateFromAlphaFunc(self.wifi_clients, share_address, rate_func=linear),
                      *self.set_loads(1, 0, 0)], 1.85),
            (lambda: [FadeOut(self.wifi_clients), Indicate(self.srv[0][0], color=RED),
                      self.srv[0][1].animate.set_color(RED)], 0.5),
        ])

    def b08(self):
        self.lb = load_balancer()
        self.lb.shift(BALANCER - self.lb[0].get_center())
        self.public_card = card(PUBLIC, YELLOW, 16).move_to(self.answers[1][1])
        self.public_spot = point(-2.8, -1.1)
        self.inbound = link(self.client[0].get_right(), self.lb[0].get_left(), YELLOW, 2.5)
        self.seq([
            (lambda: [FadeOut(self.wifi), FadeOut(self.wifi_route), FadeOut(self.dns_in),
                      FadeOut(self.dns_rule), FadeOut(self.saved_answer), FadeIn(self.users), *self.set_loads(0, 0, 0),
                      self.srv[0][1].animate.set_color(GREEN)], 0.6),
            (lambda: [GrowFromCenter(self.lb), FadeIn(self.public_card)], 0.5),
            (lambda: [self.public_card.animate.move_to(self.public_spot), FadeOut(self.answers),
                      FadeOut(self.dns)], 0.85),
            (lambda: Create(self.inbound), 0.4),
        ])

    def b09(self):
        border = Rectangle(width=10.47, height=5.81).move_to(point(1.29, -0.28))
        self.boundary = DashedVMobject(border, num_dashes=90).set_stroke(DIM, 2)
        field = Rectangle(
            width=border.width, height=border.height, stroke_width=0,
            fill_color=BLUE, fill_opacity=0.035,
        ).move_to(border).set_z_index(-3)
        marks = VGroup(*[
            Dot(point(x, y), radius=0.012, color=BLUE).set_opacity(0.21)
            for x in np.arange(-3.64, 6.49, 0.68)
            for y in np.arange(-2.88, 2.51, 0.62)
        ]).set_z_index(-2)
        self.network_field = VGroup(field, marks)
        gate = point(border.get_left()[0], 0)
        self.gate = VGroup(
            Circle(radius=0.095, color=YELLOW, stroke_width=2, fill_color=BG, fill_opacity=1).move_to(gate),
            Dot(gate, color=YELLOW, radius=0.031),
        )
        self.network_labels = VGroup(
            mono("data center", GREY, 16).move_to(point(1.85, 2.86)),
            mono("private network", GREY, 16).move_to(point(1.85, 2.4)),
        )
        self.ips = [
            mono(ip, BLUE, 14).move_to(point(1.65, p[1] - 0.30))
            for ip, p in zip(PRIVATE, SERVERS)
        ]
        self.seq([
            (lambda: [FadeIn(self.network_field), Create(self.boundary), FadeIn(self.network_labels), GrowFromCenter(self.gate)], 0.9),
            (lambda: [FadeIn(t, shift=RIGHT * 0.14) for t in self.ips[:3]], 0.7),
        ])

    def b10(self):
        hit = point(self.boundary.get_left()[0], 1.12)
        reject = card("direct", RED, 13)
        self.seq([
            (lambda: self.travel_path(reject, point(-5.65, 0.78), hit), 0.6),
            (lambda: [Flash(hit, color=RED, flash_radius=0.24, line_length=0.12),
                      reject.animate.move_to(point(-5.03, 1.44))], 0.45),
            (lambda: [FadeOut(reject), Indicate(self.lb[0], color=YELLOW),
                      Flash(self.gate.get_center(), color=YELLOW, flash_radius=0.20, line_length=0.10)], 0.6),
        ])

    def b11(self):
        start, end = self.inbound.get_start(), self.inbound.get_end()
        self.lock = self.padlock(point(-4.36, 0.55))
        self.seq([
            (lambda: [FadeOut(self.users), FadeIn(self.client)], 0.4),
            (lambda: self.packets([
                ("SYN", BLUE, [start, end], None),
                ("SYN-ACK", YELLOW, [end, start], None),
                ("ACK", BLUE, [start, end], None),
            ]), 1.8),
            (lambda: GrowFromCenter(self.lock), 0.45),
        ])

    def b12(self):
        start, end = self.inbound.get_start(), self.inbound.get_end()
        secured = card("TLS", PURPLE, 13)
        self.request = card("GET /chats", YELLOW, 13).move_to(end)
        self.cert = self.panel(
            [("TLS certificate", YELLOW, 17), (PUBLIC, GREY, 14)],
            center=point(-2.8, 1.14), width=2.1,
        )
        self.seq([
            (lambda: [self.travel_path(secured, start, end), FadeIn(self.cert),
                      self.lock.animate.move_to(end + UP * 0.55)], 0.68),
            (lambda: [Transform(self.lock, self.padlock(self.lock.get_center(), unlocked=True)),
                      FadeOut(secured), FadeIn(self.request)], 0.64),
        ])

    def b13(self):
        self.pipes = [self.outbound(i, DIM, 6) for i in range(3)]
        dest = self.srv[1][0].get_left()
        self.seq([
            (lambda: [*map(Create, self.pipes), FadeOut(self.cert), FadeOut(self.lock)], 0.65),
            (lambda: self.travel_path(self.request, self.request.get_center(), BALANCER, dest), 0.85),
        ])

    def b14(self):
        reply = card("200 OK", GREEN, 13)
        self.seq([
            (lambda: [FadeOut(self.request),
                      self.travel_path(reply, self.srv[1][0].get_left(), BALANCER)], 0.65),
            (lambda: self.travel_path(reply, BALANCER, self.inbound.get_start()), 0.68),
            (lambda: [FadeOut(reply), Indicate(self.client[0], color=GREEN)], 0.45),
        ])

    def b15(self):
        self.hop = mono("+0.5 ms", YELLOW, 16).move_to(point(-1.34, 0.28))
        self.seq([
            (lambda: [Indicate(self.pipes[1], color=YELLOW, scale_factor=1), FadeIn(self.hop, shift=UP * 0.1)], 0.85),
        ])

    def b16(self):
        self.view = self.panel([
            ("server 2 · request", BLUE, 18),
            ("GET /chats", INK, 16),
            ("from: 10.0.0.10 (LB)", YELLOW, 16),
        ], center=point(3.66, -1.94))
        self.seq([
            (lambda: [FadeOut(self.hop), Indicate(self.srv[1][0], color=BLUE)], 0.4),
            (lambda: FadeIn(self.view, shift=RIGHT * 0.28), 0.65),
        ])

    def b17(self):
        header = mono("X-Forwarded-For: 49.36.x.x", GREEN, 16)
        header.next_to(self.view[1], DOWN, buff=0.16, aligned_edge=LEFT)
        box = self.view[0]
        expanded = box.copy().stretch_to_fit_height(box.height + 0.34).align_to(box, UP)
        self.seq([
            (lambda: Transform(box, expanded), 0.4),
            (lambda: [Write(header), Indicate(self.view[1][-1], color=YELLOW)], 0.8),
        ])
        self.header = header

    def b18(self):
        self.rr_badges = [
            badge(i + 1).move_to(p + RIGHT * 0.98 + UP * 0.30)
            for i, p in enumerate(SERVERS[:3])
        ]
        self.rr_label = mono("round robin", YELLOW, 16).move_to(point(-2.8, 1.18))
        self.seq([
            (lambda: [FadeOut(self.view), FadeOut(self.header), FadeIn(self.rr_label), *map(FadeIn, self.rr_badges)], 0.55),
            *[(lambda i=i: [self.packets([self.branch(i, str(i + 1))]),
                             Indicate(self.rr_badges[i], color=YELLOW, scale_factor=1.25)], 0.43)
              for i in (0, 1, 2, 0, 1, 2)],
        ])

    def b19(self):
        self.seq([
            (lambda: [Transform(t, mono("167/s", GREEN, 17).move_to(t)) for t in self.counts], 0.65),
            (lambda: self.packets([self.branch(i) for i in range(3)]), 1.15),
        ])

    def b20(self):
        rect = RoundedRectangle(
            width=3.55, height=1.62, corner_radius=0.10, stroke_color=DIM,
            stroke_width=1.5, fill_color=PANEL, fill_opacity=1,
        ).move_to(point(4.57, 1.65))
        origin = point(3.33, 1.24)
        axes = VGroup(link(origin, origin + RIGHT * 2.65),
                      link(origin, origin + UP * 0.90))
        graph = VMobject(stroke_color=BLUE, stroke_width=2)
        graph.set_points_smoothly([origin + point(2.65 * u, 0.092 * u / (1 - u))
                                   for u in np.linspace(0, 0.90, 40)])
        mark = Dot(origin + point(2.65 * 0.56, 0.092 * 0.56 / 0.44), color=GREEN, radius=0.053)
        chart_label = mono("Part 2 · queue wait", GREY, 14).move_to(point(4.57, 2.19))
        x_label = mono("56% busy", GREEN, 13).move_to(point(4.81, 1.04))
        y_label = mono("17 ms", GREEN, 13).next_to(mark, UP + LEFT, buff=0.08)
        guides = VGroup(
            link(point(origin[0], mark.get_y()), mark.get_center(), GREEN, 1.25, dashed=True),
            link(point(mark.get_x(), origin[1]), mark.get_center(), GREEN, 1.25, dashed=True),
        )
        self.chart = VGroup(rect, axes, graph, guides, mark, chart_label, x_label, y_label)

        # Set the value before fading in its live text so the glyph count stays
        # fixed during the fade.
        self.meter["wait"].set_value(17)
        wait_reading = self.meter_values[1]
        wait_reading.update(0)
        self.seq([
            (lambda: [FadeIn(wait_reading), *self.set_loads(0.56, 0.56, 0.56)], 0.65),
            (lambda: [FadeIn(rect), Create(axes), Create(graph), FadeIn(chart_label)], 0.65),
            (lambda: [Create(guides), GrowFromCenter(mark), FadeIn(x_label), FadeIn(y_label)], 0.5),
        ])
        self.add(self.chart)

    def b21(self):
        focus = point(-2.8, 0.12)
        lens = Circle(radius=0.69, color=YELLOW, stroke_width=3).move_to(focus)
        handle = link(focus + point(0.50, -0.47), focus + point(1.02, -0.99), YELLOW, 4)
        self.magnifier = VGroup(lens, handle)
        self.seq([
            (lambda: [FadeOut(self.chart), FadeOut(self.rr_label), *map(FadeOut, self.rr_badges),
                      FadeOut(self.network_labels), *map(FadeOut, self.counts),
                      FadeOut(self.meter_frames), *map(FadeOut, self.meter_values),
                      Create(self.magnifier)], 0.65),
            (lambda: self.zoom_to(point(-2.30, -0.47), width=9.6), 0.85),
            (lambda: Indicate(self.lb[1], color=YELLOW, scale_factor=1.24), 0.55),
        ])

    def b22(self):
        self.mode = mono("Layer 4", PURPLE, 24).move_to(point(-2.8, 1.20))
        self.l4_path = [self.inbound.get_start(), BALANCER, self.srv[0][0].get_left()]
        self.l4_tube = self.sealed_tube(self.l4_path, PURPLE)
        self.seq([
            (lambda: [self.zoom_reset(), FadeOut(self.magnifier), *map(FadeOut, self.pipes)], 0.7),
            (lambda: [FadeIn(self.network_labels), *map(FadeIn, self.counts),
                      FadeIn(self.meter_frames), *map(FadeIn, self.meter_values), FadeIn(self.mode)], 0.36),
            (lambda: Create(self.l4_tube), 0.75),
            (lambda: self.sealed_packets(self.l4_path, 3), 1.3),
        ])

    def sealed_tube(self, points, color):
        tube = VMobject(stroke_color=color, stroke_width=11).set_points_as_corners(points)
        inside = VMobject(stroke_color=PANEL, stroke_width=7).set_points_as_corners(points)
        return VGroup(tube, inside)

    def sealed_packets(self, points, count, color=PURPLE):
        return self.packets([("•••", color, points, None)] * count)

    def b23(self):
        self.session = mono("one open connection", PURPLE, 16).move_to(point(-5.32, 1.18))
        self.seq([
            (lambda: [FadeIn(self.session), Indicate(self.client[0], color=PURPLE)], 0.55),
            (lambda: self.sealed_packets(self.l4_path, 6), 2.0),
        ])

    def b24(self):
        self.scope = self.panel(
            [("balances connections, not requests", PURPLE, 19)],
            center=point(-3.89, -2.32), width=5.15,
        )
        self.seq([
            (lambda: [FadeIn(self.scope, shift=UP * 0.12), Indicate(self.l4_tube, color=PURPLE, scale_factor=1)], 0.82),
            (lambda: self.sealed_packets(self.l4_path, 4), 1.55),
        ])

    def b25(self):
        self.l7_paths = [self.outbound(i, YELLOW, 3) for i in range(3)]
        self.seq([
            (lambda: [FadeOut(self.l4_tube), FadeOut(self.scope), FadeOut(self.session),
                      Transform(self.mode, mono("Layer 7", YELLOW, 24).move_to(self.mode)),
                      *map(Create, self.l7_paths)], 0.65),
            (lambda: self.packets([
                (f"msg {i + 1}", YELLOW, [self.inbound.get_start(), BALANCER, self.srv[i][0].get_left()], None)
                for i in range(3)
            ]), 1.9),
        ])

    def b26(self):
        self.disk = cylinder("big disk", TEAL, w=0.62, h=0.42, rings=1).move_to(point(3.26, -1.78))
        disk_link = link(self.srv[2][0].get_right() + RIGHT * 1.55, self.disk[1].get_left(), TEAL, 2)
        self.upload = VGroup(disk_link, self.disk)
        self.seq([
            (lambda: [FadeIn(self.disk), Create(disk_link), self.l7_paths[2].animate.set_color(TEAL)], 0.66),
            (lambda: self.packets([
                self.branch(0, "/chats"), self.branch(2, "/upload", TEAL), self.branch(1, "/chats"),
            ]), 1.55),
        ])
        self.add(self.upload)

    def b27(self):
        self.lb_cpu = ValueTracker(0)
        # Offset the bar below the public address, leaving the hexagon's label clear.
        anchor = Line(point(-3.33, -1.40), point(-2.27, -1.40))
        self.lb_bar = self.add_cpu_bar(anchor, self.lb_cpu, name="LB cpu")
        self.seq([
            (lambda: [self.lb_cpu.animate.set_value(0.025), Indicate(self.lb[0], color=ORANGE)], 0.72),
            (lambda: self.packets([self.branch(2, "/upload", TEAL), self.branch(0, "/chats")]), 1.15),
        ])

    def b28(self):
        fourth = server("server 4").scale(0.34)
        fourth.shift(SERVERS[3] - fourth[0].get_center())
        fourth.remove(fourth[3])
        fourth.add(mono("server 4", BLUE, 13).move_to(point(1.18, -2.71)))
        self.srv.append(fourth)
        self.ips[3].move_to(point(1.4, -2.97))
        self.cpu4 = self.add_cpu_bar(fourth[0], self.cpu[3], text=False)
        self.guess = mono("?", YELLOW, 22).move_to(point(-0.31, -2.86))
        self.old_tubes = [self.sealed_tube(
            [point(-5.09, shift), point(-3.44, shift), point(-2.28, shift), rack[0].get_left()], PURPLE
        ) for shift, rack in zip((0.28, 0, -0.28), self.srv)]
        self.seq([
            (lambda: [FadeOut(self.upload), *map(FadeOut, self.l7_paths),
                      Transform(self.mode, mono("Layer 4", PURPLE, 24).move_to(self.mode)),
                      *map(Create, self.old_tubes)], 0.65),
            (lambda: [FadeIn(fourth, shift=UP * 0.1), FadeIn(self.ips[3]), GrowFromCenter(self.guess)], 0.7),
        ])

    def b29(self):
        self.near_zero = mono("~0% cpu", GREY, 15).move_to(point(2.60, -2.71))
        self.seq([
            (lambda: [FadeOut(self.guess), FadeIn(self.near_zero)], 0.55),
            (lambda: [self.sealed_packets(
                [point(-5.09, y), point(-2.28, y), self.srv[i][0].get_left()], 3)
                for i, y in enumerate((0.28, 0, -0.28))], 1.8),
        ])

    def b30(self):
        hub = point(4.78, 1.56)
        rim = Circle(radius=0.36, stroke_color=PURPLE, stroke_width=2).move_to(hub)
        hand = link(hub, hub + UP * 0.27, PURPLE, 2)
        elapsed = mono("hours", GREY, 16).move_to(point(4.78, 2.1))
        self.time_lapse = VGroup(rim, hand, elapsed)
        fresh_paths = [
            [point(-5.09, y), point(-2.28, y), point(-1.51 + j * 0.11, -1.57), self.srv[3][0].get_left()]
            for j, y in enumerate((-0.43, -0.56))
        ]
        self.new_tubes = [self.sealed_tube(path, BLUE).set_stroke(width=2.5) for path in fresh_paths]
        self.seq([
            (lambda: FadeIn(self.time_lapse), 0.4),
            *[(lambda j=j: [
                hand.animate.rotate(-2 * np.pi / 3, about_point=hub),
                Create(self.new_tubes[j]), self.cpu[3].animate.set_value(0.02 * (j + 1)),
            ], 0.72) for j in range(2)],
            (lambda: self.sealed_packets(fresh_paths[-1], 2, BLUE), 0.95),
        ])

    def b31(self):
        self.l7_paths = [self.outbound(i, YELLOW, 3) for i in range(4)]
        self.fourth_count = mono("125/s", GREEN, 17).move_to(point(2.62, -2.71))
        self.seq([
            (lambda: [FadeOut(self.near_zero), FadeOut(self.time_lapse),
                      *map(FadeOut, self.old_tubes), *map(FadeOut, self.new_tubes),
                      Transform(self.mode, mono("Layer 7", YELLOW, 24).move_to(self.mode)),
                      *map(Create, self.l7_paths)], 0.65),
            (lambda: self.packets([self.branch(i, str(i + 1)) for i in range(4)]), 1.55),
            (lambda: [*self.set_loads(125 / 300, 125 / 300, 125 / 300, 125 / 300),
                      *self.meters_to(wait=9), FadeIn(self.fourth_count),
                      *[Transform(t, mono("125/s", GREEN, 17).move_to(t)) for t in self.counts]], 0.75),
        ])

    def b32(self):
        self.compare = VGroup(
            self.panel([("L7: most web apps", YELLOW, 17), ("HTTP · paths · requests", GREY, 14)],
                       center=point(2.41, -1.26), width=2.64),
            self.panel([("L4: raw speed, non-web", PURPLE, 17), ("TCP · connections", GREY, 14)],
                       center=point(5.29, -1.26), width=2.99),
        )
        self.seq([
            (lambda: FadeIn(self.compare, shift=UP * 0.2, lag_ratio=0.28), 0.9),
            (lambda: self.packets([self.branch(0), self.branch(3)]), 1.18),
        ])

    def b33(self):
        rows = [
            (point(2.58, -1.52), "server work", "13 ms", 2.85, BLUE),
            (point(2.58, -2.23), "LB work", "0.05 ms", 2.85 * 0.05 / 13, YELLOW),
        ]
        self.work = self.panel([("work per request", GREY, 16)], center=point(4.29, -1.80), width=4.23)
        self.work[0].stretch_to_fit_height(1.6)
        self.work[1].move_to(point(4.28, -1.21))
        bars = []
        for left, name, value, width, color in rows:
            baseline = link(left, left + RIGHT * 2.85, DIM, 2)
            fill = Rectangle(width=width, height=0.12, stroke_width=0, fill_color=color, fill_opacity=1)
            fill.move_to(left + RIGHT * width / 2)
            name_t = mono(name, color, 14).move_to(left + point(0.45, -0.22))
            value_t = mono(value, color, 15).move_to(left + point(3.43, 0))
            bars.append(VGroup(baseline, fill, name_t, value_t))
        self.seq([
            (lambda: [FadeOut(self.compare), FadeIn(self.work)], 0.5),
            (lambda: FadeIn(bars[0], shift=RIGHT * 0.18), 0.55),
            (lambda: FadeIn(bars[1], shift=RIGHT * 0.18), 0.55),
        ])
        self.work.add(*bars)
        self.add(self.work)

    def b34(self):
        self.gauge = self.panel([
            ("load balancer capacity", GREY, 17),
            ("500 / 20,000 req/s", YELLOW, 18),
            ("2.5%", GREEN, 17),
        ], center=point(4.20, -1.84), width=4.24)
        frame = Rectangle(width=2.7, height=0.16, stroke_color=DIM, stroke_width=1.5)
        frame.move_to(point(4.50, -2.25))
        fill = Rectangle(width=frame.width * 0.025, height=0.16, stroke_width=0,
                         fill_color=GREEN, fill_opacity=1).move_to(frame).align_to(frame, LEFT)
        self.seq([
            (lambda: [FadeOut(self.work), FadeIn(self.gauge), Create(frame)], 0.68),
            (lambda: [GrowFromEdge(fill, LEFT), Indicate(self.gauge[1][-1], color=GREEN)], 0.70),
        ])
        self.gauge.add(frame, fill)
        self.add(self.gauge)

    def b35(self):
        self.cost = VGroup(*[
            VGroup(icon, mono(text, ORANGE, 16)).arrange(RIGHT, buff=0.14)
            for icon, text in zip(
                (badge("+", ORANGE), badge("Δ", ORANGE), badge("1", ORANGE)),
                ("one more box", "+0.5 ms", "one path for all traffic"),
            )
        ]).arrange(DOWN, aligned_edge=LEFT, buff=0.14).move_to(point(3.95, -1.81))
        self.seq([
            (lambda: [FadeOut(self.gauge), FadeIn(self.cost, shift=UP * 0.13, lag_ratio=0.36)], 1.15),
            (lambda: Indicate(self.inbound, color=ORANGE, scale_factor=1), 0.6),
        ])

    def b36(self):
        self.showcase = [
            self.boundary, self.network_field, self.network_labels, self.gate,
            self.lb, self.mode, self.public_card,
            self.inbound, self.db_links, *self.l7_paths, *self.ips, *self.counts, self.fourth_count,
            self.srv[0], self.srv[2], self.srv[3],
        ]
        solo_path = [self.inbound.get_start(), self.srv[1][0].get_left()]
        self.solo_link = link(*solo_path, BLUE, 2.5)
        self.solo_tag = mono("not needed yet", GREY, 19).move_to(point(-2.8, 0.86))
        self.solo_capacity = mono("300/s", BLUE, 17).move_to(self.counts[1])
        # CPU bars and the LB gauge redraw continuously, so remove them for this cutaway.
        for bar in [*self.cpu_bars, self.cpu4, self.lb_bar]:
            bar.suspend_updating()
            self.showcase.append(bar)

        self.seq([
            (lambda: [*map(FadeOut, self.showcase), FadeOut(self.cost), Create(self.solo_link),
                      FadeIn(self.solo_tag), FadeIn(self.solo_capacity)], 0.86),
            (lambda: self.packets([("req", BLUE, solo_path, None)]), 1.1),
        ])

    def recap_row(self, n, text, color):
        return VGroup(badge(n, color), mono(text, color, 22)).arrange(RIGHT, buff=0.22)

    def b37(self):
        self.recap_cover = Rectangle(width=13.7, height=6.23, stroke_width=0,
                                     fill_color=BG, fill_opacity=1).move_to(point(0, -0.08))
        self.recap_title = Text("Recap", font=SERIF, font_size=38, color=INK).move_to(point(0, 1.98))
        self.recap = VGroup(
            self.recap_row(1, "DNS · cached answers", PURPLE),
            self.recap_row(2, "Load balancer · one public address", YELLOW),
            self.recap_row(3, "L4 connections · L7 requests and paths", BLUE),
        ).arrange(DOWN, buff=0.38, aligned_edge=LEFT).move_to(point(0, 0.16))
        self.seq([
            (lambda: [FadeOut(self.solo_link), FadeOut(self.solo_tag),
                      FadeOut(self.solo_capacity), FadeIn(self.recap_cover)], 0.42),
            (lambda: [FadeIn(self.recap_title), FadeIn(self.recap[0], shift=RIGHT * 0.2)], 0.7),
        ])

    def b38(self):
        self.seq([
            (lambda: FadeIn(self.recap[1], shift=RIGHT * 0.2), 0.65),
            (lambda: Indicate(self.recap[1][0], color=YELLOW), 0.45),
        ])

    def b39(self):
        self.seq([
            (lambda: FadeIn(self.recap[2], shift=RIGHT * 0.2), 0.65),
            (lambda: Indicate(self.recap[2][0], color=BLUE), 0.45),
        ])

    def b40(self):
        self.failure_mode = mono("round robin", YELLOW, 18).move_to(point(-2.8, 1.17))
        self.failure_pipes = [self.outbound(i, DIM, 3) for i in range(3)]
        failed = cross(self.srv[2][0], size=0.27, width=5)
        self.failure_counter = self.panel([
            ("failed", RED, 17),
            ("1 in 3", RED, 27),
        ], center=point(4.5, -1.7), width=2.18)
        three_counts = [mono("167/s", GREEN, 17).move_to(t) for t in self.counts]
        for bar in self.cpu_bars:
            bar.resume_updating()
        self.add(*self.cpu_bars)
        self.seq([
            (lambda: [FadeOut(self.recap_cover), FadeOut(self.recap_title), *map(FadeOut, self.recap),
                      *map(FadeIn, [self.boundary, self.network_field, self.network_labels,
                                    self.gate, self.lb, self.inbound,
                                    self.public_card, self.db_links, self.srv[0], self.srv[2],
                                    self.failure_mode, *self.ips[:3], *self.failure_pipes, *three_counts])], 0.62),
            (lambda: [Create(failed), self.failure_pipes[2].animate.set_color(RED),
                      self.srv[2][1].animate.set_color(RED),
                      *self.set_loads(0.56, 0.56, 0, 0), *self.meters_to(wait=17)], 0.56),
            (lambda: self.packets([self.branch(i, str(i + 1), arrival=RED if i == 2 else None)
                                  for i in (0, 1, 2)]), 1.25),
            (lambda: [FadeIn(self.failure_counter), self.packets([
                self.branch(i, str(i + 1), arrival=RED if i == 2 else None)
                for i in (0, 1, 2)
            ])], 1.25),
        ])

    def b41(self):
        cover = Rectangle(width=13.7, height=6.23, stroke_width=0, fill_color=BG, fill_opacity=1)
        cover.move_to(point(0, -0.08))
        teaser = Text("Next · Part 5: How it knows a server died", font=SERIF, font_size=38, color=INK)
        self.seq([
            (lambda: FadeIn(cover), 0.48),
            (lambda: Write(teaser), 1.25),
        ])
