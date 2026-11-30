# Module 5 · GenAI Deployment (NTU AI Engineering)

From a single LangGraph chat turn to a research-routed, multi-agent blog writer, each step a working Streamlit app.

Coursework from **Module 5** of NTU PACE's *SCTP Advanced Professional Certificate in AI Engineering* (Cohort 1F, Nov 2026). Portfolio: **[jefkong77.github.io](https://jefkong77.github.io)**

![Module 5 · GenAI Deployment infographic](docs/module5-infographic.png)

> The infographic is also available as a scalable [SVG](docs/module5-infographic.svg).

---

## Big picture

Every lesson keeps the same split: a **LangGraph backend** (the agent) and a **Streamlit frontend** (the user interface). Each lesson adds one capability to that pair.

| Lesson | Capability added | Notebook | App files |
|---|---|---|---|
| 5.1 LLMs, RAG basics & setup | First chat app: one graph, one UI, memory per thread | `01_first_streamlit_chatbot.ipynb` | `langgraph_backend.py`, `1-streamlit_frontend.py` |
| 5.2 RAG Fundamentals I | Streaming replies; chats saved to SQLite so they survive a restart | `02_streaming_responses.ipynb`, `03_persistent_sessions.ipynb` | `langgraph_database_backend.py`, `streamlit_frontend_database.py`, `test_backend.py` |
| 5.3 RAG Fundamentals II | Tool-calling agent UI; chat with an uploaded PDF (RAG with FAISS) | `04_tool_calling_agent_ui.ipynb`, `05_rag_chatbot_pdf_upload.ipynb` | `langgraph_tool_backend.py`, `streamlit_frontend_tool.py`, `langraph_rag_backend.py`, `streamlit_rag_frontend.py` |
| 5.4 Guest speaker | Industry perspective | – | – |
| 5.5 Agentic AI | Human-in-the-loop approval; subgraphs | `06_human_in_the_loop.ipynb`, `07_subgraphs.ipynb` | `2_hitl.py` |
| 5.6 AI Frameworks I | Blog-writing agent: parallel workers with `Send`, typed plans with Pydantic | `08_bwa_basic_send.ipynb`, `09_bwa_pydantic_schemas.ipynb` | – |
| 5.7 AI Frameworks II | Research routing with Tavily, generated images, full Streamlit app | `10_bwa_research_routing.ipynb`, `11_bwa_images_and_streamlit.ipynb` | `bwa_backend.py`, `bwa_frontend.py` |

Reference solutions for all 11 notebooks are in `Solutions/`.

## Mental model

```
User ──► Streamlit UI ──► LangGraph graph ──► LLM / tools / retriever
              ▲                  │
              └── streamed reply ┘     state saved per thread (checkpointer)
```

- **State** is the shared notebook every node reads and writes.
- **Nodes** do one job each: call the model, run a tool, retrieve, write a section.
- **Edges and routers** decide what runs next, and `Send` runs many workers in parallel.
- **Checkpointers** (`InMemorySaver`, then `SqliteSaver`) give each conversation a `thread_id` and a memory.

## Highlights

- **PDF RAG chatbot (5.3).** The uploaded PDF is split into 1,000-character chunks with 200 overlap, embedded with `text-embedding-3-small`, indexed in FAISS, and exposed to the agent as a retrieval tool. The model chooses between that tool and web search, and SQLite keeps each thread.
- **Human-in-the-loop (5.5).** `interrupt()` pauses the graph before a sensitive action, and `Command(resume=...)` continues it after a person decides.
- **Blog-writing agent (5.6–5.7).**
  1. A router decides whether research is needed (closed-book, hybrid or open-book).
  2. Tavily gathers dated evidence.
  3. An orchestrator plans typed section tasks.
  4. `Send` dispatches parallel writers that cite only the evidence they were given.
  5. A reducer subgraph merges the sections and adds generated images, with a fallback if image generation fails.

  Demo: `5.7_AI_Frameworks_II/11_demo_blog_writing_agent.mp4`.

## Tools

Python · LangGraph · LangChain · OpenAI (chat, embeddings, images) · Pydantic · Streamlit · FAISS · pypdf · Tavily · DuckDuckGo search · SQLite · Jupyter

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r 5.1_LLMs_RAG_Basics_and_Setup/requirements.txt
cp 5.1_LLMs_RAG_Basics_and_Setup/env.example .env      # then add your own API keys
python check_tavily.py                                 # optional: confirms the Tavily key works

# Run any lesson app from inside its folder, for example the PDF RAG chatbot:
cd 5.3_RAG_Fundamentals_II
streamlit run streamlit_rag_frontend.py
```

Keys go in `.env`, which `.gitignore` keeps out of Git. Never commit real keys.

## Notes

- This is my working copy of the Module 5 lessons. Slides, starter notebooks and the `Solutions/` folder are course materials from NTU and the instructors.
- See the portfolio for the Module 5 capstone, **Merlion Express**, an AI complaint-triage assistant: [jefkong77.github.io](https://jefkong77.github.io/#projects).
