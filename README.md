# CFG ⇄ GPC Converter

Converts between game `.cfg` scripts and Zen Studio `.gpc` scripts, and can record your controller straight into GPC.

Bare bones. I only made it because I was lazy, and I may update it to do more things.

## Download

Grab `CFG-GPC-Converter.exe` from the [Releases](../../releases) page and run it. No install and no Python needed.

Windows might say "Windows protected your PC" because the exe isn't signed. Click **More info**, then **Run anyway**.

## What it does

- Converts GPC to CFG and CFG to GPC. Paste code on the left, get the result on the right.
- Auto-detects whether what you pasted is GPC or CFG.
- Converts waits for you. GPC `wait()` is milliseconds and CFG `wait` is frames, so it uses your frame rate. If your config has `com_maxfps`, it picks that up by itself.
- Flags mistakes with a "Check your code!" popup and underlines the bad line. Typos get a "did you mean...?" hint.
- Controller recorder: hit **Record** or press **F9**, wait for the 3-2-1 countdown, and your inputs show up live as GPC. **Copy** grabs them, **Stop** highlights everything you did, and **Add to script** drops it into the editor.
- **Add menu** adds your code to the end of an existing `.gpc` or `.cfg` file and tells you which lines it went to.
- Save writes to the file you're working on. **Save as** is there when you want a new one.
- Dark and light mode.

## How the conversion works

| GPC | CFG |
| --- | --- |
| `set_val(PS5_R2, 100); wait(80); set_val(PS5_R2, 0);` | `+attack;wait 5;-attack;` |
| `set_val(PS5_TRIANGLE, 100); wait(40); set_val(PS5_TRIANGLE, 0);` | `weapnext;wait 2;` |

- Commands starting with `+` are held until released. Any other command fires once, and the hold time becomes a trailing wait.
- Button to command bindings come from `bind BUTTON_... "command"` lines in your CFG. Without any, it uses a default layout. Check **Help > Button reference**.
- Sticks, gyro and motion values have no CFG command, so they are skipped.
- Lines like `seta`, `set` and `unbind` are skipped without errors.
- In Zen Studio, `wait()` only works inside a combo. The Add menu can wrap your code in one for you.

## Shortcuts

| Key | Action |
| --- | --- |
| Ctrl+S | Save |
| Ctrl+Alt+S | Save as |
| Ctrl+O | Open file |
| F5 or Ctrl+Enter | Convert |
| F9 | Start or stop recording |

## Is it safe?

The full source is right here in the repo: `cfg_gpc_converter.py` is the entire program, so you can read exactly what the exe does. It only reads and writes the files you pick, and it reads your controller for the recorder. It makes no network connections.

If you'd rather not use the exe, install Python and `pip install pygame`, then run `python cfg_gpc_converter.py`. `pygame` is only needed for the controller recorder.

## Notes

- Windows only, tested with a PS5 controller.
- Settings are saved to `.cfg_gpc_converter.json` in your user folder.

Made by @priceofalife
