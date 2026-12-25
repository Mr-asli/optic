"""Safe scalar expression parsing and evaluation; never uses eval or exec."""
from __future__ import annotations

import ast
import math
import operator
from typing import Callable, Mapping

_FUNCTIONS = {"abs": abs, "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos,
              "tan": math.tan, "log": math.log, "exp": math.exp}


def _binary_operation(node: ast.operator) -> Callable[[float, float], float] | None:
    match node:
        case ast.Add():
            return operator.add
        case ast.Sub():
            return operator.sub
        case ast.Mult():
            return operator.mul
        case ast.Div():
            return operator.truediv
        case ast.Pow():
            return operator.pow
        case ast.Mod():
            return operator.mod
        case _:
            return None


def _unary_operation(node: ast.unaryop) -> Callable[[float], float] | None:
    match node:
        case ast.UAdd():
            return operator.pos
        case ast.USub():
            return operator.neg
        case _:
            return None


def _evaluate(node: ast.AST, variables: Mapping[str, float], depth: int = 0) -> float:
    if depth > 32:
        raise ValueError("expression nesting exceeds 32 levels")
    if isinstance(node, ast.Expression):
        return _evaluate(node.body, variables, depth + 1)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        result = float(node.value)
    elif isinstance(node, ast.Name) and node.id in variables:
        result = float(variables[node.id])
    elif isinstance(node, ast.BinOp) and (operation := _binary_operation(node.op)) is not None:
        left = _evaluate(node.left, variables, depth + 1)
        right = _evaluate(node.right, variables, depth + 1)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponent magnitude exceeds 100")
        result = float(operation(left, right))
    elif isinstance(node, ast.UnaryOp) and (operation := _unary_operation(node.op)) is not None:
        result = float(operation(_evaluate(node.operand, variables, depth + 1)))
    elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCTIONS and not node.keywords and len(node.args) == 1:
        result = float(_FUNCTIONS[node.func.id](_evaluate(node.args[0], variables, depth + 1)))
    else:
        raise ValueError(f"unsupported mathematical expression element: {type(node).__name__}")
    if not math.isfinite(result):
        raise ValueError("expression produced a non-finite result")
    return result


def evaluate_expression(expression: str, variables: Mapping[str, float] | None = None) -> float:
    if not isinstance(expression, str) or not expression.strip() or len(expression) > 2_000:
        raise ValueError("expression must be non-empty text of at most 2000 characters")
    variables = {} if variables is None else variables
    if not isinstance(variables, Mapping) or len(variables) > 100:
        raise ValueError("variables must be a mapping of at most 100 symbols")
    checked: dict[str, float] = {}
    for key, value in variables.items():
        if not isinstance(key, str) or not key.isidentifier():
            raise ValueError("variable names must be valid identifiers")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"variable {key!r} must be finite")
        checked[key] = float(value)
    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise ValueError("invalid mathematical expression") from exc
    if sum(1 for _ in ast.walk(tree)) > 100:
        raise ValueError("expression contains too many operations")
    try:
        return _evaluate(tree, checked)
    except (ArithmeticError, OverflowError) as exc:
        raise ValueError(f"mathematical domain error: {type(exc).__name__}") from exc


def validate_expression(expression: str) -> tuple[str, ...]:
    """Validate the safe expression grammar without assigning values to symbols."""
    if not isinstance(expression, str) or not expression.strip() or len(expression) > 2_000:
        raise ValueError("expression must be non-empty text of at most 2000 characters")
    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise ValueError("invalid mathematical expression") from exc
    nodes = list(ast.walk(tree))
    if len(nodes) > 100:
        raise ValueError("expression contains too many operations")
    symbols: set[str] = set()
    for node in nodes:
        if isinstance(node, ast.Name):
            if node.id not in _FUNCTIONS:
                symbols.add(node.id)
        elif isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCTIONS or node.keywords or len(node.args) != 1:
                raise ValueError("expression contains an unsupported function call")
        elif isinstance(node, (ast.Expression, ast.Load, ast.Constant, ast.BinOp, ast.UnaryOp,
                               ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod, ast.UAdd, ast.USub)):
            if isinstance(node, ast.Constant) and (isinstance(node.value, bool) or not isinstance(node.value, (int, float)) or not math.isfinite(float(node.value))):
                raise ValueError("expression constants must be finite numbers")
        else:
            raise ValueError(f"unsupported mathematical expression element: {type(node).__name__}")
    return tuple(sorted(symbols))
