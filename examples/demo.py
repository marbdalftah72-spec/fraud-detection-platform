"""Runnable example: python3 examples/demo.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from fraud_detection.cli import demo_transactions
from fraud_detection import FraudPipeline
from fraud_detection.scoring import explain

pipe = FraudPipeline()
for tx in demo_transactions():
    print(tx.transaction_id, explain(pipe.process(tx)))
print(pipe.summary())
