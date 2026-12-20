import unittest
from fraud_detection.config import Config
from fraud_detection.models import Transaction, Decision, RuleHit
from fraud_detection.rules import RuleEngine
from fraud_detection.ml import LogisticRegression, GaussianNaiveBayes, AnomalyDetector, synthetic_dataset, train_default_models, ml_score
from fraud_detection.features import extract_features
from fraud_detection.graph import EntityGraph
from fraud_detection.scoring import decide, fuse, explain
from fraud_detection.models import RiskResult

def tx(**kw):
    base = dict(user_id="u1", amount=50, country="US", home_country="US", merchant="Store",
                merchant_category="retail", device_id="d1", hour=12, timestamp=1700000000)
    base.update(kw); return Transaction(**base)

class TestRules(unittest.TestCase):
    def setUp(self): self.engine = RuleEngine(Config(blocked_countries=["XX"], blocked_merchants=["BlockedMerchant"]))
    def test_clean_no_hits(self): self.assertEqual(self.engine.evaluate(tx()), [])
    def test_high_amount(self):
        hits = self.engine.evaluate(tx(amount=6000))
        self.assertTrue(any(h.rule=="high_amount" for h in hits))
    def test_blocked_country(self):
        hits = self.engine.evaluate(tx(country="XX"))
        self.assertEqual(RuleEngine.score(hits), 100.0)
    def test_blocked_merchant(self):
        self.assertTrue(any(h.rule=="blocked_merchant" for h in self.engine.evaluate(tx(merchant="BlockedMerchant"))))
    def test_country_mismatch_and_night_and_risky(self):
        rules = {h.rule for h in self.engine.evaluate(tx(country="EG", hour=3, merchant_category="crypto"))}
        self.assertTrue({"country_mismatch","night_transaction","risky_category"} <= rules)
    def test_amount_spike(self):
        hist = [tx(amount=100), tx(amount=120)]
        self.assertTrue(any(h.rule=="amount_spike" for h in self.engine.evaluate(tx(amount=1000), {"history":hist})))
    def test_custom_rule(self):
        self.engine.add_rule("custom", lambda t, c: RuleHit("custom", 10, "custom hit") if t.amount>10 else None)
        self.assertTrue(any(h.rule=="custom" for h in self.engine.evaluate(tx(amount=20))))
    def test_score_caps_at_100(self):
        self.assertEqual(RuleEngine.score([RuleHit("a",80,"x"), RuleHit("b",80,"y")]), 100.0)

class TestML(unittest.TestCase):
    def test_logistic_learns(self):
        X, y = synthetic_dataset(n=200)
        Xs = [[v/5.0 if j in (0,1,2) else v for j,v in enumerate(r)] for r in X]
        m = LogisticRegression(lr=0.2, epochs=300).fit(Xs, y)
        acc = sum(1 for xi, yi in zip(Xs,y) if (m.predict_proba_one(xi)>=0.5)==bool(yi))/len(y)
        self.assertGreater(acc, 0.8)
    def test_naive_bayes(self):
        X, y = synthetic_dataset(n=200)
        nb = GaussianNaiveBayes().fit(X, y)
        fraud_f = extract_features(tx(amount=9000, country="EG", merchant_category="crypto", hour=3), [], Config())
        normal_f = extract_features(tx(amount=30), [], Config())
        self.assertGreater(nb.score_features(fraud_f), nb.score_features(normal_f))
    def test_anomaly(self):
        hist = [tx(amount=a) for a in (90,100,110,95,105)]
        self.assertGreater(AnomalyDetector().score(tx(amount=5000), hist), 50)
        self.assertEqual(AnomalyDetector().score(tx(amount=100), hist), 0.0)
    def test_ml_score_range_and_ordering(self):
        lr, nb = train_default_models(Config())
        fraud = ml_score(extract_features(tx(amount=9000, country="EG", merchant_category="crypto", hour=3), [], Config()), lr, nb)
        normal = ml_score(extract_features(tx(amount=30), [], Config()), lr, nb)
        self.assertTrue(0 <= normal <= 100 and 0 <= fraud <= 100)
        self.assertGreater(fraud, normal)
    def test_synthetic_deterministic(self):
        self.assertEqual(synthetic_dataset(n=20), synthetic_dataset(n=20))

class TestGraphScoring(unittest.TestCase):
    def test_graph_shared_device(self):
        g = EntityGraph(); g.add_transaction(tx(user_id="u1")); g.add_transaction(tx(user_id="u2"))
        score, reasons = g.linkage_risk(tx(user_id="u3"))
        self.assertGreater(score, 0); self.assertTrue(reasons)
    def test_graph_component_and_stats(self):
        g = EntityGraph(); g.add_transaction(tx())
        self.assertIn("user:u1", g.connected_component("device:d1"))
        self.assertGreater(g.stats()["nodes"], 1)
    def test_decide_thresholds(self):
        c = Config()
        self.assertEqual(decide(10,c), Decision.ALLOW)
        self.assertEqual(decide(50,c), Decision.REVIEW)
        self.assertEqual(decide(90,c), Decision.BLOCK)
    def test_fuse_bounds_and_floor(self):
        c = Config()
        self.assertTrue(0 <= fuse(0,0,0,c) <= 100)
        self.assertGreaterEqual(fuse(100,0,0,c), 95)
        self.assertGreaterEqual(fuse(0,0,0,c,device_score=100), 90)
    def test_explain(self):
        r = RiskResult(transaction_id="t", user_id="u", score=80, decision=Decision.BLOCK, reasons=["x"])
        self.assertIn("block", explain(r))

if __name__ == "__main__": unittest.main()
