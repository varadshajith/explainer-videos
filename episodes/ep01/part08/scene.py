import numpy as np
from manim import (
    DOWN, LEFT, RIGHT, UP, Arrow, Circle, Create, Dot, FadeIn, FadeOut,
    GrowFromCenter, Indicate, Rectangle, RoundedRectangle, Transform,
    ValueTracker, VGroup, VMobject, Write,
)

from kit.icons import badge, cache_box, card, cylinder, link, mono, server, text
from kit.look import (
    BLUE, DIM, GREEN, GREY, INK, ORANGE, PANEL, RED, SERIF, TEAL, YELLOW,
)
from kit.scene import EpisodeScene, Meter


def point(x, y):
    return np.array([x, y, 0.0])


DB = point(4, 0)
POOL = point(1.8, 0)
READ_Y = 0.55
WRITE_Y = -0.48
SERVER_POSITIONS = [point(-2 + column * 0.82, 1.05 - row * 0.67)
                    for row in range(4) for column in range(3)]
TABLE_Y = 0.0


def panel(width, height, color=DIM):
    return RoundedRectangle(
        width=width, height=height, corner_radius=0.08, stroke_color=color,
        stroke_width=1.7, fill_color=PANEL, fill_opacity=1,
    )


def arrow(start, end, color, width=1.5):
    return Arrow(start, end, buff=0, color=color, stroke_width=width,
                 max_tip_length_to_length_ratio=0.13,
                 max_stroke_width_to_length_ratio=8, tip_length=0.13)


def blocks(count, width, height, color, gap=0.035):
    return VGroup(*[
        Rectangle(width=width, height=height, stroke_width=0,
                  fill_color=color, fill_opacity=1)
        for _ in range(count)
    ]).arrange(RIGHT, buff=gap)


def table_row(recipient, time, y):
    outline = panel(4.0, 0.38).move_to(point(1.55, y))
    return VGroup(outline, mono(recipient, INK, 15).move_to(point(0.55, y)),
                  mono(time, GREY, 15).move_to(point(2.4, y)))


def index_page(width, height, color, x, y):
    return panel(width, height, color).move_to(point(x, y))


class Part(EpisodeScene):
    def lane(self, name, y, color):
        line = arrow(point(0.65, y), point(3.1, y), color, 2)
        caption = mono(name, color, 17).move_to(point(1.85, y + 0.29))
        return VGroup(line, caption)

    def lane_dots(self, y, count, color):
        dots, flow = self.stream([point(0.7, y), point(3.06, y)], count, color, 0.045)
        return dots, flow

    def connections(self, target, color, count, spread):
        wires = VGroup(*[
            link(s[0].get_right() + UP * ((i - (count - 1) / 2) * 0.013),
                 target + UP * (spread * (k * count + i) / (12 * count - 1) - spread / 2),
                 color, 0.65 if count > 1 else 2)
            for k, s in enumerate(self.servers) for i in range(count)
        ])
        return wires.set_stroke(opacity=0.48 if count > 1 else 0.82).set_z_index(-1)

    def b00(self):
        self.servers = VGroup(*[
            server("", GREEN).scale(0.4).move_to(p) for p in SERVER_POSITIONS
        ])
        self.server_note = mono("12 servers · ~70% busy", GREEN, 17).move_to(point(-1.18, -1.48))
        self.db = cylinder("database", TEAL, w=1.65, h=1.6)
        self.db.shift(DB - self.db[1].get_center())
        meters, values = self.build_meters([
            Meter("users", "users", 10000),
            Meter("reads", "reads/s", 0),
            Meter("db", "db busy", 0, "pct"),
        ])
        meter_opacity = ValueTracker(0)
        for value in values:
            value.add_updater(lambda mob: mob.set_opacity(meter_opacity.get_value()))
        self.add(meters, values)
        self.seq([
            (lambda: [FadeIn(self.servers, lag_ratio=0.08), FadeIn(self.server_note),
                      FadeIn(meters), meter_opacity.animate.set_value(1)], 1.1),
            (lambda: self.meters_to(reads=1250), 1.4),
        ])

    def b01(self):
        self.spokes = self.connections(self.db[1].get_left(), DIM, 1, 1.22)
        self.seq([
            (lambda: [Create(self.spokes, lag_ratio=0.08), FadeIn(self.db)], 0.9),
            (lambda: [self.db[2:6].animate.set_stroke(ORANGE),
                      self.db[6].animate.set_color(ORANGE), *self.meters_to(db=94)], 1.0),
        ])

    def b02(self):
        title = VGroup(
            text("Why the database gets hot", INK, 46, SERIF),
            text("Episode 1 · Part 8", YELLOW, 25, SERIF),
        ).arrange(DOWN, buff=0.26)
        corner = text("Episode 1 · Part 8", GREY, 20, SERIF)
        corner.move_to(point(-6.68 + corner.width / 2, 3.30))
        self.pin(corner)
        self.seq([
            (lambda: [FadeOut(m) for m in (self.spokes, self.db, self.servers, self.server_note)], 0.45),
            (lambda: [Write(title[0]), FadeIn(title[1], shift=UP * 0.15)], 1.05),
            (lambda: [FadeOut(title), FadeIn(corner)], 0.55),
        ])

    def b03(self):
        self.read_lane = self.lane("reads", READ_Y, BLUE)
        self.write_lane = self.lane("writes", WRITE_Y, GREEN)
        self.seq([
            (lambda: [FadeIn(self.servers), FadeIn(self.db)], 0.45),
            (lambda: [Create(self.read_lane[0]), FadeIn(self.read_lane[1])], 0.55),
            (lambda: [Create(self.write_lane[0]), FadeIn(self.write_lane[1])], 0.55),
        ])

    def b04(self):
        dots, flow = self.lane_dots(READ_Y, 23, BLUE)
        self.seq([
            (lambda: [flow, *self.meters_to(reads=2500)], 2.2),
            (lambda: FadeOut(dots), 0.24),
        ])

    def b05(self):
        dots, flow = self.lane_dots(WRITE_Y, 3, GREEN)
        self.seq([(lambda: flow, 1.8), (lambda: FadeOut(dots), 0.24)])

    def b06(self):
        ratio = VGroup(
            VGroup(blocks(30, 0.145, 0.24, BLUE), blocks(1, 0.145, 0.24, GREEN))
            .arrange(RIGHT, buff=0.13),
            mono("30 reads : 1 write", INK, 20),
        ).arrange(DOWN, buff=0.2).move_to(point(0, -2.25))
        self.seq([
            (lambda: FadeIn(ratio[0][0], lag_ratio=0.08), 1.0),
            (lambda: [GrowFromCenter(ratio[0][1]), FadeIn(ratio[1])], 0.45),
        ])
        self.detail = ratio

    def b07(self):
        query = card("messages WHERE to = riya AND time > 10:02", BLUE, 23)
        self.seq([
            (lambda: [FadeOut(m) for m in (self.detail, self.read_lane, self.write_lane,
                                           self.servers, self.db)], 0.45),
            (lambda: FadeIn(query, shift=RIGHT * 0.4), 0.85),
        ])
        self.detail = query

    def b08(self):
        header = mono("messages", TEAL, 19).move_to(point(1.55, 1.83))
        fields = mono("to                 time", GREY, 14).move_to(point(1.55, 1.44))
        self.rows = VGroup(*[
            table_row(name, time, TABLE_Y + 1.08 - i * 0.43)
            for i, (name, time) in enumerate([
                ("dev", "10:02:01"), ("riya", "10:02:02"), ("maya", "10:02:03"),
                ("isha", "10:02:04"), ("riya", "10:02:05"), ("omar", "10:02:06"),
                ("lena", "10:02:07"),
            ])
        ])
        self.row_count = mono("50,000,000", TEAL, 25).move_to(point(1.55, -2.02))
        self.table = VGroup(header, fields, self.rows, self.row_count)
        glimpse = VGroup(*[
            table_row(name, f"10:01:5{i}", TABLE_Y + 1.08 - i * 0.43)
            for i, name in enumerate(("omar", "lena", "dev", "isha", "maya", "riya", "lena"))
        ])
        self.seq([
            (lambda: [FadeOut(self.detail), FadeIn(VGroup(header, fields, self.row_count)),
                      FadeIn(glimpse, scale=0.65), self.zoom_to(point(0, -0.14), width=12.4)], 0.85),
            (lambda: [FadeOut(glimpse, shift=UP * 0.38),
                      FadeIn(self.rows, shift=UP * 0.38, lag_ratio=0.05)], 0.7),
        ])

    def b09(self):
        self.scanner = Rectangle(width=4.1, height=0.39, stroke_color=BLUE,
                                 fill_color=BLUE, fill_opacity=0.12, stroke_width=2)
        self.scanner.move_to(self.rows[0])
        self.seq([
            (lambda: Create(self.scanner), 0.3),
            *[(lambda row=row: self.scanner.animate.move_to(row), 0.28)
              for row in self.rows[1:]],
        ])

    def b10(self):
        self.scan_note = VGroup(mono("full table scan", BLUE, 21),
                                mono("~0.5 s per poll", ORANGE, 24))
        self.scan_note.arrange(DOWN, buff=0.23).move_to(point(-2.95, 0.1))
        self.seq([
            (lambda: [FadeIn(self.scan_note[0]), self.scanner.animate.move_to(self.rows[0])], 0.55),
            (lambda: [Write(self.scan_note[1]), self.scanner.animate.move_to(self.rows[-1])], 1.3),
        ])

    def b11(self):
        crowd = VGroup(*[
            self.scanner.copy().scale(0.37).move_to(point(-4.45 + col * 1.52, 1.28 - row * 0.29))
            for row in range(9) for col in range(3)
        ])
        cores = mono("1,000+ cores?", RED, 26).move_to(point(-2.95, -1.65))
        self.seq([
            (lambda: [FadeOut(self.scan_note), FadeIn(crowd, lag_ratio=0.04)], 1.05),
            (lambda: [FadeIn(cores, scale=0.85), crowd.animate.shift(DOWN * 0.18)], 0.7),
        ])
        self.detail = VGroup(self.table, self.scanner, crowd, cores)

    def b12(self):
        left_page = panel(3.0, 3.25, TEAL).move_to(point(-1.51, 0))
        right_page = panel(3.0, 3.25, TEAL).move_to(point(1.51, 0))
        spine = link(point(0, -1.64), point(0, 1.64), TEAL, 1)
        header = mono("index", TEAL, 20).move_to(point(-1.51, 1.2))
        entries = VGroup(
            mono("Maya → page 31", GREY, 16),
            mono("Riya → page 42", YELLOW, 17),
            mono("Zoe  → page 61", GREY, 16),
        ).arrange(DOWN, buff=0.32).move_to(point(-1.54, 0))
        leaf = mono("page 42", TEAL, 18).move_to(point(1.51, 1.15))
        print_rows = VGroup(*[
            link(point(0.48, 0.7 - i * 0.28), point(2.52 - (i % 3) * 0.24, 0.7 - i * 0.28),
                 GREY, 2) for i in range(6)
        ])
        trace = VMobject(stroke_color=YELLOW, stroke_width=2.5).set_points_as_corners([
            entries[1].get_right() + RIGHT * 0.08, point(0.2, 0), point(0.6, 0.95),
            leaf.get_left() + LEFT * 0.04,
        ])
        self.seq([
            (lambda: [FadeOut(self.detail), FadeIn(VGroup(left_page, right_page, spine)),
                      FadeIn(VGroup(header, entries, leaf, print_rows))], 0.85),
            (lambda: [Create(trace), Indicate(entries[1], color=YELLOW)], 1.0),
        ])
        self.detail = VGroup(left_page, right_page, spine, header, entries, leaf, print_rows, trace)

    def b13(self):
        keys = [("dev  10:02:01", 0), ("isha 10:02:04", 3), ("lena 10:02:07", 6),
                ("maya 10:02:03", 2), ("omar 10:02:06", 5),
                ("riya 10:02:02", 1), ("riya 10:02:05", 4)]
        self.index_column = VGroup(*[
            VGroup(panel(2.48, 0.38, TEAL), mono(key, TEAL, 15))
            .move_to(point(-3.28, 1.08 - i * 0.43))
            for i, (key, _) in enumerate(keys)
        ])
        self.index_heading = mono("(to, time) → row", TEAL, 17).move_to(point(-3.28, 1.8))
        self.pointers = VGroup(*[
            arrow(cell.get_right(), self.rows[row].get_left(), YELLOW if row in (1, 4) else DIM)
            for cell, (_, row) in zip(self.index_column, keys)
        ])
        self.seq([
            (lambda: [FadeOut(self.detail), FadeIn(self.table), FadeIn(self.index_heading)], 0.6),
            (lambda: FadeIn(self.index_column, lag_ratio=0.12), 0.75),
            (lambda: Create(self.pointers, lag_ratio=0.12), 0.85),
        ])

    def b14(self):
        self.root = index_page(3.35, 0.5, TEAL, -2.3, 1.66)
        self.middle = VGroup(*[index_page(1.0, 0.42, TEAL, x, 0.63)
                               for x in (-4.0, -2.6, -1.2)])
        self.leaves = VGroup(*[index_page(0.58, 0.36, TEAL, x, -0.52)
                               for x in (-4.4, -3.65, -2.95, -2.24, -1.5, -0.8)])
        self.upper_edges = VGroup(*[link(self.root.get_bottom(), node.get_top(), DIM)
                                    for node in self.middle])
        self.lower_edges = VGroup(*[link(self.middle[i // 2].get_bottom(), node.get_top(), DIM)
                                    for i, node in enumerate(self.leaves)])
        self.tree = VGroup(self.upper_edges, self.lower_edges, self.root, self.middle, self.leaves)
        self.seq([
            (lambda: [FadeOut(self.index_heading), FadeOut(self.pointers),
                      self.index_column.animate.scale(0.35).move_to(self.root)], 0.63),
            (lambda: [FadeOut(self.index_column), GrowFromCenter(self.root)], 0.35),
            (lambda: [Create(self.upper_edges), FadeIn(self.middle, lag_ratio=0.1)], 0.5),
            (lambda: [Create(self.lower_edges), FadeIn(self.leaves, lag_ratio=0.1)], 0.55),
        ])

    def b15(self):
        self.slots = blocks(12, 0.19, 0.21, TEAL, gap=0.065).move_to(self.root)
        self.range = mono("q–s", YELLOW, 15).next_to(self.slots[9], UP, buff=0.18)
        self.fanout = mono("~500 entries / page", GREY, 16).move_to(point(-2.6, -1.22))
        self.seq([
            (lambda: [FadeIn(self.slots, lag_ratio=0.08), FadeIn(self.fanout)], 0.7),
            (lambda: [self.slots[9].animate.set_fill(YELLOW), FadeIn(self.range)], 0.55),
        ])

    def b16(self):
        edges = VGroup(*[arrow(self.leaves[4].get_right(), self.rows[i].get_left(), YELLOW)
                         for i in (1, 4)])
        capacity = mono("500 × 500 × 500 = 125 million", TEAL, 16).move_to(point(-2.66, -1.73))
        self.seq([
            (lambda: [self.upper_edges[2].animate.set_stroke(YELLOW),
                      self.middle[2].animate.set_stroke(YELLOW)], 0.55),
            (lambda: [self.lower_edges[4].animate.set_stroke(YELLOW),
                      self.leaves[4].animate.set_stroke(YELLOW)], 0.55),
            (lambda: [Create(edges), self.rows[1][0].animate.set_stroke(YELLOW),
                      self.rows[4][0].animate.set_stroke(YELLOW), Write(capacity)], 0.95),
        ])
        self.tree_notes = VGroup(self.slots, self.range, self.fanout, capacity, edges)

    def b17(self):
        strike = link(self.row_count.get_left(), self.row_count.get_right(), RED, 3)
        pages = mono("pages read: 4", YELLOW, 22).move_to(point(1.55, -2.55))
        self.seq([
            (lambda: [Create(strike), FadeIn(pages, scale=1.15)], 0.65),
            (lambda: Indicate(pages, color=YELLOW, scale_factor=1.12), 0.6),
        ])
        self.detail = VGroup(self.tree, self.tree_notes, self.table, strike, pages)

    def b18(self):
        question = text("?", YELLOW, 52, SERIF).move_to(point(3.54, -2.45))
        self.seq([
            (lambda: [VGroup(self.tree, self.tree_notes, self.table).animate.set_opacity(0.23),
                      GrowFromCenter(question)], 0.8),
        ])
        self.detail.add(question)

    def b19(self):
        def timing_bar(name, time, y, w, color):
            caption = mono(name, INK, 19).move_to(point(-4.1, y))
            bar = Rectangle(width=w, height=0.26, stroke_width=0, fill_color=color,
                            fill_opacity=1).move_to(point(-2.65 + w / 2, y))
            value = mono(time, color, 19).move_to(point(3.72, y))
            return VGroup(caption, bar, value)

        self.memory_bar = timing_bar("memory", "~0.0001 ms", 1.25, 0.055, TEAL)
        self.ssd_bar = timing_bar("SSD", "~0.1 ms", 0.12, 5.25, ORANGE)
        self.disk_bar = timing_bar("spinning disk", "~10 ms", -1.01, 5.25, RED)
        slashes = VGroup(*[
            link(point(x, -0.1), point(x + 0.22, 0.34), PANEL, 5) for x in (0.92, 1.13)
        ])
        self.speed = mono("1,000×", ORANGE, 17).move_to(point(1.83, 0.55))
        self.seq([
            (lambda: [FadeOut(self.detail), self.zoom_reset(), FadeIn(self.memory_bar)], 0.7),
            (lambda: [FadeIn(self.ssd_bar), Create(slashes), FadeIn(self.speed)], 1.0),
        ])
        self.detail = VGroup(self.memory_bar, self.ssd_bar, slashes, self.speed)

    def b20(self):
        off_chart = arrow(point(2.2, -1.01), point(6.65, -1.01), RED, 2.4)
        self.disk_bar[2].move_to(point(3.72, -1.47))
        self.seq([(lambda: [FadeIn(self.disk_bar), Create(off_chart)], 1.05)])
        self.detail.add(self.disk_bar, off_chart)

    def b21(self):
        # The same page geometry comes back with colors indicating residency.
        self.cached_tree = self.tree.copy().set_opacity(1)
        edges_up, edges_down, root, middle, leaves = self.cached_tree
        for page in (root, *middle, *leaves):
            page.set_fill(PANEL, opacity=1).set_stroke(DIM, opacity=1)
        edges_up.set_stroke(DIM, opacity=1)
        edges_down.set_stroke(DIM, opacity=1)
        memory_key = mono("in memory", TEAL, 19).move_to(point(2.3, 1.4))
        disk_key = mono("on disk", GREY, 19).move_to(point(2.3, -0.52))
        self.seq([
            (lambda: [FadeOut(self.detail), FadeIn(self.cached_tree)], 0.55),
            (lambda: [root.animate.set_stroke(TEAL, width=3), edges_up.animate.set_stroke(TEAL),
                      *[node.animate.set_stroke(TEAL, width=3) for node in middle],
                      FadeIn(memory_key)], 0.65),
            (lambda: [*[leaves[i].animate.set_stroke(TEAL, width=3) for i in (1, 3, 4)],
                      FadeIn(disk_key)], 0.55),
        ])
        self.detail = VGroup(self.cached_tree, memory_key, disk_key)

    def memory_view(self, crowded):
        memory = panel(4.65, 2.40, TEAL).move_to(point(-1.95, 0))
        heading = mono("database memory", TEAL, 19).move_to(point(-1.95, 0.89))
        disk = cylinder("on disk", GREY, w=1.38, h=0.9).move_to(point(2.85, 0.16))
        used_width = 2.04 if crowded else 0.62
        reserved = Rectangle(width=used_width, height=1.42, stroke_width=0,
                             fill_color=DIM, fill_opacity=0.73)
        reserved.move_to(point(0.17 - used_width / 2, -0.21))
        pages = VGroup(*[
            index_page(0.39, 0.37, TEAL, -3.8 + col * 0.46, 0.16 - row * 0.66)
            for row in range(2) for col in range(4 if crowded else 7)
        ])
        disk_pages = VGroup(*[index_page(0.31, 0.29, GREY, 2.03 + i * 0.36, -1.15)
                              for i in range(7 if crowded else 3)])
        return VGroup(memory, heading, disk, reserved, pages, disk_pages)

    def b22(self):
        view = self.memory_view(crowded=False)
        self.seq([
            (lambda: [FadeOut(self.detail), FadeIn(VGroup(*view[:3]))], 0.6),
            (lambda: [FadeIn(view[4], lag_ratio=0.1, shift=UP * 0.1), FadeIn(view[5])], 1.25),
        ])
        self.detail = VGroup(*view[:3], view[4], view[5])

    def b23(self):
        self.write = card("new message", GREEN, 20).move_to(point(-3.75, 0))
        table = VGroup(panel(1.65, 0.48, TEAL), mono("table", TEAL, 17)).move_to(point(2.85, 1.68))
        trees = VGroup()
        for k in range(3):
            y = 0.65 - k * 1.05
            root = index_page(0.46, 0.24, TEAL, 2.15, y)
            nodes = VGroup(*[index_page(0.29, 0.18, TEAL, x, y - 0.42)
                             for x in (1.78, 2.15, 2.52)])
            branches = VGroup(*[link(root.get_bottom(), node.get_top(), TEAL) for node in nodes])
            name = mono(f"index {k + 1}", TEAL, 16).move_to(point(3.52, y - 0.16))
            trees.add(VGroup(branches, root, nodes, name))
        self.write_arrows = VGroup(*[
            arrow(self.write.get_right(), target, GREEN) for target in
            [table.get_left(), *[tree[1].get_left() for tree in trees]]
        ])
        self.seq([
            (lambda: [FadeOut(self.detail), FadeIn(self.write)], 0.5),
            (lambda: [Create(self.write_arrows, lag_ratio=0.22), FadeIn(table),
                      FadeIn(trees, lag_ratio=0.22)], 1.15),
        ])
        self.write_table, self.write_indexes = table, trees

    def b24(self):
        note = mono("not searched → no index", GREY, 19).move_to(point(1.65, -2.12))
        self.seq([
            (lambda: [FadeOut(self.write_indexes[1:]), FadeOut(self.write_arrows[2:])], 0.7),
            (lambda: [Write(note), Indicate(self.write_indexes[0], color=GREEN)], 0.8),
        ])
        self.detail = VGroup(self.write, self.write_table, self.write_indexes[0],
                             *self.write_arrows[:2], note)

    def b25(self):
        title = mono("EXPLAIN", YELLOW, 25).move_to(point(0, 1.75))
        plans = VGroup(*[
            VGroup(panel(8.85, 0.7, color), mono(plan, color, 22)).move_to(point(0, y))
            for plan, color, y in [
                ("Seq Scan on messages", RED, 0.56),
                ("Index Scan using messages_to_time", GREEN, -0.53),
            ]
        ])
        self.seq([
            (lambda: [FadeOut(self.detail), Write(title)], 0.55),
            (lambda: FadeIn(plans[0], shift=RIGHT * 0.28), 0.55),
            (lambda: FadeIn(plans[1], shift=RIGHT * 0.28), 0.55),
        ])
        self.detail = VGroup(title, plans)

    def b26(self):
        poll = card("Riya's poll", BLUE, 22).move_to(point(-3.95, 0))
        chats = VGroup(*[
            VGroup(panel(0.53, 0.32, BLUE), mono(str(i + 1), BLUE, 14))
            .move_to(point(0.7 + i % 5 * 0.79, 1.25 - i // 5 * 0.60))
            for i in range(20)
        ])
        names = card("names", TEAL, 16).move_to(point(2.28, -1.43))
        spokes = VGroup(*[arrow(poll.get_right(), box.get_left(), DIM, 1)
                          for box in (*chats, names)])
        self.seq([
            (lambda: [FadeOut(self.detail), FadeIn(poll)], 0.5),
            (lambda: [Create(spokes, lag_ratio=0.08), FadeIn(chats, lag_ratio=0.08),
                      FadeIn(names)], 1.3),
        ])
        self.detail = VGroup(spokes, chats, names, poll)

    def b27(self):
        bar = blocks(3, 1.9, 0.35, BLUE, gap=0.1)
        one_poll = mono("one poll", BLUE, 22).next_to(bar, UP, buff=0.28)
        timing = mono("3 ms", YELLOW, 28).next_to(bar, DOWN, buff=0.27)
        self.seq([
            (lambda: [FadeOut(self.detail), FadeIn(one_poll)], 0.5),
            (lambda: [FadeIn(bar, lag_ratio=0.32, shift=RIGHT * 0.18), Write(timing)], 1.0),
        ])
        self.detail = VGroup(bar, one_poll, timing)

    def b28(self):
        self.cpu_math = mono("2,500 × 3 ms = 7.5 s of work / second", INK, 26)
        self.seq([(lambda: [FadeOut(self.detail), Write(self.cpu_math)], 1.5)])

    def b29(self):
        origin = point(-5.98, -1.13)
        width = 3.15
        axes = VGroup(arrow(origin, origin + RIGHT * width, DIM),
                      arrow(origin, origin + UP * 2.62, DIM))

        def curve_at(load):
            # Part 2's single-worker curve, scaled to fit the thumbnail.
            return origin + RIGHT * (width * load) + UP * (0.13 + 0.061 * load / (1 - load))

        curve = VMobject(stroke_color=ORANGE, stroke_width=2.6).set_points_smoothly([
            curve_at(load) for load in np.linspace(0, 0.975, 60)
        ])
        dot = Dot(curve_at(7.5 / 8), color=YELLOW, radius=0.073)
        cliff = VGroup(mono("wait", GREY, 15).move_to(point(-5.69, 1.73)),
                       mono("load →", GREY, 15).move_to(point(-4.53, -1.48)),
                       mono("100%", GREY, 14).move_to(point(-2.83, -1.48)))
        load = mono("7.5 / 8 cores", ORANGE, 22).move_to(point(1.7, -1.52))
        self.seq([
            (lambda: [FadeOut(self.cpu_math), FadeIn(self.servers), FadeIn(self.db)], 0.5),
            (lambda: [Create(axes), Create(curve), FadeIn(cliff)], 0.85),
            (lambda: [GrowFromCenter(dot), FadeIn(load),
                      Indicate(self.meter_frames[2], color=ORANGE, scale_factor=1.02)], 0.65),
        ])
        self.detail = VGroup(axes, curve, cliff, dot, load)

    def b30(self):
        self.unpooled = self.connections(self.db[1].get_left(), DIM, 20, 1.46)
        count = mono("240 connections", ORANGE, 21).move_to(point(1.95, -1.78))
        self.seq([
            (lambda: [FadeOut(self.detail), Create(self.unpooled, lag_ratio=0.012)], 1.15),
            (lambda: Write(count), 0.5),
        ])
        self.detail = VGroup(self.unpooled, count)

    def b31(self):
        normal = self.memory_view(crowded=False)
        crowded = self.memory_view(crowded=True)
        reserved = crowded[3]
        small = reserved.copy().stretch_to_fit_width(0.04).align_to(reserved, RIGHT)
        label = VGroup(mono("connections", INK, 15), mono("2.4 GB", ORANGE, 19))
        label.arrange(DOWN, buff=0.17).move_to(reserved)
        evicted = [normal[4][i] for i in (4, 5, 6, 11, 12, 13)]
        self.seq([
            (lambda: [FadeOut(self.detail), FadeOut(self.servers), FadeOut(self.db),
                      FadeIn(VGroup(*normal[:3], normal[4], normal[5]))], 0.6),
            (lambda: [Transform(small, reserved), *[
                Transform(page, disk_page.copy()) for page, disk_page in zip(evicted, crowded[5])
            ]], 1.15),
            (lambda: [FadeOut(VGroup(*evicted)), FadeOut(normal[5]), FadeIn(crowded[5]),
                      FadeIn(label)], 0.45),
        ])
        retained = VGroup(*(page for page in normal[4] if page not in evicted))
        self.detail = VGroup(*normal[:3], small, retained, crowded[5], label)

    def b32(self):
        cores = VGroup(*[panel(0.57, 0.53, ORANGE).move_to(point(2.7 + i % 2 * 0.8, 1.2 - i // 2 * 0.8))
                         for i in range(8)])
        threads = VGroup(*[
            link(point(-3.95, 1.55 - i * 0.078),
                 cores[i % 8].get_left() + UP * ((i // 8 - 2) * 0.075), GREY, 0.9)
            for i in range(40)
        ])
        slots = mono("8 cores", ORANGE, 20).move_to(point(3.1, -1.7))
        self.seq([
            (lambda: [FadeOut(self.detail), FadeIn(cores), FadeIn(slots)], 0.5),
            (lambda: Create(threads, lag_ratio=0.02), 0.75),
            (lambda: threads.animate.stretch(0.82, dim=1), 0.36),
            (lambda: threads.animate.stretch(1.22, dim=1), 0.36),
        ])
        self.detail = VGroup(threads, cores, slots)

    def b33(self):
        self.pool = VGroup(panel(1.14, 0.76, YELLOW), mono("pooler", YELLOW, 15)).move_to(POOL)
        incoming = self.connections(self.pool[0].get_left(), DIM, 20, 0.58)
        outgoing = VGroup(*[
            link(self.pool[0].get_right() + UP * ((i - 19.5) * 0.014),
                 self.db[1].get_left() + UP * ((i - 19.5) * 0.025), TEAL, 0.84)
            for i in range(40)
        ])
        counts = VGroup(mono("240 in", GREY, 17).move_to(point(0.37, -1.55)),
                        mono("~40 out", TEAL, 17).move_to(point(2.55, -1.55)))
        self.seq([
            (lambda: [FadeOut(self.detail), FadeIn(self.servers), FadeIn(self.db),
                      GrowFromCenter(self.pool)], 0.52),
            (lambda: [Create(incoming, lag_ratio=0.01), FadeIn(counts[0])], 0.7),
            (lambda: [Create(outgoing, lag_ratio=0.025), FadeIn(counts[1])], 0.65),
        ])
        self.pool_wires = VGroup(incoming, outgoing)
        self.detail = counts

    def b34(self):
        crowded = self.memory_view(crowded=True)
        normal = self.memory_view(crowded=False)
        restored = VGroup(*[normal[4][i] for i in (4, 5, 6, 11, 12, 13)])
        moving = VGroup(*[page.copy() for page in crowded[5][:6]])
        self.seq([
            (lambda: [FadeOut(m) for m in (self.detail, self.db, self.servers,
                                           self.pool, self.pool_wires)], 0.43),
            (lambda: FadeIn(crowded), 0.55),
            (lambda: [Transform(crowded[3], normal[3]), FadeOut(crowded[5]),
                      FadeIn(normal[5]), *[Transform(a, b) for a, b in zip(moving, restored)]], 1.2),
        ])
        self.detail = VGroup(*crowded[:5], moving, normal[5])

    def b35(self):
        glass = VGroup(Circle(radius=0.34, color=YELLOW, stroke_width=2.4),
                       link(point(0.24, -0.24), point(0.57, -0.57), YELLOW, 3))
        glass.move_to(point(2.05, READ_Y + 0.07))
        stage = VGroup(self.servers, self.db, self.read_lane, self.write_lane)
        self.seq([
            (lambda: [FadeOut(self.detail), FadeIn(stage)], 0.55),
            (lambda: [FadeIn(glass, shift=LEFT * 0.45),
                      Indicate(self.meter_frames[2], color=ORANGE, scale_factor=1.02)], 0.8),
        ])
        self.detail = VGroup(stage, glass)

    def b36(self):
        polls = VGroup(*[
            card("1 new" if i == 7 else "nothing new", BLUE if i == 7 else GREY, 16)
            .move_to(point(-4.34 + i % 5 * 2.17, 1.15 - i // 5 * 0.75))
            for i in range(15)
        ])
        name = mono("Riya · 15 polls / minute", BLUE, 21).move_to(point(0, 1.94))
        self.seq([
            (lambda: [FadeOut(self.detail), FadeIn(name)], 0.45),
            (lambda: FadeIn(polls, lag_ratio=0.1, shift=UP * 0.12), 1.6),
            (lambda: Indicate(polls[7], color=BLUE, scale_factor=1.12), 0.55),
        ])
        self.detail = VGroup(name, polls)

    def b37(self):
        page = VGroup(panel(2.0, 1.25, YELLOW), mono("group chat", YELLOW, 19)).move_to(point(3.3, 0))
        reads = VGroup(*[
            arrow(point(-5.6 + (i % 8) * 0.53, (i // 8 - 12) * 0.173),
                  point(2.27, (i // 8 - 12) * 0.043), BLUE, 0.65)
            for i in range(200)
        ])
        self.seq([
            (lambda: [FadeOut(self.detail), GrowFromCenter(page)], 0.5),
            (lambda: Create(reads, lag_ratio=0.013), 1.45),
            (lambda: Indicate(page, color=YELLOW, scale_factor=1.05), 0.6),
        ])
        self.detail = VGroup(reads, page)

    def recap(self, number, label, color, y):
        return VGroup(badge(number, color), mono(label, color, 21)).arrange(RIGHT, buff=0.2) \
            .move_to(point(-3.8, y), aligned_edge=LEFT)

    def b38(self):
        first = self.recap(1, "30 reads : 1 write", BLUE, 1.4)
        self.seq([(lambda: [FadeOut(self.detail), FadeIn(first, shift=RIGHT * 0.25)], 0.7)])
        self.detail = VGroup(first)

    def b39(self):
        second = self.recap(2, "sorted index tree", TEAL, 0.53)
        self.seq([(lambda: FadeIn(second, shift=RIGHT * 0.25), 0.7)])
        self.detail.add(second)

    def b40(self):
        third = self.recap(3, "hot pages in memory", YELLOW, -0.34)
        fourth = self.recap(4, "share connections", GREEN, -1.21)
        self.seq([
            (lambda: FadeIn(third, shift=RIGHT * 0.25), 0.7),
            (lambda: FadeIn(fourth, shift=RIGHT * 0.25), 0.7),
        ])
        self.detail.add(third, fourth)

    def b41(self):
        cache = cache_box().move_to(point(5.75, 0))
        title = text("Next · Part 9", INK, 36, SERIF)
        title.move_to(point(0, -2.47))
        self.seq([
            (lambda: [FadeOut(self.detail), FadeIn(self.servers), FadeIn(self.db),
                      FadeIn(self.pool), FadeIn(self.pool_wires)], 0.55),
            (lambda: GrowFromCenter(cache), 0.65),
            (lambda: [Write(title), Indicate(cache, color=YELLOW, scale_factor=1.08)], 0.85),
        ])
