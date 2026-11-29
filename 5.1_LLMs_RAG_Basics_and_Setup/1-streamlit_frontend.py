import streamlit as st
from langgraph_backend import chatbot
from langchain_core.messages import HumanMessage

# >>> Exercise 1: add st.set_page_config(...) here — it must be the FIRST st.* call <<<

CONFIG = {"configurable": {"thread_id": "thread-1"}}

if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

# >>> Exercise 2: add your clear-chat button here (before the render loop) <<<

# Replay conversation on every re-run
for message in st.session_state["message_history"]:
    with st.chat_message(message["role"]):
        st.text(message["content"])

user_input = st.chat_input("Type here")

if user_input:
    st.session_state["message_history"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.text(user_input)

    response = chatbot.invoke(
        {"messages": [HumanMessage(content=user_input)]},
        config=CONFIG
    )
    ai_message = response["messages"][-1].content

    st.session_state["message_history"].append({"role": "assistant", "content": ai_message})
    with st.chat_message("assistant"):
        st.text(ai_message)

    # >>> Exercise 3: add the message-count caption here <<<
