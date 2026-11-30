# AI Project Intelligence & Risk Advisor

Infosys Springboard internship project — milestones 1–4. The original Streamlit theme, CSS colors, font and KPI styling are retained. Architecture aligned with the supplied Sowmyarit2002 reference repository (commit `b48b53e5149ecc85d3e976979929d336de0dd155`): Python, Streamlit, Sentence Transformers `all-MiniLM-L6-v2`, ChromaDB, Pandas, PyPDF and python-docx. This is a revised implementation of the user's own project, not a copy of the reference UI.

## Installation (Windows PowerShell)

Use 64-bit Python 3.11 in a fresh environment. Extract the ZIP and open `ai_project_advisor` in VS Code.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open http://localhost:8501. The first index build downloads the MiniLM model from Hugging Face; subsequent runs use the local model cache. Internet access is required for installation and the initial model download. The default rule-based agents require no API key. If you want optional Gemini/OpenAI LLM-assisted agents, install `python -m pip install -r requirements-llm.txt` and enter your own API key. No automatic lexical fallback is used: a failed embedding or Chroma operation stops indexing.

## Required application workflow

1. Upload PDF, DOCX, CSV, TXT (also XLSX/XLS), or click **Load Sample Data**.
2. For your own files click **Build / Update Knowledge Base**. Sample load already builds the index. Neither action executes agents or calculates health. A status checklist shows that the agents have not run.
3. Click **Run All Agents**. The pipeline executes in this exact order:
   - Scope and deliverable extraction (internal result only)
   - Risk detection and delivery forecasting
   - Blocker, action item and pending decision identification
   - Documentation generation (user stories, risk register and action items)
   - Project health scoring using the completed outputs
4. Only when all five stages succeed does the app show the scope, health, risks, blockers, generated documentation, conversational assistant and knowledge-base explorer together.
5. For incremental updates, upload new notes or reports and click Build / Update Knowledge Base. Existing unchanged embeddings are reused, new/changed chunks are embedded, and same-name revised documents replace older versions. A new isolated Chroma collection is built and verified before replacing the previous one. All earlier dashboard results are invalidated. Click Run All Agents again.
6. If any agent or scoring fails, no scope or health results are displayed. Retry after fixing the error. A failed index build retains the last successfully indexed corpus but invalidates its analysis; retry indexing to include the rejected upload. Clear Project Session starts a new project.

## Architecture / modules

| Milestone | Implementation |
| --- | --- |
| M1 | `modules/ingestion.py`, `chunking.py`, `embedding.py`, `vector_store.py`, `rag_pipeline.py` |
| M2 | `scope_agent.py`, `risk_agent.py`, `blocker_agent.py`, `agents.py` (orchestrator) |
| M3 | `documentation_agent.py`, `health_score.py`, `conversational_agent.py` |
| M4 | `app.py`, `pipeline.py` (session workflow, incremental index, guarded dashboard and downloads), `tests/` |

The agent pipeline examines the complete extracted project text for coverage; conversational retrieval uses MiniLM vectors and ChromaDB cosine similarity. Agent results are held internally until scoring completes. Chroma collections are session-isolated and ephemeral, so this app intentionally does not restore projects across browser/server restarts. A project can contain multiple artifacts; duplicate content is skipped. No data is sent to an LLM in the default mode. Optional live modes send relevant document content to the selected provider.

## Health scoring and limitations

The score is a transparent 100-point heuristic: scope clarity (35), timeline risk (35), and blockers/execution (30). Missing scope evidence prevents a Healthy label. The system identifies candidate risk signals, not statistically validated forecasts. Offline agents use deterministic rules; overlapping or historical reports may produce duplicate or stale signals, so verify against source documents. Generated stories are drafts, and missing owners/dates are labeled instead of invented. Offline conversational answers select relevant source statements; they are not LLM-generated conclusions. Text-based PDFs are supported; scanned PDFs require OCR, which is not included.

## Tests

```powershell
python -m unittest discover -s tests -v
```

Core tests inject deterministic embedding and Chroma-compatible test doubles and cover stage order, atomic publication, failures, scoring, isolation, incremental uploads and ingestion of bundled PDF/DOCX/CSV/TXT. Real Chroma integration and Streamlit UI regression tests run if those dependencies are installed. To enable the actual model integration test as well:

```powershell
$env:RUN_MINILM_TEST = '1'
python -m unittest discover -s tests -v
```

Validation at packaging: core tests passed, while real Chroma, Streamlit browser/UI regression and actual MiniLM model inference were not available in the packaging environment. They must be run locally after dependency installation. No live LLM authentication was verified.
