"""Integration checks: real Chroma if installed; real model only when explicitly enabled."""
import importlib.util, os, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_core import FakeEmbedding, raw
from modules.pipeline import ProjectSession

@unittest.skipUnless(importlib.util.find_spec('chromadb'), 'ChromaDB is not installed')
class ChromaIntegration(unittest.TestCase):
    def test_real_chroma_with_deterministic_vectors(self):
        p=ProjectSession()
        try:
            p.index([raw('plan.txt','The system will support document search. Deployment requires cloud access.')],FakeEmbedding());self.assertTrue(p.kb.retrieve('document search'));p.run();self.assertTrue(p.ready)
        finally:p.close()

@unittest.skipUnless(os.environ.get('RUN_MINILM_TEST')=='1' and importlib.util.find_spec('sentence_transformers') and importlib.util.find_spec('chromadb'),'Set RUN_MINILM_TEST=1 after installing dependencies to test actual model download/inference')
class FullIntegration(unittest.TestCase):
    def test_minilm_chroma_and_agents(self):
        p=ProjectSession()
        try:
            p.index([raw('plan.txt','The platform will support document search. The database migration is delayed.')]);self.assertTrue(p.kb.retrieve('database migration'));p.run();self.assertTrue(p.ready)
        finally:p.close()
