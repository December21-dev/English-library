#!/usr/bin/env python3
"""
Calculator: safely evaluate arithmetic expressions without using eval.

Supported:
- Operators: +, -, *, /, //, %, **
- Parentheses: (...)
- Unary plus/minus: +x, -x

Usage:
  python calculator.py "2 + 3 * (4 - 1)"

Interactive mode (REPL):
  python calculator.py
  > 2+3*4
  14
  > quit

This module exposes evaluate_expression(expr: str) -> float|int.
"""

from __future__ import annotations

import argparse
import ast
import operator
import sys
from typing import Union


Number = Union[int, float]


class SafeEvaluator(ast.NodeVisitor):
    """Safely evaluate arithmetic expressions using Python's AST.

    Only a restricted subset of nodes and operators is allowed.
    """

    _bin_ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }

    _unary_ops = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def visit(self, node):  # type: ignore[override]
        return super().visit(node)

    def generic_visit(self, node):  # type: ignore[override]
        raise ValueError(f"Unsupported syntax: {type(node).__name__}")

    def visit_Expression(self, node: ast.Expression) -> Number:  # type: ignore[override]
        return self.visit(node.body)

    def visit_BinOp(self, node: ast.BinOp) -> Number:  # type: ignore[override]
        left_value = self.visit(node.left)
        right_value = self.visit(node.right)
        operator_type = type(node.op)
        if operator_type not in self._bin_ops:
            raise ValueError(f"Unsupported binary operator: {operator_type.__name__}")
        try:
            return self._bin_ops[operator_type](left_value, right_value)
        except ZeroDivisionError as error:
            raise ZeroDivisionError("Division by zero") from error

    def visit_UnaryOp(self, node: ast.UnaryOp) -> Number:  # type: ignore[override]
        operand_value = self.visit(node.operand)
        operator_type = type(node.op)
        if operator_type not in self._unary_ops:
            raise ValueError(f"Unsupported unary operator: {operator_type.__name__}")
        return self._unary_ops[operator_type](operand_value)

    def visit_Num(self, node: ast.Num) -> Number:  # type: ignore[override]
        return node.n  # For Python <3.8 compatibility

    def visit_Constant(self, node: ast.Constant) -> Number:  # type: ignore[override]
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("Only numeric constants are allowed")


def evaluate_expression(expression: str) -> Number:
    """Evaluate an arithmetic expression safely.

    Args:
        expression: The arithmetic expression string.

    Returns:
        The numeric result as int or float.
    """
    try:
        parsed = ast.parse(expression, mode="eval")
    except SyntaxError as error:
        raise ValueError("Invalid expression syntax") from error

    evaluator = SafeEvaluator()
    result = evaluator.visit(parsed)

    # Normalize -0.0 to 0.0 for nicer output
    if isinstance(result, float) and result == 0:
        result = 0.0
    return result


def _run_repl(precision: int) -> int:
    print("Calculator REPL. Type 'quit' or 'exit' to leave.")
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

        if line.lower() in {"quit", "exit"}:
            return 0
        if not line:
            continue

        try:
            value = evaluate_expression(line)
            if isinstance(value, float) and not value.is_integer():
                print(f"{value:.{precision}f}")
            else:
                # Print ints without decimal part
                print(int(value) if float(value).is_integer() else value)
        except Exception as error:  # noqa: BLE001
            print(f"Error: {error}")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Safe arithmetic calculator")
    parser.add_argument(
        "expression",
        nargs="?",
        help="Expression to evaluate. If omitted, starts interactive mode.",
    )
    parser.add_argument(
        "--precision",
        type=int,
        default=6,
        help="Decimal places for floating results in REPL (default: 6)",
    )
    args = parser.parse_args(argv)

    if args.expression is None:
        return _run_repl(args.precision)

    try:
        value = evaluate_expression(args.expression)
    except Exception as error:  # noqa: BLE001
        print(f"Error: {error}")
        return 2

    if isinstance(value, float) and value.is_integer():
        # Render 2.0 as 2 for CLI output
        print(int(value))
    else:
        print(value)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

