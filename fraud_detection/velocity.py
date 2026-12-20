"""Sliding-window velocity checks."""
from collections import defaultdict

class VelocityTracker:
    def __init__(self, window_seconds=3600):
        self.window = window_seconds
        self.events = defaultdict(list)  # key -> [(ts, amount)]
    def record(self, key, timestamp, amount=0.0):
        self.events[key].append((int(timestamp), float(amount)))
        self._prune(key, timestamp)
    def _prune(self, key, now):
        self.events[key] = [(t, a) for t, a in self.events[key] if now - t <= self.window]
    def count(self, key, now):
        self._prune(key, now); return len(self.events.get(key, []))
    def total_amount(self, key, now):
        self._prune(key, now); return sum(a for _, a in self.events.get(key, []))
    def check(self, key, now, limit):
        return self.count(key, now) >= limit
    def score(self, key, now, limit):
        c = self.count(key, now)
        if c < limit:
            return max(0.0, (c / max(limit, 1)) * 30.0)
        return min(100.0, 60.0 + (c - limit) * 10.0)
    def reset(self, key=None):
        if key is None: self.events.clear()
        else: self.events.pop(key, None)
