# CFG ⇄ GPC Converter

Convert game `.cfg` scripts to Zen Studio `.gpc` scripts and back, and record controller input straight into GPC.

**Download:** get `CFG-GPC-Converter.exe` from the [Releases](https://github.com/crawlcfg/CFG-GPC-Converter/releases) page. No install and no Python needed.

The exe is unsigned, so Windows may show "Windows protected your PC". Click **More info**, then **Run anyway**.

Windows only. Tested with a PS5 controller.

---

## What's new in v1.1

- **Combos.** Each CFG set now comes out as `combo NAME { ... }`, because Zen only allows `wait()` inside a combo. Commented `combo_run(NAME);` lines are added at the end, ready to paste into `main { }`. Turn this off in Preferences for plain lines.
- **Button mapping** (Tools menu). Pick the Zen button for each custom command (`+nac`, `+vel`, `+inter`, `+bolt`, `+broll`, `+m21`, `+uav`, `+adeliaglide`, `+ubfreeze`, `+infsprint`, `+gflip`). Saved between sessions and used in both directions. Replaces the old "no button mapped" comments.
- **Lag table** (Tools > Timing settings). Enter the length of one wait for each `sv_padpackets` value, for example `2 = 9.5`. After a `sv_padpackets` line the converter switches to that length. Values you have not entered use the default and are listed in the status bar.
- **Spin conversion.** `cl_yawspeed N` becomes a stick value of N ÷ yaw max (default 925), so a ramp from 50 to 925 becomes a smooth stick ramp while `+left` or `+right` is held. The yaw max is editable in Timing settings. The reverse direction (stick strength to `cl_yawspeed`) is an optional setting in Preferences, off by default.
- **Set picker** (Tools menu). Convert only the sets you choose, or export every set into one `.gpc` file.
- **Round-trip check** (Tools menu). Converts to GPC and back, then reports any command that moved by more than one wait. Holds shorter than about 100 ms are read back as taps, so only their start is compared.
- **vstr expansion.** A set that calls another set is expanded in place so the converted script holds the whole chain. Loops are cut with a comment.
- **Per-command tap lengths** (Tools > Timing settings). Give each command or button its own tap length, for example `attack = 50` or `PS5_R1 = 30`. Anything not listed uses the **Tap ms** box.
- **Tight-tap markers.** CFG lines where a tap had to be shortened (for example `weapnext;wait 2;weapnext`) are underlined in the input, so you know which scripts to test first.
- **Xbox names.** Optional output with `XB1_` buttons instead of `PS5_` (Preferences). Buttons with no Xbox equivalent, such as `PS5_TOUCH`, keep their PS5 name.

Your saved settings carry over. New options are added to the same settings file.

### Things to know

- The lag table starts empty. Until you fill it in from your own recordings, every `sv_padpackets` value other than 0 uses the default wait.
- The spin scale (925 = full stick) is an assumption, not a measured value for any game. Compare the output with a recording and adjust the yaw max if needed.
- Wait length is a fixed number of milliseconds (default 7.75, measured at `com_maxfps 59` and `sv_padpackets 0`). It does not follow `com_maxfps`. Change the **ms per wait** box if you measure something different.

---

## Features

- Two-way conversion: CFG to GPC and GPC to CFG
- Auto-detects the input type when you paste or open a file
- Wait conversion between CFG ticks and GPC milliseconds, adjustable
- Error popups with line highlighting and "did you mean" suggestions
- Controller recorder: press **F9** or the Record button, then Stop. Copy the result or add it to your script
- **Add** menu: append converted code to the end of an existing `.gpc` or `.cfg` file
- Dark and light mode

## How conversion works

- Commands starting with `+` are held until released:
  `set_val(PS5_R2, 100); wait(80); set_val(PS5_R2, 0);` becomes `+attack;wait 5;-attack;`
- Other commands fire once, so the hold time becomes a trailing wait:
  `set_val(PS5_TRIANGLE, 100); wait(40); set_val(PS5_TRIANGLE, 0);` becomes `weapnext;wait 2;`
- Button bindings come from `bind BUTTON_x "command"` lines in your CFG. Defaults are used for any button you do not bind.
- Gyro, accelerometer and touchpad values are skipped. Stick values are used only for movement and look commands and for spins.

## Keyboard shortcuts

| Key | Action |
| --- | --- |
| Ctrl+S | Save the focused editor |
| Ctrl+Alt+S | Save to a location |
| Ctrl+O | Open a file |
| F5 or Ctrl+Enter | Convert |
| F9 | Start or stop controller recording |

## Run from source

Requires Python 3 on Windows.

```
pip install pygame
python cfg_gpc_converter.py
```

`pygame` is only needed for the controller recorder.

## Build the exe

```
pip install pygame pyinstaller
pyinstaller --onefile --windowed --name CFG-GPC-Converter --icon icon.ico --add-data "icon.ico;." --hidden-import pygame._sdl2.controller cfg_gpc_converter.py
```

The exe is created at `dist\CFG-GPC-Converter.exe`.

## Privacy

The program makes no network connections. It only reads and writes the files you choose, plus controller input. Settings are stored in `.cfg_gpc_converter.json` in your user folder.

---

Made by [@priceofalife](https://github.com/crawlcfg)
