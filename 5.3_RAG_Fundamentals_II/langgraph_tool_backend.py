from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
from dotenv import load_dotenv
import sqlite3

load_dotenv()
llm = ChatOpenAI(model="gpt-4o-mini")
search_tool = DuckDuckGoSearchRun(region="us-en")

@tool
def calculator(first_num: float, second_num: float, operation: str) -> dict:
    "Perform arithmetic on two numbers. Supported: add, sub, mul, div."
    ops = {"add": lambda a,b: a+b, "sub": lambda a,b: a-b,
           "mul": lambda a,b: a*b, "div": lambda a,b: a/b if b else None}
    if operation not in ops: return {"error": "Use add/sub/mul/div"}
    r = ops[operation](first_num, second_num)
    return {"result": r} if r is not None else {"error": "Division by zero"}

tools = [search_tool, calculator]
llm_with_tools = llm.bind_tools(tools)

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

def chat_node(state: ChatState):
    return {"messages": [llm_with_tools.invoke(state["messages"])]}

tool_node = ToolNode(tools)
conn = sqlite3.connect(database="chatbot.db", check_same_thread=False)
checkpointer = SqliteSaver(conn=conn)

graph = StateGraph(ChatState)
graph.add_node("chat_node", chat_node)
graph.add_node("tools", tool_node)
graph.add_edge(START, "chat_node")
graph.add_conditional_edges("chat_node", tools_condition)
graph.add_edge("tools", "chat_node")
chatbot = graph.compile(checkpointer=checkpointer)

def retrieve_all_threads():
    return list({c.config["configurable"]["thread_id"] for c in checkpointer.list(None)})