import json, os, tempfile, unittest
from fraud_detection import FraudPipeline, FraudAPI, Transaction, Decision
from fraud_detection.config import Config
from fraud_detection.alerts import AlertManager
from fraud_detection.cases import CaseManager
from fraud_detection.exceptions import InvalidTransitionError, NotFoundError
from fraud_detection.models import RiskResult
from fraud_detection.persistence import JsonStore, SqliteStore, MemoryStore
from fraud_detection.reporting import summary, to_csv, to_json, to_html, user_risk_profile
from fraud_detection.cli import demo_transactions, main

def normal(uid="alice", amount=45.0, ts=1700000000):
    return Transaction(user_id=uid, amount=amount, country="US", home_country="US",
                       merchant="Grocery", merchant_category="retail", device_id=f"dev-{uid}",
                       ip="192.0.2.1", latitude=40.71, longitude=-74.0, timestamp=ts, hour=10)
def fraud(uid="alice", ts=1700003700):
    return Transaction(user_id=uid, amount=9800.0, country="EG", home_country="US",
                       merchant="Crypto Exchange", merchant_category="crypto", device_id="dev-x",
                       ip="203.0.113.9", latitude=30.04, longitude=31.24, timestamp=ts, hour=3)

class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.pipe = FraudPipeline()
    def test_normal_allowed(self):
        p = FraudPipeline(); p.process(normal(ts=1700000000))
        r = p.process(normal(amount=60, ts=1700003600))
        self.assertEqual(r.decision, Decision.ALLOW); self.assertLess(r.score, 40)
    def test_fraud_flagged(self):
        p = FraudPipeline(); p.process(normal()); p.process(normal(amount=60, ts=1700003600))
        r = p.process(fraud())
        self.assertIn(r.decision, (Decision.REVIEW, Decision.BLOCK)); self.assertGreaterEqual(r.score, 40)
        self.assertTrue(r.reasons); self.assertIn("rules", r.component_scores)
    def test_alert_and_case_created(self):
        p = FraudPipeline(); p.process(normal()); p.process(fraud())
        self.assertGreaterEqual(len(p.alerts.list()), 1)
        self.assertGreaterEqual(len(p.cases.list()), 1)
    def test_batch_and_summary(self):
        p = FraudPipeline(); results = p.process_batch(demo_transactions())
        self.assertEqual(len(results), 4)
        s = p.summary(); self.assertEqual(s["total"], 4); self.assertIn("block_rate", s)
    def test_process_dict_validation(self):
        p = FraudPipeline()
        with self.assertRaises(Exception): p.process_dict({"amount": 5})
        r = p.process_dict({"user_id":"u","amount":20,"country":"US","home_country":"US"})
        self.assertEqual(r.user_id, "u")
    def test_velocity_burst_flagged(self):
        p = FraudPipeline()
        results = [p.process(normal(amount=900, ts=1700000000+i*60)) for i in range(8)]
        self.assertGreater(results[-1].score, results[0].score)
    def test_shared_device_linkage(self):
        p = FraudPipeline()
        p.process(fraud(uid="bob")); r = p.process(fraud(uid="carol", ts=1700003800))
        self.assertGreater(r.component_scores["graph"], 0)

class TestAlertsCases(unittest.TestCase):
    def _result(self, score=80, tid="t1"):
        return RiskResult(transaction_id=tid, user_id="u", score=score,
                          decision=Decision.BLOCK if score>=75 else Decision.ALLOW, reasons=["r"])
    def test_alert_threshold_and_dedup(self):
        m = AlertManager(min_score=40)
        self.assertIsNone(m.maybe_create(self._result(10)))
        a = m.maybe_create(self._result(80)); self.assertIsNotNone(a)
        self.assertEqual(m.maybe_create(self._result(80)).alert_id, a.alert_id)
    def test_alert_ack_resolve(self):
        m = AlertManager(); a = m.maybe_create(self._result(90))
        self.assertEqual(m.acknowledge(a.alert_id).status, "acknowledged")
        self.assertEqual(m.resolve(a.alert_id).status, "resolved")
        with self.assertRaises(NotFoundError): m.get("nope")
    def test_case_workflow(self):
        cm = CaseManager(); case = cm.create("u", ["a1"])
        cm.transition(case.case_id, "investigating")
        cm.add_note(case.case_id, "checking"); cm.assign(case.case_id, "analyst-1")
        cm.transition(case.case_id, "confirmed_fraud"); cm.transition(case.case_id, "closed")
        self.assertEqual(cm.get(case.case_id).status.value, "closed")
        self.assertEqual(cm.get(case.case_id).notes, ["checking"])
    def test_case_invalid_transition(self):
        cm = CaseManager(); case = cm.create("u")
        with self.assertRaises(InvalidTransitionError): cm.transition(case.case_id, "confirmed_fraud")

class TestPersistenceReporting(unittest.TestCase):
    def test_sqlite_store(self):
        p = FraudPipeline(); results = p.process_batch(demo_transactions())
        store = SqliteStore()
        for tx, r in zip(demo_transactions(), results):
            store.save_transaction(tx); store.save_result(r)
        self.assertEqual(store.count("results"), 4)
        self.assertTrue(store.decision_counts()); store.close()
    def test_json_store_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "data.json"); store = JsonStore(path)
            self.assertEqual(store.load(), [])
            store.save([{"a": 1}]); self.assertEqual(store.load(), [{"a": 1}])
    def test_reporting_formats(self):
        p = FraudPipeline(); results = p.process_batch(demo_transactions())
        self.assertEqual(summary(results)["total"], 4)
        self.assertIn("transaction_id", to_csv(results))
        self.assertEqual(len(json.loads(to_json(results))), 4)
        self.assertIn("<table", to_html(results))
        self.assertGreaterEqual(user_risk_profile("alice", results)["transactions"], 2)
        self.assertEqual(user_risk_profile("nobody", results)["transactions"], 0)

class TestAPIAndCLI(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.api = FraudAPI()
    def test_health(self):
        status, body = self.api.dispatch("GET", "/health"); self.assertEqual((status, body["status"]), (200, "ok"))
    def test_score_endpoint(self):
        status, body = self.api.dispatch("POST", "/transactions/score",
            {"user_id":"u1","amount":9800,"country":"EG","home_country":"US","merchant_category":"crypto","hour":3})
        self.assertEqual(status, 200); self.assertIn(body["decision"], ("review","block","allow"))
    def test_validation_error_400(self):
        status, body = self.api.dispatch("POST", "/transactions/score", {"amount": 5})
        self.assertEqual(status, 400); self.assertTrue(body["details"])
    def test_unknown_route_404(self):
        self.assertEqual(self.api.dispatch("GET", "/nope")[0], 404)
    def test_batch_alerts_cases_report(self):
        api = FraudAPI()
        status, body = api.dispatch("POST", "/transactions/batch", {"transactions":[
            {"user_id":"a","amount":40,"country":"US","home_country":"US"},
            {"user_id":"a","amount":9800,"country":"EG","home_country":"US","merchant_category":"crypto","hour":3}]})
        self.assertEqual((status, len(body["results"])), (200, 2))
        self.assertEqual(api.dispatch("GET", "/alerts")[0], 200)
        self.assertEqual(api.dispatch("GET", "/cases")[0], 200)
        status, body = api.dispatch("GET", "/reports/summary"); self.assertEqual(body["total"], 2)
        self.assertEqual(api.dispatch("GET", "/users/a/risk")[1]["transactions"], 2)
        self.assertEqual(api.dispatch("GET", "/config")[0], 200)
    def test_case_transition_via_api(self):
        api = FraudAPI()
        api.dispatch("POST", "/transactions/score",
            {"user_id":"z","amount":9900,"country":"EG","home_country":"US","merchant_category":"crypto","hour":2})
        cases = api.dispatch("GET", "/cases")[1]["cases"]
        if cases:
            status, body = api.dispatch("POST", f"/cases/{cases[0]['case_id']}/transition", {"status":"investigating"})
            self.assertEqual(status, 200)
            status, _ = api.dispatch("POST", f"/cases/{cases[0]['case_id']}/transition", {"status":"open"})
            self.assertEqual(status, 409)
    def test_cli_demo_and_score_and_train(self):
        self.assertEqual(main(["demo"]), 0)
        self.assertEqual(main(["score", "--amount", "100"]), 0)
        self.assertEqual(main(["report", "--demo", "--format", "csv"]), 0)
        self.assertEqual(main(["train"]), 0)

if __name__ == "__main__": unittest.main()
