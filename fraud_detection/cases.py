"""Investigation case workflow."""
from .models import Case, CaseStatus
from .exceptions import NotFoundError, InvalidTransitionError
from .utils import now_ts

ALLOWED = {
    CaseStatus.OPEN: {CaseStatus.INVESTIGATING, CaseStatus.CLOSED},
    CaseStatus.INVESTIGATING: {CaseStatus.CONFIRMED_FRAUD, CaseStatus.FALSE_POSITIVE, CaseStatus.CLOSED},
    CaseStatus.CONFIRMED_FRAUD: {CaseStatus.CLOSED},
    CaseStatus.FALSE_POSITIVE: {CaseStatus.CLOSED},
    CaseStatus.CLOSED: set(),
}

class CaseManager:
    def __init__(self):
        self.cases = {}
    def create(self, user_id, alert_ids=None, assignee=""):
        case = Case(user_id=user_id, alert_ids=list(alert_ids or []), assignee=assignee)
        self.cases[case.case_id] = case; return case
    def get(self, case_id):
        if case_id not in self.cases: raise NotFoundError(f"case {case_id} not found")
        return self.cases[case_id]
    def transition(self, case_id, new_status):
        case = self.get(case_id)
        target = CaseStatus(new_status) if isinstance(new_status, str) else new_status
        if target not in ALLOWED[case.status]:
            raise InvalidTransitionError(f"{case.status.value} -> {target.value} not allowed")
        case.status = target; case.updated_at = now_ts(); return case
    def add_note(self, case_id, note):
        case = self.get(case_id); case.notes.append(str(note)); case.updated_at = now_ts(); return case
    def assign(self, case_id, assignee):
        case = self.get(case_id); case.assignee = assignee; case.updated_at = now_ts(); return case
    def list(self, status=None):
        out = list(self.cases.values())
        if status: out = [c for c in out if c.status.value == status]
        return out
    def open_for_alert(self, alert):
        for case in self.cases.values():
            if case.user_id == alert.user_id and case.status in (CaseStatus.OPEN, CaseStatus.INVESTIGATING):
                if alert.alert_id not in case.alert_ids:
                    case.alert_ids.append(alert.alert_id)
                return case
        return self.create(alert.user_id, [alert.alert_id])
