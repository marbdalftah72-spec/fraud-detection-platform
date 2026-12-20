import unittest
from fraud_detection.config import Config
from fraud_detection.exceptions import ConfigError, ValidationError
from fraud_detection.models import Transaction, Decision, Severity
from fraud_detection.validation import validate_transaction_data, parse_transaction
from fraud_detection.utils import mask_card, mask_email, clamp, sigmoid, percentile, is_round_amount
from fraud_detection.features import extract_features, feature_vector, summarize_history
from fraud_detection.geo import haversine_km, is_impossible_travel, required_speed_kmh
from fraud_detection.velocity import VelocityTracker
from fraud_detection.device import DeviceRegistry

class TestConfig(unittest.TestCase):
    def test_defaults_valid(self): self.assertEqual(Config().validate().block_threshold, 75.0)
    def test_bad_thresholds(self):
        with self.assertRaises(ConfigError): Config(review_threshold=80, block_threshold=75).validate()
    def test_bad_weights(self):
        with self.assertRaises(ConfigError): Config(rule_weight=0.9).validate()
    def test_from_dict_ignores_unknown(self):
        self.assertEqual(Config.from_dict({"high_amount": 100, "nope": 1}).high_amount, 100)

class TestValidation(unittest.TestCase):
    def test_valid(self): self.assertEqual(validate_transaction_data({"user_id":"u","amount":10}), [])
    def test_missing_user(self): self.assertTrue(any("user_id" in e for e in validate_transaction_data({"amount":10})))
    def test_negative_amount(self): self.assertTrue(validate_transaction_data({"user_id":"u","amount":-1}))
    def test_bad_currency(self): self.assertTrue(validate_transaction_data({"user_id":"u","amount":1,"currency":"XXX"}))
    def test_bad_hour(self): self.assertTrue(validate_transaction_data({"user_id":"u","amount":1,"hour":24}))
    def test_bad_lat(self): self.assertTrue(validate_transaction_data({"user_id":"u","amount":1,"latitude":999}))
    def test_bad_ip(self): self.assertTrue(validate_transaction_data({"user_id":"u","amount":1,"ip":"abc"}))
    def test_parse_normalizes(self):
        tx = parse_transaction({"user_id":"u","amount":5,"currency":"usd","country":"us"})
        self.assertEqual((tx.currency, tx.country), ("USD","US"))
    def test_parse_raises(self):
        with self.assertRaises(ValidationError): parse_transaction({"amount":5})

class TestUtilsFeatures(unittest.TestCase):
    def test_mask_card(self): self.assertTrue(mask_card("4111111111111111").endswith("1111"))
    def test_mask_email(self): self.assertEqual(mask_email("alice@example.com"), "a***@example.com")
    def test_clamp(self): self.assertEqual((clamp(-5), clamp(500)), (0.0, 100.0))
    def test_sigmoid(self): self.assertAlmostEqual(sigmoid(0), 0.5)
    def test_percentile(self): self.assertEqual(percentile([1,2,3,4], 50), 2.5)
    def test_round_amount(self): self.assertTrue(is_round_amount(1000)); self.assertFalse(is_round_amount(1050))
    def test_features(self):
        tx = Transaction(user_id="u", amount=100, country="EG", home_country="US", hour=3)
        f = extract_features(tx, [], Config())
        self.assertEqual(f["country_mismatch"], 1.0); self.assertEqual(f["is_night"], 1.0)
        self.assertEqual(len(feature_vector(f)), 9)
    def test_summarize_history(self):
        h = [Transaction(user_id="u", amount=10, country="US"), Transaction(user_id="u", amount=30, country="US")]
        s = summarize_history(h); self.assertEqual((s["count"], s["average"]), (2, 20.0))
    def test_severity(self):
        self.assertEqual(Severity.from_score(90), Severity.CRITICAL)
        self.assertEqual(Severity.from_score(10), Severity.LOW)

class TestGeoVelocityDevice(unittest.TestCase):
    def test_haversine_zero(self): self.assertAlmostEqual(haversine_km(40,-74,40,-74), 0.0)
    def test_haversine_ny_cairo(self): self.assertGreater(haversine_km(40.71,-74.0,30.04,31.24), 8000)
    def test_impossible_travel(self):
        a = Transaction(latitude=40.71, longitude=-74.0, timestamp=1000)
        b = Transaction(latitude=30.04, longitude=31.24, timestamp=1600)
        self.assertTrue(is_impossible_travel(a, b)); self.assertGreater(required_speed_kmh(a,b), 900)
    def test_possible_travel(self):
        a = Transaction(latitude=40.71, longitude=-74.0, timestamp=1000)
        b = Transaction(latitude=40.72, longitude=-74.01, timestamp=4600)
        self.assertFalse(is_impossible_travel(a, b))
    def test_velocity_count_and_expiry(self):
        v = VelocityTracker(3600)
        for i in range(5): v.record("u", 1000+i, 10)
        self.assertEqual(v.count("u", 1010), 5)
        self.assertEqual(v.total_amount("u", 1010), 50.0)
        self.assertEqual(v.count("u", 1000+7200), 0)
    def test_velocity_score(self):
        v = VelocityTracker(3600)
        for i in range(6): v.record("u", 1000+i)
        self.assertGreaterEqual(v.score("u", 1010, 5), 60)
    def test_device_known_and_shared(self):
        d = DeviceRegistry(); d.register("u1","dev1")
        self.assertEqual(d.risk_score("u1","dev1")[0], 0.0)
        for u in ("u2","u3","u4","u5"): d.register(u,"dev1")
        self.assertGreaterEqual(d.risk_score("u1","dev1")[0], 60)
    def test_device_blocked_and_missing(self):
        d = DeviceRegistry(); d.block("bad")
        self.assertEqual(d.risk_score("u","bad")[0], 100.0)
        self.assertGreater(d.risk_score("u","")[0], 0)

if __name__ == "__main__": unittest.main()
