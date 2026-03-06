"""
EquationForge - Comprehensive Test Suite
Bug Hunt Protocol: Build → Test → Break → Optimize

Tests: 20 unit tests + 10 integration tests
All edge cases explicitly tested.

Author: ATLAS | Team Brain | Logan Smith / Metaphy LLC
"""

import math
import os
import random
import sys
import tempfile
import unittest

# Ensure imports work from any directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.data_loader import (DataSet, load_csv, load_inline, load_json,
                               validate, filter_nan_rows)
from core.equation import (Equation, EquationMetrics, parse_expression,
                            validate_expression)
from core.scorer import (r_squared, adjusted_r_squared, mae, mse, rmse,
                          score_all, pearson_correlation, feature_correlations)
from core.fitting import (fit_linear, fit_polynomial, fit_weighted_sum,
                           fit_symbolic, auto_fit)
from core.optimizer import grid_search, gradient_descent, optimize
from core.composer import (compose_weighted_sum, compose_product, compose_max,
                            evaluate_composite)
from core.library import (add as lib_add, get as lib_get, list_all as lib_list,
                           delete as lib_delete, search as lib_search,
                           get_stats, update_tags)
from core.visualizer import (plot_fit, plot_residuals, plot_feature_importance,
                              metrics_table, comparison_table, generate_html_report)
from core.explainer import explain, explain_expression, explain_coefficients
from templates.finai_templates import (get_all_templates, get_template_by_name,
                                        kyle_lambda, vpin, hunter_protocol_template)


# ──────────────────────────────────────────────────────────────────────────────
# Test Fixtures
# ──────────────────────────────────────────────────────────────────────────────

def make_linear_data(n=50, slope=2.5, intercept=1.0, noise=0.1, seed=42):
    """Create synthetic linear data: y = slope * x + intercept + noise"""
    random.seed(seed)
    data = []
    for i in range(n):
        x = float(i)
        y = slope * x + intercept + random.gauss(0, noise)
        data.append({'x': x, 'y': y})
    return data


def make_poly_data(n=50, seed=42):
    """Create synthetic quadratic data: y = x^2 - 3x + 2 + noise"""
    random.seed(seed)
    data = []
    for i in range(n):
        x = float(i) / 5.0
        y = x ** 2 - 3 * x + 2 + random.gauss(0, 0.1)
        data.append({'x': x, 'y': y})
    return data


def make_multi_feature_data(n=50, seed=42):
    """Multi-feature: y = 2*x1 + 0.5*x2 - 1.0*x3 + noise"""
    random.seed(seed)
    data = []
    for _ in range(n):
        x1 = random.uniform(0, 10)
        x2 = random.uniform(0, 5)
        x3 = random.uniform(0, 2)
        y = 2 * x1 + 0.5 * x2 - 1.0 * x3 + random.gauss(0, 0.2)
        data.append({'x1': x1, 'x2': x2, 'x3': x3, 'y': y})
    return data


def make_test_equation() -> Equation:
    """Create a simple test equation."""
    return Equation(
        name="Test Linear",
        expression="2.5 * x + 1.0",
        equation_type="linear",
        features=["x"],
        target="y",
        coefficients={"slope": 2.5, "intercept": 1.0},
    )


def temp_library():
    """Create a temporary library file path."""
    fd, path = tempfile.mkstemp(suffix='.json')
    os.close(fd)
    os.unlink(path)  # Let library create it fresh
    return path


# ──────────────────────────────────────────────────────────────────────────────
# UNIT TESTS
# ──────────────────────────────────────────────────────────────────────────────

class TestDataLoader(unittest.TestCase):
    """Unit tests for data_loader module."""

    def test_load_inline_basic(self):
        """Test basic inline loading."""
        data = [{'x': 1.0, 'y': 2.0}, {'x': 2.0, 'y': 4.0}]
        dataset = load_inline(data)
        self.assertEqual(dataset.row_count, 2)
        self.assertIn('x', dataset.columns)
        self.assertIn('y', dataset.columns)

    def test_load_inline_empty(self):
        """Test that empty data raises ValueError."""
        with self.assertRaises(ValueError):
            load_inline([])

    def test_load_inline_string_values(self):
        """Test that string numeric values are converted."""
        data = [{'x': '1.5', 'y': '3.0'}]
        dataset = load_inline(data)
        self.assertEqual(dataset.rows[0]['x'], 1.5)
        self.assertEqual(dataset.rows[0]['y'], 3.0)

    def test_get_column(self):
        """Test column extraction."""
        data = [{'x': i * 1.0, 'y': i * 2.0} for i in range(5)]
        dataset = load_inline(data)
        x_vals = dataset.get_column('x')
        self.assertEqual(len(x_vals), 5)
        self.assertEqual(x_vals[0], 0.0)
        self.assertEqual(x_vals[4], 4.0)

    def test_get_X_y(self):
        """Test feature matrix and target vector extraction."""
        data = make_linear_data(20)
        dataset = load_inline(data)
        X, y = dataset.get_X_y(['x'], 'y')
        self.assertEqual(len(X), 20)
        self.assertEqual(len(y), 20)
        self.assertEqual(len(X[0]), 1)

    def test_validate_small_dataset_warning(self):
        """Test warning for small datasets."""
        data = [{'x': i * 1.0, 'y': i * 2.0} for i in range(5)]
        dataset = load_inline(data)
        warnings = validate(dataset)
        self.assertTrue(any('Small dataset' in w for w in warnings))

    def test_filter_nan_rows(self):
        """Test NaN row filtering."""
        data = [
            {'x': 1.0, 'y': 2.0},
            {'x': float('nan'), 'y': 3.0},
            {'x': 3.0, 'y': float('nan')},
            {'x': 4.0, 'y': 8.0},
        ]
        dataset = load_inline(data)
        clean = filter_nan_rows(dataset, ['x', 'y'])
        self.assertEqual(clean.row_count, 2)

    def test_load_csv(self):
        """Test CSV file loading."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv',
                                         delete=False, encoding='utf-8') as f:
            f.write("x,y,label\n")
            for i in range(10):
                f.write(f"{i},{i * 2.0},item_{i}\n")
            csv_path = f.name
        try:
            dataset = load_csv(csv_path)
            self.assertEqual(dataset.row_count, 10)
            self.assertIn('x', dataset.columns)
            self.assertIn('y', dataset.columns)
            # 'label' is non-numeric, should be excluded with numeric_only=True
        finally:
            os.unlink(csv_path)

    def test_load_csv_not_found(self):
        """Test FileNotFoundError for missing CSV."""
        with self.assertRaises(FileNotFoundError):
            load_csv("nonexistent_file_xyz.csv")


# ──────────────────────────────────────────────────────────────────────────────

class TestEquation(unittest.TestCase):
    """Unit tests for equation module."""

    def test_equation_evaluate(self):
        """Test basic equation evaluation."""
        eq = Equation(
            name="test", expression="2.0 * x + 1.0",
            equation_type="linear", features=["x"], target="y",
        )
        result = eq.evaluate({'x': 5.0})
        self.assertAlmostEqual(result, 11.0, places=5)

    def test_equation_evaluate_division_by_zero(self):
        """Test graceful handling of division by zero."""
        eq = Equation(
            name="test", expression="x / y",
            equation_type="custom", features=["x", "y"], target="z",
        )
        result = eq.evaluate({'x': 1.0, 'y': 0.0})
        self.assertTrue(math.isnan(result))

    def test_equation_evaluate_missing_variable(self):
        """Test NaN return for missing variable."""
        eq = Equation(
            name="test", expression="x + missing_var",
            equation_type="custom", features=["x"], target="y",
        )
        result = eq.evaluate({'x': 1.0})
        self.assertTrue(math.isnan(result))

    def test_equation_security_no_builtins(self):
        """Test that __import__ is blocked."""
        eq = Equation(
            name="test", expression="__import__('os').system('echo hacked')",
            equation_type="custom", features=[], target="y",
        )
        result = eq.evaluate({})
        self.assertTrue(math.isnan(result))

    def test_equation_serialization(self):
        """Test to_dict and from_dict round-trip."""
        eq = make_test_equation()
        eq_dict = eq.to_dict()
        restored = Equation.from_dict(eq_dict)
        self.assertEqual(restored.name, eq.name)
        self.assertEqual(restored.expression, eq.expression)
        self.assertEqual(restored.equation_type, eq.equation_type)

    def test_equation_json_roundtrip(self):
        """Test JSON serialization round-trip."""
        eq = make_test_equation()
        json_str = eq.to_json()
        restored = Equation.from_json(json_str)
        self.assertEqual(restored.name, eq.name)
        self.assertEqual(restored.expression, eq.expression)

    def test_equation_evaluate_batch(self):
        """Test batch evaluation."""
        eq = Equation(
            name="test", expression="x * 2",
            equation_type="linear", features=["x"], target="y",
        )
        rows = [{'x': float(i)} for i in range(5)]
        results = eq.evaluate_batch(rows)
        self.assertEqual(len(results), 5)
        self.assertAlmostEqual(results[0], 0.0)
        self.assertAlmostEqual(results[4], 8.0)

    def test_parse_expression(self):
        """Test expression parsing."""
        eq = parse_expression("lambda = cov_dp / var_dv", ["cov_dp", "var_dv"], "lambda")
        self.assertEqual(eq.target, "lambda")
        self.assertEqual(eq.expression, "cov_dp / var_dv")

    def test_equation_safe_math(self):
        """Test safe math functions work in expressions."""
        eq = Equation(
            name="test", expression="sqrt(x) + log(x + 1)",
            equation_type="custom", features=["x"], target="y",
        )
        result = eq.evaluate({'x': 4.0})
        expected = math.sqrt(4.0) + math.log(5.0)
        self.assertAlmostEqual(result, expected, places=5)


# ──────────────────────────────────────────────────────────────────────────────

class TestScorer(unittest.TestCase):
    """Unit tests for scorer module."""

    def test_r_squared_perfect_fit(self):
        """Perfect fit should give R² = 1.0."""
        actual = [1.0, 2.0, 3.0, 4.0, 5.0]
        r2 = r_squared(actual, actual)
        self.assertAlmostEqual(r2, 1.0, places=5)

    def test_r_squared_mean_baseline(self):
        """Predicting the mean should give R² ≈ 0.0."""
        actual = [1.0, 2.0, 3.0, 4.0, 5.0]
        mean_val = sum(actual) / len(actual)
        predicted = [mean_val] * len(actual)
        r2 = r_squared(actual, predicted)
        self.assertAlmostEqual(r2, 0.0, places=5)

    def test_r_squared_constant_target(self):
        """Constant target should return 1.0 when prediction is also constant."""
        actual = [5.0, 5.0, 5.0]
        predicted = [5.0, 5.0, 5.0]
        r2 = r_squared(actual, predicted)
        self.assertEqual(r2, 1.0)

    def test_mae_computation(self):
        """Test MAE calculation."""
        actual = [1.0, 2.0, 3.0]
        predicted = [1.5, 2.5, 3.5]
        result = mae(actual, predicted)
        self.assertAlmostEqual(result, 0.5, places=5)

    def test_rmse_computation(self):
        """Test RMSE calculation."""
        actual = [0.0, 0.0]
        predicted = [3.0, 4.0]
        result = rmse(actual, predicted)
        self.assertAlmostEqual(result, 3.5355, places=3)

    def test_score_all_returns_all_metrics(self):
        """Test that score_all returns all required metrics."""
        actual = [1.0, 2.0, 3.0, 4.0]
        predicted = [1.1, 2.1, 3.1, 4.1]
        metrics = score_all(actual, predicted)
        for key in ['r2', 'adj_r2', 'mae', 'mse', 'rmse', 'n_samples']:
            self.assertIn(key, metrics)

    def test_pearson_correlation(self):
        """Test Pearson correlation."""
        x = [1.0, 2.0, 3.0, 4.0, 5.0]
        y = [2.0, 4.0, 6.0, 8.0, 10.0]
        r = pearson_correlation(x, y)
        self.assertAlmostEqual(r, 1.0, places=5)

    def test_pearson_negative_correlation(self):
        """Test negative Pearson correlation."""
        x = [1.0, 2.0, 3.0, 4.0, 5.0]
        y = [5.0, 4.0, 3.0, 2.0, 1.0]
        r = pearson_correlation(x, y)
        self.assertAlmostEqual(r, -1.0, places=5)


# ──────────────────────────────────────────────────────────────────────────────

class TestFitting(unittest.TestCase):
    """Unit tests for fitting module."""

    def test_fit_linear_basic(self):
        """Test linear fit on clean data."""
        data = make_linear_data(50, slope=2.5, intercept=1.0, noise=0.0)
        dataset = load_inline(data)
        X, y = dataset.get_X_y(['x'], 'y')
        eq = fit_linear(X, y, ['x'], 'y')
        self.assertGreater(eq.metrics.r2, 0.99)
        # Check coefficient is approximately 2.5
        self.assertAlmostEqual(eq.coefficients.get('x', 0), 2.5, places=3)

    def test_fit_polynomial_quadratic(self):
        """Test polynomial fit on quadratic data."""
        data = make_poly_data(100)
        dataset = load_inline(data)
        x_flat = dataset.get_column('x')
        y = dataset.get_column('y')
        eq = fit_polynomial(x_flat, y, degree=2)
        self.assertGreater(eq.metrics.r2, 0.95)

    def test_fit_linear_empty_raises(self):
        """Test that empty input raises ValueError."""
        with self.assertRaises(ValueError):
            fit_linear([], [], ['x'], 'y')

    def test_fit_linear_multivariate(self):
        """Test multi-feature linear fit."""
        data = make_multi_feature_data(50)
        dataset = load_inline(data)
        X, y = dataset.get_X_y(['x1', 'x2', 'x3'], 'y')
        eq = fit_linear(X, y, ['x1', 'x2', 'x3'], 'y')
        self.assertGreater(eq.metrics.r2, 0.95)

    def test_auto_fit_selects_best(self):
        """Test that auto_fit returns equations sorted by R²."""
        data = make_linear_data(50)
        dataset = load_inline(data)
        X, y = dataset.get_X_y(['x'], 'y')
        results = auto_fit(X, y, ['x'], 'y')
        self.assertGreater(len(results), 0)
        # First result should have highest R²
        r2_vals = [eq.metrics.r2 for eq in results]
        self.assertEqual(r2_vals, sorted(r2_vals, reverse=True))

    def test_fit_polynomial_degree_validation(self):
        """Test degree out-of-range raises ValueError."""
        x = [1.0, 2.0, 3.0]
        y = [2.0, 4.0, 6.0]
        with self.assertRaises(ValueError):
            fit_polynomial(x, y, degree=15)

    def test_fit_weighted_sum(self):
        """Test weighted sum fitting."""
        n = 50
        random.seed(42)
        features = {
            'f1': [random.random() for _ in range(n)],
            'f2': [random.random() for _ in range(n)],
        }
        y = [0.7 * features['f1'][i] + 0.3 * features['f2'][i] for i in range(n)]
        eq = fit_weighted_sum(features, y)
        self.assertGreater(eq.metrics.r2, 0.80)


# ──────────────────────────────────────────────────────────────────────────────

class TestOptimizer(unittest.TestCase):
    """Unit tests for optimizer module."""

    def test_grid_search_finds_coefficients(self):
        """Test that grid search finds better coefficients than default."""
        data = make_linear_data(30, slope=2.5, intercept=1.0, noise=0.05)
        dataset = load_inline(data)
        eq = Equation(
            name="template",
            expression="a * x + b",
            equation_type="linear",
            features=["x"],
            target="y",
            coefficients={"a": 1.0, "b": 0.0},
        )
        optimized = grid_search(
            eq, dataset,
            param_ranges={"a": (1.0, 4.0, 10), "b": (0.0, 3.0, 10)}
        )
        self.assertGreater(optimized.metrics.r2, 0.90)

    def test_gradient_descent_improves_fit(self):
        """Test gradient descent improves from bad starting point."""
        data = make_linear_data(30, slope=2.5, intercept=1.0, noise=0.05)
        dataset = load_inline(data)
        eq = Equation(
            name="template",
            expression="a * x + b",
            equation_type="linear",
            features=["x"],
            target="y",
            coefficients={"a": 0.1, "b": 0.0},
        )
        optimized = gradient_descent(eq, dataset, learning_rate=0.001, epochs=200)
        # Should be better than the terrible starting point
        self.assertGreater(optimized.metrics.r2, 0.80)

    def test_optimize_auto_selects_method(self):
        """Test auto method selection in optimize()."""
        data = make_linear_data(20)
        dataset = load_inline(data)
        eq = Equation(
            name="t", expression="w1 * x + w2",
            equation_type="linear", features=["x"], target="y",
            coefficients={"w1": 1.0, "w2": 0.0},
        )
        result = optimize(
            eq, dataset, method='grid',
            param_ranges={"w1": (1.0, 4.0, 10), "w2": (0.0, 3.0, 10)}
        )
        self.assertGreater(result.metrics.r2, 0.90)


# ──────────────────────────────────────────────────────────────────────────────

class TestComposer(unittest.TestCase):
    """Unit tests for composer module."""

    def test_compose_weighted_sum_basic(self):
        """Test basic weighted sum composition."""
        eq1 = Equation(name="e1", expression="x * 2", equation_type="custom",
                        features=["x"], target="y")
        eq2 = Equation(name="e2", expression="x * 0.5", equation_type="custom",
                        features=["x"], target="y")
        composite = compose_weighted_sum([eq1, eq2], weights=[0.8, 0.2])
        self.assertEqual(composite.equation_type, "composite_weighted_sum")
        self.assertIn("_eq0", composite.expression)
        self.assertIn("_eq1", composite.expression)

    def test_compose_weight_normalization(self):
        """Test that weights are normalized to sum to 1.0."""
        eq1 = Equation(name="e1", expression="x", equation_type="custom",
                        features=["x"], target="y")
        eq2 = Equation(name="e2", expression="x", equation_type="custom",
                        features=["x"], target="y")
        composite = compose_weighted_sum([eq1, eq2], weights=[2.0, 2.0], normalize_weights=True)
        weight_sum = sum(composite.coefficients.values())
        self.assertAlmostEqual(weight_sum, 1.0, places=5)

    def test_compose_empty_raises(self):
        """Test that empty equation list raises ValueError."""
        with self.assertRaises(ValueError):
            compose_weighted_sum([])

    def test_compose_weight_mismatch_raises(self):
        """Test that weight count mismatch raises ValueError."""
        eq1 = Equation(name="e1", expression="x", equation_type="custom",
                        features=["x"], target="y")
        with self.assertRaises(ValueError):
            compose_weighted_sum([eq1], weights=[0.5, 0.5])

    def test_compose_product(self):
        """Test product composition."""
        eq1 = Equation(name="e1", expression="x", equation_type="custom",
                        features=["x"], target="y")
        eq2 = Equation(name="e2", expression="x", equation_type="custom",
                        features=["x"], target="y")
        composite = compose_product([eq1, eq2])
        self.assertEqual(composite.equation_type, "composite_product")

    def test_compose_max(self):
        """Test max composition."""
        eq1 = Equation(name="e1", expression="x", equation_type="custom",
                        features=["x"], target="y")
        eq2 = Equation(name="e2", expression="x * 2", equation_type="custom",
                        features=["x"], target="y")
        composite = compose_max([eq1, eq2])
        self.assertEqual(composite.equation_type, "composite_max")


# ──────────────────────────────────────────────────────────────────────────────

class TestLibrary(unittest.TestCase):
    """Unit tests for library module."""

    def setUp(self):
        self.lib_path = temp_library()

    def tearDown(self):
        if os.path.exists(self.lib_path):
            os.unlink(self.lib_path)

    def test_add_and_get(self):
        """Test adding and retrieving an equation."""
        eq = make_test_equation()
        eq_id = lib_add(eq, self.lib_path)
        self.assertIsNotNone(eq_id)

        retrieved = lib_get(eq_id, self.lib_path)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, eq.name)

    def test_list_all(self):
        """Test listing all equations."""
        for i in range(3):
            eq = Equation(name=f"eq{i}", expression="x", equation_type="linear",
                           features=["x"], target="y")
            lib_add(eq, self.lib_path)

        equations = lib_list(library_path=self.lib_path)
        self.assertEqual(len(equations), 3)

    def test_list_by_tag(self):
        """Test filtering by tag."""
        eq1 = Equation(name="eq1", expression="x", equation_type="linear",
                        features=["x"], target="y", tags=["finai", "test"])
        eq2 = Equation(name="eq2", expression="x", equation_type="linear",
                        features=["x"], target="y", tags=["other"])
        lib_add(eq1, self.lib_path)
        lib_add(eq2, self.lib_path)

        finai_eqs = lib_list(tag="finai", library_path=self.lib_path)
        self.assertEqual(len(finai_eqs), 1)
        self.assertEqual(finai_eqs[0].name, "eq1")

    def test_delete(self):
        """Test deleting an equation."""
        eq = make_test_equation()
        eq_id = lib_add(eq, self.lib_path)
        deleted = lib_delete(eq_id, self.lib_path)
        self.assertTrue(deleted)

        retrieved = lib_get(eq_id, self.lib_path)
        self.assertIsNone(retrieved)

    def test_delete_nonexistent(self):
        """Test deleting a nonexistent equation returns False."""
        result = lib_delete("nonexistent_id", self.lib_path)
        self.assertFalse(result)

    def test_search(self):
        """Test search functionality."""
        eq1 = Equation(name="Kyle's Lambda Test", expression="cov/var",
                        equation_type="custom", features=[], target="y")
        eq2 = Equation(name="VPIN Score", expression="abs/vol",
                        equation_type="custom", features=[], target="y")
        lib_add(eq1, self.lib_path)
        lib_add(eq2, self.lib_path)

        results = lib_search("kyle", self.lib_path)
        self.assertEqual(len(results), 1)
        self.assertIn("Kyle", results[0].name)

    def test_get_stats(self):
        """Test library statistics."""
        for i in range(5):
            eq = Equation(name=f"eq{i}", expression="x", equation_type="linear",
                           features=["x"], target="y")
            lib_add(eq, self.lib_path)

        stats = get_stats(self.lib_path)
        self.assertEqual(stats['total_equations'], 5)
        self.assertIn('type_breakdown', stats)
        self.assertIn('avg_r2', stats)


# ──────────────────────────────────────────────────────────────────────────────

class TestVisualizer(unittest.TestCase):
    """Unit tests for visualizer module."""

    def test_plot_fit_returns_string(self):
        """Test that plot_fit returns a non-empty string."""
        actual = [1.0, 2.0, 3.0, 4.0, 5.0]
        predicted = [1.1, 2.2, 2.9, 4.1, 5.2]
        result = plot_fit(actual, predicted)
        self.assertIsInstance(result, str)
        self.assertGreater(len(result), 0)

    def test_plot_residuals_returns_string(self):
        """Test residuals plot returns string."""
        actual = [1.0, 2.0, 3.0]
        predicted = [1.1, 1.9, 3.1]
        result = plot_residuals(actual, predicted)
        self.assertIsInstance(result, str)

    def test_metrics_table_returns_string(self):
        """Test metrics table formatting."""
        eq = make_test_equation()
        eq.metrics = EquationMetrics(r2=0.95, adj_r2=0.94, mae=0.05, mse=0.003, rmse=0.055, n_samples=100)
        result = metrics_table(eq)
        self.assertIn("0.9500", result)
        self.assertIn("R²", result)

    def test_comparison_table_sorted_by_r2(self):
        """Test that comparison table is sorted by R²."""
        eqs = []
        for r2 in [0.5, 0.9, 0.7]:
            eq = Equation(name=f"eq{r2}", expression="x",
                           equation_type="linear", features=["x"], target="y")
            eq.metrics = EquationMetrics(r2=r2)
            eqs.append(eq)

        result = comparison_table(eqs)
        # Best (0.9) should appear before worst (0.5)
        self.assertLess(result.find("0.9000"), result.find("0.5000"))

    def test_html_report_creates_file(self):
        """Test HTML report generation."""
        eq = make_test_equation()
        actual = [1.0, 2.0, 3.0]
        predicted = [1.1, 2.1, 3.1]
        with tempfile.NamedTemporaryFile(suffix='.html', delete=False) as f:
            out_path = f.name
        try:
            result = generate_html_report(eq, actual, predicted, out_path)
            self.assertTrue(os.path.exists(out_path))
            self.assertGreater(os.path.getsize(out_path), 0)
        finally:
            if os.path.exists(out_path):
                os.unlink(out_path)

    def test_plot_fit_empty_data(self):
        """Test graceful handling of empty/invalid data."""
        result = plot_fit([], [])
        self.assertIn("No valid data", result)

    def test_plot_feature_importance(self):
        """Test feature importance chart."""
        correlations = {'feature_a': 0.85, 'feature_b': -0.42, 'feature_c': 0.15}
        result = plot_feature_importance(correlations)
        self.assertIn("feature_a", result)
        self.assertIn("feature_b", result)


# ──────────────────────────────────────────────────────────────────────────────

class TestExplainer(unittest.TestCase):
    """Unit tests for explainer module."""

    def test_explain_kyle_lambda(self):
        """Test explanation of Kyle's Lambda."""
        eq = kyle_lambda()
        result = explain(eq, verbose=True)
        self.assertIn("Kyle", result)
        self.assertIn("price", result.lower())

    def test_explain_vpin(self):
        """Test explanation of VPIN."""
        eq = vpin()
        result = explain(eq)
        self.assertIn("VPIN", result)
        self.assertIn("informed", result.lower())

    def test_explain_generic_linear(self):
        """Test generic explanation for linear equations."""
        eq = Equation(
            name="My Linear", expression="2*x + 1",
            equation_type="linear", features=["x"], target="y",
        )
        result = explain(eq)
        self.assertIn("LINEAR", result)

    def test_explain_expression(self):
        """Test explaining a raw expression string."""
        result = explain_expression("x / y", features=["x", "y"])
        self.assertIsInstance(result, str)
        self.assertGreater(len(result), 0)

    def test_explain_coefficients(self):
        """Test coefficient explanation."""
        eq = make_test_equation()
        result = explain_coefficients(eq)
        self.assertIn("slope", result)
        self.assertIn("intercept", result)


# ──────────────────────────────────────────────────────────────────────────────

class TestFINAITemplates(unittest.TestCase):
    """Unit tests for FINAI templates."""

    def test_get_all_templates(self):
        """Test that all templates load correctly."""
        templates = get_all_templates()
        self.assertEqual(len(templates), 8)

    def test_all_templates_have_required_fields(self):
        """Test that all templates have name, expression, features, target, tags."""
        for t in get_all_templates():
            self.assertTrue(len(t.name) > 0, f"{t.name}: missing name")
            self.assertTrue(len(t.expression) > 0, f"{t.name}: missing expression")
            self.assertTrue(len(t.tags) > 0, f"{t.name}: missing tags")

    def test_kyle_lambda_template(self):
        """Test Kyle's Lambda template."""
        eq = kyle_lambda()
        self.assertIn("finai", eq.tags)
        self.assertIn("kyle_lambda", eq.tags)
        # Should be evaluatable with proper inputs
        result = eq.evaluate({'cov_dp_dv': 0.05, 'var_dv': 100.0})
        self.assertAlmostEqual(result, 0.0005, places=5)

    def test_hunter_protocol_template(self):
        """Test Hunter Protocol template evaluation."""
        eq = hunter_protocol_template()
        result = eq.evaluate({
            'source_credibility': 0.8,
            'rarity': 0.7,
            'urgency': 0.6,
            'cross_validation': 0.9,
            'impact_estimate': 0.8,
            'time_decay': 0.7,
        })
        self.assertGreater(result, 0.0)
        self.assertLess(result, 2.0)

    def test_get_template_by_name(self):
        """Test template lookup by name."""
        t = get_template_by_name("kyle")
        self.assertIsNotNone(t)
        self.assertIn("Kyle", t.name)

        t2 = get_template_by_name("nonexistent_template_xyz")
        self.assertIsNone(t2)


# ──────────────────────────────────────────────────────────────────────────────
# INTEGRATION TESTS
# ──────────────────────────────────────────────────────────────────────────────

class TestIntegration(unittest.TestCase):
    """Integration tests — end-to-end workflows."""

    def test_full_discovery_pipeline(self):
        """
        Integration: Load data → Discover equation → Evaluate → Save to library
        This is the core EquationForge workflow.
        """
        # Step 1: Generate data
        data = make_linear_data(50, slope=3.0, intercept=-1.0, noise=0.05)
        dataset = load_inline(data)

        # Step 2: Discover equation
        X, y = dataset.get_X_y(['x'], 'y')
        equations = auto_fit(X, y, ['x'], 'y', data_source='test')

        self.assertGreater(len(equations), 0)
        best = equations[0]
        self.assertGreater(best.metrics.r2, 0.99)

        # Step 3: Evaluate on new data
        new_row = {'x': 10.0}
        prediction = best.evaluate(new_row)
        expected_approx = 3.0 * 10.0 - 1.0
        self.assertAlmostEqual(prediction, expected_approx, delta=0.5)

        # Step 4: Save to library
        lib_path = temp_library()
        try:
            eq_id = lib_add(best, lib_path)
            retrieved = lib_get(eq_id, lib_path)
            self.assertIsNotNone(retrieved)
            self.assertAlmostEqual(retrieved.metrics.r2, best.metrics.r2, places=3)
        finally:
            if os.path.exists(lib_path):
                os.unlink(lib_path)

    def test_csv_to_equation_pipeline(self):
        """
        Integration: Write CSV → Load → Fit → Visualize
        """
        # Write CSV
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv',
                                          delete=False, encoding='utf-8') as f:
            f.write("volume,price_change\n")
            for i in range(30):
                f.write(f"{i * 100},{i * 0.5 + random.gauss(0, 0.1)}\n")
            csv_path = f.name

        try:
            # Load
            dataset = load_csv(csv_path)
            self.assertEqual(dataset.row_count, 30)

            # Fit
            X, y = dataset.get_X_y(['volume'], 'price_change')
            eq = fit_linear(X, y, ['volume'], 'price_change')
            self.assertGreater(eq.metrics.r2, 0.90)

            # Visualize
            predictions = eq.evaluate_batch(dataset.rows)
            actual = dataset.get_column('price_change')
            plot = plot_residuals(actual, predictions)
            self.assertIsInstance(plot, str)

        finally:
            os.unlink(csv_path)

    def test_finai_template_optimization(self):
        """
        Integration: Load FINAI template → Optimize weights → Evaluate
        Tests the Hunter Protocol coefficient optimization workflow.
        """
        # Generate synthetic signal data
        n = 50
        random.seed(42)
        features = {
            'source_credibility': [random.uniform(0, 1) for _ in range(n)],
            'rarity': [random.uniform(0, 1) for _ in range(n)],
            'urgency': [random.uniform(0, 1) for _ in range(n)],
            'cross_validation': [random.uniform(0, 1) for _ in range(n)],
            'impact_estimate': [random.uniform(0, 1) for _ in range(n)],
            'time_decay': [random.uniform(0, 1) for _ in range(n)],
        }
        # True score favors source_credibility and cross_validation
        y = [
            0.4 * features['source_credibility'][i]
            + 0.1 * features['rarity'][i]
            + 0.1 * features['urgency'][i]
            + 0.3 * features['cross_validation'][i]
            + 0.05 * features['impact_estimate'][i]
            + 0.05 * features['time_decay'][i]
            for i in range(n)
        ]

        eq = hunter_protocol_template()
        data = [
            {**{k: features[k][i] for k in features}, 'hunter_score': y[i]}
            for i in range(n)
        ]
        dataset = load_inline(data)

        # Optimize
        param_ranges = {k: (0.0, 1.0, 5) for k in eq.coefficients}
        optimized = grid_search(eq, dataset, param_ranges, target='hunter_score')

        self.assertGreater(optimized.metrics.r2, 0.50)

    def test_equation_composition_pipeline(self):
        """
        Integration: Create two equations → Compose → Evaluate composite
        """
        eq1 = Equation(
            name="Signal A", expression="x * 0.5",
            equation_type="linear", features=["x"], target="score"
        )
        eq2 = Equation(
            name="Signal B", expression="x * 0.3 + y * 0.2",
            equation_type="linear", features=["x", "y"], target="score"
        )

        composite = compose_weighted_sum([eq1, eq2], weights=[0.6, 0.4])
        self.assertIsNotNone(composite)

        # Evaluate composite
        result = evaluate_composite(composite, {'x': 2.0, 'y': 3.0})
        self.assertFalse(math.isnan(result))

    def test_library_persistence_and_search(self):
        """
        Integration: Add multiple equations → Search → Filter → Export
        """
        lib_path = temp_library()
        try:
            # Add equations with various types and tags
            for i, template in enumerate(get_all_templates()):
                lib_add(template, lib_path)

            # List all
            all_eqs = lib_list(library_path=lib_path)
            self.assertEqual(len(all_eqs), 8)

            # Filter by FINAI tag
            finai_eqs = lib_list(tag='finai', library_path=lib_path)
            self.assertEqual(len(finai_eqs), 8)  # All templates are FINAI

            # Search
            kyle_results = lib_search("kyle", lib_path)
            self.assertGreater(len(kyle_results), 0)

            # Stats
            stats = get_stats(lib_path)
            self.assertEqual(stats['total_equations'], 8)
            self.assertIn('finai', stats['tag_counts'])

            # Export
            with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as ef:
                export_path = ef.name
            try:
                from core.library import export_to_file
                count = export_to_file(export_path, library_path=lib_path)
                self.assertEqual(count, 8)
                self.assertTrue(os.path.exists(export_path))
            finally:
                if os.path.exists(export_path):
                    os.unlink(export_path)

        finally:
            if os.path.exists(lib_path):
                os.unlink(lib_path)

    def test_multi_feature_discovery_and_ranking(self):
        """
        Integration: Multi-feature data → Discover → Compare → Rank
        """
        data = make_multi_feature_data(60)
        dataset = load_inline(data)
        X, y = dataset.get_X_y(['x1', 'x2', 'x3'], 'y')

        # Discover multi-feature equation
        eq_multi = fit_linear(X, y, ['x1', 'x2', 'x3'], 'y')
        self.assertGreater(eq_multi.metrics.r2, 0.90)

        # Also discover single-feature equations
        equations = []
        for feat in ['x1', 'x2', 'x3']:
            X_single, y_single = dataset.get_X_y([feat], 'y')
            eq = fit_linear(X_single, y_single, [feat], 'y')
            equations.append(eq)
        equations.append(eq_multi)

        # Multi-feature should rank best
        equations.sort(key=lambda e: e.metrics.r2, reverse=True)
        self.assertEqual(equations[0].name, eq_multi.name)

        # Comparison table should work
        table = comparison_table(equations)
        self.assertIsInstance(table, str)
        self.assertIn(eq_multi.name[:20], table)

    def test_json_data_loading(self):
        """
        Integration: JSON data → Load → Fit
        """
        data = make_linear_data(20)
        import json
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json',
                                          delete=False, encoding='utf-8') as f:
            json.dump(data, f)
            json_path = f.name

        try:
            dataset = load_json(json_path)
            self.assertEqual(dataset.row_count, 20)
            X, y = dataset.get_X_y(['x'], 'y')
            eq = fit_linear(X, y, ['x'], 'y')
            self.assertGreater(eq.metrics.r2, 0.99)
        finally:
            os.unlink(json_path)

    def test_equation_save_and_load_from_file(self):
        """
        Integration: Fit equation → Save to file → Load from file → Evaluate
        """
        data = make_linear_data(30)
        dataset = load_inline(data)
        X, y = dataset.get_X_y(['x'], 'y')
        eq = fit_linear(X, y, ['x'], 'y')

        with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
            eq_path = f.name

        try:
            eq.save(eq_path)
            loaded_eq = Equation.from_file(eq_path)
            self.assertEqual(loaded_eq.name, eq.name)
            val1 = eq.evaluate({'x': 5.0})
            val2 = loaded_eq.evaluate({'x': 5.0})
            self.assertAlmostEqual(val1, val2, places=5)
        finally:
            if os.path.exists(eq_path):
                os.unlink(eq_path)

    def test_symbolic_regression_integration(self):
        """
        Integration: Symbolic regression finds a reasonable expression
        """
        # Quadratic data - should find polynomial-like expression
        data = make_poly_data(30)
        dataset = load_inline(data)
        X, y = dataset.get_X_y(['x'], 'y')

        results = fit_symbolic(X, y, ['x'], 'y', generations=20, population=30)
        # Should return at least one result
        self.assertGreater(len(results), 0)
        # Best result should have positive R²
        best_r2 = results[0].metrics.r2
        self.assertGreater(best_r2, 0.0)

    def test_cross_validation(self):
        """
        Integration: Fit equation → Cross-validate → Verify scores
        """
        data = make_linear_data(100)
        dataset = load_inline(data)
        X, y = dataset.get_X_y(['x'], 'y')
        eq = fit_linear(X, y, ['x'], 'y')

        from core.scorer import cross_validate
        cv = cross_validate(eq, dataset, k=5)
        self.assertIn('cv_r2_mean', cv)
        self.assertGreater(cv['cv_r2_mean'], 0.90)


# ──────────────────────────────────────────────────────────────────────────────
# Test Runner
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("\n" + "=" * 70)
    print("  EquationForge - Bug Hunt Protocol Test Suite")
    print("  Builder: ATLAS | Team Brain | Logan Smith / Metaphy LLC")
    print("=" * 70 + "\n")

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    test_classes = [
        TestDataLoader,
        TestEquation,
        TestScorer,
        TestFitting,
        TestOptimizer,
        TestComposer,
        TestLibrary,
        TestVisualizer,
        TestExplainer,
        TestFINAITemplates,
        TestIntegration,
    ]

    for cls in test_classes:
        tests = loader.loadTestsFromTestCase(cls)
        suite.addTests(tests)

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    total = result.testsRun
    failures = len(result.failures) + len(result.errors)
    passed = total - failures

    print("\n" + "=" * 70)
    pct = 100 * passed // total if total > 0 else 0
    print("  RESULTS: %d/%d tests passed  (%d%%)" % (passed, total, pct))

    if failures == 0:
        print("  STATUS: ALL TESTS PASS - Quality Gate 1 (TEST) PASSED")
    else:
        print("  STATUS: %d FAILURES - Quality Gate 1 FAILED" % failures)
        for fail in result.failures + result.errors:
            print("\n  FAIL: %s" % str(fail[0]))
            print("  %s" % fail[1][:200])

    print("=" * 70)
    sys.exit(0 if failures == 0 else 1)
