# API

In-process REST-like dispatch: `FraudAPI().dispatch(method, path, payload) -> (status, body)`.

Routes: GET /health, GET /config, POST /transactions/score, POST /transactions/batch, GET /alerts, POST /alerts/{id}/acknowledge, POST /alerts/{id}/resolve, GET /cases, POST /cases/{id}/transition, POST /cases/{id}/notes, GET /reports/summary, GET /users/{id}/risk.

Errors: 400 validation (with details list), 404 unknown route/entity, 409 invalid case transition.
