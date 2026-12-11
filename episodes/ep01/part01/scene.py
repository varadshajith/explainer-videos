"""Episode 1, Part 1: follow a Pigeon message from send to delivery."""

import numpy as np
from manim import (
    DOWN, LEFT, RIGHT, UP, Arc, ArcBetweenPoints, Arrow, Circle, Create, Dot, FadeIn, FadeOut, Indicate,
    Line, MoveAlongPath, Rectangle, ReplacementTransform, Rotate, RoundedRectangle,
    Succession, Text, VGroup, VMobject, ValueTracker, always_redraw, linear,
)

from kit.icons import badge, card, cylinder, label, link, mono, phone, server, store_box
from kit.look import BLUE, DIM, GREEN, GREY, INK, ORANGE, PANEL, PURPLE, RED, SERIF, TEAL, YELLOW
from kit.scene import EpisodeScene, Meter

P_YOU = np.array([-5.7, 1.0, 0])
P_RIYA = np.array([-5.7, -1.5, 0])
P_SERVER = np.array([0.5, 0.3, 0])
P_DB = np.array([5.0, 0.3, 0])
P_DNS = np.array([-2.6, 2.4, 0])
P_ZOOM = np.array([-1.85, 0.4, 0])
SEND = np.array([-4.88, 0.94, 0])
INBOX = np.array([-4.88, -1.44, 0])
RECEIVE = np.array([-0.66, 0.2, 0])

DNS_MS, TRIP_MS = 20, 40
WORK_MS = (1, 2, 10, 2)
SERVER_MS = sum(WORK_MS)
OPEN_MS = TRIP_MS + SERVER_MS
SETUP_MS = DNS_MS + 2 * TRIP_MS
FIRST_MS = SETUP_MS + OPEN_MS
DISTANT_TRIP_MS = 250
POLL_SECONDS = 4

# Reserve a readable minimum width for short segments so their labels fit.
TIMELINE = (
    (f"DNS {DNS_MS} ms", TEAL, 1.50),
    (f"TCP {TRIP_MS} ms", BLUE, 1.90),
    (f"TLS {TRIP_MS} ms", PURPLE, 1.90),
    (f"trip {TRIP_MS} ms", YELLOW, 1.90),
    (f"server {SERVER_MS} ms", GREEN, 1.75),
)


class Part(EpisodeScene):
    def packet(self, text, color, start, end, seconds=0.60):
        """Carry one readable card along a link, then clear the link."""
        mob = card(text, color).move_to(start)
        return [
            (lambda: FadeIn(mob, scale=0.8), 0.14),
            (lambda: self.travel(mob, start, end), seconds),
            (lambda: FadeOut(mob, scale=0.8), 0.16),
        ]

    def segment(self, text, color, width, x, y):
        bar = RoundedRectangle(
            width=width - 0.06, height=0.37, corner_radius=0.06,
            stroke_color=color, stroke_width=1.5, fill_color=color, fill_opacity=0.18,
        ).move_to([x + width / 2, y, 0])
        return VGroup(bar, mono(text, color, 15).move_to(bar))

    def track(self, width, y):
        return RoundedRectangle(
            width=width, height=0.40, corner_radius=0.06,
            stroke_color=DIM, stroke_width=1.5, fill_color=PANEL, fill_opacity=1,
        ).move_to([-4.55 + width / 2, y, 0])

    def step_row(self, number, text, color, y, milliseconds):
        name = VGroup(badge(number, color), label(text, INK, 22)).arrange(RIGHT, buff=0.16)
        name.move_to([0.57, y, 0], aligned_edge=LEFT)
        bar = Rectangle(
            width=milliseconds * 0.13, height=0.13, stroke_width=0,
            fill_color=color, fill_opacity=1,
        ).move_to([2.46, y, 0], aligned_edge=LEFT)
        timing = mono(f"{milliseconds} ms", color, 17).move_to([4.13, y, 0])
        return VGroup(name, bar, timing)

    def recap_item(self, number, text, color, x, y):
        item = VGroup(badge(number, color), label(text, INK, 23)).arrange(RIGHT, buff=0.18)
        return item.move_to([x, y, 0], aligned_edge=LEFT)

    def b00(self):
        self.you = phone("you").move_to(P_YOU)
        self.riya = phone("Riya").move_to(P_RIYA)
        self.srv = server().move_to(P_SERVER)
        self.db = cylinder("database", TEAL).move_to(P_DB)
        self.corner = Text("Episode 1 · Part 1", font=SERIF, font_size=21, color=GREY)
        self.corner.move_to([-6.65, 3.32, 0], aligned_edge=LEFT)
        self.sender_hi = card("hi", BLUE, size=13).move_to(self.you[0])
        self.receiver_hi = card("hi", BLUE, size=13).move_to(self.riya[0])
        self.seq([
            (lambda: [FadeIn(self.you), FadeIn(self.riya)], 0.40),
            (lambda: FadeIn(self.sender_hi, shift=UP * 0.12), 0.32),
            *self.packet("hi", BLUE, SEND, INBOX, 0.72),
            (lambda: [FadeIn(self.receiver_hi), Indicate(self.riya[0], color=BLUE)], 0.48),
        ])

    def b01(self):
        dots = VGroup(*[
            Dot([-3.7 + 0.14 * i, 2.58, 0], radius=0.028, color=BLUE) for i in range(52)
        ])
        promise = Text("Pigeon · 10,000 people", font=SERIF, font_size=28, color=INK).move_to(UP * 2.99)
        self.promise = VGroup(dots, promise)
        self.time_frame, self.time_value = self.build_meters([Meter("t", "time", 0, "ms")])
        self.seq([
            (lambda: [FadeIn(dots, lag_ratio=0.04), FadeIn(promise, shift=UP * 0.13)], 0.95),
            (lambda: [FadeIn(self.time_frame), FadeIn(self.time_value)], 0.45),
        ])

    def b02(self):
        title = Text("What happens when you hit send", font=SERIF, font_size=49, color=INK)
        subtitle = Text("Episode 1 · Part 1", font=SERIF, font_size=25, color=YELLOW)
        self.title = VGroup(title, subtitle).arrange(DOWN, buff=0.32).move_to(UP * 0.24)
        self.seq([
            (lambda: [FadeOut(self.promise), FadeOut(self.you), FadeOut(self.riya),
                      FadeOut(self.sender_hi), FadeOut(self.receiver_hi)], 0.48),
            (lambda: FadeIn(self.title, shift=UP * 0.16), 0.70),
        ])

    def b03(self):
        picture = Arrow(SEND, RECEIVE, buff=0, color=BLUE, stroke_width=3, tip_length=0.19)
        self.guess = mono("one step?", GREY, 18).move_to([-2.72, 0.02, 0])
        broken = VGroup(
            link(SEND, np.array([-3.05, 0.62, 0]), DIM, dashed=True),
            link(np.array([-2.51, 0.52, 0]), RECEIVE, DIM, dashed=True),
        )
        self.broken = broken
        self.seq([
            (lambda: [FadeOut(self.title), FadeIn(self.corner), FadeIn(self.you), FadeIn(self.srv)], 0.58),
            (lambda: [Create(picture), FadeIn(self.guess)], 0.68),
            (lambda: ReplacementTransform(picture, broken), 0.52),
        ])

    def b04(self):
        self.question = store_box("pigeon.app ?", TEAL).scale(1.25).move_to([-4.82, 2.54, 0])
        self.seq([
            (lambda: [FadeOut(self.broken), FadeOut(self.guess), self.srv.animate.set_opacity(0.24)], 0.5),
            (lambda: FadeIn(self.question, shift=UP * 0.18), 0.48),
        ])

    def b05(self):
        self.dns = store_box("DNS", TEAL).move_to(P_DNS)
        dns_client = np.array([-4.82, 1.70, 0])
        dns_server = P_DNS + LEFT * 0.75 + DOWN * 0.52
        self.dns_edge = link(dns_client, dns_server, TEAL, dashed=True)
        self.seq([
            (lambda: [FadeOut(self.question), FadeIn(self.dns), Create(self.dns_edge)], 0.55),
            *self.packet("pigeon.app?", TEAL, dns_client, dns_server),
            *self.packet("13.234.10.7", TEAL, dns_server, dns_client),
        ])

    def b06(self):
        self.track_bg = self.track(8.95, -2.72)
        self.first_segments = VGroup()
        x = -4.55
        for text, color, width in TIMELINE:
            self.first_segments.add(self.segment(text, color, width, x, -2.72))
            x += width
        self.cached = mono("saved", TEAL, 16).move_to([-5.7, 2.15, 0])
        self.seq([
            (lambda: [FadeIn(self.track_bg), FadeIn(self.cached), self.dns_edge.animate.set_opacity(0.25)], 0.45),
            (lambda: [FadeIn(self.first_segments[0], shift=RIGHT * 0.12), *self.meters_to(t=DNS_MS)], 0.68),
        ])

    def b07(self):
        self.edge = link(SEND, RECEIVE, BLUE)
        lost = Dot(SEND, radius=0.063, color=RED)
        intact = Dot(SEND, radius=0.062, color=BLUE)
        halfway = (SEND + RECEIVE) / 2
        self.seq([
            (lambda: [Create(self.edge), self.srv.animate.set_opacity(1)], 0.65),
            (lambda: [self.travel(intact, SEND, RECEIVE), self.travel(lost, SEND, halfway)], 0.72),
            (lambda: [FadeOut(intact), lost.animate.shift(DOWN * 0.42).set_opacity(0)], 0.42),
        ])
        self.remove(lost)

    def b08(self):
        self.tcp = mono("TCP handshake", BLUE, 18).move_to([-2.73, -0.06, 0])
        self.seq([
            (lambda: FadeIn(self.tcp), 0.29),
            *self.packet("SYN", BLUE, SEND, RECEIVE, 0.55),
            *self.packet("SYN-ACK", BLUE, RECEIVE, SEND, 0.65),
            *self.packet("ACK", BLUE, SEND, RECEIVE, 0.55),
        ])

    def b09(self):
        self.rtt = mono(f"1 round trip = {TRIP_MS} ms", BLUE, 18).move_to([-2.65, 1.51, 0])
        bracket = VGroup(
            link(np.array([-4.50, 1.26, 0]), np.array([-0.82, 1.26, 0]), BLUE, width=1.5),
            *[Line(UP * 0.07, DOWN * 0.07, color=BLUE, stroke_width=1.5).move_to([x, 1.26, 0])
              for x in (-4.50, -0.82)],
        )
        self.rtt_bracket = bracket
        dot = Dot(SEND, color=BLUE, radius=0.068)
        round_trip = Succession(
            MoveAlongPath(dot, Line(SEND, RECEIVE), rate_func=linear),
            MoveAlongPath(dot, Line(RECEIVE, SEND), rate_func=linear),
        )
        self.seq([
            (lambda: [FadeIn(self.rtt), Create(bracket)], 0.48),
            (lambda: round_trip, 1.00),
            (lambda: [FadeOut(dot), FadeIn(self.first_segments[1]), *self.meters_to(t=DNS_MS + TRIP_MS)], 0.61),
        ])

    def b10(self):
        lock_body = RoundedRectangle(
            width=0.30, height=0.23, corner_radius=0.04, stroke_color=PURPLE,
            stroke_width=2, fill_color=PANEL, fill_opacity=1,
        ).move_to([-2.78, 0.59, 0])
        shackle = Arc(radius=0.106, angle=np.pi, stroke_color=PURPLE, stroke_width=2)
        shackle.move_arc_center_to(lock_body.get_top())
        self.lock = VGroup(shackle, lock_body)
        self.tls = mono("TLS · encrypted", PURPLE, 18).move_to(self.tcp)
        self.seq([
            (lambda: [FadeOut(self.tcp), FadeOut(self.rtt), FadeOut(self.rtt_bracket), FadeIn(self.tls)], 0.43),
            *self.packet("TLS hello", PURPLE, SEND, RECEIVE),
            *self.packet("TLS reply", PURPLE, RECEIVE, SEND),
            (lambda: [Create(self.lock), FadeIn(self.first_segments[2]), *self.meters_to(t=SETUP_MS)], 0.54),
        ])

    def b11(self):
        self.setup_total = mono(f"{SETUP_MS} ms · 0 messages sent", INK, 24).move_to([-1.9, -2.08, 0])
        self.seq([
            (lambda: [FadeIn(self.sender_hi), FadeIn(self.setup_total, shift=UP * 0.10)], 0.48),
            (lambda: Indicate(self.track_bg, color=YELLOW, scale_factor=1.02), 0.68),
        ])

    def b12(self):
        stage = (self.you, self.srv, self.dns, self.cached, self.dns_edge, self.edge, self.lock, self.tls, self.sender_hi)
        self.prompt = Text("?", font=SERIF, font_size=80, color=YELLOW).move_to([-1.75, 0.64, 0])
        self.seq([
            (lambda: [mob.animate.set_opacity(0.17) for mob in stage], 0.47),
            (lambda: FadeIn(self.prompt, scale=0.7), 0.62),
        ])

    def b13(self):
        offset = UP * 0.071
        self.pipe = VGroup(link(SEND + offset, RECEIVE + offset, BLUE),
                           link(SEND - offset, RECEIVE - offset, BLUE))
        self.seq([
            (lambda: [FadeOut(mob) for mob in (self.prompt, self.setup_total, self.dns, self.cached,
                                              self.dns_edge, self.edge, self.lock, self.tls, self.sender_hi)]
                     + [self.you.animate.set_opacity(1), self.srv.animate.set_opacity(1)], 0.48),
            (lambda: Create(self.pipe), 0.44),
            *self.packet("hi", BLUE, SEND, RECEIVE, 0.46),
            *self.packet("lol", BLUE, SEND, RECEIVE, 0.46),
            *self.packet("ok", BLUE, SEND, RECEIVE, 0.46),
        ])

    def b14(self):
        start = card("hi", BLUE).move_to([-2.00, 0.60, 0])
        self.request = RoundedRectangle(
            width=6.28, height=2.56, corner_radius=0.15,
            stroke_color=BLUE, stroke_width=2, fill_color=PANEL, fill_opacity=1,
        ).move_to([-1.72, 0.42, 0])
        self.request_rows = VGroup()
        for i, (name, value) in enumerate((
            ("method", "POST"), ("path", "/messages"),
            ("headers", "Authorization: Bearer eyJhbGci..."),
            ("body", '{"to": "riya", "text": "hi"}'),
        )):
            y = 1.25 - i * 0.54
            key = mono(name, GREY, 18).move_to([-4.53, y, 0], aligned_edge=LEFT)
            code = mono(value, INK, 17).move_to([-3.20, y, 0], aligned_edge=LEFT)
            self.request_rows.add(VGroup(key, code))
        self.seq([
            (lambda: [FadeOut(self.pipe), FadeOut(self.srv), FadeIn(start)], 0.36),
            (lambda: ReplacementTransform(start, self.request), 0.53),
            *[(lambda row=row: FadeIn(row, shift=RIGHT * 0.10), 0.33) for row in self.request_rows],
        ])

    def b15(self):
        self.post_note = mono("send data", YELLOW, 14).move_to([-0.1, 1.25, 0])
        self.path_note = mono("destination", YELLOW, 14).move_to([-0.1, 0.71, 0])
        self.seq([
            (lambda: [self.request_rows[0][1].animate.set_color(YELLOW), FadeIn(self.post_note)], 0.64),
            (lambda: [self.request_rows[1][1].animate.set_color(YELLOW), FadeIn(self.path_note)], 0.64),
        ])

    def b16(self):
        ring = Circle(radius=0.086, color=PURPLE, stroke_width=2)
        stem = Line(RIGHT * 0.08, RIGHT * 0.30, color=PURPLE, stroke_width=2)
        tooth = Line(RIGHT * 0.25, RIGHT * 0.25 + DOWN * 0.08, color=PURPLE, stroke_width=2)
        self.key = VGroup(ring, stem, tooth).move_to([0.91, 0.17, 0])
        self.seq([
            (lambda: [FadeOut(self.post_note), FadeOut(self.path_note),
                      self.request_rows[2][1].animate.set_color(PURPLE), Create(self.key)], 0.62),
            (lambda: Indicate(self.key, color=PURPLE), 0.63),
        ])

    def b17(self):
        msg = card("hi", BLUE).move_to(self.request)
        self.seq([
            (lambda: self.request_rows[3][1].animate.set_color(BLUE), 0.58),
            (lambda: [*(FadeOut(row) for row in self.request_rows), FadeOut(self.key),
                      ReplacementTransform(self.request, msg), FadeIn(self.srv), FadeIn(self.pipe)], 0.58),
            (lambda: self.travel(msg, msg.get_center(), RECEIVE), 0.64),
            (lambda: [FadeOut(msg), Indicate(self.srv[0], color=BLUE, scale_factor=1.04)], 0.34),
        ])

    def b18(self):
        self.rows = [
            self.step_row(i + 1, text, color, 1.4 - 0.64 * i, WORK_MS[i])
            for i, (text, color) in enumerate((
                ("read", BLUE), ("check token", PURPLE), ("save", ORANGE), ("reply", GREEN),
            ))
        ]
        self.slots = VGroup(*[
            RoundedRectangle(
                width=4.14, height=0.47, corner_radius=0.06, stroke_color=DIM,
                stroke_width=1.25, fill_color=PANEL, fill_opacity=1,
            ).move_to([2.45, 1.4 - 0.64 * i, 0]) for i in range(4)
        ])
        self.seq([
            (lambda: [FadeOut(self.pipe), self.you.animate.set_opacity(0.35),
                      self.srv.animate.move_to(P_ZOOM).scale(1.63), FadeIn(self.slots)], 0.67),
            (lambda: FadeIn(self.rows[0], shift=RIGHT * 0.15), 0.49),
        ])

    def b19(self):
        key = self.key.copy().move_to([-3.15, -0.71, 0])
        self.seq([
            (lambda: FadeIn(key), 0.3),
            (lambda: self.travel(key, key.get_center(), np.array([-1.85, -0.72, 0])), 0.56),
            (lambda: [key.animate.set_color(GREEN), FadeIn(self.rows[1], shift=RIGHT * 0.15)], 0.49),
            (lambda: FadeOut(key), 0.24),
        ])

    def b20(self):
        disk = Circle(radius=0.17, color=ORANGE, stroke_width=2)
        marker = Dot(UP * 0.10, radius=0.034, color=ORANGE)
        spindle = VGroup(disk, marker).move_to([5.9, -0.84, 0])
        self.seq([
            (lambda: [FadeIn(self.db), FadeIn(spindle), FadeIn(self.rows[2], shift=RIGHT * 0.15)], 0.53),
            *self.packet("hi", BLUE, np.array([-0.46, 1.98, 0]), np.array([5.0, 1.25, 0])),
            (lambda: [Rotate(spindle, 2 * np.pi), Indicate(self.db[5], color=ORANGE, scale_factor=1.05)], 0.82),
            (lambda: FadeOut(spindle), 0.26),
        ])

    def b21(self):
        self.ok_inside = card("200 OK", GREEN).move_to([-1.84, -0.72, 0])
        self.seq([
            (lambda: FadeIn(self.rows[3], shift=RIGHT * 0.15), 0.55),
            (lambda: FadeIn(self.ok_inside, scale=0.7), 0.51),
            (lambda: Indicate(self.rows[2][1], color=ORANGE, scale_factor=1.05), 0.52),
        ])

    def b22(self):
        self.db_edge = link(self.srv[0].get_right(), self.db[1].get_left(), TEAL)
        # The rack is still zoomed in when this beat starts. Rebuild its link
        # after it returns to the fixed stage position.
        self.open_track = self.track(8.95, -2.72)
        open_trip = self.segment(*TIMELINE[3], -4.55, -2.72)
        open_work = self.segment(*TIMELINE[4], -2.65, -2.72)
        self.open_segments = VGroup(open_trip, open_work)
        self.open_total = mono(f"open connection  ·  {OPEN_MS} ms", INK, 21).move_to([-2.1, -2.22, 0])
        self.seq([
            (lambda: [FadeOut(self.slots), *(FadeOut(row) for row in self.rows), FadeOut(self.ok_inside),
                      FadeOut(self.track_bg), *(FadeOut(seg) for seg in self.first_segments[:3]),
                      self.srv.animate.scale(1 / 1.63).move_to(P_SERVER),
                      self.you.animate.set_opacity(1), FadeIn(self.pipe)], 0.64),
            (lambda: Create(self.db_edge.put_start_and_end_on(
                self.srv[0].get_right(), self.db[1].get_left())), 0.35),
            *self.packet("200 OK", GREEN, RECEIVE, SEND, 0.76),
            (lambda: [FadeIn(self.open_track), FadeIn(open_work), FadeIn(open_trip),
                      FadeIn(self.open_total), *self.meters_to(t=OPEN_MS)], 0.64),
        ])

    def b23(self):
        self.first_total = mono(f"first message  ·  {FIRST_MS} ms", INK, 21).move_to([-2.10, -1.50, 0])
        self.first_header_track = self.track(8.95, -1.91)
        self.first_segments.set_y(-1.91)
        self.seq([
            (lambda: [FadeOut(self.open_total), FadeIn(self.first_header_track), FadeIn(self.first_total)], 0.42),
            (lambda: [FadeIn(seg, shift=RIGHT * 0.12) for seg in self.first_segments], 0.72),
            (lambda: [self.open_track.animate.set_stroke(BLUE),
                      FadeIn(self.open_total.move_to([-2.10, -2.30, 0]))], 0.48),
        ])

    def b24(self):
        network_ms = FIRST_MS - SERVER_MS
        self.network = mono(f"network: {network_ms} of {FIRST_MS} ms", YELLOW, 21).move_to([3.53, -0.97, 0])
        self.seq([
            (lambda: [self.first_segments[4].animate.set_opacity(0.35),
                      self.open_segments[1].animate.set_opacity(0.35)], 0.46),
            (lambda: [Indicate(seg, color=YELLOW, scale_factor=1.025)
                      for seg in [*self.first_segments[:4], self.open_segments[0]]], 0.68),
            (lambda: FadeIn(self.network, shift=UP * 0.14), 0.48),
        ])

    def b25(self):
        tunnel_outer = Arc(radius=0.99, start_angle=0, angle=np.pi, color=DIM, stroke_width=9)
        tunnel_inner = Arc(radius=0.80, start_angle=0, angle=np.pi, color=PANEL, stroke_width=14)
        floor = Line(LEFT * 0.99, RIGHT * 0.99, color=DIM, stroke_width=4)
        self.tunnel = VGroup(tunnel_outer, tunnel_inner, floor).shift([-5.7, 0.17, 0])
        lost_at = (SEND + RECEIVE) / 2
        ack = card("200 OK", GREEN).move_to(RECEIVE)
        self.lost_mark = mono("reply lost", RED, 18).move_to(lost_at + DOWN * 0.44)
        self.saved_message = card("hi", TEAL, size=14).move_to([5.0, -1.02, 0])
        self.seq([
            (lambda: [FadeOut(self.first_header_track), FadeOut(self.open_track), FadeOut(self.first_total),
                      FadeOut(self.open_total), FadeOut(self.network), FadeOut(self.time_frame),
                      FadeOut(self.time_value), *(FadeOut(seg) for seg in self.first_segments),
                      *(FadeOut(seg) for seg in self.open_segments)], 0.52),
            (lambda: [Create(self.tunnel), FadeIn(self.saved_message), self.you.animate.shift(DOWN * 0.18)], 0.60),
            (lambda: FadeIn(ack), 0.15),
            (lambda: self.travel(ack, RECEIVE, lost_at), 0.72),
            (lambda: [FadeOut(ack), FadeIn(self.lost_mark)], 0.4),
        ])

    def b26(self):
        spinner = Arc(radius=0.14, angle=1.45 * np.pi, color=YELLOW, stroke_width=3).move_to(self.you[0])
        self.retry = mono("retry", YELLOW, 19).move_to([-2.82, 0.96, 0])
        self.seq([
            (lambda: [FadeOut(self.lost_mark), FadeIn(spinner)], 0.42),
            (lambda: Rotate(spinner, -2.0 * np.pi), 0.77),
            (lambda: [FadeOut(spinner), FadeIn(self.retry)], 0.36),
            *self.packet("hi", BLUE, SEND, RECEIVE),
        ])

    def b27(self):
        self.duplicate = card("hi", RED, size=14).move_to([5.0, -1.42, 0])
        self.riya_first = card("hi", BLUE, size=14).move_to(self.riya[0].get_center() + UP * 0.20)
        self.riya_duplicate = card("hi", BLUE, size=14).move_to(self.riya[0].get_center() + DOWN * 0.20)
        self.seq([
            (lambda: FadeOut(self.retry), 0.24),
            *self.packet("hi", BLUE, self.srv[0].get_right(), self.db[1].get_left()),
            (lambda: [FadeIn(self.duplicate), FadeIn(self.riya), FadeIn(self.riya_first)], 0.54),
            (lambda: [FadeIn(self.riya_duplicate, shift=DOWN * 0.11),
                      Indicate(self.duplicate, color=RED, scale_factor=1.06)], 0.59),
            (lambda: self.riya_duplicate[0].animate.set_fill(RED), 0.42),
        ])

    def b28(self):
        seen = VGroup(mono("seen IDs", GREY, 15), card("7f3a", YELLOW, size=14)).arrange(DOWN, buff=0.11)
        self.seen = seen.move_to([2.09, 1.35, 0])
        saved_with_id = card("hi · 7f3a", TEAL, size=14).move_to(self.saved_message)
        self.seq([
            (lambda: [FadeOut(self.duplicate), FadeOut(self.riya_duplicate), FadeOut(self.tunnel),
                      self.you.animate.move_to(P_YOU), FadeIn(self.seen),
                      ReplacementTransform(self.saved_message, saved_with_id)], 0.58),
            *self.packet("hi · id 7f3a", BLUE, SEND, RECEIVE, 0.72),
            (lambda: Indicate(self.seen[1], color=GREEN, scale_factor=1.07), 0.48),
            *self.packet("200 OK", GREEN, RECEIVE, SEND, 0.65),
        ])
        self.saved_message = saved_with_id

    def b29(self):
        self.id_key = VGroup(
            mono("idempotency key", YELLOW, 23), mono("twice = once", INK, 20),
        ).arrange(DOWN, buff=0.16).move_to([-2.06, -1.45, 0])
        self.seq([
            (lambda: [FadeIn(self.id_key, shift=UP * 0.13),
                      Indicate(self.saved_message, color=TEAL, scale_factor=1.07)], 0.58),
            (lambda: Indicate(self.id_key[1], color=GREEN, scale_factor=1.04), 0.61),
        ])

    def b30(self):
        self.cousin = phone("cousin", scale=0.69).move_to([-5.66, 2.54, 0])
        self.cities = VGroup(
            mono("California", PURPLE, 19).move_to([-4.13, 2.77, 0]),
            mono("Mumbai", PURPLE, 19).move_to([0.52, 1.36, 0]),
        )
        self.seq([
            (lambda: [FadeOut(self.id_key), FadeOut(self.seen), FadeOut(self.riya_first),
                      FadeOut(self.saved_message), self.you.animate.set_opacity(0.22),
                      self.riya.animate.set_opacity(0.22), self.pipe.animate.set_opacity(0.2),
                      self.db.animate.set_opacity(0.25), self.db_edge.animate.set_opacity(0.2)], 0.47),
            (lambda: [FadeIn(self.cousin, shift=RIGHT * 0.15), FadeIn(self.cities)], 0.61),
        ])

    def b31(self):
        a = np.array([-5.25, 2.47, 0])
        b = np.array([-0.42, 0.62, 0])
        self.long_path = ArcBetweenPoints(a, b, angle=0.69, color=PURPLE, stroke_width=2.5)
        self.distance = mono(f"{DISTANT_TRIP_MS} ms per round trip", PURPLE, 20).move_to([-2.55, 2.27, 0])
        dot = Dot(a, color=PURPLE, radius=0.072)
        self.seq([
            (lambda: [Create(self.long_path), FadeIn(self.distance)], 0.68),
            (lambda: MoveAlongPath(dot, self.long_path, rate_func=linear), 1.55),
            (lambda: FadeOut(dot), 0.25),
        ])

    def b32(self):
        total_ms = 3 * DISTANT_TRIP_MS + DNS_MS + SERVER_MS
        self.remote_track = self.track(8.95, -2.72)
        self.remote_segments = VGroup(
            self.segment(f"DNS {DNS_MS}", TEAL, 1.18, -4.55, -2.72),
            self.segment(f"TCP {DISTANT_TRIP_MS}", BLUE, 2.07, -3.37, -2.72),
            self.segment(f"TLS {DISTANT_TRIP_MS}", PURPLE, 2.07, -1.30, -2.72),
            self.segment(f"trip {DISTANT_TRIP_MS}", YELLOW, 2.07, 0.77, -2.72),
            self.segment(f"server {SERVER_MS}", GREEN, 1.56, 2.84, -2.72),
        )
        self.remote_time = ValueTracker(0)
        clock_outline = RoundedRectangle(
            width=2.3, height=0.72, corner_radius=0.1, stroke_color=DIM,
            stroke_width=2, fill_color=PANEL, fill_opacity=1,
        ).move_to([5.75, 3.3, 0])
        clock_label = label("time", GREY, 14).move_to([5.75, 3.51, 0])
        reading = always_redraw(lambda: mono(
            f"{self.remote_time.get_value() / 1000:.1f} s", ORANGE, 24,
        ).move_to([5.75, 3.19, 0]))
        self.remote_clock = VGroup(clock_outline, clock_label, reading)
        bigger = mono("bigger server?", GREY, 18).move_to([2.72, 0.56, 0])
        self.seq([
            (lambda: [FadeIn(self.remote_track), FadeIn(self.remote_clock)], 0.42),
            (lambda: [FadeIn(self.remote_segments, lag_ratio=0.25),
                      self.remote_time.animate.set_value(total_ms)], 1.28),
            (lambda: [FadeIn(bigger), Indicate(self.srv[0], color=DIM, scale_factor=1.18)], 0.65),
            (lambda: [FadeOut(bigger), Indicate(self.remote_segments[-1], color=GREEN, scale_factor=1.05)], 0.52),
        ])

    def b33(self):
        near = server("", color=PURPLE).scale(0.73).move_to([-4.05, 0.51, 0]).set_opacity(0.55)
        teaser = Text("? · later", font=SERIF, font_size=25, color=PURPLE).move_to([-4.04, -0.18, 0])
        self.seq([
            (lambda: [FadeIn(near), FadeIn(teaser), self.long_path.animate.set_opacity(0.32)], 0.62),
            (lambda: Indicate(near[0], color=PURPLE, scale_factor=1.08), 0.66),
            (lambda: [FadeOut(near), FadeOut(teaser)], 0.58),
        ])

    def b34(self):
        self.poll_edge = link(INBOX, RECEIVE, YELLOW)
        self.seq([
            (lambda: [FadeOut(self.cousin), FadeOut(self.cities), FadeOut(self.long_path),
                      FadeOut(self.distance), FadeOut(self.remote_track), FadeOut(self.remote_segments),
                      FadeOut(self.remote_clock)], 0.56),
            (lambda: [mob.animate.set_opacity(1) for mob in
                      (self.you, self.riya, self.db, self.db_edge, self.pipe)] + [Create(self.poll_edge)], 0.63),
            (lambda: Indicate(self.riya[0], color=YELLOW, scale_factor=1.08), 0.62),
        ])

    def b35(self):
        clock_face = Circle(radius=0.23, color=YELLOW, stroke_width=2)
        self.poll_hand = Line(np.zeros(3), UP * 0.163, stroke_color=YELLOW, stroke_width=2)
        self.poll_clock = VGroup(clock_face, self.poll_hand).move_to([-4.48, -2.10, 0])
        self.poll_label = mono(f"polling · every {POLL_SECONDS} s", YELLOW, 21).move_to([-2.3, -2.10, 0])
        self.seq([
            (lambda: [FadeIn(self.poll_clock), FadeIn(self.poll_label)], 0.41),
            (lambda: Rotate(self.poll_hand, -2 * np.pi, about_point=clock_face.get_center()), 0.58),
            *self.packet("anything new?", YELLOW, INBOX, RECEIVE, 0.58),
            *self.packet("nothing", DIM, RECEIVE, INBOX, 0.48),
            (lambda: Rotate(self.poll_hand, -2 * np.pi, about_point=clock_face.get_center()), 0.60),
            *self.packet("anything new?", YELLOW, INBOX, RECEIVE, 0.58),
        ])

    def b36(self):
        self.poll_checks = VGroup(mono("token check", PURPLE, 17), mono("database read", TEAL, 17))
        self.poll_checks[0].move_to([0.59, 1.42, 0])
        self.poll_checks[1].move_to([5.02, 1.40, 0])
        self.seq([
            (lambda: [FadeIn(self.poll_checks[0]), Indicate(self.srv[0], color=PURPLE, scale_factor=1.04)], 0.48),
            (lambda: [FadeIn(self.poll_checks[1]), Indicate(self.db[5], color=TEAL, scale_factor=1.05)], 0.48),
            *self.packet("nothing", DIM, RECEIVE, INBOX, 0.58),
        ])

    def b37(self):
        wait = ValueTracker(0)
        reading = always_redraw(lambda: mono(
            f"{wait.get_value():.1f} s", ORANGE, 18,
        ).move_to([-5.68, -2.79, 0]))
        self.average = mono(f"avg {POLL_SECONDS // 2} s", GREY, 18).move_to([-4.30, -2.79, 0])
        self.inbox_hi = card("hi", BLUE, size=13).move_to(self.riya[0])
        self.recent_hi = card("hi", TEAL, size=14).move_to([5.0, -1.02, 0])
        self.seq([
            (lambda: [FadeIn(reading), FadeOut(self.poll_checks[0]), FadeOut(self.poll_checks[1])], 0.34),
            *self.packet("hi", BLUE, self.srv[0].get_right(), self.db[1].get_left(), 0.58),
            (lambda: FadeIn(self.recent_hi), 0.25),
            (lambda: [wait.animate.set_value(POLL_SECONDS), Rotate(
                self.poll_hand, -2 * np.pi, about_point=self.poll_clock[0].get_center())], 1.18),
            *self.packet("anything new?", YELLOW, INBOX, RECEIVE, 0.48),
            *self.packet("hi", BLUE, RECEIVE, INBOX, 0.48),
            (lambda: [FadeIn(self.inbox_hi), FadeIn(self.average)], 0.46),
        ])
        self.poll_wait = reading

    def b38(self):
        replies = VGroup(*[
            card("nothing", DIM, size=14).move_to([2.26 + 0.16 * i, -0.55 - 0.38 * i, 0])
            for i in range(5)
        ])
        waste = mono("empty replies", GREY, 18).move_to([2.64, -2.48, 0])
        self.poll_waste = VGroup(replies, waste)
        self.seq([
            (lambda: FadeIn(replies, lag_ratio=0.24, shift=DOWN * 0.13), 0.94),
            (lambda: FadeIn(waste), 0.46),
        ])

    def b39(self):
        self.poll_frames, self.poll_values = self.build_meters([
            Meter("users", "users", 10),
            Meter("rps", "requests / s", 10 / POLL_SECONDS),
        ])
        # The kit's integer meter rounds 2.5. Draw this number at its true precision.
        rps_position = self.poll_values[1].get_center()
        self.poll_values.remove(self.poll_values[1])

        def draw_rate():
            rate = self.meter["rps"].get_value()
            color = GREEN if rate <= 10 / POLL_SECONDS else ORANGE
            return mono(f"{rate:.1f}".removesuffix(".0"), color, 24).move_to(rps_position)

        self.poll_values.add(always_redraw(draw_rate))
        self.seq([
            (lambda: [FadeIn(self.poll_frames), FadeIn(self.poll_values)], 0.60),
            (lambda: Indicate(self.poll_frames[1], color=GREEN, scale_factor=1.04), 0.64),
        ])

    def b40(self):
        self.recap = [
            self.recap_item(1, "DNS: name → address", TEAL, -4.68, -1.80),
            self.recap_item(2, "keep connections open", BLUE, 0.75, -1.80),
            self.recap_item(3, "network: most of the wait", YELLOW, -4.68, -2.54),
            self.recap_item(4, "IDs make retries safe", GREEN, 0.75, -2.54),
        ]
        self.seq([
            (lambda: [FadeOut(mob) for mob in (self.poll_clock, self.poll_label, self.poll_wait,
                                              self.average, self.poll_waste, self.recent_hi)], 0.47),
            (lambda: [FadeIn(item, shift=UP * 0.12) for item in self.recap[:2]], 0.68),
        ])

    def b41(self):
        self.seq([
            (lambda: FadeIn(self.recap[2], shift=UP * 0.12), 0.55),
            (lambda: FadeIn(self.recap[3], shift=UP * 0.12), 0.55),
        ])

    def b42(self):
        # Pack the crowd's dots into one vector object for the frame checks.
        dot = Dot(radius=0.015)
        positions = [
            [-5.68 + (col - 24.5) * 0.044 + (row % 2) * 0.016, 0.15 + (row - 19.5) * 0.048, 0]
            for row in range(40) for col in range(50)
        ]
        self.crowd = VMobject(stroke_width=0, fill_color=BLUE, fill_opacity=0.75)
        self.crowd.set_points(np.concatenate([dot.points + point for point in positions]))
        self.seq([
            (lambda: [FadeOut(item) for item in self.recap] + [FadeOut(self.pipe), FadeOut(self.poll_edge)], 0.45),
            (lambda: [FadeOut(self.you), FadeOut(self.riya), FadeOut(self.inbox_hi), FadeIn(self.crowd)], 0.64),
            (lambda: self.meters_to(users=len(positions), rps=len(positions) / POLL_SECONDS), 1.18),
        ])

    def b43(self):
        cpu = ValueTracker(0.18)
        bar = self.add_cpu_bar(self.srv[0], cpu)
        title = Text("Next · Part 2", font=SERIF, font_size=33, color=YELLOW)
        topic = Text("Why the wait explodes near 100%", font=SERIF, font_size=40, color=INK)
        next_part = VGroup(title, topic).arrange(DOWN, buff=0.28).move_to(UP * 0.17)
        self.seq([
            (lambda: [cpu.animate.set_value(1), self.srv[1].animate.set_color(RED)], 1.02),
            (lambda: [FadeOut(mob) for mob in (bar, self.crowd, self.srv, self.db, self.db_edge,
                                              self.poll_frames, self.poll_values, self.corner)], 0.55),
            (lambda: FadeIn(next_part, shift=UP * 0.16), 0.64),
        ])
