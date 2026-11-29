import os, sys
from dotenv import load_dotenv, find_dotenv

path = find_dotenv(usecwd=True)
print("Python  :", sys.executable)
print(".env    :", path or "NOT FOUND")
load_dotenv(path)

k = os.getenv("TAVILY_API_KEY", "")
print("Key set :", bool(k), "| starts with tvly-:", k.startswith("tvly-"), "| length:", len(k))
if not k.startswith("tvly-"):
    sys.exit("STOP: key missing or malformed - recheck Step C")

from tavily import TavilyClient
r = TavilyClient(api_key=k).search("LangGraph StateGraph", max_results=2)
for item in r.get("results", []):
    print("OK ->", item["title"][:60], "|", item["url"])
