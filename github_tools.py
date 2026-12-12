"""Optional real GitHub REST API integration; never fabricates success."""
import base64, json, urllib.request, urllib.error
from config import GITHUB_TOKEN,GITHUB_REPOSITORY,ROOT

def _request(path,payload=None):
    if not GITHUB_TOKEN or not GITHUB_REPOSITORY: return {'created':False,'source':'local','reason':'GitHub credentials/repository are not configured'}
    url='https://api.github.com/repos/'+GITHUB_REPOSITORY+'/'+path
    req=urllib.request.Request(url,data=json.dumps(payload).encode() if payload is not None else None,headers={'Authorization':'Bearer '+GITHUB_TOKEN,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json'},method='POST' if payload is not None else 'GET')
    try:
        with urllib.request.urlopen(req,timeout=10) as r: return json.loads(r.read())
    except (urllib.error.URLError,urllib.error.HTTPError) as e: return {'created':False,'error':str(e)}
def create_issue(title,body): return _request('issues',{'title':title,'body':body})
def get_issue(number): return _request('issues/'+str(number))
def create_repair_branch(issue_id):
    repo=_request('')
    if 'default_branch' not in repo: return {'created':False,'source':'local','reason':repo.get('reason',repo.get('message','Repository unavailable'))}
    base=repo['default_branch']; ref=_request('git/ref/heads/'+base)
    if 'object' not in ref: return {'created':False,'error':ref.get('message','Could not read base branch')}
    branch='agent/issue-'+str(issue_id); created=_request('git/refs',{'ref':'refs/heads/'+branch,'sha':ref['object']['sha']})
    return {'created':'ref' in created,'branch':branch,'sha':created.get('object',{}).get('sha'),'error':created.get('message')}
def commit_approved_fix(issue_id,branch=''):
    branch=branch or 'agent/issue-'+str(issue_id)
    path='contents/sandbox/collection.py'; current=_request(path+'?ref='+branch)
    if 'sha' not in current: return {'committed':False,'error':current.get('message','File/branch unavailable')}
    content=base64.b64encode((ROOT/'sandbox/collection.py').read_bytes()).decode('ascii')
    result=_request(path,{'message':'Fix approved collection dashboard total','content':content,'sha':current['sha'],'branch':branch})
    return {'committed':'commit' in result,'commit':result.get('commit',{}).get('html_url'),'error':result.get('message')}
def create_pull_request(issue_id,title,body,branch=''):
    branch=branch or 'agent/issue-'+str(issue_id)
    repo=_request(''); base=repo.get('default_branch','main')
    return _request('pulls',{'title':title,'body':body,'head':branch,'base':base})

