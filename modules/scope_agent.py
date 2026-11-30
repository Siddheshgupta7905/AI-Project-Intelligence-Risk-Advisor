import re
from .agent_utils import _records, _fields

def scope_agent(documents):
    scope={k:[] for k in ('goals','deliverables','milestones','timelines','responsibilities','scope_creep')}
    for src,section,line in _records(documents):
        low=line.lower(); f=_fields(line)
        if f:
            if 'added mid-sprint' in low:
                scope['scope_creep'].append({'item':f.get('Task_Name',line),'reason':'Added mid-sprint; confirm approval','source':src})
            scope['responsibilities'].append({'item':f.get('Task_Name',''),'owner':f.get('Assignee','Unknown'),'source':src})
            continue
        if 'scope change request' in low or 'added mid-sprint' in low:
            scope['scope_creep'].append({'item':line,'reason':'Explicit change request; approval and timeline impact require review','source':src})
        if 'out of scope' in section or 'scope change request' in low: continue
        if 'executive summary' in section or any(t in low for t in ('objective','designed to','project goal')):
            scope['goals'].append({'item':line,'source':src})
        if ('deliverables' in section and ':' in line) or re.match(r'^D\d+\s*[—–-]',line,re.I) or any(t in low for t in ('the system will','the platform will','must support','shall support','deliverable:')):
            scope['deliverables'].append({'item':line,'source':src,'status':'Extracted – verify'})
        if re.match(r'(?i)(milestone \d+|final launch|phase \d+|M\d+\s*[—–-])',line):
            scope['milestones'].append({'milestone':line,'source':src})
        if re.search(r'\b(?:due|deadline|target|milestone|launch|by)\b',low) and re.search(r'\b(?:week\s*\d+|20\d{2}-\d{2}-\d{2}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2})\b',line,re.I):
            scope['timelines'].append({'item':line,'source':src})
        if low.startswith('team:') or any(x in low for x in ('assigned to','responsible for','owner:')): scope['responsibilities'].append({'item':line,'source':src})
    return scope


