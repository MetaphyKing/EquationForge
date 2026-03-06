"""
EquationForge Core - Curve Fitting Module
Implements multiple fitting strategies following Logan's Delta Change Philosophy:
Start simple, add complexity only when proven necessary.

Tier 1: Linear regression (OLS via normal equations) - always try first
Tier 2: Polynomial regression (Vandermonde matrix approach)
Tier 3: Weighted sum optimization (for composite scores)
Tier 4: Symbolic regression (genetic programming, last resort)

Author: ATLAS | Team Brain | Logan Smith / Metaphy LLC
"""

import math
import random
from typing import Dict, List, Optional, Tuple

from .equation import Equation, EquationMetrics
from .scorer import r_squared, score_all


# ──────────────────────────────────────────────────────────────────────────────
# TIER 1: Linear Regression (OLS)
# ──────────────────────────────────────────────────────────────────────────────

def fit_linear(X: List[List[float]], y: List[float],
               feature_names: List[str], target_name: str = 'y',
               data_source: str = '') -> Equation:
    """
    Ordinary Least Squares linear regression using normal equations.
    Solves: beta = (X^T X)^-1 X^T y
    Pure Python — no numpy required.

    Args:
        X: Feature matrix (list of rows, each row is a list of feature values)
        y: Target vector
        feature_names: Names of features (for equation expression)
        target_name: Name of target variable
        data_source: Source identifier for metadata

    Returns:
        Fitted Equation with coefficients and metrics

    Raises:
        ValueError: If X and y have mismatched lengths or X is empty
    """
    if not X or not y:
        raise ValueError("Cannot fit empty dataset")
    if len(X) != len(y):
        raise ValueError(f"X rows ({len(X)}) != y length ({len(y)})")

    n = len(X)
    m = len(X[0])

    # Add bias term (intercept) — prepend 1 to each row
    X_aug = [[1.0] + list(row) for row in X]
    aug_names = ['intercept'] + list(feature_names)

    # Compute X^T X and X^T y
    XtX = _mat_mult(_mat_transpose(X_aug), X_aug)
    Xty = _mat_vec_mult(_mat_transpose(X_aug), y)

    # Solve via Gaussian elimination
    try:
        coefficients_vec = _solve_linear_system(XtX, Xty)
    except ValueError:
        # Singular matrix — use ridge regression as fallback
        coefficients_vec = _ridge_regression(X_aug, y, lambda_=1e-6)

    # Map to named coefficients
    coefficients = {aug_names[i]: coefficients_vec[i] for i in range(len(aug_names))}

    # Build expression string
    terms = [f"{coefficients_vec[0]:.6g}"]
    for i, name in enumerate(feature_names):
        coef = coefficients_vec[i + 1]
        if coef >= 0:
            terms.append(f"+ {coef:.6g}*{name}")
        else:
            terms.append(f"- {abs(coef):.6g}*{name}")
    expression = " ".join(terms)

    # Compute predictions and metrics
    predictions = [_dot(X_aug[i], coefficients_vec) for i in range(n)]
    metrics_dict = score_all(y, predictions, n_features=m)
    metrics = EquationMetrics(
        r2=metrics_dict['r2'],
        adj_r2=metrics_dict['adj_r2'],
        mae=metrics_dict['mae'],
        mse=metrics_dict['mse'],
        rmse=metrics_dict['rmse'],
        n_samples=metrics_dict['n_samples'],
        n_features=m,
    )

    return Equation(
        name=f"Linear: {target_name} ~ {' + '.join(feature_names[:3])}{'...' if len(feature_names) > 3 else ''}",
        expression=expression,
        equation_type='linear',
        features=list(feature_names),
        target=target_name,
        coefficients=coefficients,
        metrics=metrics,
        data_source=data_source,
        tags=['linear', 'regression', 'ols'],
    )


# ──────────────────────────────────────────────────────────────────────────────
# TIER 2: Polynomial Regression
# ──────────────────────────────────────────────────────────────────────────────

def fit_polynomial(x: List[float], y: List[float], degree: int = 2,
                   feature_name: str = 'x', target_name: str = 'y',
                   data_source: str = '') -> Equation:
    """
    Polynomial regression via Vandermonde matrix.
    Fits: y = a0 + a1*x + a2*x² + ... + an*x^degree

    Args:
        x: Single feature values
        y: Target values
        degree: Polynomial degree (default 2, use ≤4 for speed)
        feature_name: Name of the x feature
        target_name: Name of target variable
        data_source: Source identifier

    Returns:
        Fitted polynomial Equation
    """
    if not x or not y:
        raise ValueError("Cannot fit empty dataset")
    if len(x) != len(y):
        raise ValueError(f"x length ({len(x)}) != y length ({len(y)})")
    if degree < 1 or degree > 10:
        raise ValueError(f"Degree must be 1-10, got {degree}")

    n = len(x)

    # Build Vandermonde matrix [1, x, x², ..., x^degree]
    X_vander = [[xi ** d for d in range(degree + 1)] for xi in x]
    col_names = ['intercept'] + [f"{feature_name}^{d}" if d > 1 else feature_name
                                  for d in range(1, degree + 1)]

    # Solve via normal equations
    XtX = _mat_mult(_mat_transpose(X_vander), X_vander)
    Xty = _mat_vec_mult(_mat_transpose(X_vander), y)

    try:
        coeffs = _solve_linear_system(XtX, Xty)
    except ValueError:
        coeffs = _ridge_regression(X_vander, y, lambda_=1e-6)

    # Build expression
    terms = [f"{coeffs[0]:.6g}"]
    for d in range(1, degree + 1):
        coef = coeffs[d]
        power_str = feature_name if d == 1 else f"({feature_name}**{d})"
        if coef >= 0:
            terms.append(f"+ {coef:.6g}*{power_str}")
        else:
            terms.append(f"- {abs(coef):.6g}*{power_str}")
    expression = " ".join(terms)

    # Compute metrics
    predictions = [_dot(X_vander[i], coeffs) for i in range(n)]
    metrics_dict = score_all(y, predictions, n_features=degree)
    metrics = EquationMetrics(
        r2=metrics_dict['r2'],
        adj_r2=metrics_dict['adj_r2'],
        mae=metrics_dict['mae'],
        mse=metrics_dict['mse'],
        rmse=metrics_dict['rmse'],
        n_samples=metrics_dict['n_samples'],
        n_features=degree,
    )

    coefficients = {col_names[i]: coeffs[i] for i in range(len(col_names))}

    return Equation(
        name=f"Poly-{degree}: {target_name} ~ f({feature_name})",
        expression=expression,
        equation_type='polynomial',
        features=[feature_name],
        target=target_name,
        coefficients=coefficients,
        metrics=metrics,
        data_source=data_source,
        tags=['polynomial', f'degree_{degree}'],
    )


# ──────────────────────────────────────────────────────────────────────────────
# TIER 3: Weighted Sum Optimization
# ──────────────────────────────────────────────────────────────────────────────

def fit_weighted_sum(features: Dict[str, List[float]], y: List[float],
                     target_name: str = 'score', data_source: str = '',
                     normalize: bool = True) -> Equation:
    """
    Discover optimal weights for a weighted sum: score = w1*f1 + w2*f2 + ...
    Uses linear regression to find the optimal non-negative weights.
    Used for composite scoring functions like Hunter Protocol.

    Args:
        features: Dict of {feature_name: list_of_values}
        y: Target scores
        target_name: Name of the composite score
        data_source: Source identifier
        normalize: If True, normalize weights to sum to 1.0

    Returns:
        Equation with named weights as coefficients
    """
    feature_names = list(features.keys())
    X = [[features[name][i] for name in feature_names] for i in range(len(y))]

    eq = fit_linear(X, y, feature_names, target_name, data_source)

    # Re-label as weighted sum
    coefficients = {k: v for k, v in eq.coefficients.items() if k != 'intercept'}

    if normalize:
        total_weight = sum(abs(v) for v in coefficients.values())
        if total_weight > 0:
            coefficients = {k: v / total_weight for k, v in coefficients.items()}

    terms = " + ".join(f"{v:.4g}*{k}" for k, v in coefficients.items())
    expression = terms

    eq.name = f"WeightedSum: {target_name}"
    eq.expression = expression
    eq.equation_type = 'weighted_sum'
    eq.coefficients = coefficients
    eq.tags = ['weighted_sum', 'composite', 'scoring']

    return eq


# ──────────────────────────────────────────────────────────────────────────────
# TIER 4: Symbolic Regression (Simple Genetic Programming)
# ──────────────────────────────────────────────────────────────────────────────

def fit_symbolic(X: List[List[float]], y: List[float],
                 feature_names: List[str], target_name: str = 'y',
                 generations: int = 30, population: int = 50,
                 data_source: str = '') -> List[Equation]:
    """
    Simple symbolic regression using genetic programming.
    Evolves mathematical expressions to fit the data.

    This is the most powerful but slowest method — use when linear/poly fitting
    produces R² < 0.5 and you suspect a non-standard relationship.

    Args:
        X: Feature matrix
        y: Target values
        feature_names: Names of features
        target_name: Name of target variable
        generations: Number of evolutionary generations (default 30)
        population: Population size (default 50)
        data_source: Source identifier

    Returns:
        List of Equation objects (best first, up to 5)
    """
    # Operators and their arities
    UNARY_OPS = ['sqrt_abs', 'log_abs', 'exp_clip', 'square', 'cube']
    BINARY_OPS = ['+', '-', '*', '/']

    def make_terminal():
        if feature_names and random.random() < 0.7:
            return random.choice(feature_names)
        return str(round(random.uniform(-5, 5), 2))

    def make_expr(depth: int = 0) -> str:
        if depth >= 3 or (depth > 0 and random.random() < 0.4):
            return make_terminal()

        op = random.choice(BINARY_OPS + UNARY_OPS[:2])

        if op in BINARY_OPS:
            left = make_expr(depth + 1)
            right = make_expr(depth + 1)
            return f"({left} {op} {right})"
        else:  # unary
            arg = make_expr(depth + 1)
            if op == 'sqrt_abs':
                return f"sqrt(abs({arg}) + 1e-9)"
            elif op == 'log_abs':
                return f"log(abs({arg}) + 1e-9)"
            elif op == 'exp_clip':
                return f"exp(min(max({arg}, -10), 10))"
            elif op == 'square':
                return f"(({arg})**2)"
            elif op == 'cube':
                return f"(({arg})**3)"
        return make_terminal()

    def evaluate_expr(expr: str, X: List[List[float]], y: List[float]) -> float:
        """Evaluate expression fitness (R²). Returns -inf on error."""
        predictions = []
        for i, row in enumerate(X):
            row_dict = {name: X[i][j] for j, name in enumerate(feature_names)}
            namespace = {
                'abs': abs, 'sqrt': math.sqrt, 'log': math.log,
                'exp': math.exp, 'min': min, 'max': max, 'pow': pow,
                '__builtins__': {},
                **row_dict
            }
            try:
                result = eval(expr, {"__builtins__": {}}, namespace)
                predictions.append(float(result))
            except Exception:
                return float('-inf')

        if len(predictions) != len(y):
            return float('-inf')

        return r_squared(y, predictions)

    def mutate(expr: str) -> str:
        """Randomly mutate an expression."""
        mutations = [
            lambda e: e.replace(
                random.choice(feature_names) if feature_names else 'x',
                random.choice(feature_names) if feature_names else 'x',
                1
            ),
            lambda e: f"({e} + {round(random.uniform(-1, 1), 2)})",
            lambda e: f"({e} * {round(random.uniform(0.5, 2), 2)})",
            lambda _: make_expr(0),
        ]
        return random.choice(mutations)(expr)

    # Initialize population
    population_list = [make_expr(0) for _ in range(population)]
    best_exprs = []

    for gen in range(generations):
        # Evaluate fitness
        scored = []
        for expr in population_list:
            fitness = evaluate_expr(expr, X, y)
            if fitness != float('-inf'):
                scored.append((fitness, expr))

        if not scored:
            population_list = [make_expr(0) for _ in range(population)]
            continue

        # Sort by fitness (best first)
        scored.sort(key=lambda x: x[0], reverse=True)

        # Keep top 20% as elite
        elite_size = max(2, population // 5)
        elite = [e for _, e in scored[:elite_size]]

        # Track best overall
        if scored[0][0] > (best_exprs[0][0] if best_exprs else float('-inf')):
            best_exprs = scored[:5]

        # Generate new population
        new_pop = list(elite)
        while len(new_pop) < population:
            parent = random.choice(elite)
            child = mutate(parent)
            new_pop.append(child)
        population_list = new_pop

    # Convert best expressions to Equation objects
    results = []
    seen_r2 = set()

    for r2_val, expr in (best_exprs[:5] if best_exprs else []):
        r2_rounded = round(r2_val, 3)
        if r2_rounded in seen_r2:
            continue
        seen_r2.add(r2_rounded)

        predictions = []
        for i, row in enumerate(X):
            row_dict = {name: X[i][j] for j, name in enumerate(feature_names)}
            namespace = {
                'abs': abs, 'sqrt': math.sqrt, 'log': math.log,
                'exp': math.exp, 'min': min, 'max': max, 'pow': pow,
                '__builtins__': {},
                **row_dict
            }
            try:
                predictions.append(float(eval(expr, {"__builtins__": {}}, namespace)))
            except Exception:
                predictions.append(float('nan'))

        metrics_dict = score_all(y, predictions, n_features=len(feature_names))
        metrics = EquationMetrics(
            r2=metrics_dict['r2'],
            adj_r2=metrics_dict['adj_r2'],
            mae=metrics_dict['mae'],
            mse=metrics_dict['mse'],
            rmse=metrics_dict['rmse'],
            n_samples=metrics_dict['n_samples'],
            n_features=len(feature_names),
        )

        results.append(Equation(
            name=f"Symbolic (R²={r2_val:.3f}): {expr[:40]}",
            expression=expr,
            equation_type='symbolic',
            features=list(feature_names),
            target=target_name,
            metrics=metrics,
            data_source=data_source,
            tags=['symbolic', 'genetic_programming'],
        ))

    return results if results else []


# ──────────────────────────────────────────────────────────────────────────────
# AUTO-FIT: Intelligent method selection
# ──────────────────────────────────────────────────────────────────────────────

def auto_fit(X: List[List[float]], y: List[float],
             feature_names: List[str], target_name: str = 'y',
             data_source: str = '',
             r2_threshold: float = 0.7,
             max_poly_degree: int = 3,
             try_symbolic: bool = False) -> List[Equation]:
    """
    Automatically selects the best fitting strategy.
    Following Logan's Delta Change Detection Philosophy: Start Simple.

    Strategy:
    1. Try linear (always fastest)
    2. If linear R² < threshold AND single feature → try polynomial up to degree N
    3. If still poor → optionally try symbolic regression
    4. Return all results sorted by R²

    Args:
        X: Feature matrix
        y: Target values
        feature_names: Feature names
        target_name: Target variable name
        data_source: Source identifier
        r2_threshold: R² below this triggers polynomial fitting (default 0.7)
        max_poly_degree: Maximum polynomial degree to try (default 3)
        try_symbolic: If True, add symbolic regression as last resort

    Returns:
        List of Equations sorted by R² (best first)
    """
    results = []

    # Tier 1: Linear
    try:
        linear_eq = fit_linear(X, y, feature_names, target_name, data_source)
        results.append(linear_eq)
    except Exception as e:
        pass

    best_r2 = results[0].metrics.r2 if results else 0.0

    # Tier 2: Polynomial (single feature only)
    if best_r2 < r2_threshold and len(feature_names) == 1:
        x_flat = [row[0] for row in X]
        for degree in range(2, max_poly_degree + 1):
            try:
                poly_eq = fit_polynomial(
                    x_flat, y, degree=degree,
                    feature_name=feature_names[0],
                    target_name=target_name,
                    data_source=data_source
                )
                results.append(poly_eq)
                if poly_eq.metrics.r2 >= r2_threshold:
                    break
            except Exception:
                pass

    # Tier 4: Symbolic (optional, slow)
    if try_symbolic:
        sym_results = fit_symbolic(
            X, y, feature_names, target_name, data_source=data_source
        )
        results.extend(sym_results)

    # Sort by R² descending
    results.sort(key=lambda eq: eq.metrics.r2 if eq.metrics.r2 == eq.metrics.r2 else -1,
                 reverse=True)

    return results


# ──────────────────────────────────────────────────────────────────────────────
# Pure Python linear algebra helpers
# ──────────────────────────────────────────────────────────────────────────────

def _mat_transpose(M: List[List[float]]) -> List[List[float]]:
    """Transpose a matrix."""
    if not M or not M[0]:
        return []
    rows, cols = len(M), len(M[0])
    return [[M[r][c] for r in range(rows)] for c in range(cols)]


def _mat_mult(A: List[List[float]], B: List[List[float]]) -> List[List[float]]:
    """Multiply two matrices."""
    rows_A, cols_A = len(A), len(A[0])
    rows_B, cols_B = len(B), len(B[0])
    if cols_A != rows_B:
        raise ValueError(f"Matrix dimension mismatch: {cols_A} != {rows_B}")
    result = [[0.0] * cols_B for _ in range(rows_A)]
    for i in range(rows_A):
        for j in range(cols_B):
            result[i][j] = sum(A[i][k] * B[k][j] for k in range(cols_A))
    return result


def _mat_vec_mult(M: List[List[float]], v: List[float]) -> List[float]:
    """Multiply matrix M by column vector v."""
    return [sum(M[i][j] * v[j] for j in range(len(v))) for i in range(len(M))]


def _dot(a: List[float], b: List[float]) -> float:
    """Dot product of two vectors."""
    return sum(x * y for x, y in zip(a, b))


def _solve_linear_system(A: List[List[float]], b: List[float]) -> List[float]:
    """
    Solve Ax = b using Gaussian elimination with partial pivoting.
    Raises ValueError if matrix is singular.
    """
    n = len(A)
    # Augmented matrix [A|b]
    M = [A[i][:] + [b[i]] for i in range(n)]

    for col in range(n):
        # Find pivot
        pivot_row = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[pivot_row][col]) < 1e-12:
            raise ValueError(f"Singular matrix (near-zero pivot at column {col})")

        # Swap rows
        M[col], M[pivot_row] = M[pivot_row], M[col]

        # Eliminate below
        for row in range(col + 1, n):
            factor = M[row][col] / M[col][col]
            for j in range(col, n + 1):
                M[row][j] -= factor * M[col][j]

    # Back substitution
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = M[i][n]
        for j in range(i + 1, n):
            x[i] -= M[i][j] * x[j]
        x[i] /= M[i][i]

    return x


def _ridge_regression(X: List[List[float]], y: List[float],
                       lambda_: float = 0.01) -> List[float]:
    """
    Ridge regression: solve (X^T X + lambda*I)^-1 X^T y
    Fallback when OLS matrix is singular.
    """
    n = len(X)
    m = len(X[0])
    XtX = _mat_mult(_mat_transpose(X), X)
    # Add ridge penalty to diagonal
    for i in range(m):
        XtX[i][i] += lambda_
    Xty = _mat_vec_mult(_mat_transpose(X), y)
    return _solve_linear_system(XtX, Xty)
