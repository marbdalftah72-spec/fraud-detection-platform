"""Configurable rule engine."""
from .models import RuleHit
from .geo import is_impossible_travel

class RuleEngine:
    def __init__(self, config):
        self.config = config
        self.custom_rules = []
    def add_rule(self, name, fn):
        """fn(tx, ctx) -> RuleHit | None"""
        self.custom_rules.append((name, fn))
    def evaluate(self, tx, ctx=None):
        ctx = ctx or {}
        cfg = self.config; hits = []
        def add(rule, points, reason): hits.append(RuleHit(rule, float(points), reason))
        if tx.country.upper() in [c.upper() for c in cfg.blocked_countries]:
            add("blocked_country", 100, f"country {tx.country} is blocked")
        if tx.merchant in cfg.blocked_merchants:
            add("blocked_merchant", 100, f"merchant {tx.merchant} is blocked")
        if tx.amount >= cfg.high_amount * 2:
            add("very_high_amount", 45, f"amount {tx.amount} is very high")
        elif tx.amount >= cfg.high_amount:
            add("high_amount", 30, f"amount {tx.amount} exceeds {cfg.high_amount}")
        if tx.country and tx.home_country and tx.country.upper() != tx.home_country.upper():
            add("country_mismatch", 25, f"transaction country {tx.country} != home {tx.home_country}")
        if tx.hour < 5 or tx.hour >= 23:
            add("night_transaction", 12, f"transaction at hour {tx.hour}")
        if tx.merchant_category in cfg.risky_categories:
            add("risky_category", 22, f"risky category {tx.merchant_category}")
        if tx.amount > 0 and tx.amount % 100 == 0 and tx.amount >= 1000:
            add("round_amount", 8, "large round amount")
        history = ctx.get("history", [])
        if history:
            avg = sum(h.amount for h in history) / len(history)
            if avg and tx.amount > avg * 5:
                add("amount_spike", 30, f"amount {tx.amount} is >5x average {avg:.2f}")
            elif avg and tx.amount > avg * 3:
                add("amount_spike", 18, f"amount {tx.amount} is >3x average {avg:.2f}")
            prev = max(history, key=lambda h: h.timestamp)
            if is_impossible_travel(prev, tx, cfg.impossible_speed_kmh):
                add("impossible_travel", 50, "impossible travel speed from previous transaction")
        elif tx.amount >= cfg.high_amount:
            add("new_user_high_amount", 20, "new user with high amount")
        if ctx.get("velocity_exceeded"):
            add("velocity", 35, "velocity limit exceeded")
        if ctx.get("device_risk", 0) >= 60:
            add("device_risk", 30, ctx.get("device_reason", "risky device"))
        for _name, fn in self.custom_rules:
            hit = fn(tx, ctx)
            if hit: hits.append(hit)
        return hits
    @staticmethod
    def score(hits):
        return min(100.0, sum(h.points for h in hits))
