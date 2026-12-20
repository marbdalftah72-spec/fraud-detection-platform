"""Persistence: in-memory, JSON file, and SQLite stores."""
import json, os, sqlite3
from collections import defaultdict

class MemoryStore:
    def __init__(self):
        self.transactions = []; self.results = []
        self.by_user = defaultdict(list)
    def save_transaction(self, tx):
        self.transactions.append(tx); self.by_user[tx.user_id].append(tx)
    def save_result(self, result): self.results.append(result)
    def history_for(self, user_id): return list(self.by_user.get(user_id, []))
    def all_results(self): return list(self.results)

class JsonStore:
    def __init__(self, path):
        self.path = path
    def save(self, records):
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(records, fh, indent=2, default=str)
    def load(self):
        if not os.path.exists(self.path): return []
        with open(self.path, encoding="utf-8") as fh:
            return json.load(fh)

class SqliteStore:
    def __init__(self, path=":memory:"):
        self.conn = sqlite3.connect(path)
        self.conn.execute("""CREATE TABLE IF NOT EXISTS results(
            transaction_id TEXT PRIMARY KEY, user_id TEXT, score REAL,
            decision TEXT, reasons TEXT, timestamp INTEGER)""")
        self.conn.execute("""CREATE TABLE IF NOT EXISTS transactions(
            transaction_id TEXT PRIMARY KEY, user_id TEXT, amount REAL,
            currency TEXT, country TEXT, merchant TEXT, timestamp INTEGER)""")
        self.conn.commit()
    def save_transaction(self, tx):
        self.conn.execute("INSERT OR REPLACE INTO transactions VALUES (?,?,?,?,?,?,?)",
            (tx.transaction_id, tx.user_id, tx.amount, tx.currency, tx.country, tx.merchant, tx.timestamp))
        self.conn.commit()
    def save_result(self, result):
        self.conn.execute("INSERT OR REPLACE INTO results VALUES (?,?,?,?,?,?)",
            (result.transaction_id, result.user_id, result.score, result.decision.value,
             json.dumps(result.reasons), result.timestamp))
        self.conn.commit()
    def results_for_user(self, user_id):
        cur = self.conn.execute("SELECT transaction_id,score,decision FROM results WHERE user_id=?", (user_id,))
        return [{"transaction_id": r[0], "score": r[1], "decision": r[2]} for r in cur.fetchall()]
    def count(self, table="results"):
        assert table in ("results", "transactions")
        return self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    def decision_counts(self):
        cur = self.conn.execute("SELECT decision, COUNT(*) FROM results GROUP BY decision")
        return {r[0]: r[1] for r in cur.fetchall()}
    def close(self): self.conn.close()
