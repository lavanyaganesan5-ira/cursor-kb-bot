import streamlit as st
import json
import os
import anthropic

st.set_page_config(page_title="Cursor Support Assistant", page_icon="🤖", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&display=swap');
* { font-family: 'Inter', sans-serif; }
.block-container { padding: 2rem 3rem; max-width: 900px; margin: 0 auto; }
[data-testid="stSidebar"] { background: #4338ca !important; }
[data-testid="stSidebar"] * { color: #e0e7ff !important; }
[data-testid="stSidebar"] hr { border-color: #6366f1 !important; }
.header-box { background: white; border: 1px solid #e0e7ff; border-radius: 16px; padding: 1.5rem 2rem; margin-bottom: 1.5rem; }
.header-title { font-size: 18px; font-weight: 600; color: #1e1b4b; margin-bottom: 3px; }
.header-sub { font-size: 13px; color: #818cf8; }
.msg-bot { background: #f5f3ff; border: 1px solid #e0e7ff; border-radius: 2px 14px 14px 14px; padding: 12px 16px; margin-bottom: 12px; font-size: 14px; color: #1e1b4b; line-height: 1.65; }
.msg-user { background: #6366f1; color: white; border-radius: 14px 2px 14px 14px; padding: 12px 16px; margin-bottom: 12px; font-size: 14px; line-height: 1.65; }
.response-box { background: #f5f3ff; border-left: 3px solid #6366f1; border-radius: 0 10px 10px 0; padding: 11px 14px; font-size: 13px; color: #3730a3; line-height: 1.65; margin: 10px 0; }
</style>
""", unsafe_allow_html=True)

CURSOR_DOCS = """
# Cursor Documentation

## Pricing & Plans
- Free tier: 2000 completions, limited slow requests
- Pro plan: $20/month — unlimited completions, 500 fast requests/month, unlimited slow requests
- Business plan: $40/user/month — everything in Pro plus admin dashboard, SSO, enforce privacy mode
- Max Mode: additional credits on top of subscription for using the most powerful models (Claude Opus, GPT-4o)
- Usage-based pricing available for API access
- Student plans available with verification
- Billing is prorated when upgrading/downgrading

## Context & Indexing
- Cursor indexes your codebase to provide AI with relevant context
- Use .cursorignore to exclude large folders (node_modules, .next, dist, build)
- Codebase indexing can be disabled in Settings → Features
- Large repos consume more tokens — keep context focused

## Models Available
- Claude Sonnet 4, Claude Opus 4 (Anthropic)
- GPT-4o, GPT-4 (OpenAI)
- Deepseek models
- Max Mode uses more tokens but gives better results for complex tasks

## Composer & Chat
- Composer: multi-file AI editing — use for large refactors
- Chat: single-file context questions and quick edits
- Plan Mode: Composer plans before executing changes
- Sub-agents: Composer can spawn sub-agents for parallel tasks

## MCP (Model Context Protocol)
- MCP lets Cursor connect to external tools and data sources
- Configure MCP servers in Settings → MCP
- Common MCPs: GitHub, Slack, Jira, databases, file systems

## Cursor Rules (.cursor/rules)
- Store project-specific instructions for the AI
- Place in .cursor/rules at workspace root
- Rules apply to all AI interactions in that workspace

## Performance & Troubleshooting
- High CPU: try disabling codebase indexing
- Slow responses: check internet connection, try different model
- Crashes: check Help → Open Logs Folder for crash logs
- M-series Mac issues: known performance issues being investigated
- Token usage high: add folders to .cursorignore, check Settings → Usage

## Common Issues
- Context window limits: break large tasks into smaller pieces
- Agent loops: set max steps limit in settings
- SSH/remote: Cursor supports remote development via SSH
"""

@st.cache_data
def load_forum_data():
    path = "sample_data/classified_topics.json"
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return json.load(f)

def build_context(question, posts):
    q = question.lower()
    keywords = [w for w in q.split() if len(w) > 3]
    scored = []
    for post in posts:
        title = post.get("title","").lower()
        summary = post.get("summary","").lower()
        score = sum(1 for kw in keywords if kw in title or kw in summary)
        if score > 0:
            scored.append((score, post))
    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:4]
    if not top:
        return ""
    context = "\n\nRelated community forum posts:\n"
    for _, post in top:
        context += f"- [{post.get('priority')}] {post.get('title')}: {post.get('summary')} (Suggested reply: {post.get('suggested_response','')})\n"
    return context

def get_answer(question, forum_posts, history):
    api_key = os.environ.get("ANTHROPIC_API_KEY","")
    if not api_key:
        return "⚠️ No API key found. Please set ANTHROPIC_API_KEY in your terminal."
    client = anthropic.Anthropic(api_key=api_key)
    forum_context = build_context(question, forum_posts)
    system = f"""You are a helpful Cursor support assistant. Answer questions about Cursor (the AI-powered IDE) clearly and accurately.

Be concise, friendly, and practical. Use numbered steps when relevant. If you're not sure, say so.

CURSOR DOCUMENTATION:
{CURSOR_DOCS}
{forum_context}"""

    messages = []
    for h in history[-6:]:
        if h["role"] in ["user","assistant"]:
            messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": question})

    try:
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1000,
            system=system,
            messages=messages
        )
        return response.content[0].text
    except Exception as e:
        return f"Error: {str(e)}"

forum_posts = load_forum_data()

with st.sidebar:
    st.markdown("## 🤖 Cursor KB Bot")
    st.markdown("---")
    st.markdown("**Sources**")
    st.markdown("📄 Cursor documentation")
    st.markdown(f"💬 {len(forum_posts)} forum posts")
    st.markdown("---")
    if st.button("🗑️ Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    st.markdown("---")
    st.markdown("**Lavanya Ganesan**")
    st.markdown("Support Engineering Leader")

st.markdown("""
<div class="header-box">
    <div class="header-title">🤖 Cursor Support Assistant</div>
    <div class="header-sub">📄 Cursor docs &nbsp;·&nbsp; 💬 Forum posts indexed</div>
</div>
""", unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

if not st.session_state.messages:
    st.markdown('<div class="msg-bot">👋 Hi! Ask me anything about Cursor — pricing, token usage, MCP setup, Composer, performance issues, and more.</div>', unsafe_allow_html=True)
    st.markdown("**Try asking:**")
    cols = st.columns(2)
    suggestions = [
        "What are Cursor pricing plans?",
        "How do I fix high token usage?",
        "What is Max Mode in Cursor?",
        "How do I set up MCP?",
        "Why is Cursor slow on Mac?",
        "What goes in .cursorignore?"
    ]
    for i, s in enumerate(suggestions):
        with cols[i % 2]:
            if st.button(s, key=f"s{i}", use_container_width=True):
                st.session_state.messages.append({"role":"user","content":s})
                with st.spinner("Thinking..."):
                    answer = get_answer(s, forum_posts, st.session_state.messages)
                st.session_state.messages.append({"role":"assistant","content":answer})
                st.rerun()

for msg in st.session_state.messages:
    if msg["role"] == "user":
        st.markdown(f'<div class="msg-user">{msg["content"]}</div>', unsafe_allow_html=True)
    else:
        st.markdown(msg["content"].replace("# ","**").replace("## ","**").replace("### ","**"))

question = st.chat_input("Ask anything about Cursor...")
if question:
    st.session_state.messages.append({"role":"user","content":question})
    with st.spinner("Searching docs and forum..."):
        answer = get_answer(question, forum_posts, st.session_state.messages)
    st.session_state.messages.append({"role":"assistant","content":answer})
    st.rerun()

st.markdown("<hr style='border:none;border-top:1px solid #e0e7ff;margin:2rem 0 0.5rem'>", unsafe_allow_html=True)
st.caption("Built by Lavanya Ganesan")
