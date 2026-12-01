"""Evidence-gated five-dimension heuristic; missing evidence is not good health."""
import re
from .agent_utils import is_closed

def collect_evidence(documents, analysis):
    flags={k:[] for k in ('schedule','schedule_negative','risk','blocker','quality','quality_negative')}
    for d in documents:
        for line in d['text'].splitlines():
            l=line.lower()
            for key, pattern in {
                'schedule':r'\b(?:on schedule|on track|ahead of schedule|behind schedule|missed (?:the )?.{0,60}(?:milestone|deadline)|delay(?:ed|s)? by|schedule status:)\b',
                'schedule_negative':r'\b(?:behind schedule|missed (?:the )?.{0,60}(?:milestone|deadline)|delay(?:ed|s)? by)\b',
                'risk':r'\b(?:no (?:open |active |identified )?risks|risk assessment complete|risks reviewed)\b',
                'blocker':r'\b(?:no (?:open |active |unresolved )?blockers|all blockers (?:closed|resolved))\b',
                'quality':r'\b(?:tests? (?:passed|failed|complete|completed)|test results|uat completed|quality review completed|qa completed)\b',
                'quality_negative':r'\b(?:qa testing has not started|testing has not started|tests? failed|rendering bugs?|permissions failing|test failures|qa compression)\b',
            }.items():
                if re.search(pattern,l):flags[key].append({'source':d['source_file'],'evidence':line})
    return flags

def calculate_project_health(analysis):
    from .agents import STAGES
    if analysis.get('completed_stages') != [x[0] for x in STAGES]:
        raise ValueError('Health scoring requires all four completed agents.')
    scope=analysis.get('scope',{}); risks=analysis.get('risks',[]); blockers=analysis.get('blockers',[]); tasks=analysis.get('task_status',[]); flags=analysis.get('evidence_flags',{})
    active=[b for b in blockers if not is_closed(b.get('status','')) and not b.get('status','').lower().startswith('conditional')]
    high=sum(r.get('severity','').lower() in ('high','critical') for r in risks)
    medium=sum(r.get('severity','').lower()=='medium' for r in risks)
    creep=len(scope.get('scope_creep',[])); deliverables=len(scope.get('deliverables',[]))
    schedule=[r for r in risks if re.search('schedule|dependency',r.get('risk_type',''),re.I)]
    quality_tasks=[t for t in tasks if re.search(r'\b(?:qa|uat|testing|test cases)\b',t.get('task',''),re.I)]
    def dim(score,reason):
        score=None if score is None else max(0,min(100,round(score)))
        return {'score':score,'max':100,'pct':score,'reason':reason}
    dims={
        'Schedule':dim(100-min(85,10*max(len(schedule),int(bool(flags.get('schedule_negative'))))) if schedule or flags.get('schedule') else None, f'{len(schedule)} schedule/dependency findings; 10-point deduction per finding, capped at 85. No schedule evidence means unassessed.'),
        'Scope':dim(100-20*int(not scope.get('goals'))-20*int(not scope.get('milestones'))-min(40,20*creep) if deliverables else None,f'{deliverables} baseline deliverables; {creep} scope changes; deductions for missing goals or milestones and unapproved changes.'),
        'Risk':dim(100-min(90,12*high+5*medium) if risks or flags.get('risk') else None,f'{high} high/critical and {medium} medium findings; deductions of 12 and 5 respectively, capped at 90.'),
        'Quality':dim(100- min(80,40*sum(not is_closed(t.get('status','')) for t in quality_tasks)+20*int(bool(flags.get('quality_negative')))) if quality_tasks or flags.get('quality') or flags.get('quality_negative') else None,'40 points per uncompleted QA/test task and 20 for explicit adverse quality evidence, capped at 80. No quality evidence means unassessed.'),
        'Blockers':dim(100-min(90,20*len(active)) if active or flags.get('blocker') or any(is_closed(b.get('status','')) for b in blockers) else None,f'{len(active)} active blockers; 20 points per active blocker, capped at 90. Conditional changes excluded.'),
    }
    assessed=[d['score'] for d in dims.values() if d['score'] is not None]
    # A numeric overall assessment requires evidence in ALL five dimensions.
    total=round(sum(assessed)/5) if len(assessed)==5 else None
    label='Insufficient evidence' if total is None else 'Healthy' if total>=80 else 'Moderate Risk' if total>=60 else 'High Risk' if total>=40 else 'Critical'
    return {'total_score':total,'status_label':label,'status_color':'#087F8C' if total is not None and total>=80 else '#D97706' if total is None or total>=40 else '#DC2626','dimensions':dims,'assessed_dimensions':len(assessed),'counts':{'deliverables':deliverables,'scope_creep':creep,'high_risks':high,'active_blockers':len(active)},'method':'Equal-weight mean of five evidence-supported dimensions. No overall number if any dimension lacks evidence. Deterministic advisory rubric, not a statistical forecast.'}
