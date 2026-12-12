"""Allowlisted, bounded demo tools. No arbitrary shell or generated code execution."""
import json, re, difflib, hashlib, subprocess, sys
from pathlib import Path
from database import connect, log, event, now
from config import ROOT, MAX_REPAIR_ATTEMPTS
from sandbox.collection import dashboard_total, corrected_total

ALLOWED_FILES={'sandbox/collection.py','sandbox/calling.py','sandbox/reporting.py','app.py','agent.py','database.py'}
PATCHES={
 'collection_total':("    # Demonstration defect: only first two collected records are counted.\n    return connection.execute(\"SELECT COALESCE(SUM(amount),0) FROM (SELECT amount FROM transactions WHERE status='collected' ORDER BY id LIMIT 2)\").fetchone()[0]", "    return connection.execute(\"SELECT COALESCE(SUM(amount),0) FROM transactions WHERE status='collected'\").fetchone()[0]")
}

def read_source_code(path):
    if path not in ALLOWED_FILES: raise ValueError('Path is not allowlisted')
    return (ROOT/path).read_text(encoding='utf-8')
def read_application_logs(): return (ROOT/'sandbox/application.log').read_text(encoding='utf-8')
def query_database(sql):
    if not re.match(r'^\s*(SELECT|PRAGMA)\b',sql,re.I): raise ValueError('Read-only SQL only')
    c=connect(); c.execute('PRAGMA query_only=ON'); return [dict(x) for x in c.execute(sql).fetchmany(100)]
def inspect_sandbox_api_or_function(name):
    if name not in {'dashboard_total','can_call_customer','agent_productivity'}: raise ValueError('Unknown function')
    p='sandbox/collection.py'; return {'name':name,'source':read_source_code(p)}
def reproduce_issue(kind='collection_total'):
    c=connect()
    if kind=='collection_total': return {'observed':dashboard_total(c),'expected':corrected_total(c),'reproduced':dashboard_total(c)!=corrected_total(c)}
    if kind=='failure_injection': return {'injected':True,'message':'Controlled failing-repair scenario: expected total is deliberately incremented in acceptance check.'}
    return {'reproduced':False,'detail':'No reproducer registered for this issue.'}
def _knowledge(filename,query):
    obj=json.loads((ROOT/'knowledge'/filename).read_text(encoding='utf-8')); docs=obj.get('documents',[])
    return sorted(docs,key=lambda d:difflib.SequenceMatcher(None,query.lower(),(d['title']+' '+d['text']).lower()).ratio(),reverse=True)[:3]
def read_company_policy(query=''): return _knowledge('policies.json',query)
def search_product_documentation(query): return _knowledge('product_docs.json',query)
def search_historical_issues(query): return _knowledge('historical_issues.json',query)
def propose_code_patch(kind='collection_total'):
    old,new=PATCHES[kind]; return {'kind':kind,'diff':f'--- a/sandbox/collection.py\n+++ b/sandbox/collection.py\n@@\n-{old}\n+{new}','sha256':hashlib.sha256((old+'\0'+new).encode()).hexdigest()}
def request_approval(issue_id, action, artifact_hash, user):
    c=connect(); role={'admin':'Administrator','engineer':'Engineer','pm':'Product manager','business':'Business user'}.get(user)
    allowed={'patch':{'Administrator','Engineer'},'prd':{'Administrator','Product manager'},'policy':{'Administrator'},'conflict':{'Administrator','Product manager'},'ticket':{'Administrator','Product manager'}}
    if role not in allowed.get(action,set()): raise PermissionError('This role cannot approve that action')
    c.execute('INSERT INTO approvals(issue_id,action,artifact_hash,approved_by,decision,created_at) VALUES(?,?,?,?,?,?)',(issue_id,action,artifact_hash,user,'approved',now())); c.commit(); return {'approved':True,'hash':artifact_hash}
def apply_approved_patch(issue_id,artifact_hash,user='engineer',failure_injection=False):
    c=connect(); a=c.execute("SELECT * FROM approvals WHERE issue_id=? AND action='patch' AND artifact_hash=? AND decision='approved' ORDER BY id DESC LIMIT 1",(issue_id,artifact_hash)).fetchone()
    if not a: raise PermissionError('Matching human approval required')
    path=ROOT/'sandbox/collection.py'; original=path.read_text(encoding='utf-8'); old,new=PATCHES['collection_total']
    if old not in original: return {'applied':False,'reason':'Patch context no longer matches'}
    path.write_text(original.replace(old,new,1),encoding='utf-8')
    result=run_tests(failure_injection=failure_injection)
    if not result['passed']:
        path.write_text(original,encoding='utf-8'); c.execute("UPDATE issues SET status='Escalated',updated_at=? WHERE id=?",(now(),issue_id)); c.commit()
        return {'applied':False,'rolled_back':True,'test_result':result,'status':'Escalated'}
    c.execute("UPDATE issues SET status='Awaiting validation',updated_at=? WHERE id=?",(now(),issue_id)); c.commit()
    outcome={'applied':True,'test_result':result,'status':'Awaiting validation'}
    from config import GITHUB_TOKEN,GITHUB_REPOSITORY
    if GITHUB_TOKEN and GITHUB_REPOSITORY:
        from github_tools import create_repair_branch,commit_approved_fix,create_pull_request
        branch=create_repair_branch(issue_id); log(c,issue_id,'create_repair_branch',{'issue_id':issue_id},branch)
        outcome['github_branch']=branch
        if branch.get('created'):
            commit=commit_approved_fix(issue_id,branch['branch']); log(c,issue_id,'commit_approved_fix',{'branch':branch['branch']},commit); outcome['github_commit']=commit
            if commit.get('committed'):
                pr=create_pull_request(issue_id,'Fix: '+(c.execute('SELECT title FROM issues WHERE id=?',(issue_id,)).fetchone()[0]),'Approved sandbox fix; tests passed locally. Human review required before merge.',branch['branch'])
                log(c,issue_id,'create_pull_request',{'branch':branch['branch']},pr); outcome['github_pull_request']=pr
    return outcome
def run_tests(failure_injection=False):
    c=connect(); actual=corrected_total(c); expected=actual+1 if failure_injection else 225
    passed=actual==expected
    return {'passed':passed,'output':f'collection total: expected {expected}, got {actual}; '+('PASS' if passed else 'FAIL'),'observed':actual}
def rollback_patch(issue_id=None): return {'rolled_back':True,'detail':'Rollback is automatic on failed patch; use reset script to restore demo code.'}
def create_pull_request(issue_id,title,body):
    from github_tools import create_pull_request as gh_pr
    result=gh_pr(issue_id,title,body); c=connect(); log(c,issue_id,'create_pull_request',{'title':title},result); return result
def get_github_issue_status(issue_number,issue_id=None):
    from github_tools import get_issue
    result=get_issue(issue_number)
    if issue_id is not None: log(connect(),issue_id,'get_github_issue_status',{'issue_number':issue_number},result)
    return {'number':result.get('number'),'state':result.get('state'),'html_url':result.get('html_url'),'error':result.get('error',result.get('message'))}
def create_engineering_ticket(issue_id,title,description,priority='Normal'):
    artifact_hash=hashlib.sha256((title+'\0'+description).encode('utf-8')).hexdigest()
    c=connect(); approval=c.execute("SELECT 1 FROM approvals WHERE issue_id=? AND action='ticket' AND artifact_hash=? AND decision='approved' ORDER BY id DESC LIMIT 1",(issue_id,artifact_hash)).fetchone()
    if not approval: raise PermissionError('Product manager or administrator approval required before ticket creation')
    cur=c.execute('INSERT INTO tickets(issue_id,title,description,status,created_at) VALUES(?,?,? ,?,?)',(issue_id,title,description,'Open',now())); c.commit(); ticket_id=cur.lastrowid
    from config import GITHUB_TOKEN,GITHUB_REPOSITORY
    result={'id':ticket_id,'source':'local'}
    if GITHUB_TOKEN and GITHUB_REPOSITORY:
        from github_tools import create_issue
        remote=create_issue(title,description); result=remote; result['source']='github' if result.get('number') else 'local'; result.setdefault('id',ticket_id)
        if result['source']=='local': result['reason']=remote.get('reason',remote.get('error','GitHub issue unavailable'))
    log(c,issue_id,'create_engineering_ticket',{'title':title,'priority':priority},result); return result
def update_issue_status(issue_id,status):
    allowed={'Reported','Gathering information','Investigating','Awaiting approval','Repairing','Testing','In progress','Blocked','Awaiting validation','Resolved','Escalated','Reopened'}
    if status not in allowed: raise ValueError('Invalid status')
    c=connect(); c.execute('UPDATE issues SET status=?,updated_at=? WHERE id=?',(status,now(),issue_id)); c.commit(); return {'updated':True,'status':status}
def escalate_issue(issue_id,reason): return update_issue_status(issue_id,'Escalated')|{'reason':reason}
def create_prd(issue_id,content):
    c=connect(); v=c.execute('SELECT COALESCE(MAX(version),0)+1 FROM prds WHERE issue_id=?',(issue_id,)).fetchone()[0]; c.execute('INSERT INTO prds(issue_id,version,content,status,created_at) VALUES(?,?,?,?,?)',(issue_id,v,json.dumps(content), 'Draft',now())); c.commit(); return {'id':c.execute('SELECT last_insert_rowid()').fetchone()[0],'version':v,'content':content}
def retrieve_prd(issue_id): return [dict(r) for r in connect().execute('SELECT * FROM prds WHERE issue_id=? ORDER BY version',(issue_id,))]
def search_conflicting_requirements(issue_id,stakeholder,text):
    c=connect(); rows=c.execute('SELECT * FROM requirements WHERE issue_id=?',(issue_id,)).fetchall(); c.execute('INSERT INTO requirements(issue_id,stakeholder,text,created_at) VALUES(?,?,?,?)',(issue_id,stakeholder,text,now())); c.commit()
    opposites=(('automatic','manual'),('automatically','manually'),('always','never'),('allow','prohibit'))
    conflict=next((a for a in rows for pair in opposites for x,y in [pair] if (x in a['text'].lower() and y in text.lower()) or (y in a['text'].lower() and x in text.lower())),None)
    return {'conflict':bool(conflict),'existing':[dict(r) for r in rows],'new':text,'decision_required':bool(conflict)}
def record_feedback(issue_id,text):
    c=connect(); c.execute('INSERT INTO feedback(issue_id,text,created_at) VALUES(?,?,?)',(issue_id,text,now())); c.commit(); return {'recorded':True}
def validate_resolution(issue_id,accepted,detail=''):
    return update_issue_status(issue_id,'Resolved' if accepted else 'Reopened')|{'detail':detail}

FUNCTIONS={name:globals()[name] for name in ['read_source_code','read_application_logs','query_database','inspect_sandbox_api_or_function','reproduce_issue','read_company_policy','search_product_documentation','search_historical_issues','propose_code_patch','request_approval','apply_approved_patch','run_tests','rollback_patch','create_pull_request','create_engineering_ticket','get_github_issue_status','update_issue_status','escalate_issue','create_prd','retrieve_prd','search_conflicting_requirements','record_feedback','validate_resolution']}

