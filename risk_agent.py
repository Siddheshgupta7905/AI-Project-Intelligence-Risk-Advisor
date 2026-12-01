import re
from .project_facts import facts,topics
from .agent_utils import is_closed,parse_date,norm,unique

IMPACTS={
 'event feed':('Event discovery integration may slip, leaving the student-facing feed incomplete.','Reprioritize feed integration and confirm the authentication interface.'),
 'qr scanner':('Mobile QR check-in may fail, preventing reliable attendance recording.','Fix camera permissions/rendering and test check-in on affected mobile browsers.'),
 'payment':('Unassigned payment work and external verification may delay launch if the change is approved.','Confirm phase approval, assign an owner and estimate verification lead time; defer if necessary.'),
 'staging':('Missing staging access prevents deployment and integration testing.','Provide authorized staging access and verify deployment permissions.'),
 'qa':('Late testing reduces time to detect and resolve release defects.','Restore staging access, prioritize critical test cases and reassess the release date.'),
 'email':('Reminder delivery may be unavailable if the dependency remains unresolved.','Confirm email service access and run an end-to-end reminder test.'),
 'authentication':('Authentication delays may block dependent features.','Resolve identity-provider access and verify authentication integration.'),
}

def risk_agent(documents,scope):
    tasks,rows,as_of=facts(documents);risks=[];tracked={t['topic'] for t in tasks.values() if t['topic']}
    def add(title,kind,severity,src,evidence,impact,mitigation,owner='Not recorded',status='Open'):
        risks.append(dict(title=title,risk_type=kind,severity=severity,likelihood='Observed issue' if kind=='Schedule issue' or status=='Issue' else 'Possible (evidence-based)',impact=impact,mitigation=mitigation,owner=owner,status=status,source=src,evidence=evidence))
    for t in tasks.values():
        if is_closed(t['status']):continue
        due=parse_date(t.get('Due_Date','')); overdue=bool(as_of and due and due<as_of)
        status=t['status'].lower();notes=t.get('Notes','');evidence=t['evidence'];topic=t['topic'];name=t['Task_Name']
        issue=status in {'blocked','at risk'} or overdue or bool(re.search(r'\b(?:pending|failing|unassigned|unestimated|blocked|waiting on|only \d+ days buffer)\b',notes,re.I))
        if not issue:continue
        priority=t.get('Priority','').lower();severity='High' if priority in {'critical','high'} or status=='blocked' else 'Medium'
        kind='Dependency risk' if status=='blocked' or topic in {'staging','email','payment'} else 'Schedule risk' if overdue or topic in {'event feed','qa'} else 'Quality risk' if topic=='qr scanner' else 'Delivery risk'
        impact,mitigation=IMPACTS.get(topic,(f'Incomplete {name} may affect its dependent tasks or agreed delivery date.',f'Confirm the cause of the delay in {name}, resolve dependencies and revise its completion estimate.'))
        reason= ' — completion not confirmed past planned due date' if overdue else ''
        add(name+reason,kind,severity,t['source'],evidence,impact,mitigation,t.get('Assignee','Not recorded'),'Issue' if status=='blocked' or (overdue and t['date']) else 'Open')
    for src,section,line in rows:
        low=line.lower()
        if re.search(r'\b(?:missed|behind)\b.{0,55}\bmilestone\b|\bmissed\b.{0,70}\bdeadline\b',low):
            # Keep milestone misses distinct, but not repeated mentions of the same milestone.
            m=re.search(r'milestone\s*(\d+)',low);label=f'Milestone {m.group(1)} schedule slippage' if m else 'Reported missed deadline'
            if any(r['title']==label for r in risks):continue
            add(label,'Schedule issue','High',src,line,'Planned delivery baseline has already slipped. Remaining work may compress release preparation.','Rebaseline remaining milestones and review the critical path.',status='Issue');continue
        if section=='actions' or re.search(r'\b(?:no risks|no delays|not blocked|resolved|completed|finally issued|fixed|risk register)\b',low):continue
        if topics(line)&tracked:continue
        if re.match(r'^R\d+\s*[-—–]',line,re.I):
            body=re.sub(r'^R\d+\s*[-—–]\s*','',line,flags=re.I)
            if re.search(r'(?:mitigation )?status:\s*(?:resolved|closed|mitigated)',body,re.I):continue
            kind='Schedule risk' if re.search(r'schedule|delay',body,re.I) else 'Dependency risk' if re.search(r'dependen',body,re.I) else 'Delivery risk'
            severity='High' if re.search(r'(?:impact|severity):\s*(?:high|critical)',body,re.I) else 'Medium'
            title=re.split(r'\.\s*(?:Likelihood|Impact|Mitigation status):',body,maxsplit=1,flags=re.I)[0]
            add(title,kind,severity,src,line,'The documented risk may affect the stated project capability or its delivery.','Review the documented risk with its owner and confirm a mitigation and target date.')
            continue
        if re.search(r'\b(?:blocked by|blocked on|waiting on|waiting for|overdue|may miss|threatens|cannot proceed|at risk of|behind schedule|unresolved issue|is delayed|approval is pending|prevents completion|deadline may be at risk|depends on)\b',low):
            add(line,'Delivery risk','High' if re.search(r'blocked|overdue|threatens',low) else 'Medium',src,line,'The stated impediment may prevent timely completion of the affected work.','Identify the responsible owner, remove the stated impediment and verify the revised target.')
    risks=unique(risks,'title')
    for i,r in enumerate(risks,1):r['risk_id']=f'R-{i:02d}'
    high=sum(r['severity']=='High' for r in risks)
    summary=(f'As of {as_of.isoformat()}: ' if as_of else 'Document snapshot: ')
    summary+=f'{len(risks)} distinct delivery findings ({high} high severity). '
    summary+= 'Delivery is at risk unless outstanding dependencies and schedule issues are addressed.' if high else 'No high-severity finding was established; the evidence alone does not confirm delivery readiness.'
    return {'risks':risks,'forecast_summary':summary}
