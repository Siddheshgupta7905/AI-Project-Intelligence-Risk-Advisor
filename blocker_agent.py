import re
from .project_facts import facts,topics
from .agent_utils import _records,is_closed,unique,parse_date

def blocker_agent(documents,risks):
    tasks,rows,as_of=facts(documents);blockers=[];actions=[];decisions=[]
    closed_topics={t['topic'] for t in tasks.values() if is_closed(t['status']) and t['topic']}
    for t in tasks.values():
        if is_closed(t['status']):continue
        topic=t['topic'];name=t['Task_Name'];status=t['status'].lower();notes=t.get('Notes','');ev=t['evidence'];owner=t.get('Assignee') or 'Not recorded';src=t['source'];due=t.get('Due_Date') or 'Not recorded'
        reason=''
        if status=='blocked':reason=ev if not ev.startswith('Record ->') else notes
        elif topic=='email' and 'pending' in notes.lower():reason=notes
        elif topic=='payment' and (owner.lower()=='unassigned' or 'no assigned' in ev.lower()):reason='No assigned developer; payment scope and verification unresolved.'
        # QA and staging are separate tasks but share one root access blocker; avoid double counting.
        if reason:blockers.append(dict(blocker=name+' — '+reason,owner=owner,status='Conditional — scope decision pending' if topic=='payment' and 'unassigned' in owner.lower() else 'Open',source=src,evidence=ev,task_id=t.get('Task_ID','')))
        if status in {'blocked','at risk','not started','in progress'}:
            actions.append(dict(action=('Confirm phase approval and assign developer for '+name if topic=='payment' and owner.lower()=='unassigned' else 'Complete '+name),assignee=owner,priority=t.get('Priority','Not recorded'),due=due,status=t['status'],source=src,evidence=ev,task_id=t.get('Task_ID','')))
    for src,section,line in _records(documents):
        if re.match(r'^B\d+\s*[-—–]',line,re.I):
            text=re.sub(r'^B\d+\s*[-—–]\s*','',line,flags=re.I)
            if re.search(r'pending decision:',text,re.I):
                decisions.append(dict(decision=re.split(r'pending decision:\s*',text,maxsplit=1,flags=re.I)[-1],status='Pending — no decision recorded',source=src,evidence=line));continue
            if re.search(r'status:\s*(?:resolved|closed|completed)',text,re.I):continue
            m=re.search(r'Owner:\s*([^.;]+)',text,re.I)
            blockers.append(dict(blocker=re.split(r'\.\s*(?:Owner|Target|Status):',text,maxsplit=1,flags=re.I)[0],owner=m.group(1).strip() if m else 'Not recorded',status='Open',source=src,evidence=line));continue
        if section!='actions' and not re.match(r'^A\d+\s*[-—–]',line,re.I) and not re.search(r'\b(?:decision (?:needed|required)|approval is pending|must complete)\b|^(?:[A-Za-z]+ )+(?:developer|tester):',line,re.I):continue
        text=re.sub(r'^\s*\d+[.)]\s+|^A\d+\s*[-—–]\s*','',line,flags=re.I)
        if re.search(r'\b(?:decision (?:needed|required)|approval is pending)\b',text,re.I):
            decisions.append(dict(decision=text.split(':',1)[-1].strip(),status='Pending — no decision recorded',source=src,evidence=line));continue
        m=re.match(r'([A-Z][\w.-]*(?:\s+[A-Za-z][\w.-]*){0,3})\s+(?:to|must)\s+(.+)',text) or re.match(r'((?:[A-Za-z]+ )+(?:developer|tester)):\s*(.+)',text,re.I)
        if not m:
            if re.match(r'^A\d+',line,re.I):actions.append(dict(action=text,assignee='Not recorded',priority='Not recorded',due='Not recorded',status='Pending',source=src,evidence=line))
            continue
        owner,task=m.groups();ts=topics(task)
        # The historical SSO follow-up/mocking actions are no longer needed once authentication is complete.
        if 'authentication' in closed_topics and 'authentication' in ts and re.search(r'follow up|mock|credentials',task,re.I):continue
        # A recorded setup task already covers the meeting's staging action; enrich it instead of duplicating.
        if 'staging' in ts:
            existing=next((a for a in actions if 'staging' in topics(a['action'])),None)
            if existing:
                existing['action']=task.rstrip('.');existing['meeting_source']=src;existing['meeting_evidence']=line
                dep=re.search(r'once ([A-Z][a-z]+) shares (.+)',task)
                if dep:actions.append(dict(action='Provide '+dep.group(2).rstrip('.')+' to '+owner,assignee=dep.group(1),priority='Not recorded',due='Not recorded',status='Pending dependency — proposed action',source=src,evidence=line))
                continue
        due=re.search(r'\bby\s+([A-Za-z]+\s+\d{1,2}(?:,?\s+\d{4})?|\d{4}-\d{2}-\d{2})',task)
        actions.append(dict(action=task.rstrip('.'),assignee=owner,priority='Not recorded',due=due.group(1) if due else 'Not recorded',status='Pending — completion not recorded',source=src,evidence=line))
    # Free-text blockers not represented in the task tracker.
    tracked={t['topic'] for t in tasks.values() if t['topic']}
    for src,section,line in rows:
        if topics(line)&tracked or re.search(r'\b(?:resolved|completed|not blocked|no blockers)\b',line,re.I):continue
        if re.search(r'\b(?:blocked by|blocked on|cannot proceed|still lacks|waiting on|prevents completion|approval is pending)\b',line,re.I):
            m=re.match(r'([A-Z][a-z]+(?: [A-Z][a-z]+)?) (?:is |remains )?blocked',line)
            blockers.append(dict(blocker=line,owner=m.group(1) if m else 'Not recorded',status='Open',source=src,evidence=line))
    return {'blockers':unique(blockers,'blocker'),'action_items':unique(actions,'action'),'pending_decisions':unique(decisions,'decision')}
