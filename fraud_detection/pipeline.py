"""End-to-end fraud pipeline."""
from .config import Config
from .models import RiskResult
from .validation import parse_transaction
from .features import extract_features
from .rules import RuleEngine
from .ml import train_default_models, ml_score, AnomalyDetector
from .graph import EntityGraph
from .velocity import VelocityTracker
from .device import DeviceRegistry
from .scoring import fuse, decide
from .alerts import AlertManager
from .cases import CaseManager
from .persistence import MemoryStore
from .reporting import summary

class FraudPipeline:
    def __init__(self, config=None, train=True):
        self.config = (config or Config()).validate()
        self.rules = RuleEngine(self.config)
        self.graph = EntityGraph()
        self.velocity = VelocityTracker(self.config.velocity_window_seconds)
        self.devices = DeviceRegistry()
        self.alerts = AlertManager(min_score=self.config.review_threshold)
        self.cases = CaseManager()
        self.store = MemoryStore()
        self.anomaly = AnomalyDetector()
        self.lr_model, self.nb_model = train_default_models(self.config) if train else (None, None)

    def process(self, tx):
        """Score one Transaction, update state, create alert/case if needed."""
        history = self.store.history_for(tx.user_id)
        features = extract_features(tx, history, self.config)
        device_score, device_reason = self.devices.risk_score(tx.user_id, tx.device_id)
        vel_count = self.velocity.count(tx.user_id, tx.timestamp)
        vel_exceeded = vel_count >= self.config.velocity_limit
        vel_score = self.velocity.score(tx.user_id, tx.timestamp, self.config.velocity_limit)
        ctx = {"history": history, "velocity_exceeded": vel_exceeded,
               "device_risk": device_score, "device_reason": device_reason}
        hits = self.rules.evaluate(tx, ctx)
        rule_score = RuleEngine.score(hits)
        anomaly = self.anomaly.score(tx, history)
        ml = ml_score(features, self.lr_model, self.nb_model, anomaly)
        graph_score, graph_reasons = self.graph.linkage_risk(tx)
        # fold device/velocity into graph-side component for transparency
        graph_component = min(100.0, graph_score + 0.4 * device_score + 0.3 * vel_score)
        score = fuse(rule_score, ml, graph_component, self.config, device_score, vel_score)
        reasons = [h.reason for h in hits] + graph_reasons
        if device_score >= 45 and device_reason not in reasons:
            reasons.append(device_reason)
        if vel_exceeded:
            reasons.append(f"velocity: {vel_count} transactions in window")
        result = RiskResult(
            transaction_id=tx.transaction_id, user_id=tx.user_id, score=round(score, 2),
            decision=decide(score, self.config), reasons=reasons,
            rule_hits=[h.to_dict() for h in hits],
            component_scores={"rules": round(rule_score, 2), "ml": round(ml, 2),
                              "graph": round(graph_component, 2), "device": device_score,
                              "velocity": round(vel_score, 2), "anomaly": round(anomaly, 2)},
            features=features, timestamp=tx.timestamp)
        # update state AFTER scoring so a tx never matches itself
        self.store.save_transaction(tx); self.store.save_result(result)
        self.graph.add_transaction(tx); self.devices.register(tx.user_id, tx.device_id)
        self.velocity.record(tx.user_id, tx.timestamp, tx.amount)
        alert = self.alerts.maybe_create(result)
        if alert is not None:
            self.cases.open_for_alert(alert)
        return result

    def process_dict(self, data):
        return self.process(parse_transaction(data))

    def process_batch(self, transactions):
        return [self.process(tx) for tx in transactions]

    def summary(self):
        return summary(self.store.all_results())
