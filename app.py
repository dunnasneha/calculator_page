from flask import Flask, render_template, request, jsonify
import math
import sqlite3
import os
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

# Initialize DB on startup
init_db()

def save_to_history(operation, result):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('INSERT INTO history (operation, result) VALUES (?, ?)', (operation, str(result)))
    conn.commit()
    conn.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/history', methods=['GET'])
def get_history():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT operation, result FROM history ORDER BY id DESC LIMIT 10')
    rows = cursor.fetchall()
    conn.close()
    
    history_list = [f"{row[0]} = {row[1]}" for row in rows]
    return jsonify({'history': history_list})

@app.route('/history', methods=['DELETE'])
def clear_history():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM history')
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/calculate', methods=['POST'])
def calculate():
    data = request.get_json()
    if not data or 'expression' not in data:
        return jsonify({'error': 'No expression provided'}), 400
        
    expression = data.get('expression', '')
    
    try:
        # 1. Prevent any potentially malicious characters
        allowed_chars = set("0123456789+-*/.%() ^!π√")
        if not all(char in allowed_chars or char.isalpha() for char in expression):
            return jsonify({'error': 'Invalid characters in expression'}), 400
            
        # Ban underscores to completely block Python dunder methods
        if '_' in expression:
            return jsonify({'error': 'Invalid expression syntax'}), 400

        original_expression = expression
        
        # 2. Pre-process the expression for better calculator UX
        expression = re.sub(r'(?<![\d.])0+(?=\d)', '', expression)
        expression = re.sub(r'(\d+(?:\.\d+)?)%', r'(\1/100)', expression)
        expression = re.sub(r'(\d+)!', r'factorial(\1)', expression)
        
        # Handle implicit multiplication (e.g., '2(3+4)' -> '2*(3+4)', '2sin(90)' -> '2*sin(90)')
        expression = re.sub(r'(\d|\))(?=\()', r'\1*', expression)
        expression = re.sub(r'(\d|\))(?=[a-zA-Zπ√])', r'\1*', expression)
        
        expression = expression.replace('^', '**')
        expression = expression.replace('π', 'pi')
        expression = expression.replace('√', 'sqrt')
        
        safe_env = {
            "sin": lambda x: math.sin(math.radians(x)),
            "cos": lambda x: math.cos(math.radians(x)),
            "tan": lambda x: math.tan(math.radians(x)),
            "log": math.log10,
            "ln": math.log,
            "sqrt": math.sqrt,
            "factorial": math.factorial,
            "pi": math.pi,
            "e": math.e
        }
            
        # 3. Evaluate the safe math expression
        result = eval(expression, {"__builtins__": {}}, safe_env)
        
        if isinstance(result, complex):
            return jsonify({'error': 'Complex numbers not supported'}), 400
            
        if isinstance(result, float):
            result = round(result, 10)
            if result.is_integer():
                result = int(result)
            
        save_to_history(original_expression, result)
        return jsonify({'result': result})
    except ZeroDivisionError:
        return jsonify({'error': 'Division by zero'}), 400
    except Exception as e:
        return jsonify({'error': 'Invalid expression'}), 400

if __name__ == '__main__':
    app.run(debug=True, port=5000)
