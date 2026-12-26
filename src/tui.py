# Tama-chan's TUI file.
# Opened by typing `tama` with no arguments
#
# Map of this file (top to bottom) so future me doesn't have to go insane :3
#
#   1. settings        numbers i may want to tweak
#   2. theme + keys    colors and key bindings
#   3. animations      faces, frames, animations, which one to play
#   4. decorations     seasonal ASCII strips (Christmas example)
#   5. drawing helpers put(), gauge(), header()
#   6. regions         one draw function per area of the screen
#   7. layout          where every region goes (wide and compact)
#   8. window frame    outer border, dividers, footer
#   9. glue + loop     running commands, state refresh, main loop

import contextlib
import curses
import datetime
import io
import locale
import os
import textwrap
import time
from types import SimpleNamespace

import achievements
import art
import pet
from state import load_state
from main import VERSION

try:
    locale.setlocale(locale.LC_ALL, "")
except locale.Error:
    pass


# ====================================================================
# 1. settings
# ====================================================================

HUNGRY_AT = 70
CANDY_MAX = 64
GIFT_MAX = 8
REACTION_SECONDS = 3     # how long the face of an action stays before she goes back to idle
FRAME_MS = 100           # screen is redrawn every 100 ms 
STATE_REFRESH = 0.5      # the save file is re-read at most every 0.5 s
LOG_LIMIT = 50           # dialogue messages kept in memory

MIN_H, MIN_W = 20, 60    # smaller than this -> "terminal too small" message
WIDE_MIN_W = 96          # from this width on: 3 columns, below: 2 columns

ANIM_W, ANIM_H = 26, 8   # frames are always drawn on this area.
DECOR_H = 2              # rows of the decoration strip above the animation area
DIALOGUE_MIN_H = 5       # rows of the dialogue area (header included) in the smallest terminal
STATS_H = 8              # rows of the stats area (header + 4 gauges + gifts + blank + status)


# ====================================================================
# 2. theme + keys
# ====================================================================

# name -> (256-color number, fallback for 8-color terminals)
THEME = {
    "good":   (curses.COLOR_GREEN,  curses.COLOR_GREEN),
    "warn":   (curses.COLOR_YELLOW, curses.COLOR_YELLOW),
    "bad":    (curses.COLOR_RED,    curses.COLOR_RED),
    "accent": (213,                 curses.COLOR_MAGENTA),
    "dim":    (curses.COLOR_CYAN,   curses.COLOR_CYAN),
}
PAIRS = {name: i for i, name in enumerate(THEME, start=1)}


def init_colors():
    if not curses.has_colors():
        return
    curses.start_color()
    try:
        curses.use_default_colors()               # keep the terminal's own background
        background = -1
    except curses.error:                          # very old terminals -> plain black instead
        background = curses.COLOR_BLACK
    for name, (big, small) in THEME.items():
        curses.init_pair(PAIRS[name], big if curses.COLORS >= 256 else small, background)


# footer and key handling are both defined here
KEYS = [
    ("f", "feed"), ("p", "pet"), ("l", "play"), ("s", "sleep"),
    ("k", "poke"), ("h", "hug"), ("g", "gifts"), ("o", "fortune"),
    ("w", "wake")
]
COMMAND_FOR_KEY = {ord(key): command for key, command in KEYS}

DECORATIONS = [
    {
        "name": "newyear",
        "season": ((12, 25), (1, 15)),     # (month, day)
        "color": "good",
        "delay": 0.8,
        "frames": [
            ["~ ' o ~ . * ", " . * ~ ' o ~ "],
            ["' o ~ . * ~ ", " * ~ ' o ~ . "],
        ],
        "confetti": True,
        "hat": True,
    },
]


def season_active(season, today):
    start, end = season
    now = (today.month, today.day)
    if start <= end:
        return start <= now <= end
    return now >= start or now <= end


def active_decoration(today):
    forced = os.environ.get("TAMA_SEASON")
    for deco in DECORATIONS:
        active = (forced == deco["name"]) if forced is not None else season_active(deco["season"], today)
        if active:
            return deco
    return None

# ====================================================================
# 3. animations
# ====================================================================

def load_faces():
    faces = {name: [line.rstrip() for line in text.splitlines() if line.strip()]
             for name, text in art.ART.items()}
    indent = min(len(line) - len(line.lstrip()) for lines in faces.values() for line in lines)
    return {name: [line[indent:] for line in lines] for name, lines in faces.items()}


FACES = load_faces()
SPRITE_W = max(len(line) for lines in FACES.values() for line in lines)
SPRITE_H = max(len(lines) for lines in FACES.values())
SPRITE_ROW = ANIM_H - SPRITE_H - 1          # top row of the sprite
SPRITE_COL = (ANIM_W - SPRITE_W) // 2       # left column of the sprite


def anim(delay, *frames):
    # X seconds per frame, looping over the frames.
    return {"delay": delay, "frames": list(frames)}


def make_frame(face, *extras, dy=0):
    """Build one frame: a face from art.py plus optional extra bits of text.
    extras are (row, col, text), positioned relative to the top-left corner of the
    sprite (negative row = above her, negative col = left of her).
    dy moves the whole sprite (dy=-1 is a hop). Spaces are transparent."""

    canvas = [[" "] * ANIM_W for _ in range(ANIM_H)]
    sprite = [(i, 0, line) for i, line in enumerate(FACES[face])]
    hat = [(-2, 3, "*"), (-1, 2, "/_\\")] if (_deco and _deco.get("hat")) else []

    for row, col, text in sprite + hat + list(extras):          # extras are drawn over the face
        for i, char in enumerate(text):
            y, x = SPRITE_ROW + dy + row, SPRITE_COL + col + i
            if char != " " and 0 <= y < ANIM_H and 0 <= x < ANIM_W:
                canvas[y][x] = char
    return ["".join(line) for line in canvas]

_deco = active_decoration(datetime.date.today())

ANIMATIONS = {
    "idle": anim(0.4, *[make_frame("normal")] * 6, make_frame("sleepy")),    # blinks
    "sleeping": anim(0.8,
        make_frame("sleepy"),
        make_frame("sleepy", (-1, 10, "z")),
        make_frame("sleepy", (-1, 10, "z"), (-2, 12, "Z")),
        make_frame("sleepy", (-2, 12, "Z"), (-3, 14, "z")),
    ),
    "hungry": anim(0.8,
        make_frame("sad"),
        make_frame("sad", (2, 8, "grr..")),
    ),

    # reaction animations (named after the face the action printed in pet.py)
    "happy": anim(0.35,
        make_frame("happy"),
        make_frame("happy", (-1, 9, "*"), dy=-1),
    ),
    "loved": anim(0.5,
        make_frame("loved", (-1, 9, "♡")),
        make_frame("loved", (-2, 11, "♡"), (-1, 3, "♡")),
        make_frame("loved", (-3, 9, "♡"), (-2, 2, "♡")),
    ),
    "excited": anim(0.3,
        make_frame("excited"),
        make_frame("excited", (-1, 4, "+"), (1, -3, "*"), dy=-1),
    ),
    "annoyed": anim(0.25,
        make_frame("annoyed"),
        make_frame("annoyed", (0, 8, "#")),
        make_frame("annoyed"),
        make_frame("annoyed", (-1, 8, "!")),
    ),
    "shy": anim(0.5,
        make_frame("shy"),
        make_frame("shy", (0, 8, "//")),
    ),
    "confused": anim(0.5,
        make_frame("confused", (-1, 9, "?")),
        make_frame("confused", (-2, 11, "?")),
        make_frame("confused", (-3, 9, "?")),
    ),
}

for _face in FACES:
    ANIMATIONS.setdefault(_face, anim(1.0, make_frame(_face)))

ANIMATIONS["sleepy"] = ANIMATIONS["sleeping"]     # the sleepy face reuses sleeping animation


def pick_animation(ui, now):
    """Decides which animation to show. Only reads state, never changes the pet.
    Priority is face of a recent action: sleeping > hungry > idle > etc"""
    if ui.reaction and now < ui.reaction_until:
        return ui.reaction
    if ui.data["sleeping"]:
        return "sleeping"
    if ui.data["hunger"] >= HUNGRY_AT:
        return "hungry"
    return "idle"


def animation_frame(animation, elapsed):
    # the frame to show elapsed seconds after the animation started
    frames = animation["frames"]
    return frames[int(elapsed / animation["delay"]) % len(frames)]

# ====================================================================
# 4. drawing helpers
# ====================================================================

def put(win, y, x, text, color=None, bold=False, maxw=None):
    # addstr that clips to the screen (or to maxw) and never crashes on the last cell
    height, width = win.getmaxyx()
    if y < 0 or y >= height or x < 0 or x >= width:
        return
    if maxw is not None:
        text = text[:maxw]
    attr = curses.color_pair(PAIRS[color]) if color and curses.has_colors() else 0
    if bold:
        attr |= curses.A_BOLD
    try:
        win.addstr(y, x, text[: width - x], attr)
    except curses.error:
        pass


def gauge(value, maximum, width):
    filled = max(0, min(width, round(width * value / maximum)))
    return "█" * filled + "░" * (width - filled)


def level_color(value, bad_when_high=False):
    score = 100 - value if bad_when_high else value
    if score >= 60:
        return "good"
    if score >= 30:
        return "warn"
    return "bad"


def header(win, rect, text):
    # write the title of a region on its first row; return the rect left for its content
    y, x, h, w = rect
    put(win, y, x + 1, text, "accent", bold=True, maxw=w - 2)
    return (y + 1, x + 1, h - 1, w - 2)


# ====================================================================
# 5. regions: one draw function per area of the screen
# ====================================================================

def draw_decoration(win, rect, ui):
    y, x, h, w = rect
    deco = active_decoration(datetime.date.today())
    if deco is None:
        return                                   # the strip stays empty out of season
    frames = deco["frames"]
    rows = frames[int(ui.now / deco["delay"]) % len(frames)]
    for i, row in enumerate(rows[:h]):
        put(win, y + i, x, (row * (w // len(row) + 1))[:w], deco["color"])

# for ney year
COLORS = ("accent", "warn", "good", "dim")
CONFETTI = [
    (i * 11 % ANIM_W, 1.5 + (i * 13 % 10) / 6, i * 7 % ANIM_H, "~'.o*"[i % 5], COLORS[i % 4])
    for i in range(18)
]

def draw_confetti(win, top, left, ui):
    for col, speed, offset, char, color in CONFETTI:
        row = int(ui.now * speed + offset) % ANIM_H     # side-to-side sway
        x = col + int(ui.now * 2 + col) % 3-1

        if 0 <= x < ANIM_W and ui.frame[row][x] == " ":     # prevents painting over her
            put(win, top + row, left + x, char, color)

def draw_stage(win, rect, ui):
    y, x, h, w = rect
    draw_decoration(win, (y, x, DECOR_H, w), ui)
    # the animation canvas is centered in what is left below the decoration strip
    top = y + DECOR_H + (h - DECOR_H - ANIM_H) // 2
    left = x + (w - ANIM_W) // 2
    for i, line in enumerate(ui.frame):
        put(win, top + i, left, line, "accent")
    deco = active_decoration(datetime.date.today())
    if deco and deco.get("confetti"):
        draw_confetti(win, top, left, ui)


def draw_dialogue(win, rect, ui):
    y, x, h, w = header(win, rect, "logs")
    message = ui.log[-1] if ui.log else ""               # only her latest message
    lines = []
    for raw in message.splitlines():
        color = "accent" if "★" in raw else None
        lines += [(piece, color) for piece in textwrap.wrap(raw, max(1, w)) or [""]]
    for i, (text, color) in enumerate(lines[:h]):
        put(win, y + i, x, text, color, bold=True, maxw=w)


def draw_stats(win, rect, ui):
    y, x, h, w = header(win, rect, "stats")
    data = ui.data
    rows = (
        ("hunger", data["hunger"], 100, level_color(data["hunger"], bad_when_high=True)),
        ("happiness", data["happiness"], 100, level_color(data["happiness"])),
        ("energy", data["energy"], 100, level_color(data["energy"])),
        ("candy", data["candy"], CANDY_MAX, "accent"),
        ("gifts", data["gifts"], GIFT_MAX, "accent"),
    )
    gauge_w = max(4, w - 10 - 4)
    for i, (label, value, maximum, color) in enumerate(rows):
        put(win, y + i, x, f"{label:<10}", maxw=w)
        put(win, y + i, x + 10, gauge(value, maximum, gauge_w), color)
        put(win, y + i, x + 10 + gauge_w, f"{round(value):>4}")

#    put(win, y + 4, x, f"{'gifts':<10}{data['gifts']}", "accent" if data["gifts"] else None, maxw=w)

    status = "awake"
    if data["sleeping"]:
        minutes = max(0, round((data["sleep_started"] + pet.SLEEP_DURATION - ui.now) / 60))
        status = f"zzz... wakes in ~{minutes} min"
    put(win, y + 6, x, status, "dim", maxw=w)


def draw_achievements(win, rect, ui):
    ach = ui.ach
    total = len(achievements.ACHIEVEMENTS)
    y, x, h, w = header(win, rect, f"achievements {len(ach['unlocked'])}/{total}")

    rows = []
    for aid, defn in achievements.ACHIEVEMENTS.items():
        if aid in ach["unlocked"]:
            rows.append((f"★ {defn['name']}", "accent"))
        elif defn["secret"]:
            rows.append(("??? (a secret...)", "dim"))
        else:
            text = defn["name"]
            if defn["goal"] and defn["goal"] > 1:
                counter = f"{min(defn['progress'](ach), defn['goal'])}/{defn['goal']}"
                if len(text) + 1 + len(counter) > w:         # shorten the name, never the counter
                    text = text[: max(1, w - len(counter) - 2)] + "…"
                text = text.ljust(w - len(counter)) + counter   # counter on the right edge
            rows.append((text, None))

    scroll = max(0, min(ui.scroll, len(rows) - h))
    for i, (text, color) in enumerate(rows[scroll: scroll + h]):
        put(win, y + i, x, text, color, maxw=w)
    ui.scroll = scroll          # the main loop stores it back


# region name -> draw function. Only use names listed here.
REGIONS = {
    "stage": draw_stage,
    "dialogue": draw_dialogue,
    "stats": draw_stats,
    "achievements": draw_achievements,
}


# ====================================================================
# 6. layout
# ====================================================================

def split_center(inner_h):
    # the stage is never smaller than decoration + animation area; extra rows go to the dialogue
    dialogue_h = max(DIALOGUE_MIN_H, inner_h - (DECOR_H + ANIM_H + 2) - 1)
    stage_h = inner_h - 1 - dialogue_h           # the 1 is the divider between them
    return stage_h, dialogue_h


def layout_wide(h, w):
    inner_h, inner_w = h - 3, w - 2
    side = max(26, min(32, inner_w // 4))
    center_w = inner_w - 2 * side - 2            # two vertical dividers
    x_div1 = 1 + side
    x_center = x_div1 + 1
    x_div2 = x_center + center_w
    x_right = x_div2 + 1
    stage_h, dialogue_h = split_center(inner_h)

    regions = {
        "stats": (1, 1, STATS_H, side),
        "stage": (1, x_center, stage_h, center_w),
        "dialogue": (stage_h + 2, x_center, dialogue_h, center_w),
        "achievements": (1, x_right, inner_h, side),
    }
    rules = [("v", x_div1), ("v", x_div2), ("h", stage_h + 1, x_div1, x_div2)]
    return regions, rules


def layout_compact(h, w):
    # stage + dialogue, stats over achievements
    inner_h, inner_w = h - 3, w - 2
    left_w = max(ANIM_W + 4, inner_w // 2 + 2)
    right_w = inner_w - left_w - 1
    x_div = 1 + left_w
    x_right = x_div + 1
    stage_h, dialogue_h = split_center(inner_h)

    regions = {
        "stage": (1, 1, stage_h, left_w),
        "dialogue": (stage_h + 2, 1, dialogue_h, left_w),
        "stats": (1, x_right, STATS_H, right_w),
        "achievements": (STATS_H + 2, x_right, inner_h - STATS_H - 1, right_w),
    }
    rules = [("v", x_div), ("h", stage_h + 1, 0, x_div), ("h", STATS_H + 1, x_div, w - 1)]
    return regions, rules

# ====================================================================
# 7. window frame
# ====================================================================

def draw_frame(win, h, w, rules):
    # the outer rounded border plus the divider lines, so it reads as one window
    bottom = h - 2
    put(win, 0, 0, "╭" + "─" * (w - 2) + "╮", "accent")
    for y in range(1, bottom):
        put(win, y, 0, "│", "accent")
        put(win, y, w - 1, "│", "accent")
    put(win, bottom, 0, "╰" + "─" * (w - 2) + "╯", "accent")
    put(win, 0, 2, f"┤ ♡ tama-chan {VERSION} ♡ ├", "accent", bold=True)

    for rule in rules:                            # vertical dividers first, then horizontal
        if rule[0] == "v":
            x = rule[1]
            for y in range(1, bottom):
                put(win, y, x, "│", "dim")
            put(win, 0, x, "┬", "accent")
            put(win, bottom, x, "┴", "accent")
    for rule in rules:
        if rule[0] == "h":
            _, y, x0, x1 = rule
            put(win, y, x0, "├" + "─" * (x1 - x0 - 1) + "┤", "dim")


def footer_text(width):
    """Key hints, dropping the ones that don't fit instead of cutting them in half."""
    items = ["q quit"] + [f"{key} {command}" for key, command in KEYS] + ["↑↓ scroll"]
    text = " "
    for item in items:
        if len(text) + len(item) + 2 > width:
            break
        text += item + "  "
    return text


# ====================================================================
# 8. glue + main loop
# ====================================================================

def run_captured(run_command, command):
    """Run a command with stdout captured, so print() can't mess up the screen.
    Returns (reaction_face, text). The face is whichever sprite from art.ART the command printed."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        run_command(command)
    text = buf.getvalue()

    reaction = None
    for name, sprite in art.ART.items():
        if sprite in text:
            reaction = name
            text = text.replace(sprite, "")
            break
    return reaction, text


def say(ui, text):
    text = "\n".join(line.rstrip() for line in text.splitlines() if line.strip())
    if text:
        ui.log.append(text)
        del ui.log[:-LOG_LIMIT]


def refresh_state(ui, force=False):
    # reload her state from disk (at most every STATE_REFRESH seconds)
    now = time.time()
    if not force and now - ui.loaded_at < STATE_REFRESH:
        return
    data = load_state()
    pet.tick(data)       # just for drawing :3
    ui.data = data
    ui.ach = achievements.load_achievements()
    ui.loaded_at = now


def do_command(ui, run_command, command):
    reaction, text = run_captured(run_command, command)
    ui.reaction = reaction
    ui.reaction_until = time.time() + REACTION_SECONDS
    say(ui, text)
    refresh_state(ui, force=True)


def handle_key(ui, key, run_command, win):
    """Returns False when it is time to quit."""
    if 0 < key < 256:
        key = ord(chr(key).lower())               # so caps lock doesn't break things
    if key == ord("q"):
        return False
    if key in COMMAND_FOR_KEY:
        do_command(ui, run_command, COMMAND_FOR_KEY[key])
    elif key == curses.KEY_DOWN:
        ui.scroll += 1
    elif key == curses.KEY_UP:
        ui.scroll = max(0, ui.scroll - 1)
    elif key == curses.KEY_RESIZE:
        win.clear()                               # full repaint after a resize
    return True


def draw_screen(win, h, w, ui):
    name = pick_animation(ui, ui.now)
    if name != ui.anim:                           # switching animation restarts it
        ui.anim, ui.anim_since = name, ui.now
    ui.frame = animation_frame(ANIMATIONS[name], ui.now - ui.anim_since)

    layout = layout_wide if w >= WIDE_MIN_W else layout_compact
    regions, rules = layout(h, w)
    draw_frame(win, h, w, rules)
    for region, rect in regions.items():
        REGIONS[region](win, rect, ui)
    put(win, h - 1, 0, footer_text(w), "dim")


def draw_too_small(win, h, w):
    message = f"too small ({w}x{h}), need {MIN_W}x{MIN_H} >.<"
    put(win, h // 2, max(0, (w - len(message)) // 2), message, "accent")
    put(win, h // 2 + 1, max(0, (w - 6) // 2), "q quit", "dim")


def run(run_command):
    try:
        curses.wrapper(_main, run_command)
    except KeyboardInterrupt:
        pass                                      # Ctrl+C: leave quietly


def _main(stdscr, run_command):
    try:
        curses.curs_set(0)                        # hide the cursor
    except curses.error:
        pass
    init_colors()
    stdscr.timeout(FRAME_MS)    # keep redrawing with no key

    ui = SimpleNamespace(        # everything the screen needs; the region functions read it
        data=None, ach=None,     # her stats and the achievements (set by refresh_state)
        frame=None, now=0.0,     # current animation frame and time (set by draw_screen)
        log=[],                  # what she said (one string per action)
        reaction=None,           # face printed by the last action
        reaction_until=0.0,
        anim="idle",             # animation being shown and when it started
        anim_since=time.time(),
        scroll=0,                # first visible achievement
        loaded_at=0.0,           # when save file was last read
    )

    # opening the TUI counts as a visit
    # only the welcome-back line goes to the dialogue (the panels already show the stats)
    _, text = run_captured(run_command, "status")
    say(ui, "\n".join(
        line for line in text.splitlines()
        if line.strip() and not line.startswith(" ") and "status:" not in line
    ))

    while True:
        ui.now = time.time()
        refresh_state(ui)
        h, w = stdscr.getmaxyx()
        stdscr.erase()
        if h < MIN_H or w < MIN_W:
            draw_too_small(stdscr, h, w)
        else:
            draw_screen(stdscr, h, w, ui)
        stdscr.refresh()

        if not handle_key(ui, stdscr.getch(), run_command, stdscr):
            break
