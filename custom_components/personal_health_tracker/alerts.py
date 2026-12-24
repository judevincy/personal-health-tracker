"""Alert rules, pure logic. A rule fires on fresh data only; every rule is optional."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    metric_key: str
    low: float | None = None
    high: float | None = None
    message: str = ""


def check(rule: Rule, value: float) -> str | None:
    if rule.low is not None and value < rule.low:
        return rule.message or f"{rule.metric_key} is low ({value})"
    if rule.high is not None and value > rule.high:
        return rule.message or f"{rule.metric_key} is high ({value})"
    return None
