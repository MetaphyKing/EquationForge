"""
EquationForge Core - ASCII Visualizer and Report Generator
Produces ASCII charts for terminals and HTML report for browser viewing.
Zero external dependencies — works everywhere.

Author: ATLAS | Team Brain | Logan Smith / Metaphy LLC
"""

import math
import os
from typing import Dict, List, Optional, Tuple

from .equation import Equation


def plot_fit(actual: List[float], predicted: List[float],
             title: str = "Equation Fit",
             width: int = 60, height: int = 15) -> str:
    """
    ASCII scatter plot comparing actual vs predicted values.

    Args:
        actual: Ground truth values
        predicted: Model predictions
        title: Chart title
        width: Chart width in characters
        height: Chart height in rows

    Returns:
        Multi-line ASCII string ready to print
    """
    pairs = [(a, p) for a, p in zip(actual, predicted)
             if _is_finite(a) and _is_finite(p)]

    if not pairs:
        return f"[{title}]\nNo valid data to plot"

    a_vals, p_vals = zip(*pairs)
    all_vals = list(a_vals) + list(p_vals)
    min_val = min(all_vals)
    max_val = max(all_vals)
    val_range = max_val - min_val if max_val != min_val else 1.0

    # Create grid
    grid = [[' '] * width for _ in range(height)]

    def to_col(v: float) -> int:
        return min(width - 1, int((v - min_val) / val_range * (width - 1)))

    def to_row(v: float) -> int:
        return min(height - 1, int((1 - (v - min_val) / val_range) * (height - 1)))

    # Plot perfect fit line
    for i in range(width):
        val = min_val + (i / (width - 1)) * val_range
        row = to_row(val)
        if 0 <= row < height:
            grid[row][i] = '·'

    # Plot actual vs predicted points
    for a, p in pairs:
        a_col = to_col(a)
        p_row = to_row(p)
        if 0 <= p_row < height and 0 <= a_col < width:
            existing = grid[p_row][a_col]
            if existing == '·':
                grid[p_row][a_col] = 'O'  # Overlap with ideal line
            else:
                grid[p_row][a_col] = '+'

    lines = [f"  {title}"]
    lines.append(f"  {'─' * width}")
    for row_idx, row in enumerate(grid):
        val_at_row = max_val - (row_idx / max(height - 1, 1)) * val_range
        label = f"{val_at_row:8.3g} │"
        lines.append(label + ''.join(row))

    lines.append(f"         └{'─' * width}")
    lines.append(f"          {min_val:.3g}{' ' * (width - 20)}{max_val:.3g}")
    lines.append(f"  Legend: + = predicted,  · = perfect fit line,  O = overlap")
    lines.append(f"  x-axis: actual values,  y-axis: predicted values")

    return '\n'.join(lines)


def plot_residuals(actual: List[float], predicted: List[float],
                   title: str = "Residuals",
                   width: int = 60, height: int = 10) -> str:
    """
    ASCII histogram of residuals (actual - predicted).
    Residuals should be centered around 0 for a good fit.
    """
    pairs = [(a, p) for a, p in zip(actual, predicted)
             if _is_finite(a) and _is_finite(p)]

    if not pairs:
        return f"[{title}]\nNo valid data"

    residuals = [a - p for a, p in pairs]
    min_r = min(residuals)
    max_r = max(residuals)

    if min_r == max_r:
        return f"[{title}]\nAll residuals = {min_r:.4g} (perfect fit)"

    # Build histogram
    n_bins = min(width // 3, 20)
    bin_size = (max_r - min_r) / n_bins
    bins = [0] * n_bins

    for r in residuals:
        bin_idx = min(n_bins - 1, int((r - min_r) / bin_size))
        bins[bin_idx] += 1

    max_count = max(bins) if bins else 1

    lines = [f"  {title}  (residuals = actual - predicted, ideal: centered at 0)"]
    lines.append(f"  {'─' * (n_bins * 3 + 5)}")

    for row in range(height, 0, -1):
        threshold = (row / height) * max_count
        bar_row = '  │'
        for count in bins:
            bar_row += '█  ' if count >= threshold else '   '
        lines.append(bar_row)

    lines.append('  └' + '───' * n_bins)

    # X-axis labels
    x_labels = f"  {min_r:7.3g}"
    x_labels += ' ' * (n_bins * 3 // 2 - 7)
    x_labels += '0'
    x_labels += ' ' * (n_bins * 3 // 2 - 7)
    x_labels += f"{max_r:.3g}"
    lines.append(x_labels)

    mean_res = sum(residuals) / len(residuals)
    std_res = math.sqrt(sum(r ** 2 for r in residuals) / len(residuals))
    lines.append(f"  Mean residual: {mean_res:.4g}  Std: {std_res:.4g}  n={len(residuals)}")

    return '\n'.join(lines)


def plot_feature_importance(correlations: Dict[str, float],
                             title: str = "Feature Correlations with Target",
                             width: int = 40) -> str:
    """
    ASCII horizontal bar chart of feature correlations.

    Args:
        correlations: Dict of {feature_name: correlation_coefficient}
        title: Chart title
        width: Bar width in characters
    """
    if not correlations:
        return f"[{title}]\nNo features to show"

    lines = [f"  {title}"]
    lines.append(f"  {'─' * (width + 30)}")

    sorted_features = sorted(correlations.items(),
                              key=lambda x: abs(x[1]) if _is_finite(x[1]) else 0,
                              reverse=True)

    for feat, corr in sorted_features:
        if not _is_finite(corr):
            continue
        bar_len = int(abs(corr) * width)
        direction = '+' if corr >= 0 else '-'
        bar = f"{'█' * bar_len}"
        lines.append(f"  {feat[:20]:20s} │{direction}{bar:<{width}}│ {corr:+.3f}")

    return '\n'.join(lines)


def metrics_table(equation: Equation) -> str:
    """
    Format equation metrics as an ASCII table.
    """
    m = equation.metrics
    lines = [
        f"  ┌─────────────────────────────────────────────┐",
        f"  │  Equation: {equation.name[:40]:<40s}│",
        f"  │  Type: {equation.equation_type:<45s}│",
        f"  │  ID: {equation.eq_id:<47s}│",
        f"  ├─────────────────────────────────────────────┤",
        f"  │  R²           : {m.r2:.6f}{' ':26s}│",
        f"  │  Adjusted R²  : {m.adj_r2:.6f}{' ':26s}│",
        f"  │  MAE          : {m.mae:.6f}{' ':26s}│",
        f"  │  MSE          : {m.mse:.6f}{' ':26s}│",
        f"  │  RMSE         : {m.rmse:.6f}{' ':26s}│",
        f"  │  Samples      : {m.n_samples:<35d}│",
        f"  │  Features     : {m.n_features:<35d}│",
    ]
    if m.cross_val_r2 is not None:
        lines.append(f"  │  CV R²        : {m.cross_val_r2:.6f}{' ':26s}│")
    lines.append(f"  └─────────────────────────────────────────────┘")
    return '\n'.join(lines)


def comparison_table(equations: List[Equation]) -> str:
    """
    Format a comparison table of multiple equations ranked by R².
    """
    if not equations:
        return "No equations to compare"

    sorted_eqs = sorted(equations,
                         key=lambda e: e.metrics.r2 if e.metrics.r2 == e.metrics.r2 else -1,
                         reverse=True)

    header = f"  {'#':>3}  {'Name':<30}  {'Type':<15}  {'R²':>8}  {'MAE':>10}  {'RMSE':>10}  {'N':>6}"
    divider = f"  {'─'*3}  {'─'*30}  {'─'*15}  {'─'*8}  {'─'*10}  {'─'*10}  {'─'*6}"

    lines = [
        "  EQUATION COMPARISON TABLE (ranked by R²)",
        "  " + "═" * 90,
        header,
        divider,
    ]

    for i, eq in enumerate(sorted_eqs):
        m = eq.metrics
        r2_str = f"{m.r2:.4f}" if _is_finite(m.r2) else "  N/A  "
        mae_str = f"{m.mae:.4f}" if _is_finite(m.mae) else "    N/A   "
        rmse_str = f"{m.rmse:.4f}" if _is_finite(m.rmse) else "    N/A   "
        row = (
            f"  {i+1:>3}  {eq.name[:30]:<30}  {eq.equation_type[:15]:<15}  "
            f"{r2_str:>8}  {mae_str:>10}  {rmse_str:>10}  {m.n_samples:>6}"
        )
        lines.append(row)

    lines.append("  " + "═" * 90)

    # Best equation call-out
    if sorted_eqs:
        best = sorted_eqs[0]
        lines.append(f"\n  🏆 Best: {best.name}")
        lines.append(f"     Expression: {best.expression}")
        lines.append(f"     R² = {best.metrics.r2:.4f}  |  " + best.metrics.summary())

    return '\n'.join(lines)


def generate_html_report(equation: Equation, actual: List[float],
                          predicted: List[float], output_path: str) -> str:
    """
    Generate a standalone HTML report for an equation.

    Args:
        equation: The equation to report on
        actual: Actual target values
        predicted: Predicted values from equation
        output_path: Where to save the HTML file

    Returns:
        Path to the created file
    """
    residuals = [a - p for a, p in zip(actual, predicted)
                 if _is_finite(a) and _is_finite(p)]
    mean_res = sum(residuals) / len(residuals) if residuals else 0

    # Basic stats
    m = equation.metrics

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>EquationForge Report: {equation.name}</title>
<style>
  body {{ font-family: 'Courier New', monospace; background: #0d0d0d; color: #00ff88; margin: 20px; }}
  h1 {{ color: #00ffcc; border-bottom: 2px solid #00ff88; padding-bottom: 10px; }}
  h2 {{ color: #88ffcc; }}
  .metric {{ display: inline-block; background: #1a1a1a; border: 1px solid #00ff88;
             padding: 10px 20px; margin: 5px; border-radius: 4px; }}
  .metric .value {{ font-size: 1.5em; color: #00ffcc; }}
  .metric .label {{ font-size: 0.8em; color: #88ff88; }}
  .expression {{ background: #1a1a1a; border-left: 3px solid #00ff88;
                 padding: 15px; font-size: 1.1em; margin: 15px 0; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th {{ background: #1a2a1a; color: #00ffcc; padding: 8px; text-align: left; }}
  td {{ padding: 6px 8px; border-bottom: 1px solid #1a1a1a; }}
  .good {{ color: #00ff88; }}
  .warn {{ color: #ffcc00; }}
  .poor {{ color: #ff4444; }}
  footer {{ margin-top: 30px; color: #448844; font-size: 0.8em; }}
</style>
</head>
<body>
<h1>⚗️ EquationForge Report</h1>
<p><strong>Equation:</strong> {equation.name}</p>
<p><strong>Type:</strong> {equation.equation_type} | <strong>ID:</strong> {equation.eq_id} | <strong>Generated:</strong> {equation.created_at[:10]}</p>

<h2>Expression</h2>
<div class="expression">{equation.expression}</div>

<h2>Fit Metrics</h2>
<div>
  <div class="metric"><div class="value {'good' if m.r2 >= 0.7 else 'warn' if m.r2 >= 0.4 else 'poor'}">{m.r2:.4f}</div><div class="label">R²</div></div>
  <div class="metric"><div class="value">{m.adj_r2:.4f}</div><div class="label">Adj R²</div></div>
  <div class="metric"><div class="value">{m.mae:.4f}</div><div class="label">MAE</div></div>
  <div class="metric"><div class="value">{m.mse:.4f}</div><div class="label">MSE</div></div>
  <div class="metric"><div class="value">{m.rmse:.4f}</div><div class="label">RMSE</div></div>
  <div class="metric"><div class="value">{m.n_samples}</div><div class="label">Samples</div></div>
</div>

<h2>Coefficients</h2>
<table>
  <tr><th>Parameter</th><th>Value</th></tr>
  {''.join(f"<tr><td>{k}</td><td>{v:.6g}</td></tr>" for k, v in equation.coefficients.items())}
</table>

<h2>Features</h2>
<p>{', '.join(equation.features)}</p>

<h2>Tags</h2>
<p>{' '.join(f'<span style="background:#1a2a1a;padding:2px 8px;border-radius:3px;margin:2px">{t}</span>' for t in equation.tags)}</p>

{'<h2>Notes</h2><p>' + equation.notes + '</p>' if equation.notes else ''}

<h2>Residuals Summary</h2>
<p>Mean residual: {mean_res:.4g} | n={len(residuals)}</p>
<p>{_r2_interpretation(m.r2)}</p>

<footer>
  Generated by EquationForge v1.0.0 | Builder: ATLAS | Logan Smith / Metaphy LLC<br>
  Team Brain | For the Maximum Benefit of Life.
</footer>
</body>
</html>"""

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)

    return output_path


def _r2_interpretation(r2: float) -> str:
    """Return plain-English interpretation of R² value."""
    if not _is_finite(r2):
        return "R² could not be computed (check for missing data)"
    if r2 >= 0.95:
        return "🟢 Excellent fit (R² ≥ 0.95) — equation explains 95%+ of variance"
    elif r2 >= 0.80:
        return "🟢 Good fit (R² ≥ 0.80) — equation explains 80%+ of variance"
    elif r2 >= 0.60:
        return "🟡 Moderate fit (R² 0.60-0.80) — useful but consider more features"
    elif r2 >= 0.40:
        return "🟡 Weak fit (R² 0.40-0.60) — detects signal but high noise"
    elif r2 >= 0:
        return "🔴 Poor fit (R² < 0.40) — limited predictive value; try different equation form"
    else:
        return "🔴 Negative R² — equation is worse than a simple mean baseline"


def _is_finite(val: float) -> bool:
    """Check if value is a finite real number."""
    try:
        return not (math.isnan(val) or math.isinf(val))
    except (TypeError, ValueError):
        return False
