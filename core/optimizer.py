"""
EquationForge Core - Coefficient Optimizer
Finds optimal coefficients for equation templates via grid search and gradient descent.
Pure Python — no scipy required (falls back to grid search by default).

Author: ATLAS | Team Brain | Logan Smith / Metaphy LLC
"""

import itertools
import math
from typing import Callable, Dict, List, Optional, Tuple

from .equation import Equation, EquationMetrics
from .scorer import score_all


def grid_search(equation: Equation, dataset,
                param_ranges: Dict[str, Tuple[float, float, int]],
                target: str = None) -> Equation:
    """
    Optimize equation coefficients via exhaustive grid search.

    Args:
        equation: Equation object with coefficient placeholders
        dataset: DataSet to optimize against
        param_ranges: Dict of {param_name: (min, max, n_steps)}
                      e.g. {'w1': (0.0, 1.0, 10), 'w2': (0.0, 1.0, 10)}
        target: Target column name (uses equation.target if None)

    Returns:
        New Equation with optimized coefficients and updated metrics

    Example:
        # Optimize Hunter Protocol weights
        ranges = {
            'w1': (0, 1, 10),
            'w2': (0, 1, 10),
            'w3': (0, 1, 10),
        }
        optimized = grid_search(hunter_template, dataset, ranges)
    """
    target_col = target or equation.target
    actual = dataset.get_column(target_col)

    if not actual:
        raise ValueError(f"Target column '{target_col}' not found in dataset")

    # Build grid
    param_names = list(param_ranges.keys())
    param_grids = []
    for name in param_names:
        lo, hi, steps = param_ranges[name]
        if steps <= 1:
            param_grids.append([lo])
        else:
            step_size = (hi - lo) / (steps - 1)
            param_grids.append([lo + i * step_size for i in range(steps)])

    # Search
    best_r2 = float('-inf')
    best_coefficients = dict(equation.coefficients)

    for combo in itertools.product(*param_grids):
        trial_coefficients = {**equation.coefficients}
        for name, val in zip(param_names, combo):
            trial_coefficients[name] = val

        trial_eq = Equation(
            name=equation.name,
            expression=equation.expression,
            equation_type=equation.equation_type,
            features=equation.features,
            target=equation.target,
            coefficients=trial_coefficients,
        )

        predictions = trial_eq.evaluate_batch(dataset.rows)
        metrics = score_all(actual, predictions, n_features=len(param_names))
        r2 = metrics.get('r2', float('-inf'))

        if r2 != r2:  # NaN check
            r2 = float('-inf')

        if r2 > best_r2:
            best_r2 = r2
            best_coefficients = trial_coefficients.copy()

    # Build optimized equation
    optimized = Equation(
        name=f"{equation.name} [optimized]",
        expression=equation.expression,
        equation_type=equation.equation_type,
        features=equation.features,
        target=equation.target,
        coefficients=best_coefficients,
        data_source=dataset.source,
        tags=equation.tags + ['optimized', 'grid_search'],
        notes=f"Grid search optimized. {len(param_names)} params, "
              f"{'×'.join(str(param_ranges[n][2]) for n in param_names)} grid points.",
    )

    # Compute final metrics
    predictions = optimized.evaluate_batch(dataset.rows)
    metrics_dict = score_all(actual, predictions, n_features=len(param_names))
    optimized.metrics = EquationMetrics(
        r2=metrics_dict['r2'],
        adj_r2=metrics_dict['adj_r2'],
        mae=metrics_dict['mae'],
        mse=metrics_dict['mse'],
        rmse=metrics_dict['rmse'],
        n_samples=metrics_dict['n_samples'],
        n_features=len(param_names),
    )

    return optimized


def gradient_descent(equation: Equation, dataset,
                     learning_rate: float = 0.01,
                     epochs: int = 500,
                     target: str = None,
                     momentum: float = 0.9,
                     verbose: bool = False) -> Equation:
    """
    Optimize equation coefficients using gradient descent with momentum.
    Pure Python implementation — finds gradient numerically.

    Args:
        equation: Equation with coefficient variables to optimize
        dataset: DataSet to optimize against
        learning_rate: Step size (default 0.01)
        epochs: Number of gradient steps (default 500)
        target: Target column name
        momentum: Momentum factor (default 0.9, 0=no momentum)
        verbose: Print progress every 50 epochs

    Returns:
        Equation with optimized coefficients

    Note:
        Uses numerical gradient (finite differences): dL/dw ≈ (L(w+ε) - L(w-ε)) / 2ε
        This avoids needing symbolic differentiation.
    """
    target_col = target or equation.target
    actual = dataset.get_column(target_col)

    if not actual:
        raise ValueError(f"Target column '{target_col}' not found in dataset")

    EPSILON = 1e-5

    def compute_loss(coefficients: Dict[str, float]) -> float:
        """MSE loss."""
        trial_eq = Equation(
            name=equation.name,
            expression=equation.expression,
            equation_type=equation.equation_type,
            features=equation.features,
            target=equation.target,
            coefficients=coefficients,
        )
        predictions = trial_eq.evaluate_batch(dataset.rows)
        pairs = [(a, p) for a, p in zip(actual, predictions)
                 if _is_finite(a) and _is_finite(p)]
        if not pairs:
            return float('inf')
        a_clean, p_clean = zip(*pairs)
        return sum((a - p) ** 2 for a, p in zip(a_clean, p_clean)) / len(pairs)

    # Start from equation's current coefficients
    coefficients = dict(equation.coefficients)

    # Initialize momentum velocities
    velocities = {k: 0.0 for k in coefficients}
    best_loss = compute_loss(coefficients)
    best_coefficients = dict(coefficients)

    for epoch in range(epochs):
        # Compute numerical gradients
        gradients = {}
        for param in coefficients:
            coef_plus = {**coefficients, param: coefficients[param] + EPSILON}
            coef_minus = {**coefficients, param: coefficients[param] - EPSILON}
            loss_plus = compute_loss(coef_plus)
            loss_minus = compute_loss(coef_minus)
            gradients[param] = (loss_plus - loss_minus) / (2 * EPSILON)

        # Update with momentum
        for param in coefficients:
            velocities[param] = momentum * velocities[param] - learning_rate * gradients[param]
            coefficients[param] += velocities[param]

        current_loss = compute_loss(coefficients)
        if current_loss < best_loss:
            best_loss = current_loss
            best_coefficients = dict(coefficients)

        if verbose and epoch % 50 == 0:
            print(f"  Epoch {epoch}: loss={current_loss:.6f}")

    # Build optimized equation
    optimized = Equation(
        name=f"{equation.name} [gd-optimized]",
        expression=equation.expression,
        equation_type=equation.equation_type,
        features=equation.features,
        target=equation.target,
        coefficients=best_coefficients,
        data_source=dataset.source,
        tags=equation.tags + ['optimized', 'gradient_descent'],
        notes=f"Gradient descent optimized. lr={learning_rate}, epochs={epochs}",
    )

    # Final metrics
    predictions = optimized.evaluate_batch(dataset.rows)
    metrics_dict = score_all(actual, predictions, n_features=len(best_coefficients))
    optimized.metrics = EquationMetrics(
        r2=metrics_dict['r2'],
        adj_r2=metrics_dict['adj_r2'],
        mae=metrics_dict['mae'],
        mse=metrics_dict['mse'],
        rmse=metrics_dict['rmse'],
        n_samples=metrics_dict['n_samples'],
        n_features=len(best_coefficients),
    )

    return optimized


def optimize(equation: Equation, dataset,
             method: str = 'auto',
             param_ranges: Dict = None,
             **kwargs) -> Equation:
    """
    Smart optimization router — selects method based on problem size.

    Args:
        equation: Equation to optimize
        dataset: Training DataSet
        method: 'grid', 'gradient', or 'auto' (default)
        param_ranges: For grid search — {param: (min, max, steps)}
        **kwargs: Passed to the chosen optimizer

    Returns:
        Optimized Equation

    Auto selection logic:
        - ≤4 parameters AND user provided ranges: grid search
        - >4 parameters OR no ranges: gradient descent
    """
    n_params = len(equation.coefficients)

    if method == 'grid' or (method == 'auto' and param_ranges and n_params <= 4):
        if param_ranges is None:
            # Default ranges: try -2 to 2
            param_ranges = {k: (-2.0, 2.0, 20) for k in equation.coefficients}
        return grid_search(equation, dataset, param_ranges, **kwargs)
    else:
        return gradient_descent(equation, dataset, **kwargs)


def _is_finite(val: float) -> bool:
    """Check if value is a finite real number."""
    try:
        return not (math.isnan(val) or math.isinf(val))
    except (TypeError, ValueError):
        return False
