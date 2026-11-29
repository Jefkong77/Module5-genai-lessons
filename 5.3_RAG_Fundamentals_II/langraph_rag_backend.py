# Backend for the RAG chatbot with PDF upload (NB 05).
# The Streamlit frontend imports chatbot, ingest_pdf and retrieve_all_threads.
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
from langchain_core.messages import BaseMessage, SystemMessage
from langgraph.graph import StateGraph, START
from langgraph.graph.message import add_messages
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.prebuilt import ToolNode, tools_condition
from typing import TypedDict, Annotated, Optional, Dict, Any
from dotenv import load_dotenv
import sqlite3, tempfile, os

load_dotenv()
llm = ChatOpenAI(model='gpt-4o-mini')
embeddings = OpenAIEmbeddings(model='text-embedding-3-small')

# ---------------- per-thread retriever store ----------------
# In-memory — resets when the Streamlit server restarts.
# >>> Exercise 2/3: port your changes here <<<
_THREAD_RETRIEVERS: Dict[str, Any] = {}
_THREAD_METADATA: Dict[str, dict] = {}

def _get_retriever(thread_id: Optional[str]):
    if thread_id and thread_id in _THREAD_RETRIEVERS:
        return _THREAD_RETRIEVERS[thread_id]
    return None

# ---------------- PDF ingestion ----------------
def ingest_pdf(file_bytes: bytes, thread_id: str, filename: Optional[str] = None) -> dict:
    # >>> Exercise 2/3: port your changes here <<<
    if not file_bytes:
        raise ValueError('No bytes received for ingestion.')

    # Write bytes to a temp file so PyPDFLoader can read it
    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        docs = PyPDFLoader(tmp_path).load()
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000, chunk_overlap=200
        )
        chunks = splitter.split_documents(docs)
        vector_store = FAISS.from_documents(chunks, embeddings)
        retriever = vector_store.as_retriever(search_kwargs={'k': 4})

        _THREAD_RETRIEVERS[str(thread_id)] = retriever
        metadata = {
            'filename': filename or os.path.basename(tmp_path),
            'documents': len(docs),
            'chunks': len(chunks),
        }
        _THREAD_METADATA[str(thread_id)] = metadata
        return metadata
    finally:
        try: os.remove(tmp_path)
        except OSError: pass

# ---------------- tools ----------------
@tool
def rag_tool(query: str, thread_id: Optional[str] = None) -> dict:
    'Retrieve relevant information from the uploaded PDF for this chat thread. Always include thread_id.'
    # >>> Exercise 2/3: port your changes here <<<
    retriever = _get_retriever(thread_id)
    if retriever is None:
        return {'error': 'No document indexed. Upload a PDF first.', 'query': query}
    results = retriever.invoke(query)
    return {
        'query': query,
        'context': [doc.page_content for doc in results],
        'source': _THREAD_METADATA.get(str(thread_id), {}).get('filename'),
    }

search_tool = DuckDuckGoSearchRun(region='us-en')
tools = [search_tool, rag_tool]
llm_with_tools = llm.bind_tools(tools)

# ---------------- graph ----------------
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

def chat_node(state: ChatState, config=None) -> dict:
    thread_id = None
    if config and isinstance(config, dict):
        thread_id = config.get('configurable', {}).get('thread_id')

    # Inject thread_id into the system prompt so the LLM passes it to rag_tool
    system = SystemMessage(content=(
        'You are a helpful assistant. '
        'For questions about the uploaded PDF, call rag_tool with the '
        f'thread_id "{thread_id}". '
        'You can also use web search. '
        'If no document is available, ask the user to upload a PDF first.'
    ))
    messages = [system] + list(state['messages'])
    response = llm_with_tools.invoke(messages, config=config)
    return {'messages': [response]}

tool_node = ToolNode(tools)
conn = sqlite3.connect('chatbot.db', check_same_thread=False)
checkpointer = SqliteSaver(conn=conn)

g = StateGraph(ChatState)
g.add_node('chat_node', chat_node)
g.add_node('tools', tool_node)
g.add_edge(START, 'chat_node')
g.add_conditional_edges('chat_node', tools_condition)
g.add_edge('tools', 'chat_node')
chatbot = g.compile(checkpointer=checkpointer)

def retrieve_all_threads():
    return list({c.config['configurable']['thread_id'] for c in checkpointer.list(None)})
