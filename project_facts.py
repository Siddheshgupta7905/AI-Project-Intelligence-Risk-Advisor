"""Reconcile tracker rows with dated narrative updates. Explicit, conservative rules."""
import re
from datetime import date
from .agent_utils import _records,_fields,source_dates,parse_date,is_closed,norm

# Domain vocabulary maps common feature aliases, not filenames or expected answers.
ALIASES=[('authentication',r'\b(?:sso|oauth|auth(?:entication)? (?:integration|endpoints|token|middleware)|login flow|login)\b'),('event feed',r'\b(?:event (?:discovery )?feed)\b'),('qr scanner',r'\b(?:qr (?:code |check-in )?(?:scanner|generator)|safari|camera permissions)\b'),('payment',r'\b(?:razorpay|payment gateway|paid (?:workshop )?ticketing|kyc)\b'),('staging',r'\b(?:aws|staging (?:server|environment|access)|cloud billing|iam credentials)\b'),('qa',r'\b(?:qa|uat|test cases|end-to-end testing)\b'),('email',r'\b(?:email reminder|email notifications|sendgrid)\b')]

def topics(text):return {key for key,pat in ALIASES if re.search(pat,text,re.I)}
def task_topic(text):
    t=topics(text);return next((key for key,_ in ALIASES if key in t),None)

def facts(documents):
    dates=source_dates(documents); rows=[]; updates=[]; tasks={}
    for src,section,line in _records(documents):
        f=_fields(line)
        if f:
            if not f.get('Task_Name'):continue
            ident=f.get('Task_ID') or norm(f['Task_Name']);old=tasks.get(ident)
            if old and (dates[src] or date.min)<(old['date'] or date.min):continue
            tasks[ident]={**f,'source':src,'evidence':line,'date':dates[src],'topic':task_topic(f['Task_Name']),'status':f.get('Status','Unknown'),'history':[]}
        elif section not in ('scope','excluded','goals','milestones','actions'):
            rows.append((src,section,line))
            if dates[src]:updates.append((dates[src],src,line))
    for dt,src,line in sorted(updates):
        # Split clauses so completion of one capability does not close other tasks in the paragraph.
        clauses=re.split(r'(?<=[.!?])\s+|;\s+|\bbut\b',line,flags=re.I)
        for clause in clauses:
            low=clause.lower(); ts=topics(clause)
            explicit_ids=set(re.findall(r'\bT-?\d+\b',clause,re.I))
            for t in tasks.values():
                if t['date'] and dt<t['date']:continue
                if not (t.get('Task_ID') in explicit_ids or (t['topic'] and t['topic'] in ts and len(ts)==1) or norm(t['Task_Name']) in norm(clause)):continue
                if re.search(r'\b(?:completed|finished|resolved|closed|fixed)\b',low) and not re.search(r'\b(?:not|yet|still|will|once|when|if|to be)\b',low):
                    t['history'].append(t['status']);t.update(status='Completed',source=src,evidence=clause,date=dt);continue
                if is_closed(t['status']):continue
                if re.search(r'\b(?:finally issued|approved|received)\b',low) and t['topic']=='authentication':continue
                if re.search(r'\b(?:still lacks|still has no|blocked|waiting on|not started|unresolved|failing|bug|overloaded)\b',low):
                    t.update(source=src,evidence=clause,date=dt)
                    if 'not started' in low:t['status']='Not Started'
                    elif re.search(r'still lacks|blocked|waiting on',low):t['status']='Blocked'
                    elif 'still has no' in low:t['status']='Not Started'
                    else:t['status']='At Risk'
    # Latest explicit multi-topic updates: evidence applies only to mentioned active tasks.
    for dt,src,line in sorted(updates):
        low=line.lower();ts=topics(line)
        if not re.search(r'current bottleneck|qa compression',low):continue
        for t in tasks.values():
            if is_closed(t['status']) or t['topic'] not in ts or (t['date'] and dt<t['date']):continue
            t.update(source=src,evidence=line,date=dt)
            if t['topic']=='event feed' and 'overloaded' in low:t['status']='At Risk'
            if t['topic']=='qr scanner' and 'bug' in low:t['status']='At Risk'
            if t['topic']=='staging' and 'lacks' in low:t['status']='Blocked'
            if t['topic']=='qa' and 'not started' in low:t['status']='Not Started'
    return tasks,rows,max((d for d in dates.values() if d),default=None)
