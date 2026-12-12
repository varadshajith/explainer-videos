"""Episode 1, Part 6: slow requests and smarter balancing."""

import numpy as np
from manim import (
    DOWN, AnimationGroup, Create, Dot, FadeIn, FadeOut, Flash, GrowFromEdge,
    Indicate, Line, Polygon, Rectangle, RoundedRectangle, Text, Transform,
    UpdateFromAlphaFunc, VGroup, VMobject, Write, linear,
)

from kit.icons import badge, card, cross, crowd, cylinder, link, load_balancer, mono
from kit.look import BLUE, DIM, GREEN, GREY, INK, ORANGE, PANEL, PURPLE, RED, SERIF, TEAL, YELLOW
from kit.scene import EpisodeScene, Meter


def at(x, y):
    return np.array([x, y, 0.0])


USERS = at(-5.8, 0)
BALANCER = at(-2.8, 0)
SERVERS = (at(0.2, 1.8), at(0.2, 0), at(0.2, -1.8))
DATABASE = at(5.0, 0)
FOURTH = at(3.1, -1.8)
STANDBY = at(-2.8, -1.8)
NORMAL_LOAD = 0.56
NORMAL_WAIT = 17
REQUESTS_PER_SECOND = 500


class Part(EpisodeScene):
    def _panel(self, width, height, color, center):
        return RoundedRectangle(
            width=width, height=height, corner_radius=min(0.08, height / 3), stroke_width=2,
            stroke_color=color, fill_color=PANEL, fill_opacity=1,
        ).move_to(center)

    def _server(self, number, center):
        body = self._panel(1.5, 0.58, BLUE, center)
        name = mono(f"server {number}", BLUE, 17).move_to(center + at(0, 0.48))
        slots = VGroup(*[
            self._panel(0.24, 0.19, DIM, center + at(x, 0.04))
            for x in (-0.48, -0.16, 0.16, 0.48)
        ])
        return VGroup(body, name, slots)

    def _bar(self, center, proportion, color):
        track = Rectangle(width=1.5, height=0.09, stroke_color=DIM, stroke_width=1.5)
        fill = Rectangle(
            width=max(0.01, 1.5 * proportion), height=0.09,
            fill_color=color, fill_opacity=1, stroke_width=0,
        )
        track.move_to(center + at(0, -0.43))
        fill.move_to(center + at(-0.75 + fill.width / 2, -0.43))
        return VGroup(track, fill)

    def _lb(self, center, name="load balancer", scale=0.86):
        icon = load_balancer().scale(scale)
        icon.shift(center - icon[0].get_center())
        if not name:
            icon.remove(icon[2])
        elif name != "load balancer":
            label = mono(name, YELLOW, 15).move_to(icon[2])
            icon[2].become(label)
        return icon

    def _port(self, index):
        return SERVERS[index] + at(-0.82, 0.04)

    def _source(self):
        return self.lb[0].get_right() + at(0.18, 0)

    def _tag(self, text, color=YELLOW, size=19):
        return mono(text, color, size).move_to(at(3.55, 1.25))

    def _slot(self, index, busy=True):
        slot = self.nodes[1][2][index]
        return slot.animate.set_stroke(ORANGE if busy else DIM).set_fill(
            ORANGE if busy else PANEL
        )

    def _cap(self, value, color=INK):
        return mono(f"{value} req/s", color, 17).move_to(at(1.72, 0.12))

    def _timer(self, seconds):
        return mono(f"upload {seconds} s", ORANGE, 15).move_to(at(0.2, -0.68))

    def _count(self, index, count, color=INK):
        return mono(f"open: {count}", color, 17).move_to(SERVERS[index] + at(1.52, 0.12))

    def _packet(self, color=YELLOW):
        return self._panel(0.17, 0.11, color, at(0, 0)).set_fill(color)

    def _flight(self, points, color, label=None):
        path = VMobject().set_points_as_corners(points)
        packet = card(label, color, 14) if label else self._packet(color)
        packet.move_to(points[0]).set_z_index(3).set_opacity(0)

        def fly(mob, alpha):
            mob.move_to(path.point_from_proportion(min(alpha / 0.86, 1)))
            mob.set_opacity(min(alpha / 0.1, 1, (1 - alpha) / 0.14))

        return UpdateFromAlphaFunc(packet, fly, rate_func=linear, remover=True)

    def _flows(self, start, targets, color=YELLOW, count=5):
        dots = VGroup()
        animations = []
        for end in targets:
            group, animation = self.stream([start, end], count, color, 0.045)
            dots.add(*group)
            animations.append(animation)
        return dots, animations

    def _wire_balancer(self, lb):
        source = lb[0].get_right()
        return VGroup(*[link(source, self._port(k), DIM, 1.5) for k in range(3)])

    def _table(self, center, values, size=14, first_server=1):
        rows = VGroup()
        for index, value in enumerate(values):
            point = center + at(0, -index * 0.26)
            row = self._panel(1.35, 0.23, DIM, point)
            entry = mono(f"S{first_server + index}   {value}", GREY, size).move_to(row)
            rows.add(VGroup(row, entry))
        return rows

    def b00(self):
        self.users = crowd(USERS, n=55, radius=0.64, color=GREY)
        self.lb = self._lb(BALANCER)
        self.db = cylinder("database", TEAL)
        self.db.shift(DATABASE - self.db[1].get_center())
        self.nodes = [self._server(k + 1, point) for k, point in enumerate(SERVERS)]
        self.bars = [self._bar(point, NORMAL_LOAD, GREEN) for point in SERVERS]
        self.client_label = mono("clients", GREY, 16).move_to(USERS + at(0, -1.02))
        self.inlet = link(self.users.get_right(), self.lb[0].get_left())
        self.routes = self._wire_balancer(self.lb)
        self.db_routes = VGroup(*[
            link(node[0].get_right(), self.db[1].get_left(), DIM, 1.5) for node in self.nodes
        ])
        self.frames, self.values = self.build_meters([
            Meter("rps", "requests/s", REQUESTS_PER_SECOND),
            Meter("wait", "wait", NORMAL_WAIT, "ms"),
        ], color_by="wait")
        self.stage = VGroup(
            self.inlet, self.routes, self.db_routes, self.users, self.client_label, self.lb, self.db,
            *self.nodes, *self.bars, self.frames, self.values,
        )
        self.timer = self._timer(10)
        health = self._tag("health check ✓", GREEN)
        self.seq([
            (lambda: FadeIn(self.stage, lag_ratio=0.08), 1.0),
            (lambda: [FadeIn(health), self._slot(0), FadeIn(self.timer)], 0.55),
            (lambda: Indicate(health, color=GREEN, scale_factor=1.06), 0.55),
            (lambda: FadeOut(health), 0.3),
        ])

    def b01(self):
        title = Text("Slow requests and smarter balancing", font=SERIF, color=INK, font_size=44)
        subtitle = Text("Episode 1 · Part 6", font=SERIF, color=YELLOW, font_size=27)
        subtitle.move_to(at(0, -0.68))
        self.corner = Text("Episode 1 · Part 6", font=SERIF, color=GREY, font_size=20)
        self.corner.move_to(at(-6.72 + self.corner.width / 2, 3.35))
        self.seq([
            (lambda: [FadeOut(self.stage), FadeOut(self.timer)], 0.5),
            (lambda: [Write(title), FadeIn(subtitle)], 1.1),
            (lambda: [FadeOut(title), Transform(subtitle, self.corner)], 0.6),
        ])
        self.remove(subtitle)
        self.add(self.pin(self.corner))
        self.nodes[1][2][0].set_stroke(DIM).set_fill(PANEL)

    def b02(self):
        self.capacity = self._cap(300)
        order = mono("round robin", YELLOW, 17).move_to(at(-2.8, -1.1))
        self.order = order
        polls = [card("13 ms", YELLOW, 13) for _ in SERVERS]
        steps = [(lambda: [FadeIn(self.stage), FadeIn(order), FadeIn(self.capacity)], 0.6)]
        for index, poll in enumerate(polls):
            destination = self._port(index) + at(-0.4, 0)
            steps.extend([
                (lambda poll=poll, destination=destination: self.travel(poll, self._source(), destination), 0.45),
                (lambda poll=poll, index=index: [FadeOut(poll), Indicate(self.bars[index], color=GREEN)], 0.25),
            ])
        self.seq(steps)

    def b03(self):
        upload = card("50 MB", ORANGE, 20)
        slot = self.nodes[1][2][0]
        self.seq([
            (lambda: [
                self.zoom_to(at(-1.22, 0.06), width=11.7), FadeOut(self.db), FadeOut(self.db_routes),
            ], 0.7),
            (lambda: self.travel(upload, self._source(), self._port(1) + at(-0.52, 0)), 0.8),
            (lambda: [upload.animate.move_to(slot).scale(0.24), self._slot(0), FadeIn(self.timer)], 0.55),
            (lambda: [FadeOut(upload), Transform(self.timer, self._timer(9))], 1.0),
        ])

    def b04(self):
        self.seq([
            (lambda: [
                Transform(self.capacity, self._cap("~225", ORANGE)),
                Indicate(self.nodes[1][2][1:], color=GREEN, scale_factor=1.08),
            ], 0.8),
            (lambda: Transform(self.timer, self._timer(8)), 1.0),
            (lambda: [self.zoom_reset(), FadeIn(self.db), FadeIn(self.db_routes)], 0.75),
        ])

    def b05(self):
        self.load_tags = [
            mono(value, color, 15).move_to(point + at(0, -0.68))
            for point, value, color in zip(SERVERS, ("56%", "74%", "56%"), (GREEN, ORANGE, GREEN))
        ]
        self.load_tags[1].move_to(at(1.64, -0.3))
        rate = self._tag("167 ÷ 225 ≈ 74%", ORANGE)
        self.seq([
            (lambda: [
                FadeIn(rate), Transform(self.bars[1], self._bar(SERVERS[1], 0.74, ORANGE)),
                *[FadeIn(tag) for tag in self.load_tags], *self.meters_to(wait=37),
            ], 1.2),
            (lambda: Transform(self.timer, self._timer(6)), 1.2),
            (lambda: FadeOut(rate), 0.3),
        ])

    def b06(self):
        upload = card("50 MB", ORANGE, 20)
        slot = self.nodes[1][2][1]
        self.seq([
            (lambda: self.travel(upload, self._source(), self._port(1) + at(-0.52, 0)), 0.7),
            (lambda: [upload.animate.move_to(slot).scale(0.24), self._slot(1)], 0.55),
            (lambda: [
                FadeOut(upload), Transform(self.capacity, self._cap("~150", RED)),
                Transform(self.timer, self._timer(5)),
            ], 1.0),
        ])

    def b07(self):
        self.queue = VGroup(*[
            self._panel(0.18, 0.23, ORANGE, at(-0.87 - k * 0.23, 0)).set_fill(ORANGE)
            for k in range(6)
        ])
        self.growth = self._tag("+17 queued / s", RED)
        arrive = mono("167 in", YELLOW, 17).move_to(at(2.84, 0.89))
        leave = mono("150 out", GREEN, 17).move_to(at(4.12, 0.89))
        compare = self._panel(2.65, 0.48, DIM, at(3.48, 0.89))
        self.throughput = VGroup(compare, arrive, leave)
        steps = [
            (lambda: [
                Transform(self.bars[1], self._bar(SERVERS[1], 1, RED)),
                Transform(self.load_tags[1], mono(">100%", RED, 15).move_to(self.load_tags[1])),
                FadeIn(self.growth), FadeIn(self.throughput), *self.meters_to(wait=340),
            ], 0.6),
        ]
        for index, tile in enumerate(self.queue):
            steps.append((lambda tile=tile, index=index: [
                self._flight((self._source(), tile.get_center()), ORANGE),
                FadeIn(tile, shift=at(-0.13, 0)),
                *self.meters_to(wait=600 + index * 440),
            ], 0.38))
        self.seq(steps)

    def b08(self):
        self.spare = self._tag("spare room, unused", GREEN).move_to(at(3.45, 1.62))
        self.seq([
            (lambda: [
                FadeOut(self.growth), FadeOut(self.throughput), FadeIn(self.spare),
                Indicate(self.bars[0], color=GREEN), Indicate(self.bars[2], color=GREEN),
            ], 0.85),
        ])

    def b09(self):
        self.counts = [self._count(k, n) for k, n in enumerate((2, 12, 2))]
        incoming, moves_in = self._flows(self._source(), [self._port(0)], count=1)
        outgoing, moves_out = self._flows(self._port(0), [self._source()], GREEN, count=1)
        self.seq([
            (lambda: [
                FadeOut(self.capacity), FadeOut(self.spare), FadeOut(self.order),
                *[FadeOut(tag) for tag in self.load_tags],
            ], 0.45),
            (lambda: FadeIn(VGroup(*self.counts), lag_ratio=0.18), 0.6),
            (lambda: moves_in, 0.6),
            (lambda: [FadeOut(incoming), Transform(self.counts[0], self._count(0, 3, YELLOW))], 0.45),
            (lambda: moves_out, 0.6),
            (lambda: [FadeOut(outgoing), Transform(self.counts[0], self._count(0, 2, GREEN))], 0.45),
        ])

    def b10(self):
        self.seq([
            (lambda: [Indicate(self.counts[0], color=GREEN), Indicate(self.counts[2], color=GREEN)], 0.75),
            (lambda: Indicate(self.counts[1], color=RED, scale_factor=1.18), 0.95),
        ])

    def b11(self):
        self.least = mono("least connections", YELLOW, 17).move_to(at(-2.83, -1.07))
        dots, flows = self._flows(self._source(), [self._port(0), self._port(2)])
        self.seq([
            (lambda: [FadeIn(self.least), self.routes[1].animate.set_stroke(DIM, opacity=0.3)], 0.5),
            (lambda: flows, 1.5),
            (lambda: FadeOut(dots), 0.25),
        ])

    def b12(self):
        drained = [
            self._flight((tile.get_center(), self._port(1), SERVERS[1] + at(0.8, 0)), GREEN)
            for tile in self.queue
        ]
        self.seq([
            (lambda: [
                FadeOut(self.queue[3:], shift=at(0.32, 0), lag_ratio=0.2),
                AnimationGroup(*drained[:3], lag_ratio=0.32),
                Transform(self.counts[1], self._count(1, 7, ORANGE)),
                Transform(self.timer, self._timer(2)), *self.meters_to(wait=850),
            ], 1.0),
            (lambda: [
                FadeOut(self.queue[:3], shift=at(0.32, 0), lag_ratio=0.2), FadeOut(self.timer),
                AnimationGroup(*drained[3:], lag_ratio=0.32),
                self._slot(0, False), self._slot(1, False),
                Transform(self.counts[1], self._count(1, 2, GREEN)),
                Transform(self.bars[1], self._bar(SERVERS[1], NORMAL_LOAD, GREEN)),
                self.routes[1].animate.set_stroke(DIM, opacity=1), *self.meters_to(wait=NORMAL_WAIT),
            ], 1.1),
        ])

    def b13(self):
        origin = at(3.0, -0.87)
        reasons = VGroup(*[
            mono(reason, ORANGE, 16).move_to(at(2.26 + k * 1.28, 1.05))
            for k, reason in enumerate(("upload", "slow disk", "busy CPU"))
        ])
        result = mono("more open requests", YELLOW, 18).move_to(origin)
        spokes = VGroup(*[
            link(reason.get_bottom() + at(0, -0.09), result.get_top() + at(0, 0.09), ORANGE, 1.5)
            for reason in reasons
        ])
        self.causes = VGroup(reasons, spokes, result)
        self.seq([
            (lambda: FadeIn(reasons, lag_ratio=0.23), 0.75),
            (lambda: [Create(spokes), FadeIn(result)], 0.65),
            (lambda: Indicate(self.counts[1], color=YELLOW, scale_factor=1.12), 0.65),
        ])

    def b14(self):
        weights = VGroup(*[
            mono(text, BLUE, 16).move_to(point + at(0, -0.72))
            for point, text in zip(SERVERS, ("weight 1", "16 cores · weight 4", "weight 1"))
        ])
        big = self._panel(1.87, 0.66, BLUE, SERVERS[1]).set_fill(PANEL, opacity=0)
        ratio = self._tag("1 : 4 : 1", YELLOW).move_to(at(3.25, 1.03))
        self.weights = VGroup(weights, big, ratio)
        weighted = AnimationGroup(*[
            self._flight((self._source(), self._port(index)), YELLOW, "poll")
            for index in (0, 1, 1, 1, 1, 2)
        ], lag_ratio=0.35)
        self.seq([
            (lambda: [FadeOut(self.causes), FadeOut(self.least), Create(big), FadeIn(weights), FadeIn(ratio)], 0.7),
            (lambda: weighted, 2.2),
        ])

    def b15(self):
        self.peers = [
            self._lb(at(-2.8, 1.78), "LB 2", 0.67),
            self._lb(STANDBY, "LB 3", 0.67),
        ]
        self.balancers = [self.lb, *self.peers]
        self.tables = [
            self._table(at(-4.25, y), (2, 2, 2))
            for y in (0.31, 2.09, -1.48)
        ]
        self.peer_links = VGroup(*[
            link(self.users.get_right(), peer[0].get_left(), DIM, 1.5) for peer in self.peers
        ])
        self.multi = VGroup(self.peer_links, *self.peers, *self.tables)
        self.seq([
            (lambda: [FadeOut(self.weights), Create(self.peer_links), *[FadeIn(p) for p in self.peers]], 0.75),
            (lambda: FadeIn(VGroup(*self.tables), lag_ratio=0.23), 0.8),
        ])

    def b16(self):
        self.fourth = self._server(4, FOURTH)
        self.fourth[0].set_stroke(DIM)
        self.fourth[1].set_color(GREY)
        self.fourth_count = mono("open: 0", GREY, 17).move_to(FOURTH + at(1.52, 0.12))
        self.fourth_bar = self._bar(FOURTH, 0, GREEN)
        self.new_node = VGroup(self.fourth, self.fourth_count, self.fourth_bar)
        self.unknown = mono("?", GREY, 25).move_to(FOURTH + at(0, -0.75))
        self.new_rows = [
            self._table(at(-4.25, y), (0,), first_server=4)[0]
            for y in (-0.47, 1.31, -2.26)
        ]
        self.seq([
            (lambda: [FadeIn(self.new_node), FadeIn(self.unknown, scale=0.75)], 0.55),
            (lambda: [*[FadeIn(row) for row in self.new_rows], Indicate(self.fourth_count, color=YELLOW)], 0.7),
        ])

    def b17(self):
        target = FOURTH + at(-0.8, 0)
        self.herd_links = VGroup()
        motions = []
        for index, lb in enumerate(self.balancers):
            start = lb[0].get_right()
            end = target + at(0, (index - 1) * 0.16)
            y = -2.52 - index * 0.13
            points = (start, at(-1.78 + index * 0.13, y), at(2.08, y), end)
            route = VMobject().set_points_as_corners(points).set_stroke(YELLOW, width=1.5)
            self.herd_links.add(route)
            motions.append(self._flight(points, YELLOW))
        self.seq([
            (lambda: [
                Create(self.herd_links), FadeOut(self.unknown),
                *[row[0].animate.set_stroke(YELLOW) for row in self.new_rows],
            ], 0.5),
            (lambda: motions, 1.15),
            (lambda: [
                self.fourth[0].animate.set_stroke(RED),
                Transform(self.fourth_bar, self._bar(FOURTH, 1, RED)),
                Transform(self.fourth_count, mono("open: 12", RED, 17).move_to(self.fourth_count)),
            ], 0.4),
        ])

    def b18(self):
        self.herding = mono("herding", RED, 23).move_to(at(4.92, 1.42))
        self.seq([
            (lambda: [FadeIn(self.herding, scale=0.9), self.herd_links.animate.set_stroke(RED)], 0.65),
            (lambda: Flash(FOURTH + at(-0.8, 0), color=RED, flash_radius=0.26), 0.7),
        ])

    def b19(self):
        self.fourth_route = link(self._source(), FOURTH + at(-0.82, 0), DIM, 1.5)
        self.power = mono("power of two choices", YELLOW, 16).move_to(at(-2.75, -1.04))
        sampled = self._table(at(-4.25, 0.55), (2, 2, 2, 12), size=16)
        choices = np.random.default_rng(11).choice(4, size=2, replace=False)
        counters = [*self.counts, self.fourth_count]
        points = [self._port(i) for i in range(3)] + [FOURTH + at(-0.82, 0)]
        loads = (2, 2, 2, 12)
        winner, other = sorted(choices, key=loads.__getitem__)
        compare = self._tag(f"{loads[winner]} < {loads[other]}", YELLOW, 23)
        self.seq([
            (lambda: [
                FadeOut(self.multi), FadeOut(VGroup(*self.new_rows)), FadeOut(self.herding),
                FadeOut(self.herd_links), Create(self.fourth_route), FadeIn(self.power), FadeIn(sampled),
            ], 0.55),
            (lambda: [
                *[Flash(points[i], color=YELLOW, flash_radius=0.3) for i in choices],
                *[Indicate(counters[i], color=YELLOW) for i in choices],
                *[sampled[i][0].animate.set_stroke(YELLOW) for i in choices],
                FadeIn(compare),
            ], 0.85),
            (lambda: self._flight((self._source(), points[winner]), YELLOW, "poll"), 0.8),
            (lambda: [FadeOut(sampled), FadeOut(compare)], 0.3),
        ])

    def b20(self):
        fanout = [
            (self._source(), self._port(0)), (self._source(), self._port(2)),
            (self._source(), self._port(1)), (self._source(), FOURTH + at(-0.82, 0)),
        ]
        positions = (0, 1, 2, 3, 1, 3, 0, 2)
        streams = [
            AnimationGroup(*[
                self._flight(fanout[index], TEAL if index == 3 else YELLOW)
                for index in window
            ], lag_ratio=0.28)
            for window in (positions[:4], positions[4:])
        ]
        counter_at = self.fourth_count.get_center()
        self.seq([
            (lambda: [
                self.fourth[0].animate.set_stroke(BLUE), self.fourth[1].animate.set_color(BLUE),
                Transform(self.fourth_bar, self._bar(FOURTH, 0, GREEN)),
                Transform(self.fourth_count, mono("open: 0", GREY, 17).move_to(self.fourth_count)),
            ], 0.55),
            (lambda: [
                streams[0], Transform(self.fourth_bar, self._bar(FOURTH, 0.28, GREEN)),
                Transform(self.fourth_count, mono("open: 1", GREEN, 17).move_to(counter_at)),
            ], 1.2),
            (lambda: [
                streams[1], Transform(self.fourth_bar, self._bar(FOURTH, 0.56, GREEN)),
                Transform(self.fourth_count, mono("open: 2", GREEN, 17).move_to(counter_at)),
            ], 1.2),
        ])

    def _chart(self, x, caption, values, color):
        panel = self._panel(3.28, 3.13, DIM, at(x, -0.38))
        floor = Line(at(x - 1.26, -0.94), at(x + 1.26, -0.94), color=DIM, stroke_width=1.5)
        guides = VGroup(*[
            link(at(x - 1.26, y), at(x + 1.26, y), DIM, 0.8).set_opacity(0.45)
            for y in (-0.38, 0.18, 0.74)
        ])
        bars = VGroup(*[
            Rectangle(width=0.4, height=height, stroke_width=0, fill_color=color, fill_opacity=1)
            .move_to(at(x - 0.87 + idx * 0.58, -0.94 + height / 2))
            for idx, height in enumerate(values)
        ])
        servers = VGroup(*[
            mono(f"S{index + 1}", GREY, 14).move_to(at(x - 0.87 + index * 0.58, -1.13))
            for index in range(4)
        ])
        label = mono(caption, INK, 20).move_to(at(x, -1.59))
        return VGroup(panel, floor, guides, servers, label, bars)

    def b21(self):
        self.charts = VGroup(
            self._chart(-3.8, "1 pick", (0.38, 1.84, 0.73, 1.35), ORANGE),
            self._chart(0, "2 picks", (1.00, 1.14, 1.05, 1.11), TEAL),
            self._chart(3.8, "3 picks", (1.05, 1.10, 1.06, 1.09), TEAL),
        )
        heading = Text("Server loads", font=SERIF, color=INK, font_size=30).move_to(at(0, 1.65))
        self.chart_heading = heading
        self.power_stage = VGroup(
            self.stage, *self.counts, self.new_node, self.fourth_route, self.power,
        )
        self.seq([
            (lambda: [FadeOut(self.power_stage), Write(heading)], 0.55),
            (lambda: FadeIn(VGroup(*[chart[:-1] for chart in self.charts])), 0.45),
            *[(lambda chart=chart: GrowFromEdge(chart[-1], DOWN), 0.7) for chart in self.charts],
        ])

    def b22(self):
        self.pick_table = self._table(at(-4.25, 0.43), (2, 3, 2, 1), size=16)
        self.seq([
            (lambda: [FadeOut(self.charts), FadeOut(self.chart_heading)], 0.45),
            (lambda: [FadeIn(self.power_stage), FadeIn(self.pick_table)], 0.6),
            (lambda: [
                Transform(self.counts[1], self._count(1, 3)),
                Transform(self.fourth_count, mono("open: 1", GREEN, 17).move_to(self.fourth_count)),
            ], 0.4),
            (lambda: [self.pick_table[k][0].animate.set_stroke(YELLOW) for k in (1, 3)], 0.65),
            (lambda: [
                Indicate(self.pick_table[3][1], color=GREEN, scale_factor=1.12),
                self._flight((self._source(), FOURTH + at(-0.82, 0)), YELLOW, "poll"),
            ], 0.65),
        ])

    def b23(self):
        lab = Text("Shared workers", font=SERIF, font_size=35, color=INK).move_to(at(0, 1.76))
        upload_label = mono("uploads", ORANGE, 20).move_to(at(-4.32, 0.71))
        poll_label = mono("polls", YELLOW, 20).move_to(at(-4.32, -0.56))
        upload_path = (at(-3.57, 0.7), at(-2.42, 0.7), at(-1.47, 0.25), at(0.5, 0.25))
        poll_path = (at(-3.57, -0.56), at(-2.42, -0.56), at(-1.47, 0.25))
        lanes = VGroup(*[
            link(a, b, color, 1.6)
            for color, points in ((ORANGE, upload_path), (YELLOW, poll_path))
            for a, b in zip(points, points[1:])
        ])
        body = self._panel(5.05, 1.3, BLUE, at(2.42, 0.25))
        slots = VGroup(*[
            self._panel(0.89, 0.55, DIM, at(0.7 + index * 1.12, 0.25))
            for index in range(4)
        ])
        filled = VGroup(*[
            card("10 s", ORANGE, 19).move_to(slot)
            for slot in slots
        ])
        blocked = VGroup(*[
            card("13 ms", YELLOW, 14).move_to(at(x, -0.34 + 0.41 * (x + 2.14)))
            for x in (-2.14, -1.13)
        ])
        jam = cross(size=0.17, width=4).move_to(at(-0.42, 0.25))
        self.shared = VGroup(lab, upload_label, poll_label, lanes, body, slots, filled, blocked, jam)
        arrivals = AnimationGroup(*[
            self._flight((*upload_path[:-1], slot.get_center()), ORANGE, "10 s")
            for slot in slots
        ], lag_ratio=0.38)
        self.seq([
            (lambda: [FadeOut(self.power_stage), FadeOut(self.pick_table)], 0.5),
            (lambda: [Write(lab), FadeIn(upload_label), FadeIn(poll_label), Create(lanes), FadeIn(body), FadeIn(slots)], 0.7),
            (lambda: [arrivals, FadeIn(filled, lag_ratio=0.26)], 1.2),
            (lambda: [self._flight(poll_path, YELLOW, "13 ms"), Create(jam)], 0.7),
            (lambda: FadeIn(blocked, lag_ratio=0.25, shift=at(0.28, 0)), 0.55),
        ])

    def b24(self):
        pool_center = at(0.2, -2.77)
        pool = self._panel(1.65, 0.5, ORANGE, pool_center)
        name = mono("upload pool", ORANGE, 16).move_to(pool)
        dedicated = link(self._source(), pool.get_left(), ORANGE, 1.8)
        path = mono("/upload", ORANGE, 15).move_to(at(-1.84, -2.54))
        self.upload_pool = VGroup(pool, name, dedicated, path)
        uploads, slow = self._flows(self._source(), [pool.get_left()], ORANGE, count=4)
        polls, fast = self._flows(self._source(), [self._port(k) for k in range(3)], GREEN, count=4)
        self.seq([
            (lambda: FadeOut(self.shared), 0.5),
            (lambda: FadeIn(VGroup(self.stage, *self.counts)), 0.6),
            (lambda: [
                Create(dedicated), FadeIn(pool), FadeIn(name), FadeIn(path),
                Transform(self.counts[1], self._count(1, 2, GREEN)),
            ], 0.6),
            (lambda: slow + fast, 1.5),
            (lambda: [FadeOut(uploads), FadeOut(polls)], 0.3),
        ])

    def b25(self):
        hull = Polygon(
            at(-2.6, 0.73), at(2.6, 0.73), at(2.35, 0.18), at(1.65, -0.76),
            at(-1.85, -0.76), at(-2.38, -0.22),
            stroke_color=BLUE, stroke_width=3,
        )
        walls = VGroup(*[link(at(x, 0.72), at(x, -0.76), BLUE, 3) for x in (-0.8, 0.8)])
        bridge = Polygon(
            at(-1.78, 0.73), at(-1.78, 1.06), at(-1.21, 1.06),
            at(-0.92, 0.73), stroke_color=BLUE, stroke_width=2,
        )
        deck_hardware = VGroup(
            bridge, link(at(-1.49, 1.06), at(-1.49, 1.28), BLUE, 2),
            link(at(-1.64, 1.23), at(-1.34, 1.23), BLUE, 2),
            *[Dot(at(x, 0.46), color=BLUE, radius=0.038) for x in (-1.78, -1.34, -0.5, 0.5, 1.34, 1.78)],
        )
        water = Rectangle(
            width=1.6, height=0.92, fill_color=TEAL, fill_opacity=0.72, stroke_width=0,
        ).move_to(at(0, -0.3))
        waterline = Line(at(-0.8, 0.16), at(0.8, 0.16), color=TEAL, stroke_width=3)
        label = Text("Bulkhead", font=SERIF, color=INK, font_size=35).move_to(at(0, 1.78))
        self.ship = VGroup(hull, deck_hardware, water, waterline, walls, label)
        self.seq([
            (lambda: [FadeOut(VGroup(self.stage, *self.counts, self.upload_pool)), FadeIn(label)], 0.55),
            (lambda: [Create(hull), Create(deck_hardware), Create(walls)], 0.9),
            (lambda: [GrowFromEdge(water, DOWN), Create(waterline)], 1.1),
            (lambda: Indicate(walls, color=TEAL, scale_factor=1.02), 0.6),
        ])

    def b26(self):
        self.loss = cross(self.lb[0], size=0.35, width=6)
        self.outage = mono("no route", RED, 19).move_to(at(-4.32, 0.77))
        self.seq([
            (lambda: [FadeOut(self.ship), FadeIn(self.stage)], 0.6),
            (lambda: [
                Create(self.loss), self.lb[0].animate.set_stroke(RED), FadeIn(self.outage),
                self.inlet.animate.set_stroke(DIM, opacity=0.16),
                self.routes.animate.set_stroke(DIM, opacity=0.16),
                self.db_routes.animate.set_stroke(DIM, opacity=0.16),
                self.users.animate.set_color(RED), *self.meters_to(rps=0),
            ], 0.8),
        ])

    def b27(self):
        self.standby = self._lb(STANDBY, "standby")
        self.standby[0].set_stroke(DIM)
        self.standby[1].set_stroke(DIM)
        self.standby[2].set_color(GREY)
        self.active_label = mono("active", YELLOW, 15).move_to(self.lb[2])
        self.address = card("13.234.10.7", PURPLE, 18).move_to(at(-2.8, 1.32))
        self.address_label = mono("floating address", PURPLE, 15).move_to(at(-2.8, 1.74))
        self.address_link = link(self.address.get_bottom(), self.lb[0].get_top(), PURPLE, 1.8)
        self.heartbeat = link(BALANCER + at(0.67, -0.2), STANDBY + at(0.67, 0.19), DIM, 1.8, dashed=True)
        self.seq([
            (lambda: [
                FadeOut(self.loss), FadeOut(self.outage), self.lb[0].animate.set_stroke(YELLOW),
                Transform(self.lb[2], self.active_label), FadeIn(self.standby), Create(self.heartbeat),
            ], 0.75),
            (lambda: [
                FadeIn(self.address), FadeIn(self.address_label), Create(self.address_link),
                self.users.animate.set_color(GREY),
                self.inlet.animate.set_stroke(DIM, opacity=1),
                self.routes.animate.set_stroke(DIM, opacity=1),
                self.db_routes.animate.set_stroke(DIM, opacity=1), *self.meters_to(rps=REQUESTS_PER_SECOND),
            ], 0.65),
        ])

    def b28(self):
        self.pulse_label = mono("heartbeat / 1 s", GREEN, 15).move_to(at(-1.73, -2.93))
        steps = [(lambda: FadeIn(self.pulse_label), 0.25)]
        for _ in range(3):
            pulse = Dot(self.heartbeat.get_start(), color=GREEN, radius=0.07)
            steps.extend([
                (lambda pulse=pulse: self.travel(pulse, self.heartbeat.get_start(), self.heartbeat.get_end()), 0.88),
                (lambda pulse=pulse: FadeOut(pulse), 0.12),
            ])
        self.seq(steps)

    def b29(self):
        down = cross(self.lb[0], size=0.35, width=6)
        self.down = down
        ticks = VGroup(*[
            Dot(at(-1.86, -0.49 - index * 0.42), radius=0.065, color=RED)
            for index in range(3)
        ])
        self.missed = mono("missed heartbeats", RED, 15).move_to(at(-1.73, -2.93))
        self.backup_in = link(self.users.get_right(), self.standby[0].get_left(), TEAL, 1.6)
        self.backup_routes = self._wire_balancer(self.standby).set_stroke(TEAL, opacity=0.55)
        address_target = at(-4.19, -1.55)
        moved_link = link(address_target + at(0.68, 0), self.standby[0].get_left(), PURPLE, 1.8)
        self.seq([
            (lambda: [
                Create(down), self.inlet.animate.set_stroke(DIM, opacity=0.16),
                self.routes.animate.set_stroke(DIM, opacity=0.16), *self.meters_to(rps=0),
                FadeOut(self.pulse_label), FadeIn(self.missed),
                Transform(self.lb[2], mono("down", RED, 15).move_to(self.lb[2])),
            ], 0.45),
            *[(lambda tick=tick: FadeIn(tick), 1.0) for tick in ticks],
            (lambda: [
                self.address.animate.move_to(address_target),
                self.address_label.animate.move_to(address_target + at(0, 0.36)),
                Transform(self.address_link, moved_link),
                self.standby[0].animate.set_stroke(YELLOW), self.standby[1].animate.set_stroke(YELLOW),
                Transform(self.standby[2], mono("active", YELLOW, 15).move_to(self.standby[2])),
            ], 0.45),
            (lambda: [
                Create(self.backup_in), Create(self.backup_routes), FadeOut(ticks),
                *self.meters_to(rps=REQUESTS_PER_SECOND),
            ], 0.55),
            (lambda: AnimationGroup(*[
                self._flight((
                    self.users.get_right(), self.standby[0].get_center(), self._port(index),
                ), TEAL)
                for index in (0, 2, 1)
            ], lag_ratio=0.24), 1.0),
        ])

    def b30(self):
        points = [at(2.33 + 0.58 * k, 1.46) for k in range(4)]
        gap = VGroup(*[link(a, b, RED, 2.5) for a, b in zip(points, points[1:])])
        ends = VGroup(*[link(p + at(0, -0.12), p + at(0, 0.12), RED, 2.5) for p in points])
        labels = VGroup(
            mono("0", GREY, 15).move_to(points[0] + at(0, 0.31)),
            mono("3 s", RED, 16).move_to(points[-1] + at(0, 0.31)),
        )
        retry = card("retry · id=42", PURPLE, 14).move_to(at(2.6, 0.97))
        ok = mono("200 OK", GREEN, 15).move_to(at(4.86, 0.97))
        self.timeline = VGroup(gap, ends, labels, retry, ok)
        self.seq([
            (lambda: [FadeOut(self.missed), Create(gap), Create(ends), FadeIn(labels)], 0.75),
            (lambda: FadeIn(retry), 0.35),
            (lambda: self.travel(retry, at(2.6, 0.97), at(3.94, 0.97)), 0.75),
            (lambda: [FadeIn(ok), Indicate(retry, color=GREEN, scale_factor=1.03)], 0.7),
        ])

    def b31(self):
        outline = Polygon(
            at(2.1, -0.9), at(1.84, -0.35), at(2.12, 0.26), at(2.61, 0.4),
            at(2.67, 0.93), at(3.34, 1.29), at(4.04, 1.04), at(4.53, 1.16),
            at(5.1, 0.75), at(5.17, 0.37), at(5.73, 0.27), at(6.15, -0.22),
            at(5.84, -0.85), at(5.27, -1.01), at(2.53, -1.01),
            stroke_color=TEAL, stroke_width=2.5, fill_color=PANEL, fill_opacity=1,
        ).round_corners(0.2)
        icons = VGroup(*[self._lb(at(x, -0.21), "", scale=0.57) for x in (2.75, 3.98, 5.19)])
        address = card("one address", PURPLE, 14).move_to(at(3.98, 0.52))
        links = VGroup(*[link(address.get_bottom(), icon[0].get_top(), PURPLE, 1.3) for icon in icons])
        label = mono("managed load balancer", TEAL, 16).move_to(at(3.98, -1.31))
        self.cloud = VGroup(outline, links, icons, address, label)
        self.seq([
            (lambda: [FadeOut(self.timeline), FadeOut(self.db), FadeOut(self.db_routes)], 0.5),
            (lambda: [Create(outline), FadeIn(label)], 0.7),
            (lambda: [FadeIn(address), Create(links), FadeIn(icons, lag_ratio=0.21)], 0.7),
        ])

    def b32(self):
        state = mono("keeps state", YELLOW, 17).move_to(at(3.38, 1.42))
        idle = mono("standby = paid idle", ORANGE, 17).move_to(at(3.38, -1.42))
        state_box = self._panel(2.73, 0.48, YELLOW, state.get_center())
        idle_box = self._panel(2.73, 0.48, ORANGE, idle.get_center())
        self.costs = VGroup(state_box, state, idle_box, idle)
        self.seq([
            (lambda: [FadeOut(self.cloud), FadeIn(state_box), FadeIn(state)], 0.55),
            (lambda: [FadeIn(idle_box), FadeIn(idle), Indicate(self.standby[0], color=ORANGE, scale_factor=1.08)], 0.75),
        ])

    def b33(self):
        self.round_robin = VGroup(
            mono("round robin", YELLOW, 22).move_to(at(3.65, 1.33)),
            mono("fine when requests are equal", GREY, 14).move_to(at(3.65, 0.94)),
        )
        self.seq([
            (lambda: [
                FadeOut(self.costs), FadeOut(self.heartbeat), FadeOut(self.down),
                FadeOut(self.standby), FadeOut(self.address), FadeOut(self.address_label),
                FadeOut(self.address_link), FadeOut(self.backup_in),
                FadeOut(self.backup_routes), FadeIn(self.db), FadeIn(self.db_routes),
                self.inlet.animate.set_stroke(DIM, opacity=1),
                self.routes.animate.set_stroke(DIM, opacity=1),
                Transform(self.lb[2], load_balancer().scale(0.86)[2].move_to(self.lb[2])),
            ], 0.65),
            (lambda: FadeIn(self.round_robin, lag_ratio=0.24), 0.65),
        ])

    def _recap(self, number, text, y, color):
        row = VGroup(badge(number, color), mono(text, INK, 17)).arrange(
            at(1, 0), buff=0.15,
        )
        return row.move_to(at(1.9 + row.width / 2, y))

    def b34(self):
        self.recap = [
            self._recap(1, "round robin · equal cost", 0.76, YELLOW),
            self._recap(2, "count open requests", 0.19, BLUE),
            self._recap(3, "compare two choices", -0.38, TEAL),
            self._recap(4, "isolate work · standby LB", -0.95, PURPLE),
        ]
        panel = self._panel(4.9, 3.26, DIM, at(3.98, 0.02))
        heading = Text("Smarter balancing", font=SERIF, font_size=27, color=INK).move_to(at(3.98, 1.25))
        self.recap_frame = VGroup(panel, heading)
        self.seq([
            (lambda: [FadeOut(self.round_robin), FadeOut(self.db), FadeOut(self.db_routes), FadeIn(self.recap_frame)], 0.55),
            (lambda: FadeIn(self.recap[0], shift=at(0.2, 0)), 0.65),
            (lambda: Indicate(self.nodes[1][0], color=ORANGE, scale_factor=1.04), 0.7),
        ])

    def b35(self):
        self.seq([
            (lambda: FadeIn(self.recap[1], shift=at(0.2, 0)), 0.6),
            (lambda: FadeIn(self.recap[2], shift=at(0.2, 0)), 0.6),
        ])

    def b36(self):
        self.seq([
            (lambda: FadeIn(self.recap[3], shift=at(0.2, 0)), 0.7),
            (lambda: Indicate(self.recap[3][0], color=PURPLE, scale_factor=1.12), 0.65),
        ])

    def b37(self):
        login = card("login", PURPLE, 16)
        message = card("message", YELLOW, 16)
        who = mono("who are you?", RED, 21).move_to(at(2.42, 0.72))
        next_part = Text("Next · Part 7", font=SERIF, font_size=34, color=INK).move_to(at(3.62, -2.42))
        self.seq([
            (lambda: [FadeOut(VGroup(self.recap_frame, *self.recap)), FadeIn(self.db), FadeIn(self.db_routes)], 0.55),
            (lambda: self.travel(login, self._source(), self._port(0) + at(-0.37, 0)), 0.8),
            (lambda: [FadeOut(login), Flash(self._port(0), color=PURPLE, flash_radius=0.28)], 0.45),
            (lambda: self.travel(message, self._source(), self._port(1) + at(-0.47, 0)), 0.8),
            (lambda: [FadeOut(message), FadeIn(who), self.nodes[1][0].animate.set_stroke(RED)], 0.55),
            (lambda: Write(next_part), 1.0),
        ])
