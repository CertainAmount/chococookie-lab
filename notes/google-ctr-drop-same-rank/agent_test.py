import warnings; warnings.simplefilter('always')
from langchain_openai import ChatOpenAI
from langchain.tools import tool
from langgraph.prebuilt import create_react_agent
@tool
def ping(x: str) -> str:
    """x를 돌려준다."""
    return x
model = ChatOpenAI(model="gpt-4o-mini", api_key="x", base_url="http://127.0.0.1:9/v1", max_retries=0, timeout=2)
def go(n, f):
    try: r = f(); print(n, 'OK', type(r).__name__); return r
    except Exception as e: print(n, type(e).__name__, str(e)[:260])
go('글의 코드 create_react_agent(model, tools, system_message)', lambda: create_react_agent(model, [ping], "You are an agent."))
a = go('prompt=로 고치면', lambda: create_react_agent(model, [ping], prompt="You are an agent."))
if a: go('글의 코드 agent.invoke([문장])', lambda: a.invoke(["Generate 5 random users."]))
if a: go('messages로 고치면(네트워크 없음)', lambda: a.invoke({"messages": [("user", "hi")]}))
from langchain.agents import create_agent; go('새 이름 create_agent', lambda: create_agent(model, [ping], system_prompt="You are an agent."))
