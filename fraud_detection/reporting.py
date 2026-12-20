"""Reporting: summary stats and CSV/JSON/HTML exports."""
import csv, html, io, json
from collections import Counter
from .utils import mean, percentile

def summary(results):
    scores = [r.score for r in results]
    decisions = Counter(r.decision.value for r in results)
    severities = Counter(r.severity.value for r in results)
    reasons = Counter()
    for r in results:
        for hit in r.rule_hits:
            reasons[hit["rule"] if isinstance(hit, dict) else hit.rule] += 1
    total = len(results)
    return {
        "total": total,
        "decisions": dict(decisions),
        "severities": dict(severities),
        "block_rate": (decisions.get("block", 0) / total) if total else 0.0,
        "review_rate": (decisions.get("review", 0) / total) if total else 0.0,
        "average_score": mean(scores),
        "p50_score": percentile(scores, 50),
        "p95_score": percentile(scores, 95),
        "max_score": max(scores) if scores else 0.0,
        "top_rules": reasons.most_common(10),
        "unique_users": len({r.user_id for r in results}),
    }

def to_json(results):
    return json.dumps([r.to_dict() for r in results], indent=2)

def to_csv(results):
    buf = io.StringIO(); writer = csv.writer(buf)
    writer.writerow(["transaction_id", "user_id", "score", "decision", "severity", "reasons"])
    for r in results:
        writer.writerow([r.transaction_id, r.user_id, f"{r.score:.2f}", r.decision.value,
                         r.severity.value, "; ".join(r.reasons)])
    return buf.getvalue()

def to_html(results, title="Fraud Detection Report"):
    s = summary(results)
    rows = "".join(
        f"<tr><td>{html.escape(r.transaction_id)}</td><td>{html.escape(r.user_id)}</td>"
        f"<td>{r.score:.1f}</td><td>{r.decision.value}</td>"
        f"<td>{html.escape('; '.join(r.reasons))}</td></tr>" for r in results)
    return (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{html.escape(title)}</title></head>"
            f"<body><h1>{html.escape(title)}</h1>"
            f"<p>Total: {s['total']} | Block rate: {s['block_rate']:.1%} | "
            f"Average score: {s['average_score']:.1f}</p>"
            f"<table border='1'><tr><th>Transaction</th><th>User</th><th>Score</th>"
            f"<th>Decision</th><th>Reasons</th></tr>{rows}</table></body></html>")

def user_risk_profile(user_id, results):
    mine = [r for r in results if r.user_id == user_id]
    if not mine:
        return {"user_id": user_id, "transactions": 0, "average_score": 0.0, "max_score": 0.0, "blocked": 0}
    return {"user_id": user_id, "transactions": len(mine),
            "average_score": mean([r.score for r in mine]),
            "max_score": max(r.score for r in mine),
            "blocked": sum(1 for r in mine if r.decision.value == "block")}
