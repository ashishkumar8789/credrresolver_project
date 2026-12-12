"""Gemini function-calling integration with deterministic offline fallback."""
import json, uuid, time
from database import connect, seed, now, log, event
from config import GEMINI_API_KEY,GEMINI_MODEL
from prompts import SYSTEM_PROMPT
from tools import FUNCTIONS

def create_conversation(): return uuid.uuid4().hex[:12]
def save_message(cid,role,text):
    c=connect(); c.execute('INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)',(cid,role,text,now())); c.commit()
def history(cid): return [dict(r) for r in connect().execute('SELECT role,content FROM messages WHERE conversation_id=? ORDER BY id',(cid,))]

def _offline(text,cid):
    t=text.lower(); c=connect(); seed(c)
    classification='Bug'; title=text[:100]; rationale='The request describes unexpected product behavior.'; confidence=.66; status='Gathering information'
    if any(x in t for x in ['feature','need ai','would like','add ']): classification='New feature'; rationale='The request appears to ask for new capability.'
    if 'after 7' in t or '7 pm' in t:
        classification='Configuration or operational issue'; rationale='Calling-hours policy is relevant; investigate before treating this as a defect.'
        status='Investigating'
    existing=c.execute('SELECT * FROM issues WHERE conversation_id=? ORDER BY id DESC LIMIT 1',(cid,)).fetchone()
    if existing:
        issue=existing['id']
        c.execute('UPDATE issues SET description=description||?,classification=?,rationale=?,confidence=?,status=?,updated_at=? WHERE id=?',('\n\nFollow-up: '+text,classification,rationale,confidence,status,now(),issue))
    else:
        cur=c.execute('INSERT INTO issues(conversation_id,title,description,classification,rationale,confidence,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)',(cid,title,text,classification,rationale,confidence,status,now(),now())); issue=cur.lastrowid
    c.commit()
    answer='I’ve recorded this request. To investigate accurately, what outcome did you expect, what happened instead, and can you share an example or affected date?'
    if 'after 7' in t or '7 pm' in t:
        evidence=FUNCTIONS['read_company_policy'](text); log(c,issue,'read_company_policy',{'query':text},evidence)
        answer='The policy says outbound calls are allowed through 6:59 PM and prohibited from 7:00 PM. I classified this as an operational policy restriction, not a software defect. I will not bypass it. Is your concern that calls are blocked earlier than the stated limit?'
    elif any(x in t for x in ['collection dashboard','incorrect numbers','showing incorrect']):
        result=FUNCTIONS['reproduce_issue'](); log(c,issue,'reproduce_issue',{},result)
        src=FUNCTIONS['read_source_code']('sandbox/collection.py'); log(c,issue,'read_source_code',{'path':'sandbox/collection.py'},'source inspected')
        answer=f"I reproduced a dashboard mismatch in the sandbox: it reports {result['observed']:.2f}, while collected transaction rows sum to {result['expected']:.2f}. The dashboard query limits results to the first two collected transactions, omitting a later collected transaction. I can propose a minimal correction; an engineer or administrator must approve it before it is applied."
        c.execute("UPDATE issues SET classification='Bug',rationale=?,confidence=.94,status='Awaiting approval',root_cause=? WHERE id=?",('Database reproduction and source inspection confirm an omitted transaction row.','Dashboard query applies an unintended row limit.',issue)); c.commit()
    elif classification=='New feature':
        answer='I can shape this into a measurable product requirement. Which agent workflow should improve (for example, call scheduling, prioritization, or reporting), how will you measure productivity, and who should benefit?'
    c.execute('UPDATE issues SET updated_at=? WHERE id=?',(now(),issue)); c.commit(); event(c,issue,'Agent response',answer); return {'issue_id':issue,'classification':classification,'rationale':rationale,'confidence':confidence,'status':c.execute('SELECT status FROM issues WHERE id=?',(issue,)).fetchone()[0],'answer':answer,'mode':'offline'}

def respond(text,cid=None):
    cid=cid or create_conversation(); save_message(cid,'user',text)
    if not GEMINI_API_KEY: result=_offline(text,cid)
    else:
        result=_live(text,cid)
    save_message(cid,'assistant',result['answer']); return result

def _live(text,cid):
    try:
        from google import genai
        from google.genai import types
        client=genai.Client(api_key=GEMINI_API_KEY)
        # Gemini native function declarations are generated from callable names and explicit JSON schemas.
        declarations=[types.FunctionDeclaration(name='read_company_policy',description='Search internal policy evidence',parameters=types.Schema(type='OBJECT',properties={'query':types.Schema(type='STRING')})),types.FunctionDeclaration(name='search_product_documentation',description='Search product docs',parameters=types.Schema(type='OBJECT',properties={'query':types.Schema(type='STRING')})),types.FunctionDeclaration(name='search_historical_issues',description='Find similar historical issues',parameters=types.Schema(type='OBJECT',properties={'query':types.Schema(type='STRING')})),types.FunctionDeclaration(name='read_application_logs',description='Read sandbox logs'),types.FunctionDeclaration(name='reproduce_issue',description='Reproduce known issue',parameters=types.Schema(type='OBJECT',properties={'kind':types.Schema(type='STRING')})),types.FunctionDeclaration(name='inspect_sandbox_api_or_function',description='Inspect sandbox function',parameters=types.Schema(type='OBJECT',properties={'name':types.Schema(type='STRING')})),types.FunctionDeclaration(name='read_source_code',description='Read allowlisted source code',parameters=types.Schema(type='OBJECT',properties={'path':types.Schema(type='STRING')})),types.FunctionDeclaration(name='query_database',description='Run read-only SQL',parameters=types.Schema(type='OBJECT',properties={'sql':types.Schema(type='STRING')}))]
        tools=[types.Tool(function_declarations=declarations)]; transcript='\n'.join(m['role']+': '+m['content'] for m in history(cid))
        response=client.models.generate_content(model=GEMINI_MODEL,contents=SYSTEM_PROMPT+'\n\nConversation:\n'+transcript,config=types.GenerateContentConfig(tools=tools,temperature=.2))
        for _ in range(8):
            calls=[p.function_call for p in response.candidates[0].content.parts if p.function_call]
            if not calls: break
            replies=[]
            for call in calls:
                start=time.time(); args=dict(call.args or {}); fn=FUNCTIONS.get(call.name)
                try:
                    if not fn: raise ValueError('Tool is not authorized in this model session')
                    output=fn(**args); error=None
                except Exception as e: output={'error':str(e)}; error=str(e)
                c=connect(); row=c.execute('SELECT id FROM issues WHERE conversation_id=? ORDER BY id DESC LIMIT 1',(cid,)).fetchone(); log(c,row['id'] if row else None,call.name,args,output,error); replies.append(types.Part.from_function_response(name=call.name,response={'result':output,'latency_seconds':time.time()-start}))
            response=client.models.generate_content(model=GEMINI_MODEL,contents=[response.candidates[0].content,*replies],config=types.GenerateContentConfig(tools=tools,temperature=.2))
        answer=response.text or 'I need more information to continue safely.'
        c=connect(); row=c.execute('SELECT * FROM issues WHERE conversation_id=? ORDER BY id DESC LIMIT 1',(cid,)).fetchone()
        if not row:
            c.execute('INSERT INTO issues(conversation_id,title,description,classification,rationale,confidence,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)',(cid,text[:100],text,'Bug','Provisional; agent response pending classification review',.5,'Gathering information',now(),now())); c.commit(); row=c.execute('SELECT * FROM issues WHERE id=last_insert_rowid()').fetchone()
        return {'issue_id':row['id'],'classification':row['classification'],'rationale':row['rationale'],'confidence':row['confidence'],'status':row['status'],'answer':answer,'mode':'gemini'}
    except Exception as exc:
        result=_offline(text,cid); result['answer']+=' (Gemini unavailable: '+str(exc)+')'; result['mode']='offline-fallback'; return result

