"""
EquationForge Core - Plain-English Equation Explainer
Generates human-readable explanations of mathematical equations.

Author: ATLAS | Team Brain | Logan Smith / Metaphy LLC
"""

import re
from typing import Dict, List, Optional

from .equation import Equation


# ──────────────────────────────────────────────────────────────────────────────
# Known equation patterns with explanations
# ──────────────────────────────────────────────────────────────────────────────

KNOWN_EQUATIONS = {
    "kyle": {
        "pattern": ["kyle", "lambda", "price_impact"],
        "name": "Kyle's Lambda (Price Impact Coefficient)",
        "explanation": (
            "Kyle's Lambda measures market impact: how much does the price move "
            "for each unit of order flow? It's the slope of ΔPrice regressed on ΔVolume.\n\n"
            "  • High λ = illiquid market = large price impact = easy to manipulate\n"
            "  • Low λ = liquid market = small price impact = harder to manipulate\n"
            "  • Named after Albert Kyle's 1985 'Continuous Auctions and Insider Trading' paper\n\n"
            "FINAI use: A sudden increase in Kyle's Lambda signals thinning liquidity — "
            "often a precursor to manipulation."
        ),
        "formula": "λ = Cov(ΔP, ΔV) / Var(ΔV)",
    },
    "vpin": {
        "pattern": ["vpin", "volume_synchronized", "informed_trading"],
        "name": "VPIN (Volume-Synchronized Probability of Informed Trading)",
        "explanation": (
            "VPIN measures the fraction of trading volume from informed traders "
            "(people who know something you don't). It samples by VOLUME not by time.\n\n"
            "  • High VPIN (>0.7) = heavy informed trading = insider activity or manipulation\n"
            "  • Low VPIN (<0.3) = mostly uninformed flow = normal retail activity\n"
            "  • Key insight: sample by information content, not by clock\n\n"
            "FINAI use: VPIN spike + unusual position building = probable insider trading pattern."
        ),
        "formula": "VPIN = Σ|V_B - V_S| / (n × V)",
    },
    "amihud": {
        "pattern": ["amihud", "illiquidity", "illiq"],
        "name": "Amihud Illiquidity Ratio",
        "explanation": (
            "Amihud's ratio measures how much price moves per dollar of trading volume. "
            "More price movement per dollar = less liquid = easier to manipulate.\n\n"
            "  • High illiquidity = small-cap stocks = manipulation targets\n"
            "  • Low illiquidity = large-cap liquid stocks = harder to move\n"
            "  • Simple and effective: |return| / dollar_volume\n\n"
            "FINAI use: Screen for illiquid stocks that fit the manipulation target profile."
        ),
        "formula": "ILLIQ = |R_t| / (P_t × V_t)",
    },
    "cancel_rate": {
        "pattern": ["cancel_rate", "cancel", "spoofing"],
        "name": "Cancel Rate (Spoofing Detection)",
        "explanation": (
            "Cancel rate = fraction of placed orders that are cancelled. "
            "Normal market making has ~50-70% cancel rate. Spoofing has 90%+.\n\n"
            "  • >90% cancel rate strongly correlated with spoofing\n"
            "  • Spoofing: place large visible orders to move price, cancel before execution\n"
            "  • High cancel rate + directional price movement = spoofing signature\n\n"
            "FINAI use: Flag order books where cancel_rate > 0.9 combined with price impact."
        ),
        "formula": "cancel_rate = cancelled_orders / total_orders",
    },
    "abnormal_return": {
        "pattern": ["abnormal_return", "abnormal return", "abnormal_ar"],
        "name": "Abnormal Return (Insider/Congressional Trading Detection)",
        "explanation": (
            "Abnormal return = actual return minus what the market predicted. "
            "Perfect timing of trades relative to public events suggests information advantage.\n\n"
            "  • AR > 0 in period before announcement = bought knowing news was coming\n"
            "  • AR < 0 before bad news = sold knowing bad news was coming\n"
            "  • Congressional traders: STOCK Act requires disclosure within 45 days\n\n"
            "FINAI use: Flag trades with high AR in 20-day window before disclosure date."
        ),
        "formula": "AR = R_actual - R_expected   (R_expected ≈ β × R_market)",
    },
    "hunter_score": {
        "pattern": ["hunter_score", "hunter_protocol", "w1", "w2", "source_credibility"],
        "name": "Hunter Protocol Scoring Function",
        "explanation": (
            "The Hunter Protocol equation is a weighted sum that scores signals by quality. "
            "Logan Smith's insight: 'Sample by information relevance, not by sequence.'\n\n"
            "  • w1 × source_credibility: Is this from a reliable source?\n"
            "  • w2 × rarity: How unusual is this signal?\n"
            "  • w3 × urgency: How time-sensitive?\n"
            "  • w4 × cross_validation: Confirmed by multiple sources?\n"
            "  • w5 × impact_estimate: How significant if true?\n"
            "  • w6 × time_decay: Is the signal still fresh?\n\n"
            "FINAI use: Score thousands of signals cheaply, only deep-analyze high scorers."
        ),
        "formula": "score = Σ(wᵢ × fᵢ) where weights sum to 1.0",
    },
}


def explain(equation: Equation, verbose: bool = True) -> str:
    """
    Generate a plain-English explanation of an equation.
    Checks against known FINAI patterns first, then generates a generic explanation.

    Args:
        equation: Equation to explain
        verbose: If True, include full context. If False, just the key insight.

    Returns:
        Multi-line explanation string
    """
    # Check for known pattern match
    combined = (equation.name + ' ' + equation.expression + ' ' +
                ' '.join(equation.tags) + ' ' + equation.notes).lower()

    for key, info in KNOWN_EQUATIONS.items():
        if any(p in combined for p in info['pattern']):
            return _format_known(info, equation, verbose)

    # Generic explanation based on equation type
    return _generic_explain(equation, verbose)


def explain_expression(expression: str, features: List[str] = None,
                        target: str = 'y') -> str:
    """
    Explain a raw expression string without a full Equation object.

    Args:
        expression: Mathematical expression
        features: Feature variable names
        target: Target variable name

    Returns:
        Plain-English explanation
    """
    from .equation import Equation as Eq, parse_expression
    eq = parse_expression(expression, features or [], target)
    return explain(eq)


def explain_coefficients(equation: Equation) -> str:
    """
    Explain what each coefficient means in context.

    Returns:
        Multi-line string with coefficient interpretations
    """
    if not equation.coefficients:
        return "No coefficients (pure expression)"

    lines = [f"  Coefficient Analysis: {equation.name}"]
    lines.append("  " + "─" * 50)

    for param, value in equation.coefficients.items():
        # Infer meaning from name
        interpretation = _interpret_coefficient(param, value, equation)
        lines.append(f"  {param:20s} = {value:+.4f}   {interpretation}")

    return '\n'.join(lines)


def _format_known(info: Dict, equation: Equation, verbose: bool) -> str:
    """Format explanation for a known equation."""
    lines = [
        f"  ╔══ {info['name']}",
        f"  ║  Formula: {info['formula']}",
        f"  ╟──────────────────────────────────────────────",
    ]

    if verbose:
        for line in info['explanation'].split('\n'):
            lines.append(f"  ║  {line}")

    lines.append(f"  ╚══════════════════════════════════════════════")

    # Add fit quality if available
    if equation.metrics.r2 > 0:
        lines.append(f"\n  Fit quality: R²={equation.metrics.r2:.4f}  {_r2_badge(equation.metrics.r2)}")
        lines.append(f"  ({_r2_meaning(equation.metrics.r2)})")

    return '\n'.join(lines)


def _generic_explain(equation: Equation, verbose: bool) -> str:
    """Generate explanation for unknown equation types."""
    eq_type = equation.equation_type

    type_descriptions = {
        'linear': (
            "This is a LINEAR equation — it models a straight-line relationship between "
            "the features and the target. Each feature contributes proportionally to the output."
        ),
        'polynomial': (
            "This is a POLYNOMIAL equation — it models curved relationships. "
            "Higher-degree terms capture non-linear patterns in the data."
        ),
        'weighted_sum': (
            "This is a WEIGHTED SUM equation — it combines multiple features with "
            "learned importance weights. Think of it as a scorecard where each "
            "feature contributes its weight × value to the total."
        ),
        'exponential': (
            "This is an EXPONENTIAL equation — the target grows (or decays) "
            "multiplicatively. Common in decay processes, growth curves, and "
            "time-sensitive signals."
        ),
        'symbolic': (
            "This is a SYMBOLICALLY DISCOVERED equation — found by genetic programming. "
            "The structure emerged from the data rather than being specified in advance."
        ),
        'custom': (
            "This is a CUSTOM equation — user-defined or parsed from an expression string."
        ),
        'composite_weighted_sum': (
            "This is a COMPOSITE equation — it combines multiple sub-equations "
            "with weights to produce a single unified score."
        ),
    }

    desc = type_descriptions.get(eq_type, f"This is a {eq_type} equation.")

    lines = [
        f"  ── Equation: {equation.name}",
        f"  Expression: {equation.expression}",
        f"  ──────────────────────────────────────",
        f"  {desc}",
    ]

    if verbose and equation.features:
        lines.append(f"\n  Features used: {', '.join(equation.features)}")
        lines.append(f"  Target variable: {equation.target}")

    if verbose and equation.coefficients:
        lines.append(f"\n  Key coefficients:")
        for k, v in list(equation.coefficients.items())[:5]:
            direction = "increases" if v > 0 else "decreases"
            lines.append(f"    {k} = {v:+.4f} → higher {k} {direction} {equation.target}")

    if equation.metrics.r2 > 0:
        lines.append(f"\n  Fit quality: R²={equation.metrics.r2:.4f}  {_r2_badge(equation.metrics.r2)}")
        lines.append(f"  {_r2_meaning(equation.metrics.r2)}")

    if equation.notes:
        lines.append(f"\n  Notes: {equation.notes}")

    return '\n'.join(lines)


def _interpret_coefficient(param: str, value: float, equation: Equation) -> str:
    """Give a one-line interpretation of a coefficient."""
    if param == 'intercept':
        return f"baseline value when all features = 0"

    direction = "↑ increases" if value > 0 else "↓ decreases"
    magnitude = (
        "strongly" if abs(value) > 1.0 else
        "moderately" if abs(value) > 0.1 else
        "slightly"
    )

    # Pattern matching for FINAI coefficients
    finai_patterns = {
        'w1': 'source credibility weight',
        'w2': 'rarity/novelty weight',
        'w3': 'urgency weight',
        'w4': 'cross-validation weight',
        'w5': 'impact estimate weight',
        'w6': 'time decay weight',
        'lambda': 'price impact (Kyle\'s Lambda)',
        'vpin': 'informed trading probability',
        'cancel_rate': 'cancellation ratio weight',
    }

    context = finai_patterns.get(param.lower(), f"{equation.target}")
    return f"{direction} {context} {magnitude}"


def _r2_badge(r2: float) -> str:
    """Return emoji badge for R² value."""
    if r2 >= 0.95:
        return "🟢 EXCELLENT"
    elif r2 >= 0.80:
        return "🟢 GOOD"
    elif r2 >= 0.60:
        return "🟡 MODERATE"
    elif r2 >= 0.40:
        return "🟡 WEAK"
    return "🔴 POOR"


def _r2_meaning(r2: float) -> str:
    """Return meaning of R² value."""
    pct = round(r2 * 100)
    return f"This equation explains {pct}% of the variance in {'' if r2 > 0 else 'oops — less than '}the target variable."
