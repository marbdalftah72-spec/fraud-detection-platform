"""Alert management with deduplication."""
from .models import Alert, Severity
from .exceptions import NotFoundError

class AlertManager:
    def __init__(self, min_score=40.0):
        self.alerts = {}; self.min_score = min_score; self._by_tx = {}
    def maybe_create(self, result):
        if result.score < self.min_score:
            return None
        if result.transaction_id in self._by_tx:
            return self.alerts[self._by_tx[result.transaction_id]]
        alert = Alert(transaction_id=result.transaction_id, user_id=result.user_id,
                      score=result.score, severity=Severity.from_score(result.score),
                      reasons=list(result.reasons))
        self.alerts[alert.alert_id] = alert; self._by_tx[result.transaction_id] = alert.alert_id
        return alert
    def get(self, alert_id):
        if alert_id not in self.alerts: raise NotFoundError(f"alert {alert_id} not found")
        return self.alerts[alert_id]
    def list(self, status=None, severity=None):
        out = list(self.alerts.values())
        if status: out = [a for a in out if a.status == status]
        if severity: out = [a for a in out if a.severity.value == severity]
        return sorted(out, key=lambda a: -a.score)
    def acknowledge(self, alert_id):
        a = self.get(alert_id); a.status = "acknowledged"; return a
    def resolve(self, alert_id):
        a = self.get(alert_id); a.status = "resolved"; return a
    def counts(self):
        out = {}
        for a in self.alerts.values():
            out[a.severity.value] = out.get(a.severity.value, 0) + 1
        return out
