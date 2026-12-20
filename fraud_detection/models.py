"""Domain models."""
from dataclasses import dataclass, field, asdict
from enum import Enum
from .utils import new_id, now_ts

class Decision(str, Enum):
    ALLOW = "allow"; REVIEW = "review"; BLOCK = "block"

class Severity(str, Enum):
    LOW = "low"; MEDIUM = "medium"; HIGH = "high"; CRITICAL = "critical"
    @classmethod
    def from_score(cls, score):
        if score >= 85: return cls.CRITICAL
        if score >= 65: return cls.HIGH
        if score >= 40: return cls.MEDIUM
        return cls.LOW

class CaseStatus(str, Enum):
    OPEN = "open"; INVESTIGATING = "investigating"; CONFIRMED_FRAUD = "confirmed_fraud"
    FALSE_POSITIVE = "false_positive"; CLOSED = "closed"

@dataclass
class Transaction:
    transaction_id: str = field(default_factory=lambda: new_id("tx"))
    user_id: str = ""
    amount: float = 0.0
    currency: str = "USD"
    country: str = ""
    home_country: str = ""
    merchant: str = ""
    merchant_category: str = ""
    device_id: str = ""
    ip: str = ""
    card_last4: str = ""
    latitude: float = None
    longitude: float = None
    timestamp: int = field(default_factory=now_ts)
    hour: int = 12
    channel: str = "online"
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, data):
        known = set(cls.__dataclass_fields__)
        return cls(**{k: v for k, v in (data or {}).items() if k in known})

@dataclass
class RuleHit:
    rule: str; points: float; reason: str
    def to_dict(self): return asdict(self)

@dataclass
class RiskResult:
    transaction_id: str; user_id: str; score: float; decision: Decision
    reasons: list = field(default_factory=list)
    rule_hits: list = field(default_factory=list)
    component_scores: dict = field(default_factory=dict)
    features: dict = field(default_factory=dict)
    timestamp: int = field(default_factory=now_ts)
    @property
    def severity(self): return Severity.from_score(self.score)
    def to_dict(self):
        d = asdict(self); d["decision"] = self.decision.value; d["severity"] = self.severity.value
        return d

@dataclass
class Alert:
    alert_id: str = field(default_factory=lambda: new_id("alert"))
    transaction_id: str = ""; user_id: str = ""; score: float = 0.0
    severity: Severity = Severity.LOW; reasons: list = field(default_factory=list)
    status: str = "open"; created_at: int = field(default_factory=now_ts)
    def to_dict(self):
        d = asdict(self); d["severity"] = self.severity.value; return d

@dataclass
class Case:
    case_id: str = field(default_factory=lambda: new_id("case"))
    alert_ids: list = field(default_factory=list); user_id: str = ""
    status: CaseStatus = CaseStatus.OPEN; assignee: str = ""; notes: list = field(default_factory=list)
    created_at: int = field(default_factory=now_ts); updated_at: int = field(default_factory=now_ts)
    def to_dict(self):
        d = asdict(self); d["status"] = self.status.value; return d
