"""Feature engineering."""
import math
from .utils import mean, stdev, is_round_amount

def extract_features(tx, history=None, config=None):
    history = history or []
    amounts = [h.amount for h in history]
    avg = mean(amounts); sd = stdev(amounts)
    return {
        "amount": float(tx.amount),
        "log_amount": math.log1p(max(tx.amount, 0)),
        "amount_vs_avg": (tx.amount / avg) if avg else 1.0,
        "amount_zscore": ((tx.amount - avg) / sd) if sd else 0.0,
        "is_round_amount": 1.0 if is_round_amount(tx.amount) else 0.0,
        "is_night": 1.0 if tx.hour < 5 or tx.hour >= 23 else 0.0,
        "hour": float(tx.hour),
        "country_mismatch": 1.0 if tx.country and tx.home_country and tx.country != tx.home_country else 0.0,
        "history_count": float(len(history)),
        "is_new_user": 1.0 if not history else 0.0,
        "risky_category": 1.0 if config and tx.merchant_category in config.risky_categories else 0.0,
        "online_channel": 1.0 if tx.channel in ("online", "app") else 0.0,
        "has_device": 1.0 if tx.device_id else 0.0,
        "has_geo": 1.0 if tx.latitude is not None and tx.longitude is not None else 0.0,
    }

FEATURE_ORDER = ["log_amount","amount_vs_avg","amount_zscore","is_round_amount","is_night",
                 "country_mismatch","is_new_user","risky_category","online_channel"]

def feature_vector(features):
    return [float(features.get(k, 0.0)) for k in FEATURE_ORDER]

def summarize_history(history):
    amounts = [h.amount for h in history]
    return {"count": len(history), "total": sum(amounts), "average": mean(amounts),
            "max": max(amounts) if amounts else 0.0,
            "countries": sorted({h.country for h in history if h.country}),
            "devices": sorted({h.device_id for h in history if h.device_id}),
            "merchants": sorted({h.merchant for h in history if h.merchant})}
