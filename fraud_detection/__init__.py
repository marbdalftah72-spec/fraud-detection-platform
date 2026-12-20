"""Fraud Detection Platform — stdlib-only."""
from .config import Config
from .models import Transaction, RiskResult, Alert, Case, Decision, Severity, CaseStatus
from .pipeline import FraudPipeline
from .api import FraudAPI
from .exceptions import FraudError, ValidationError, NotFoundError

__version__ = "1.0.0"
__all__ = ["Config", "Transaction", "RiskResult", "Alert", "Case", "Decision",
           "Severity", "CaseStatus", "FraudPipeline", "FraudAPI",
           "FraudError", "ValidationError", "NotFoundError", "__version__"]
