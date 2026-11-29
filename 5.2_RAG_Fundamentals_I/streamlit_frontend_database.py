import streamlit as st
from langgraph_database_backend import chatbot, retrieve_all_threads
from langchain_core.messages import HumanMessage
import uuid

def generate_thread_id():   return uuid.uuid4()

def reset_chat():
    tid = generate_thread_id()
    st.session_state["thread_id"] = tid
    add_thread(tid)
    st.session_state["message_history"] = []

def add_thread(tid):
    if tid not in st.session_state["chat_threads"]:
        st.session_state["chat_threads"].append(tid)

def load_conversation(tid):
    state = chatbot.get_state(config={"configurable": {"thread_id": tid}})
    return state.values.get("messages", [])

# Session initialisation
if "message_history" not in st.session_state:
    st.session_state["message_history"] = []
if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = generate_thread_id()
if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"] = retrieve_all_threads()

add_thread(st.session_state["thread_id"])

# Sidebar
st.sidebar.title("LangGraph Chatbot")
st.sidebar.caption(f'Active: {str(st.session_state["thread_id"])[:8]}...')
if st.sidebar.button("New Chat"):
    reset_chat()

st.sidebar.header("My Conversations")
for tid in st.session_state["chat_threads"][::-1]:
    # >>> Exercise 2: build a message-count label here and use it in the button below <<<
    if st.sidebar.button(str(tid)):
        st.session_state["thread_id"] = tid
        messages = load_conversation(tid)
        temp = []
        for msg in messages:
            role = "user" if isinstance(msg, HumanMessage) else "assistant"
            temp.append({"role": role, "content": msg.content})
        st.session_state["message_history"] = temp

# >>> Exercise 3: show the welcome banner here, only while message_history is empty <<<

# Main chat
for message in st.session_state["message_history"]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

user_input = st.chat_input("Type here")
if user_input:
    st.session_state["message_history"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.text(user_input)

    CONFIG = {"configurable": {"thread_id": st.session_state["thread_id"]}}
    with st.chat_message("assistant"):
        ai_message = st.write_stream(
            chunk.content for chunk, _ in chatbot.stream(
                {"messages": [HumanMessage(content=user_input)]},
                config=CONFIG, stream_mode="messages"
            )
        )
    st.session_state["message_history"].append({"role": "assistant", "content": ai_message})
