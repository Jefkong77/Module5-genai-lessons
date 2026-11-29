from langgraph_backend import chatbot
from langchain_core.messages import HumanMessage

cfg_a = {"configurable": {"thread_id": "A"}}
cfg_b = {"configurable": {"thread_id": "B"}}

chatbot.invoke({"messages": [HumanMessage("My name is Jeffrey.")]}, config=cfg_a)

r_a = chatbot.invoke({"messages": [HumanMessage("What is my name?")]}, config=cfg_a)
r_b = chatbot.invoke({"messages": [HumanMessage("What is my name?")]}, config=cfg_b)

print("Thread A:", r_a["messages"][-1].content)
print("Thread B:", r_b["messages"][-1].content)
print("Messages in A:", len(r_a["messages"]))