"""REST-like in-process API interface.

dispatch(method, path, payload) -> (status_code, body_dict)
Routes:
  GET  /health
  POST /transactions/score
  POST /transactions/batch
  GET  /alerts            (?status= / ?severity= via payload)
  POST /alerts/{id}/acknowledge | /resolve
  GET  /cases
  POST /cases/{id}/transition   {status}
  POST /cases/{id}/notes        {note}
  GET  /reports/summary
  GET  /users/{id}/risk
  GET  /config
"""
from .pipeline import FraudPipeline
from .exceptions import ValidationError, NotFoundError, InvalidTransitionError
from .reporting import user_risk_profile

class FraudAPI:
    def __init__(self, pipeline=None):
        self.pipeline = pipeline or FraudPipeline()
    def dispatch(self, method, path, payload=None):
        payload = payload or {}
        method = method.upper(); path = "/" + path.strip("/")
        try:
            if method == "GET" and path == "/health":
                return 200, {"status": "ok", "service": "fraud-detection", "version": "1.0.0"}
            if method == "GET" and path == "/config":
                return 200, self.pipeline.config.to_dict()
            if method == "POST" and path == "/transactions/score":
                return 200, self.pipeline.process_dict(payload).to_dict()
            if method == "POST" and path == "/transactions/batch":
                items = payload.get("transactions", [])
                if not isinstance(items, list):
                    return 400, {"error": "transactions must be a list"}
                return 200, {"results": [self.pipeline.process_dict(i).to_dict() for i in items]}
            if method == "GET" and path == "/alerts":
                alerts = self.pipeline.alerts.list(payload.get("status"), payload.get("severity"))
                return 200, {"alerts": [a.to_dict() for a in alerts], "counts": self.pipeline.alerts.counts()}
            if method == "POST" and path.startswith("/alerts/"):
                parts = path.split("/")
                alert_id, action = parts[2], parts[3] if len(parts) > 3 else ""
                if action == "acknowledge":
                    return 200, self.pipeline.alerts.acknowledge(alert_id).to_dict()
                if action == "resolve":
                    return 200, self.pipeline.alerts.resolve(alert_id).to_dict()
                return 404, {"error": "unknown alert action"}
            if method == "GET" and path == "/cases":
                return 200, {"cases": [c.to_dict() for c in self.pipeline.cases.list(payload.get("status"))]}
            if method == "POST" and path.startswith("/cases/"):
                parts = path.split("/")
                case_id, action = parts[2], parts[3] if len(parts) > 3 else ""
                if action == "transition":
                    return 200, self.pipeline.cases.transition(case_id, payload.get("status", "")).to_dict()
                if action == "notes":
                    return 200, self.pipeline.cases.add_note(case_id, payload.get("note", "")).to_dict()
                return 404, {"error": "unknown case action"}
            if method == "GET" and path == "/reports/summary":
                s = self.pipeline.summary()
                s["top_rules"] = [list(t) for t in s["top_rules"]]
                return 200, s
            if method == "GET" and path.startswith("/users/") and path.endswith("/risk"):
                user_id = path.split("/")[2]
                return 200, user_risk_profile(user_id, self.pipeline.store.all_results())
            return 404, {"error": f"no route for {method} {path}"}
        except ValidationError as exc:
            return 400, {"error": "validation failed", "details": exc.errors}
        except NotFoundError as exc:
            return 404, {"error": str(exc)}
        except (InvalidTransitionError, ValueError) as exc:
            return 409, {"error": str(exc)}
