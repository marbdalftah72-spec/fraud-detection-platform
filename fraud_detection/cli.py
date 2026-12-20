"""Command-line interface: demo | score | report | train."""
import argparse, json, sys
from .pipeline import FraudPipeline
from .models import Transaction
from .scoring import explain
from .reporting import to_csv, to_html
from .ml import synthetic_dataset, train_default_models, LogisticRegression

def demo_transactions():
    base = 1700000000
    return [
        Transaction(transaction_id="tx-normal-1", user_id="alice", amount=42.50, country="US",
                    home_country="US", merchant="Grocery", merchant_category="retail",
                    device_id="dev-alice", ip="192.0.2.1", latitude=40.71, longitude=-74.0,
                    timestamp=base, hour=10),
        Transaction(transaction_id="tx-normal-2", user_id="alice", amount=68.0, country="US",
                    home_country="US", merchant="Bookstore", merchant_category="retail",
                    device_id="dev-alice", ip="192.0.2.1", latitude=40.72, longitude=-74.01,
                    timestamp=base + 3600, hour=11),
        Transaction(transaction_id="tx-fraud-1", user_id="alice", amount=9800.0, country="EG",
                    home_country="US", merchant="Crypto Exchange", merchant_category="crypto",
                    device_id="dev-unknown", ip="203.0.113.9", latitude=30.04, longitude=31.24,
                    timestamp=base + 3700, hour=3),
        Transaction(transaction_id="tx-fraud-2", user_id="bob", amount=7500.0, country="EG",
                    home_country="GB", merchant="Gift Cards Ltd", merchant_category="gift_cards",
                    device_id="dev-unknown", ip="203.0.113.9", latitude=30.05, longitude=31.25,
                    timestamp=base + 3800, hour=2),
    ]

def main(argv=None):
    parser = argparse.ArgumentParser(prog="fraud-detection", description="Fraud Detection Platform CLI")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("demo", help="run demo transactions")
    p_score = sub.add_parser("score", help="score one transaction")
    p_score.add_argument("--user", default="user-1"); p_score.add_argument("--amount", type=float, required=True)
    p_score.add_argument("--country", default="US"); p_score.add_argument("--home-country", default="US")
    p_score.add_argument("--merchant", default="Store"); p_score.add_argument("--category", default="retail")
    p_score.add_argument("--hour", type=int, default=12); p_score.add_argument("--device", default="dev-1")
    p_report = sub.add_parser("report", help="summary report")
    p_report.add_argument("--demo", action="store_true"); p_report.add_argument("--format", choices=["json","csv","html"], default="json")
    sub.add_parser("train", help="train models on synthetic data and report accuracy")
    args = parser.parse_args(argv)
    pipe = FraudPipeline()
    if args.command in (None, "demo"):
        for tx in demo_transactions():
            result = pipe.process(tx)
            print(f"{tx.transaction_id}: {explain(result)}")
        print(json.dumps(pipe.summary(), indent=2, default=str))
        return 0
    if args.command == "score":
        tx = Transaction(user_id=args.user, amount=args.amount, country=args.country,
                         home_country=args.home_country, merchant=args.merchant,
                         merchant_category=args.category, hour=args.hour, device_id=args.device)
        print(json.dumps(pipe.process(tx).to_dict(), indent=2))
        return 0
    if args.command == "report":
        results = pipe.process_batch(demo_transactions()) if args.demo else []
        if args.format == "csv": print(to_csv(results))
        elif args.format == "html": print(to_html(results))
        else: print(json.dumps(pipe.summary(), indent=2, default=str))
        return 0
    if args.command == "train":
        X, y = synthetic_dataset(n=400)
        Xs = [[v / 5.0 if j in (0, 1, 2) else v for j, v in enumerate(row)] for row in X]
        model = LogisticRegression(lr=0.2, epochs=400).fit(Xs, y)
        correct = sum(1 for xi, yi in zip(Xs, y) if (model.predict_proba_one(xi) >= 0.5) == bool(yi))
        print(json.dumps({"samples": len(y), "training_accuracy": correct / len(y)}))
        return 0
    parser.print_help(); return 2

if __name__ == "__main__":
    sys.exit(main())
