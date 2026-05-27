"""
Streamlit UI for SQL Querying Agents With Tools
"""

import streamlit as st
from sql_agents import init_db, set_connection, build_agent, run_query

st.set_page_config(page_title="SQL Query Agent", page_icon="🗄️", layout="wide")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Inter:wght@300;400;600&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .main-title { font-family: 'Space Mono', monospace; font-size: 2rem; font-weight: 700; color: #00E5FF; }
    .subtitle { color: #90A4AE; font-size: 0.9rem; margin-top: -10px; margin-bottom: 24px; }
    .node-badge { display: inline-block; padding: 3px 10px; border-radius: 12px;
        font-size: 0.75rem; font-weight: 600; font-family: 'Space Mono', monospace; margin-bottom: 6px; }
    .badge-agent { background: #1B5E20; color: #69F0AE; }
    .badge-tools { background: #4A148C; color: #EA80FC; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">SQL Query Agent</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Ask questions in plain English — the agent writes and runs the SQL</div>', unsafe_allow_html=True)
st.divider()

with st.sidebar:
    st.header("Configuration")
    api_key = st.text_input("OpenAI API Key", type="password", placeholder="sk-...")
    st.caption("Key is only held in memory for this session.")
    st.divider()
    st.header("Database")
    st.markdown("""
**Tables:**
- `Users` — 5 sample users
- `Orders` — 4 sample orders

**Schema:**
```
Users(id, name, email, signup_date)
Orders(id, user_id, amount, status, order_date)
```
    """)
    st.divider()
    st.header("Example Questions")
    examples = [
        "How many users have not placed any orders?",
        "What is the total revenue from completed orders?",
        "Which user has spent the most?",
        "Show all pending orders with user names.",
        "What is the average order amount?",
    ]
    for ex in examples:
        if st.button(ex, use_container_width=True):
            st.session_state["question"] = ex

col1, col2 = st.columns([3, 1])
with col1:
    question = st.text_input(
        "Ask a question about your database",
        value=st.session_state.get("question", ""),
        placeholder="e.g. How many users did not make any purchase?",
    )
with col2:
    st.write("")
    run_btn = st.button("Run Query", use_container_width=True, type="primary")

BADGE = {
    "Agent": ("badge-agent", "AGENT"),
    "tools": ("badge-tools", "TOOLS"),
}

if run_btn:
    if not api_key:
        st.error("Please enter your OpenAI API key in the sidebar.")
        st.stop()
    if not question.strip():
        st.error("Please enter a question.")
        st.stop()

    con = init_db()
    set_connection(con)
    agent = build_agent(api_key)

    st.divider()
    with st.spinner("Agent is thinking..."):
        steps, final_answer = run_query(agent, question)

    st.subheader("Final Answer")
    st.success(final_answer)

    with st.expander("Show agent steps"):
        for node, messages in steps:
            cls, label = BADGE.get(node, ("badge-agent", node.upper()))
            st.markdown(f'<span class="node-badge {cls}">{label}</span>', unsafe_allow_html=True)
            for msg in messages:
                content = msg.content if hasattr(msg, "content") else str(msg)
                if content:
                    st.code(content, language="")
