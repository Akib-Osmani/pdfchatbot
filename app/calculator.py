"""Safe arithmetic for the LLM's `calculate` tool, so numbers come from Python, not from the model.

The expression is parsed with Python's own parser (ast) and only numbers, + - * / ** %,
comparisons and a few math functions are evaluated. Nothing is passed to eval().
"""
import ast
import math
import operator

BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
          ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod}
UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
COMPARE = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt,
           ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne}
FUNCTIONS = {"exp": math.exp, "log": math.log, "ln": math.log, "log2": math.log2, "log10": math.log10,
             "sqrt": math.sqrt, "abs": abs, "round": round, "min": min, "max": max}
CONSTANTS = {"e": math.e, "pi": math.pi}


def _evaluate(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in BINARY:
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponent too large")
        return BINARY[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY:
        return UNARY[type(node.op)](_evaluate(node.operand))
    if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in COMPARE:
        return COMPARE[type(node.ops[0])](_evaluate(node.left), _evaluate(node.comparators[0]))
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id in FUNCTIONS and not node.keywords):
        return FUNCTIONS[node.func.id](*[_evaluate(a) for a in node.args])
    if isinstance(node, ast.Name) and node.id in CONSTANTS:
        return CONSTANTS[node.id]
    raise ValueError(f"'{ast.unparse(node)}' is not allowed")


def calculate(expression: str) -> str:
    """Evaluate e.g. "40 + 2.1*70 - 1.5*5" -> "179.5". Errors come back as "Error: ..." text."""
    if len(expression) > 200:
        return "Error: expression too long"
    cleaned = expression.replace("^", "**").replace("×", "*").replace("−", "-").replace("÷", "/")
    try:
        value = _evaluate(ast.parse(cleaned, mode="eval").body)
        # 10 significant digits: 40 + 2.1*70 - 1.5*5 is 179.50000000000003 in floating point
        return str(value) if isinstance(value, bool) else f"{value:.10g}"
    except (SyntaxError, ValueError, TypeError, ZeroDivisionError, OverflowError) as e:
        return f"Error: {e}"
