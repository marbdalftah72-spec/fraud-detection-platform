# Operations

Run: `python3 -m fraud_detection.cli demo|score|report|train`. Tests: `python3 -m unittest discover -s tests -v`. Persistence: `MemoryStore` (default), `JsonStore(path)`, `SqliteStore(path)`. Config from dict, JSON file, or `FRAUD_*` environment variables. No network, no external dependencies, deterministic synthetic training data (seed 42).

Tuning: raise review_threshold to cut alert volume; add blocked countries/merchants in Config; monitor block_rate and top_rules in the summary report.
