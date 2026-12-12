import tempfile
import hashlib
from pathlib import Path
import database
from sandbox.collection import dashboard_total, corrected_total, can_call_customer
from tools import search_conflicting_requirements, request_approval, apply_approved_patch, propose_code_patch, create_engineering_ticket

def test_sandbox_defect_is_reproducible():
    with tempfile.TemporaryDirectory() as d:
        c=database.connect(Path(d)/'db.sqlite'); database.seed(c)
        assert dashboard_total(c)==175
        assert corrected_total(c)==225
        c.close()

def test_policy_boundary():
    assert can_call_customer(18) and not can_call_customer(19)

def test_role_enforcement_and_conflict():
    with tempfile.TemporaryDirectory() as d:
        old=database.DB_PATH; database.DB_PATH=Path(d)/'db.sqlite'
        c=database.connect()
        try:
            assert search_conflicting_requirements(1,'A','Approve transactions automatically')['conflict'] is False
            assert search_conflicting_requirements(1,'B','Require manual approval for all transactions')['conflict'] is True
            try: request_approval(1,'patch',propose_code_patch()['sha256'],'business')
            except PermissionError: pass
            else: assert False,'business user must not approve patches'
        finally:
            c.close()
            database.DB_PATH=old

def test_ticket_requires_exact_pm_approval():
    with tempfile.TemporaryDirectory() as d:
        old=database.DB_PATH; database.DB_PATH=Path(d)/'db.sqlite'; c=database.connect()
        c.execute("INSERT INTO issues(conversation_id,title,description,classification,rationale,confidence,status,created_at,updated_at) VALUES('x','t','d','Feature','r',.8,'Reported','now','now')"); c.commit()
        try:
            try: create_engineering_ticket(1,'Export report','CSV format')
            except PermissionError: pass
            else: assert False,'ticket creation must require approval'
            fingerprint=hashlib.sha256(b'Export report\0CSV format').hexdigest()
            request_approval(1,'ticket',fingerprint,'pm')
            result=create_engineering_ticket(1,'Export report','CSV format')
            assert result['source']=='local' and result['id']
            try: create_engineering_ticket(1,'Changed title','CSV format')
            except PermissionError: pass
            else: assert False,'approval must be bound to exact content'
        finally:
            c.close(); database.DB_PATH=old

def test_audit_redacts_credential_fields_and_tokens():
    safe=database._redact({'GITHUB_TOKEN':'ghp_'+'x'*30,'detail':'AIza'+'A'*35})
    assert safe['GITHUB_TOKEN']=='[REDACTED]'
    assert safe['detail']=='[REDACTED]'

