"""ML-style models implemented in pure Python: logistic regression,
Gaussian naive Bayes, and a z-score anomaly detector."""
import math, random
from .utils import sigmoid, mean, stdev, clamp
from .features import FEATURE_ORDER, feature_vector, extract_features

class LogisticRegression:
    def __init__(self, n_features=None, lr=0.05, epochs=300):
        self.weights = [0.0] * (n_features or len(FEATURE_ORDER))
        self.bias = 0.0; self.lr = lr; self.epochs = epochs; self.trained = False
    def predict_proba_one(self, x):
        return sigmoid(sum(w * v for w, v in zip(self.weights, x)) + self.bias)
    def fit(self, X, y):
        n = len(X)
        if not n: return self
        for _ in range(self.epochs):
            grad_w = [0.0] * len(self.weights); grad_b = 0.0
            for xi, yi in zip(X, y):
                err = self.predict_proba_one(xi) - yi
                for j in range(len(self.weights)):
                    grad_w[j] += err * xi[j]
                grad_b += err
            for j in range(len(self.weights)):
                self.weights[j] -= self.lr * grad_w[j] / n
            self.bias -= self.lr * grad_b / n
        self.trained = True; return self
    def score_features(self, features):
        return clamp(self.predict_proba_one(feature_vector(features)) * 100.0)

class GaussianNaiveBayes:
    def __init__(self):
        self.stats = {}; self.priors = {}; self.trained = False
    def fit(self, X, y):
        for label in (0, 1):
            rows = [x for x, t in zip(X, y) if t == label]
            self.priors[label] = len(rows) / max(len(X), 1)
            self.stats[label] = [(mean([r[j] for r in rows]), stdev([r[j] for r in rows]) or 1.0)
                                 for j in range(len(X[0]))] if rows else []
        self.trained = True; return self
    def predict_proba_one(self, x):
        if not self.trained: return 0.5
        logp = {}
        for label in (0, 1):
            lp = math.log(self.priors.get(label, 1e-9) + 1e-12)
            for j, (mu, sd) in enumerate(self.stats.get(label, [])):
                lp += -0.5 * math.log(2 * math.pi * sd * sd) - ((x[j] - mu) ** 2) / (2 * sd * sd)
            logp[label] = lp
        m = max(logp.values())
        e0, e1 = math.exp(logp[0] - m), math.exp(logp[1] - m)
        return e1 / (e0 + e1) if (e0 + e1) else 0.5
    def score_features(self, features):
        return clamp(self.predict_proba_one(feature_vector(features)) * 100.0)

class AnomalyDetector:
    """Z-score anomaly score against a user's own amount history."""
    def score(self, tx, history):
        amounts = [h.amount for h in (history or [])]
        if len(amounts) < 3:
            return 20.0 if tx.amount >= 5000 else 0.0
        sd = stdev(amounts); mu = mean(amounts)
        if not sd: return 0.0
        z = abs(tx.amount - mu) / sd
        return clamp((z - 1.0) * 25.0) if z > 1 else 0.0

def synthetic_dataset(n=400, seed=42, config=None):
    """Deterministic synthetic labelled feature rows for training/demo."""
    from .models import Transaction
    rng = random.Random(seed); X, y = [], []
    for i in range(n):
        fraud = i % 4 == 0
        tx = Transaction(user_id=f"u{i}", amount=rng.uniform(3000, 12000) if fraud else rng.uniform(5, 400),
                         country="EG" if fraud else "US", home_country="US",
                         merchant_category="crypto" if fraud and rng.random() < 0.7 else "retail",
                         hour=rng.choice([2, 3, 4]) if fraud else rng.randint(8, 20),
                         device_id="d1")
        X.append(feature_vector(extract_features(tx, [], config))); y.append(1 if fraud else 0)
    return X, y

_MODEL_CACHE = {}
def train_default_models(config=None):
    if "models" in _MODEL_CACHE:
        return _MODEL_CACHE["models"]
    X, y = synthetic_dataset(config=config)
    # scale log_amount-ish columns crudely for stable GD
    Xs = [[v / 5.0 if j in (0, 1, 2) else v for j, v in enumerate(row)] for row in X]
    lr_model = LogisticRegression(lr=0.2, epochs=400).fit(Xs, y)
    nb_model = GaussianNaiveBayes().fit(X, y)
    _MODEL_CACHE["models"] = (lr_model, nb_model)
    return lr_model, nb_model

def ml_score(features, lr_model, nb_model, anomaly_score=0.0):
    vec = feature_vector(features)
    scaled = [v / 5.0 if j in (0, 1, 2) else v for j, v in enumerate(vec)]
    lr_s = lr_model.predict_proba_one(scaled) * 100.0 if lr_model else 0.0
    nb_s = nb_model.score_features(features) if nb_model else 0.0
    return clamp(0.45 * lr_s + 0.35 * nb_s + 0.20 * anomaly_score)
