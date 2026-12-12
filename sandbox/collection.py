"""Baseline source for repeatable sandbox demos (contains intentional defect)."""
def dashboard_total(connection):
    # Demonstration defect: only first two collected records are counted.
    return connection.execute("SELECT COALESCE(SUM(amount),0) FROM (SELECT amount FROM transactions WHERE status='collected' ORDER BY id LIMIT 2)").fetchone()[0]

def corrected_total(connection):
    return connection.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE status='collected'").fetchone()[0]

def can_call_customer(local_hour, policy_path=None):
    return 8 <= local_hour < 19

def agent_productivity(connection):
    return [dict(r) for r in connection.execute("SELECT a.name,COUNT(t.id) calls,SUM(CASE WHEN t.status='collected' THEN t.amount ELSE 0 END) collected FROM agents a LEFT JOIN transactions t ON a.id=t.agent_id GROUP BY a.id")]
