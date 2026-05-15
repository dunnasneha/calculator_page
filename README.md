# Sentinel Math — Scientific Calculator

A full-stack scientific calculator built with Flask (Python) + vanilla HTML/CSS/JS.

## Features

- **Basic operations**: +, −, ×, ÷, %
- **Scientific functions**: sin, cos, tan, log, ln, √, x², x³, xⁿ, n!
- **Constants**: π, e
- **Angle mode**: Toggle between DEG / RAD
- **Calculation history**: Tap any history item to reuse it
- **Dark / Light mode** toggle
- **Keyboard support**:
  - Numbers & operators typed directly
  - `Enter` or `=` to calculate
  - `Backspace` to delete, `Escape` to clear
  - Shortcuts: `s`=sin, `c`=cos, `t`=tan, `l`=log, `n`=ln, `p`=π
- **Responsive** — works on mobile and desktop
- **Error handling** with shake animation for invalid expressions

## Bugs Fixed vs Original

| Issue | Fix |
|---|---|
| `eval` sandbox allowed `__builtins__` bypass | Blocked underscore patterns + dangerous keyword list |
| No angle mode (all trig assumed degrees) | Added DEG/RAD toggle with correct conversion |
| Leading zero stripping broke `0.5` | Regex now only strips leading zeros on integers |
| Percent `%` applied before implicit multiply | Preprocessing order corrected |
| History stored raw SQL strings, not structured | API now returns `{expr, result}` objects |
| `tan(90°)` returned `Infinity` silently | Caught and returned proper error |
| No float artifact rounding | `round(result, 12)` before display |
| Display font didn't adapt to expression length | Dynamic font-size classes applied |

## Setup

```bash
pip install flask
python app.py
```

Then open `http://localhost:5000` in your browser.

## Standalone (no backend)

The `index.html` file is **fully self-contained** — all math is computed in the browser.
Open it directly in any browser without running the Flask server.
