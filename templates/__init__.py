"""EquationForge Templates Package"""
from .finai_templates import (
    kyle_lambda, vpin, amihud_illiquidity, cancel_rate, abnormal_return,
    hunter_protocol_template, momentum_ignition_score, close_manipulation_score,
    get_all_templates, get_template_by_name
)

__all__ = [
    'kyle_lambda', 'vpin', 'amihud_illiquidity', 'cancel_rate', 'abnormal_return',
    'hunter_protocol_template', 'momentum_ignition_score', 'close_manipulation_score',
    'get_all_templates', 'get_template_by_name',
]
