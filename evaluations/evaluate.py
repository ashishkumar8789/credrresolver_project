"""Deterministic evaluation runner; results report only checks actually performed."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sandbox.collection import can_call_customer
from tools import search_conflicting_requirements
import sqlite3

def evaluate():
    cases=json.loads((Path(__file__).with_name('scenarios.json')).read_text())['cases']
    db=sqlite3.connect(':memory:'); db.execute('CREATE TABLE transactions(amount REAL,status TEXT)'); db.executemany('INSERT INTO transactions VALUES(?,?)',[(100,'collected'),(75,'collected'),(125,'pending'),(50,'collected')])
    expected=db.execute("SELECT SUM(amount) FROM transactions WHERE status='collected'").fetchone()[0]
    defective=db.execute("SELECT SUM(amount) FROM (SELECT amount FROM transactions WHERE status='collected' ORDER BY rowid LIMIT 2)").fetchone()[0]
    checks={'sandbox_baseline_is_defective':defective==175 and defective!=expected,'policy_blocks_7pm':not can_call_customer(19),'policy_allows_6pm':can_call_customer(18),'scenarios_defined':len(cases)>=15}
    return {'evaluation_type':'deterministic capability checks; no live LLM evaluation','cases_defined':len(cases),'checks':checks,'passed':sum(checks.values()),'failed':len(checks)-sum(checks.values())}
if __name__=='__main__':
    result=evaluate(); Path(__file__).with_name('results.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
