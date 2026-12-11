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

VERSION = "1.0"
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
    "PS5_LEFT": "vstr 1", "PS5_RIGHT": "+actionslot 4", "PS5_OPTIONS": "togglemenu",
    "PS5_SHARE": "togglescores",
}

KNOWN_CMDS = {
    "gostand", "stance", "usereload", "weapnext", "smoke", "frag", "breath_sprint", "melee",
    "speed_throw", "attack", "actionslot", "vstr", "togglemenu", "togglescores",
    "toggleads_throw", "scores", "moveleft", "moveright", "forward", "back", "leanright",
    "leanleft", "activate", "reload", "talk", "togglecrouch", "toggleprone", "wait",
    "toggleconsole", "say", "say_team", "weapprev", "lastweap", "prone", "crouch",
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
        comment="#6a9955", ok="#4ec9b0", title_err="#5a1d1d", err_line="#f14c4c", scroll="#424242", scroll_hot="#686868",
    ),
    "light": dict(
        bg="#ffffff", panel="#f3f3f3", bar="#e8e8e8", line="#c8c8c8", fg="#1e1e1e",
        muted="#616161", gutter="#f0f0f0", gutter_fg="#8a8a8a", border="#cfcfcf",
        sel="#add6ff", err_bg="#ffd6d6", err_fg="#cc0000", btn="#ffffff", btn_border="#b0b0b0",
        menu_active="#d9d9d9", kw="#0000ff", const="#795e26", num="#098658", wait="#af00db",
        comment="#008000", ok="#007a62", title_err="#c62828", err_line="#c62828", scroll="#c1c1c1", scroll_hot="#a0a0a0",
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


def parse_cfg(text, binds):
    seq = []
    errors = []
    skipped = 0
    for number, raw in enumerate(text.split("\n"), 1):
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
        if first in SKIP_FIRST or (re.match(r'^[A-Za-z_]\w*\s+"[^"]*"\s*$', line) and first not in KNOWN_CMDS):
            skipped += 1
            continue
        for token in line.split(";"):
            token = token.strip()
            if not token:
                continue
            wm = re.match(r"^wait(?:\s+(\S+))?$", token, re.I)
            if wm:
                arg = wm.group(1)
                if arg is None:
                    seq.append(("wait", 1.0))
                elif NUM_RE.match(arg):
                    seq.append(("wait", float(arg)))
                else:
                    seq.append(("waitvar", arg))
                continue
            word = token.split()[0]
            if not re.match(r"^[+-]?[A-Za-z_]\w*$", word):
                start = raw.find(word)
                errors.append((number, start, start + len(word), f"{word} is not a valid command"))
                continue
            base = word.lstrip("+-").lower()
            if base not in KNOWN_CMDS:
                hint = suggest(base, KNOWN_CMDS, 0.8)
                if hint:
                    start = raw.find(word)
                    errors.append((number, start, start + len(word), f"{word} is not a known command, did you mean {hint}?"))
                    continue
            seq.append(("cmd", " ".join(token.split())))
    return seq, errors, skipped


def check_code(text, lang, binds):
    if lang == "GPC":
        return parse_gpc(text)[1]
    return parse_cfg(text, dict(binds))[1]


def gpc_to_cfg(text, binds, frame_ms):
    seq, errors, skipped = parse_gpc(text)
    state = {}
    parts = []
    pending = 0.0
    unmapped = 0
    note = None

    def flush():
        nonlocal pending
        if pending > 0:
            parts.append(f"wait {max(1, int(round(pending / frame_ms)))}")
        pending = 0.0

    for item in seq:
        if item[0] == "wait":
            pending += item[1]
            if note is None:
                frames = max(1, int(round(item[1] / frame_ms)))
                note = f"Wait: {item[1]:g} ms \u00f7 {frame_ms:.1f} ms \u2248 {frames} frames"
        elif item[0] == "waitvar":
            flush()
            parts.append(f"wait {item[1]}")
        else:
            button, value = item[1], item[2]
            was = state.get(button, 0)
            state[button] = value
            command = binds.get(button)
            pressed = value > 0 and was <= 0
            released = value <= 0 and was > 0
            if not (pressed or released):
                continue
            if command is None:
                if button in ANALOG:
                    skipped += 1
                else:
                    unmapped += 1
                continue
            if pressed:
                flush()
                parts.append(command)
            elif command.startswith("+"):
                flush()
                parts.append("-" + command[1:])
    flush()
    result = ";".join(parts) + (";" if parts else "")
    return result, dict(errors=errors, skipped=skipped, unmapped=unmapped, note=note, binds=binds)


def cfg_to_gpc(text, binds, frame_ms):
    binds = dict(binds)
    seq, errors, skipped = parse_cfg(text, binds)
    reverse = {}
    for button, command in binds.items():
        reverse.setdefault(command, button)
    out = []
    unmapped = 0
    note = None

    def ms_of(frames):
        return max(1, int(round(frames * frame_ms)))

    i = 0
    while i < len(seq):
        kind, value = seq[i]
        if kind == "wait":
            ms = ms_of(value)
            out.append(f"wait({ms});")
            if note is None:
                note = f"Wait: {value:g} frames \u00d7 {frame_ms:.1f} ms \u2248 {ms} ms"
        elif kind == "waitvar":
            out.append(f"wait({value});")
        elif value.startswith("-"):
            button = reverse.get("+" + value[1:])
            if button:
                out.append(f"set_val({button}, 0);")
            else:
                unmapped += 1
        else:
            button = reverse.get(value)
            if button is None:
                unmapped += 1
            elif value.startswith("+"):
                out.append(f"set_val({button}, 100);")
            else:
                hold = ms_of(1)
                if i + 1 < len(seq) and seq[i + 1][0] in ("wait", "waitvar"):
                    next_kind, next_value = seq[i + 1]
                    i += 1
                    hold = ms_of(next_value) if next_kind == "wait" else next_value
                    if note is None and next_kind == "wait":
                        note = f"Wait: {next_value:g} frames \u00d7 {frame_ms:.1f} ms \u2248 {hold} ms"
                out.append(f"set_val({button}, 100);")
                out.append(f"wait({hold});")
                out.append(f"set_val({button}, 0);")
        i += 1
    return "\n".join(out), dict(errors=errors, skipped=skipped, unmapped=unmapped, note=note, binds=binds)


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
        self.fps_text = tk.StringVar(value=str(self.cfg.get("fps", 59)))
        self.fps_auto = tk.BooleanVar(value=self.cfg.get("fps_auto", True))
        self.fps_label = tk.StringVar()
        self.in_type = tk.StringVar(value="GPC")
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
            fps=self.fps_text.get(),
            fps_auto=self.fps_auto.get(),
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
        self.update_fps_label()

    def label(self, parent, text="", fg=None, bg=None, **kw):
        return tk.Label(parent, text=text, bg=bg or parent.cget("bg"), fg=fg or self.t["fg"], font=self.ui, **kw)

    def build_menubar(self):
        t = self.t
        bar = tk.Frame(self.root, bg=t["bar"], height=30)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        for name in ("File", "Add", "Preferences", "Help"):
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
        elif name == "Preferences":
            menu.add_checkbutton(label="Auto-detect input type", variable=self.auto_detect, command=self.on_pref)
            menu.add_separator()
            theme = tk.StringVar(value=self.theme_name)
            menu.add_radiobutton(label="Dark mode", variable=theme, value="dark", command=lambda: self.set_theme("dark"))
            menu.add_radiobutton(label="Light mode", variable=theme, value="light", command=lambda: self.set_theme("light"))
        else:
            menu.add_command(label="Keyboard shortcuts", command=lambda: self.show_info("Keyboard shortcuts", self.text_shortcuts()))
            menu.add_command(label="Button reference (PS5 \u2194 config)", command=lambda: self.show_info("Button reference", self.text_buttons()))
            menu.add_command(label="Wait and frame conversion", command=lambda: self.show_info("Wait and frame conversion", self.text_wait()))
            menu.add_command(label="Press and release rules", command=lambda: self.show_info("Press and release rules", self.text_rules()))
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
        self.label(bar, "Frame rate", **muted).pack(side="left", padx=(0, 6))
        entry = tk.Entry(
            bar, textvariable=self.fps_text, width=6, justify="right", bg=t["btn"], fg=t["fg"],
            insertbackground=t["fg"], relief="flat", highlightthickness=1, highlightbackground=t["btn_border"],
            highlightcolor=t["btn_border"], font=self.mono,
        )
        entry.pack(side="left")
        entry.bind("<KeyRelease>", self.on_fps_typed)
        self.label(bar, "", fg=t["muted"], textvariable=self.fps_label).pack(side="left", padx=6)
        tk.Checkbutton(
            bar, text="Auto-detect", variable=self.fps_auto, command=self.on_fps_auto, bg=t["panel"],
            fg=t["muted"], selectcolor=t["btn"], activebackground=t["panel"], activeforeground=t["fg"],
            highlightthickness=0, bd=0, font=self.ui,
        ).pack(side="left", padx=6)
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

    def fps(self):
        try:
            value = float(self.fps_text.get())
            if value > 0:
                return value
        except ValueError:
            pass
        return 59.0

    def update_fps_label(self):
        self.fps_label.set(f"fps ({1000.0 / self.fps():.1f} ms)")

    def on_fps_typed(self, event=None):
        self.fps_auto.set(False)
        self.update_fps_label()
        self.save_config()

    def on_fps_auto(self):
        self.refresh_fps()
        self.save_config()

    def refresh_fps(self):
        if not self.fps_auto.get():
            return
        for key in ("in", "out"):
            m = re.search(r'com_maxfps\s+"?(\d+(?:\.\d+)?)"?', self.editors[key].get())
            if m and float(m.group(1)) > 0:
                self.fps_text.set(m.group(1))
                break
        self.update_fps_label()

    def convert(self, notify):
        editor = self.editors["in"]
        self.refresh_fps()
        if self.auto_detect.get():
            self.apply_detection()
        text = editor.get()
        frame_ms = 1000.0 / self.fps()
        if self.in_type.get() == "GPC":
            result, info = gpc_to_cfg(text, self.binds, frame_ms)
        else:
            result, info = cfg_to_gpc(text, self.binds, frame_ms)
            self.binds = info["binds"]
        self.editors["out"].set(result)
        self.refresh_tabs()
        self.rehighlight()
        errors = info["errors"]
        editor.mark_errors(errors)
        self.st_wait.configure(text=info["note"] or "")
        summary = []
        if errors:
            summary.append(f"{len(errors)} error(s)")
        if info["unmapped"]:
            summary.append(f"{info['unmapped']} unmapped")
        if info["skipped"]:
            summary.append(f"{info['skipped']} skipped")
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
            "GPC wait() counts milliseconds. A CFG wait counts game frames.\n\n"
            "frames = round(ms / frame time), minimum 1\n"
            "ms     = round(frames x frame time)\n"
            "frame time = 1000 / frame rate\n\n"
            "With Auto-detect on, the frame rate is read from com_maxfps in any CFG text in the editors. "
            "Typing a number into the frame rate box switches to manual.\n\n"
            "Waits shorter than one frame cannot be reproduced exactly in a CFG."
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
