"""Streamlit regression test with injected dependencies (requires Streamlit)."""
import importlib.util, sys, types, unittest
from pathlib import Path
from unittest.mock import patch
from test_core import FakeClient, FakeEmbedding

@unittest.skipUnless(importlib.util.find_spec('streamlit'), 'Streamlit is not installed')
class DashboardUITest(unittest.TestCase):
    def test_dashboard_only_after_explicit_run(self):
        from streamlit.testing.v1 import AppTest
        from streamlit import cache_resource
        app=Path(__file__).resolve().parents[1]/'app.py'
        def button(at,label):return next(b for b in at.sidebar.button if b.label==label)
        def has_health(at):return any('class="kpi"' in m.value and 'Project Health' in m.value for m in at.markdown)
        fake=types.ModuleType('chromadb'); fake.EphemeralClient=lambda:FakeClient()
        cache_resource.clear()
        with patch('modules.embedding.load_embedding_model',return_value=FakeEmbedding()),patch.dict(sys.modules,{'chromadb':fake}):
            at=AppTest.from_file(str(app),default_timeout=30).run()
            self.assertFalse(at.exception);self.assertFalse(has_health(at));self.assertTrue(button(at,'▶ Run All Agents').disabled)
            button(at,'Load Sample Data').click().run();self.assertFalse(at.exception);self.assertFalse(has_health(at));self.assertFalse(button(at,'▶ Run All Agents').disabled)
            button(at,'▶ Run All Agents').click().run();self.assertFalse(at.exception);self.assertTrue(has_health(at))
            button(at,'Load Sample Data').click().run();self.assertFalse(at.exception);self.assertFalse(has_health(at))
        cache_resource.clear()
