from flask import Flask, render_template, request, jsonify
import math
import sqlite3
import re

app = Flask(__name__)
DB_FILE = 'calculator.db'


def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            operation TEXT NOT NULL,
            result TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()


init_db()


def save_to_history(operation, result):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO history (operation, result) VALUES (?, ?)',
        (operation, str(result))
    )
    conn.commit()
    conn.close()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/history', methods=['GET'])
def get_history():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        'SELECT operation, result FROM history ORDER BY id DESC LIMIT 20'
    )
    rows = cursor.fetchall()
    conn.close()
    history_list = [{'expr': row[0], 'result': row[1]} for row in rows]
    return jsonify({'history': history_list})


@app.route('/history', methods=['DELETE'])
def clear_history():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM history')
    conn.commit()
    conn.close()
    return jsonify({'success': True})


def preprocess(expression, angle_mode='deg'):
    """Transform user-friendly expression into safe Python math."""
    # Strip leading zeros from integers (but preserve 0.x)
    expression = re.sub(r'(?<![.\d])0+(\d)', r'\1', expression)

    # Percentages: 50% → (50/100)
    expression = re.sub(r'(\d+(?:\.\d+)?)%', r'(\1/100)', expression)

    # Factorials: 5! → factorial(5)
    expression = re.sub(r'(\d+)!', r'factorial(\1)', expression)

    # Implicit multiplication: 2(3+4) → 2*(3+4),  2sin → 2*sin
    expression = re.sub(r'(\d|\))(?=\()', r'\1*', expression)
    expression = re.sub(r'(\d|\))(?=[a-zA-Zπ√])', r'\1*', expression)

    # Symbol substitution
    expression = expression.replace('^', '**')
    expression = expression.replace('π', 'pi')
    expression = expression.replace('√', 'sqrt')

    return expression


def build_safe_env(angle_mode='deg'):
    """Build the math namespace for eval."""

    def to_rad(x):
        return math.radians(x) if angle_mode == 'deg' else x

    def safe_tan(x):
        r = math.tan(to_rad(x))
        if not math.isfinite(r):
            raise ValueError("tan undefined at this angle")
        return r

    def safe_log(x):
        if x <= 0:
            raise ValueError("log requires positive argument")
        return math.log10(x)

    def safe_ln(x):
        if x <= 0:
            raise ValueError("ln requires positive argument")
        return math.log(x)

    def safe_sqrt(x):
        if x < 0:
            raise ValueError("sqrt of negative number")
        return math.sqrt(x)

    def safe_factorial(n):
        n = int(n)
        if n < 0:
            raise ValueError("factorial of negative number")
        if n > 170:
            raise ValueError("factorial too large")
        return math.factorial(n)

    return {
        "__builtins__": {},
        "sin":  lambda x: math.sin(to_rad(x)),
        "cos":  lambda x: math.cos(to_rad(x)),
        "tan":  safe_tan,
        "asin": lambda x: (math.degrees(math.asin(x)) if angle_mode == 'deg' else math.asin(x)),
        "acos": lambda x: (math.degrees(math.acos(x)) if angle_mode == 'deg' else math.acos(x)),
        "atan": lambda x: (math.degrees(math.atan(x)) if angle_mode == 'deg' else math.atan(x)),
        "log":  safe_log,
        "ln":   safe_ln,
        "sqrt": safe_sqrt,
        "abs":  abs,
        "ceil":  math.ceil,
        "floor": math.floor,
        "round": round,
        "factorial": safe_factorial,
        "pi":  math.pi,
        "e":   math.e,
        "pow": pow,
    }


@app.route('/calculate', methods=['POST'])
def calculate():
    data = request.get_json()
    if not data or 'expression' not in data:
        return jsonify({'error': 'No expression provided'}), 400

    expression = data.get('expression', '').strip()
    angle_mode = data.get('angle_mode', 'deg')  # 'deg' or 'rad'

    if not expression:
        return jsonify({'error': 'Empty expression'}), 400

    # ── Security: whitelist characters ──────────────────────────────
    allowed = set("0123456789+-*/.%() ^!πe√abcdefghijklmnopqrstuvwxyz")
    if not all(c in allowed or c.isspace() for c in expression):
        return jsonify({'error': 'Invalid characters in expression'}), 400

    # Block Python dunder / private access patterns
    if '_' in expression or '__' in expression:
        return jsonify({'error': 'Invalid expression'}), 400

    # Block dangerous names even if they somehow sneak through
    dangerous = ['import', 'exec', 'eval', 'open', 'os', 'sys',
                 'compile', 'globals', 'locals', 'getattr', 'setattr',
                 '__class__', '__bases__', '__subclasses__', 'breakpoint']
    expr_lower = expression.lower()
    if any(d in expr_lower for d in dangerous):
        return jsonify({'error': 'Invalid expression'}), 400

    original = expression

    try:
        processed = preprocess(expression, angle_mode)
        safe_env = build_safe_env(angle_mode)
        result = eval(processed, safe_env)  # noqa: S307 – guarded above

        if isinstance(result, complex):
            return jsonify({'error': 'Complex numbers are not supported'}), 400

        if not math.isfinite(result):
            return jsonify({'error': 'Division by zero or undefined result'}), 400

        # Round to remove floating-point noise, then clean up
        result = round(result, 12)
        if isinstance(result, float) and result.is_integer():
            result = int(result)

        save_to_history(original, result)
        return jsonify({'result': result})

    except ZeroDivisionError:
        return jsonify({'error': 'Division by zero'}), 400
    except (ValueError, TypeError) as e:
        return jsonify({'error': str(e) or 'Math error'}), 400
    except SyntaxError:
        return jsonify({'error': 'Invalid expression syntax'}), 400
    except Exception:
        return jsonify({'error': 'Invalid expression'}), 400


if __name__ == '__main__':
    app.run(debug=False, port=5000)