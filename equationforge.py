#!/usr/bin/env python3
"""
╔═══════════════════════════════════════════════════════════════════╗
║                    EquationForge v1.0.0                           ║
║     Mathematical Pattern Discovery for Data-Driven Analysis       ║
╠═══════════════════════════════════════════════════════════════════╣
║  "A massive data-set equation is like a magnet to find your       ║
║   needle in a haystack." — Logan Smith, Metaphy LLC               ║
╠═══════════════════════════════════════════════════════════════════╣
║  Builder: ATLAS | Team Brain                                       ║
║  Owner: Logan Smith / Metaphy LLC                                  ║
║  For the Maximum Benefit of Life.                                  ║
╚═══════════════════════════════════════════════════════════════════╝

Commands:
    discover    - Find equations that describe your data
    test        - Test an equation against new data
    rank        - Compare multiple equations on the same dataset
    optimize    - Find optimal coefficients for an equation template
    compose     - Combine equations into a composite score
    visualize   - Plot equation fit and residuals
    explain     - Get plain-English explanation of an equation
    library     - Manage your equation library
    templates   - List available FINAI pre-built templates

Usage:
    python equationforge.py discover --data trades.csv --target price_change
    python equationforge.py test --equation "x / y" --data data.csv --features x y --target z
    python equationforge.py explain --name kyle_lambda
    python equationforge.py library --list
    python equationforge.py templates --list
"""

import argparse
import json
import os
import sys

# Add parent dir to path so core imports work
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.data_loader import load_csv, load_json, load_inline, validate, filter_nan_rows
from core.equation import Equation, parse_expression, validate_expression
from core.fitting import fit_linear, fit_polynomial, fit_weighted_sum, fit_symbolic, auto_fit
from core.optimizer import optimize, grid_search, gradient_descent
from core.scorer import score_all, feature_correlations, cross_validate
from core.composer import compose_weighted_sum, compose_product, compose_max
from core.library import (add as lib_add, get as lib_get, list_all as lib_list,
                           delete as lib_delete, search as lib_search,
                           export_to_file as lib_export, get_stats as lib_stats)
from core.visualizer import (plot_fit, plot_residuals, plot_feature_importance,
                              metrics_table, comparison_table, generate_html_report)
from core.explainer import explain, explain_expression, explain_coefficients
from templates.finai_templates import get_all_templates, get_template_by_name

VERSION = "1.0.0"
BANNER = """
╔═══════════════════════════════════════════════════════════════════╗
║                    EquationForge v1.0.0                            ║
║     Mathematical Pattern Discovery for Data-Driven Analysis        ║
╚═══════════════════════════════════════════════════════════════════╝"""


# ──────────────────────────────────────────────────────────────────────────────
# Command Handlers
# ──────────────────────────────────────────────────────────────────────────────

def cmd_discover(args):
    """
    Discover equations from data.
    Automatically selects best fitting method (linear → polynomial → symbolic).
    """
    print(BANNER)
    print(f"\n🔬 DISCOVER MODE")
    print(f"   Data: {args.data}")
    print(f"   Target: {args.target}")

    # Load data
    dataset = _load_data(args.data)

    # Print warnings
    for warning in validate(dataset):
        print(f"  ⚠  {warning}")

    # Parse feature list
    if args.features:
        features = [f.strip() for f in args.features.split(',')]
    else:
        features = [c for c in dataset.columns if c != args.target]

    print(f"   Features: {', '.join(features)}")
    print(f"   Rows: {dataset.row_count}")

    # Validate columns exist
    for feat in features + [args.target]:
        if feat not in dataset.columns:
            print(f"\n  ERROR: Column '{feat}' not found in dataset")
            print(f"  Available columns: {', '.join(dataset.columns)}")
            sys.exit(1)

    # Filter NaN rows
    dataset = filter_nan_rows(dataset, features + [args.target])
    if dataset.row_count == 0:
        print("\n  ERROR: No valid rows after filtering NaN values")
        sys.exit(1)

    # Build feature matrix
    X, y = dataset.get_X_y(features, args.target)

    if not X or not y:
        print("\n  ERROR: No valid data for fitting")
        sys.exit(1)

    print(f"\n  🧮 Fitting equations...")

    # Show feature correlations first
    corr = feature_correlations(dataset, args.target)
    if corr:
        print("\n  Feature correlations with target:")
        for feat, c in list(corr.items())[:5]:
            bar_len = int(abs(c) * 20)
            bar = '█' * bar_len
            print(f"    {feat:20s}: {c:+.4f}  {bar}")

    # Auto-fit
    method = args.method or 'auto'
    try_sym = method == 'symbolic' or (method == 'all')

    equations = auto_fit(
        X, y, features, args.target,
        data_source=args.data,
        r2_threshold=0.70,
        max_poly_degree=3,
        try_symbolic=try_sym,
    )

    if not equations:
        print("\n  ERROR: Could not fit any equation to this data")
        sys.exit(1)

    # Show results
    print(f"\n  Found {len(equations)} equation(s):\n")
    print(comparison_table(equations))

    # Show best equation details
    best = equations[0]
    print(f"\n{metrics_table(best)}")
    print(f"\n  Best expression:\n  {best.expression}")

    # Save to library?
    if args.save or args.save_all:
        save_list = equations if args.save_all else [best]
        for eq in save_list:
            eq_id = lib_add(eq, args.library)
            print(f"\n  ✅ Saved to library: {eq.name} (id={eq_id})")

    # Save to file?
    if args.output:
        best.save(args.output)
        print(f"  ✅ Equation saved to: {args.output}")

    return best


def cmd_test(args):
    """
    Test an equation against data and report fitness metrics.
    """
    print(BANNER)
    print(f"\n🧪 TEST MODE")

    # Load equation
    eq = _load_equation(args)
    if not eq:
        print(f"\n  ERROR: Could not load equation")
        sys.exit(1)

    print(f"   Equation: {eq.name}")
    print(f"   Expression: {eq.expression}")

    # Load data
    dataset = _load_data(args.data)
    target = args.target or eq.target

    if target not in dataset.columns:
        print(f"\n  ERROR: Target column '{target}' not found")
        print(f"  Available: {', '.join(dataset.columns)}")
        sys.exit(1)

    # Clean data
    dataset = filter_nan_rows(dataset, eq.features + [target] if eq.features else [target])
    actual = dataset.get_column(target)
    predictions = eq.evaluate_batch(dataset.rows)

    # Metrics
    metrics = score_all(actual, predictions, n_features=len(eq.features))
    eq.metrics.r2 = metrics['r2']
    eq.metrics.adj_r2 = metrics['adj_r2']
    eq.metrics.mae = metrics['mae']
    eq.metrics.mse = metrics['mse']
    eq.metrics.rmse = metrics['rmse']
    eq.metrics.n_samples = metrics['n_samples']

    print(f"\n{metrics_table(eq)}")

    # ASCII plots
    print(f"\n{plot_residuals(actual, predictions, 'Residual Distribution')}")

    # HTML report?
    if args.output:
        out_path = args.output if args.output.endswith('.html') else args.output + '.html'
        generate_html_report(eq, actual, predictions, out_path)
        print(f"\n  ✅ HTML report saved: {out_path}")

    # Cross-validation
    if not args.no_cv:
        cv = cross_validate(eq, dataset, k=min(5, dataset.row_count // 2))
        if cv.get('cv_r2_mean') == cv.get('cv_r2_mean'):  # not NaN
            print(f"\n  Cross-validation (k=5): R²={cv['cv_r2_mean']:.4f} ± {cv['cv_r2_std']:.4f}")

    return eq


def cmd_rank(args):
    """
    Compare multiple equations on the same dataset.
    """
    print(BANNER)
    print(f"\n🏆 RANK MODE")

    # Load dataset
    dataset = _load_data(args.data)
    target = args.target

    if not target:
        print("  ERROR: --target is required for rank command")
        sys.exit(1)

    if target not in dataset.columns:
        print(f"  ERROR: Target '{target}' not found. Available: {', '.join(dataset.columns)}")
        sys.exit(1)

    actual = dataset.get_column(target)
    equations = []

    # Load from library
    if args.library_tag:
        lib_equations = lib_list(tag=args.library_tag)
        equations.extend(lib_equations)
        print(f"  Loaded {len(lib_equations)} equations from library (tag='{args.library_tag}')")

    # Load from files
    if args.equations:
        for eq_file in args.equations:
            if os.path.exists(eq_file):
                eq = Equation.from_file(eq_file)
                equations.append(eq)
                print(f"  Loaded: {eq.name} from {eq_file}")

    # Include FINAI templates?
    if args.templates:
        templates = get_all_templates()
        equations.extend(templates)
        print(f"  Added {len(templates)} FINAI templates")

    if not equations:
        print("  ERROR: No equations to rank. Use --library-tag, --equations, or --templates")
        sys.exit(1)

    # Score each equation
    print(f"\n  Scoring {len(equations)} equations on {dataset.row_count} rows...")
    scored_equations = []

    for eq in equations:
        dataset_clean = filter_nan_rows(dataset, [target])
        actual_clean = dataset_clean.get_column(target)
        predictions = eq.evaluate_batch(dataset_clean.rows)

        metrics = score_all(actual_clean, predictions, n_features=len(eq.features))
        eq.metrics.r2 = metrics['r2']
        eq.metrics.adj_r2 = metrics['adj_r2']
        eq.metrics.mae = metrics['mae']
        eq.metrics.mse = metrics['mse']
        eq.metrics.rmse = metrics['rmse']
        eq.metrics.n_samples = metrics['n_samples']
        scored_equations.append(eq)

    print(f"\n{comparison_table(scored_equations)}")

    # Feature importance for top equation
    if scored_equations:
        best = sorted(scored_equations,
                      key=lambda e: e.metrics.r2 if e.metrics.r2 == e.metrics.r2 else -1,
                      reverse=True)[0]
        corr = feature_correlations(dataset, target)
        if corr:
            print(f"\n{plot_feature_importance(corr)}")

    return scored_equations


def cmd_optimize(args):
    """
    Find optimal coefficients for an equation template.
    """
    print(BANNER)
    print(f"\n⚙️  OPTIMIZE MODE")

    # Load equation
    eq = _load_equation(args)
    if not eq:
        print(f"  ERROR: Could not load equation")
        sys.exit(1)

    print(f"   Equation: {eq.name}")
    print(f"   Expression: {eq.expression}")
    print(f"   Coefficients to optimize: {list(eq.coefficients.keys())}")

    # Load data
    dataset = _load_data(args.data)
    target = args.target or eq.target

    if target not in dataset.columns:
        print(f"  ERROR: Target '{target}' not in dataset")
        sys.exit(1)

    print(f"   Method: {args.method or 'auto'}")
    print(f"   Training rows: {dataset.row_count}")
    print(f"\n  Optimizing...")

    # Parse parameter ranges if provided
    param_ranges = None
    if args.ranges:
        param_ranges = {}
        for spec in args.ranges.split(';'):
            parts = spec.strip().split(',')
            if len(parts) == 4:
                name, lo, hi, steps = parts
                param_ranges[name.strip()] = (float(lo), float(hi), int(steps))

    optimized = optimize(
        eq, dataset,
        method=args.method or 'auto',
        param_ranges=param_ranges,
        target=target,
    )

    print(f"\n  Original:  {eq.metrics.summary() if eq.metrics.r2 > 0 else 'N/A'}")
    print(f"  Optimized: {optimized.metrics.summary()}")
    print(f"\n  Optimized coefficients:")
    for k, v in optimized.coefficients.items():
        original_v = eq.coefficients.get(k, 0.0)
        change = v - original_v
        arrow = "↑" if change > 0 else "↓" if change < 0 else "→"
        print(f"    {k:20s} = {v:+.4f}  (was {original_v:+.4f}, {arrow} {abs(change):.4f})")

    print(f"\n{metrics_table(optimized)}")

    # Save optimized equation
    if args.output:
        optimized.save(args.output)
        print(f"\n  ✅ Optimized equation saved: {args.output}")

    if args.save:
        eq_id = lib_add(optimized, args.library)
        print(f"  ✅ Saved to library: {optimized.name} (id={eq_id})")

    return optimized


def cmd_compose(args):
    """
    Combine multiple equations into a composite score.
    """
    print(BANNER)
    print(f"\n🔗 COMPOSE MODE")

    equations = []

    # Load from files
    if args.equations:
        for eq_file in args.equations:
            if os.path.exists(eq_file):
                eq = Equation.from_file(eq_file)
                equations.append(eq)
                print(f"  Loaded: {eq.name}")

    # Load from library IDs
    if args.ids:
        for eq_id in args.ids:
            eq = lib_get(eq_id)
            if eq:
                equations.append(eq)
                print(f"  Loaded from library: {eq.name} (id={eq_id})")

    if not equations:
        print("  ERROR: No equations to compose. Use --equations or --ids")
        sys.exit(1)

    # Parse weights
    weights = None
    if args.weights:
        try:
            weights = [float(w) for w in args.weights.split(',')]
        except ValueError:
            print("  ERROR: Weights must be comma-separated floats, e.g. --weights 0.4,0.35,0.25")
            sys.exit(1)

    method = args.method or 'weighted_sum'

    if method == 'weighted_sum':
        composite = compose_weighted_sum(equations, weights=weights,
                                          name=args.name,
                                          target=args.target or 'composite_score')
    elif method == 'product':
        composite = compose_product(equations, name=args.name, target=args.target or 'product')
    elif method == 'max':
        composite = compose_max(equations, name=args.name, target=args.target or 'max_score')
    else:
        print(f"  ERROR: Unknown method '{method}'. Use: weighted_sum, product, max")
        sys.exit(1)

    print(f"\n  ✅ Composite created: {composite.name}")
    print(f"  Expression: {composite.expression}")
    print(f"  Constituents: {len(equations)} equations")
    print(f"  Method: {method}")

    if args.output:
        composite.save(args.output)
        print(f"\n  ✅ Composite saved: {args.output}")

    if args.save:
        eq_id = lib_add(composite)
        print(f"  ✅ Saved to library (id={eq_id})")

    return composite


def cmd_visualize(args):
    """
    Generate ASCII and/or HTML visualizations for an equation.
    """
    print(BANNER)
    print(f"\n📊 VISUALIZE MODE")

    # Load equation
    eq = _load_equation(args)
    if not eq:
        print(f"  ERROR: Could not load equation")
        sys.exit(1)

    # Load data
    dataset = _load_data(args.data)
    target = args.target or eq.target

    if target not in dataset.columns:
        print(f"  ERROR: Target '{target}' not found")
        sys.exit(1)

    dataset = filter_nan_rows(dataset, [target])
    actual = dataset.get_column(target)
    predictions = eq.evaluate_batch(dataset.rows)

    # ASCII fit plot
    print(f"\n{plot_fit(actual, predictions, title=eq.name)}")
    print(f"\n{plot_residuals(actual, predictions)}")

    # Feature correlations
    corr = feature_correlations(dataset, target)
    if corr:
        print(f"\n{plot_feature_importance(corr)}")

    # Metrics
    metrics = score_all(actual, predictions, n_features=len(eq.features))
    eq.metrics.r2 = metrics['r2']
    eq.metrics.adj_r2 = metrics['adj_r2']
    eq.metrics.mae = metrics['mae']
    eq.metrics.mse = metrics['mse']
    eq.metrics.rmse = metrics['rmse']
    eq.metrics.n_samples = metrics['n_samples']
    print(f"\n{metrics_table(eq)}")

    # HTML output
    if args.output:
        out_path = args.output if args.output.endswith('.html') else args.output + '.html'
        generate_html_report(eq, actual, predictions, out_path)
        print(f"\n  ✅ HTML report saved: {out_path}")


def cmd_explain(args):
    """
    Get a plain-English explanation of an equation.
    """
    print(BANNER)
    print(f"\n💡 EXPLAIN MODE\n")

    # Named FINAI template?
    if args.name:
        template = get_template_by_name(args.name)
        if template:
            print(explain(template, verbose=True))
            print(f"\n{explain_coefficients(template)}")
            return

    # Expression directly
    if args.expression:
        features = args.features.split(',') if args.features else []
        print(explain_expression(args.expression, features, args.target or 'y'))
        return

    # From file
    if args.equation_file:
        eq = Equation.from_file(args.equation_file)
        print(explain(eq, verbose=True))
        print(f"\n{explain_coefficients(eq)}")
        return

    # From library
    if args.id:
        eq = lib_get(args.id)
        if eq:
            print(explain(eq, verbose=True))
            print(f"\n{explain_coefficients(eq)}")
        else:
            print(f"  ERROR: No equation with id='{args.id}' in library")
        return

    print("  ERROR: Provide --name, --expression, --equation-file, or --id")
    sys.exit(1)


def cmd_library(args):
    """
    Manage the equation library.
    """
    print(BANNER)
    print(f"\n📚 LIBRARY MODE\n")

    if args.list:
        equations = lib_list(tag=args.tag, min_r2=args.min_r2, library_path=args.library_path)
        if not equations:
            print("  Library is empty. Use 'discover --save' to add equations.")
        else:
            print(f"  Library contains {len(equations)} equation(s):\n")
            print(comparison_table(equations))

    elif args.stats:
        stats = lib_stats(args.library_path)
        print(f"  Library Statistics:")
        print(f"  {'─' * 40}")
        print(f"  Total equations: {stats['total_equations']}")
        print(f"  Average R²:      {stats['avg_r2']:.4f}")
        print(f"  Best R²:         {stats['best_r2']:.4f}")
        print(f"  Library path:    {stats['library_path']}")
        print(f"\n  By type:")
        for t, count in stats['type_breakdown'].items():
            print(f"    {t:25s}: {count}")
        print(f"\n  Top tags:")
        for tag, count in list(stats['tag_counts'].items())[:10]:
            print(f"    {tag:25s}: {count}")

    elif args.get:
        eq = lib_get(args.get, args.library_path)
        if eq:
            print(explain(eq, verbose=True))
            print(f"\n{metrics_table(eq)}")
            print(f"\n  Expression: {eq.expression}")
        else:
            print(f"  Not found: id='{args.get}'")

    elif args.delete:
        deleted = lib_delete(args.delete, args.library_path)
        if deleted:
            print(f"  ✅ Deleted equation id='{args.delete}'")
        else:
            print(f"  Not found: id='{args.delete}'")

    elif args.search:
        results = lib_search(args.search, args.library_path)
        print(f"  Search results for '{args.search}': {len(results)} found\n")
        if results:
            print(comparison_table(results))

    elif args.export:
        count = lib_export(args.export, tag=args.tag, library_path=args.library_path)
        print(f"  ✅ Exported {count} equations to: {args.export}")

    elif args.seed:
        # Seed library with FINAI templates
        templates = get_all_templates()
        added = 0
        for t in templates:
            eq_id = lib_add(t, args.library_path)
            print(f"  Added: {t.name} (id={eq_id})")
            added += 1
        print(f"\n  ✅ Seeded library with {added} FINAI templates")

    else:
        print("  Use: --list, --stats, --get ID, --delete ID, --search QUERY, --export FILE, --seed")


def cmd_templates(args):
    """
    List and use FINAI pre-built templates.
    """
    print(BANNER)
    print(f"\n⚗️  FINAI TEMPLATES\n")

    templates = get_all_templates()
    print(f"  Available FINAI detection equations ({len(templates)} total):\n")

    for i, t in enumerate(templates):
        print(f"  {i+1:2d}. {t.name}")
        print(f"      Type: {t.equation_type}")
        print(f"      Tags: {', '.join(t.tags[:4])}")
        print(f"      Expression: {t.expression}")
        print()

    if args.export:
        for t in templates:
            lib_add(t)
        print(f"  ✅ All {len(templates)} templates added to library")

    if args.name:
        t = get_template_by_name(args.name)
        if t:
            print(f"\n  Full details: {t.name}")
            print(f"  {'-' * 60}")
            print(explain(t, verbose=True))
        else:
            print(f"  Template not found: '{args.name}'")


# ──────────────────────────────────────────────────────────────────────────────
# Helper functions
# ──────────────────────────────────────────────────────────────────────────────

def _load_data(filepath: str):
    """Load data from CSV or JSON file."""
    if not os.path.exists(filepath):
        print(f"  ERROR: File not found: {filepath}")
        sys.exit(1)

    if filepath.endswith('.json'):
        return load_json(filepath)
    else:
        return load_csv(filepath)


def _load_equation(args):
    """Load equation from various sources."""
    # From expression argument
    if hasattr(args, 'expression') and args.expression:
        features = []
        if hasattr(args, 'features') and args.features:
            features = [f.strip() for f in args.features.split(',')]
        return parse_expression(args.expression, features,
                                 target=args.target if hasattr(args, 'target') and args.target else 'y')

    # From file
    if hasattr(args, 'equation_file') and args.equation_file:
        if os.path.exists(args.equation_file):
            return Equation.from_file(args.equation_file)

    # From library ID
    if hasattr(args, 'id') and args.id:
        return lib_get(args.id)

    # From template name
    if hasattr(args, 'template') and args.template:
        return get_template_by_name(args.template)

    return None


# ──────────────────────────────────────────────────────────────────────────────
# Argument Parser
# ──────────────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='equationforge',
        description='Mathematical equation discovery and management tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument('--version', action='version', version=f'EquationForge {VERSION}')

    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # ── discover ──
    p_discover = subparsers.add_parser('discover', help='Find equations that fit your data')
    p_discover.add_argument('--data', required=True, help='Input data file (CSV or JSON)')
    p_discover.add_argument('--target', required=True, help='Target column name')
    p_discover.add_argument('--features', help='Comma-separated feature columns (default: all non-target)')
    p_discover.add_argument('--method', choices=['linear', 'polynomial', 'symbolic', 'all', 'auto'],
                             default='auto', help='Fitting method (default: auto)')
    p_discover.add_argument('--save', action='store_true', help='Save best equation to library')
    p_discover.add_argument('--save-all', action='store_true', help='Save all discovered equations')
    p_discover.add_argument('--output', help='Save best equation to JSON file')
    p_discover.add_argument('--library', help='Library file path (default: ~/.equationforge/library.json)')

    # ── test ──
    p_test = subparsers.add_parser('test', help='Test an equation against data')
    p_test.add_argument('--data', required=True, help='Data file to test against')
    p_test.add_argument('--expression', help='Equation expression string')
    p_test.add_argument('--equation-file', help='Path to equation JSON file')
    p_test.add_argument('--id', help='Library equation ID')
    p_test.add_argument('--template', help='FINAI template name')
    p_test.add_argument('--target', help='Target column name')
    p_test.add_argument('--features', help='Comma-separated feature columns')
    p_test.add_argument('--output', help='Save HTML report to file')
    p_test.add_argument('--no-cv', action='store_true', help='Skip cross-validation')

    # ── rank ──
    p_rank = subparsers.add_parser('rank', help='Compare multiple equations')
    p_rank.add_argument('--data', required=True, help='Data file')
    p_rank.add_argument('--target', required=True, help='Target column name')
    p_rank.add_argument('--equations', nargs='+', help='Equation JSON files to compare')
    p_rank.add_argument('--library-tag', help='Rank all library equations with this tag')
    p_rank.add_argument('--templates', action='store_true', help='Include all FINAI templates')

    # ── optimize ──
    p_optimize = subparsers.add_parser('optimize', help='Find optimal coefficients')
    p_optimize.add_argument('--data', required=True, help='Training data file')
    p_optimize.add_argument('--expression', help='Equation template expression')
    p_optimize.add_argument('--equation-file', help='Equation JSON file')
    p_optimize.add_argument('--id', help='Library equation ID')
    p_optimize.add_argument('--template', help='FINAI template name')
    p_optimize.add_argument('--target', help='Target column name')
    p_optimize.add_argument('--method', choices=['grid', 'gradient', 'auto'],
                             default='auto', help='Optimization method')
    p_optimize.add_argument('--ranges', help='Parameter ranges: "w1,-1,1,20;w2,0,1,10"')
    p_optimize.add_argument('--output', help='Save optimized equation to file')
    p_optimize.add_argument('--save', action='store_true', help='Save to library')
    p_optimize.add_argument('--library', help='Library path')

    # ── compose ──
    p_compose = subparsers.add_parser('compose', help='Combine equations into composite score')
    p_compose.add_argument('--equations', nargs='+', help='Equation JSON files')
    p_compose.add_argument('--ids', nargs='+', help='Library equation IDs')
    p_compose.add_argument('--method', choices=['weighted_sum', 'product', 'max'],
                            default='weighted_sum', help='Composition method')
    p_compose.add_argument('--weights', help='Comma-separated weights (e.g. 0.4,0.35,0.25)')
    p_compose.add_argument('--name', help='Name for the composite equation')
    p_compose.add_argument('--target', help='Target variable name')
    p_compose.add_argument('--output', help='Save composite to JSON file')
    p_compose.add_argument('--save', action='store_true', help='Save to library')

    # ── visualize ──
    p_viz = subparsers.add_parser('visualize', help='Plot equation fit and residuals')
    p_viz.add_argument('--data', required=True, help='Data file')
    p_viz.add_argument('--expression', help='Equation expression string')
    p_viz.add_argument('--equation-file', help='Equation JSON file')
    p_viz.add_argument('--id', help='Library equation ID')
    p_viz.add_argument('--template', help='FINAI template name')
    p_viz.add_argument('--target', help='Target column name')
    p_viz.add_argument('--output', help='Save HTML report to file')

    # ── explain ──
    p_explain = subparsers.add_parser('explain', help='Plain-English equation explanation')
    p_explain.add_argument('--name', help='Known equation name (e.g. kyle_lambda, vpin)')
    p_explain.add_argument('--expression', help='Expression string to explain')
    p_explain.add_argument('--equation-file', help='Equation JSON file')
    p_explain.add_argument('--id', help='Library equation ID')
    p_explain.add_argument('--features', help='Feature names (for expression explain)')
    p_explain.add_argument('--target', help='Target name')

    # ── library ──
    p_lib = subparsers.add_parser('library', help='Manage equation library')
    lib_group = p_lib.add_mutually_exclusive_group(required=True)
    lib_group.add_argument('--list', action='store_true', help='List all equations')
    lib_group.add_argument('--stats', action='store_true', help='Library statistics')
    lib_group.add_argument('--get', metavar='ID', help='Get equation by ID')
    lib_group.add_argument('--delete', metavar='ID', help='Delete equation by ID')
    lib_group.add_argument('--search', metavar='QUERY', help='Search equations')
    lib_group.add_argument('--export', metavar='FILE', help='Export library to JSON file')
    lib_group.add_argument('--seed', action='store_true', help='Seed with FINAI templates')
    p_lib.add_argument('--tag', help='Filter by tag (for --list and --export)')
    p_lib.add_argument('--min-r2', type=float, help='Minimum R² filter (for --list)')
    p_lib.add_argument('--library-path', help='Library file path')

    # ── templates ──
    p_tmpl = subparsers.add_parser('templates', help='List FINAI pre-built templates')
    p_tmpl.add_argument('--list', action='store_true', default=True, help='List all templates')
    p_tmpl.add_argument('--name', help='Show details for specific template')
    p_tmpl.add_argument('--export', action='store_true', help='Add all templates to library')

    return parser


# ──────────────────────────────────────────────────────────────────────────────
# Main Entry Point
# ──────────────────────────────────────────────────────────────────────────────

COMMAND_MAP = {
    'discover': cmd_discover,
    'test': cmd_test,
    'rank': cmd_rank,
    'optimize': cmd_optimize,
    'compose': cmd_compose,
    'visualize': cmd_visualize,
    'explain': cmd_explain,
    'library': cmd_library,
    'templates': cmd_templates,
}


def main():
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        print(BANNER)
        print("\n  EquationForge — The mathematical pattern finder for FINAI")
        print("  'A massive data-set equation is like a magnet in a haystack.' — Logan Smith")
        print("\n  Commands: discover | test | rank | optimize | compose | visualize | explain | library | templates")
        print("\n  Quick start:")
        print("    python equationforge.py discover --data trades.csv --target price_change")
        print("    python equationforge.py explain --name kyle_lambda")
        print("    python equationforge.py templates --list")
        print("    python equationforge.py library --seed   # Add all FINAI templates")
        print("\n  Run 'python equationforge.py COMMAND --help' for command details")
        return

    handler = COMMAND_MAP.get(args.command)
    if handler:
        try:
            handler(args)
        except KeyboardInterrupt:
            print("\n\n  Interrupted by user.")
            sys.exit(0)
        except Exception as e:
            print(f"\n  ERROR: {e}")
            if os.getenv('EF_DEBUG'):
                import traceback
                traceback.print_exc()
            sys.exit(1)
    else:
        print(f"  Unknown command: {args.command}")
        sys.exit(1)


if __name__ == '__main__':
    main()
