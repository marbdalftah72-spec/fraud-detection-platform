# Rules and scoring

Rules award points: blocked country/merchant 100, impossible travel 50, very high amount 45, velocity 35, high amount / amount spike 30, country mismatch 25, risky category 22, new-user high amount 20, night 12, round amount 8. Custom rules via `RuleEngine.add_rule(name, fn)`.

Fusion: 0.45*rules + 0.35*ML + 0.20*graph/device/velocity, with hard floors for blocked devices/rules. Decisions: score >= block_threshold (75) block, >= review_threshold (40) review, else allow. All thresholds/weights are in `Config`.
