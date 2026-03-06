"""EquationForge Core Package"""
from .data_loader import DataSet, load_csv, load_json, load_inline, validate, filter_nan_rows
from .equation import Equation, EquationMetrics, parse_expression, validate_expression
from .scorer import r_squared, adjusted_r_squared, mae, mse, rmse, score_all, cross_validate, feature_correlations
from .fitting import fit_linear, fit_polynomial, fit_weighted_sum, fit_symbolic, auto_fit
from .optimizer import grid_search, gradient_descent, optimize
from .composer import compose_weighted_sum, compose_product, compose_max, evaluate_composite
from .library import add, get, list_all, delete, search, export_to_file, get_stats
from .visualizer import plot_fit, plot_residuals, plot_feature_importance, metrics_table, comparison_table, generate_html_report
from .explainer import explain, explain_expression, explain_coefficients

__all__ = [
    'DataSet', 'load_csv', 'load_json', 'load_inline', 'validate', 'filter_nan_rows',
    'Equation', 'EquationMetrics', 'parse_expression', 'validate_expression',
    'r_squared', 'adjusted_r_squared', 'mae', 'mse', 'rmse', 'score_all',
    'cross_validate', 'feature_correlations',
    'fit_linear', 'fit_polynomial', 'fit_weighted_sum', 'fit_symbolic', 'auto_fit',
    'grid_search', 'gradient_descent', 'optimize',
    'compose_weighted_sum', 'compose_product', 'compose_max', 'evaluate_composite',
    'add', 'get', 'list_all', 'delete', 'search', 'export_to_file', 'get_stats',
    'plot_fit', 'plot_residuals', 'plot_feature_importance', 'metrics_table',
    'comparison_table', 'generate_html_report',
    'explain', 'explain_expression', 'explain_coefficients',
]
