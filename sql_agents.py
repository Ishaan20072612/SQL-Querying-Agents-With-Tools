"""
SQL Querying Agents With Tools
Core agent logic for LangGraph-based SQL query agent.
"""

import sqlite3
import os
from typing import TypedDict, Annotated, List
from langchain_core.tools import tool
from langchain_core.messages import AnyMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition


# ---------------------------------------------------------------------------
# Database Setup
# ---------------------------------------------------------------------------

def init_db(path: str = "/tmp/shop.db") -> sqlite3.Connection:
    con = sqlite3.connect(path, check_same_thread=False)
    con.execute("""CREATE TABLE IF NOT EXISTS Users(
        id INTEGER PRIMARY KEY, name TEXT, email TEXT, signup_date DATE)""")
    con.execute("""CREATE TABLE IF NOT EXISTS Orders(
        id INTEGER PRIMARY KEY, user_id INTEGER, amount REAL,
        status TEXT, order_date DATE, FOREIGN KEY(user_id) REFERENCES Users(id))""")

    if con.execute("SELECT COUNT(*) FROM Users").fetchone()[0] == 0:
        con.executemany("INSERT INTO Users VALUES (?,?,?,?)", [
            (1, 'Jack',  'jack@example.com',  '2024-05-01'),
            (2, 'Jark',  'jark@example.com',  '2024-05-05'),
            (3, 'Alice', 'alice@example.com', '2024-04-10'),
            (4, 'Bob',   'bob@example.com',   '2024-03-22'),
            (5, 'Carol', 'carol@example.com', '2024-06-01'),
        ])

    if con.execute("SELECT COUNT(*) FROM Orders").fetchone()[0] == 0:
        con.executemany("INSERT INTO Orders VALUES (?,?,?,?,?)", [
            (1, 1, 25000.0, 'Pending',    '2024-06-02'),
            (2, 2, 35000.0, 'On the way', '2024-07-02'),
            (3, 1, 12000.0, 'Completed',  '2024-07-15'),
            (4, 3, 8000.0,  'Completed',  '2024-07-20'),
        ])

    con.commit()
    return con


_con: sqlite3.Connection = None

def set_connection(con: sqlite3.Connection):
    global _con
    _con = con


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@tool
def get_schema() -> str:
    """Returns table schema from the SQLite database."""
    schema = ""
    for table in ["Users", "Orders"]:
        rows = _con.execute(f"PRAGMA table_info({table})").fetchall()
        cols = ", ".join([f"{r[1]} {r[2]}" for r in rows])
        schema += f"{table}({cols})\n"
    return schema.strip()


@tool
def execute_sql(query: str) -> str:
    """Execute a SQL query and return the results as a string."""
    try:
        result = _con.execute(query).fetchall()
        return str(result)
    except Exception as e:
        return f"Error: {str(e)}"


# ---------------------------------------------------------------------------
# Agent State & Graph
# ---------------------------------------------------------------------------

class AgentState(TypedDict):
    messages: Annotated[List[AnyMessage], add_messages]


def build_agent(openai_api_key: str):
    os.environ["OPENAI_API_KEY"] = openai_api_key
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    tools = [get_schema, execute_sql]
    llm_with_tools = llm.bind_tools(tools)

    def agent_node(state: AgentState):
        return {"messages": [llm_with_tools.invoke(state["messages"])]}

    builder = StateGraph(AgentState)
    builder.add_node("Agent", agent_node)
    builder.add_node("tools", ToolNode(tools))
    builder.add_edge(START, "Agent")
    builder.add_conditional_edges("Agent", tools_condition)
    builder.add_edge("tools", "Agent")
    return builder.compile()


def run_query(agent, user_question: str):
    inputs = {"messages": [HumanMessage(content=user_question)]}
    steps = []
    for output in agent.stream(inputs):
        for node, value in output.items():
            steps.append((node, value.get("messages", [])))
    final = steps[-1][1][-1].content if steps else "No response."
    return steps, final
