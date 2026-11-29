from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.sqlite import SqliteSaver   # SQLite 1/4: the checkpointer that writes to a .db file (pip: langgraph-checkpoint-sqlite)
from langgraph.graph.message import add_messages
from dotenv import load_dotenv
import sqlite3                                        # SQLite 2/4: Python's built-in driver, no install needed

load_dotenv()

llm = ChatOpenAI(model="gpt-4o-mini")

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

def chat_node(state: ChatState):
    return {"messages": [llm.invoke(state["messages"])]}

# SQLite 3/4: open (or create) chatbot.db in the folder you launch from.
# check_same_thread=False is required: Streamlit serves each browser session on its own thread.
conn = sqlite3.connect(database="chatbot.db", check_same_thread=False)
# SQLite 4/4: wrap the connection as a LangGraph checkpointer. This is the ONLY line that
# differs from NB 01/02's `checkpointer = InMemorySaver()` — the graph below is unchanged.
checkpointer = SqliteSaver(conn=conn)

graph = StateGraph(ChatState)
graph.add_node("chat_node", chat_node)
graph.add_edge(START, "chat_node")
graph.add_edge("chat_node", END)
chatbot = graph.compile(checkpointer=checkpointer)

def retrieve_all_threads():
    # Reads every checkpoint in chatbot.db (thread_id=None means all threads) and
    # collects the distinct thread ids — the sidebar calls this to list past chats.
    all_threads = set()
    for checkpoint in checkpointer.list(None):
        all_threads.add(checkpoint.config["configurable"]["thread_id"])
    return list(all_threads)
