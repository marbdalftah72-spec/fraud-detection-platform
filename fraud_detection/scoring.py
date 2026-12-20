"""Score fusion and decisions."""
from .models import Decision
from .utils import clamp

def decide(score, config):
    if score >= config.block_threshold: return Decision.BLOCK
    if score >= config.review_threshold: return Decision.REVIEW
    return Decision.ALLOW

def fuse(rule_score, ml_score, graph_score, config, device_score=0.0, velocity_score=0.0):
    base = (config.rule_weight * rule_score + config.ml_weight * ml_score
            + config.graph_weight * graph_score)
    # hard signals lift the floor
    floor = 0.0
    if device_score >= 100: floor = max(floor, 90.0)
    if rule_score >= 100: floor = max(floor, 95.0)
    bonus = 0.0
    if velocity_score >= 60: bonus += 8.0
    if device_score >= 60: bonus += 6.0
    return clamp(max(base + bonus, floor))

def explain(result):
    lines = [f"score={result.score:.1f} decision={result.decision.value} severity={result.severity.value}"]
    lines += [f"- {r}" for r in result.reasons] or ["- no risk signals"]
    return "\n".join(lines)
