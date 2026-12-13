# SPDX-License-Identifier: Apache-2.0
"""Synthetic-only reference evaluator. No real eligibility or award decisions."""
from collections.abc import Mapping

def evaluate(requirements, answers):
    """Conjunctive tri-state criteria; no coercion or implicit defaults."""
    if not isinstance(requirements, (list, tuple)) or not requirements:
        raise ValueError("nonempty requirements required")
    if not isinstance(answers, Mapping):
        raise ValueError("answers must be a mapping")
    if any(not isinstance(k, str) or not k.strip() for k in requirements):
        raise ValueError("requirement identifiers must be nonempty strings")
    if len(set(requirements)) != len(requirements):
        raise ValueError("duplicate requirement")
    if set(answers) - set(requirements):
        raise ValueError("unexpected answer")
    unmet, unknown, met = [], [], []
    for key in requirements:
        value = answers.get(key)
        if value is False:
            unmet.append(key)
        elif value is True:
            met.append(key)
        elif value is None:
            unknown.append(key)
        else:
            raise ValueError("answer must be bool or None")
    status = ("criterion_unmet" if unmet else
              "more_information_required" if unknown else "potentially_eligible")
    return {"status": status, "met": met, "unmet": unmet, "unknown": unknown,
            "official_decision": False, "mode": "synthetic_only"}
