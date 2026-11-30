import os
import pandas as pd
import streamlit as st
from modules.ingestion import SUPPORTED_EXTENSIONS
from modules.pipeline import ProjectSession
from modules.agents import STAGES
from modules.embedding import load_embedding_model
from modules.conversational_agent import answer_project_question

st.set_page_config(page_title="AI Project Intelligence & Risk Advisor", page_icon="🧭", layout="wide")
st.markdown("""<style>
.stApp{background:#F5F8FC;color:#172B4D} section[data-testid="stSidebar"]{background:#EAF1F8}
.hero{background:linear-gradient(135deg,#087F8C,#065F69);padding:1.35rem 1.6rem;border-radius:12px;margin-bottom:1rem;color:white}
.hero h1,.hero p{color:white!important;margin:0}.hero p{margin-top:.35rem}
.kpi{background:#EAF1F8;border:1px solid #D3E2F0;border-left:5px solid #087F8C;border-radius:10px;padding:1rem}
.kpi small{font-weight:700;text-transform:uppercase}.kpi strong{display:block;font-size:1.7rem;color:#087F8C}
</style>""", unsafe_allow_html=True)

@st.cache_resource(show_spinner=False)
def embedding_model():
    return load_embedding_model()

if "project" not in st.session_state:
    st.session_state.project=ProjectSession()
    st.session_state.chat_history=[]
    st.session_state.notice=""
project=st.session_state.project

def load_samples():
    folder=os.path.join(os.path.dirname(__file__),"sample_project_data")
    return [{"name":name,"bytes":open_file(os.path.join(folder,name))} for name in sorted(os.listdir(folder)) if os.path.isfile(os.path.join(folder,name)) and os.path.splitext(name)[1].lower() in SUPPORTED_EXTENSIONS]

def open_file(path):
    with open(path,"rb") as f: return f.read()

with st.sidebar:
    st.header("📂 Project Artifacts")
    uploaded=st.file_uploader("Add project documents",type=["pdf","docx","csv","txt","xlsx","xls"],accept_multiple_files=True,key="uploads")
    st.caption("Step 1 — Index documents only")
    add_clicked=st.button("Build / Update Knowledge Base",use_container_width=True,disabled=not uploaded)
    sample_clicked=st.button("Load Sample Data",use_container_width=True)
    if st.button("Clear Project Session",use_container_width=True):
        project.close()
        st.session_state.project=ProjectSession()
        st.session_state.chat_history=[]
        st.session_state.notice=""
        st.rerun()
    st.divider(); st.subheader("⚙️ Intelligence Engine")
    st.caption("Semantic retrieval: all-MiniLM-L6-v2 + ChromaDB")
    provider=st.selectbox("AI Provider",["Demo Mode (Offline Deterministic)","Google Gemini","OpenAI"])
    api_key=""; model_name=""
    if provider!="Demo Mode (Offline Deterministic)":
        api_key=st.text_input("API Key",type="password")
        model_name=st.text_input("Model Name",value="gemini-2.5-flash" if provider=="Google Gemini" else "gpt-4o-mini")
    st.caption("Step 2 — Execute the complete pipeline")
    run_clicked=st.button("▶ Run All Agents",type="primary",disabled=project.kb is None,use_container_width=True)
    st.caption(f"Indexed documents: {len(project.documents)}")
    for d in project.documents: st.caption(f"• {d['source_file']}")

st.markdown('<div class="hero"><h1>🧭 AI Project Intelligence & Risk Advisor</h1><p>Document ingestion • Retrieval • Scope and risk insights • Action tracking • Project Q&A</p></div>',unsafe_allow_html=True)
workflow=st.empty()
results_area=st.empty()
# Clear the previous dashboard at its original location BEFORE starting any work.
if add_clicked or sample_clicked or run_clicked:
    results_area.empty()
    st.session_state.chat_history=[]
    st.session_state.notice=""
    project.invalidate()
    try:
        if add_clicked or sample_clicked:
            with workflow.container():
                with st.status("Building knowledge base — agents have not started",expanded=True) as status:
                    raw=load_samples() if sample_clicked else uploaded
                    def index_progress(stage): st.write("• "+stage)
                    index_progress("Loading embedding model (first run may download it)")
                    added,dupes,count=project.index(raw,embedding_model=project.kb.embedding_model if project.kb else embedding_model(),progress=index_progress)
                    status.update(label="Knowledge base ready. Run all agents to generate results.",state="complete")
            st.session_state.notice=f"Indexed {len(project.documents)} documents and {count} chunks ({added} added, {dupes} duplicates skipped). Click Run All Agents."
        else:
            with workflow.container():
                with st.status("Running all agents — results are hidden",expanded=True) as status:
                    steps=st.empty()
                    all_steps=[x[0] for x in STAGES]+["Project health scoring"]
                    def progress(stage):
                        with steps.container():
                            for item in all_steps:
                                st.write(("✅ " if item in project.completed else "⏳ " if item==stage else "○ ")+item)
                    project.run(provider,api_key,model_name,progress=progress)
                    progress("")
                    status.update(label="All agents and health scoring completed",state="complete")
            st.session_state.notice="All four agents completed successfully. The final scope and health dashboard is now available."
    except Exception as exc:
        project.invalidate() if project.phase not in ("failed",) else None
        project.phase="failed"; project.error=str(exc)
    st.rerun()

with workflow.container():
    if project.phase=="failed":
        st.error("Pipeline stopped: "+project.error)
        st.caption("No scope or health results are published. Retry indexing if the upload failed, or run the agents again on the indexed documents.")
    elif st.session_state.notice:
        st.success(st.session_state.notice)
    if project.kb is None:
        st.info("Step 1: upload project documents or load the sample data to build the knowledge base.")
    elif not project.ready:
        st.info("Step 2: click Run All Agents. Scope, risk, blocker, documentation and health results remain hidden until every stage succeeds.")
    if project.kb is not None:
        with st.expander("Agent execution status",expanded=not project.ready):
            for stage in [x[0] for x in STAGES]+["Project health scoring"]:
                st.write(("✅ Completed — " if stage in project.completed else "○ Not completed — ")+stage)

if not project.ready:
    results_area.empty()
    st.stop()

with results_area.container():
    analysis,health=project.results
    st.caption("Completed: " + " → ".join(analysis["completed_stages"]) + " → Health scoring")
    st.caption(f"Analysis mode: {analysis.get('analysis_mode','Not specified')} | {health.get('method','')}")
    cols=st.columns(4)
    metrics=[("Project Health",f"{health['total_score']}/100",health['status_label']),("High Risks",health['counts']['high_risks'],f"{len(analysis.get('risks',[]))} potential signals"),("Active / Potential Blockers",health['counts']['active_blockers'],f"{len(analysis.get('action_items',[]))} candidate actions"),("Deliverables",health['counts']['deliverables'],f"{health['counts']['scope_creep']} scope alerts")]
    for col,(label,value,sub) in zip(cols,metrics):
        with col: st.markdown(f'<div class="kpi"><small>{label}</small><strong>{value}</strong>{sub}</div>',unsafe_allow_html=True)
    st.info(analysis.get("forecast_summary","No summary available."))

    T1,T2,T3,T4,T5=st.tabs(["📊 Health & Scope","⚠️ Risks & Blockers","📝 Generated Docs","💬 Assistant","🔍 Knowledge Base"])
    with T1:
        left,right=st.columns([1,1.4])
        with left:
            st.subheader("Project Health Breakdown")
            for name,val in health["dimensions"].items(): st.write(f"**{name}:** {val['score']}/{val['max']} ({val['pct']}%)"); st.progress(val['pct']/100)
            st.caption(health.get("method",""))
            st.subheader("Scope Change Signals")
            for item in analysis.get("scope",{}).get("scope_creep",[]): st.warning(f"{item.get('item')} — {item.get('reason')} ({item.get('source')})")
            if not analysis.get("scope",{}).get("scope_creep"): st.info("No explicit scope-creep finding was produced. This does not prove that scope is unchanged.")
        with right:
            st.subheader("Extracted Deliverables"); df=pd.DataFrame(analysis.get("scope",{}).get("deliverables",[]))
            if not df.empty: st.dataframe(df,use_container_width=True,hide_index=True)
            for label,key in [("Project Goals","goals"),("Responsibilities","responsibilities"),("Timelines","timelines")]:
                records=analysis.get("scope",{}).get(key,[])
                if records:
                    st.subheader(label); st.dataframe(pd.DataFrame(records),use_container_width=True,hide_index=True)
            st.subheader("Milestones"); df=pd.DataFrame(analysis.get("scope",{}).get("milestones",[]))
            if not df.empty: st.dataframe(df,use_container_width=True,hide_index=True)
    with T2:
        st.subheader("Potential Risks — review against source evidence")
        df=pd.DataFrame(analysis.get("risks",[]))
        if not df.empty: st.dataframe(df,use_container_width=True,hide_index=True)
        else: st.info("No risk signals were extracted from the current documents.")
        if analysis.get("pending_decisions"):
            st.subheader("Pending Decisions"); st.dataframe(pd.DataFrame(analysis["pending_decisions"]),use_container_width=True,hide_index=True)
        a,b=st.columns(2)
        with a:
            st.subheader("Blockers / Dependencies"); df=pd.DataFrame(analysis.get("blockers",[]))
            if not df.empty: st.dataframe(df,use_container_width=True,hide_index=True)
            else: st.info("No blocker signals were extracted.")
        with b:
            st.subheader("Candidate Action Items"); df=pd.DataFrame(analysis.get("action_items",[]))
            if not df.empty: st.dataframe(df,use_container_width=True,hide_index=True)
            else: st.info("No action-item signals were extracted.")
    with T3:
        st.subheader("Generated Project Documentation")
        st.caption("Generated user stories are drafts. Review and approve them before using them as project commitments.")
        for label,key,filename in [("User Stories","user_stories","user_stories.csv"),("Risk Register","risk_register","risk_register.csv"),("Action Items","generated_action_items","action_items.csv")]:
            df=pd.DataFrame(analysis.get(key,[]))
            st.markdown(f"**{label}**")
            if not df.empty:
                st.dataframe(df,use_container_width=True,hide_index=True)
                st.download_button(f"Download {label} CSV",df.to_csv(index=False).encode("utf-8-sig"),filename,"text/csv",key=f"download_{key}")
            else: st.info(f"No {label.lower()} were generated.")
    with T4:
        st.subheader("Grounded Project Assistant")
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]): st.markdown(msg["content"])
        question=st.chat_input("Ask about project scope, risks, blockers, deliverables or schedule…")
        if question:
            st.session_state.chat_history.append({"role":"user","content":question})
            with st.chat_message("user"): st.markdown(question)
            retrieved=project.kb.retrieve(question,top_k=5)
            answer=answer_project_question(question,retrieved,provider,api_key,model_name)
            st.session_state.chat_history.append({"role":"assistant","content":answer})
            with st.chat_message("assistant"):
                st.markdown(answer)
                if retrieved:
                    with st.expander("Retrieved evidence"): 
                        for chunk in retrieved: st.markdown(f"**{chunk['source_file']}** · score {chunk['score']:.3f}"); st.code(chunk['raw_text'])
    with T5:
        st.subheader("Indexed Documents & Chunk Explorer")
        st.write(f"**{len(project.documents)} documents · {len(project.kb.chunks)} chunks**")
        for doc in project.documents:
            with st.expander(f"{doc['source_file']} · {doc['doc_type']} · {doc['doc_date']}"):
                st.caption(f"{doc['char_count']:,} extracted characters")
                st.text(doc['text'][:20000])
        st.markdown("**Search indexed evidence**")
        query=st.text_input("Enter keywords or a question",key="kb_search")
        if query:
            for chunk in project.kb.retrieve(query,top_k=8):
                st.markdown(f"**{chunk['source_file']}** · relevance {chunk['score']:.3f}")
                st.write(chunk['raw_text'])
