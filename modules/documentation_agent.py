import re
from .agent_utils import _records, _fields

def documentation_agent(scope,risks,actions):
    stories=[]
    for i,item in enumerate(scope['deliverables'],1):
        stories.append({'id':f'US-{i:02d}','role':'Project stakeholder (confirm role)','story':f"As a project stakeholder, I want {item['item'].rstrip('.')} so that the stated requirement is addressed.",'acceptance_criteria':'Draft: demonstrate the stated capability and obtain stakeholder approval.','source':item['source'],'status':'Draft – review required'})
    return {'user_stories':stories,'risk_register':[dict(r) for r in risks],'generated_action_items':[dict(a) for a in actions]}


