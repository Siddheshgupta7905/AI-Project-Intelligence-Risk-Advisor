"""Local retrieval plus validated structured project facts, with sources."""
import re

def answer_project_question(question,retrieved_chunks,provider='Offline',api_key='',model_name='',analysis=None,health=None):
    q=question.lower();a=analysis or {};scope=a.get('scope',{})
    def show(rows,key,extra=()):
        if not rows:return 'No matching finding was established from the uploaded project documents.'
        return '\n'.join('- '+str(r.get(key,''))+''.join(f' | {k}: {r[k]}' for k in extra if r.get(k))+' — **'+r.get('source','Source not recorded')+'**' for r in rows)
    if re.search(r'\b(?:budget|salary|cost|revenue)\b',q) and not any(re.search(r'\b(?:budget|salary|cost|revenue)\b',c['raw_text'],re.I) for c in retrieved_chunks):return 'The uploaded documents do not establish the requested financial information.'
    if a:
        if re.search(r'authentication|sso|login|oauth',q) and re.search(r'complete|status|resolved|blocked|progress',q):
            return show([t for t in a.get('task_status',[]) if re.search(r'sso|authentication|login',t['task'],re.I)],'task',('status','assignee','evidence'))
        if re.search(r'health|on track|status|outlook|forecast',q):
            return ((f"**Health: {health['total_score']}/100 ({health['status_label']})**\n\n" if health['total_score'] is not None else '**Health: insufficient evidence for a numeric score.**\n\n') if health else '')+a.get('forecast_summary','')+'\n\n'+show(a.get('risks',[]),'title',('severity',))
        if re.search(r'blocker|blocked|dependency|dependencies',q):return show(a.get('blockers',[]),'blocker',('owner',))
        if re.search(r'\brisks?\b|delay|threat',q):return show(a.get('risks',[]),'title',('severity','impact','mitigation'))
        if re.search(r'decision',q):return show(a.get('pending_decisions',[]),'decision',('status',))
        if re.search(r'action|pending tasks|recommend|prioriti',q):return show(a.get('action_items',[]),'action',('assignee','due'))
        if re.search(r'out of scope|excluded',q):return show(scope.get('excluded',[]),'item')
        if re.search(r'deliverable|feature|scope|requirement',q):return show(scope.get('deliverables',[]),'item')
        if re.search(r'objective|goal|purpose',q):return show(scope.get('goals',[]),'item')
        if re.search(r'milestone|deadline|launch|timeline',q):return show(scope.get('milestones',[]),'milestone')
        if re.search(r'owner|responsib|assignee',q):return show(scope.get('responsibilities',[]),'item',('owner',))
    if not retrieved_chunks:return "I couldn't find matching content in the indexed project documents."
    return 'Relevant document passages (a precise answer was not established):\n\n'+'\n\n'.join(f"**{c['source_file']}**\n> {c['raw_text'][:700]}" for c in retrieved_chunks[:3])
