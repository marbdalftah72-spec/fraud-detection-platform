# Fraud Detection Platform

A runnable Python **standard-library-only** fraud detection platform:
rule engine, statistical / ML-style scoring, velocity checks, device
fingerprinting, geo / impossible-travel detection, graph linkage analysis,
alert & case management, persistence (JSON + SQLite), reporting, a REST-like
API interface, and a CLI.

No external dependencies. No network calls. Deterministic and testable.

## Quick start

```bash
cd project23-fraud-detection-platform
python3 -m fraud_detection.cli demo
python3 -m fraud_detection.cli score --amount 9500 --country EG --home-country US --hour 3
python3 -m fraud_detection.cli report --demo
python3 -m unittest discover -s tests -v
```

## Example (Python API)

```python
from fraud_detection import FraudPipeline, Transaction

pipe = FraudPipeline()
result = pipe.process(Transaction(
    transaction_id="tx-1", user_id="u1", amount=9800.0, currency="USD",
    country="EG", home_country="US", merchant="Electronics Store",
    merchant_category="electronics", device_id="dev-9", ip="203.0.113.10",
    latitude=30.04, longitude=31.24, timestamp=1700000000, hour=3,
))
print(result.score, result.decision, result.reasons)
```

## REST-like API (in-process)

```python
from fraud_detection.api import FraudAPI
api = FraudAPI()
print(api.dispatch("POST", "/transactions/score", {"amount": 9500, "user_id": "u1", ...}))
print(api.dispatch("GET", "/health", {}))
print(api.dispatch("GET", "/reports/summary", {}))
```

## Architecture

| Module | Responsibility |
|---|---|
| `models` | Transaction, Alert, Case, RiskResult, enums |
| `validation` | Input validation with structured errors |
| `features` | Feature extraction / engineering |
| `rules` | Configurable rule engine |
| `ml` | Naive Bayes, logistic regression, anomaly (z-score) detector |
| `scoring` | Score fusion + allow/review/block decision |
| `velocity` | Sliding-window velocity counters |
| `device` | Device fingerprint risk |
| `geo` | Haversine, impossible travel |
| `graph` | Entity graph, shared-device / linkage risk |
| `alerts` | Alert creation, dedup, severity |
| `cases` | Investigation case workflow |
| `persistence` | JSON store + SQLite store |
| `reporting` | Summary stats, CSV/JSON/HTML reports |
| `pipeline` | End-to-end processing (single + batch) |
| `api` | REST-like dispatch interface |
| `cli` | Command-line interface |
| `config` | Configuration loading |
| `utils` / `exceptions` | Helpers and error types |

See `docs/` for architecture, API, rules, and operations guides.

## Tests

```bash
python3 -m unittest discover -s tests -v   # 50+ tests
```

## License

MIT — see `LICENSE`.


---

## 🖼️ Project Snapshot

![Fraud Detection Platform cover](https://capsule-render.vercel.app/api?type=waving&color=0:0f2027,50:203a43,100:2c5364&height=160&section=header&text=Fraud%20Detection%20Platform&fontSize=38&fontColor=ffffff&animation=fadeIn)

![Fraud Detection Platform repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=fraud-detection-platform&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)
