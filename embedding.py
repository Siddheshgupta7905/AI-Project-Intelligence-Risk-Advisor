"""Cached MiniLM when available; otherwise explicit local hashed lexical vectors."""
import os
import re, math, hashlib
MODEL_NAME='sentence-transformers/all-MiniLM-L6-v2'
class LocalEmbedding:
    label='Local lexical vectors (offline fallback)'
    def encode(self,texts,**kwargs):
        out=[]
        for text in texts:
            tokens=re.findall(r'[a-z0-9]+',text.lower());v=[0.0]*1024
            for token in tokens:
                if token in {'the','a','an','is','of','and','to','in','for','what','are','how','with'}:continue
                v[int(hashlib.sha256(token.encode()).hexdigest(),16)%1024]+=1
            n=math.sqrt(sum(x*x for x in v)) or 1
            out.append([x/n for x in v])
        return out

def load_embedding_model():
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1';os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
    try:
        from sentence_transformers import SentenceTransformer
        model=SentenceTransformer(MODEL_NAME,local_files_only=True,device='cpu');model.label='Cached MiniLM semantic embeddings';return model
    except Exception:return LocalEmbedding()

def generate_embeddings(model,texts):
    if not texts:return []
    v=model.encode(texts,normalize_embeddings=True,convert_to_numpy=True,show_progress_bar=False)
    return v.tolist() if hasattr(v,'tolist') else list(v)
