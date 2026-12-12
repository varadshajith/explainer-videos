"""Thin neon-line icons. Each returns a VGroup; index notes say which part is which.

phone(name):            [0]=body [1]=screen rows [2]=name
server(name, color):    [0]=racks [1]=lights [2]=slots [3]=name
cylinder(name, color):  [1]=body center, [5]=top ellipse, [3]=sides, [6]=name
cache_box():            cylinder parts + bolt
load_balancer():        [0]=hexagon [1]=fork [2]=name
store_box(name, color): [0]=box [1]=text
card(text, color):      filled pill, use for requests/messages in flight
badge(n, color):        numbered square
crowd(center, n):       dots = many users
link(a, b):             plain or dashed line
cross(target):          big red X over a mobject
"""
import numpy as np
from manim import (
    DOWN, LEFT, RIGHT, UP, DashedLine, Dot, Ellipse, Line, Polygon, Rectangle,
    RegularPolygon, RoundedRectangle, Text, VGroup,
)

from kit.look import BLUE, DIM, GREEN, GREY, INK, MONO, PANEL, PURPLE, RED, YELLOW


_TEXT_CACHE = {}


def text(s, color=INK, size=20, font=None, weight=None):
    """Cached Text: building a Text is slow (font layout), copying one is fast.
    Use this for text that is redrawn every frame (live counters, labels in always_redraw)."""
    key = (s, str(color), size, font, weight)
    t = _TEXT_CACHE.get(key)
    if t is None:
        kw = {}
        if font:
            kw["font"] = font
        if weight:
            kw["weight"] = weight
        t = Text(s, font_size=size, color=color, **kw)
        if len(_TEXT_CACHE) > 4000:
            _TEXT_CACHE.clear()
        _TEXT_CACHE[key] = t
    return t.copy()


def label(s, color=GREY, size=20, font=None):
    return text(s, color, size, font)


def mono(s, color=INK, size=18):
    return text(s, color, size, MONO)


def phone(name, scale=1.0):
    body = RoundedRectangle(corner_radius=0.18, width=0.95, height=1.6, stroke_color=INK,
                            stroke_width=2.5, fill_color=PANEL, fill_opacity=1)
    rows = VGroup(*[
        RoundedRectangle(corner_radius=0.04, width=0.65, height=0.16, stroke_width=0,
                         fill_color=c, fill_opacity=0.9)
        for c in (BLUE, "#2a333c", BLUE, "#2a333c")
    ]).arrange(DOWN, buff=0.09).move_to(body).shift(UP * 0.05)
    rows[1].shift(RIGHT * 0.1)
    rows[3].shift(RIGHT * 0.1)
    name_t = label(name, INK, 20).next_to(body, DOWN, buff=0.12)
    return VGroup(body, rows, name_t).scale(scale)


def server(name="server", color=BLUE):
    racks = VGroup(*[
        RoundedRectangle(corner_radius=0.06, width=1.5, height=0.3, stroke_color=color,
                         stroke_width=2.5, fill_color=PANEL, fill_opacity=1)
        for _ in range(3)
    ]).arrange(DOWN, buff=0.06)
    lights = VGroup(*[Dot(r.get_right() + LEFT * 0.2, radius=0.045, color=GREEN) for r in racks])
    slots = VGroup(*[Line(r.get_left() + RIGHT * 0.18, r.get_left() + RIGHT * 0.75,
                          stroke_color=DIM, stroke_width=2) for r in racks])
    name_t = label(name, color, 18).next_to(racks, UP, buff=0.1)
    return VGroup(racks, lights, slots, name_t)


def cylinder(name, color, w=1.15, h=1.0, rings=2):
    top = Ellipse(width=w, height=0.3, stroke_color=color, stroke_width=2.5,
                  fill_color=PANEL, fill_opacity=1).shift(UP * h / 2)
    body = Rectangle(width=w, height=h, stroke_width=0, fill_color=PANEL, fill_opacity=1)
    sides = VGroup(Line(body.get_corner(UP + LEFT), body.get_corner(DOWN + LEFT)),
                   Line(body.get_corner(UP + RIGHT), body.get_corner(DOWN + RIGHT)))
    sides.set_stroke(color, 2.5)
    bottom = Ellipse(width=w, height=0.3, stroke_color=color, stroke_width=2.5).shift(DOWN * h / 2)
    bottom_fill = Ellipse(width=w, height=0.3, stroke_width=0, fill_color=PANEL,
                          fill_opacity=1).shift(DOWN * h / 2)
    ring = VGroup(*[
        Ellipse(width=w, height=0.3, stroke_color=color, stroke_width=1.5, stroke_opacity=0.5)
        .shift(UP * (h / 2 - (k + 1) * h / (rings + 1)))
        for k in range(rings)
    ])
    name_t = label(name, color, 18).next_to(bottom, DOWN, buff=0.12)
    return VGroup(bottom_fill, body, bottom, sides, ring, top, name_t)


def bolt(color=YELLOW, s=0.22):
    pts = [(-0.2, 1), (0.45, 1), (0.05, 0.15), (0.5, 0.15), (-0.35, -1), (0, -0.1), (-0.45, -0.1)]
    return Polygon(*[np.array([x * s, y * s, 0]) for x, y in pts], stroke_width=0,
                   fill_color=color, fill_opacity=1)


def cache_box():
    c = cylinder("cache", YELLOW, w=1.0, h=0.75, rings=1)
    b = bolt().move_to(c[1])
    return VGroup(*c, b)


def load_balancer():
    hexa = RegularPolygon(6, stroke_color=YELLOW, stroke_width=3, fill_color=PANEL,
                          fill_opacity=1).scale(0.55)
    c = hexa.get_center()
    fork = VGroup(
        Line(c + LEFT * 0.25, c + RIGHT * 0.02),
        Line(c + RIGHT * 0.02, c + RIGHT * 0.25 + UP * 0.18),
        Line(c + RIGHT * 0.02, c + RIGHT * 0.25),
        Line(c + RIGHT * 0.02, c + RIGHT * 0.25 + DOWN * 0.18),
    ).set_stroke(YELLOW, 3)
    name_t = label("load balancer", YELLOW, 18).next_to(hexa, DOWN, buff=0.12)
    return VGroup(hexa, fork, name_t)


def store_box(name, color=PURPLE):
    box = RoundedRectangle(corner_radius=0.1, width=1.5, height=0.62, stroke_color=color,
                           stroke_width=2.5, fill_color=PANEL, fill_opacity=1)
    t = mono(name, color, 17).move_to(box)
    return VGroup(box, t)


def card(text, color, size=16):
    t = mono(text, "#0b0f13", size)
    box = RoundedRectangle(corner_radius=0.08, width=t.width + 0.26, height=t.height + 0.2,
                           stroke_width=0, fill_color=color, fill_opacity=1)
    return VGroup(box, t.move_to(box))


def badge(n, color=YELLOW):
    c = RoundedRectangle(corner_radius=0.17, width=0.34, height=0.34, stroke_color=color,
                         stroke_width=2, fill_color=PANEL, fill_opacity=1)
    return VGroup(c, mono(str(n), color, 16).move_to(c))


def crowd(center, n=60, radius=0.75, seed=3, color=INK):
    rng = np.random.default_rng(seed)
    pts = []
    while len(pts) < n:
        p = rng.uniform(-1, 1, 2)
        if p @ p <= 1:
            pts.append(p)
    return VGroup(*[Dot(center + np.array([x * radius, y * radius * 1.2, 0]), radius=0.035,
                        color=color) for x, y in pts])


def link(a, b, color=DIM, width=2.5, dashed=False):
    cls = DashedLine if dashed else Line
    kw = {"dash_length": 0.1} if dashed else {}
    return cls(a, b, stroke_color=color, stroke_width=width, **kw)



def cross(target=None, size=0.55, color=RED, width=8):
    x = VGroup(Line(UP + LEFT, DOWN + RIGHT), Line(UP + RIGHT, DOWN + LEFT)).scale(size)
    x.set_stroke(color, width)
    if target is not None:
        x.move_to(target)
    return x
