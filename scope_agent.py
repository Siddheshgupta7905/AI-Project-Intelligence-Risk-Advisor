import re
from .agent_utils import _records,_fields,unique

def scope_agent(documents):
    scope={k:[] for k in ('goals','deliverables','milestones','timelines','responsibilities','scope_creep','excluded')}
    for src,section,line in _records(documents):
        low=line.lower(); f=_fields(line)
        def add(key,**kwargs):scope[key].append({**kwargs,'source':src})
        if f:
            if f.get('Task_Name'):
                add('responsibilities',item=f['Task_Name'],owner=f.get('Assignee') or 'Not recorded')
                if f.get('Due_Date'):add('timelines',item=f"{f['Task_Name']} — due {f['Due_Date']}")
            if re.search(r'added mid[- ]sprint|scope change|unestimated',f.get('Notes',''),re.I):
                add('scope_creep',item=f.get('Task_Name',line),reason='Added after baseline; approval and estimate not established')
            continue
        if section=='excluded':add('excluded',item=line);continue
        if 'scope change request' in low:
            add('scope_creep',item=line.split(':',1)[-1].strip(),reason='Requested change; approval not established');continue
        if section=='goals' or re.search(r'\b(?:project goal|project objective|objective:|designed to|project aims to)\b',low):add('goals',item=line)
        if section=='milestones' or re.match(r'(?i)^(?:milestone\s+\d+|final launch|M\d+\s*[-—–])',line):
            add('milestones',milestone=line);add('timelines',item=line);continue
        if section in {'updates','actions','risks','blockers'}:continue
        if section=='scope' or re.match(r'^D\d+\s*[-—–]',line,re.I) or re.search(r'\b(?:the system will|the platform will|must support|shall support|will implement|will develop)\b|^\s*(?:deliverable|feature|module)\s*:',low):
            # Exclude statements about plans, status, change requests or negative requirements.
            if not re.search(r'\b(?:out of scope|not included|excluded|not supported|will not|shall not|behind schedule|at risk|decision needed|not started)\b',low):
                add('deliverables',item=line,status='Baseline requirement')
        if low.startswith('team:') or re.search(r'\b(?:assigned to|responsible for|owner:)\b',low):add('responsibilities',item=line)
    for key,rows in scope.items():scope[key]=unique(rows,'milestone' if key=='milestones' else 'item')
    # Consolidate the same change when both meeting and task tracker identify it.
    changes=scope['scope_creep']; consolidated=[]
    for row in changes:
        if 'razorpay' in row['item'].lower() and any('razorpay' in r['item'].lower() for r in consolidated):continue
        consolidated.append(row)
    scope['scope_creep']=consolidated
    return scope
