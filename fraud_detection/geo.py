"""Geo / impossible-travel detection."""
import math

def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1); dl = math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))

def required_speed_kmh(prev_tx, tx):
    if None in (prev_tx.latitude, prev_tx.longitude, tx.latitude, tx.longitude):
        return 0.0
    dist = haversine_km(prev_tx.latitude, prev_tx.longitude, tx.latitude, tx.longitude)
    hours = abs(tx.timestamp - prev_tx.timestamp) / 3600.0
    if hours == 0:
        return float("inf") if dist > 1 else 0.0
    return dist / hours

def is_impossible_travel(prev_tx, tx, max_speed_kmh=900.0):
    return required_speed_kmh(prev_tx, tx) > max_speed_kmh

def nearest_history(tx, history):
    located = [h for h in history if h.latitude is not None]
    if not located or tx.latitude is None:
        return None
    return min(located, key=lambda h: haversine_km(h.latitude, h.longitude, tx.latitude, tx.longitude))
