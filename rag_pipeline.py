"""Local retrieval: cached MiniLM / ChromaDB when installed; explicit local fallback."""
from .chunking import chunk_document
from .embedding import generate_embeddings, load_embedding_model
from .vector_store import VectorStore

class ProjectKnowledgeBase:
    def __init__(self, chunk_size=750, overlap=120, embedding_model=None, client=None):
        if chunk_size<100 or not 0<=overlap<chunk_size: raise ValueError('Invalid chunk size/overlap')
        self.chunk_size,self.overlap=chunk_size,overlap
        self.embedding_model=embedding_model if embedding_model is not None else load_embedding_model()
        self.store=VectorStore(client)
        self.chunks=[]; self._by_id={}; self._vectors={}
    def build_index(self, documents, previous=None):
        chunks=[c for d in documents for c in chunk_document(d,self.chunk_size,self.overlap)]
        if not chunks: raise ValueError('No indexable chunks')
        cached=previous._vectors if previous is not None and previous.embedding_model is self.embedding_model and previous.chunk_size==self.chunk_size and previous.overlap==self.overlap else {}
        fresh=[c for c in chunks if c['chunk_id'] not in cached]
        new=dict(zip([c['chunk_id'] for c in fresh],generate_embeddings(self.embedding_model,[c['raw_text'] for c in fresh])))
        vectors={c['chunk_id']:cached[c['chunk_id']] if c['chunk_id'] in cached else new[c['chunk_id']] for c in chunks}
        self.store.store_chunks(chunks,[vectors[c['chunk_id']] for c in chunks])
        self.chunks=chunks; self._vectors=vectors; self._by_id={c['chunk_id']:c for c in chunks}
        return len(chunks)
    def retrieve(self, query, top_k=5):
        if not self.chunks or not query.strip() or top_k<1:return []
        vector=generate_embeddings(self.embedding_model,[query])[0]
        return [{**self._by_id[id_],'score':score} for id_,score in self.store.search(vector,top_k) if score>=(0.08 if getattr(self.embedding_model,"label","").startswith("Local lexical") else 0.20)]
    def get_full_context(self):
        return '\n\n---\n\n'.join(c['formatted_text'] for c in self.chunks)
    def close(self): self.store.close()
