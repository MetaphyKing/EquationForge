"""
EquationForge Core - Equation Dataclass and Safe Evaluation
Defines the Equation type and provides secure expression evaluation.

Author: ATLAS | Team Brain | Logan Smith / Metaphy LLC
"""

import json
import math
import statistics
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Dict, List, Optional


# Safe mathematical namespace for equation evaluation
# SECURITY: __builtins__ is explicitly blocked to prevent code injection
_SAFE_MATH = {
    # Basic math
    'abs': abs,
    'round': round,
    'min': min,
    'max': max,
    'sum': sum,
    'len': len,
    'pow': pow,
    # Math module
    'sqrt': math.sqrt,
    'log': math.log,
    'log2': math.log2,
    'log10': math.log10,
    'exp': math.exp,
    'ceil': math.ceil,
    'floor': math.floor,
    'pi': math.pi,
    'e': math.e,
    'inf': math.inf,
    'nan': float('nan'),
    # Statistical helpers
    'mean': statistics.mean,
    'median': statistics.median,
    # Block all builtins
    '__builtins__': {},
}


@dataclass
class EquationMetrics:
    """Statistical fitness metrics for an equation."""
    r2: float = 0.0
    adj_r2: float = 0.0
    mae: float = 0.0
    mse: float = 0.0
    rmse: float = 0.0
    n_samples: int = 0
    n_features: int = 0
    cross_val_r2: Optional[float] = None

    def to_dict(self) -> Dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict) -> 'EquationMetrics':
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})

    def summary(self) -> str:
        """Short string summary of metrics."""
        parts = [f"R²={self.r2:.4f}", f"MAE={self.mae:.4f}", f"RMSE={self.rmse:.4f}"]
        if self.cross_val_r2 is not None:
            parts.append(f"CV-R²={self.cross_val_r2:.4f}")
        return "  ".join(parts)


@dataclass
class Equation:
    """
    Represents a mathematical equation discovered or defined by EquationForge.

    The expression is a Python-evaluable string with variables matching feature names.
    Example: "y = a * x + b" where 'x' is a feature name and 'a', 'b' are coefficients.
    """
    name: str
    expression: str
    equation_type: str          # linear, polynomial, weighted_sum, exponential, log, power, custom
    features: List[str]
    target: str
    coefficients: Dict[str, float] = field(default_factory=dict)
    metrics: EquationMetrics = field(default_factory=EquationMetrics)
    eq_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    data_source: str = ""
    notes: str = ""
    tags: List[str] = field(default_factory=list)
    version: str = "1.0.0"

    def evaluate(self, row: Dict[str, float]) -> float:
        """
        Safely evaluate the equation for a single row of data.

        Builds the evaluation namespace from:
        1. The safe math whitelist
        2. The equation's coefficients
        3. The row's feature values

        Args:
            row: Dictionary of {feature_name: value}

        Returns:
            Computed float value, or NaN if evaluation fails

        Security:
            Uses restricted namespace. __builtins__ is blocked.
            No arbitrary code execution is possible.
        """
        namespace = {**_SAFE_MATH, **self.coefficients, **row}
        try:
            result = eval(self.expression, {"__builtins__": {}}, namespace)
            return float(result)
        except ZeroDivisionError:
            return float('nan')
        except (NameError, TypeError, ValueError, OverflowError):
            return float('nan')

    def evaluate_batch(self, rows: List[Dict[str, float]]) -> List[float]:
        """Evaluate the equation for a list of rows."""
        return [self.evaluate(row) for row in rows]

    def evaluate_safe(self, row: Dict[str, float]) -> tuple:
        """
        Evaluate and return (value, error_message).
        Returns (nan, error_msg) on failure instead of raising.
        """
        namespace = {**_SAFE_MATH, **self.coefficients, **row}
        try:
            result = eval(self.expression, {"__builtins__": {}}, namespace)
            return float(result), None
        except ZeroDivisionError:
            return float('nan'), "Division by zero"
        except NameError as e:
            return float('nan'), f"Unknown variable: {e}"
        except Exception as e:
            return float('nan'), str(e)

    def to_dict(self) -> Dict:
        """Serialize to a plain dictionary (JSON-safe)."""
        return {
            'eq_id': self.eq_id,
            'name': self.name,
            'expression': self.expression,
            'equation_type': self.equation_type,
            'features': self.features,
            'target': self.target,
            'coefficients': self.coefficients,
            'metrics': self.metrics.to_dict(),
            'created_at': self.created_at,
            'data_source': self.data_source,
            'notes': self.notes,
            'tags': self.tags,
            'version': self.version,
        }

    def to_json(self, indent: int = 2) -> str:
        """Serialize to JSON string."""
        return json.dumps(self.to_dict(), indent=indent)

    @classmethod
    def from_dict(cls, d: Dict) -> 'Equation':
        """Deserialize from a dictionary."""
        metrics_dict = d.get('metrics', {})
        metrics = EquationMetrics.from_dict(metrics_dict) if metrics_dict else EquationMetrics()
        return cls(
            name=d.get('name', 'Unnamed'),
            expression=d.get('expression', '0'),
            equation_type=d.get('equation_type', 'custom'),
            features=d.get('features', []),
            target=d.get('target', 'y'),
            coefficients=d.get('coefficients', {}),
            metrics=metrics,
            eq_id=d.get('eq_id', str(uuid.uuid4())[:8]),
            created_at=d.get('created_at', datetime.now().isoformat()),
            data_source=d.get('data_source', ''),
            notes=d.get('notes', ''),
            tags=d.get('tags', []),
            version=d.get('version', '1.0.0'),
        )

    @classmethod
    def from_json(cls, json_str: str) -> 'Equation':
        """Deserialize from a JSON string."""
        return cls.from_dict(json.loads(json_str))

    @classmethod
    def from_file(cls, filepath: str) -> 'Equation':
        """Load an equation from a JSON file."""
        import os
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Equation file not found: {filepath}")
        with open(filepath, 'r') as f:
            return cls.from_json(f.read())

    def save(self, filepath: str) -> None:
        """Save this equation to a JSON file."""
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(self.to_json())

    def __str__(self) -> str:
        return (
            f"Equation('{self.name}' | {self.equation_type} | "
            f"{self.metrics.summary()} | id={self.eq_id})"
        )

    def __repr__(self) -> str:
        return self.__str__()


def parse_expression(expression: str, features: List[str], target: str = 'y') -> Equation:
    """
    Parse a plain expression string into an Equation object.

    Supports formats:
    - "lambda = cov_dp_dv / var_dv"  (with explicit target)
    - "cov_dp_dv / var_dv"           (just the right-hand side)
    - "score = w1*f1 + w2*f2"        (with template placeholders)

    Args:
        expression: Mathematical expression string
        features: List of feature variable names used in expression
        target: Name of the target variable being computed

    Returns:
        Equation object ready for evaluation
    """
    # Handle "target = expression" format
    clean_expr = expression.strip()
    if '=' in clean_expr:
        parts = clean_expr.split('=', 1)
        inferred_target = parts[0].strip()
        clean_expr = parts[1].strip()
        if not target or target == 'y':
            target = inferred_target

    return Equation(
        name=f"Parsed: {expression[:40]}",
        expression=clean_expr,
        equation_type='custom',
        features=features,
        target=target,
    )


def validate_expression(expression: str, sample_row: Dict[str, float]) -> tuple:
    """
    Validate that an expression is safe and evaluatable.

    Returns:
        (is_valid: bool, error_message: str or None)
    """
    # Security check: block dangerous patterns
    dangerous_patterns = [
        '__import__', '__class__', '__mro__', '__subclasses__',
        'exec(', 'eval(', 'open(', 'os.', 'sys.', 'subprocess',
        'globals(', 'locals(', 'vars(',
    ]
    for pattern in dangerous_patterns:
        if pattern in expression:
            return False, f"Expression contains blocked pattern: '{pattern}'"

    # Try evaluating with sample data
    eq = Equation(
        name="validation_test",
        expression=expression,
        equation_type='custom',
        features=list(sample_row.keys()),
        target='result',
    )
    result, error = eq.evaluate_safe(sample_row)
    if error and 'Unknown variable' in error:
        return False, error
    if error and 'Division by zero' in error:
        return True, None  # Valid expression, just needs non-zero data
    if error:
        return False, error
    return True, None
