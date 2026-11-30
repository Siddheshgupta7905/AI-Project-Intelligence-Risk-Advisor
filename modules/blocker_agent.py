import re
from .agent_utils import _records, _fields

def blocker_agent(documents,risks):
    blockers=[]; actions=[]; decisions=[]
    for src,section,line in _records(documents):
        low=line.lower(); f=_fields(line); status=f.get('Status','').lower()
        if status in ('completed','done','closed','resolved'): continue
        if any(t in low for t in ('finally issued','completed the auth','blocker resolved')): continue
        is_decision=any(x in low for x in ('decision needed:', 'pending decision', 'decision required', 'awaiting approval'))
        if is_decision:
            decisions.append({'decision':line,'status':'Pending – verify','source':src,'evidence':line})
        is_blocked=not is_decision and (bool(re.match(r'^B\d+\s*[—–-]',line,re.I)) or status=='blocked' or any(t in low for t in ('blocked on','blocked by','waiting on','waiting for','cannot proceed','unresolved issue','still lacks','credentials pending','current bottleneck')))
        if is_blocked:
            blockers.append({'blocker':f.get('Task_Name',line),'owner':f.get('Assignee','Not specified in source'),'status':'Potential blocker – verify','source':src,'evidence':line})
        match=re.match(r'^\d+\.\s+([A-Za-z]+) to (.*)',line)
        if f or match or is_decision or re.match(r'^A\d+\s*[—–-]',line,re.I) or 'action:' in low or any(t in low for t in ('team must','need to','follow up')):
            due=re.search(r'\bby ([A-Z][a-z]+ \d{1,2})',line)
            actions.append({'action':f.get('Task_Name',line),'assignee':f.get('Assignee',match.group(1) if match else 'Not specified in source'),'priority':f.get('Priority','Medium'),'due':f.get('Due_Date',due.group(1) if due else 'Not specified in source'),'source':src,'evidence':line})
    return {'blockers':blockers,'action_items':actions,'pending_decisions':decisions}


