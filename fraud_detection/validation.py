"""Input validation."""
import re
from .exceptions import ValidationError
from .models import Transaction

CURRENCIES = {"USD","EUR","GBP","EGP","SAR","AED","JPY","CAD","AUD","INR","CHF","CNY"}
CHANNELS = {"online","pos","atm","app","phone","recurring"}

def validate_transaction_data(data):
    errors = []
    if not isinstance(data, dict):
        return ["payload must be an object"]
    if not str(data.get("user_id", "")).strip():
        errors.append("user_id is required")
    amount = data.get("amount")
    if amount is None or not isinstance(amount, (int, float)) or isinstance(amount, bool):
        errors.append("amount must be a number")
    elif amount <= 0:
        errors.append("amount must be positive")
    elif amount > 10_000_000:
        errors.append("amount exceeds maximum")
    currency = str(data.get("currency", "USD")).upper()
    if currency not in CURRENCIES:
        errors.append(f"unsupported currency: {currency}")
    for f in ("country", "home_country"):
        v = data.get(f)
        if v and not re.fullmatch(r"[A-Za-z]{2}", str(v)):
            errors.append(f"{f} must be a 2-letter code")
    hour = data.get("hour", 12)
    if not isinstance(hour, int) or isinstance(hour, bool) or not (0 <= hour <= 23):
        errors.append("hour must be an integer 0-23")
    lat, lon = data.get("latitude"), data.get("longitude")
    if lat is not None and not (-90 <= lat <= 90):
        errors.append("latitude out of range")
    if lon is not None and not (-180 <= lon <= 180):
        errors.append("longitude out of range")
    if data.get("channel", "online") not in CHANNELS:
        errors.append("unsupported channel")
    ip = data.get("ip")
    if ip and not re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", str(ip)):
        errors.append("ip must be IPv4")
    return errors

def parse_transaction(data):
    errors = validate_transaction_data(data)
    if errors:
        raise ValidationError(errors)
    tx = Transaction.from_dict(data)
    tx.currency = tx.currency.upper()
    tx.country = tx.country.upper(); tx.home_country = tx.home_country.upper()
    return tx

def validate_amount(amount):
    return isinstance(amount, (int, float)) and not isinstance(amount, bool) and amount > 0
