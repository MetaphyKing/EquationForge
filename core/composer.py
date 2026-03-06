"""
EquationForge Core - Equation Composer
Combines multiple equations into composite scoring functions.

Author: ATLAS | Team Brain | Logan Smith / Metaphy LLC
"""

import uuid
from datetime import datetime
from typing import Dict, List, Optional

from .equation import Equation, EquationMetrics
from .scorer import score_all


def compose_weighted_sum(equations: List[Equation],
                          weights: List[float] = None,
                          name: str = None,
                          target: str = 'composite_score',
                          normalize_weights: bool = True) -> Equation:
    """
    Combine equations into a weighted sum composite.
    composite = w1*eq1 + w2*eq2 + ... + wn*eqn

    Args:
        equations: List of Equation objects to combine
        weights: Optional weights (default: equal weights)
        name: Name for the composite equation
        target: Target variable name for the composite
        normalize_weights: If True, normalize weights to sum to 1.0

    Returns:
        New composite Equation

    Example:
        # Combine Kyle's Lambda + VPIN + cancel_rate
        composite = compose_weighted_sum(
            [kyle_eq, vpin_eq, cancel_eq],
            weights=[0.4, 0.35, 0.25],
            name='FINAI Manipulation Score'
        )
    """
    if not equations:
        raise ValueError("Cannot compose empty equation list")

    n = len(equations)

    if weights is None:
        weights = [1.0 / n] * n
    elif len(weights) != n:
        raise ValueError(
            f"Weight count ({len(weights)}) must match equation count ({n})"
        )

    if normalize_weights:
        total = sum(abs(w) for w in weights)
        if total > 0:
            weights = [w / total for w in weights]

    # Create sub-variable names for each equation
    sub_vars = [f"_eq{i}" for i in range(n)]

    # Build composite expression using sub-variable names
    terms = [f"{weights[i]:.4g}*{sub_vars[i]}" for i in range(n)]
    composite_expr = " + ".join(terms)

    # Build coefficient dict
    coefficients = {sub_vars[i]: weights[i] for i in range(n)}

    # Collect all features from constituent equations
    all_features = []
    for eq in equations:
        for f in eq.features:
            if f not in all_features:
                all_features.append(f)

    composite_name = name or f"Composite({'+'.join(eq.name[:10] for eq in equations)})"

    # Store sub-equation references in notes
    sub_eq_info = "\n".join(
        f"  {sub_vars[i]}: {equations[i].name} (id={equations[i].eq_id})"
        for i in range(n)
    )

    composite = Equation(
        name=composite_name,
        expression=composite_expr,
        equation_type='composite_weighted_sum',
        features=all_features,
        target=target,
        coefficients=coefficients,
        notes=f"Composite of {n} equations:\n{sub_eq_info}",
        tags=['composite', 'weighted_sum'],
    )

    # Store constituent equations for later evaluation
    composite.metadata = {
        'constituents': [eq.to_dict() for eq in equations],
        'weights': weights,
        'sub_vars': sub_vars,
    }

    return composite


def compose_product(equations: List[Equation],
                    name: str = None,
                    target: str = 'product_score') -> Equation:
    """
    Combine equations via product: composite = eq1 * eq2 * ... * eqn
    Useful for AND-type logic where ALL conditions must be true.

    Args:
        equations: List of Equation objects
        name: Name for the composite
        target: Target variable name

    Returns:
        New composite Equation
    """
    if not equations:
        raise ValueError("Cannot compose empty equation list")

    sub_vars = [f"_eq{i}" for i in range(len(equations))]
    composite_expr = " * ".join(sub_vars)

    all_features = []
    for eq in equations:
        for f in eq.features:
            if f not in all_features:
                all_features.append(f)

    composite_name = name or f"Product({' × '.join(eq.name[:8] for eq in equations)})"

    composite = Equation(
        name=composite_name,
        expression=composite_expr,
        equation_type='composite_product',
        features=all_features,
        target=target,
        notes=f"Product of {len(equations)} equations",
        tags=['composite', 'product'],
    )
    composite.metadata = {
        'constituents': [eq.to_dict() for eq in equations],
        'sub_vars': sub_vars,
    }

    return composite


def compose_max(equations: List[Equation],
                name: str = None,
                target: str = 'max_score') -> Equation:
    """
    Combine equations by taking the maximum value.
    composite = max(eq1, eq2, ..., eqn)
    Useful for OR-type logic where ANY condition triggers.
    """
    if not equations:
        raise ValueError("Cannot compose empty equation list")

    sub_vars = [f"_eq{i}" for i in range(len(equations))]
    composite_expr = f"max([{', '.join(sub_vars)}])"

    all_features = []
    for eq in equations:
        for f in eq.features:
            if f not in all_features:
                all_features.append(f)

    composite_name = name or f"Max({', '.join(eq.name[:8] for eq in equations)})"

    composite = Equation(
        name=composite_name,
        expression=composite_expr,
        equation_type='composite_max',
        features=all_features,
        target=target,
        notes=f"Max of {len(equations)} equations",
        tags=['composite', 'max'],
    )
    composite.metadata = {
        'constituents': [eq.to_dict() for eq in equations],
        'sub_vars': sub_vars,
    }

    return composite


def evaluate_composite(composite: Equation, row: Dict) -> float:
    """
    Evaluate a composite equation against a row of data.
    First evaluates all constituent equations, then applies the composite.

    Args:
        composite: Composite Equation with metadata['constituents']
        row: Data row dict

    Returns:
        Computed composite score
    """
    if not hasattr(composite, 'metadata') or composite.metadata is None:
        # Fallback: treat as regular equation
        return composite.evaluate(row)

    constituents = composite.metadata.get('constituents', [])
    sub_vars = composite.metadata.get('sub_vars', [])

    if not constituents:
        return composite.evaluate(row)

    # Evaluate each sub-equation
    sub_values = {}
    for i, eq_dict in enumerate(constituents):
        from .equation import Equation as Eq
        sub_eq = Eq.from_dict(eq_dict)
        sub_values[sub_vars[i]] = sub_eq.evaluate(row)

    # Evaluate composite with sub-values
    from .equation import _SAFE_MATH
    namespace = {**_SAFE_MATH, **sub_values, **row}
    try:
        result = eval(composite.expression, {"__builtins__": {}}, namespace)
        return float(result)
    except Exception:
        return float('nan')


def evaluate_composite_batch(composite: Equation, rows: List[Dict]) -> List[float]:
    """Evaluate composite equation on a list of rows."""
    return [evaluate_composite(composite, row) for row in rows]
