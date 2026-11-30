"""Sentence Transformers semantic embeddings; no lexical fallback."""
MODEL_NAME = 'all-MiniLM-L6-v2'

def load_embedding_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL_NAME)

def generate_embeddings(model, texts):
    if not texts:
        return []
    vectors = model.encode(texts, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
    return vectors.tolist() if hasattr(vectors, 'tolist') else list(vectors)
