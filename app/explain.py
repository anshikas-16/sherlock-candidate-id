"""
Explanation layer.

Design principle (see README): the fusion engine (fusion.py) makes the
decision. This module only NARRATES it. That separation keeps the actual
scoring logic fast, deterministic, and fully testable, while still producing
natural-language explanations for human reviewers.

This file ships a template-based narrator so the prototype runs with zero
external dependencies / API keys. In production, swap `narrate()` for a
single small LLM call (e.g. Claude) that takes the same structured evidence
list and produces a more fluent explanation -- the interface stays identical.
"""

from app.fusion import FusionResult, CONFIRMED, LIKELY, UNCERTAIN


def narrate(result: FusionResult, display_names: dict) -> str:
    top_id = result.top_participant
    name = display_names.get(top_id, top_id)
    conf_pct = result.confidence[top_id] * 100
    reasons = result.explanations.get(top_id, [])

    if result.state == CONFIRMED:
        lead = f"CONFIRMED: \"{name}\" identified as the candidate with {conf_pct:.0f}% confidence."
    elif result.state == LIKELY:
        lead = f"LIKELY: \"{name}\" is the leading candidate guess at {conf_pct:.0f}% confidence, still gathering evidence."
    else:
        lead = f"UNCERTAIN: not enough evidence yet to confidently identify the candidate " \
               f"(top guess \"{name}\" at only {conf_pct:.0f}%)."

    if reasons:
        reason_text = "; ".join(reasons)
        return f"{lead} Evidence: {reason_text}."
    return f"{lead} No strong individual signals have fired yet -- decision is based on weak combined evidence."
