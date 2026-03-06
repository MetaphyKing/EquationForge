"""
EquationForge - FINAI Pre-Built Templates
Ready-to-use equations for FINAI market manipulation detection.
Logan Smith's forensic toolkit — bring a mathematical magnet to the haystack.

Author: ATLAS | Team Brain | Logan Smith / Metaphy LLC
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from core.equation import Equation, EquationMetrics


def kyle_lambda() -> Equation:
    """
    Kyle's Lambda — Price Impact Coefficient
    Measures market impact: ΔPrice per unit of order flow.

    High λ = thin liquidity = easy to manipulate
    Low λ = deep liquidity = hard to manipulate

    Required columns: dp (price change), dv (volume change)
    """
    return Equation(
        name="Kyle's Lambda (Price Impact)",
        expression="cov_dp_dv / var_dv",
        equation_type="custom",
        features=["cov_dp_dv", "var_dv"],
        target="lambda",
        coefficients={},
        notes=(
            "Kyle 1985: λ = Cov(ΔP, ΔV) / Var(ΔV)\n"
            "Compute over rolling windows (e.g., 1-day buckets).\n"
            "High values indicate illiquidity and manipulation risk.\n"
            "Recommended threshold: flag if λ > 2x historical average."
        ),
        tags=["finai", "kyle_lambda", "price_impact", "manipulation_detection",
              "market_microstructure"],
        version="1.0.0",
    )


def vpin() -> Equation:
    """
    VPIN — Volume-Synchronized Probability of Informed Trading
    Measures fraction of order flow from informed traders.

    High VPIN (>0.7) = heavy informed trading = insider/manipulation
    Low VPIN (<0.3) = mostly uninformed = normal retail

    Required columns: vb (buy volume), vs (sell volume), V (bucket volume)
    Formula: sum(|VB - VS|) / (n * V)
    """
    return Equation(
        name="VPIN (Informed Trading Probability)",
        expression="abs_imbalance / total_volume",
        equation_type="custom",
        features=["abs_imbalance", "total_volume"],
        target="vpin",
        coefficients={},
        notes=(
            "Easley et al. 2012: VPIN = Σ|V_B - V_S| / (n × V)\n"
            "abs_imbalance = |buy_volume - sell_volume| per bucket\n"
            "total_volume = n × V (n buckets × avg bucket size)\n"
            "VPIN independently validates Hunter Protocol: sample by info, not time."
        ),
        tags=["finai", "vpin", "informed_trading", "manipulation_detection",
              "market_microstructure"],
        version="1.0.0",
    )


def amihud_illiquidity() -> Equation:
    """
    Amihud Illiquidity Ratio
    Price impact per dollar traded.

    High ILLIQ = small-cap target = easy to manipulate
    Low ILLIQ = large-cap liquid = hard to manipulate

    Required columns: return_abs (|daily return|), dollar_volume
    """
    return Equation(
        name="Amihud Illiquidity Ratio",
        expression="return_abs / dollar_volume",
        equation_type="custom",
        features=["return_abs", "dollar_volume"],
        target="illiq",
        coefficients={},
        notes=(
            "Amihud 2002: ILLIQ = |R_t| / (P_t × V_t)\n"
            "Use daily data. Multiply by 10^6 for readability.\n"
            "Cross-sectional comparison: ranks stocks by manipulation vulnerability."
        ),
        tags=["finai", "amihud", "illiquidity", "market_microstructure",
              "manipulation_detection"],
        version="1.0.0",
    )


def cancel_rate() -> Equation:
    """
    Cancel Rate — Spoofing Detection
    Fraction of placed orders that are cancelled.

    >90% = strong spoofing signal
    50-70% = normal market making

    Required columns: cancelled_orders, total_orders
    """
    return Equation(
        name="Cancel Rate (Spoofing Detection)",
        expression="cancelled_orders / total_orders",
        equation_type="custom",
        features=["cancelled_orders", "total_orders"],
        target="cancel_rate",
        coefficients={},
        notes=(
            "cancel_rate > 0.9 strongly correlated with spoofing\n"
            "Combine with: Kyle's Lambda (price impact) + directional pressure\n"
            "Spoofing signature: high cancel rate + price moved in intended direction\n"
            "SEC threshold: >97% cancel rate = per-se suspicious for some asset classes"
        ),
        tags=["finai", "spoofing", "cancel_rate", "manipulation_detection",
              "order_book"],
        version="1.0.0",
    )


def abnormal_return() -> Equation:
    """
    Abnormal Return — Insider/Congressional Trading Detection
    Actual return minus market-adjusted expected return.

    High positive AR before bullish news = knew news was coming
    High negative AR before bad news = shorted knowing bad news was coming

    Required columns: actual_return, expected_return
    """
    return Equation(
        name="Abnormal Return (Insider Detection)",
        expression="actual_return - expected_return",
        equation_type="custom",
        features=["actual_return", "expected_return"],
        target="ar",
        coefficients={},
        notes=(
            "AR = R_actual - R_expected\n"
            "R_expected ≈ β × R_market (use stock's historical beta)\n"
            "Congressional trading: flag if |AR| > 2σ in 20-day pre-disclosure window\n"
            "STOCK Act: disclosure within 45 days; EquationForge can auto-detect patterns"
        ),
        tags=["finai", "abnormal_return", "congressional_trading",
              "insider_detection", "whistleblower"],
        version="1.0.0",
    )


def hunter_protocol_template() -> Equation:
    """
    Hunter Protocol Scoring Function (Template)
    Logan Smith's signal prioritization equation.
    Optimize weights w1-w6 with EquationForge's optimize command.

    score = w1*source + w2*rarity + w3*urgency + w4*cross_val + w5*impact + w6*time_decay
    """
    return Equation(
        name="Hunter Protocol Score (Template)",
        expression=(
            "w1*source_credibility + w2*rarity + w3*urgency + "
            "w4*cross_validation + w5*impact_estimate + w6*time_decay"
        ),
        equation_type="weighted_sum",
        features=["source_credibility", "rarity", "urgency",
                  "cross_validation", "impact_estimate", "time_decay"],
        target="hunter_score",
        coefficients={
            "w1": 0.20,  # source credibility
            "w2": 0.15,  # rarity
            "w3": 0.15,  # urgency
            "w4": 0.20,  # cross-validation (multiple sources confirm)
            "w5": 0.20,  # impact estimate
            "w6": 0.10,  # time decay (fresh signals worth more)
        },
        notes=(
            "Default weights are equal-ish. Use 'equationforge optimize' to find\n"
            "optimal weights for your specific signal dataset.\n"
            "Logan's insight: 'A massive data-set equation is like a magnet in a haystack.'\n"
            "V1 pipeline: 150s analyzing everything → V2: 21s with Hunter scoring (7x faster)"
        ),
        tags=["finai", "hunter_protocol", "signal_scoring", "weighted_sum",
              "logan_insight"],
        version="1.0.0",
    )


def momentum_ignition_score() -> Equation:
    """
    Momentum Ignition Score — HFT Manipulation Detection
    Detects coordinated price momentum followed by reversal.

    High score = probable momentum ignition (HFT manipulation)

    Required columns: directional_pressure, stop_loss_cascade, reversal_magnitude
    """
    return Equation(
        name="Momentum Ignition Score",
        expression="directional_pressure * stop_loss_cascade * reversal_magnitude",
        equation_type="custom",
        features=["directional_pressure", "stop_loss_cascade", "reversal_magnitude"],
        target="momentum_ignition",
        coefficients={},
        notes=(
            "Pattern: directional pressure → stop-loss cascade → price reversal\n"
            "Signature of momentum ignition manipulation by HFT actors\n"
            "directional_pressure: net buy/sell ratio\n"
            "stop_loss_cascade: volume spike at key price levels\n"
            "reversal_magnitude: size of subsequent price reversal"
        ),
        tags=["finai", "momentum_ignition", "hft", "manipulation_detection",
              "market_microstructure"],
        version="1.0.0",
    )


def close_manipulation_score() -> Equation:
    """
    Marking-the-Close Score — End-of-Day Manipulation Detection
    Detects price manipulation in the final minutes of trading.

    High score = probable marking-the-close

    Required columns: last_interval_volume_spike, vwap_deviation
    """
    return Equation(
        name="Marking-the-Close Score",
        expression="last_interval_volume_spike * vwap_deviation",
        equation_type="custom",
        features=["last_interval_volume_spike", "vwap_deviation"],
        target="close_manipulation",
        coefficients={},
        notes=(
            "Pattern: volume spike in last 5-15 min + price deviates from VWAP\n"
            "last_interval_volume_spike: final interval volume / avg volume\n"
            "vwap_deviation: (close_price - vwap) / vwap\n"
            "Often used to inflate marks for derivatives/fund performance benchmarks"
        ),
        tags=["finai", "marking_the_close", "manipulation_detection",
              "end_of_day", "market_microstructure"],
        version="1.0.0",
    )


def get_all_templates() -> list:
    """Return all FINAI template equations."""
    return [
        kyle_lambda(),
        vpin(),
        amihud_illiquidity(),
        cancel_rate(),
        abnormal_return(),
        hunter_protocol_template(),
        momentum_ignition_score(),
        close_manipulation_score(),
    ]


def get_template_by_name(name: str):
    """Get a template equation by partial name match (case-insensitive)."""
    name_lower = name.lower()
    templates = get_all_templates()
    for template in templates:
        if name_lower in template.name.lower() or any(name_lower in t for t in template.tags):
            return template
    return None
