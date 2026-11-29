import uuid
import streamlit as st
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langraph_rag_backend import chatbot, retrieve_all_threads, ingest_pdf

# ---------------- session setup ----------------
def add_thread(tid):
    if tid not in st.session_state['chat_threads']:
        st.session_state['chat_threads'].append(tid)

if 'chat_threads' not in st.session_state:
    st.session_state['chat_threads'] = retrieve_all_threads()
if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = str(uuid.uuid4())
if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []
if 'ingested_docs' not in st.session_state:
    st.session_state['ingested_docs'] = {}
add_thread(st.session_state['thread_id'])

CONFIG = {'configurable': {'thread_id': st.session_state['thread_id']}}

# ---------------- sidebar ----------------
st.sidebar.title('RAG Chatbot')
if st.sidebar.button('New Chat'):
    st.session_state['thread_id'] = str(uuid.uuid4())
    st.session_state['message_history'] = []
    add_thread(st.session_state['thread_id'])

# PDF upload — each thread indexes its own document (Step 8 pattern)
uploaded_pdf = st.sidebar.file_uploader('Upload a PDF', type=['pdf'])
if uploaded_pdf:
    thread_key = str(st.session_state['thread_id'])
    thread_docs = st.session_state['ingested_docs'].setdefault(thread_key, {})
    if uploaded_pdf.name in thread_docs:
        st.sidebar.info('Already processed for this chat.')
    else:
        with st.sidebar.status('Indexing PDF...') as status:
            meta = ingest_pdf(
                uploaded_pdf.getvalue(),
                thread_id=thread_key,
                filename=uploaded_pdf.name,
            )
            thread_docs[uploaded_pdf.name] = meta
            # >>> Exercise 1: update the status label below <<<
            status.update(label='PDF indexed', state='complete')
        # >>> Exercise 1: confirmation card in the main chat area <<<

# Documents indexed for the current thread
for name, m in st.session_state['ingested_docs'].get(str(st.session_state['thread_id']), {}).items():
    st.sidebar.caption(f"{m['filename']} — {m['documents']} pages, {m['chunks']} chunks")

st.sidebar.header('My Conversations')
for tid in st.session_state['chat_threads'][::-1]:
    if st.sidebar.button(str(tid)):
        st.session_state['thread_id'] = tid
        state = chatbot.get_state(config={'configurable': {'thread_id': tid}})
        history = []
        for m in state.values.get('messages', []):
            if isinstance(m, HumanMessage):
                history.append({'role': 'user', 'content': m.content})
            elif isinstance(m, AIMessage) and m.content:
                history.append({'role': 'assistant', 'content': m.content})
        st.session_state['message_history'] = history

# ---------------- chat history ----------------
for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])

user_input = st.chat_input('Ask about your PDF (or anything else)')

if user_input:
    st.session_state['message_history'].append({'role': 'user', 'content': user_input})
    with st.chat_message('user'):
        st.text(user_input)

    with st.chat_message('assistant'):
        status_holder = {'box': None}

        def ai_only_stream():
            for chunk, _ in chatbot.stream(
                {'messages': [HumanMessage(content=user_input)]},
                config=CONFIG, stream_mode='messages'
            ):
                if isinstance(chunk, ToolMessage):
                    tool_name = getattr(chunk, 'name', 'tool')
                    if status_holder['box'] is None:
                        status_holder['box'] = st.status(f'Using {tool_name}...', expanded=True)
                    else:
                        status_holder['box'].update(label=f'Using {tool_name}...')
                if isinstance(chunk, AIMessage) and chunk.content:
                    yield chunk.content

        ai_message = st.write_stream(ai_only_stream())

        if status_holder['box']:
            status_holder['box'].update(label='Done', state='complete', expanded=False)

    st.session_state['message_history'].append({'role': 'assistant', 'content': ai_message})
