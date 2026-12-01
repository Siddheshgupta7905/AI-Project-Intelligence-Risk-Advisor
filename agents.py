"""Four independent local agents; no LLM clients or API calls."""
from .scope_agent import scope_agent
from .risk_agent import risk_agent
from .blocker_agent import blocker_agent
from .documentation_agent import documentation_agent
STAGES=(('Scope and deliverables',('scope',),''),('Risk detection and delivery forecasting',('risks','forecast_summary'),''),('Blockers and action items',('blockers','action_items','pending_decisions'),''),('Documentation generation',('user_stories','risk_register','generated_action_items'),''))
def run_multi_agent_pipeline(documents,context_text='',provider='Offline',api_key='',model_name='',progress=lambda _:None,on_complete=lambda _:None):
    if provider not in ('Offline','Demo Mode (Offline Deterministic)') or api_key:raise ValueError('Only local offline analysis is supported')
    if not documents:raise ValueError('No project documents')
    result={};completed=[]
    for index,(stage,keys,_) in enumerate(STAGES):
        progress(stage)
        if index==0:output={'scope':scope_agent(documents)}
        elif index==1:output=risk_agent(documents,result['scope'])
        elif index==2:output=blocker_agent(documents,result['risks'])
        else:output=documentation_agent(result['scope'],result['risks'],result['action_items'])
        for key in keys:
            expected=dict if key=='scope' else str if key=='forecast_summary' else list
            if not isinstance(output.get(key),expected):raise ValueError(f'{stage}: invalid {key}')
            result[key]=output[key]
        completed.append(stage);on_complete(stage)
    from .project_facts import facts
    tasks,_,as_of=facts(documents)
    result['task_status']=[{'task_id':t.get('Task_ID',''),'task':t['Task_Name'],'assignee':t.get('Assignee','Not recorded'),'status':t['status'],'planned_due':t.get('Due_Date','Not recorded'),'source':t['source'],'evidence':t['evidence']} for t in tasks.values()]
    from .health_score import collect_evidence
    result['evidence_flags']=collect_evidence(documents,result)
    result['as_of']=as_of.isoformat() if as_of else 'No report date recorded'
    result['completed_stages']=completed;result['analysis_mode']='Offline structured analysis'
    return result
