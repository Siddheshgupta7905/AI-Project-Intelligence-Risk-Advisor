"""Deterministic tests use injected Chroma-compatible and embedding test doubles.
Real Chroma and MiniLM integration tests are separate and opt-in where indicated.
"""
import sys, unittest, math, hashlib, re, json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modules.ingestion import process_uploaded_files
from modules.pipeline import ProjectSession
from modules.agents import STAGES
from modules.health_score import calculate_project_health
from modules.conversational_agent import answer_project_question
from modules.chunking import split_text

class FakeEmbedding:
    def __init__(self): self.calls=[]
    def encode(self,texts,**kwargs):
        self.calls.extend(texts); out=[]
        for text in texts:
            v=[0.0]*128
            for token in re.findall(r'\w+',text.lower()):
                v[int(hashlib.sha256(token.encode()).hexdigest(),16)%128]+=1
            norm=math.sqrt(sum(x*x for x in v)) or 1
            out.append([x/norm for x in v])
        return out
class FakeCollection:
    def __init__(self): self.items={}
    def upsert(self,ids,documents,embeddings,metadatas):
        for key,text,vec,meta in zip(ids,documents,embeddings,metadatas): self.items[key]=(text,vec,meta)
    def count(self):return len(self.items)
    def query(self,query_embeddings,n_results,include):
        q=query_embeddings[0]; matches=sorted(((k,1-sum(a*b for a,b in zip(q,v[1]))) for k,v in self.items.items()),key=lambda pair:pair[1])[:n_results]
        return {'ids':[[x[0] for x in matches]],'distances':[[x[1] for x in matches]]}
class FakeClient:
    def __init__(self):self.collections={}
    def create_collection(self,name,**kwargs):
        c=FakeCollection();self.collections[name]=c;return c
    def delete_collection(self,name):del self.collections[name]

SAMPLES=Path(__file__).resolve().parents[1]/'sample_project_data'
STEPS=[x[0] for x in STAGES]+['Project health scoring']
def raw(name,text):return {'name':name,'bytes':text.encode()}

class WorkflowTests(unittest.TestCase):
    def setUp(self): self.project=ProjectSession();self.model=FakeEmbedding();self.client=FakeClient()
    def index(self,files=None):return self.project.index(files or [raw('plan.txt','The system will support document search. Deployment is blocked by cloud approval.')],self.model,self.client)
    def test_ingestion_four_formats(self):
        docs=process_uploaded_files([{'name':p.name,'bytes':p.read_bytes()} for p in sorted(SAMPLES.iterdir())]);self.assertEqual(len(docs),4);self.assertTrue(all(d['text'] for d in docs));self.assertIn('Razorpay',next(d['text'] for d in docs if d['source_file'].endswith('.csv')))
    def test_upload_does_not_run_or_publish_agents(self):
        with patch('modules.pipeline.run_multi_agent_pipeline') as agents,patch('modules.pipeline.calculate_project_health') as score:
            self.index();agents.assert_not_called();score.assert_not_called()
        self.assertEqual(self.project.phase,'indexed');self.assertFalse(self.project.ready);self.assertIsNone(self.project.results)
    def test_run_requires_index(self):
        with self.assertRaises(ValueError): self.project.run()
        self.assertFalse(self.project.ready)
    def test_exact_order_and_atomic_visibility(self):
        self.index();trace=[]
        def progress(stage):
            trace.append(stage);self.assertFalse(self.project.ready);self.assertIsNone(self.project.results)
            self.assertEqual(self.project.completed,STEPS[:len(trace)-1])
        with patch('modules.pipeline.calculate_project_health',wraps=calculate_project_health) as score:
            analysis,health=self.project.run(progress=progress);score.assert_called_once()
        self.assertEqual(trace,STEPS);self.assertTrue(self.project.ready);self.assertEqual(self.project.completed,STEPS);self.assertTrue(analysis['scope']['deliverables']);self.assertIn('total_score',health)
    def test_scoring_cannot_run_with_incomplete_agent_results(self):
        with self.assertRaises(ValueError):calculate_project_health({'completed_stages':STEPS[:3]})
    def test_agent_failure_after_prior_success_hides_old_results(self):
        self.index();self.project.run();self.assertTrue(self.project.ready)
        with patch('modules.agents.documentation_agent',side_effect=RuntimeError('test failure')),patch('modules.pipeline.calculate_project_health') as score:
            with self.assertRaises(RuntimeError):self.project.run()
            score.assert_not_called()
        self.assertEqual(self.project.completed,STEPS[:3]);self.assertEqual(self.project.phase,'failed');self.assertIsNone(self.project.results);self.assertFalse(self.project.ready)
        self.project.run();self.assertTrue(self.project.ready)
    def test_scoring_failure_also_hides_scope(self):
        self.index()
        with patch('modules.pipeline.calculate_project_health',side_effect=RuntimeError('bad scoring')):
            with self.assertRaises(RuntimeError):self.project.run()
        self.assertEqual(self.project.completed,STEPS[:4]);self.assertIsNone(self.project.results);self.assertFalse(self.project.ready)
    def test_incremental_new_document_invalidates_results_and_reuses_vectors(self):
        self.index();self.project.run();before=len(self.model.calls);self.index([raw('new.txt','New deployment milestone: database testing.')]);self.assertEqual(len(self.model.calls),before+1);self.assertFalse(self.project.ready);self.assertEqual(len(self.project.documents),2);self.assertEqual(len(self.client.collections),1);self.project.run();self.assertTrue(self.project.ready)
    def test_revision_replaces_stale_chunks(self):
        self.index();self.project.run();self.index([raw('plan.txt','The system will support reports.')]);self.assertEqual(len(self.project.documents),1);self.assertNotIn('cloud approval',self.project.kb.get_full_context());self.assertFalse(self.project.ready)
    def test_failed_index_preserves_prior_corpus_but_hides_results(self):
        self.index();self.project.run();old=self.project.kb
        with self.assertRaises(ValueError):self.index([raw('bad.txt','')])
        self.assertIs(old,self.project.kb);self.assertFalse(self.project.ready);self.assertIsNone(self.project.results)
    def test_duplicate_skipped(self):
        self.index();before=len(self.model.calls);added,dupes,_=self.index();self.assertEqual((added,dupes),(0,1));self.assertEqual(len(self.model.calls),before)
    def test_session_isolation(self):
        self.index();other=ProjectSession();other.index([raw('other.txt','Private project budget')],self.model,self.client);self.assertNotEqual(self.project.kb.store.name,other.kb.store.name);self.assertNotIn('Private',self.project.kb.get_full_context());other.close();self.assertEqual(len(self.client.collections),1)
    def test_retrieval_and_grounded_answer(self):
        self.index();hits=self.project.kb.retrieve('cloud approval blocked',3);self.assertTrue(hits);self.assertIn('plan.txt',answer_project_question('cloud approval',hits));self.assertIn('couldn\'t find',answer_project_question('no data',[]))
    def test_four_mocked_live_calls(self):
        self.index();outputs=[{'scope':{'deliverables':[],'milestones':[],'scope_creep':[]}}, {'risks':[],'forecast_summary':'Unknown'}, {'blockers':[],'action_items':[],'pending_decisions':[]}, {'user_stories':[],'risk_register':[],'generated_action_items':[]}]
        with patch('modules.agents.call_llm',side_effect=[json.dumps(x) for x in outputs]) as mock:self.project.run('OpenAI','fake');self.assertEqual(mock.call_count,4)
        self.assertTrue(self.project.ready)
    def test_sample_pipeline(self):
        self.index([{'name':p.name,'bytes':p.read_bytes()} for p in sorted(SAMPLES.iterdir())]);a,h=self.project.run();self.assertTrue(a['scope']['deliverables']);self.assertTrue(a['risks']);self.assertTrue(a['risk_register']);self.assertTrue(a['generated_action_items']);self.assertTrue(a['pending_decisions']);self.assertEqual(h['total_score'],sum(x['score'] for x in h['dimensions'].values()));self.assertTrue(0<=h['total_score']<=100)
    def test_unresolved_is_not_resolved(self):
        h=calculate_project_health({'completed_stages':STEPS[:4],'blockers':[{'status':'Unresolved'},{'status':'Resolved'}]});self.assertEqual(h['counts']['active_blockers'],1)
    def test_chunk_validation(self):
        self.assertGreater(len(split_text('text '*300)),1)
        with self.assertRaises(ValueError):split_text('test',100,100)

if __name__=='__main__':unittest.main()
