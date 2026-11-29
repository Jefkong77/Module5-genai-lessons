import uuid
import streamlit as st
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langgraph_tool_backend import chatbot, retrieve_all_threads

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
# >>> Exercise 2: initialise the tool log in session_state <<<
add_thread(st.session_state['thread_id'])

CONFIG = {'configurable': {'thread_id': st.session_state['thread_id']}}

# >>> Exercise 3: define the BLOCKED_TERMS list <<<

# ---------------- sidebar ----------------
st.sidebar.title('Tool-Calling Chatbot')
if st.sidebar.button('New Chat'):
    st.session_state['thread_id'] = str(uuid.uuid4())
    st.session_state['message_history'] = []
    add_thread(st.session_state['thread_id'])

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

# >>> Exercise 2: sidebar expander showing the tool log <<<

# ---------------- chat history ----------------
for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])

user_input = st.chat_input('Type here')

if user_input:
    # >>> Exercise 3: input guardrail — check user_input before anything below runs <<<
    st.session_state['message_history'].append({'role': 'user', 'content': user_input})
    with st.chat_message('user'):
        st.text(user_input)

    # >>> Exercise 2: compute the current turn number <<<

    with st.chat_message('assistant'):
        status_holder = {'box': None, 'tool': None}

        def ai_only_stream():
            for chunk, _ in chatbot.stream(
                {'messages': [HumanMessage(content=user_input)]},
                config=CONFIG, stream_mode='messages'
            ):
                if isinstance(chunk, ToolMessage):
                    # >>> Exercise 1: show the tool name in the running status label <<<
                    tool_name = getattr(chunk, 'name', 'tool')
                    status_holder['tool'] = tool_name
                    # >>> Exercise 2: record this tool call in the log <<<
                    if status_holder['box'] is None:
                        status_holder['box'] = st.status(f'🔧 Using {tool_name}...', expanded=True)
                    else:
                        status_holder['box'].update(label=f'🔧 Using {tool_name}...')
                if isinstance(chunk, AIMessage) and chunk.content:
                    yield chunk.content

        ai_message = st.write_stream(ai_only_stream())
        if status_holder['box']:
            # >>> Exercise 1: change the finished label after streaming completes <<<
            status_holder['box'].update(label=f"✅ {status_holder['tool']} finished",
                                        state='complete', expanded=False)

    st.session_state['message_history'].append({'role': 'assistant', 'content': ai_message})
