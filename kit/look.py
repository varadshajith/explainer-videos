"""Colors, fonts and screen zones. Change the look here, never inside a scene."""
from manim import config

BG = "#000000"        # pitch black background
INK = "#eef1f4"       # main text
DIM = "#5c6670"       # idle lines
GREY = "#8a949e"      # secondary labels
PANEL = "#0e1318"     # fill inside boxes
BLUE = "#4aa3ff"      # servers, clients
TEAL = "#2ec4b6"      # databases, data
PURPLE = "#a78bfa"    # state, sessions
YELLOW = "#ffd23f"    # requests, load balancer, highlights
ORANGE = "#ff9f43"    # warning
GREEN = "#3ddc84"     # healthy
RED = "#ff5252"       # broken

SERIF = "DejaVu Serif"     # titles
MONO = "DejaVu Sans Mono"  # numbers, HTTP, code

# Screen is 14.22 x 8 units, center (0, 0).
SUB_Y = -3.62     # subtitle line (kit draws it; keep this strip empty)
METER_Y = 3.3     # meter row (top right)
SAFE_X = 6.9      # keep everything inside |x| <= SAFE_X
SAFE_TOP = 3.75   # and y <= SAFE_TOP
SAFE_BOTTOM = -3.2  # and y >= SAFE_BOTTOM (below this is the subtitle strip)

config.background_color = BG
