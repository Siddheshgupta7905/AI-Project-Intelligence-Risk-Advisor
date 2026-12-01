"""Isolated Chroma collections. Candidate indexes never modify the active index."""
from uuid import uuid4
import os
os.environ["ANONYMIZED_TELEMETRY"]="False"

class LocalCollection:
    def __init__(self):self.items={}
    def upsert(self,ids,documents,embeddings,metadatas):
        self.items.update(zip(ids,embeddings))
    def count(self):return len(self.items)
    def query(self,query_embeddings,n_results,include):
        q=query_embeddings[0]; found=sorted(((k,1-sum(a*b for a,b in zip(q,v))) for k,v in self.items.items()),key=lambda x:x[1])[:n_results]
        return {"ids":[[k for k,d in found]],"distances":[[d for k,d in found]]}
class LocalClient:
    def __init__(self):self.collections={}
    def create_collection(self,name,**kwargs):
        c=LocalCollection();self.collections[name]=c;return c
    def delete_collection(self,name):self.collections.pop(name,None)

class VectorStore:
    def __init__(self, client=None):
        if client is None:
            try:
                import chromadb
                from chromadb.config import Settings
                client=chromadb.EphemeralClient(settings=Settings(anonymized_telemetry=False))
            except ImportError:
                client=LocalClient()
        self.client=client
        self.label="Local exact cosine index" if isinstance(client,LocalClient) else "ChromaDB"
        self.name='project_'+uuid4().hex
        self.collection=client.create_collection(name=self.name, metadata={'hnsw:space':'cosine'}, embedding_function=None)
    def store_chunks(self, chunks, vectors):
        if len(chunks)!=len(vectors): raise ValueError('Embedding count mismatch')
        for start in range(0,len(chunks),128):
            batch=chunks[start:start+128]
            self.collection.upsert(ids=[c['chunk_id'] for c in batch], documents=[c['raw_text'] for c in batch], embeddings=vectors[start:start+128], metadatas=[{k:c[k] for k in ('source_file','doc_type','doc_date')} for c in batch])
        if self.collection.count()!=len(chunks): raise RuntimeError('Chroma indexing verification failed')
    def search(self, vector, top_k):
        count=self.collection.count()
        if not count or top_k<1:return []
        result=self.collection.query(query_embeddings=[vector],n_results=min(top_k,count),include=['distances'])
        return [(id_,1.0-float(distance)) for id_,distance in zip(result['ids'][0],result['distances'][0])]
    def close(self):
        self.client.delete_collection(self.name)
