"""State machine: ingest/index -> explicit run -> four agents -> score -> publish."""
from dataclasses import dataclass, field
from .ingestion import process_uploaded_files
from .rag_pipeline import ProjectKnowledgeBase
from .agents import run_multi_agent_pipeline, STAGES
from .health_score import calculate_project_health

@dataclass
class ProjectSession:
    documents: list = field(default_factory=list)
    kb: object = None
    phase: str = 'empty'
    results: object = None
    completed: list = field(default_factory=list)
    error: str = ''
    revision: int = 0
    analyzed_revision: int = -1

    @property
    def ready(self):
        return (self.phase=='complete' and self.results is not None and self.analyzed_revision==self.revision and self.completed==[x[0] for x in STAGES]+['Project health scoring'])
    def invalidate(self):
        self.results=None; self.completed=[]; self.analyzed_revision=-1; self.error=''
    def index(self, raw_files, embedding_model=None, client=None, progress=lambda _:None):
        self.invalidate(); self.phase='indexing'
        candidate=None
        try:
            progress('Document ingestion')
            docs=list(self.documents); added=duplicates=0
            for doc in process_uploaded_files(raw_files):
                if any(d['content_hash']==doc['content_hash'] for d in docs):
                    duplicates+=1; continue
                docs=[d for d in docs if d['source_file']!=doc['source_file']]
                docs.append(doc); added+=1
            if not docs: raise ValueError('No readable documents')
            if not added and self.kb is not None:
                self.phase='indexed'; return added,duplicates,len(self.kb.chunks)
            progress('Chunking, MiniLM embeddings and ChromaDB indexing')
            old=self.kb
            if old is not None:
                embedding_model=old.embedding_model; client=old.store.client
            candidate=ProjectKnowledgeBase(embedding_model=embedding_model,client=client)
            count=candidate.build_index(docs,previous=old)
            self.documents=docs; self.kb=candidate; self.revision+=1; self.phase='indexed'
            if old is not None:
                try: old.close()
                except Exception: pass
            return added,duplicates,count
        except Exception as exc:
            if candidate is not None and candidate is not self.kb:
                try: candidate.close()
                except Exception: pass
            self.phase='failed'; self.error=str(exc); raise
    def run(self, provider='Demo Mode (Offline Deterministic)', api_key='', model_name='', progress=lambda _:None):
        self.invalidate()
        if not self.kb or not self.documents:
            self.phase='empty'; raise ValueError('Build the knowledge base first')
        self.phase='running'
        try:
            analysis=run_multi_agent_pipeline(self.documents,self.kb.get_full_context(),provider,api_key,model_name,progress=progress,on_complete=self.completed.append)
            if self.completed!=[x[0] for x in STAGES]: raise RuntimeError('Incomplete agent pipeline')
            progress('Project health scoring')
            health=calculate_project_health(analysis)
            self.completed.append('Project health scoring')
            self.results=(analysis,health); self.analyzed_revision=self.revision; self.phase='complete'
            return self.results
        except Exception as exc:
            self.phase='failed'; self.error=str(exc); self.results=None; raise
    def close(self):
        if self.kb is not None:
            try: self.kb.close()
            except Exception: pass
