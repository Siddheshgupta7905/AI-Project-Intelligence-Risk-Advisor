import re
from .agent_utils import _records, _fields

def risk_agent(documents,scope):
    risks=[]
    for src,section,line in _records(documents):
        low=line.lower(); f=_fields(line); status=f.get('Status','').lower()
        if status in ('completed','done','closed','resolved'): continue
        if any(t in low for t in ('finally issued','completed the auth','no risks','risk resolved')): continue
        if 'out of scope' in section: continue
        if re.match(r'^R\d+\s*[—–-]',line,re.I) or status in ('blocked','at risk','not started') or any(t in low for t in ('behind milestone','missed','overdue','blocked','waiting on','unresolved','threatens','not started','delay','pending','bottleneck','rendering bugs','scope change request','only 5 days buffer','hasn\'t approved','failing on')):
            severity='High' if status=='blocked' or any(t in low for t in ('missed','blocked','critical','threatens','behind milestone')) else 'Medium'
            category='Schedule Delay' if any(x in low for x in ('delay','overdue','behind','missed','buffer','deadline')) else 'Dependency Risk' if any(x in low for x in ('blocked','waiting','pending','approval','dependency')) else 'Delivery Challenge'
            risks.append({'risk_type':category,'risk_id':f'R-{len(risks)+1:02d}','title':f.get('Task_Name',line),'severity':severity,'likelihood':'Requires review','impact':'Potential delivery or quality impact','mitigation':'Confirm current status, assign owner and agree mitigation/due date.','source':src,'evidence':line})
    high=sum(r['severity']=='High' for r in risks)
    summary=f'{len(risks)} candidate risk signals, including {high} high-severity signals. '
    summary+= 'Delivery is threatened if the recorded blockers and delays remain unresolved.' if high else 'No high-severity signal extracted; delivery confidence remains unverified.'
    return {'risks':risks,'forecast_summary':summary+' Based on document snapshots, not a calibrated prediction.'}


