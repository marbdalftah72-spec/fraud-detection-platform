"""Entity graph linkage analysis."""
from collections import defaultdict, deque

class EntityGraph:
    def __init__(self):
        self.adj = defaultdict(set)
    def add_edge(self, a, b):
        if a and b and a != b:
            self.adj[a].add(b); self.adj[b].add(a)
    def add_transaction(self, tx):
        user = f"user:{tx.user_id}"
        for kind, val in (("device", tx.device_id), ("ip", tx.ip), ("card", tx.card_last4), ("merchant", tx.merchant)):
            if val:
                self.add_edge(user, f"{kind}:{val}")
    def neighbors(self, node):
        return sorted(self.adj.get(node, set()))
    def degree(self, node):
        return len(self.adj.get(node, set()))
    def connected_component(self, node):
        seen, queue = set(), deque([node])
        while queue:
            cur = queue.popleft()
            if cur in seen: continue
            seen.add(cur); queue.extend(self.adj.get(cur, set()) - seen)
        return sorted(seen)
    def shared_users(self, kind, value):
        return sorted(n for n in self.adj.get(f"{kind}:{value}", set()) if n.startswith("user:"))
    def linkage_risk(self, tx):
        """Risk from how many other users share this tx's device/ip/card."""
        score, reasons = 0.0, []
        for kind, val, weight in (("device", tx.device_id, 18), ("ip", tx.ip, 12), ("card", tx.card_last4, 20)):
            if not val: continue
            others = [u for u in self.shared_users(kind, val) if u != f"user:{tx.user_id}"]
            if others:
                pts = min(60.0, weight * len(others))
                score += pts; reasons.append(f"{kind} shared with {len(others)} other user(s)")
        return min(100.0, score), reasons
    def stats(self):
        return {"nodes": len(self.adj), "edges": sum(len(v) for v in self.adj.values()) // 2}
