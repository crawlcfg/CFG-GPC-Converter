import difflib
import json
import os
import re
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, ttk
from tkinter import font as tkfont

VERSION = "1.1"
AUTHOR = "@priceofalife"
CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".cfg_gpc_converter.json")

PS5_BUTTONS = [
    "PS5_PS", "PS5_SHARE", "PS5_OPTIONS", "PS5_R1", "PS5_R2", "PS5_R3", "PS5_L1", "PS5_L2",
    "PS5_L3", "PS5_RX", "PS5_RY", "PS5_LX", "PS5_LY", "PS5_UP", "PS5_DOWN", "PS5_LEFT",
    "PS5_RIGHT", "PS5_TRIANGLE", "PS5_CIRCLE", "PS5_CROSS", "PS5_SQUARE", "PS5_ACCX",
    "PS5_ACCY", "PS5_ACCZ", "PS5_GYROX", "PS5_GYROY", "PS5_GYROZ", "PS5_TOUCH",
    "PS5_FINGER1X", "PS5_FINGER1Y", "PS5_FINGER1", "PS5_FINGER2X", "PS5_FINGER2Y",
    "PS5_FINGER2",
]

XB_TO_PS5 = {
    "XB1_" + key: value
    for key, value in {
        "A": "PS5_CROSS", "B": "PS5_CIRCLE", "X": "PS5_SQUARE", "Y": "PS5_TRIANGLE",
        "LB": "PS5_L1", "RB": "PS5_R1", "LT": "PS5_L2", "RT": "PS5_R2", "LS": "PS5_L3",
        "RS": "PS5_R3", "UP": "PS5_UP", "DOWN": "PS5_DOWN", "LEFT": "PS5_LEFT",
        "RIGHT": "PS5_RIGHT", "START": "PS5_OPTIONS", "BACK": "PS5_SHARE", "XBOX": "PS5_PS",
        "LX": "PS5_LX", "LY": "PS5_LY", "RX": "PS5_RX", "RY": "PS5_RY",
    }.items()
}

CONFIG_TO_PS5 = {
    "BUTTON_A": "PS5_CROSS", "BUTTON_B": "PS5_CIRCLE", "BUTTON_X": "PS5_SQUARE",
    "BUTTON_Y": "PS5_TRIANGLE", "BUTTON_LSHLDR": "PS5_L1", "BUTTON_RSHLDR": "PS5_R1",
    "BUTTON_LSTICK": "PS5_L3", "BUTTON_RSTICK": "PS5_R3", "BUTTON_LTRIG": "PS5_L2",
    "BUTTON_RTRIG": "PS5_R2", "DPAD_UP": "PS5_UP", "DPAD_DOWN": "PS5_DOWN",
    "DPAD_LEFT": "PS5_LEFT", "DPAD_RIGHT": "PS5_RIGHT", "BUTTON_START": "PS5_OPTIONS",
    "BUTTON_BACK": "PS5_SHARE",
}

DEFAULT_BINDS = {
    "PS5_CROSS": "+gostand", "PS5_CIRCLE": "+stance", "PS5_SQUARE": "+usereload",
    "PS5_TRIANGLE": "weapnext", "PS5_L1": "+smoke", "PS5_R1": "+frag",
    "PS5_L3": "+breath_sprint", "PS5_R3": "+melee", "PS5_L2": "+speed_throw",
    "PS5_R2": "+attack", "PS5_UP": "+actionslot 1", "PS5_DOWN": "+actionslot 2",
    "PS5_LEFT": "+actionslot 3", "PS5_RIGHT": "+actionslot 4", "PS5_OPTIONS": "togglemenu",
    "PS5_SHARE": "togglescores",
}

KNOWN_CMDS = {
    "gostand", "stance", "usereload", "weapnext", "smoke", "frag", "breath_sprint", "melee",
    "speed_throw", "attack", "actionslot", "vstr", "togglemenu", "togglescores",
    "toggleads_throw", "scores", "moveleft", "moveright", "forward", "back", "leanright",
    "leanleft", "activate", "reload", "talk", "togglecrouch", "toggleprone", "wait",
    "toggleconsole", "say", "say_team", "weapprev", "lastweap", "prone", "crouch",
    "left", "right", "lookup", "lookdown", "gocrouch", "goprone", "nac", "vel", "inter", "bolt",
    "broll", "m21", "uav", "adeliaglide", "ubfreeze", "infsprint", "gflip",
}

SKIP_FIRST = {
    "seta", "set", "sets", "setu", "unbind", "unbindall", "unbindallaxis", "bindaxis",
    "exec", "con_hidechannel", "con_showchannel", "cvarlist",
}

KNOWN_FUNCS = {
    "set_val", "get_val", "get_ival", "get_lval", "get_ptime", "get_actual", "event_press",
    "event_release", "block", "call", "combo_run", "combo_stop", "combo_stop_all",
    "combo_running", "abs", "min", "max", "pow", "sqrt", "isqrt", "random", "get_rtime",
    "get_controller", "get_console", "set_led", "set_ledx", "set_rumble", "stop_rumble",
    "reset_rumble", "get_rumble", "get_battery", "swap", "sensitivity", "deadzone", "remap",
    "unmap", "set_polar", "get_polar", "set_bit", "clear_bit", "test_bit", "printf",
    "get_pvar", "set_pvar", "get_slot", "wait",
}

CONTROL_WORDS = {"if", "else", "while", "for", "return", "switch", "case", "default", "break", "continue", "do"}

DECL_RE = re.compile(
    r"^(main|init|combo\s+\w+|define\s+.+|(int|uint8|int8|uint16|int16|uint32|int32|const|fix32|string)\b.*|function\b.*|data\s*\(.*)$"
)
ASSIGN_RE = re.compile(r"^[A-Za-z_]\w*\s*(\[.*\])?\s*(=|\+=|-=|\*=|/=|\+\+|--)")
BTN_RE = re.compile(r"\b((?:PS5|XB1)_[A-Za-z0-9_]+)\b")
NUM_RE = re.compile(r"^-?\d+(\.\d+)?$")

THEMES = {
    "dark": dict(
        bg="#1e1e1e", panel="#252526", bar="#2d2d30", line="#111111", fg="#d4d4d4",
        muted="#9da0a6", gutter="#252526", gutter_fg="#858585", border="#333333",
        sel="#264f78", err_bg="#5a1d1d", err_fg="#f48771", btn="#1e1e1e", btn_border="#555555",
        menu_active="#1e1e1e", kw="#569cd6", const="#d7ba7d", num="#b5cea8", wait="#c586c0",
        comment="#6a9955", ok="#4ec9b0", title_err="#5a1d1d", err_line="#f14c4c", scroll="#424242", scroll_hot="#686868", warn="#d19a66",
    ),
    "light": dict(
        bg="#ffffff", panel="#f3f3f3", bar="#e8e8e8", line="#c8c8c8", fg="#1e1e1e",
        muted="#616161", gutter="#f0f0f0", gutter_fg="#8a8a8a", border="#cfcfcf",
        sel="#add6ff", err_bg="#ffd6d6", err_fg="#cc0000", btn="#ffffff", btn_border="#b0b0b0",
        menu_active="#d9d9d9", kw="#0000ff", const="#795e26", num="#098658", wait="#af00db",
        comment="#008000", ok="#007a62", title_err="#c62828", err_line="#c62828", scroll="#c1c1c1", scroll_hot="#a0a0a0", warn="#b45f06",
    ),
}

GPC_PATTERNS = [
    ("kw", re.compile(r"\b(set_val|get_val|call|combo|main|init|if|else|while|define|int)\b")),
    ("wait", re.compile(r"\bwait\b")),
    ("const", re.compile(r"\b(?:PS5|XB1)_\w+")),
    ("num", re.compile(r"\b\d+\b")),
    ("comment", re.compile(r"//.*")),
]
CFG_PATTERNS = [
    ("kw", re.compile(r"\b(bind|seta?|vstr|unbindall)\b")),
    ("wait", re.compile(r"\bwait\b")),
    ("const", re.compile(r"\b(?:BUTTON|DPAD)_\w+")),
    ("num", re.compile(r"\b\d+\b")),
    ("comment", re.compile(r"//.*")),
]

SDL_BUTTONS = {
    0: "PS5_CROSS", 1: "PS5_CIRCLE", 2: "PS5_SQUARE", 3: "PS5_TRIANGLE", 4: "PS5_SHARE",
    5: "PS5_PS", 6: "PS5_OPTIONS", 7: "PS5_L3", 8: "PS5_R3", 9: "PS5_L1", 10: "PS5_R1",
    11: "PS5_UP", 12: "PS5_DOWN", 13: "PS5_LEFT", 14: "PS5_RIGHT", 20: "PS5_TOUCH",
}
ANALOG = {"PS5_LX", "PS5_LY", "PS5_RX", "PS5_RY", "PS5_ACCX", "PS5_ACCY", "PS5_ACCZ", "PS5_GYROX", "PS5_GYROY", "PS5_GYROZ", "PS5_FINGER1X", "PS5_FINGER1Y", "PS5_FINGER2X", "PS5_FINGER2Y"}
SDL_AXES = {0: "PS5_LX", 1: "PS5_LY", 2: "PS5_RX", 3: "PS5_RY", 4: "PS5_L2", 5: "PS5_R2"}


def to_ps5(name):
    if name in PS5_BUTTONS:
        return name
    return XB_TO_PS5.get(name)


def suggest(word, pool, cutoff=0.75):
    match = difflib.get_close_matches(word, list(pool), n=1, cutoff=cutoff)
    return match[0] if match else None


def blank_block_comments(text):
    return re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)


def detect_type(text):
    gpc = len(re.findall(r"\bset_val\s*\(|\bwait\s*\(|\bPS5_\w+|\bXB1_\w+|\bmain\s*\{|\bcombo\s+\w+", text))
    cfg = len(re.findall(r"(?m)^\s*bind\s", text)) + len(re.findall(r"(?m)^\s*seta?\s", text))
    cfg += len(re.findall(r"\bwait\s+[\w.]+", text)) + len(re.findall(r"\b(weapnext|vstr|togglemenu)\b", text))
    if gpc > cfg:
        return "GPC"
    if cfg > gpc:
        return "CFG"
    return None


def classify_gpc(stmt):
    m = re.match(r"^set_val\s*\(\s*([A-Za-z_]\w*)\s*,\s*([^)]+?)\s*\)$", stmt)
    if m:
        name = m.group(1)
        if not re.match(r"^(PS5|XB1)_", name):
            return ("skip",)
        button = to_ps5(name)
        if button is None:
            return ("ignore",)
        value = m.group(2).strip()
        if NUM_RE.match(value):
            return ("set", button, int(round(float(value))))
        return ("skip",)
    m = re.match(r"^wait\s*\(\s*([^)]+?)\s*\)$", stmt)
    if m:
        arg = m.group(1).strip()
        if NUM_RE.match(arg):
            return ("wait", float(arg))
        return ("waitvar", arg)
    m = re.match(r"^([A-Za-z_]\w*)\s*\(", stmt)
    if m:
        name = m.group(1)
        if name in ("set_val", "wait"):
            return ("error", 0, len(name), f"check the arguments of {name}()")
        if name in KNOWN_FUNCS or name in CONTROL_WORDS:
            return ("skip",)
        hint = suggest(name, KNOWN_FUNCS)
        if hint:
            return ("error", 0, len(name), f"{name} is not a known function, did you mean {hint}?")
        return ("skip",)
    first = re.match(r"^[A-Za-z_]\w*", stmt)
    if first and first.group(0) in CONTROL_WORDS:
        return ("skip",)
    if DECL_RE.match(stmt):
        return ("ignore",)
    if ASSIGN_RE.match(stmt):
        return ("skip",)
    return ("error", 0, len(stmt), "unrecognised statement")


def parse_gpc(text):
    seq = []
    errors = []
    skipped = 0
    for number, raw in enumerate(blank_block_comments(text).split("\n"), 1):
        code = raw.split("//")[0]
        for m in BTN_RE.finditer(code):
            if to_ps5(m.group(1)) is None:
                hint = suggest(m.group(1), PS5_BUTTONS, 0.7)
                message = f"{m.group(1)} is not a known button"
                if hint:
                    message += f", did you mean {hint}?"
                errors.append((number, m.start(1), m.end(1), message))
        for chunk in re.finditer(r"[^;{}]+", code):
            stmt = chunk.group(0).strip()
            if not stmt:
                continue
            offset = chunk.start() + (len(chunk.group(0)) - len(chunk.group(0).lstrip()))
            item = classify_gpc(stmt)
            if item[0] == "error":
                errors.append((number, offset + item[1], offset + item[2], item[3]))
            elif item[0] == "skip":
                skipped += 1
            elif item[0] in ("set", "wait", "waitvar"):
                seq.append(item)
    return seq, errors, skipped


WAIT_MS = 7.75      # ms per CFG wait (measured from recordings, com_maxfps 59, sv_padpackets 0)
TAP_MS = 40         # how long GPC presses a button for a CFG tap (+x;-x with nothing between)
PRONE_MS = 400      # how long Circle (+stance) is held to go prone (goprone)
TAP_READ_MAX = 100  # GPC presses up to this long are read back as taps
TAP_GAP = 4         # minimum release before the same button is pressed again (ms)
SPREAD_MS = 16      # spacing for several taps of one button in the same CFG tick (ms)
STICK_ON, STICK_OFF = 60, 30

CUSTOM_CMDS = {
    "nac", "vel", "inter", "bolt", "broll", "m21", "uav", "adeliaglide", "ubfreeze",
    "infsprint", "gflip",
}
STICK_DIRS = {
    "forward": ("PS5_LY", -1), "back": ("PS5_LY", 1),
    "moveleft": ("PS5_LX", -1), "moveright": ("PS5_LX", 1),
    "left": ("PS5_RX", -1), "right": ("PS5_RX", 1),
    "lookup": ("PS5_RY", -1), "lookdown": ("PS5_RY", 1),
}
AXES = {"PS5_LX", "PS5_LY", "PS5_RX", "PS5_RY"}
STICK_VB = {axis + ("-" if d < 0 else "+"): "+" + name for name, (axis, d) in STICK_DIRS.items()}
CMD_ALIASES = {"+activate": "+usereload", "+reload": "+usereload"}
ALIAS_BUTTONS = {}
DIGITAL_BUTTONS = [b for b in PS5_BUTTONS if b not in ANALOG]
PS5_TO_XB = {value: key for key, value in XB_TO_PS5.items()}
YAW_MAX = 925       # cl_yawspeed that counts as full stick
YAW_ON, YAW_OFF = 3, 1
DEFAULT_OPTS = dict(
    custom={}, lag={}, taps={}, yaw_max=YAW_MAX, expand_vstr=True, combos=True, xbox=False,
    spins=True, spins_back=False, only=None,
)


def get_opts(opts):
    merged = dict(DEFAULT_OPTS)
    if opts:
        merged.update(opts)
    return merged


def lag_key(value):
    value = float(value)
    return str(int(value)) if value == int(value) else str(value)


def norm_lag_key(text):
    return lag_key(text) if NUM_RE.match(text) else None


def norm_tap_key(text):
    text = text.lstrip("+-")
    if re.match(r"^(PS5|XB1)_\w+$", text.upper()):
        return to_ps5(text.upper())
    return text.lower() if re.match(r"^\w+$", text) else None


def parse_pairs(text, normalize):
    """Parse lines like 'key = 12.5'. Returns (dict, list of bad line numbers)."""
    result = {}
    bad = []
    for number, raw in enumerate(text.split("\n"), 1):
        line = re.split(r"//|#", raw)[0].strip()
        if not line:
            continue
        parts = re.split(r"\s*[=:\s]\s*", line, maxsplit=1)
        if len(parts) != 2 or not NUM_RE.match(parts[1].strip()) or float(parts[1]) <= 0:
            bad.append(number)
            continue
        key = normalize(parts[0].strip())
        if key is None:
            bad.append(number)
            continue
        result[key] = float(parts[1])
    return result, bad


def pairs_text(data):
    return "\n".join(f"{key} = {value:g}" for key, value in data.items())


def combo_name(label, used):
    base = re.sub(r"\W", "_", label or "converted") or "converted"
    if base[0].isdigit():
        base = "s_" + base
    name, n = base, 2
    while name.lower() in used:
        name = f"{base}_{n}"
        n += 1
    used.add(name.lower())
    return name


def _is_script(value):
    if ";" in value:
        return True
    first = value.split()[0].lstrip("+-").lower() if value.split() else ""
    return first in KNOWN_CMDS or value[:1] in "+-"


def _add_token(items, errors, token, raw, number, from_col):
    token = " ".join(token.split())
    if not token:
        return
    if token.startswith("(") and token.endswith(")"):
        items.append(("note", token))
        return
    wm = re.match(r"^wait(?:\s+(\S+))?$", token, re.I)
    if wm:
        arg = wm.group(1)
        if arg is None:
            items.append(("wait", 1.0))
        elif NUM_RE.match(arg):
            items.append(("wait", float(arg)))
        else:
            items.append(("waitvar", arg))
        return
    parts = token.split()
    word = parts[0]
    start = raw.find(word, from_col)
    if not re.match(r"^[+-]?[A-Za-z_]\w*$", word):
        errors.append((number, max(start, 0), max(start, 0) + len(word), f"{word} is not a valid command"))
        return
    lowered = word.lower()
    if lowered in ("sv_padpackets", "cl_yawspeed") and len(parts) == 2 and NUM_RE.match(parts[1].strip('"')):
        items.append(("lag" if lowered == "sv_padpackets" else "yaw", float(parts[1].strip('"'))))
        return
    base = word.lstrip("+-").lower()
    if base in KNOWN_CMDS:
        items.append(("cmd", word[:len(word) - len(word.lstrip("+-"))] + base + (" " + " ".join(parts[1:]) if len(parts) > 1 else "")))
        return
    if len(parts) > 1:
        items.append(("cvar", token))
        return
    hint = suggest(base, KNOWN_CMDS, 0.8)
    if hint:
        errors.append((number, max(start, 0), max(start, 0) + len(word), f"{word} is not a known command, did you mean {hint}?"))
        return
    items.append(("other", token))


def scan_cfg(text, binds):
    """Split CFG text into blocks (one per set/seta line, plus one for loose command lines).
    Each block has label, items and lines (the source line number of every item). A block with
    global_lag set is a bare sv_padpackets line. Applies bind BUTTON_x lines to binds.
    Returns (blocks, errors, skipped)."""
    blocks = []
    main = None
    errors = []
    skipped = 0
    for number, raw in enumerate(text.split("\n"), 1):
        raw = raw.rstrip("\r")
        line = raw.split("//")[0].strip()
        if not line:
            continue
        first = line.split()[0].lower()
        bm = re.match(r'^bind\s+(\S+)\s+"?(.*?)"?\s*$', line, re.I)
        if bm:
            key = bm.group(1)
            command = " ".join(bm.group(2).split())
            upper = key.upper()
            if upper.startswith(("BUTTON_", "DPAD_")):
                if upper in CONFIG_TO_PS5:
                    binds[CONFIG_TO_PS5[upper]] = command
                else:
                    start = raw.find(key)
                    hint = suggest(upper, CONFIG_TO_PS5, 0.7)
                    message = f"{key} is not a known button"
                    if hint:
                        message += f", did you mean {hint}?"
                    errors.append((number, start, start + len(key), message))
            else:
                skipped += 1
            continue
        lm = re.match(r'^(?:(?:seta?|sets|setu)\s+)?sv_padpackets\s+"?(-?\d+(?:\.\d+)?)"?\s*$', line, re.I)
        if lm:
            blocks.append({"label": None, "items": [("lag", float(lm.group(1)))], "lines": [number], "global_lag": True})
            continue
        sm = re.match(r'^(seta?|sets|setu)\s+([^"]+?)\s+"(.*?)"?\s*$', line, re.I)
        if sm:
            name, value = sm.group(2).strip(), sm.group(3).strip()
            if value and _is_script(value):
                items = []
                col = raw.find(value)
                for token in value.split(";"):
                    _add_token(items, errors, token, raw, number, max(col, 0))
                blocks.append({"label": name, "items": items, "lines": [number] * len(items)})
            else:
                skipped += 1
            continue
        if first in SKIP_FIRST:
            skipped += 1
            continue
        if ";" not in line:
            word = line.split()[0]
            base = word.lstrip("+-").lower()
            if len(line.split()) > 1 and base not in KNOWN_CMDS and word[:1] not in "+-":
                skipped += 1
                continue
        if main is None:
            main = {"label": None, "items": [], "lines": []}
            blocks.append(main)
        for token in line.split(";"):
            before = len(main["items"])
            _add_token(main["items"], errors, token, raw, number, 0)
            main["lines"].extend([number] * (len(main["items"]) - before))
    return blocks, errors, skipped


def parse_cfg(text, binds):
    blocks, errors, skipped = scan_cfg(text, binds)
    seq = [item for block in blocks for item in block["items"]]
    return seq, errors, skipped


def check_code(text, lang, binds):
    if lang == "GPC":
        return parse_gpc(text)[1]
    return parse_cfg(text, dict(binds))[1]


def make_resolver(binds, custom=None):
    custom = custom or {}
    reverse = {}
    for button, command in binds.items():
        reverse.setdefault(str(command).lower(), button)

    def find(cmd):
        if cmd in reverse:
            return reverse[cmd]
        alias = CMD_ALIASES.get(cmd)
        if alias and alias in reverse:
            return reverse[alias]
        extra = ALIAS_BUTTONS.get(cmd)
        if extra and not str(binds.get(extra, "")).startswith("+"):
            return extra
        return None

    def resolve(sign, base):
        if base == "gocrouch":
            return find("+stance"), "pulse"
        if base == "goprone":
            return find("+stance"), "prone"
        if base in STICK_DIRS:
            axis, d = STICK_DIRS[base]
            return axis + ("-" if d < 0 else "+"), "hold"
        if base.split()[0] in CUSTOM_CMDS:
            if sign == "-":
                return None, "ignore"
            mapped = custom.get(base.split()[0])
            if mapped:
                return mapped, "pulse"
            return find("+" + base) or find(base), "pulse"
        if sign == "":
            return find(base) or find("+" + base), "pulse"
        return find("+" + base), "hold"

    return resolve


def expand_vstr(items, lines, table, stack=()):
    """Inline every 'vstr name' with the items of the set called name. Returns (items, lines)."""
    out_items = []
    out_lines = []
    for index, (kind, value) in enumerate(items):
        line = lines[index] if index < len(lines) else 0
        words = value.split() if kind == "cmd" else []
        if words and words[0].lstrip("+-").lower() == "vstr" and len(words) > 1:
            name = words[1].strip('"').lower()
            target = table.get(name)
            if name in stack or len(stack) > 40:
                out_items.append(("note", f"(vstr {name} loops back)"))
                out_lines.append(line)
            elif target is None:
                out_items.append(("note", f"(vstr {name} not found)"))
                out_lines.append(line)
            else:
                sub_items, sub_lines = expand_vstr(target["items"], target.get("lines", []), table, stack + (name,))
                out_items.extend(sub_items)
                out_lines.extend(sub_lines)
            continue
        out_items.append((kind, value))
        out_lines.append(line)
    return out_items, out_lines


def block_to_gpc(items, resolve, unit, tap, prone=PRONE_MS, opts=None):
    """Convert one block. Returns (lines, unmapped, tight, tight_seqs, missing_lag).
    tight_seqs are 1-based item numbers where a tap had to be shortened."""
    opts = get_opts(opts)
    t = 0.0  # milliseconds
    cur = unit
    seq = 0
    held = {}
    taps = []
    holds = []
    fixed = []
    notes = []
    yaws = []
    missing = set()
    unmapped = 0
    for kind, value in items:
        seq += 1
        if kind == "wait":
            t += value * cur
            continue
        if kind == "waitvar":
            notes.append((t, seq, f"wait({value});"))
            continue
        if kind == "lag":
            key = lag_key(value)
            if key in opts["lag"]:
                cur = opts["lag"][key]
            else:
                cur = unit
                if key != "0":
                    missing.add(key)
            continue
        if kind == "yaw":
            if opts["spins"]:
                pct = max(0, min(100, int(round(value / opts["yaw_max"] * 100))))
                yaws.append((t, seq, pct))
            else:
                notes.append((t, seq, f"// cl_yawspeed {value:g}"))
            continue
        if kind in ("note", "cvar", "other"):
            notes.append((t, seq, "// " + value))
            continue
        sign = value[0] if value[0] in "+-" else ""
        base = value.lstrip("+-").lower()
        vb, mode = resolve(sign, base)
        if mode == "ignore":
            continue
        if vb is None:
            unmapped += 1
            notes.append((t, seq, f"// {value} (no button mapped)"))
            continue
        if mode == "pulse":
            taps.append((t, seq, vb, base))
        elif mode == "prone":
            fixed.append((t, seq, vb))
        elif sign == "+":
            held.setdefault(vb, (t, seq))
        elif vb in held:
            on_t, on_seq = held.pop(vb)
            if abs(on_t - t) < 1e-6:
                taps.append((on_t, on_seq, vb, base))
            else:
                holds.append((on_t, on_seq, t, seq, vb))
    for vb, (on_t, on_seq) in held.items():
        holds.append((on_t, on_seq, None, 0, vb))

    def ms(value):
        return int(round(value))

    def tap_len(cmd, vb):
        return opts["taps"].get(cmd) or opts["taps"].get(vb) or tap

    tight = 0
    tight_seqs = []
    ivs = []
    for on_t, on_seq, off_t, off_seq, vb in holds:
        on = ms(on_t)
        off = None if off_t is None else max(ms(off_t), on + 1)
        ivs.append(dict(vb=vb, on=on, seq=on_seq, off=off, off_seq=off_seq, tap=False))
    for f_t, f_seq, vb in fixed:
        on = ms(f_t)
        ivs.append(dict(vb=vb, on=on, seq=f_seq, off=on + int(round(prone)), off_seq=f_seq + 0.5, tap=False))
    seen = {}
    for tick, tseq, vb, base in sorted(taps, key=lambda x: (x[0], x[1])):
        k = seen.get((vb, round(tick, 3)), 0)
        seen[(vb, round(tick, 3))] = k + 1
        if k:
            tight += 1
            tight_seqs.append(tseq)
        ivs.append(dict(vb=vb, on=ms(tick) + k * SPREAD_MS, seq=tseq, off=None, off_seq=tseq + 0.5, tap=True, cmd=base.split()[0]))
    by_vb = {}
    for iv in ivs:
        by_vb.setdefault(iv["vb"], []).append(iv)
    kept = []
    for vb, group in by_vb.items():
        group.sort(key=lambda iv: (iv["on"], iv["seq"]))
        for i, iv in enumerate(group):
            if not iv["tap"]:
                kept.append(iv)
                continue
            inside = any(o is not iv and not o["tap"] and o["on"] <= iv["on"] and (o["off"] is None or iv["on"] < o["off"]) for o in group)
            if inside:
                tight += 1
                tight_seqs.append(int(iv["seq"]))
                continue
            later = [o["on"] for o in group[i + 1:] if o["on"] > iv["on"]]
            want = tap_len(iv.get("cmd") or "", vb)
            hold = want
            if later:
                avail = later[0] - iv["on"]
                if avail - TAP_GAP < want:
                    hold = avail - TAP_GAP if avail - TAP_GAP >= 2 else max(1, avail // 2)
                    tight += 1
                    tight_seqs.append(int(iv["seq"]))
            iv["off"] = iv["on"] + int(round(hold))
            kept.append(iv)
    evs = []
    for iv in kept:
        evs.append((iv["on"], iv["seq"], "btn", iv["vb"], 100))
        if iv["off"] is not None:
            evs.append((iv["off"], iv["off_seq"], "btn", iv["vb"], 0))
    for n_t, n_seq, text in notes:
        evs.append((ms(n_t), n_seq, "text", text))
    for y_t, y_seq, pct in yaws:
        evs.append((ms(y_t), y_seq, "yaw", pct))
    evs.sort(key=lambda e: (e[0], e[1]))
    active = {}
    yaw_pct = 100

    def axis_value(axis):
        sides = active.get(axis, set())
        mag = yaw_pct if axis == "PS5_RX" else 100
        return (mag if "+" in sides else 0) - (mag if "-" in sides else 0)

    lines = []
    i = 0
    while i < len(evs):
        tm = evs[i][0]
        while i < len(evs) and evs[i][0] == tm:
            e = evs[i]
            if e[2] == "text":
                lines.append(e[3])
            elif e[2] == "yaw":
                yaw_pct = e[3]
                if active.get("PS5_RX"):
                    lines.append(f"set_val(PS5_RX, {axis_value('PS5_RX')});")
            else:
                vb, val = e[3], e[4]
                if vb[-1] in "+-" and vb[:-1] in AXES:
                    axis, side = vb[:-1], vb[-1]
                    s_ = active.setdefault(axis, set())
                    if val:
                        s_.add(side)
                    else:
                        s_.discard(side)
                    lines.append(f"set_val({axis}, {axis_value(axis)});")
                else:
                    lines.append(f"set_val({vb}, {val});")
            i += 1
        if i < len(evs):
            lines.append(f"wait({evs[i][0] - tm});")
    return lines, unmapped, tight, tight_seqs, missing


def timing_note(unit, tap):
    return f"1 wait = {unit:g} ms, tap = {tap:g} ms"


def lag_unit(key, opts, default):
    """Wait length for an sv_padpackets value. Returns (unit, known)."""
    if key in opts["lag"]:
        return opts["lag"][key], True
    return default, key == "0"


def cfg_to_gpc(text, binds, frame_ms, tap_ms=TAP_MS, prone_ms=PRONE_MS, opts=None):
    opts = get_opts(opts)
    binds = dict(binds)
    blocks, errors, skipped = scan_cfg(text, binds)
    resolve = make_resolver(binds, opts["custom"])
    table = {}
    for block in blocks:
        if block["label"] is not None:
            table[block["label"].lower()] = block
    source = text.split("\n")
    only = opts["only"]
    out = []
    run = []
    used = set()
    unmapped = tight = shown = total = 0
    marks = {}
    missing = set()
    base_unit = frame_ms
    for block in blocks:
        if block.get("global_lag"):
            key = lag_key(block["items"][0][1])
            base_unit, known = lag_unit(key, opts, frame_ms)
            if not known:
                missing.add(key)
            continue
        total += 1
        if only is not None and (block["label"] or "") not in only:
            continue
        items, lines = block["items"], block.get("lines", [])
        if opts["expand_vstr"]:
            items, lines = expand_vstr(items, lines, table, ((block["label"] or "").lower(),))
        body, un, ti, seqs, miss = block_to_gpc(items, resolve, base_unit, tap_ms, prone_ms, opts)
        unmapped += un
        tight += ti
        missing |= miss
        for seq in seqs:
            number = lines[seq - 1] if 0 < seq <= len(lines) else 0
            if number and number <= len(source):
                raw = source[number - 1]
                marks[number] = (number, len(raw) - len(raw.lstrip()), len(raw.rstrip()), "tap shortened here")
        if not body:
            continue
        shown += 1
        label = block["label"]
        if opts["combos"]:
            name = combo_name(label, used)
            out.append(f"combo {name} {{")
            out.extend("\t" + line for line in body)
            out.append("}")
            run.append(name)
        else:
            if label is not None:
                out.append(f"// ---- {label} ----")
            out.extend(body)
        out.append("")
    if opts["combos"] and run:
        out.append("// ---- run these from main { } ----")
        out.extend(f"// combo_run({name});" for name in run)
    result = "\n".join(out).rstrip()
    if opts["xbox"]:
        result = re.sub(r"PS5_\w+", lambda m: PS5_TO_XB.get(m.group(0), m.group(0)), result)
    return result, dict(
        errors=errors, skipped=skipped, unmapped=unmapped, tight=tight,
        note=timing_note(frame_ms, tap_ms), binds=binds, marks=sorted(marks.values()),
        lag_missing=sorted(missing, key=float), sets=(shown, total),
    )


def gpc_to_cfg(text, binds, frame_ms, tap_ms=TAP_MS, prone_ms=PRONE_MS, opts=None):
    opts = get_opts(opts)
    seq, errors, skipped = parse_gpc(text)
    effective = dict(binds)
    for cmd, button in opts["custom"].items():
        if button:
            effective[button] = cmd
    read_max = max([TAP_READ_MAX, tap_ms * 1.5] + [v * 1.5 for v in opts["taps"].values()])
    yaw_max = opts["yaw_max"]
    cur_yaw = yaw_max
    yaws = []
    t = 0.0
    counter = 0
    state = {}
    start = {}
    spans = []
    raws = []
    unmapped = 0

    def update(vb, on):
        nonlocal counter
        if on and not state.get(vb):
            state[vb] = True
            counter += 1
            start[vb] = (t, counter)
        elif not on and state.get(vb):
            state[vb] = False
            counter += 1
            on_t, on_seq = start.pop(vb)
            spans.append((on_t, on_seq, t, counter, vb))

    for item in seq:
        if item[0] == "wait":
            t += item[1]
        elif item[0] == "waitvar":
            counter += 1
            raws.append((t, counter, f"wait {item[1]}"))
        else:
            button, value = item[1], item[2]
            if button in AXES:
                ramp = opts["spins_back"] and button == "PS5_RX"
                on_v, off_v = (YAW_ON, YAW_OFF) if ramp else (STICK_ON, STICK_OFF)
                if ramp and abs(value) >= off_v:
                    n = max(1, int(round(abs(value) / 100 * yaw_max)))
                    if abs(n - cur_yaw) >= max(1, yaw_max * 0.01):
                        cur_yaw = n
                        yaws.append((t, counter + 0.5, n))
                update(button + "-", state.get(button + "-") and value < -off_v or value <= -on_v)
                update(button + "+", state.get(button + "+") and value > off_v or value >= on_v)
            elif button in ANALOG:
                skipped += 1
            else:
                update(button, value > 0)
    for vb, (on_t, on_seq) in start.items():
        spans.append((on_t, on_seq, None, 0, vb))

    def tick(ms_value):
        return int(round(ms_value / frame_ms))

    events = []
    for on_t, on_seq, off_t, off_seq, vb in spans:
        if vb in STICK_VB:
            command = STICK_VB[vb]
        else:
            command = effective.get(vb)
            if command is None:
                unmapped += 1
                continue
        on_k = tick(on_t)
        if not command.startswith("+"):
            events.append((on_k, on_seq, command))
            continue
        release = "-" + command[1:]
        if command == "+stance" and vb not in STICK_VB and off_t is not None:
            length = off_t - on_t
            if length <= read_max:
                events.append((on_k, on_seq, "gocrouch"))
                continue
            if length >= prone_ms * 0.75:
                events.append((on_k, on_seq, "goprone"))
                continue
        if vb in STICK_VB:
            if off_t is None:
                events.append((on_k, on_seq, command))
            elif tick(off_t) > on_k:
                events.append((on_k, on_seq, command))
                events.append((tick(off_t), off_seq, release))
            continue
        if off_t is not None and off_t - on_t <= read_max:
            events.append((on_k, on_seq, command))
            events.append((on_k, on_seq + 0.5, release))
        else:
            events.append((on_k, on_seq, command))
            if off_t is not None:
                events.append((tick(off_t), off_seq, release))
    for r_t, r_seq, text_ in raws:
        events.append((tick(r_t), r_seq, text_))
    for y_t, y_seq, n in yaws:
        events.append((tick(y_t), y_seq, f"cl_yawspeed {n}"))
    events.sort(key=lambda e: (e[0], e[1]))
    parts = []
    prev = 0
    for k, _, command in events:
        if k > prev:
            parts.append(f"wait {k - prev}")
            prev = k
        parts.append(command)
    result = ";".join(parts) + (";" if parts else "")
    return result, dict(errors=errors, skipped=skipped, unmapped=unmapped, tight=0,
                        note=timing_note(frame_ms, tap_ms), binds=binds, marks=[], lag_missing=[], sets=(0, 0))


def _timeline_before(items, resolve, unit, opts, read_max):
    t = 0.0
    cur = unit
    out = []
    pressed = {}
    for kind, value in items:
        if kind == "wait":
            t += value * cur
        elif kind == "lag":
            cur = opts["lag"].get(lag_key(value), unit)
        elif kind == "cmd":
            sign = value[0] if value[0] in "+-" else ""
            base = value.lstrip("+-").lower()
            vb, mode = resolve(sign, base)
            if mode == "ignore" or vb is None:
                continue
            if sign == "-":
                # holds this short are read back as taps, so their release time is not comparable
                if t - pressed.get(base, -1e9) <= read_max:
                    continue
                out.append((t, "release", base))
            else:
                pressed[base] = t
                out.append((t, "press", base))
    return out


def _timeline_after(cfg, frame_ms):
    tick = 0.0
    out = []
    for token in cfg.split(";"):
        token = " ".join(token.split())
        if not token:
            continue
        m = re.match(r"^wait(?:\s+(\d+(?:\.\d+)?))?$", token, re.I)
        if m:
            tick += float(m.group(1) or 1)
            continue
        sign = token[0] if token[0] in "+-" else ""
        base = token.lstrip("+-").lower()
        if base.split()[0] not in KNOWN_CMDS:
            continue
        out.append((tick * frame_ms, "release" if sign == "-" else "press", base))
    return out


def _compare(before, after, tolerance):
    groups = {}
    for tm, kind, key in before:
        groups.setdefault((kind, key), ([], []))[0].append(tm)
    for tm, kind, key in after:
        groups.setdefault((kind, key), ([], []))[1].append(tm)
    worst = 0.0
    problems = []
    for (kind, key), (a, b) in groups.items():
        if kind == "release" and (not a or not b):
            continue
        a.sort()
        b.sort()
        if len(a) != len(b):
            problems.append(f"{kind} {key}: {len(a)} before, {len(b)} after")
            continue
        for x, y in zip(a, b):
            drift = abs(x - y)
            worst = max(worst, drift)
            if drift > tolerance:
                problems.append(f"{kind} {key}: {x:.1f} ms became {y:.1f} ms")
    return worst, problems


def round_trip(text, binds, frame_ms, tap_ms=TAP_MS, prone_ms=PRONE_MS, opts=None):
    """Convert every set to GPC and back to CFG, and report how far each command's timing moved."""
    opts = get_opts(opts)
    binds = dict(binds)
    blocks, errors, skipped = scan_cfg(text, binds)
    resolve = make_resolver(binds, opts["custom"])
    table = {b["label"].lower(): b for b in blocks if b["label"] is not None}
    tolerance = frame_ms
    read_max = max([TAP_READ_MAX, tap_ms * 1.5] + [v * 1.5 for v in opts["taps"].values()])
    back_opts = dict(opts, spins_back=True)
    base_unit = frame_ms
    rows = []
    bad = 0
    for block in blocks:
        if block.get("global_lag"):
            base_unit = lag_unit(lag_key(block["items"][0][1]), opts, frame_ms)[0]
            continue
        items, lines = block["items"], block.get("lines", [])
        if opts["expand_vstr"]:
            items, lines = expand_vstr(items, lines, table, ((block["label"] or "").lower(),))
        body = block_to_gpc(items, resolve, base_unit, tap_ms, prone_ms, opts)[0]
        before = _timeline_before(items, resolve, base_unit, opts, read_max)
        if not body or not before:
            continue
        back, _ = gpc_to_cfg("\n".join(body), binds, frame_ms, tap_ms, prone_ms, back_opts)
        after = _timeline_after(back, frame_ms)
        worst, problems = _compare(before, after, tolerance)
        rows.append((block["label"] or "(loose commands)", len(before), worst, problems))
        bad += 1 if problems else 0
    out = [
        "Round-trip check: CFG to GPC and back to CFG",
        f"A command is flagged when it moves more than one wait ({frame_ms:g} ms).",
        "Holds shorter than about 100 ms are read back as taps, so only their start is compared.",
        "Waits changed by the lag table are measured against the default wait here, so some drift is expected for them.",
        "",
        f"{'Set':<28}{'Events':>7}{'Max drift':>12}  Result",
    ]
    for label, count, worst, problems in rows:
        out.append(f"{label[:27]:<28}{count:>7}{worst:>9.1f} ms  {'OK' if not problems else 'DRIFT'}")
        for problem in problems[:3]:
            out.append("    " + problem)
        if len(problems) > 3:
            out.append(f"    and {len(problems) - 3} more")
    if not rows:
        out.append("(nothing to check)")
    out.append("")
    out.append(f"{len(rows) - bad} of {len(rows)} sets came back unchanged." if rows else "")
    return "\n".join(out)


def event_lines(events, last=0.0):
    lines = []
    for stamp, name, value in events:
        gap = int(round((stamp - last) * 1000))
        if gap > 0:
            lines.append(f"wait({gap});")
            last = stamp
        lines.append(f"set_val({name}, {value});")
    return lines, last


def events_to_gpc(events):
    return "\n".join(event_lines(events)[0])


def read_text_file(path):
    with open(path, "rb") as handle:
        raw = handle.read()
    encoding = "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
    try:
        text = raw.decode(encoding)
    except UnicodeDecodeError:
        encoding = "latin-1"
        text = raw.decode(encoding)
    newline = "\r\n" if b"\r\n" in raw else "\n"
    return text.replace("\r\n", "\n"), encoding, newline


def encode_text(text, encoding, newline):
    data = text.replace("\n", newline)
    try:
        return data.encode(encoding)
    except UnicodeEncodeError:
        return data.encode("utf-8")


def can_wrap_combo(code):
    return "wait(" in code and not re.search(r"\b(combo\s+\w+|main)\s*\{", code)


def append_to_file(path, code, lang, wrap):
    text, encoding, newline = read_text_file(path)
    addition = code.strip("\n")
    combo = None
    if lang == "GPC" and wrap:
        number = 1
        while re.search(rf"\bcombo\s+converted{number}\b", text):
            number += 1
        combo = f"converted{number}"
        body = "\n".join(("\t" + line) if line.strip() else line for line in addition.split("\n"))
        addition = f"combo {combo} {{\n{body}\n}}"
    if not text or text.endswith("\n\n"):
        joiner = ""
    elif text.endswith("\n"):
        joiner = "\n"
    else:
        joiner = "\n\n"
    head = text + joiner
    first = head.count("\n") + 1
    last = first + addition.count("\n")
    with open(path, "wb") as handle:
        handle.write(encode_text(head + addition + "\n", encoding, newline))
    return first, last, combo


class ControllerHub:
    def __init__(self):
        self.devices = {}
        self.error = None
        self.ready = False
        self.recording = False
        self.events = []
        self.held = set()
        self.axis_last = {}
        self.axis_time = {}
        self.begin = 0.0
        self.lock = threading.Lock()
        self.running = True
        self.thread = threading.Thread(target=self.loop, daemon=True)
        self.thread.start()

    def loop(self):
        os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "1"
        try:
            import pygame
            from pygame._sdl2 import controller as sdl
            pygame.display.init()
            pygame.joystick.init()
            sdl.init()
        except Exception as exc:
            self.error = str(exc)
            return
        self.pygame = pygame
        self.sdl = sdl
        for index in range(sdl.get_count()):
            self.attach(index)
        self.ready = True
        while self.running:
            try:
                for event in pygame.event.get():
                    self.handle(event)
            except Exception:
                pass
            time.sleep(0.001)

    def attach(self, index):
        try:
            if self.sdl.is_controller(index):
                device = self.sdl.Controller(index)
                identity = device.as_joystick().get_instance_id()
                with self.lock:
                    self.devices[identity] = device
        except Exception:
            pass

    def handle(self, event):
        pg = self.pygame
        kind = event.type
        if kind == pg.CONTROLLERDEVICEADDED:
            self.attach(event.device_index)
        elif kind == pg.CONTROLLERDEVICEREMOVED:
            with self.lock:
                self.devices.pop(event.instance_id, None)
        elif kind == pg.CONTROLLERBUTTONDOWN:
            name = SDL_BUTTONS.get(event.button)
            if name:
                self.emit(name, 100)
        elif kind == pg.CONTROLLERBUTTONUP:
            name = SDL_BUTTONS.get(event.button)
            if name:
                self.emit(name, 0)
        elif kind == pg.CONTROLLERAXISMOTION:
            self.axis(event.axis, event.value)

    def emit(self, name, value):
        if not self.recording:
            return
        stamp = time.perf_counter() - self.begin
        with self.lock:
            if value != 0:
                self.held.add(name)
            else:
                self.held.discard(name)
            self.events.append((stamp, name, value))

    def axis(self, axis, raw):
        name = SDL_AXES.get(axis)
        if not name or not self.recording:
            return
        value = max(-100, min(100, int(round(raw / 327.67))))
        if axis >= 4:
            value = max(0, value)
        elif abs(value) < 6:
            value = 0
        last = self.axis_last.get(name, 0)
        now = time.perf_counter()
        if value == last:
            return
        if value != 0 and abs(value - last) < 2:
            return
        if value != 0 and now - self.axis_time.get(name, 0.0) < 0.01:
            return
        self.axis_last[name] = value
        self.axis_time[name] = now
        self.emit(name, value)

    def names(self):
        with self.lock:
            devices = list(self.devices.values())
        names = []
        for device in devices:
            try:
                names.append(device.name)
            except Exception:
                pass
        return names

    def start(self):
        with self.lock:
            self.events = []
            self.held = set()
        self.axis_last = {}
        self.axis_time = {}
        self.begin = time.perf_counter()
        self.recording = True

    def stop(self):
        self.recording = False
        stamp = time.perf_counter() - self.begin
        with self.lock:
            for name in sorted(self.held):
                self.events.append((stamp, name, 0))
            self.held = set()
            return list(self.events)

    def export(self):
        stamp = time.perf_counter() - self.begin
        with self.lock:
            events = list(self.events)
            held = sorted(self.held)
        for name in held:
            events.append((stamp, name, 0))
        return events

    def elapsed(self):
        return time.perf_counter() - self.begin

    def snapshot(self, start):
        with self.lock:
            events = self.events[start:]
            held = sorted(self.held)
        try:
            axes = {k: v for k, v in dict(self.axis_last).items() if v}
        except RuntimeError:
            axes = {}
        return events, held, axes

    def count(self):
        with self.lock:
            return len(self.events)


class Editor(tk.Frame):
    def __init__(self, master, theme, font):
        super().__init__(master, bg=theme["bg"])
        self.theme = theme
        self.font = font
        self.gutter = tk.Canvas(self, width=52, highlightthickness=0, bg=theme["gutter"])
        self.text = tk.Text(
            self, wrap="none", undo=True, font=font, bg=theme["bg"], fg=theme["fg"],
            insertbackground=theme["fg"], selectbackground=theme["sel"], selectforeground=theme["fg"],
            relief="flat", borderwidth=0, highlightthickness=0, padx=8, pady=6,
        )
        self.yscroll = ttk.Scrollbar(self, orient="vertical", command=self.text.yview, style="Vertical.TScrollbar")
        self.xscroll = ttk.Scrollbar(self, orient="horizontal", command=self.text.xview, style="Horizontal.TScrollbar")
        self.text.configure(yscrollcommand=self.on_yscroll, xscrollcommand=self.xscroll.set)
        self.gutter.grid(row=0, column=0, sticky="ns")
        self.text.grid(row=0, column=1, sticky="nsew")
        self.yscroll.grid(row=0, column=2, sticky="ns")
        self.xscroll.grid(row=1, column=1, sticky="ew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        for tag in ("kw", "const", "num", "wait", "comment"):
            self.text.tag_configure(tag, foreground=theme[tag])
        self.text.tag_configure("errline", background=theme["err_bg"])
        self.text.tag_configure("warn", foreground=theme["warn"], underline=True)
        self.text.tag_configure("hl", background=theme["sel"])
        self.text.tag_configure("err", foreground=theme["err_fg"], underline=True)
        self.text.tag_raise("err")
        self.text.bind("<Configure>", lambda e: self.redraw())
        self.text.bind("<Key>", lambda e: self.clear_errors(), add="+")

    def on_yscroll(self, first, last):
        self.yscroll.set(first, last)
        self.redraw()

    def redraw(self):
        self.gutter.delete("all")
        index = self.text.index("@0,0")
        previous = None
        while index != previous:
            info = self.text.dlineinfo(index)
            if info is None:
                break
            number = index.split(".")[0]
            self.gutter.create_text(44, info[1], anchor="ne", text=number, fill=self.theme["gutter_fg"], font=self.font)
            previous = index
            index = self.text.index(f"{index}+1line")

    def get(self):
        return self.text.get("1.0", "end-1c")

    def set(self, value):
        self.text.delete("1.0", "end")
        self.text.insert("1.0", value)
        self.text.edit_reset()
        self.redraw()

    def tag_lines(self, lines, first, patterns):
        for offset, line in enumerate(lines):
            number = first + offset
            for tag, rx in patterns:
                for m in rx.finditer(line):
                    self.text.tag_add(tag, f"{number}.{m.start()}", f"{number}.{m.end()}")

    def highlight(self, lang):
        patterns = GPC_PATTERNS if lang == "GPC" else CFG_PATTERNS
        for tag, _ in patterns:
            self.text.tag_remove(tag, "1.0", "end")
        self.tag_lines(self.get().split("\n"), 1, patterns)
        self.text.tag_raise("comment")

    def replace(self, value, lang):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", value)
        self.text.tag_remove("hl", "1.0", "end")
        self.highlight(lang)
        self.text.configure(state="disabled")
        self.text.see("1.0")
        self.redraw()

    def append(self, value, lang):
        patterns = GPC_PATTERNS if lang == "GPC" else CFG_PATTERNS
        self.text.configure(state="normal")
        first = int(self.text.index("end-1c").split(".")[0])
        self.text.insert("end-1c", value)
        self.tag_lines(value.rstrip("\n").split("\n"), first, patterns)
        self.text.tag_raise("comment")
        self.text.configure(state="disabled")
        self.text.see("end")
        self.redraw()

    def select_all(self):
        self.text.tag_add("hl", "1.0", "end-1c")
        self.text.tag_add("sel", "1.0", "end-1c")

    def clear_errors(self):
        self.text.tag_remove("err", "1.0", "end")
        self.text.tag_remove("errline", "1.0", "end")
        self.text.tag_remove("warn", "1.0", "end")

    def mark_warnings(self, marks):
        self.text.tag_remove("warn", "1.0", "end")
        for number, start, end, _ in marks:
            self.text.tag_add("warn", f"{number}.{start}", f"{number}.{end}")

    def mark_errors(self, errors):
        self.clear_errors()
        for number, start, end, _ in errors:
            self.text.tag_add("errline", f"{number}.0", f"{number}.0 lineend+1c")
            self.text.tag_add("err", f"{number}.{start}", f"{number}.{end}")
        if errors:
            self.text.see(f"{errors[0][0]}.0")
            self.redraw()


class App:
    def __init__(self):
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
        self.cfg = self.load_config()
        self.root = tk.Tk()
        self.root.title("CFG \u21c4 GPC Converter")
        try:
            base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
            self.root.iconbitmap(default=os.path.join(base, "icon.ico"))
        except tk.TclError:
            pass
        self.root.minsize(900, 560)
        self.theme_name = self.cfg.get("theme", "dark")
        if self.theme_name not in THEMES:
            self.theme_name = "dark"
        self.auto_detect = tk.BooleanVar(value=self.cfg.get("auto_detect", True))
        self.wait_text = tk.StringVar(value=str(self.cfg.get("wait_ms", WAIT_MS)))
        self.tap_text = tk.StringVar(value=str(self.cfg.get("tap_ms", TAP_MS)))
        self.prone_text = tk.StringVar(value=str(self.cfg.get("prone_ms", PRONE_MS)))
        self.in_type = tk.StringVar(value="GPC")
        self.expand_vstr = tk.BooleanVar(value=self.cfg.get("expand_vstr", True))
        self.use_combos = tk.BooleanVar(value=self.cfg.get("combos", True))
        self.xbox = tk.BooleanVar(value=self.cfg.get("xbox", False))
        self.spins = tk.BooleanVar(value=self.cfg.get("spins", True))
        self.spins_back = tk.BooleanVar(value=self.cfg.get("spins_back", False))
        self.only = None
        self.tool_win = None
        self.out_type = tk.StringVar(value="CFG")
        self.paths = {"in": None, "out": None}
        self.binds = dict(DEFAULT_BINDS)
        self.editors = {}
        self.detected = False
        self.recording = False
        self.rec_state = None
        self.rec_win = None
        self.rec_seen = 0
        self.rec_left = 0
        self.rec_last = 0.0
        self.rec_script = ""
        self.rec_editor = None
        self.add_win = None
        self.last_key = "in"
        self.file_info = {}
        self.popup = None
        self.debounce = None
        self.hub = ControllerHub()
        families = set(tkfont.families())
        family = "Consolas" if "Consolas" in families else ("DejaVu Sans Mono" if "DejaVu Sans Mono" in families else "Courier New")
        self.mono = (family, 11)
        self.ui = ("Segoe UI" if "Segoe UI" in families else "TkDefaultFont", 10)
        self.maximize()
        self.build()
        self.bind_keys()
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.root.after(400, self.poll_controller)
        self.root.mainloop()

    def load_config(self):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as handle:
                data = json.load(handle)
                return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def save_config(self):
        self.cfg.update(
            theme=self.theme_name,
            auto_detect=self.auto_detect.get(),
            wait_ms=self.wait_text.get(),
            tap_ms=self.tap_text.get(),
            prone_ms=self.prone_text.get(),
            expand_vstr=self.expand_vstr.get(),
            combos=self.use_combos.get(),
            xbox=self.xbox.get(),
            spins=self.spins.get(),
            spins_back=self.spins_back.get(),
        )
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as handle:
                json.dump(self.cfg, handle)
        except OSError:
            pass

    def maximize(self):
        try:
            self.root.state("zoomed")
        except tk.TclError:
            try:
                self.root.attributes("-zoomed", True)
            except tk.TclError:
                width = self.root.winfo_screenwidth()
                height = self.root.winfo_screenheight()
                self.root.geometry(f"{width}x{height}+0+0")

    def quit(self):
        self.save_config()
        self.hub.running = False
        self.rec_state = None
        self.root.destroy()

    def bind_keys(self):
        pairs = [
            (("<Control-s>", "<Control-S>"), lambda: self.save(False)),
            (("<Control-Alt-s>", "<Control-Alt-S>"), lambda: self.save(True)),
            (("<Control-o>", "<Control-O>"), self.open_file),
            (("<F5>", "<Control-Return>"), lambda: self.convert(True)),
            (("<F9>",), self.toggle_record),
        ]
        for sequences, action in pairs:
            for sequence in sequences:
                self.root.bind_all(sequence, lambda e, a=action: (a(), "break")[1])

    def style_ttk(self):
        t = self.t
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "TCombobox", fieldbackground=t["btn"], background=t["btn"], foreground=t["fg"],
            arrowcolor=t["fg"], bordercolor=t["btn_border"], lightcolor=t["btn"], darkcolor=t["btn"],
            selectbackground=t["btn"], selectforeground=t["fg"],
        )
        style.map(
            "TCombobox", fieldbackground=[("readonly", t["btn"])], foreground=[("readonly", t["fg"])],
            selectbackground=[("readonly", t["btn"])], selectforeground=[("readonly", t["fg"])],
        )
        for name in ("Vertical.TScrollbar", "Horizontal.TScrollbar"):
            style.configure(
                name, background=t["scroll"], troughcolor=t["bg"], bordercolor=t["bg"], lightcolor=t["scroll"],
                darkcolor=t["scroll"], arrowcolor=t["muted"], relief="flat", gripcount=0,
            )
            style.map(
                name, background=[("active", t["scroll_hot"]), ("pressed", t["scroll_hot"])],
                lightcolor=[("active", t["scroll_hot"]), ("pressed", t["scroll_hot"])],
                darkcolor=[("active", t["scroll_hot"]), ("pressed", t["scroll_hot"])],
                arrowcolor=[("active", t["fg"]), ("pressed", t["fg"])],
            )
        self.root.option_add("*TCombobox*Listbox.background", t["panel"])
        self.root.option_add("*TCombobox*Listbox.foreground", t["fg"])
        self.root.option_add("*TCombobox*Listbox.selectBackground", t["menu_active"])
        self.root.option_add("*TCombobox*Listbox.selectForeground", t["fg"])

    def build(self):
        saved = {}
        for key, editor in self.editors.items():
            saved[key] = editor.get()
        for widget in self.root.winfo_children():
            widget.destroy()
        self.t = THEMES[self.theme_name]
        t = self.t
        self.root.configure(bg=t["line"])
        self.style_ttk()
        self.build_menubar()
        self.build_toolbar()
        self.build_status()
        self.build_panes()
        for key, value in saved.items():
            self.editors[key].set(value)
        self.refresh_tabs()
        self.rehighlight()

    def label(self, parent, text="", fg=None, bg=None, **kw):
        return tk.Label(parent, text=text, bg=bg or parent.cget("bg"), fg=fg or self.t["fg"], font=self.ui, **kw)

    def build_menubar(self):
        t = self.t
        bar = tk.Frame(self.root, bg=t["bar"], height=30)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        for name in ("File", "Add", "Tools", "Preferences", "Help"):
            item = self.label(bar, name, padx=12, pady=4)
            item.pack(side="left", padx=2, pady=2)
            item.bind("<Enter>", lambda e, w=item: w.configure(bg=t["menu_active"]))
            item.bind("<Leave>", lambda e, w=item: w.configure(bg=t["bar"]))
            item.bind("<Button-1>", lambda e, n=name, w=item: self.open_menu(n, w))

    def new_menu(self):
        t = self.t
        return tk.Menu(
            self.root, tearoff=0, bg=t["panel"], fg=t["fg"], activebackground=t["menu_active"],
            activeforeground=t["fg"], bd=1, relief="solid", font=self.ui,
        )

    def open_menu(self, name, widget):
        menu = self.new_menu()
        if name == "File":
            menu.add_command(label="Save", accelerator="Ctrl+S", command=lambda: self.save(False))
            menu.add_command(label="Save as\u2026", accelerator="Ctrl+Alt+S", command=lambda: self.save(True))
            menu.add_command(label="Open file\u2026", accelerator="Ctrl+O", command=self.open_file)
            recent = self.new_menu()
            items = [p for p in self.cfg.get("recent", []) if os.path.exists(p)]
            if items:
                for path in items:
                    recent.add_command(label=path, command=lambda p=path: self.open_file(p))
            else:
                recent.add_command(label="(none)", state="disabled")
            menu.add_cascade(label="Open recent", menu=recent)
            menu.add_separator()
            menu.add_command(label="Exit", command=self.quit)
        elif name == "Add":
            menu.add_command(label="GPC\u2026  add this code to a Zen script", command=lambda: self.add_to("GPC"))
            menu.add_command(label="CFG\u2026  add this code to a config file", command=lambda: self.add_to("CFG"))
        elif name == "Tools":
            menu.add_command(label="Set picker\u2026", command=self.open_sets)
            menu.add_command(label="Button mapping\u2026", command=self.open_mapping)
            menu.add_command(label="Timing settings\u2026", command=self.open_timing)
            menu.add_separator()
            menu.add_command(label="Round-trip check", command=self.round_trip_check)
        elif name == "Preferences":
            menu.add_checkbutton(label="Auto-detect input type", variable=self.auto_detect, command=self.on_pref)
            menu.add_separator()
            menu.add_checkbutton(label="Wrap each set in a combo", variable=self.use_combos, command=self.on_opt)
            menu.add_checkbutton(label="Expand vstr chains", variable=self.expand_vstr, command=self.on_opt)
            menu.add_checkbutton(label="Spins: cl_yawspeed to stick strength", variable=self.spins, command=self.on_opt)
            menu.add_checkbutton(label="GPC to CFG: stick strength to cl_yawspeed", variable=self.spins_back, command=self.on_opt)
            menu.add_checkbutton(label="Output Xbox button names (XB1_)", variable=self.xbox, command=self.on_opt)
            menu.add_separator()
            theme = tk.StringVar(value=self.theme_name)
            menu.add_radiobutton(label="Dark mode", variable=theme, value="dark", command=lambda: self.set_theme("dark"))
            menu.add_radiobutton(label="Light mode", variable=theme, value="light", command=lambda: self.set_theme("light"))
        else:
            menu.add_command(label="Keyboard shortcuts", command=lambda: self.show_info("Keyboard shortcuts", self.text_shortcuts()))
            menu.add_command(label="Button reference (PS5 \u2194 config)", command=lambda: self.show_info("Button reference", self.text_buttons()))
            menu.add_command(label="Wait and frame conversion", command=lambda: self.show_info("Wait and frame conversion", self.text_wait()))
            menu.add_command(label="Press and release rules", command=lambda: self.show_info("Press and release rules", self.text_rules()))
            menu.add_command(label="New in 1.1", command=lambda: self.show_info("New in 1.1", self.text_features()))
            menu.add_separator()
            menu.add_command(label="About", command=lambda: self.show_info("About", self.text_about()))
            menu.add_separator()
            menu.add_command(label=AUTHOR, state="disabled")
        menu.tk_popup(widget.winfo_rootx(), widget.winfo_rooty() + widget.winfo_height())

    def build_toolbar(self):
        t = self.t
        bar = tk.Frame(self.root, bg=t["panel"], height=50)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        muted = dict(fg=t["muted"])

        def sep():
            tk.Frame(bar, bg=t["btn_border"], width=1, height=24).pack(side="left", padx=10, pady=13)

        self.label(bar, "Input type", **muted).pack(side="left", padx=(14, 6))
        box = ttk.Combobox(bar, textvariable=self.in_type, values=("GPC", "CFG"), state="readonly", width=6)
        box.pack(side="left")
        box.bind("<<ComboboxSelected>>", lambda e: self.on_type("in"))
        self.label(bar, "\u2192", fg=t["muted"]).pack(side="left", padx=10)
        self.label(bar, "Output type", **muted).pack(side="left", padx=(0, 6))
        box = ttk.Combobox(bar, textvariable=self.out_type, values=("GPC", "CFG"), state="readonly", width=6)
        box.pack(side="left")
        box.bind("<<ComboboxSelected>>", lambda e: self.on_type("out"))
        sep()
        self.label(bar, "Auto-detect input:", **muted).pack(side="left")
        self.detect_label = self.label(bar, "", fg=t["ok"])
        self.detect_label.pack(side="left", padx=6)
        sep()
        for caption, var in (("ms per wait", self.wait_text), ("Tap ms", self.tap_text), ("Prone ms", self.prone_text)):
            self.label(bar, caption, **muted).pack(side="left", padx=(0, 6))
            entry = tk.Entry(
                bar, textvariable=var, width=5, justify="right", bg=t["btn"], fg=t["fg"],
                insertbackground=t["fg"], relief="flat", highlightthickness=1, highlightbackground=t["btn_border"],
                highlightcolor=t["btn_border"], font=self.mono,
            )
            entry.pack(side="left", padx=(0, 10))
            entry.bind("<KeyRelease>", self.on_timing_typed)
        self.button(bar, "Convert", lambda: self.convert(True)).pack(side="right", padx=(8, 14), pady=9)
        self.rec_btn = self.button(bar, "\u25cf Record", self.toggle_record)
        self.rec_btn.pack(side="right", padx=4, pady=9)
        self.ctl_label = self.label(bar, "Controller: none", fg=t["muted"])
        self.ctl_label.pack(side="right", padx=10)
        self.update_detect_label()

    def button(self, parent, text, command):
        t = self.t
        return tk.Button(
            parent, text=text, command=command, bg=t["btn"], fg=t["fg"], activebackground=t["menu_active"],
            activeforeground=t["fg"], relief="flat", bd=0, highlightthickness=1, highlightbackground=t["btn_border"],
            padx=16, pady=4, font=self.ui, cursor="hand2", disabledforeground=t["muted"],
        )

    def build_status(self):
        t = self.t
        outer = tk.Frame(self.root, bg=t["bg"])
        outer.pack(side="bottom", fill="x")
        tk.Frame(outer, bg=t["border"], height=1).pack(fill="x")
        bar = tk.Frame(outer, bg=t["bg"], height=26)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        small = (self.ui[0], 9)
        self.st_input = tk.Label(bar, bg=t["bg"], fg=t["fg"], font=small)
        self.st_pos = tk.Label(bar, bg=t["bg"], fg=t["fg"], font=small, text="Ln 1, Col 1")
        self.st_wait = tk.Label(bar, bg=t["bg"], fg=t["fg"], font=small)
        self.st_msg = tk.Label(bar, bg=t["bg"], fg=t["muted"], font=small)
        for widget in (self.st_input, self.st_pos, self.st_wait, self.st_msg):
            widget.pack(side="left", padx=12)
        mode = "Dark Mode" if self.theme_name == "dark" else "Light Mode"
        parts = [AUTHOR, f"Ver.{VERSION}", "UTF-8", mode]
        for index, text in enumerate(reversed(parts)):
            tk.Label(bar, text=text, bg=t["bg"], fg=t["fg"], font=small).pack(side="right", padx=6)
            if index < len(parts) - 1:
                tk.Label(bar, text="|", bg=t["bg"], fg=t["btn_border"], font=small).pack(side="right")
        self.update_status_input()

    def build_panes(self):
        t = self.t
        area = tk.Frame(self.root, bg=t["line"])
        area.pack(fill="both", expand=True, padx=6, pady=6)
        area.grid_columnconfigure(0, weight=1, uniform="pane")
        area.grid_columnconfigure(1, weight=1, uniform="pane")
        area.grid_rowconfigure(0, weight=1)
        self.tabs = {}
        self.editors = {}
        for column, key in enumerate(("in", "out")):
            pane = tk.Frame(area, bg=t["border"], padx=1, pady=1)
            pane.grid(row=0, column=column, sticky="nsew", padx=(0, 3) if column == 0 else (3, 0))
            strip = tk.Frame(pane, bg=t["bar"], height=30)
            strip.pack(fill="x")
            strip.pack_propagate(False)
            tab = tk.Label(strip, bg=t["bg"], fg=t["fg"], font=self.ui, padx=16)
            tab.pack(side="left", fill="y", pady=(2, 0))
            self.tabs[key] = tab
            editor = Editor(pane, t, self.mono)
            editor.pack(fill="both", expand=True)
            self.editors[key] = editor
            editor.text.bind("<KeyRelease>", lambda e, k=key: self.on_key(k), add="+")
            editor.text.bind("<ButtonRelease-1>", lambda e: self.update_pos(), add="+")
            editor.text.bind("<FocusIn>", lambda e, k=key: (setattr(self, "last_key", k), self.update_pos()), add="+")
        self.editors["in"].text.bind("<<Paste>>", lambda e: self.root.after(60, self.on_paste), add="+")

    def pane_names(self):
        names = {}
        for key, lang in (("in", self.in_type.get()), ("out", self.out_type.get())):
            path = self.paths[key]
            ext = ".gpc" if lang == "GPC" else ".cfg"
            base = os.path.basename(path) if path else "script" + ext
            role = "Input" if key == "in" else "Output"
            names[key] = f"{base}  \u25cf {role} ({lang})" + ("" if key == "in" else ", editable")
        return names

    def refresh_tabs(self):
        for key, text in self.pane_names().items():
            self.tabs[key].configure(text=text)

    def rehighlight(self):
        self.editors["in"].highlight(self.in_type.get())
        self.editors["out"].highlight(self.out_type.get())

    def focus_key(self):
        try:
            widget = self.root.focus_get()
        except KeyError:
            widget = None
        for key, editor in self.editors.items():
            if widget is editor.text:
                self.last_key = key
                return key
        return self.last_key if self.last_key in self.editors else "in"

    def update_pos(self):
        key = self.focus_key()
        line, col = self.editors[key].text.index("insert").split(".")
        self.st_pos.configure(text=f"Ln {line}, Col {int(col) + 1}")

    def update_detect_label(self):
        self.detect_label.configure(text="ON" if self.auto_detect.get() else "OFF", fg=self.t["ok"] if self.auto_detect.get() else self.t["muted"])

    def update_status_input(self):
        suffix = " (auto-detected)" if self.detected and self.auto_detect.get() else ""
        self.st_input.configure(text=f"Input: {self.in_type.get()}{suffix}")

    def set_msg(self, text):
        self.st_msg.configure(text=text)

    def on_pref(self):
        self.update_detect_label()
        self.update_status_input()
        self.save_config()

    def set_theme(self, name):
        if self.rec_state is not None:
            self.set_msg("Finish the recording before changing the theme")
            return
        self.close_add()
        self.close_tool()
        self.theme_name = name
        self.save_config()
        self.build()

    def on_type(self, side):
        if side == "in":
            self.out_type.set("CFG" if self.in_type.get() == "GPC" else "GPC")
        else:
            self.in_type.set("CFG" if self.out_type.get() == "GPC" else "GPC")
        self.detected = False
        self.update_status_input()
        self.refresh_tabs()
        self.rehighlight()

    def on_key(self, key):
        self.update_pos()
        if key == "in":
            if self.debounce:
                self.root.after_cancel(self.debounce)
            self.debounce = self.root.after(400, self.after_typing)
        else:
            self.editors["out"].highlight(self.out_type.get())

    def after_typing(self):
        self.debounce = None
        self.apply_detection()
        self.editors["in"].highlight(self.in_type.get())

    def on_paste(self):
        self.only = None
        self.apply_detection()
        self.editors["in"].highlight(self.in_type.get())
        if self.auto_detect.get():
            self.convert(False)

    def apply_detection(self):
        if not self.auto_detect.get():
            return
        found = detect_type(self.editors["in"].get())
        if found:
            self.in_type.set(found)
            self.out_type.set("CFG" if found == "GPC" else "GPC")
            self.detected = True
            self.update_status_input()
            self.refresh_tabs()

    def number(self, var, default):
        try:
            value = float(var.get())
            if value > 0:
                return value
        except ValueError:
            pass
        return default

    def wait_ms(self):
        return self.number(self.wait_text, WAIT_MS)

    def tap_ms(self):
        return self.number(self.tap_text, TAP_MS)

    def prone_ms(self):
        return self.number(self.prone_text, PRONE_MS)

    def on_timing_typed(self, event=None):
        self.save_config()

    def numeric_map(self, key):
        data = self.cfg.get(key, {})
        out = {}
        if isinstance(data, dict):
            for name, value in data.items():
                try:
                    value = float(value)
                except (TypeError, ValueError):
                    continue
                if value > 0:
                    out[name] = value
        return out

    def yaw_max(self):
        try:
            value = float(self.cfg.get("yaw_max", YAW_MAX))
            if value > 0:
                return value
        except (TypeError, ValueError):
            pass
        return float(YAW_MAX)

    def opts(self, only=True):
        mapping = self.cfg.get("custom_map", {})
        return dict(
            custom=dict(mapping) if isinstance(mapping, dict) else {},
            lag=self.numeric_map("lag_table"),
            taps=self.numeric_map("tap_map"),
            yaw_max=self.yaw_max(),
            expand_vstr=self.expand_vstr.get(),
            combos=self.use_combos.get(),
            xbox=self.xbox.get(),
            spins=self.spins.get(),
            spins_back=self.spins_back.get(),
            only=self.only if only else None,
        )

    def on_opt(self):
        self.save_config()
        if self.editors["in"].get().strip():
            self.convert(False)

    def convert(self, notify):
        editor = self.editors["in"]
        if self.auto_detect.get():
            self.apply_detection()
        text = editor.get()
        frame_ms = self.wait_ms()
        tap_ms = self.tap_ms()
        prone_ms = self.prone_ms()
        opts = self.opts()
        if self.in_type.get() == "GPC":
            result, info = gpc_to_cfg(text, self.binds, frame_ms, tap_ms, prone_ms, opts)
        else:
            result, info = cfg_to_gpc(text, self.binds, frame_ms, tap_ms, prone_ms, opts)
            self.binds = info["binds"]
        self.editors["out"].set(result)
        self.refresh_tabs()
        self.rehighlight()
        errors = info["errors"]
        editor.mark_errors(errors)
        editor.mark_warnings(info.get("marks", []))
        self.st_wait.configure(text=info["note"] or "")
        summary = []
        if errors:
            summary.append(f"{len(errors)} error(s)")
        if info["unmapped"]:
            summary.append(f"{info['unmapped']} unmapped (Tools > Button mapping)")
        if info.get("tight"):
            summary.append(f"{info['tight']} tight taps (underlined)")
        if info.get("lag_missing"):
            summary.append("no lag value for sv_padpackets " + ", ".join(info["lag_missing"]))
        if info["skipped"]:
            summary.append(f"{info['skipped']} skipped")
        shown, total = info.get("sets", (0, 0))
        if self.only is not None and self.in_type.get() == "CFG":
            summary.append(f"{shown} of {total} sets")
        self.set_msg("Converted" + (": " + ", ".join(summary) if summary else ""))
        if errors and notify:
            self.error_popup(f"Line {errors[0][0]}: {errors[0][3]}")

    def read_file(self, path):
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read()

    def add_recent(self, path):
        recent = [p for p in self.cfg.get("recent", []) if p != path]
        recent.insert(0, path)
        self.cfg["recent"] = recent[:10]
        self.save_config()

    def open_file(self, path=None):
        if not path:
            path = filedialog.askopenfilename(
                parent=self.root, filetypes=[("Script files", "*.gpc *.cfg *.txt"), ("All files", "*.*")]
            )
        if not path:
            return
        try:
            content, encoding, newline = read_text_file(path)
            self.file_info[path] = (encoding, newline)
        except OSError as exc:
            self.error_popup(f"Could not open the file: {exc.strerror or exc}")
            return
        extension = os.path.splitext(path)[1].lower()
        kind = {".gpc": "GPC", ".cfg": "CFG"}.get(extension) or detect_type(content) or self.in_type.get()
        self.in_type.set(kind)
        self.out_type.set("CFG" if kind == "GPC" else "GPC")
        self.detected = extension not in (".gpc", ".cfg")
        self.paths["in"] = path
        self.paths["out"] = None
        self.only = None
        self.editors["in"].set(content)
        self.add_recent(path)
        self.update_status_input()
        self.convert(False)
        self.set_msg("Opened " + os.path.basename(path))

    def save(self, ask):
        key = self.focus_key()
        editor = self.editors[key]
        lang = self.in_type.get() if key == "in" else self.out_type.get()
        editor.clear_errors()
        errors = check_code(editor.get(), lang, self.binds)
        if errors:
            editor.mark_errors(errors)
            self.error_popup(f"Line {errors[0][0]}: {errors[0][3]}")
            return
        path = self.paths[key]
        extension = ".gpc" if lang == "GPC" else ".cfg"
        if ask or not path:
            other = self.paths["out" if key == "in" else "in"]
            if path:
                name = os.path.basename(path)
            elif other:
                name = os.path.splitext(os.path.basename(other))[0] + extension
            else:
                name = "script" + extension
            options = dict(
                parent=self.root, defaultextension=extension,
                filetypes=[(f"{lang} files", f"*{extension}"), ("All files", "*.*")], initialfile=name,
            )
            folder = os.path.dirname(path or other or "")
            if folder and os.path.isdir(folder):
                options["initialdir"] = folder
            path = filedialog.asksaveasfilename(**options)
            if not path:
                return
        encoding, newline = self.file_info.get(path, ("utf-8", "\n"))
        try:
            with open(path, "wb") as handle:
                handle.write(encode_text(editor.get(), encoding, newline))
        except OSError as exc:
            self.error_popup(f"Could not save the file: {exc.strerror or exc}")
            return
        self.file_info[path] = (encoding, newline)
        self.paths[key] = path
        self.add_recent(path)
        self.refresh_tabs()
        self.set_msg("Saved " + os.path.basename(path))
        self.toast("project saved!")

    def close_add(self):
        if self.add_win is not None:
            try:
                self.add_win.destroy()
            except tk.TclError:
                pass
            self.add_win = None

    def add_to(self, lang):
        key = "in" if self.in_type.get() == lang else "out"
        code = self.editors[key].get().strip("\n")
        self.open_add(lang, key, code)

    def open_add(self, lang, key, code):
        self.close_add()
        t = self.t
        extension = ".gpc" if lang == "GPC" else ".cfg"
        win = tk.Toplevel(self.root)
        self.hide(win)
        self.add_win = win
        win.title(f"Add {lang} code to a file")
        win.configure(bg=t["panel"])
        win.transient(self.root)
        win.minsize(520, 560)
        width, height = 620, 680
        x = self.root.winfo_rootx() + (self.root.winfo_width() - width) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - height) // 2
        win.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")
        path_var = tk.StringVar()
        wrap_var = tk.BooleanVar(value=True)
        wrappable = lang == "GPC" and can_wrap_combo(code)

        buttons = tk.Frame(win, bg=t["panel"])
        buttons.pack(side="bottom", fill="x", padx=18, pady=14)
        status = tk.Label(
            win, text="", bg=t["panel"], fg=t["muted"], font=self.ui, wraplength=width - 60, justify="left", anchor="w",
        )
        status.pack(side="bottom", fill="x", padx=18, pady=(8, 0))
        if wrappable:
            tk.Checkbutton(
                win, text="Wrap it in a combo (wait() only works inside a combo in Zen Studio)", variable=wrap_var,
                bg=t["panel"], fg=t["fg"], selectcolor=t["btn"], activebackground=t["panel"], activeforeground=t["fg"],
                highlightthickness=0, bd=0, font=self.ui, anchor="w",
            ).pack(side="bottom", fill="x", padx=18, pady=(8, 0))

        tk.Label(win, text=f"Add {lang} code to a file", bg=t["panel"], fg=t["fg"], font=(self.ui[0], 13, "bold")).pack(pady=(16, 2))
        what = "the Zen Studio script (.gpc)" if lang == "GPC" else "the config file (.cfg)"
        tk.Label(
            win, text=f"Choose {what} that holds your code. The code below is added to the end of it.",
            bg=t["panel"], fg=t["muted"], font=self.ui, wraplength=width - 60, justify="center",
        ).pack(padx=18)
        row = tk.Frame(win, bg=t["panel"])
        row.pack(fill="x", padx=18, pady=(12, 0))
        entry = tk.Entry(
            row, textvariable=path_var, bg=t["btn"], fg=t["fg"], insertbackground=t["fg"], relief="flat",
            highlightthickness=1, highlightbackground=t["btn_border"], highlightcolor=t["btn_border"], font=self.mono,
        )
        entry.pack(side="left", fill="x", expand=True, ipady=4)

        def browse():
            chosen = filedialog.askopenfilename(
                parent=win, title=f"Choose the {lang} file to add to",
                filetypes=[(f"{lang} files", f"*{extension} *.txt"), ("All files", "*.*")],
            )
            win.lift()
            win.focus_force()
            if chosen:
                path_var.set(chosen)

        self.button(row, "Browse\u2026", browse).pack(side="left", padx=(8, 0))

        recents = [
            p for p in self.cfg.get("recent", [])
            if os.path.exists(p) and os.path.splitext(p)[1].lower() in (extension, ".txt")
        ]
        if recents:
            tk.Label(win, text="Recent files", bg=t["panel"], fg=t["muted"], font=self.ui, anchor="w").pack(fill="x", padx=18, pady=(10, 2))
            box = tk.Listbox(
                win, height=min(4, len(recents)), bg=t["bg"], fg=t["fg"], selectbackground=t["sel"], selectforeground=t["fg"],
                relief="flat", highlightthickness=1, highlightbackground=t["border"], highlightcolor=t["border"],
                activestyle="none", font=self.ui, exportselection=False,
            )
            for item in recents:
                box.insert("end", item)
            box.pack(fill="x", padx=18)

            def pick(event):
                chosen = box.curselection()
                if chosen:
                    path_var.set(box.get(chosen[0]))

            box.bind("<<ListboxSelect>>", pick)

        pane = tk.Frame(win, bg=t["border"], padx=1, pady=1)
        pane.pack(fill="both", expand=True, padx=18, pady=(12, 0))
        strip = tk.Frame(pane, bg=t["bar"], height=30)
        strip.pack(fill="x")
        strip.pack_propagate(False)
        tk.Label(
            strip, text=f"to add{extension}  \u25cf Code that will be added ({lang})", bg=t["bg"], fg=t["fg"], font=self.ui, padx=16,
        ).pack(side="left", fill="y", pady=(2, 0))
        preview = Editor(pane, t, self.mono)
        preview.pack(fill="both", expand=True)
        preview.replace(code + "\n" if code else "", lang)

        add_btn = self.button(buttons, "Add to file", lambda: do_add())
        add_btn.pack(side="right")
        open_btn = self.button(buttons, "Open file", lambda: open_it())
        close_btn = self.button(buttons, "Close", self.close_add)
        close_btn.pack(side="right", padx=(0, 8))
        state = dict(done=None)

        def set_status(text, color):
            status.configure(text=text, fg=color)

        def on_path(*args):
            state["done"] = None
            open_btn.pack_forget()
            if code:
                add_btn.configure(state="normal")
                set_status("", t["muted"])

        def open_it():
            target = state["done"]
            self.close_add()
            if target:
                self.open_file(target)

        def do_add():
            path = path_var.get().strip().strip('"')
            if not code:
                return
            if not path or not os.path.isfile(path):
                set_status("Choose the file first. Use Browse or pick one from the recent files.", t["err_line"])
                return
            other = {".gpc": "GPC", ".cfg": "CFG"}.get(os.path.splitext(path)[1].lower())
            if other and other != lang:
                set_status(f"That is a {other} file. Choose a {extension} file to add {lang} code to.", t["err_line"])
                return
            source = self.editors[key]
            source.clear_errors()
            errors = check_code(code, lang, self.binds)
            if errors:
                source.mark_errors(errors)
                self.error_popup(f"Line {errors[0][0]}: {errors[0][3]}")
                return
            try:
                first, last, combo = append_to_file(path, code, lang, wrappable and wrap_var.get())
            except (OSError, UnicodeError) as exc:
                self.error_popup(f"Could not add to the file: {getattr(exc, 'strerror', None) or exc}")
                return
            name = os.path.basename(path)
            where = f"Added to {name}, lines {first}\u2013{last}. It is at the very end of the file: open it and press Ctrl+End to jump there."
            if combo:
                where += f" Your code is in combo {combo}, run it with combo_run({combo}); inside main."
            elif lang == "GPC" and re.search(r"(?m)^combo\s+\w+", code):
                where += " The combos sit at the top level. Call each one from main with combo_run(name);."
            elif lang == "GPC":
                where += " In Zen Studio, move it inside main { } or a combo if it is not already."
            set_status(where, t["ok"])
            state["done"] = path
            add_btn.configure(state="disabled")
            open_btn.pack(side="right", padx=(0, 8))
            self.add_recent(path)
            self.set_msg(f"Added {lang} code to {name}")
            self.toast("code added!")

        path_var.trace_add("write", on_path)
        if not code:
            add_btn.configure(state="disabled")
            set_status(f"There is no {lang} code in the editor yet. Type or convert some first, then try again.", t["err_line"])
        win.protocol("WM_DELETE_WINDOW", self.close_add)
        win.bind("<Escape>", lambda e: self.close_add())
        entry.focus_set()
        self.fade_in(win)

    def close_tool(self):
        if self.tool_win is not None:
            try:
                self.tool_win.destroy()
            except tk.TclError:
                pass
            self.tool_win = None

    def make_dialog(self, title, width, height):
        self.close_tool()
        t = self.t
        win = tk.Toplevel(self.root)
        self.hide(win)
        win.title(title)
        win.configure(bg=t["panel"])
        win.transient(self.root)
        win.minsize(min(width, 420), min(height, 400))
        x = self.root.winfo_rootx() + (self.root.winfo_width() - width) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - height) // 2
        win.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")
        win.protocol("WM_DELETE_WINDOW", self.close_tool)
        win.bind("<Escape>", lambda e: self.close_tool())
        self.tool_win = win
        return win

    def dialog_head(self, win, title, hint, width):
        t = self.t
        buttons = tk.Frame(win, bg=t["panel"])
        buttons.pack(side="bottom", fill="x", padx=18, pady=14)
        status = tk.Label(
            win, text="", bg=t["panel"], fg=t["muted"], font=self.ui, wraplength=width - 60, justify="left", anchor="w",
        )
        status.pack(side="bottom", fill="x", padx=18, pady=(8, 0))
        tk.Label(win, text=title, bg=t["panel"], fg=t["fg"], font=(self.ui[0], 13, "bold")).pack(pady=(16, 2))
        tk.Label(
            win, text=hint, bg=t["panel"], fg=t["muted"], font=self.ui, wraplength=width - 60, justify="center",
        ).pack(padx=18)
        return buttons, status

    def input_text(self, parent, height, content):
        t = self.t
        box = tk.Text(
            parent, height=height, wrap="none", undo=True, font=self.mono, bg=t["btn"], fg=t["fg"],
            insertbackground=t["fg"], relief="flat", highlightthickness=1, highlightbackground=t["btn_border"],
            highlightcolor=t["btn_border"], padx=8, pady=6,
        )
        box.insert("1.0", content)
        return box

    def open_mapping(self):
        t = self.t
        width, height = 460, 600
        win = self.make_dialog("Button mapping", width, height)
        buttons, status = self.dialog_head(
            win, "Button mapping",
            "Pick the Zen button each custom command is pressed with. Commands left on (none) stay as comments.", width,
        )
        grid = tk.Frame(win, bg=t["panel"])
        grid.pack(fill="x", padx=18, pady=12)
        current = self.cfg.get("custom_map", {})
        current = current if isinstance(current, dict) else {}
        values = ["(none)"] + DIGITAL_BUTTONS
        chosen = {}
        for row, cmd in enumerate(sorted(CUSTOM_CMDS)):
            self.label(grid, "+" + cmd).grid(row=row, column=0, sticky="w", pady=3)
            var = tk.StringVar(value=current.get(cmd, "(none)") if current.get(cmd) in values else "(none)")
            box = ttk.Combobox(grid, textvariable=var, values=values, state="readonly", width=18)
            box.grid(row=row, column=1, padx=(16, 0), pady=3, sticky="w")
            chosen[cmd] = var

        def save():
            mapping = {cmd: var.get() for cmd, var in chosen.items() if var.get() != "(none)"}
            self.cfg["custom_map"] = mapping
            self.save_config()
            used = {}
            for cmd, button in mapping.items():
                used.setdefault(button, []).append(cmd)
            clash = [f"{button} ({', '.join(cmds)})" for button, cmds in used.items() if len(cmds) > 1]
            if clash:
                status.configure(text="Saved. Shared buttons: " + "; ".join(clash), fg=t["err_line"])
            else:
                status.configure(text="Saved.", fg=t["ok"])
            self.on_opt()

        self.button(buttons, "Save", save).pack(side="right")
        self.button(buttons, "Close", self.close_tool).pack(side="right", padx=(0, 8))
        self.fade_in(win)

    def open_timing(self):
        t = self.t
        width, height = 580, 720
        win = self.make_dialog("Timing settings", width, height)
        buttons, status = self.dialog_head(
            win, "Timing settings", "Values you measured from your own recordings. One entry per line.", width,
        )

        def section(title, hint, rows, content):
            tk.Label(win, text=title, bg=t["panel"], fg=t["fg"], font=(self.ui[0], 10, "bold"), anchor="w").pack(
                fill="x", padx=18, pady=(12, 0))
            tk.Label(
                win, text=hint, bg=t["panel"], fg=t["muted"], font=self.ui, anchor="w", justify="left",
                wraplength=width - 60,
            ).pack(fill="x", padx=18)
            box = self.input_text(win, rows, content)
            box.pack(fill="x", padx=18, pady=(4, 0))
            return box

        lag_box = section(
            "Lag table (sv_padpackets)",
            "Length of one wait in ms for each value, like  2 = 9.5. After a sv_padpackets line the converter switches to it. "
            "Values you leave out use the ms per wait box in the toolbar.",
            6, pairs_text(self.numeric_map("lag_table")),
        )
        tap_box = section(
            "Tap length per command or button",
            "Like  attack = 50  or  PS5_R1 = 30. Anything not listed uses the Tap ms box in the toolbar.",
            6, pairs_text(self.numeric_map("tap_map")),
        )
        row = tk.Frame(win, bg=t["panel"])
        row.pack(fill="x", padx=18, pady=(14, 0))
        self.label(row, "Spin: cl_yawspeed at full stick").pack(side="left")
        yaw_var = tk.StringVar(value=f"{self.yaw_max():g}")
        entry = tk.Entry(
            row, textvariable=yaw_var, width=7, justify="right", bg=t["btn"], fg=t["fg"], insertbackground=t["fg"],
            relief="flat", highlightthickness=1, highlightbackground=t["btn_border"], highlightcolor=t["btn_border"],
            font=self.mono,
        )
        entry.pack(side="left", padx=10)

        def save():
            lag, bad_lag = parse_pairs(lag_box.get("1.0", "end"), norm_lag_key)
            taps, bad_tap = parse_pairs(tap_box.get("1.0", "end"), norm_tap_key)
            try:
                yaw = float(yaw_var.get())
                if yaw <= 0:
                    raise ValueError
            except ValueError:
                status.configure(text="Spin max must be a number above 0.", fg=t["err_line"])
                return
            if bad_lag or bad_tap:
                parts = []
                if bad_lag:
                    parts.append("lag table line " + ", ".join(map(str, bad_lag)))
                if bad_tap:
                    parts.append("tap list line " + ", ".join(map(str, bad_tap)))
                status.configure(text="Cannot read " + "; ".join(parts) + ". Use  name = number.", fg=t["err_line"])
                return
            self.cfg["lag_table"] = lag
            self.cfg["tap_map"] = taps
            self.cfg["yaw_max"] = yaw
            self.save_config()
            status.configure(text="Saved.", fg=t["ok"])
            self.on_opt()

        self.button(buttons, "Save", save).pack(side="right")
        self.button(buttons, "Close", self.close_tool).pack(side="right", padx=(0, 8))
        self.fade_in(win)

    def open_sets(self):
        if self.in_type.get() != "CFG":
            self.show_info("Set picker", "The set picker works on CFG input. Set the input type to CFG first.")
            return
        blocks = scan_cfg(self.editors["in"].get(), dict(self.binds))[0]
        labels = []
        for block in blocks:
            if block.get("global_lag"):
                continue
            label = block["label"] or ""
            if label not in labels:
                labels.append(label)
        if not labels:
            self.show_info("Set picker", "No sets found in the input. Paste or open a CFG file first.")
            return
        t = self.t
        width, height = 520, 620
        win = self.make_dialog("Set picker", width, height)
        buttons, status = self.dialog_head(
            win, "Set picker", "Choose the sets to convert, or export every set into one .gpc file.", width,
        )
        frame = tk.Frame(win, bg=t["border"], padx=1, pady=1)
        frame.pack(fill="both", expand=True, padx=18, pady=(12, 0))
        box = tk.Listbox(
            frame, selectmode="extended", bg=t["bg"], fg=t["fg"], selectbackground=t["sel"], selectforeground=t["fg"],
            relief="flat", highlightthickness=0, activestyle="none", font=self.mono, exportselection=False,
        )
        scroll = ttk.Scrollbar(frame, orient="vertical", command=box.yview, style="Vertical.TScrollbar")
        box.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        box.pack(side="left", fill="both", expand=True)
        for label in labels:
            box.insert("end", label or "(loose commands)")
        if self.only is None:
            box.selection_set(0, "end")
        else:
            for index, label in enumerate(labels):
                if label in self.only:
                    box.selection_set(index)

        def convert_selected():
            picked = [labels[i] for i in box.curselection()]
            if not picked:
                status.configure(text="Pick at least one set.", fg=t["err_line"])
                return
            self.only = set(picked) if len(picked) < len(labels) else None
            self.close_tool()
            self.convert(False)

        def export_all():
            self.close_tool()
            self.export_all_sets()

        self.button(buttons, "Convert selected", convert_selected).pack(side="right")
        self.button(buttons, "Export all\u2026", export_all).pack(side="right", padx=(0, 8))
        self.button(buttons, "Select all", lambda: box.selection_set(0, "end")).pack(side="right", padx=(0, 8))
        self.fade_in(win)

    def export_all_sets(self):
        text = self.editors["in"].get()
        result, info = cfg_to_gpc(
            text, self.binds, self.wait_ms(), self.tap_ms(), self.prone_ms(), self.opts(only=False))
        if not result:
            self.show_info("Export", "Nothing to export.")
            return
        source = self.paths["in"]
        name = (os.path.splitext(os.path.basename(source))[0] if source else "script") + ".gpc"
        options = dict(
            parent=self.root, defaultextension=".gpc", filetypes=[("GPC files", "*.gpc"), ("All files", "*.*")],
            initialfile=name,
        )
        if source and os.path.isdir(os.path.dirname(source)):
            options["initialdir"] = os.path.dirname(source)
        path = filedialog.asksaveasfilename(**options)
        if not path:
            return
        try:
            with open(path, "wb") as handle:
                handle.write(encode_text(result + "\n", "utf-8", "\n"))
        except OSError as exc:
            self.error_popup(f"Could not save the file: {exc.strerror or exc}")
            return
        self.add_recent(path)
        self.set_msg(f"Exported {info['sets'][0]} sets to {os.path.basename(path)}")
        self.toast("sets exported!")

    def round_trip_check(self):
        if self.in_type.get() != "CFG":
            self.show_info("Round-trip check", "The round-trip check works on CFG input. Set the input type to CFG first.")
            return
        text = self.editors["in"].get()
        if not text.strip():
            self.show_info("Round-trip check", "Paste or open a CFG file first.")
            return
        report = round_trip(text, self.binds, self.wait_ms(), self.tap_ms(), self.prone_ms(), self.opts(only=False))
        self.show_info("Round-trip check", report)

    def close_popup(self):
        if self.popup is not None:
            try:
                self.popup.destroy()
            except tk.TclError:
                pass
            self.popup = None

    def ease(self, p):
        return 1 - (1 - p) ** 3

    def animate(self, duration, step, done=None):
        begin = time.perf_counter()

        def tick():
            progress = min(1.0, (time.perf_counter() - begin) / duration)
            try:
                step(progress)
            except tk.TclError:
                return
            if progress < 1.0:
                self.root.after(8, tick)
            elif done:
                try:
                    done()
                except tk.TclError:
                    pass

        tick()

    def hide(self, win):
        try:
            win.attributes("-alpha", 0.0)
        except tk.TclError:
            pass

    def fade_in(self, win, duration=0.16):
        self.animate(
            duration, lambda p: win.attributes("-alpha", self.ease(p)), lambda: win.attributes("-alpha", 1.0),
        )

    def error_popup(self, message):
        self.close_popup()
        t = self.t
        win = tk.Toplevel(self.root)
        self.popup = win
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        self.hide(win)
        frame = tk.Frame(win, bg=t["bar"], highlightthickness=1, highlightbackground=t["err_line"])
        frame.pack(fill="both", expand=True)
        tk.Label(
            frame, text="Check your code!", bg=t["title_err"], fg="#ffffff", anchor="w", padx=12, pady=6,
            font=(self.ui[0], 10, "bold"),
        ).pack(fill="x")
        tk.Label(
            frame, text=message, bg=t["bar"], fg=t["fg"], wraplength=300, justify="left", anchor="w",
            padx=12, pady=10, font=self.ui,
        ).pack(fill="x")
        ok = self.button(frame, "OK", self.close_popup)
        ok.pack(side="right", padx=12, pady=(0, 12))
        win.bind("<Escape>", lambda e: self.close_popup())
        win.update_idletasks()
        width, height = 332, win.winfo_reqheight()
        x = self.root.winfo_rootx() + self.root.winfo_width() - width - 40
        y = self.root.winfo_rooty() + self.root.winfo_height() - height - 50
        win.geometry(f"{width}x{height}+{x}+{y}")
        win.focus_force()
        self.fade_in(win, 0.14)

    def toast(self, message):
        t = self.t
        width, height = 150, 26
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        self.hide(win)
        tk.Label(
            win, text=message, bg=t["bar"], fg=t["fg"], font=(self.ui[0], 9), highlightthickness=1,
            highlightbackground=t["border"],
        ).pack(fill="both", expand=True)
        self.root.update_idletasks()
        editor = self.editors["in"]
        left = self.root.winfo_rootx() + self.root.winfo_width() // 2 - width // 2
        top = editor.winfo_rooty() + 8
        middle = editor.winfo_rooty() + editor.winfo_height() // 2 - height // 2
        win.geometry(f"{width}x{height}+{left}+{top}")
        total = 2.3
        last = dict(alpha=-1.0, y=None)

        def step(p):
            elapsed = p * total
            if elapsed < 0.7:
                progress = self.ease(elapsed / 0.7)
                alpha, y = progress, top + (middle - top) * progress
            elif elapsed < 1.7:
                alpha, y = 1.0, middle
            else:
                fade = (elapsed - 1.7) / 0.6
                alpha, y = 1 - fade * fade * (3 - 2 * fade), middle
            y = int(round(y))
            if y != last["y"]:
                last["y"] = y
                win.wm_geometry(f"+{left}+{y}")
            alpha = max(0.0, min(1.0, alpha))
            if abs(alpha - last["alpha"]) > 0.004:
                last["alpha"] = alpha
                win.attributes("-alpha", alpha)

        self.animate(total, step, win.destroy)

    def show_info(self, title, body):
        t = self.t
        win = tk.Toplevel(self.root)
        win.title(title)
        win.configure(bg=t["panel"])
        win.transient(self.root)
        width, height = 640, 420
        x = self.root.winfo_rootx() + (self.root.winfo_width() - width) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - height) // 2
        win.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")
        box = tk.Text(
            win, wrap="word", font=self.mono, bg=t["bg"], fg=t["fg"], relief="flat", padx=14, pady=12,
            highlightthickness=0, insertbackground=t["fg"],
        )
        box.insert("1.0", body)
        box.configure(state="disabled")
        box.pack(fill="both", expand=True, padx=8, pady=8)
        win.bind("<Escape>", lambda e: win.destroy())

    def text_shortcuts(self):
        return (
            "Ctrl+S          Save the focused editor\n"
            "Ctrl+Alt+S      Save to a location\n"
            "Ctrl+O          Open a file\n"
            "F5, Ctrl+Enter  Convert\n"
            "F9              Start or stop controller recording\n"
        )

    def text_buttons(self):
        rows = ["Config button      Zen button      Command", ""]
        for key, button in CONFIG_TO_PS5.items():
            rows.append(f"{key:<18} {button:<15} {self.binds.get(button, '')}")
        return "\n".join(rows)

    def text_wait(self):
        return (
            "GPC wait() counts milliseconds. A CFG wait counts engine ticks.\n\n"
            "ms per wait: how long one CFG wait lasts. The default 7.75 was measured in IW4x at "
            "com_maxfps 59 and sv_padpackets 0, so it does not follow com_maxfps. "
            "Change it if you measure something different.\n\n"
            "A hold such as +x;wait N;-x keeps its length: N waits = N x ms per wait.\n\n"
            "Tap ms: a CFG tap (+x;-x with nothing between) has no length, but GPC needs one, "
            "so it is pressed for this long. The next wait is measured from the press, so the "
            "total timing stays correct. Going GPC to CFG, presses up to about 100 ms are read "
            "as taps.\n\n"
            "Prone ms: gocrouch is a tap of the stance button (Circle). goprone is a hold of it for this "
            "long. Going GPC to CFG, a Circle press this long becomes goprone and a short one gocrouch.\n\n"
            "Taps of one button closer together than Tap ms are shortened, counted as \"tight taps\"."
        )

    def text_rules(self):
        return (
            "Commands starting with + hold until released:\n"
            "  set_val(PS5_R2, 100); wait(80); set_val(PS5_R2, 0);\n"
            "  becomes  +attack;wait 5;-attack;\n\n"
            "Other commands fire once, so the hold time becomes a trailing wait:\n"
            "  set_val(PS5_TRIANGLE, 100); wait(40); set_val(PS5_TRIANGLE, 0);\n"
            "  becomes  weapnext;wait 2;\n\n"
            "Stick and motion values have no CFG command and are skipped."
        )

    def text_features(self):
        return (
            "Combos: each set comes out as combo NAME { ... }, with commented combo_run(NAME); lines at the end "
            "to paste into main. Turn off in Preferences for plain lines.\n\n"
            "Tools > Button mapping: pick the Zen button for +nac, +vel and the other custom commands.\n\n"
            "Tools > Timing settings: lag table (sv_padpackets to ms per wait), tap length per command or button, "
            "and cl_yawspeed at full stick for spins.\n\n"
            "Spins: cl_yawspeed N becomes a stick value of N / yaw max, so a ramp from 50 to 925 turns into a "
            "smooth stick ramp while +left or +right is held. The reverse direction is a Preferences option.\n\n"
            "Tools > Set picker: convert chosen sets or export every set into one .gpc file.\n\n"
            "Tools > Round-trip check: converts to GPC and back and reports any command that moved more than one wait.\n\n"
            "vstr: a set that calls another set is expanded in place. Loops are cut with a comment.\n\n"
            "Tight taps: CFG lines where a tap was shortened are underlined in the input.\n\n"
            "Xbox names: switch the output to XB1_ buttons in Preferences."
        )

    def text_about(self):
        return f"CFG \u21c4 GPC Converter\nVer.{VERSION}\n{AUTHOR}"

    def poll_controller(self):
        if self.hub.error:
            text = "Controller: unavailable"
        else:
            names = self.hub.names()
            text = f"Controller: {names[0]}" if names else "Controller: none"
        try:
            self.ctl_label.configure(text=text)
        except tk.TclError:
            pass
        self.root.after(500, self.poll_controller)

    def toggle_record(self):
        if self.rec_state == "count":
            self.cancel_record()
            return
        if self.rec_state == "live":
            self.finish_record()
            return
        if self.rec_state == "done":
            self.close_record_window()
        if self.hub.error:
            self.show_info("Controller", "Controller support could not start.\n\n" + self.hub.error + "\n\nInstall pygame and try again.")
            return
        names = self.hub.names()
        if not names:
            self.show_info("Controller", "No controller detected. Connect one and try again.")
            return
        self.open_record(names[0])

    def rec_close_request(self):
        if self.rec_state == "count":
            self.cancel_record()
        elif self.rec_state == "live":
            self.finish_record()
        else:
            self.close_record_window()

    def put(self, widget, text, **options):
        if widget.cget("text") != text:
            widget.configure(text=text, **options)

    def open_record(self, controller):
        t = self.t
        win = tk.Toplevel(self.root)
        self.hide(win)
        win.title("Record controller")
        win.configure(bg=t["panel"])
        win.transient(self.root)
        win.minsize(460, 520)
        width, height = 560, 640
        x = self.root.winfo_rootx() + (self.root.winfo_width() - width) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - height) // 2
        win.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")
        self.rec_win = win
        self.rec_state = "count"
        self.rec_left = 3
        self.rec_seen = 0
        self.rec_last = 0.0
        self.rec_script = ""
        self.rec_buttons = tk.Frame(win, bg=t["panel"])
        self.rec_buttons.pack(side="bottom", fill="x", padx=18, pady=14)
        self.rec_head = tk.Label(win, text="Get ready", bg=t["panel"], fg=t["fg"], font=(self.ui[0], 13, "bold"))
        self.rec_head.pack(pady=(16, 0))
        self.rec_big = tk.Label(win, text="3", bg=t["panel"], fg=t["ok"], font=(self.ui[0], 54, "bold"))
        self.rec_big.pack()
        tk.Label(win, text=f"Controller: {controller}", bg=t["panel"], fg=t["muted"], font=self.ui).pack()
        self.rec_held = tk.Label(
            win, text="Held: none", bg=t["panel"], fg=t["fg"], font=self.ui, wraplength=width - 60, justify="left", anchor="w",
        )
        self.rec_held.pack(fill="x", padx=18, pady=(10, 8))
        pane = tk.Frame(win, bg=t["border"], padx=1, pady=1)
        pane.pack(fill="both", expand=True, padx=18)
        strip = tk.Frame(pane, bg=t["bar"], height=30)
        strip.pack(fill="x")
        strip.pack_propagate(False)
        self.rec_tab = tk.Label(strip, bg=t["bg"], fg=t["fg"], font=self.ui, padx=16)
        self.rec_tab.pack(side="left", fill="y", pady=(2, 0))
        self.rec_editor = Editor(pane, t, self.mono)
        self.rec_editor.pack(fill="both", expand=True)
        self.rec_editor.text.configure(state="disabled")
        self.rec_main = self.button(self.rec_buttons, "Cancel", self.rec_close_request)
        self.rec_copy = self.button(self.rec_buttons, "Copy", self.copy_recording)
        self.rec_add = self.button(self.rec_buttons, "Add to script", self.add_recording)
        self.rec_close = self.button(self.rec_buttons, "Close", self.close_record_window)
        self.layout_record()
        self.rec_btn.configure(text="\u25a0 Cancel")
        win.protocol("WM_DELETE_WINDOW", self.rec_close_request)
        win.bind("<Escape>", lambda e: self.rec_close_request())
        win.focus_force()
        self.set_msg("Recording starts in 3")
        self.fade_in(win)
        self.root.after(1000, self.count_step)

    def layout_record(self):
        for widget in (self.rec_main, self.rec_copy, self.rec_add, self.rec_close):
            widget.pack_forget()
        if self.rec_state == "count":
            self.rec_tab.configure(text="recording.gpc  \u25cf Waiting to start")
            self.rec_main.configure(text="Cancel")
            self.rec_main.pack(side="right")
        elif self.rec_state == "live":
            self.rec_tab.configure(text="recording.gpc  \u25cf Live input (GPC)")
            self.rec_main.configure(text="Stop")
            self.rec_main.pack(side="right")
            self.rec_copy.pack(side="right", padx=(0, 8))
        else:
            self.rec_tab.configure(text="recording.gpc  \u25cf Recorded input (GPC)")
            self.rec_add.pack(side="right")
            self.rec_copy.pack(side="right", padx=(0, 8))
            self.rec_close.pack(side="right", padx=(0, 8))

    def flash(self, button, shown, normal):
        button.configure(text=shown)

        def restore():
            try:
                button.configure(text=normal)
            except tk.TclError:
                pass

        self.root.after(1200, restore)

    def copy_recording(self):
        script = events_to_gpc(self.hub.export()) if self.rec_state == "live" else self.rec_script
        if not script:
            self.flash(self.rec_copy, "Nothing yet", "Copy")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(script)
        self.root.update_idletasks()
        self.flash(self.rec_copy, "Copied!", "Copy")

    def add_recording(self):
        script = self.rec_script
        if not script:
            return
        editor = self.editors["in"]
        existing = editor.get().rstrip("\n")
        self.in_type.set("GPC")
        self.out_type.set("CFG")
        self.detected = False
        editor.set((existing + "\n\n" if existing else "") + script + "\n")
        self.update_status_input()
        self.close_record_window()
        self.convert(False)
        self.set_msg("Added the recording to the input editor")

    def count_step(self):
        if self.rec_state != "count":
            return
        self.rec_left -= 1
        if self.rec_left > 0:
            self.rec_big.configure(text=str(self.rec_left))
            self.set_msg(f"Recording starts in {self.rec_left}")
            self.root.after(1000, self.count_step)
            return
        self.hub.start()
        self.rec_state = "live"
        self.recording = True
        self.rec_head.configure(text="Recording")
        self.rec_big.configure(text="00:00", fg=self.t["err_line"])
        self.layout_record()
        self.rec_btn.configure(text="\u25a0 Stop")
        self.tick_record()

    def tick_record(self):
        if self.rec_state != "live":
            return
        seconds = int(self.hub.elapsed())
        clock = f"{seconds // 60:02d}:{seconds % 60:02d}"
        self.put(self.rec_big, clock)
        events, held, axes = self.hub.snapshot(self.rec_seen)
        if events:
            self.rec_seen += len(events)
            lines, self.rec_last = event_lines(events, self.rec_last)
            self.rec_editor.append("\n".join(lines) + "\n", "GPC")
        parts = [f"{name} {axes[name]}" if name in axes else name for name in held]
        self.put(self.rec_held, "Held: " + (", ".join(parts) if parts else "none"))
        self.set_msg(f"\u25cf Recording {clock}, {self.rec_seen} events")
        self.root.after(33, self.tick_record)

    def close_record_window(self):
        self.rec_state = None
        if self.rec_win is not None:
            try:
                self.rec_win.destroy()
            except tk.TclError:
                pass
            self.rec_win = None
        self.rec_editor = None
        self.rec_btn.configure(text="\u25cf Record")

    def cancel_record(self):
        self.close_record_window()
        self.set_msg("Recording cancelled")

    def finish_record(self):
        events = self.hub.stop()
        self.recording = False
        self.rec_state = "done"
        script = events_to_gpc(events)
        self.rec_script = script
        length = events[-1][0] if events else 0.0
        self.rec_head.configure(text="Recorded" if events else "Nothing recorded")
        self.rec_big.configure(fg=self.t["ok"])
        if events:
            self.rec_held.configure(text=f"{len(events)} events in {length:.2f}s. Everything you did is selected: press Copy to take it.")
            self.rec_editor.replace(script + "\n", "GPC")
            self.rec_editor.select_all()
        else:
            self.rec_held.configure(text="No button or stick input was recorded.")
        self.layout_record()
        if not events:
            self.rec_copy.configure(state="disabled")
            self.rec_add.configure(state="disabled")
        self.rec_btn.configure(text="\u25cf Record")
        self.set_msg(f"Recorded {len(events)} events" if events else "Nothing recorded")


if __name__ == "__main__":
    App()
