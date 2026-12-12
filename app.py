"""Streamlit interface for the Autonomous AI Product & Engineering Agent."""
import json
import streamlit as st
from database import connect, seed
from agent import respond, create_conversation
from tools import FUNCTIONS, propose_code_patch, request_approval, apply_approved_patch, validate_resolution
from sandbox.collection import dashboard_total, corrected_total, agent_productivity

st.set_page_config(page_title='Autonomous AI Product & Engineering Agent',page_icon='◈',layout='wide')
st.markdown('''<style>.stApp{background:#071426;color:#e7f1ff}.stSidebar{background:#0b1c32}.stButton>button{background:#1174a8;color:white;border:0;border-radius:7px}.metric{color:#60d5e8}</style>''',unsafe_allow_html=True)
c=connect(); seed(c)
st.sidebar.title('◈ Engineering Agent')
role=st.sidebar.selectbox('Signed-in demo role',['business','engineer','pm','admin'],format_func=lambda x:{'business':'Business user','engineer':'Engineer','pm':'Product manager','admin':'Administrator'}[x])
page=st.sidebar.radio('Workspace',['Dashboard','AI Chat','Issue Tracker','PRDs and Tickets','Approvals','Audit Logs','Sandbox and Demo'])

def q(sql,args=()): return [dict(x) for x in connect().execute(sql,args)]
if page=='Dashboard':
    st.title('Engineering workspace')
    issues=q('SELECT * FROM issues'); metrics=[('Total issues',len(issues)),('Resolved',sum(x['status']=='Resolved' for x in issues)),('Pending approvals',sum(x['status']=='Awaiting approval' for x in issues)),('Escalated',sum(x['status']=='Escalated' for x in issues)),('Active tickets',len(q("SELECT * FROM tickets WHERE status='Open'")))]
    cols=st.columns(len(metrics))
    for col,(label,value) in zip(cols,metrics): col.metric(label,value)
    st.subheader('Recent activity'); st.dataframe(q('SELECT * FROM activity ORDER BY id DESC LIMIT 20'),use_container_width=True)
elif page=='AI Chat':
    st.title('Report a problem or product need')
    conversations=q('SELECT DISTINCT conversation_id FROM messages ORDER BY id DESC')
    options=['New conversation']+[r['conversation_id'] for r in conversations]
    selected=st.sidebar.selectbox('Conversation',options,key='conversation_choice')
    if selected=='New conversation':
        if 'draft_cid' not in st.session_state: st.session_state.draft_cid=create_conversation()
        st.session_state.cid=st.session_state.draft_cid
    else:
        st.session_state.pop('draft_cid',None)
        st.session_state.cid=selected
    for msg in q('SELECT * FROM messages WHERE conversation_id=? ORDER BY id',(st.session_state.cid,)):
        with st.chat_message(msg['role']): st.write(msg['content'])
    prompt=st.chat_input('Describe the problem or opportunity')
    if prompt:
        result=respond(prompt,st.session_state.cid); st.rerun()
    issue=q('SELECT * FROM issues WHERE conversation_id=? ORDER BY id DESC LIMIT 1',(st.session_state.cid,))
    if issue:
        i=issue[0]; st.caption(f"Issue #{i['id']} · {i['classification']} · confidence {i['confidence']:.0%} · {i['status']}"); st.info(i['rationale'])
        st.subheader('Agent activity'); st.dataframe(q('SELECT tool,arguments,result,error,created_at FROM audit WHERE issue_id=? ORDER BY id',(i['id'],)),use_container_width=True)
elif page=='Issue Tracker':
    st.title('Issue tracker'); rows=q('SELECT * FROM issues ORDER BY id DESC'); st.dataframe(rows,use_container_width=True)
    for i in rows:
        with st.expander(f"#{i['id']} · {i['title']} · {i['status']}"):
            st.write(i['description']); st.write('Root cause:',i['root_cause'] or 'Under investigation')
            st.write('Rationale:',i['rationale'])
            if i['status']=='Awaiting validation':
                a,b=st.columns(2)
                if a.button('Requester confirms',key=f"yes{i['id']}"): validate_resolution(i['id'],True,'Requester confirmed'); st.rerun()
                if b.button('Reopen',key=f"no{i['id']}"): validate_resolution(i['id'],False,'Requester did not confirm'); st.rerun()
            st.dataframe(q('SELECT * FROM activity WHERE issue_id=? ORDER BY id DESC',(i['id'],)),use_container_width=True)
elif page=='PRDs and Tickets':
    st.title('Product documents and engineering tickets')
    st.subheader('PRDs'); st.dataframe(q('SELECT * FROM prds ORDER BY issue_id,version'),use_container_width=True)
    st.subheader('Stakeholder requirements'); st.dataframe(q('SELECT * FROM requirements ORDER BY id'),use_container_width=True)
    st.subheader('Engineering tickets'); st.dataframe(q('SELECT * FROM tickets ORDER BY id DESC'),use_container_width=True)
    candidates=q('SELECT id,title FROM issues ORDER BY id DESC')
    if candidates:
        selected_issue=st.selectbox('Issue for ticket approval',candidates,format_func=lambda x:f"#{x['id']} · {x['title']}")
        with st.form('ticket-form'):
            ticket_title=st.text_input('Ticket title'); ticket_description=st.text_area('Ticket description')
            if st.form_submit_button('Create approved engineering ticket'):
                try:
                    if role not in ('admin','pm'): raise PermissionError('Product manager or administrator must approve the exact ticket content.')
                    import hashlib
                    fingerprint=hashlib.sha256((ticket_title+'\0'+ticket_description).encode('utf-8')).hexdigest()
                    request_approval(selected_issue['id'],'ticket',fingerprint,role)
                    ticket=FUNCTIONS['create_engineering_ticket'](selected_issue['id'],ticket_title,ticket_description)
                    st.json(ticket)
                    if ticket.get('html_url'): st.link_button('Open GitHub issue',ticket['html_url'])
                except PermissionError as exc: st.error(str(exc))
    with st.form('github-status-form'):
        issue_number=st.number_input('GitHub issue number',min_value=1,step=1)
        if st.form_submit_button('Retrieve GitHub issue status'):
            status=FUNCTIONS['get_github_issue_status'](int(issue_number))
            st.json(status)
            if status.get('html_url'): st.link_button('Open GitHub issue',status['html_url'])
elif page=='Approvals':
    st.title('Human approvals')
    rows=q("SELECT * FROM issues WHERE status='Awaiting approval' ORDER BY id")
    if not rows: st.info('No pending approvals.')
    for i in rows:
        st.subheader(f"Issue #{i['id']} · {i['title']}"); st.write(i['root_cause'])
        patch=propose_code_patch(); st.code(patch['diff'],language='diff'); st.caption('Patch fingerprint: '+patch['sha256'])
        if role not in ('engineer','admin'): st.warning('Engineer or administrator role is required for patch approval.'); continue
        if st.button('Approve exact patch and apply in sandbox',key=f"approve{i['id']}"):
            request_approval(i['id'],'patch',patch['sha256'],role)
            result=apply_approved_patch(i['id'],patch['sha256'],role)
            st.json(result)
            pr=result.get('github_pull_request',{})
            if pr.get('html_url'): st.link_button('Open GitHub pull request',pr['html_url'])
        if st.button('Reject proposal',key=f"reject{i['id']}"):
            c.execute("UPDATE issues SET status='Escalated' WHERE id=?",(i['id'],)); c.commit(); st.rerun()
elif page=='Audit Logs':
    st.title('Auditable agent actions'); st.dataframe(q('SELECT * FROM audit ORDER BY id DESC'),use_container_width=True); st.subheader('Approval history'); st.dataframe(q('SELECT * FROM approvals ORDER BY id DESC'),use_container_width=True)
elif page=='Sandbox and Demo':
    st.title('Collection management sandbox')
    x,y=st.columns(2); x.metric('Dashboard total (intentional defect)',f"{dashboard_total(c):.2f}"); y.metric('Expected collected total',f"{corrected_total(c):.2f}")
    st.subheader('Transactions'); st.dataframe(q('SELECT t.*,c.name customer,a.name agent FROM transactions t LEFT JOIN customers c ON c.id=t.customer_id LEFT JOIN agents a ON a.id=t.agent_id'),use_container_width=True)
    st.subheader('Agent productivity'); st.dataframe(agent_productivity(c),use_container_width=True)
    st.write('Calling hours: 8:00 AM–6:59 PM local time.'); st.code('python sandbox/reset.py')
    if role!='admin': st.info('Administrator role can reset sandbox or enable controlled failure injection.')
    else:
        if st.button('Reset demo database and repair code'):
            import subprocess,sys
            subprocess.run([sys.executable,'sandbox/reset.py'],check=True)
            st.success('Sandbox and baseline defect restored.'); st.rerun()
        if st.button('Record controlled failed-repair reproduction'):
            result=FUNCTIONS['reproduce_issue']('failure_injection'); st.json(result)
        if st.button('Approve demo repair with injected failing test (rollback demonstration)'):
            patch=propose_code_patch()
            cur=c.execute("INSERT INTO issues(conversation_id,title,description,classification,rationale,confidence,status,created_at,updated_at) VALUES('failure-demo','Injected repair failure','Demonstrate rollback','Bug','Controlled failure injection',1,'Awaiting approval',datetime('now'),datetime('now'))")
            c.commit(); issue_id=cur.lastrowid
            request_approval(issue_id,'patch',patch['sha256'],role)
            result=apply_approved_patch(issue_id,patch['sha256'],role,failure_injection=True)
            st.json(result)

