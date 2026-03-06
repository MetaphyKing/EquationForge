"""
EquationForge Core - Statistical Scoring Module
Computes R², MAE, MSE, RMSE, and cross-validation metrics.
Pure Python — no external dependencies required.

Author: ATLAS | Team Brain | Logan Smith / Metaphy LLC
"""

import math
from typing import Dict, List, Optional, Tuple


def mean(values: List[float]) -> float:
    """Compute arithmetic mean."""
    if not values:
        raise ValueError("Cannot compute mean of empty list")
    return sum(values) / len(values)


def variance(values: List[float]) -> float:
    """Compute population variance."""
    if len(values) < 2:
        return 0.0
    mu = mean(values)
    return sum((v - mu) ** 2 for v in values) / len(values)


def r_squared(actual: List[float], predicted: List[float]) -> float:
    """
    Compute R² (coefficient of determination).
    R² = 1 - SS_res / SS_tot
    Range: -inf to 1.0 (1.0 = perfect fit, 0.0 = mean baseline, <0 = worse than mean)

    Args:
        actual: Ground truth values
        predicted: Model predictions

    Returns:
        R² value, or 0.0 if SS_tot = 0 (constant target)
    """
    if len(actual) != len(predicted):
        raise ValueError(
            f"Length mismatch: actual={len(actual)}, predicted={len(predicted)}"
        )
    n = len(actual)
    if n == 0:
        return 0.0

    # Filter out NaN pairs
    pairs = [
        (a, p) for a, p in zip(actual, predicted)
        if _is_finite(a) and _is_finite(p)
    ]
    if not pairs:
        return 0.0

    actual_clean, predicted_clean = zip(*pairs)
    y_mean = mean(list(actual_clean))
    ss_tot = sum((a - y_mean) ** 2 for a in actual_clean)
    ss_res = sum((a - p) ** 2 for a, p in zip(actual_clean, predicted_clean))

    if ss_tot == 0:
        return 1.0 if ss_res == 0 else 0.0

    return 1.0 - (ss_res / ss_tot)


def adjusted_r_squared(actual: List[float], predicted: List[float],
                        n_features: int) -> float:
    """
    Compute Adjusted R² — penalizes for excessive features.
    Adj R² = 1 - (1 - R²) * (n - 1) / (n - k - 1)
    where n = samples, k = number of features

    Returns R² if adjustment is not possible (too few samples).
    """
    n = len(actual)
    if n <= n_features + 1:
        return r_squared(actual, predicted)

    r2 = r_squared(actual, predicted)
    return 1 - (1 - r2) * (n - 1) / (n - n_features - 1)


def mae(actual: List[float], predicted: List[float]) -> float:
    """
    Mean Absolute Error.
    MAE = mean(|actual - predicted|)
    Lower is better. Same units as target.
    """
    pairs = _clean_pairs(actual, predicted)
    if not pairs:
        return float('nan')
    return mean([abs(a - p) for a, p in pairs])


def mse(actual: List[float], predicted: List[float]) -> float:
    """
    Mean Squared Error.
    MSE = mean((actual - predicted)²)
    Lower is better. Penalizes outliers more than MAE.
    """
    pairs = _clean_pairs(actual, predicted)
    if not pairs:
        return float('nan')
    return mean([(a - p) ** 2 for a, p in pairs])


def rmse(actual: List[float], predicted: List[float]) -> float:
    """
    Root Mean Squared Error.
    RMSE = sqrt(MSE)
    Lower is better. Same units as target.
    """
    mse_val = mse(actual, predicted)
    if mse_val != mse_val:  # NaN check
        return float('nan')
    return math.sqrt(mse_val)


def score_all(actual: List[float], predicted: List[float],
              n_features: int = 1) -> Dict[str, float]:
    """
    Compute all metrics in a single call.

    Returns:
        Dictionary with r2, adj_r2, mae, mse, rmse, n_valid_samples
    """
    pairs = _clean_pairs(actual, predicted)
    n = len(pairs)

    if n == 0:
        return {
            'r2': float('nan'),
            'adj_r2': float('nan'),
            'mae': float('nan'),
            'mse': float('nan'),
            'rmse': float('nan'),
            'n_samples': 0,
        }

    a_clean, p_clean = zip(*pairs)
    a_list, p_list = list(a_clean), list(p_clean)

    r2_val = r_squared(a_list, p_list)
    return {
        'r2': r2_val,
        'adj_r2': adjusted_r_squared(a_list, p_list, n_features),
        'mae': mae(a_list, p_list),
        'mse': mse(a_list, p_list),
        'rmse': rmse(a_list, p_list),
        'n_samples': n,
    }


def cross_validate(equation, dataset, k: int = 5) -> Dict[str, float]:
    """
    K-fold cross-validation.

    Args:
        equation: Equation object with evaluate() method
        dataset: DataSet object
        k: Number of folds (default 5)

    Returns:
        Dictionary with mean and std of R² across folds
    """
    from .equation import Equation
    from .data_loader import DataSet

    rows = dataset.rows
    n = len(rows)

    if n < k:
        return {'cv_r2_mean': float('nan'), 'cv_r2_std': float('nan'), 'k': k}

    fold_size = n // k
    r2_scores = []

    for i in range(k):
        start = i * fold_size
        end = start + fold_size if i < k - 1 else n

        val_rows = rows[start:end]
        train_rows = rows[:start] + rows[end:]

        if not val_rows or not train_rows:
            continue

        # Evaluate on validation fold
        actual_vals = [row.get(equation.target, float('nan')) for row in val_rows]
        predicted_vals = equation.evaluate_batch(val_rows)

        r2_val = r_squared(
            [v for v in actual_vals if _is_finite(v)],
            [p for a, p in zip(actual_vals, predicted_vals)
             if _is_finite(a) and _is_finite(p)]
        )
        r2_scores.append(r2_val)

    if not r2_scores:
        return {'cv_r2_mean': float('nan'), 'cv_r2_std': float('nan'), 'k': k}

    mean_r2 = mean(r2_scores)
    std_r2 = _std(r2_scores)

    return {
        'cv_r2_mean': mean_r2,
        'cv_r2_std': std_r2,
        'cv_r2_scores': r2_scores,
        'k': k,
    }


def pearson_correlation(x: List[float], y: List[float]) -> float:
    """
    Pearson correlation coefficient between two variables.
    Range: -1 to 1. |1| = perfect linear relationship.
    """
    pairs = _clean_pairs(x, y)
    if len(pairs) < 2:
        return float('nan')

    x_clean, y_clean = zip(*pairs)
    x_mean = mean(list(x_clean))
    y_mean = mean(list(y_clean))

    numerator = sum((xi - x_mean) * (yi - y_mean) for xi, yi in zip(x_clean, y_clean))
    x_var = sum((xi - x_mean) ** 2 for xi in x_clean)
    y_var = sum((yi - y_mean) ** 2 for yi in y_clean)

    denominator = math.sqrt(x_var * y_var)
    if denominator == 0:
        return 0.0

    return numerator / denominator


def feature_correlations(dataset, target: str) -> Dict[str, float]:
    """
    Compute Pearson correlation of each feature with the target.
    Helps identify which features are most predictive.

    Returns:
        Dict of {feature_name: correlation_coefficient}
    """
    target_vals = dataset.get_column(target)
    correlations = {}

    for col in dataset.columns:
        if col == target:
            continue
        feature_vals = dataset.get_column(col)
        correlations[col] = pearson_correlation(feature_vals, target_vals)

    return dict(sorted(
        correlations.items(),
        key=lambda kv: abs(kv[1]) if _is_finite(kv[1]) else 0,
        reverse=True
    ))


def compute_residuals(actual: List[float], predicted: List[float]) -> List[float]:
    """Compute residuals (actual - predicted) for each sample."""
    return [a - p for a, p in zip(actual, predicted)]


def _clean_pairs(actual: List[float], predicted: List[float]) -> List[Tuple[float, float]]:
    """Filter out NaN/inf pairs for metric computation."""
    return [
        (a, p) for a, p in zip(actual, predicted)
        if _is_finite(a) and _is_finite(p)
    ]


def _is_finite(val: float) -> bool:
    """Check if value is a finite real number (not NaN or inf)."""
    try:
        return not (math.isnan(val) or math.isinf(val))
    except (TypeError, ValueError):
        return False


def _std(values: List[float]) -> float:
    """Population standard deviation."""
    if len(values) < 2:
        return 0.0
    mu = mean(values)
    return math.sqrt(sum((v - mu) ** 2 for v in values) / len(values))
