
# AI Project Intelligence & Risk Advisor

**Infosys Springboard Internship Project**

**Duration:** 07 October 2026 – 27 November 2026

## 1. Project Overview

AI Project Intelligence & Risk Advisor is an AI-powered platform that transforms scattered project documents into actionable project intelligence using Retrieval-Augmented Generation (RAG) and a multi-agent architecture.

The system extracts project scope, identifies risks and blockers, forecasts delivery challenges, generates documentation and calculates overall project health. It also provides a conversational assistant for document-grounded project queries.

## 2. Key Features

- Multi-format document ingestion (PDF, DOCX, CSV, TXT and Excel).
- RAG-powered project knowledge base.
- Semantic search using Sentence Transformers and ChromaDB.
- Sequential multi-agent project analysis.
- Risk detection and delivery forecasting.
- Blocker and action item identification.
- Automated project documentation generation.
- Dimension-wise project health scoring.
- Grounded conversational assistant.
- Interactive project insights dashboard.
- Incremental document uploads.

## 3. Project Workflow

1. Upload project documents.
2. Extract and preprocess document content.
3. Perform text chunking and embedding generation.
4. Store embeddings in ChromaDB.
5. Build the project knowledge base.
6. Execute Scope and Deliverable Extraction Agent.
7. Execute Risk Detection and Delivery Forecasting Agent.
8. Execute Blocker and Action Item Identification Agent.
9. Execute Documentation Generation Agent.
10. Calculate the Project Health Score.
11. Display the final Project Insights Dashboard.

The project scope, health score and analysis results are displayed only after all analysis agents successfully complete their execution.

## 4. Modules Implemented

| Module | Functionality |
| --- | --- |
| Document Ingestion | Extracts content from project documents. |
| RAG Pipeline | Performs chunking, embedding and vector indexing. |
| Scope Extraction Agent | Extracts objectives, deliverables and milestones. |
| Risk Detection Agent | Identifies risks and potential delivery delays. |
| Blocker Identification Agent | Identifies blockers, pending decisions and action items. |
| Documentation Generation Agent | Generates user stories, risk registers and action items. |
| Project Health Scoring | Calculates overall and dimension-wise project health. |
| Conversational Assistant | Answers queries grounded in project documents. |
| Project Insights Dashboard | Visualizes project intelligence and analysis results. |

## 5. Technology Stack

- **Programming Language:** Python
- **User Interface:** Streamlit
- **AI Architecture:** RAG and Multi-Agent System
- **Embedding Model:** all-MiniLM-L6-v2
- **Embedding Framework:** Sentence Transformers
- **Vector Database:** ChromaDB
- **Data Processing:** Pandas
- **Document Processing:** PyPDF, Python-docx, OpenPyXL, xlrd
- **Optional LLM Integration:** Google Gemini and OpenAI
- **Testing:** unittest
- **Version Control:** Git and GitHub

## 6. Project Milestones

### Milestone 1 – Document Ingestion and RAG Pipeline
**07 October – 20 October 2026**

- Multi-format document ingestion.
- Text extraction and chunking.
- Semantic embedding generation.
- Vector indexing and knowledge base construction.

### Milestone 2 – Multi-Agent Project Analysis
**21 October – 03 November 2026**

- Scope and deliverable extraction.
- Risk detection and delivery forecasting.
- Blocker and action item identification.
- Sequential agent execution.

### Milestone 3 – Project Intelligence and Conversational AI
**04 November – 17 November 2026**

- Automated documentation generation.
- User stories and risk registers.
- Project health scoring.
- RAG-powered conversational assistant.

### Milestone 4 – Dashboard and Incremental Updates
**18 November – 27 November 2026**

- Interactive project insights dashboard.
- Incremental document uploads.
- Knowledge base updates.
- System testing and project documentation.

## 7. Project Health Scoring

The project health score is calculated using the outputs of all four analysis agents.

| Dimension | Maximum Score |
| --- | ---: |
| Scope Clarity | 35 |
| Timeline Risk | 35 |
| Blockers and Execution | 30 |
| **Overall Health Score** | **100** |

### Health Classification

| Score Range | Classification |
| --- | --- |
| 75–100 | Healthy |
| 50–74 | At Risk |
| 0–49 | Critical |

The score is a heuristic assessment based on scope clarity, timeline risks, unresolved blockers and available project evidence.

## 8. Project Insights Dashboard

### Health & Scope
- Overall project health score.
- Dimension-wise health breakdown.
- Project objectives, deliverables and milestones.

### Risks & Blockers
- Identified project risks.
- Delivery challenges.
- Unresolved blockers and pending decisions.
- Action items and responsibilities.

### Generated Documentation
- User stories.
- Risk register.
- Structured action items.
- Downloadable documentation.

### Grounded Project Assistant
- Natural language project queries.
- Document-grounded responses.
- Relevant source references.

### Knowledge Base
- Indexed project documents.
- Semantic search and retrieval.
- Incremental document updates.

## Developer

**Siddhesh Gupta**

Infosys Springboard 7.0 Internship