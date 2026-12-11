"""Example part: "One server to a million users", Part 1 (the first 10,000 users).

This is the reference for look and pacing (but it packs too many ideas per
minute; real parts go deeper on fewer ideas, see docs/WRITING.md).
Story: one server -> overload -> bigger server -> too costly + single point of
failure -> three servers + load balancer -> login breaks -> stateless servers
-> database overload -> cache -> stale data (cliffhanger).
"""
import numpy as np
from manim import (
    DOWN, LEFT, RIGHT, UP, Create, DashedLine, FadeIn, FadeOut, Flash,
    GrowFromCenter, Indicate, Line, Rectangle, RoundedRectangle, Text, Transform,
    VGroup, ValueTracker, Write,
)

from kit.icons import (
    badge, cache_box, card, crowd, cylinder, label, link, load_balancer, mono,
    phone, server, store_box,
)
from kit.look import (
    BG, BLUE, DIM, GREEN, GREY, INK, ORANGE, PURPLE, RED, SERIF, TEAL, YELLOW,
)
from kit.scene import EpisodeScene, Meter

# stage positions
P_YOU = np.array([-5.7, 1.0, 0])
P_RIYA = np.array([-5.7, -1.5, 0])
P_LB = np.array([-2.9, 0.0, 0])
P_SRV = [np.array([-0.1, 1.75, 0]), np.array([-0.1, 0.0, 0]), np.array([-0.1, -1.75, 0])]
P_CACHE = np.array([2.7, 1.45, 0])
P_DB = np.array([5.0, 0.0, 0])
P_SESS = np.array([2.7, -1.75, 0])


class Part(EpisodeScene):
    # ================= cold open =================
    def b00(self):
        g = VGroup()
        users = crowd(np.array([-6.0, 0.2, 0]), n=70, radius=0.7)
        cdn = store_box("CDN", TEAL).move_to(np.array([-6.0, 2.5, 0]))
        lb = load_balancer().scale(0.85).move_to(np.array([-3.6, 0.1, 0]))
        srvs = VGroup(*[server("", BLUE).scale(0.75).move_to(np.array([-1.2, y, 0]))
                        for y in (1.6, 0.25, -1.1)])
        cache = cache_box().scale(0.8).move_to(np.array([1.3, 2.3, 0]))
        queue = VGroup(*[RoundedRectangle(corner_radius=0.04, width=0.28, height=0.4,
                                          stroke_color=ORANGE, stroke_width=2)
                         for _ in range(5)]).arrange(RIGHT, buff=0.06).move_to(np.array([1.3, -2.3, 0]))
        q_lab = label("queue", ORANGE, 16).next_to(queue, DOWN, buff=0.1)
        shards = VGroup(*[cylinder("", TEAL, w=0.7, h=0.45, rings=1).move_to(np.array([4.3 + 1.0 * (k % 2), 1.4 - 0.95 * (k // 2), 0]))
                          for k in range(6)])
        sh_lab = label("shards", TEAL, 16).next_to(shards, DOWN, buff=0.1)
        edges = VGroup(
            link(users.get_right(), lb[0].get_left()),
            link(cdn.get_bottom(), users.get_top() + UP * 0.05, dashed=True),
            *[link(lb[0].get_right(), s[0].get_left()) for s in srvs],
            *[link(s[0].get_right(), cache[1].get_left() + DOWN * 0.1, dashed=True) for s in srvs[:1]],
            *[link(s[0].get_right(), shards.get_left()) for s in srvs],
            link(srvs[2][0].get_right(), queue.get_left()),
        )
        g.add(edges, users, cdn, lb, srvs, cache, queue, q_lab, shards, sh_lab)
        self.open_parts = dict(cdn=cdn, queue=VGroup(queue, q_lab), lb=lb, srvs=srvs, cache=cache,
                               shards=VGroup(shards, sh_lab), users=users, edges=edges)
        self.open_g = g
        pts_a = [users.get_right(), lb[0].get_left(), lb[0].get_right(), srvs[0][0].get_left()]
        pts_b = [users.get_right(), lb[0].get_left(), lb[0].get_right(), srvs[1][0].get_left(),
                 srvs[1][0].get_right(), shards.get_left()]
        d1, s1 = self.stream(pts_a, 8, YELLOW)
        d2, s2 = self.stream(pts_b, 8, TEAL)
        self.seq([
            (lambda: FadeIn(g, lag_ratio=0.08, scale=0.96), 1.6),
            (lambda: [s1, s2], 1.4),
        ])
        self.remove(*d1, *d2)

    def b01(self):
        p = self.open_parts
        nums = VGroup(*[badge(k + 1) for k in range(4)])
        targets = [p["srvs"][0], p["shards"], p["lb"], p["cache"]]
        for n, t in zip(nums, targets):
            n.next_to(t, UP + RIGHT, buff=-0.05)
        self.seq([
            (lambda: [m.animate.set_opacity(0.25) for m in (p["cdn"], p["queue"], p["edges"], p["users"])], 0.8),
            (lambda: [GrowFromCenter(n) for n in nums], 0.8),
            (lambda: [Indicate(t, color=YELLOW, scale_factor=1.08) for t in targets], 1.0),
        ])
        self.open_nums = nums

    def b02(self):
        title = Text("One server to a million users", font=SERIF, font_size=46, color=INK)
        sub = VGroup(Text("Part 1", font=SERIF, font_size=30, color=YELLOW),
                     Text("·  the first 10,000 users", font=SERIF, font_size=30, color=GREY)
                     ).arrange(RIGHT, buff=0.2)
        VGroup(title, sub).arrange(DOWN, buff=0.35).move_to(UP * 0.3)
        self.seq([
            (lambda: [FadeOut(self.open_g), FadeOut(self.open_nums)], 0.5),
            (lambda: [Write(title), FadeIn(sub, shift=UP * 0.2)], 1.0),
        ])
        self.title_g = VGroup(title, sub)

    # ================= basics, fast =================
    def b03(self):
        corner = Text("Part 1 · the first 10,000 users", font=SERIF, font_size=20, color=GREY)
        corner.to_corner(UP + LEFT, buff=0.35)
        self.corner = corner
        self.you = phone("you").move_to(P_YOU)
        self.riya = phone("Riya").move_to(P_RIYA)
        self.srv = [server("server")]
        self.srv[0].move_to(P_SRV[1])
        self.db = cylinder("database", TEAL).move_to(P_DB)
        self.e_srv_db = link(self.srv[0][0].get_right(), self.db[1].get_left())
        req = card("POST /messages", YELLOW)
        a = self.you[0].get_right() + RIGHT * 0.1
        b = self.srv[0][0].get_left() + LEFT * 0.1
        self.e_you = link(a, b)
        self.seq([
            (lambda: [FadeOut(self.title_g), FadeIn(corner)], 0.4),
            (lambda: [FadeIn(self.you, shift=RIGHT * 0.3), FadeIn(self.srv[0], shift=DOWN * 0.3)], 0.6),
            (lambda: Create(self.e_you), 0.35),
            (lambda: [FadeIn(req), self.travel(req, a, b)], 1.0),
            (lambda: [FadeOut(req, scale=0.5), Flash(b, color=YELLOW, flash_radius=0.3, line_length=0.15)], 0.3),
        ])

    def b04(self):
        a_db = self.srv[0][0].get_right()
        msg = card("hi", BLUE)
        ok = card("200 OK", GREEN)
        r_a = self.riya[0].get_right() + RIGHT * 0.1
        r_b = self.srv[0][0].get_left() + LEFT * 0.1 + DOWN * 0.25
        self.e_riya = link(r_a, r_b)
        get = card("GET /messages", YELLOW)
        back = card("hi", BLUE)
        self.seq([
            (lambda: [FadeIn(self.db, shift=LEFT * 0.3), Create(self.e_srv_db)], 0.5),
            (lambda: [FadeIn(msg), self.travel(msg, a_db, self.db[1].get_center())], 0.6),
            (lambda: [FadeOut(msg), Indicate(self.db[5], color=TEAL)], 0.25),
            (lambda: [FadeIn(ok), self.travel(ok, self.srv[0][0].get_left() + LEFT * 0.1, self.you[0].get_right() + RIGHT * 0.1)], 0.6),
            (lambda: [FadeOut(ok, scale=0.5), FadeIn(self.riya, shift=RIGHT * 0.3), Create(self.e_riya)], 0.45),
            (lambda: [FadeIn(get), self.travel(get, r_a, r_b)], 0.6),
            (lambda: [FadeOut(get), FadeIn(back), self.travel(back, r_b, r_a)], 0.6),
            (lambda: [FadeOut(back, scale=0.5), Indicate(self.riya[1], color=BLUE)], 0.35),
        ])

    def b05(self):
        self.mframes, self.mvalues = self.build_meters([
            Meter("users", "users", 10),
            Meter("rps", "requests / sec", 5),
            Meter("wait", "wait", 20, "ms"),
        ], color_by="wait")
        # CPU bar under the single server
        self.cpu = ValueTracker(0.05)
        self.cpu_bar0 = self.add_cpu_bar(self.srv[0][0], self.cpu)
        self.seq([
            (lambda: [FadeIn(self.mframes, shift=DOWN * 0.2)], 0.5),
            (lambda: FadeIn(self.mvalues), 0.3),
            (lambda: Indicate(self.mframes, color=GREEN, scale_factor=1.03), 0.6),
        ])
        self.add(self.mvalues)

    # ================= it breaks =================
    def b06(self):
        many = crowd(np.array([-5.7, -0.25, 0]), n=90, radius=0.9, seed=11, color=GREY)
        self.many = many
        self.seq([
            (lambda: [FadeIn(many, lag_ratio=0.02), FadeOut(self.you), FadeOut(self.riya)], 0.8),
            (lambda: self.meters_to(users=2000, rps=500, wait=60) + [self.cpu.animate.set_value(0.85)], 1.6),
        ])

    def b07(self):
        cap = mono("max ~300 req/s", ORANGE, 15).next_to(self.srv[0][3], UP, buff=0.08)
        line = VGroup(*[card("req", YELLOW, 12) for _ in range(6)])
        line.arrange(LEFT, buff=0.06).next_to(self.srv[0][0], LEFT, buff=0.25)
        leave = VGroup(*[self.many[k] for k in range(0, 90, 6)])
        self.seq([
            (lambda: FadeIn(cap, shift=DOWN * 0.1), 0.4),
            (lambda: [self.cpu.animate.set_value(1.0), self.srv[0][1].animate.set_color(RED)], 0.4),
            (lambda: FadeIn(line, lag_ratio=0.25, shift=RIGHT * 0.2), 1.4),
            (lambda: self.meters_to(wait=4000), 1.0),
            (lambda: [leave.animate.shift(LEFT * 1.2).set_opacity(0), self.srv[0].animate.shift(RIGHT * 0.05)], 0.6),
            (lambda: self.srv[0].animate.shift(LEFT * 0.05), 0.1),
        ])
        self.cap, self.qline, self.leave = cap, line, leave

    # ================= fix 1: bigger server =================
    def b08(self):
        big = mono("16 cores · 64 GB", BLUE, 15)
        self.seq([
            (lambda: [self.srv[0].animate.scale(1.35), FadeOut(self.cap)], 0.6),
            (lambda: FadeIn(big.next_to(self.srv[0][3], UP, buff=0.08)), 0.3),
            (lambda: [FadeOut(self.qline, shift=RIGHT * 0.5, lag_ratio=0.1), self.cpu.animate.set_value(0.55),
                      self.srv[0][1].animate.set_color(GREEN)] + self.meters_to(wait=45), 1.2),
        ])
        self.big = big

    def b09(self):
        price = VGroup(mono("cost / month", GREY, 14), mono("Rs 8,000", ORANGE, 22)).arrange(DOWN, buff=0.06)
        price.move_to(np.array([2.5, 1.2, 0]))
        price2 = mono("Rs 1,20,000", RED, 22).move_to(price[1])
        ceiling = DashedLine(LEFT * 1.6, RIGHT * 1.6, stroke_color=RED, dash_length=0.12).move_to(self.srv[0].get_top() + UP * 0.35)
        ceil_t = mono("biggest machine you can buy", RED, 13).next_to(ceiling, UP, buff=0.05)
        cross = VGroup(Line(UP + LEFT, DOWN + RIGHT), Line(UP + RIGHT, DOWN + LEFT)).scale(0.55).set_stroke(RED, 8)
        self.seq([
            (lambda: [FadeIn(price, shift=LEFT * 0.2), FadeOut(self.big)], 0.4),
            (lambda: Transform(price[1], price2), 0.6),
            (lambda: [Create(ceiling), FadeIn(ceil_t)], 0.6),
            (lambda: [self.srv[0].animate.set_opacity(0.3), Create(cross.move_to(self.srv[0][0]))], 0.5),
            (lambda: [self.e_you.animate.set_stroke(RED), self.e_riya.animate.set_stroke(RED),
                      self.e_srv_db.animate.set_stroke(RED), self.many.animate.set_color(RED)] + self.meters_to(wait=9900), 0.8),
        ])
        self.v_scale = VGroup(price, ceiling, ceil_t, cross, self.big)

    # ================= fix 2: many servers + load balancer =================
    def b10(self):
        new = [server(f"server {k + 1}") for k in range(3)]
        for s, p in zip(new, P_SRV):
            s.move_to(p)
        q = Text("?", font=SERIF, font_size=60, color=YELLOW).move_to(np.array([-3.0, 0.0, 0]))
        lines = VGroup(*[link(self.many.get_right() + RIGHT * 0.05, s[0].get_left(), DIM, dashed=True) for s in new])
        self.cpu_bar0.clear_updaters()

        def swap():
            self.remove(self.cpu_bar0)
            return [FadeOut(self.v_scale), FadeOut(self.srv[0]), FadeOut(self.e_you), FadeOut(self.e_riya),
                    self.e_srv_db.animate.set_stroke(DIM).set_opacity(0), self.many.animate.set_color(GREY)]
        self.seq([
            (swap, 0.5),
            (lambda: [FadeIn(s, shift=LEFT * 0.3) for s in new] + self.meters_to(wait=60), 0.7),
            (lambda: Create(lines), 0.5),
            (lambda: FadeIn(q, scale=0.5), 0.35),
            (lambda: [Indicate(q, color=ORANGE)], 0.5),
        ])
        self.srv = new
        self.q, self.guess = q, lines
        self.cpus = [ValueTracker(0.3) for _ in range(3)]
        self.db_edges = VGroup(*[link(s[0].get_right(), self.db[1].get_left()) for s in new])

    def b11(self):
        lb = load_balancer().move_to(P_LB)
        e_in = link(self.many.get_right() + RIGHT * 0.05, lb[0].get_left())
        e_out = VGroup(*[link(lb[0].get_right(), s[0].get_left()) for s in self.srv])
        nums = [badge(k + 1).next_to(s[0], LEFT, buff=0.08).shift(UP * 0.3) for k, s in enumerate(self.srv)]
        self.lb, self.e_in, self.e_out = lb, e_in, e_out

        def rr(k):
            c = card("req", YELLOW, 12)
            a = lb[0].get_right()
            b = self.srv[k % 3][0].get_left() + LEFT * 0.1
            return [FadeIn(c), self.travel(c, a, b), Indicate(nums[k % 3], color=YELLOW, scale_factor=1.3)]

        cards_in = card("req", YELLOW, 12)
        steps = [
            (lambda: [FadeOut(self.q), FadeOut(self.guess), GrowFromCenter(lb)], 0.5),
            (lambda: [Create(e_in), Create(e_out), Create(self.db_edges)], 0.5),
            (lambda: [FadeIn(n) for n in nums], 0.3),
            (lambda: [FadeIn(cards_in), self.travel(cards_in, self.many.get_right(), lb[0].get_left())], 0.4),
        ]
        for k in range(6):
            steps.append((lambda k=k: rr(k), 0.45))
        rr_t = mono("round robin", YELLOW, 16).next_to(lb[2], DOWN, buff=0.08)
        steps.append((lambda: [FadeIn(rr_t), FadeOut(cards_in)], 0.3))
        self.seq(steps)
        # clean up the travelling cards
        for m in list(self.mobjects):
            if isinstance(m, VGroup) and len(m) == 2 and isinstance(m[1], Text) and m[1].text == "req":
                self.remove(m)
        self.nums, self.rr_t = nums, rr_t
        for s, t in zip(self.srv, self.cpus):
            self.add_cpu_bar(s[0], t, text=False)
        self.subs_front()

    def b12(self):
        dead = self.srv[2]
        cross = VGroup(Line(UP + LEFT, DOWN + RIGHT), Line(UP + RIGHT, DOWN + LEFT)).scale(0.35).set_stroke(RED, 7)
        cross.move_to(dead[0])
        dots, flow = self.stream([self.lb[0].get_right(), self.srv[0][0].get_left()], 5, YELLOW)
        dots2, flow2 = self.stream([self.lb[0].get_right(), self.srv[1][0].get_left()], 5, YELLOW)
        self.seq([
            (lambda: [dead.animate.set_opacity(0.3), Create(cross), self.cpus[2].animate.set_value(0)], 0.5),
            (lambda: [self.e_out[2].animate.set_stroke(RED).set_opacity(0.3), self.nums[2].animate.set_opacity(0.2)], 0.4),
            (lambda: [flow, flow2, self.cpus[0].animate.set_value(0.45), self.cpus[1].animate.set_value(0.45)], 1.6),
            (lambda: [dead.animate.set_opacity(1), FadeOut(cross), self.cpus[2].animate.set_value(0.3),
                      self.e_out[2].animate.set_stroke(DIM).set_opacity(1), self.nums[2].animate.set_opacity(1)], 0.5),
        ])
        self.remove(*dots, *dots2)
        self.cpus[0].set_value(0.3)
        self.cpus[1].set_value(0.3)

    # ================= stateless =================
    def b13(self):
        login = card("login", PURPLE)
        knows = mono("knows: you", PURPLE, 14).next_to(self.srv[0][0], RIGHT, buff=0.15)
        who = mono("who are you?", RED, 15).next_to(self.srv[1][0], RIGHT, buff=0.15)
        nxt = card("GET /chats", YELLOW)
        a = self.lb[0].get_right()
        self.seq([
            (lambda: [FadeIn(login), self.travel(login, a, self.srv[0][0].get_left())], 0.7),
            (lambda: [FadeOut(login), FadeIn(knows, shift=LEFT * 0.1)], 0.35),
            (lambda: Indicate(self.nums[1], color=YELLOW, scale_factor=1.3), 0.3),
            (lambda: [FadeIn(nxt), self.travel(nxt, a, self.srv[1][0].get_left())], 0.7),
            (lambda: [FadeOut(nxt), FadeIn(who, scale=1.3), self.srv[1][0].animate.set_stroke(RED)], 0.4),
            (lambda: Indicate(who, color=RED), 0.5),
        ])
        self.knows, self.who = knows, who

    def b14(self):
        sess = store_box("sessions").move_to(P_SESS)
        lines = VGroup(*[link(s[0].get_right(), sess[0].get_left(), PURPLE, 2, dashed=True) for s in self.srv])
        ok = mono("ok, it's you", GREEN, 15).move_to(self.who)
        tag = mono("stateless", BLUE, 15).next_to(VGroup(*self.srv), UP, buff=0.05).shift(UP * 0.15)
        self.seq([
            (lambda: [GrowFromCenter(sess), Create(lines)], 0.6),
            (lambda: self.knows.animate.move_to(sess[0].get_center() + UP * 0.55).scale(0.9), 0.6),
            (lambda: [Transform(self.who, ok), self.srv[1][0].animate.set_stroke(BLUE)], 0.5),
            (lambda: [FadeIn(tag)], 0.4),
        ])
        self.sess, self.sess_lines, self.st_tag = sess, lines, tag

    # ================= database overload + cache =================
    def b15(self):
        self.dbload = ValueTracker(0.4)
        db_bar = self.add_cpu_bar(self.db, self.dbload, name="load")
        self.db_bar = db_bar
        same = VGroup(*[card("chat #42", TEAL, 12) for _ in range(6)])
        flows = []
        for k, c in enumerate(same):
            s = self.srv[k % 3]
            a = s[0].get_right()
            flows.append(self.travel(c, a, self.db[1].get_center()))
        self.seq([
            (lambda: [FadeOut(self.st_tag), FadeOut(self.who), FadeOut(self.knows)] + self.meters_to(users=10000, rps=2500), 0.9),
            (lambda: [FadeIn(same), *flows], 1.2),
            (lambda: [FadeOut(same), self.dbload.animate.set_value(1.0),
                      self.db[5].animate.set_stroke(RED), self.db[3].animate.set_stroke(RED)] + self.meters_to(wait=2400), 0.8),
            (lambda: Indicate(self.db, color=RED, scale_factor=1.05), 0.6),
        ])

    def b16(self):
        cache = cache_box().move_to(P_CACHE)
        e1 = VGroup(*[link(s[0].get_right(), cache[1].get_left(), YELLOW, 2) for s in self.srv[:2]])
        e2 = link(cache[1].get_right(), self.db[1].get_left() + UP * 0.2, DIM, 2)
        mem = mono("in memory", YELLOW, 14).next_to(cache, UP, buff=0.05)
        self.seq([
            (lambda: [GrowFromCenter(cache), self.db_edges.animate.set_opacity(0.25)], 0.6),
            (lambda: [Create(e1), Create(e2), FadeIn(mem)], 0.6),
        ])
        self.cache, self.c_e1, self.c_e2, self.mem = cache, e1, e2, mem

    def b17(self):
        a = self.srv[0][0].get_right()
        c_in = self.cache[1].get_left()
        q1 = card("chat #42", TEAL, 12)
        hit = mono("hit · 1 ms", GREEN, 15).next_to(self.cache, RIGHT, buff=0.15).shift(UP * 0.25)
        q2 = card("chat #7", TEAL, 12)
        miss = mono("miss", RED, 15).move_to(hit)
        copy = card("chat #7", TEAL, 12)
        self.seq([
            (lambda: [FadeIn(q1), self.travel(q1, a, c_in)], 0.6),
            (lambda: [FadeOut(q1), FadeIn(hit, scale=1.3), Flash(c_in, color=GREEN, flash_radius=0.35, line_length=0.15)], 0.4),
            (lambda: [FadeIn(q1), self.travel(q1, c_in, a)], 0.5),
            (lambda: FadeOut(q1), 0.1),
            (lambda: [FadeOut(hit), FadeIn(q2), self.travel(q2, a, c_in)], 0.6),
            (lambda: FadeIn(miss, scale=1.3), 0.25),
            (lambda: self.travel(q2, c_in, self.db[1].get_center()), 0.5),
            (lambda: [FadeIn(copy), self.travel(copy, self.db[1].get_center(), self.cache[1].get_center())], 0.6),
            (lambda: [FadeOut(copy, scale=0.4), FadeOut(miss), FadeOut(q2), Indicate(self.cache, color=YELLOW)], 0.45),
        ])

    def b18(self):
        ratio = VGroup(mono("cache hits", GREY, 13), mono("90%", GREEN, 24)).arrange(DOWN, buff=0.04)
        ratio.next_to(self.cache, RIGHT, buff=0.3)
        dots, flow = self.stream([self.srv[0][0].get_right(), self.cache[1].get_left()], 9, GREEN, 0.045)
        self.seq([
            (lambda: [FadeIn(ratio), flow, self.dbload.animate.set_value(0.25),
                      self.db[5].animate.set_stroke(TEAL), self.db[3].animate.set_stroke(TEAL)] + self.meters_to(wait=35), 1.6),
        ])
        self.remove(*dots)
        self.ratio = ratio

    def b19(self):
        db_msg = card("Riya: hello", TEAL, 14).next_to(self.db, UP, buff=0.15)
        old = card("Riya: hi", YELLOW, 14).next_to(self.cache, RIGHT, buff=0.2).shift(UP * 0.55)
        stale = mono("stale!", RED, 16).next_to(old, RIGHT, buff=0.1)
        self.seq([
            (lambda: [FadeOut(self.ratio), FadeIn(old)], 0.4),
            (lambda: FadeIn(db_msg, shift=DOWN * 0.2), 0.5),
            (lambda: Indicate(db_msg, color=TEAL), 0.5),
            (lambda: [FadeIn(stale, scale=1.4), old[0].animate.set_fill(RED)], 0.4),
            (lambda: Indicate(old, color=RED), 0.6),
        ])
        self.stale_g = VGroup(db_msg, old, stale)

    def b20(self):
        recap = VGroup(*[
            VGroup(badge(k + 1, c), mono(t, c, 16)).arrange(RIGHT, buff=0.12)
            for k, (t, c) in enumerate([("client · server · database", INK), ("load balancer", YELLOW),
                                         ("stateless servers", BLUE), ("cache", YELLOW)])
        ]).arrange(RIGHT, buff=0.5).move_to(DOWN * 2.85)
        nxt = Text("Next · part 2: when the database can't keep up", font=SERIF, font_size=26, color=INK)
        today = Text("Today you learned", font=SERIF, font_size=24, color=GREY)
        VGroup(today, recap).arrange(DOWN, buff=0.3).move_to(UP * 0.4)
        nxt.move_to(DOWN * 1.2)
        backdrop = Rectangle(width=15, height=5.2, stroke_width=0, fill_color=BG, fill_opacity=0.94).move_to(DOWN * 0.3)
        self.seq([
            (lambda: [FadeIn(backdrop)] + [FadeOut(self.stale_g)], 0.5),
            (lambda: [FadeIn(today), FadeIn(recap, lag_ratio=0.2, shift=UP * 0.2)], 0.9),
            (lambda: Write(nxt), 0.9),
        ])
