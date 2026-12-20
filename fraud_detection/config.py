"""Configuration."""
import json, os
from dataclasses import dataclass, field, asdict
from .exceptions import ConfigError

@dataclass
class Config:
    review_threshold: float = 40.0
    block_threshold: float = 75.0
    high_amount: float = 5000.0
    velocity_limit: int = 5
    velocity_window_seconds: int = 3600
    impossible_speed_kmh: float = 900.0
    blocked_countries: list = field(default_factory=list)
    blocked_merchants: list = field(default_factory=list)
    risky_categories: list = field(default_factory=lambda: ["crypto", "gift_cards", "gambling", "wire_transfer"])
    rule_weight: float = 0.45
    ml_weight: float = 0.35
    graph_weight: float = 0.20
    def validate(self):
        if not (0 <= self.review_threshold < self.block_threshold <= 100):
            raise ConfigError("thresholds must satisfy 0 <= review < block <= 100")
        if self.high_amount <= 0:
            raise ConfigError("high_amount must be positive")
        if abs(self.rule_weight + self.ml_weight + self.graph_weight - 1.0) > 1e-6:
            raise ConfigError("weights must sum to 1.0")
        return self
    def to_dict(self):
        return asdict(self)
    @classmethod
    def from_dict(cls, data):
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in (data or {}).items() if k in known}).validate()
    @classmethod
    def from_file(cls, path):
        with open(path, encoding="utf-8") as fh:
            return cls.from_dict(json.load(fh))
    @classmethod
    def from_env(cls, prefix="FRAUD_"):
        data = {}
        if os.getenv(prefix + "REVIEW_THRESHOLD"):
            data["review_threshold"] = float(os.environ[prefix + "REVIEW_THRESHOLD"])
        if os.getenv(prefix + "BLOCK_THRESHOLD"):
            data["block_threshold"] = float(os.environ[prefix + "BLOCK_THRESHOLD"])
        if os.getenv(prefix + "HIGH_AMOUNT"):
            data["high_amount"] = float(os.environ[prefix + "HIGH_AMOUNT"])
        return cls.from_dict(data)
