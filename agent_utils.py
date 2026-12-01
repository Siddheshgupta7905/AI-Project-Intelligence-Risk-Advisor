"""Shared document structure and evidence utilities. No model or network calls."""
import re
from datetime import datetime, date

HEADINGS={
 'scope':r'(?:core\s+)?(?:deliverables(?:\s*&\s*scope)?|(?:in[- ]scope|project scope)(?:\s*&\s*deliverables)?|functional requirements|features|requirements|in scope)',
 'excluded':r'(?:out[- ]of[- ]scope|excluded(?: features)?|exclusions|non[- ]goals)(?:\s*\([^)]*\))?',
 'goals':r'(?:executive summary|(?:project )?(?:goals|objectives)|project overview)',
 'milestones':r'(?:milestone(?:s| timeline)?|timeline|schedule)',
 'actions':r'(?:action items(?:\s*&\s*pending decisions)?|pending decisions|actions)',
 'updates':r'(?:key updates|discussion summary|overall status(?:\s*:.*)?|progress updates|status update)',
 'risks':r'(?:risks|risk register|project risks)',
 'blockers':r'(?:blockers|issues|dependencies)',
}

def heading(line):
    s=re.sub(r'^\s*(?:\d+[.)]\s+|#+\s*)','',line).strip().rstrip(':').strip()
    for section,pat in HEADINGS.items():
        if re.fullmatch(pat,s,re.I):return section
    if s.isupper() and len(s)>3 and not re.match(r'^[ABMRTD]\d+\b',s):return 'other'
    return None

def _records(documents):
    for doc in documents:
        section=''; lines=[]
        for raw in doc['text'].replace('\\n','\n').splitlines():
            line=raw.strip().strip('•').strip()
            if not line or re.fullmatch(r'\[(?:Page|Table|Worksheet:).*\]',line):continue
            # Only PDF line wraps are joined; headings and starts of records remain distinct.
            if doc['source_file'].lower().endswith('.pdf') and lines and not heading(line) and not heading(lines[-1]) and not re.match(r'^(?:\d+[.)]\s|[ABMRTD]\d+\s*[-–—]|[\w][^:]{0,100}:|Final Launch\b|Milestone\s+\d+)',line,re.I) and not lines[-1].endswith(('.',':','?','!')):
                lines[-1]+=' '+line
            else:lines.append(line)
        for raw in lines:
            h=heading(raw)
            if h:section=h;continue
            line=re.sub(r'^\s*[-*•]\s+','',raw).strip()
            if line:yield doc['source_file'],section,line

def _fields(line):
    if not line.startswith('Record -> '):return {}
    raw=dict(re.findall(r'(?:^Record -> |; )([^;:]+): (.*?)(?=; [^;:]+: |$)',line))
    aliases={'taskid':'Task_ID','id':'Task_ID','taskname':'Task_Name','task':'Task_Name','title':'Task_Name','assignee':'Assignee','owner':'Assignee','status':'Status','priority':'Priority','duedate':'Due_Date','deadline':'Due_Date','dependencies':'Dependencies','notes':'Notes','description':'Notes'}
    return {aliases.get(re.sub(r'[^a-z]','',k.lower()),k):v for k,v in raw.items()}

def norm(s):return ' '.join(re.findall(r'[a-z0-9]+',s.lower()))

def unique(rows,key):
    seen=set();out=[]
    for row in rows:
        k=norm(row.get(key,''))
        if k and k not in seen:out.append(row);seen.add(k)
    return out

def parse_date(s):
    for fmt in ('%Y-%m-%d','%B %d, %Y','%B %d %Y','%b %d, %Y','%b %d %Y','%d %B %Y','%d %b %Y'):
        try:return datetime.strptime(s.strip().replace('Sept ','Sep '),fmt).date()
        except (ValueError,AttributeError):pass
    return None

def source_dates(documents):return {d['source_file']:parse_date(d.get('doc_date','')) for d in documents}

def is_closed(status):return norm(status) in {'completed','complete','done','closed','resolved','cancelled','canceled'}
