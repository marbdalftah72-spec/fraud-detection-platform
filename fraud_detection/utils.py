"""Utilities: ids, masking, math helpers."""
import hashlib, math, re, time, uuid

def new_id(prefix="id"):
    return f"{prefix}-{uuid.uuid4().hex[:12]}"

def now_ts():
    return int(time.time())

def mask_card(card):
    digits = re.sub(r"\D", "", str(card or ""))
    if len(digits) < 4:
        return "****"
    return "*" * (len(digits) - 4) + digits[-4:]

def mask_email(email):
    email = str(email or "")
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    return (local[:1] + "***@" + domain) if local else "***@" + domain

def fingerprint(*parts):
    return hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:32]

def clamp(value, lo=0.0, hi=100.0):
    return max(lo, min(hi, float(value)))

def sigmoid(x):
    if x < -60:
        return 0.0
    if x > 60:
        return 1.0
    return 1.0 / (1.0 + math.exp(-x))

def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0

def stdev(xs):
    xs = list(xs)
    if len(xs) < 2:
        return 0.0
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))

def percentile(xs, p):
    xs = sorted(xs)
    if not xs:
        return 0.0
    k = (len(xs) - 1) * (p / 100.0)
    f = math.floor(k); c = math.ceil(k)
    if f == c:
        return float(xs[int(k)])
    return xs[f] * (c - k) + xs[c] * (k - f)

def is_round_amount(amount):
    return float(amount) > 0 and float(amount) % 100 == 0
