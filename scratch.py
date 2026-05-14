import re

def test_calc(expression):
    try:
        # Strip leading zeros
        expression = re.sub(r'\b0+(\d+)', r'\1', expression)
        # Handle percentage
        expression = re.sub(r'(\d+(?:\.\d+)?)%', r'(\1/100)', expression)
        
        allowed_chars = set("0123456789+-*/.%() ")
        if not all(char in allowed_chars for char in expression):
            return "Invalid chars"
            
        result = eval(expression, {"__builtins__": {}}, {})
        return result
    except Exception as e:
        return f"Error: {e}"

tests = [
    "5+5",
    "05+1",
    "50%",
    "50%*2",
    "2+0.05",
    "0.5+0.1",
    "2(3+4)",
    "5/0"
]

for t in tests:
    print(f"{t} -> {test_calc(t)}")
