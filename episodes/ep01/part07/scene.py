"""Episode 1, Part 7: follow a login through three servers."""

import numpy as np
from manim import (
    DOWN, LEFT, RIGHT, UP, Arc, ArcBetweenPoints, Arrow, Circle, Create, Dot,
    FadeIn, FadeOut, Flash, Indicate, Line, MoveAlongPath, Polygon, Rectangle, Restore, Rotate,
    RoundedRectangle, Text, Transform, VGroup, ValueTracker,
)

from kit.icons import (
    badge, card, cross, crowd, cylinder, label, link, load_balancer, mono, phone,
    server, store_box, text,
)
from kit.look import BLUE, DIM, GREEN, GREY, INK, MONO, ORANGE, PANEL, PURPLE, RED, SERIF, TEAL, YELLOW
from kit.scene import EpisodeScene

P_YOU = np.array([-5.7, 0.8, 0])
P_LB = np.array([-2.8, 0, 0])
P_SRV = tuple(np.array([0.2, y, 0]) for y in (1.8, 0, -1.8))
P_DB = np.array([5.0, 0, 0])
P_STORE = np.array([2.8, -2.0, 0])
P_TOKEN = np.array([2.5, 0.25, 0])

SESSION = "9f2c41e7"
SESSION_ROW = f"{SESSION} → varad"
NOTE = '{"user": "varad", "exp": "10:15"}'
NOTE_SIZE = 20
USERS, RPS = 2_000, 500
ACCESS_MINUTES, REFRESH_DAYS = 15, 30
REFRESH_INTERVAL = ACCESS_MINUTES * 60
REFRESH_RPS = round(USERS / REFRESH_INTERVAL)


class Part(EpisodeScene):
    def packet(self, mob, *points, seconds=0.55):
        """Send one card along a route and clear it before the next card."""
        mob.move_to(points[0])
        return [
            (lambda: FadeIn(mob, scale=0.8), 0.16),
            *((lambda a=a, b=b: self.travel(mob, a, b), seconds)
              for a, b in zip(points, points[1:])),
            (lambda: FadeOut(mob, scale=0.75), 0.19),
        ]

    def request(self, verb, index, header=None, color=YELLOW):
        mob = card(verb, color, 16)
        if header is not None:
            mob = VGroup(mob, card(header, PURPLE, 13)).arrange(DOWN, buff=0.045)
        dest = self.servers[index][0].get_left() + LEFT * (mob.width / 2 + 0.05)
        return self.packet(mob, self.you[0].get_right() + RIGHT * (mob.width / 2 + 0.06),
                           P_LB + UP * 0.27, dest)

    def session_table(self, index, value):
        rack = self.servers[index][0][1]
        frame = Rectangle(width=rack.width - 0.10, height=rack.height - 0.035,
                          stroke_width=1.3, stroke_color=PURPLE,
                          fill_color=PANEL, fill_opacity=1).move_to(rack)
        return VGroup(frame, mono(value, PURPLE, 11).move_to(frame))

    def hood(self, center):
        hood = Polygon(UP * 0.62, LEFT * 0.59 + DOWN * 0.38, RIGHT * 0.59 + DOWN * 0.38,
                       stroke_color=RED, stroke_width=2.5, fill_color=PANEL, fill_opacity=1)
        face = Circle(radius=0.21, stroke_color=GREY, stroke_width=2).shift(UP * 0.02)
        eyes = VGroup(Dot(LEFT * 0.08 + UP * 0.05, radius=0.027, color=RED),
                      Dot(RIGHT * 0.08 + UP * 0.05, radius=0.027, color=RED))
        return VGroup(hood, face, eyes).move_to(center)

    def key(self, center):
        ring = Circle(radius=0.16, stroke_color=YELLOW, stroke_width=3)
        stem = Line(RIGHT * 0.16, RIGHT * 0.64)
        teeth = VGroup(*[Line(RIGHT * x, RIGHT * x + DOWN * 0.15) for x in (0.49, 0.64)])
        return VGroup(ring, stem.set_stroke(YELLOW, 3), teeth.set_stroke(YELLOW, 3)).move_to(center)

    def clock(self, center, color=YELLOW):
        rim = Circle(radius=0.31, stroke_color=color, stroke_width=2.5).move_to(center)
        hand = Line(rim.get_center(), rim.get_top() + DOWN * 0.06, color=color, stroke_width=3)
        return rim, hand

    def recap(self, number, words, color, y):
        caption = label(words, INK, 25)
        if caption.width > 5.6:
            caption.scale_to_fit_width(5.6)
        item = VGroup(badge(number, color), caption).arrange(RIGHT, buff=0.18)
        return item.move_to([0.05, y, 0], aligned_edge=LEFT)

    def lookup_meter(self, start):
        """A live lookup count and proportional bar on a fixed 0–500 scale."""
        center = np.array([5.17, 2.96, 0])
        frame = RoundedRectangle(width=2.65, height=0.93, corner_radius=0.09,
                                 stroke_color=DIM, stroke_width=2, fill_color=PANEL,
                                 fill_opacity=1).move_to(center)
        title = mono("store lookups / s", GREY, 14).move_to(center + UP * 0.24)
        number = text(str(start), INK, 22, MONO).move_to(center)
        track = Line(center + [-1.03, -0.28, 0], center + [1.03, -0.28, 0],
                     stroke_color=DIM, stroke_width=3)
        fill = track.copy().set_stroke(PURPLE, 4)
        meter = VGroup(frame, title, number, track, fill)
        self.lookups = ValueTracker(start)
        self.meter_alpha = ValueTracker(0)
        last = start

        def update(m, dt):
            nonlocal last
            count = round(self.lookups.get_value())
            alpha = self.meter_alpha.get_value()
            if last != count:
                number.become(text(str(count), INK, 22, MONO).move_to(center))
                last = count
            fill.put_start_and_end_on(track.get_start(), track.point_from_proportion(
                max(0.001, count / RPS)))
            m.set_opacity(alpha)
            fill.set_stroke(opacity=alpha if count else 0)

        self.store_meter = meter.add_updater(update, call_updater=True)
        self.add(self.store_meter)

    def hide_lookup_meter(self):
        self.store_meter.clear_updaters()
        self.remove(self.store_meter)

    def b00(self):
        self.sub_holder.set_z_index(10)
        self.you = phone("you").move_to(P_YOU)
        self.lb = load_balancer().move_to(P_LB)
        self.servers = VGroup(*[server(f"server {i + 1}").move_to(p)
                                for i, p in enumerate(P_SRV)])
        self.db = cylinder("database", TEAL).move_to(P_DB)
        self.inbound = link(self.you[0].get_right(), self.lb[0].get_left())
        self.routes = VGroup(*[link(self.lb[0].get_right(), s[0].get_left())
                               for s in self.servers])
        self.stage = VGroup(self.inbound, self.routes, self.you, self.lb, self.servers, self.db)
        self.seq([
            (lambda: FadeIn(self.stage, lag_ratio=0.08), 0.85),
            *self.request("login", 0, color=PURPLE),
            (lambda: Flash(self.servers[0][0].get_left(), color=PURPLE, flash_radius=0.28), 0.28),
            *self.request("GET /chats", 1),
        ])

    def b01(self):
        self.denied = card("401: who are you?", RED, 21).move_to([2.9, 0.72, 0])
        self.seq([
            (lambda: Indicate(self.servers[1][0], color=RED, scale_factor=1.04), 0.45),
            *self.packet(card("401", RED, 16), [-1.05, 0.18, 0], [-2.8, 0.28, 0],
                         [-4.72, 0.88, 0], seconds=0.31),
            (lambda: FadeIn(self.denied, shift=RIGHT * 0.35), 0.55),
            (lambda: Indicate(self.denied, color=RED, scale_factor=1.08), 0.6),
        ])

    def b02(self):
        title = Text("Who are you?", font=SERIF, font_size=58, color=INK)
        subtitle = Text("Logins across servers", font=SERIF, font_size=34, color=YELLOW)
        self.title = VGroup(title, subtitle).arrange(DOWN, buff=0.27).move_to(UP * 0.27)
        self.corner = Text("Episode 1 · Part 7", font=SERIF, font_size=21, color=GREY)
        self.corner.move_to([-6.65, 3.32, 0], aligned_edge=LEFT)
        self.pin(self.corner)
        self.seq([
            (lambda: [FadeOut(self.stage), FadeOut(self.denied)], 0.45),
            (lambda: FadeIn(self.title, shift=UP * 0.16), 1.1),
            (lambda: FadeIn(self.corner, shift=RIGHT * 0.14), 0.45),
        ])

    def b03(self):
        self.seq([
            (lambda: FadeOut(self.title), 0.32),
            (lambda: FadeIn(self.stage), 0.5),
            *self.request("POST /login", 0, "varad / ••••••"),
        ])

    def b04(self):
        spin = Arc(radius=0.25, angle=4.4, stroke_color=YELLOW, stroke_width=3)
        spin.move_to([1.45, 1.74, 0])
        timing = mono("100 ms", YELLOW, 18).next_to(spin, RIGHT, buff=0.15)
        self.password_check = VGroup(spin, timing)
        self.seq([
            (lambda: [FadeOut(self.servers[2]), FadeOut(self.routes[2])], 0.32),
            (lambda: self.zoom_to([0.45, 0.82, 0], width=11.1), 0.75),
            (lambda: [Create(spin), FadeIn(timing)], 0.36),
            (lambda: Rotate(spin, -2 * np.pi, about_point=spin.get_arc_center()), 1.4),
        ])

    def b05(self):
        thief = self.hood([3.4, 1.4, 0])
        guesses = ValueTracker(0)
        count = text("guesses: 0", ORANGE, 18, MONO).next_to(thief, DOWN, buff=0.2)
        last = 0

        def update(m, dt):
            nonlocal last
            value = int(guesses.get_value())
            if last != value:
                m.become(text(f"guesses: {value}", ORANGE, 18, MONO).next_to(thief, DOWN, buff=0.2))
                last = value

        count.add_updater(update)
        self.seq([
            (lambda: [FadeOut(self.password_check), FadeIn(thief), FadeIn(count)], 0.55),
            (lambda: guesses.animate.set_value(4), 2.8),
            (lambda: [FadeOut(thief), FadeOut(count)], 0.45),
        ])

    def b06(self):
        self.row = self.session_table(0, SESSION_ROW)
        self.seq([
            (lambda: FadeIn(self.row, scale=0.7), 0.52),
            (lambda: Indicate(self.row, color=PURPLE, scale_factor=1.06), 0.9),
        ])

    def b07(self):
        self.phone_id = card(SESSION, PURPLE, 11).move_to(self.you[0])
        self.seq([
            (lambda: self.zoom_reset(), 0.72),
            (lambda: [FadeIn(self.servers[2]), FadeIn(self.routes[2])], 0.32),
            *self.packet(card(SESSION, PURPLE, 15), [-1.15, 1.65, 0], [-5.1, 1.04, 0]),
            (lambda: FadeIn(self.phone_id, scale=0.8), 0.23),
            *self.request("GET /chats", 1, SESSION),
        ])

    def b08(self):
        self.empty = VGroup(*[self.session_table(i, "—") for i in (1, 2)])
        self.state = mono("state", PURPLE, 19).move_to([1.65, 1.67, 0])
        self.seq([
            (lambda: [FadeIn(self.state), FadeIn(self.empty, lag_ratio=0.2)], 0.55),
            (lambda: Indicate(self.row, color=PURPLE, scale_factor=1.08), 0.95),
        ])

    def b09(self):
        self.rope = VGroup(
            ArcBetweenPoints(self.you[0].get_right(), self.lb[0].get_left(), angle=0.48),
            ArcBetweenPoints(self.lb[0].get_right(), self.servers[0][0].get_left(), angle=-0.45),
        ).set_stroke(YELLOW, 4)
        self.sticky = label("sticky sessions", YELLOW, 22).move_to([-3.1, 2.36, 0])
        self.seq([
            (lambda: [FadeOut(self.state), FadeIn(self.sticky), Create(self.rope)], 0.8),
            *self.request("GET /chats", 0, SESSION),
            *self.request("POST /chats", 0, SESSION),
        ])

    def b10(self):
        triangle = Polygon(UP * 0.2, DOWN * 0.19 + LEFT * 0.23, DOWN * 0.19 + RIGHT * 0.23,
                           stroke_color=ORANGE, stroke_width=2, fill_color=PANEL, fill_opacity=1)
        self.warning = VGroup(triangle, mono("!", ORANGE, 16).shift(DOWN * 0.04))
        self.warning.next_to(self.sticky, RIGHT, buff=0.2)
        self.seq([
            (lambda: FadeIn(self.warning, scale=0.6), 0.45),
            (lambda: Indicate(self.warning, color=ORANGE), 0.6),
        ])

    def b11(self):
        load = ValueTracker(0)
        tracks = VGroup(*[Line(s[0].get_corner(DOWN + LEFT) + DOWN * 0.13,
                               s[0].get_corner(DOWN + RIGHT) + DOWN * 0.13,
                               stroke_color=DIM, stroke_width=3) for s in
                          (self.servers[0], self.servers[2])])
        busy = tracks[0].copy().set_stroke(ORANGE, 5)
        idle = Line(tracks[1].get_start(), tracks[1].point_from_proportion(0.06),
                    stroke_color=GREEN, stroke_width=5)
        heavy = VGroup(*[Dot(radius=0.077, color=YELLOW) for _ in range(7)])
        least = mono("least connections", GREY, 17).move_to([-2.76, -1.8, 0])
        idle_tag = mono("idle", GREY, 17).move_to([1.5, -1.8, 0])
        self.load_notes = VGroup(tracks, busy, idle, heavy, least, idle_tag)
        start = self.lb[0].get_right() + UP * 0.13
        end = self.servers[0][0].get_left() + DOWN * 0.09

        def update(m, dt):
            progress = load.get_value()
            busy.put_start_and_end_on(tracks[0].get_start(),
                                      tracks[0].point_from_proportion(max(0.12, progress)))
            busy.set_stroke(RED if progress > 0.86 else ORANGE)
            for i, dot in enumerate(heavy):
                arrival = progress * 1.7 - i * 0.13
                t = np.clip(arrival, 0, 0.91 - i * 0.10)
                dot.move_to(start + (end - start) * t).set_opacity(float(arrival > 0))

        self.load_notes.add_updater(update, call_updater=True)
        self.seq([
            (lambda: FadeIn(self.load_notes), 0.42),
            (lambda: load.animate.set_value(1), 1.65),
            (lambda: Indicate(self.servers[0][0], color=RED, scale_factor=1.04), 0.56),
        ])
        self.load_notes.clear_updaters()

    def b12(self):
        self.crowd_groups = VGroup(*[
            crowd(np.array([-5.75 + i * 0.88, -1.84, 0]), n=26, radius=0.37,
                  seed=20 + i, color=GREEN)
            for i in range(3)
        ])
        self.user_total = mono(f"{USERS:,} users", GREY, 18).move_to([-4.87, -1.13, 0])
        self.logout = label("logged out", RED, 20).move_to([-5.35, -2.62, 0])
        self.crash_x = cross(self.servers[0][0], size=0.36)
        self.servers[0].save_state()
        self.seq([
            (lambda: [FadeOut(self.load_notes),
                      FadeIn(self.crowd_groups), FadeIn(self.user_total)], 0.5),
            (lambda: [Create(self.crash_x), FadeOut(self.row), FadeOut(self.phone_id),
                      self.servers[0].animate.set_opacity(0.24),
                      self.crowd_groups[0].animate.set_color(RED)], 0.75),
            (lambda: FadeIn(self.logout, shift=DOWN * 0.14), 0.4),
        ])

    def b13(self):
        deploy = card("deploy", TEAL, 17)
        restart = mono("restart", ORANGE, 17).move_to([1.7, 0, 0])
        self.seq([
            (lambda: [FadeOut(self.crash_x), Restore(self.servers[0])], 0.43),
            *self.packet(deploy, [2.9, 0.75, 0], [1.55, 0.14, 0]),
            (lambda: [FadeIn(restart), Indicate(self.servers[1][0], color=ORANGE, scale_factor=1.04),
                      self.crowd_groups[0].animate.set_color(GREEN),
                      self.crowd_groups[1].animate.set_color(RED),
                      self.logout.animate.move_to([-4.87, -2.62, 0])], 0.72),
            (lambda: FadeOut(restart), 0.25),
        ])

    def b14(self):
        self.store = store_box("sessions", PURPLE).move_to(P_STORE)
        self.store_links = VGroup(*[link(s[0].get_right(), self.store[0].get_left(),
                                         PURPLE, width=2, dashed=True) for s in self.servers])
        self.row = self.session_table(0, SESSION_ROW)
        self.shared_row = card(SESSION_ROW, PURPLE, 15).move_to([2.8, -2.58, 0])
        self.seq([
            (lambda: [FadeOut(self.rope), FadeOut(self.sticky), FadeOut(self.warning),
                      FadeOut(self.empty), FadeOut(self.logout), FadeIn(self.row),
                      FadeIn(self.store)], 0.55),
            (lambda: Transform(self.row, self.shared_row), 0.85),
            (lambda: [Create(self.store_links), self.crowd_groups[1].animate.set_color(GREEN),
                      FadeIn(self.phone_id)], 0.65),
        ])

    def b15(self):
        lookup = card(SESSION, PURPLE, 15)
        answer = card("varad · 0.5 ms", PURPLE, 15)
        a, b = np.array([1.65, 0, 0]), np.array([2.8, -1.48, 0])
        self.seq([
            *self.request("GET /chats", 1, SESSION),
            *self.packet(lookup, a, b, seconds=0.47),
            *self.packet(answer, b, a, seconds=0.47),
            *self.packet(card("200 OK", GREEN, 18), [-1.25, 0.25, 0], [-4.65, 0.73, 0]),
        ])

    def b16(self):
        self.stateless = mono("stateless", BLUE, 19).move_to([0.2, 2.82, 0])
        self.seq([
            (lambda: FadeIn(self.stateless, shift=UP * 0.12), 0.48),
            (lambda: [Indicate(s[0], color=BLUE, scale_factor=1.06) for s in self.servers], 1.0),
        ])

    def b17(self):
        old = self.servers[2]
        new = server("new server").move_to(P_SRV[2])
        self.seq([
            (lambda: [FadeOut(old, shift=DOWN * 0.24), FadeOut(self.routes[2]),
                      FadeOut(self.store_links[2])], 0.64),
            (lambda: [FadeIn(new, shift=LEFT * 0.28), Create(self.routes[2]),
                      Create(self.store_links[2])], 0.74),
            (lambda: [Transform(new[3], old[3]), Indicate(self.crowd_groups, color=GREEN,
                                                         scale_factor=1.05)], 0.62),
        ])
        self.servers.remove(old).add(new)
        self.add(self.stage)

    def b18(self):
        self.lookup_meter(0)
        self.seq([
            (lambda: self.meter_alpha.animate.set_value(1), 0.45),
            (lambda: self.lookups.animate.set_value(RPS), 1.5),
        ])

    def b19(self):
        self.store_x = cross(self.store[0], size=0.33)
        self.errors = VGroup(*[card("401", RED, 15).move_to([1.58, y + 0.29, 0])
                               for _, y, _ in P_SRV])
        self.seq([
            (lambda: [Create(self.store_x), self.store.animate.set_opacity(0.24),
                      FadeOut(self.row), self.store_links.animate.set_stroke(RED),
                      self.lookups.animate.set_value(0)], 0.66),
            (lambda: [FadeIn(self.errors, lag_ratio=0.16), self.crowd_groups.animate.set_color(RED)],
             0.86),
        ])

    # Keep the network in view while the request is magnified.
    def b20(self):
        self.proof = card("GET /chats", YELLOW, 21).move_to([2.5, 0.96, 0])
        self.question = Text("?", font=SERIF, font_size=53, color=YELLOW).move_to([2.5, 1.76, 0])
        self.network = VGroup(self.you, self.lb, self.servers, self.db, self.inbound, self.routes)
        self.network.save_state()
        self.seq([
            (lambda: [FadeOut(self.store), FadeOut(self.store_x), FadeOut(self.errors),
                      self.store_links.animate.set_opacity(0.14), FadeOut(self.stateless),
                      self.meter_alpha.animate.set_value(0),
                      FadeOut(self.crowd_groups), FadeOut(self.user_total), FadeOut(self.phone_id),
                      self.network.animate.set_opacity(0.18)], 0.66),
            (lambda: [FadeIn(self.proof, scale=0.8), FadeIn(self.question, shift=UP * 0.16)], 0.65),
        ])
        self.hide_lookup_meter()

    def b21(self):
        panel = RoundedRectangle(width=7, height=4.5, corner_radius=0.17, stroke_color=DIM,
                                 stroke_width=2, fill_color=PANEL, fill_opacity=1).move_to(P_TOKEN)
        self.panel = panel
        self.note = mono(NOTE, INK, NOTE_SIZE).move_to([2.5, 1.34, 0])
        self.note_frame = RoundedRectangle(width=5.65, height=0.62, corner_radius=0.09,
                                          stroke_color=PURPLE, stroke_width=2).move_to(self.note)
        self.seq([
            (lambda: [FadeOut(self.proof), FadeOut(self.question), FadeIn(panel)], 0.5),
            (lambda: self.zoom_to([2.5, 0.35, 0], width=9.7), 0.75),
            (lambda: [Create(self.note_frame), FadeIn(self.note, shift=UP * 0.12)], 0.72),
        ])

    def b22(self):
        key = self.key([1.05, 0.27, 0])
        self.signature = card("signature A", PURPLE, 19).move_to([2.5, 0.34, 0])
        self.token_tag = label("token", YELLOW, 23).move_to([2.5, 2.09, 0])
        self.token_frame = RoundedRectangle(width=6.05, height=1.9, corner_radius=0.11,
                                           stroke_color=YELLOW, stroke_width=1.6).move_to([2.5, 0.94, 0])
        self.token_panel = VGroup(self.panel, self.note_frame, self.note, self.token_frame,
                                  self.token_tag, self.signature)
        secret = mono("secret key", YELLOW, 15).next_to(key, DOWN, buff=0.13)
        self.seq([
            (lambda: [FadeIn(key), FadeIn(secret)], 0.44),
            (lambda: key.animate.shift(RIGHT * 0.42), 0.34),
            (lambda: [FadeOut(key), FadeOut(secret), FadeIn(self.signature, scale=0.78),
                      Create(self.token_frame), FadeIn(self.token_tag)], 0.64),
        ])

    def b23(self):
        verifier = mono("server 3 · recompute", BLUE, 19).move_to([2.5, -0.56, 0])
        self.recomputed = card("signature A", PURPLE, 19).move_to([3.65, -1.22, 0])
        self.match = mono("match", GREEN, 17).move_to([2.5, -1.69, 0])
        original = self.signature.copy()
        self.comparison = VGroup(verifier, original, self.recomputed, self.match)
        self.seq([
            (lambda: [FadeOut(self.token_panel), self.zoom_reset(), Restore(self.network)], 0.64),
            *self.request("token", 2),
            (lambda: Flash(self.servers[2][0].get_left(), color=YELLOW, flash_radius=0.28), 0.3),
            (lambda: [FadeIn(self.token_panel), self.network.animate.set_opacity(0.18),
                      self.zoom_to([2.5, 0.35, 0], width=9.7)], 0.67),
            (lambda: [FadeIn(verifier), FadeIn(original), FadeIn(self.recomputed, scale=0.8)], 0.52),
            (lambda: original.animate.move_to([1.35, -1.22, 0]), 0.48),
            (lambda: [original[0].animate.set_fill(GREEN), self.recomputed[0].animate.set_fill(GREEN),
                      FadeIn(self.match)], 0.36),
        ])

    def b24(self):
        self.no_lookup = mono("no lookup", GREEN, 19).move_to([2.5, -1.13, 0])
        link_sample = link(np.array([1.1, -1.14, 0]), np.array([3.9, -1.14, 0]),
                           PURPLE, width=2, dashed=True)
        self.seq([
            (lambda: [FadeOut(self.comparison), Create(link_sample)], 0.52),
            (lambda: [FadeOut(link_sample), FadeOut(self.store_links),
                      FadeIn(self.no_lookup, shift=UP * 0.15)], 0.62),
        ])

    def b25(self):
        highlight = Text(NOTE, font=MONO, font_size=NOTE_SIZE, color=INK,
                         t2c={"varad": YELLOW}).move_to(self.note)
        self.challenge = Text("?", font=SERIF, font_size=47, color=YELLOW).move_to([2.5, -1.11, 0])
        self.seq([
            (lambda: [FadeOut(self.no_lookup), Transform(self.note, highlight),
                      self.signature.animate.set_opacity(0.38)], 0.48),
            (lambda: FadeIn(self.challenge, scale=0.7), 0.68),
        ])

    def b26(self):
        edited = NOTE.replace("varad", "riya")
        tampered = Text(edited, font=MONO, font_size=NOTE_SIZE, color=INK,
                        t2c={"riya": RED}).move_to(self.note)
        tier = mono("attached                        recomputed", GREY, 15).move_to([2.5, -0.51, 0])
        different = VGroup(card("signature A", RED, 19), card("signature B", RED, 19))
        different.arrange(RIGHT, buff=0.65).move_to([2.5, -1.03, 0])
        rejected = mono("rejected", RED, 19).move_to([2.5, -1.65, 0])
        self.rejection = VGroup(tier, different, rejected)
        self.seq([
            (lambda: [FadeOut(self.challenge), Transform(self.note, tampered)], 0.64),
            (lambda: [FadeIn(tier), FadeIn(different, lag_ratio=0.2)], 0.66),
            (lambda: [FadeIn(rejected, scale=0.72), Indicate(self.note_frame, color=RED,
                                                            scale_factor=1.035)], 0.58),
        ])

    def b27(self):
        original = mono(NOTE, INK, NOTE_SIZE).move_to(self.note)
        lens = Circle(radius=0.42, stroke_color=TEAL, stroke_width=2.5)
        handle = Line(lens.get_corner(DOWN + RIGHT) + (UP + LEFT) * 0.11,
                      [0.69, -0.69, 0], color=TEAL, stroke_width=4)
        magnifier = VGroup(lens, handle).move_to([0.75, 0.95, 0])
        plain = mono(NOTE, INK, NOTE_SIZE + 2).move_to([2.5, -0.55, 0])
        no_secrets = label("no secrets inside", YELLOW, 24).move_to([2.5, -1.24, 0])
        self.readable = VGroup(magnifier, plain, no_secrets)
        self.seq([
            (lambda: [FadeOut(self.rejection), Transform(self.note, original),
                      self.signature.animate.set_opacity(1)], 0.44),
            (lambda: Create(magnifier), 0.29),
            (lambda: magnifier.animate.shift(RIGHT * 3.0), 0.65),
            (lambda: [FadeIn(plain, scale=0.89), FadeIn(no_secrets)], 0.62),
        ])

    def b28(self):
        token_detail = VGroup(self.token_panel, self.readable)
        thief = self.hood([3.12, 0.89, 0])
        stolen = phone("stolen phone", scale=0.55).move_to([3.62, 0.46, 0])
        mark = card("token", YELLOW, 12).scale(0.67).move_to(stolen[0])
        rim, hand = self.clock([5.45, -1.88, 0])
        ok = card("200 OK", GREEN, 17).move_to([3.07, -0.79, 0])
        self.theft = VGroup(thief, stolen, mark, rim, hand, ok)
        self.seq([
            (lambda: [FadeOut(token_detail), self.zoom_reset()], 0.75),
            (lambda: Restore(self.network), 0.4),
            (lambda: [FadeIn(thief), FadeIn(stolen, shift=LEFT * 0.24), FadeIn(mark),
                      Create(rim), Create(hand)], 0.59),
            (lambda: [FadeIn(ok), Rotate(hand, -np.pi, about_point=rim.get_center())], 1.12),
        ])

    def b29(self):
        short = card("access token", YELLOW, 21).move_to([3.03, 1.83, 0])
        rim, hand = self.clock([3.8, 0.91, 0])
        self.access_label = mono(f"{ACCESS_MINUTES} min", YELLOW, 21).move_to([2.87, 0.91, 0])
        again = card("login again?", ORANGE, 19).move_to([-4.42, 2.18, 0])
        self.short_timer = VGroup(short, rim, hand, self.access_label, again)
        self.seq([
            (lambda: [FadeOut(self.theft), FadeIn(short), Create(rim), Create(hand),
                      FadeIn(self.access_label)], 0.61),
            (lambda: [Rotate(hand, -2 * np.pi, about_point=rim.get_center()),
                      FadeIn(again, shift=UP * 0.18)], 1.32),
        ])

    def b30(self):
        self.store = store_box("sessions", PURPLE).move_to(P_STORE)
        self.refresh = card(f"refresh token · {REFRESH_DAYS} days", PURPLE, 18).move_to([3.25, 2.51, 0])
        self.refresh_row = card("refresh → varad", PURPLE, 15).move_to([2.8, -2.58, 0])
        self.seq([
            (lambda: [FadeIn(self.refresh, shift=RIGHT * 0.24), FadeIn(self.store)], 0.64),
            (lambda: FadeIn(self.refresh_row, shift=DOWN * 0.18), 0.47),
        ])

    def b31(self):
        refresh_req = card("refresh token", PURPLE, 17)
        access = card("new access token", YELLOW, 17)
        source, exchange = np.array([-4.48, 0.64, 0]), np.array([2.8, -1.43, 0])
        out = ArcBetweenPoints(source, exchange, angle=0.39, stroke_color=PURPLE, stroke_width=2)
        back = ArcBetweenPoints(exchange, source, angle=0.37, stroke_color=YELLOW, stroke_width=2)
        refresh_req.move_to(source)
        access.move_to(exchange)
        self.seq([
            (lambda: [FadeOut(self.short_timer), FadeOut(self.refresh), Create(out)], 0.49),
            (lambda: FadeIn(refresh_req), 0.18),
            (lambda: MoveAlongPath(refresh_req, out), 0.86),
            (lambda: [FadeOut(refresh_req), Indicate(self.store[0], color=PURPLE), Create(back)], 0.52),
            (lambda: FadeIn(access), 0.18),
            (lambda: MoveAlongPath(access, back), 0.86),
            (lambda: FadeOut(access), 0.18),
            (lambda: [FadeOut(out), FadeOut(back)], 0.3),
        ])

    def b32(self):
        self.lookup_meter(RPS)
        self.math = mono(f"{USERS:,} ÷ {REFRESH_INTERVAL} s ≈ {REFRESH_RPS} / s", PURPLE, 21)
        self.math.move_to([4.55, 1.9, 0])
        self.seq([
            (lambda: self.meter_alpha.animate.set_value(1), 0.48),
            (lambda: FadeIn(self.math, shift=UP * 0.14), 0.64),
            (lambda: self.lookups.animate.set_value(REFRESH_RPS), 1.9),
        ])

    def b33(self):
        thief = self.hood([3.3, 0.84, 0])
        row_x = cross(self.refresh_row, size=0.23, width=4)
        rim, hand = self.clock([3.1, -0.52, 0])
        timer = mono(f"{ACCESS_MINUTES} min", YELLOW, 17).move_to([3.88, -0.52, 0])
        expired = card("401 · expired", RED, 18).move_to([3.58, -1.28, 0])
        self.expiry = VGroup(thief, rim, hand, timer, expired)
        self.seq([
            (lambda: [FadeOut(self.math), FadeIn(thief), Create(row_x)], 0.52),
            (lambda: [FadeOut(row_x), FadeOut(self.refresh_row), FadeIn(rim),
                      Create(hand), FadeIn(timer)], 0.53),
            (lambda: Rotate(hand, -2 * np.pi, about_point=rim.get_center()), 1.26),
            (lambda: [FadeIn(expired, scale=0.8), timer.animate.set_color(RED)], 0.46),
        ])

    def b34(self):
        key = self.key([3.08, 0.94, 0])
        rotation = Arc(radius=0.69, start_angle=0.17, angle=5.35,
                       stroke_color=YELLOW, stroke_width=2.5).move_arc_center_to(key.get_center())
        tip = Arrow(rotation.point_from_proportion(0.89), rotation.get_end(), buff=0,
                    color=YELLOW, stroke_width=2.5, tip_length=0.15)
        rotate_tag = label("change keys regularly", YELLOW, 23).move_to([3.1, -0.23, 0])
        self.rotation = VGroup(key, rotation, tip, rotate_tag)
        self.seq([
            (lambda: [FadeOut(self.expiry), self.meter_alpha.animate.set_value(0),
                      FadeIn(key)], 0.55),
            (lambda: [Create(rotation), FadeIn(tip), Rotate(key, -2 * np.pi)], 1.08),
            (lambda: FadeIn(rotate_tag, shift=UP * 0.12), 0.46),
        ])
        self.hide_lookup_meter()

    def b35(self):
        roof = Polygon([-0.92, 0.2, 0], [0, 0.67, 0], [0.92, 0.2, 0],
                       stroke_color=TEAL, stroke_width=2.5, fill_color=PANEL, fill_opacity=1)
        floor = link(np.array([-0.91, -0.58, 0]), np.array([0.91, -0.58, 0]), TEAL, 3)
        pillars = VGroup(*[Rectangle(width=0.14, height=0.57, stroke_color=TEAL,
                                     stroke_width=2).move_to([x, -0.15, 0])
                           for x in (-0.59, -0.2, 0.2, 0.59)])
        bank = VGroup(roof, pillars, floor).move_to([2.79, 0.9, 0])
        check = label("check every request", TEAL, 20).move_to([2.79, -0.13, 0])
        self.bank = VGroup(bank, check)
        self.seq([
            (lambda: [FadeOut(self.rotation), Create(bank)], 0.76),
            (lambda: FadeIn(check, shift=UP * 0.13), 0.44),
            *self.packet(card("lookup", TEAL, 15), [1.35, 0.03, 0], [2.8, -1.45, 0]),
        ])

    def b36(self):
        self.network.save_state()
        first = self.recap(1, "One server remembers you", PURPLE, 1.44)
        self.recap_rows = VGroup(first)
        self.seq([
            (lambda: [FadeOut(self.bank), FadeOut(self.store),
                      self.network.animate.set_opacity(0.18)], 0.54),
            (lambda: FadeIn(first, shift=RIGHT * 0.24), 0.74),
        ])

    def b37(self):
        second = self.recap(2, "Sticky sessions · crash → logout", ORANGE, 0.53)
        third = self.recap(3, "Shared store · 1 lookup/request", PURPLE, -0.38)
        self.recap_rows.add(second, third)
        self.seq([
            (lambda: FadeIn(second, shift=RIGHT * 0.24), 0.74),
            (lambda: FadeIn(third, shift=RIGHT * 0.24), 0.74),
        ])

    def b38(self):
        fourth = self.recap(4, "Short signed tokens · refresh", YELLOW, -1.29)
        self.recap_rows.add(fourth)
        self.seq([
            (lambda: FadeIn(fourth, shift=RIGHT * 0.24), 0.72),
            (lambda: Indicate(fourth[0], color=YELLOW, scale_factor=1.15), 0.58),
        ])

    def b39(self):
        fleet = VGroup(*[server("").scale(0.49).move_to([p[0] + dx, p[1], 0])
                         for p in P_SRV for dx in (-1.35, -0.45, 0.45, 1.35)])
        target = self.db[1].get_left()
        edges = VGroup(*[link(s[0].get_right(), target, ORANGE, width=1.6)
                         for s in fleet]).set_z_index(-1)
        flows = [self.stream([s[0].get_right(), target], 3, ORANGE, radius=0.038)
                 for s in fleet]
        stats = mono("10,000 users · 12 servers", BLUE, 20).move_to([0.15, 2.75, 0])
        title = Text("Next · Part 8", font=SERIF, font_size=31, color=YELLOW).move_to([4.8, -2.54, 0])
        self.seq([
            (lambda: [FadeOut(self.recap_rows), FadeOut(self.servers), FadeOut(self.routes),
                      self.you.animate.set_opacity(1), self.lb.animate.set_opacity(1),
                      self.inbound.animate.set_opacity(1), self.db.animate.set_opacity(1)], 0.56),
            (lambda: [FadeIn(fleet, lag_ratio=0.14, scale=0.8), FadeIn(stats)], 1.16),
            (lambda: Create(edges, lag_ratio=0.07), 0.88),
            (lambda: [flow for _, flow in flows], 1.05),
            (lambda: [self.db[3].animate.set_stroke(ORANGE), self.db[5].animate.set_stroke(ORANGE),
                      Indicate(self.db[6], color=ORANGE), FadeIn(title, shift=UP * 0.16)], 0.8),
        ])
        for dots, _ in flows:
            self.remove(*dots)
