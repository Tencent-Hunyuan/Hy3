"""Streamlit 前端：中国乘用车多文档 RAG 问答助手（专业版）

启动方式：
    streamlit run src/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd

from orchestrator import answer_stream

# ============================================================
# Page Config
# ============================================================
st.set_page_config(
    page_title="中国乘用车 RAG 问答助手",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# Custom CSS — 专业设计系统
# ============================================================
st.markdown("""
<style>
/* ---- 全局变量 ---- */
:root {
    --primary: #1a56db;
    --primary-light: #e8effd;
    --primary-dark: #0f3a9e;
    --success: #059669;
    --success-light: #ecfdf5;
    --warning: #d97706;
    --warning-light: #fffbeb;
    --danger: #dc2626;
    --danger-light: #fef2f2;
    --gray-50: #f9fafb;
    --gray-100: #f3f4f6;
    --gray-200: #e5e7eb;
    --gray-300: #d1d5db;
    --gray-500: #6b7280;
    --gray-700: #374151;
    --gray-900: #111827;
}

/* ---- 全局字体 ---- */
* { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif; }

/* ---- 隐藏 Streamlit 默认元素 ---- */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }

/* ---- 主背景 ---- */
.main { background: var(--gray-50); }
.stApp { background: var(--gray-50); }

/* ---- 顶部横幅 ---- */
.hero-banner {
    background: linear-gradient(135deg, var(--primary-dark) 0%, var(--primary) 50%, #3b82f6 100%);
    padding: 1.8rem 2rem;
    border-radius: 16px;
    margin-bottom: 1.2rem;
    color: white;
    position: relative;
    overflow: hidden;
}
.hero-banner::after {
    content: '';
    position: absolute;
    top: -50%;
    right: -10%;
    width: 300px;
    height: 300px;
    background: rgba(255,255,255,0.04);
    border-radius: 50%;
}
.hero-title {
    font-size: 1.6rem;
    font-weight: 700;
    letter-spacing: -0.5px;
    margin-bottom: 0.2rem;
}
.hero-subtitle {
    font-size: 0.88rem;
    opacity: 0.85;
    font-weight: 400;
}
.hero-stats {
    display: flex;
    gap: 2rem;
    margin-top: 1rem;
    font-size: 0.8rem;
    opacity: 0.9;
}
.hero-stats span { display: flex; align-items: center; gap: 0.35rem; }
.hero-stats .dot {
    width: 6px; height: 6px;
    border-radius: 50%;
    background: #34d399;
    display: inline-block;
}

/* ---- 侧边栏 ---- */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%);
    border-right: 1px solid var(--gray-200);
}
[data-testid="stSidebar"] .stMarkdown h3 {
    font-size: 0.95rem;
    font-weight: 600;
    color: var(--gray-900);
}

/* 侧边栏设置卡片 */
.setting-card {
    background: white;
    border: 1px solid var(--gray-200);
    border-radius: 10px;
    padding: 0.8rem 1rem;
    margin-bottom: 0.6rem;
}
.setting-card h4 {
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--gray-500);
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-bottom: 0.4rem;
}

/* 清空按钮 */
.stButton > button {
    background: white !important;
    border: 1px solid var(--gray-300) !important;
    color: var(--gray-700) !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    transition: all 0.2s;
}
.stButton > button:hover {
    border-color: var(--danger) !important;
    color: var(--danger) !important;
    background: var(--danger-light) !important;
}

/* ---- 聊天消息 ---- */
[data-testid="stChatMessage"] {
    background: white;
    border-radius: 12px;
    padding: 1rem 1.2rem !important;
    margin-bottom: 0.8rem !important;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    border: 1px solid var(--gray-100);
}

/* ---- 分类标签 ---- */
.category-tag {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
    margin-bottom: 0.6rem;
}
.cat-doc    { background: var(--primary-light); color: var(--primary); }
.cat-data   { background: var(--success-light); color: var(--success); }
.cat-hybrid { background: var(--warning-light); color: var(--warning); }
.cat-reject { background: var(--danger-light); color: var(--danger); }

/* ---- 回答文本 ---- */
.answer-text {
    line-height: 1.9;
    color: var(--gray-700);
    font-size: 0.95rem;
}
.answer-text strong { color: var(--gray-900); }
.answer-text li { margin-bottom: 0.3rem; }

/* ---- 引用面板 ---- */
[data-testid="stExpander"] {
    border: none !important;
    box-shadow: none !important;
}
[data-testid="stExpander"] > div:first-child {
    border: 1px solid var(--gray-200);
    border-radius: 10px;
}
[data-testid="stExpander"] > div:first-child:hover {
    border-color: var(--primary);
}

.source-card {
    display: flex;
    align-items: flex-start;
    gap: 0.75rem;
    background: var(--gray-50);
    border: 1px solid var(--gray-200);
    border-radius: 10px;
    padding: 0.75rem 1rem;
    margin-bottom: 0.5rem;
    transition: all 0.15s;
}
.source-card:hover { border-color: var(--primary-light); background: white; }
.source-index {
    width: 28px; height: 28px;
    background: var(--primary);
    color: white;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.75rem;
    font-weight: 700;
    flex-shrink: 0;
}
.source-meta {
    font-size: 0.78rem;
    color: var(--gray-500);
    margin-top: 0.25rem;
}
.source-meta strong { color: var(--gray-700); }
.source-snippet {
    font-size: 0.82rem;
    color: var(--gray-700);
    line-height: 1.5;
    margin-top: 0.2rem;
}

/* ---- 图表容器 ---- */
.chart-container {
    background: var(--gray-50);
    border: 1px solid var(--gray-200);
    border-radius: 10px;
    padding: 0.6rem 1rem 0.2rem 1rem;
    margin-top: 0.8rem;
}
.chart-title {
    font-size: 0.75rem;
    font-weight: 600;
    color: var(--gray-500);
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-bottom: 0.2rem;
}

/* ---- 欢迎状态 ---- */
.welcome-container {
    text-align: center;
    padding: 3rem 1rem;
}
.welcome-icon {
    font-size: 3rem;
    margin-bottom: 1rem;
}
.welcome-title {
    font-size: 1.3rem;
    font-weight: 700;
    color: var(--gray-900);
    margin-bottom: 0.3rem;
}
.welcome-desc {
    color: var(--gray-500);
    font-size: 0.9rem;
    margin-bottom: 2rem;
}
.suggestion-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 0.6rem;
    justify-content: center;
}
.suggestion-pill {
    display: inline-block;
    padding: 0.5rem 1.2rem;
    background: white;
    border: 1px solid var(--gray-200);
    border-radius: 20px;
    font-size: 0.85rem;
    color: var(--gray-700);
    cursor: pointer;
    transition: all 0.15s;
    white-space: nowrap;
}
.suggestion-pill:hover {
    border-color: var(--primary);
    color: var(--primary);
    background: var(--primary-light);
}

/* ---- 底部信息栏 ---- */
.footer-bar {
    text-align: center;
    padding: 1.5rem 0 0.5rem 0;
    color: var(--gray-500);
    font-size: 0.78rem;
}

/* ---- 输入框 ---- */
[data-testid="stChatInput"] textarea {
    border-radius: 12px !important;
    border: 1.5px solid var(--gray-300) !important;
    min-height: 48px !important;
}
[data-testid="stChatInput"] textarea:focus {
    border-color: var(--primary) !important;
    box-shadow: 0 0 0 3px rgba(26,86,219,0.1) !important;
}

/* ---- 最新回答高亮（淡入动画） ---- */
@keyframes highlight-fade {
    0%   { box-shadow: 0 0 0 3px rgba(26,86,219,0.25); background: #f0f6ff; }
    100% { box-shadow: 0 1px 3px rgba(0,0,0,0.06); background: white; }
}
[data-testid="stChatMessage"]:has(.latest-tag) {
    animation: highlight-fade 1.6s ease-out;
    border: 1.5px solid var(--primary-light) !important;
}
.latest-tag {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    background: var(--primary);
    color: white;
    font-size: 0.68rem;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 10px;
    margin-bottom: 0.5rem;
    letter-spacing: 0.3px;
}
.latest-tag::before {
    content: '';
    width: 6px; height: 6px;
    border-radius: 50%;
    background: #34d399;
    animation: pulse 1.4s infinite;
}
@keyframes pulse {
    0%, 100% { opacity: 1; }
    50%      { opacity: 0.4; }
}

/* 用户最新消息气泡 */
[data-testid="stChatMessage"]:has(.latest-user-tag) {
    border-color: var(--primary) !important;
}

/* ---- Slider ---- */
[data-testid="stSlider"] > div:first-child > div {
    background: var(--primary) !important;
}

/* ---- 滚动条 ---- */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--gray-300); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--gray-500); }
</style>
""", unsafe_allow_html=True)

# ============================================================
# Sidebar — 专业控制面板
# ============================================================
with st.sidebar:
    # Logo 区
    st.markdown(
        '<div style="display:flex;align-items:center;gap:0.5rem;padding:0.5rem 0 1rem 0;">'
        '<span style="font-size:1.8rem;">🚗</span>'
        '<span style="font-size:1.1rem;font-weight:700;color:#111827;">Vehicle RAG</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown("#### 🔍 检索设置")

    doc_filter = st.selectbox(
        "数据源范围",
        options=["全部文档", "政策文件", "学术论文"],
        index=0,
        help="限制向量检索的文档类型",
    )
    doc_type_map = {"全部文档": None, "政策文件": "policy", "学术论文": "paper"}

    top_k = st.slider(
        "召回片段数",
        min_value=3, max_value=15, value=8, step=1,
        help="每次检索匹配的文档片段数量",
    )

    score_threshold = st.slider(
        "相似度阈值",
        min_value=20, max_value=80, value=35, step=5,
        help="低于此阈值的结果将被过滤（缩放 0.01x）",
    )

    st.divider()

    if st.button("🗑️ 清空对话历史", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.divider()

    # 能力说明
    st.markdown("#### 💡 能力范围")
    st.markdown("""
    <div style="font-size:0.82rem;line-height:1.7;color:#6b7280;">
    📄&nbsp; 政策条款解读<br>
    📚&nbsp; 学术论文问答<br>
    📊&nbsp; 销量趋势分析<br>
    👥&nbsp; 人口数据查询<br>
    🔀&nbsp; 跨文档混合检索
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    st.markdown(
        '<div style="font-size:0.72rem;color:#9ca3af;text-align:center;">'
        '向量库 281 fragments · Model Hy3'
        '</div>',
        unsafe_allow_html=True,
    )

# ============================================================
# Header Banner
# ============================================================
st.markdown("""
<div class="hero-banner">
    <div class="hero-title">中国乘用车多文档 RAG 问答助手</div>
    <div class="hero-subtitle">基于深度语义检索，覆盖政策法规、学术论文与市场数据的可信智能问答系统</div>
    <div class="hero-stats">
        <span><span class="dot"></span> 3 份 PDF · 2 篇论文 + 1 份政策</span>
        <span><span class="dot"></span> 10 份数据表 · 销量 + 人口</span>
        <span><span class="dot"></span> 全链路溯源 · 逐条引用</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ============================================================
# Session State
# ============================================================
if "messages" not in st.session_state:
    st.session_state.messages = []


# ============================================================
# Helper — 分类标签
# ============================================================
def category_badge(cat: str) -> str:
    return {"doc_qa": "📄 文档问答", "data_qa": "📊 数据查询",
            "hybrid": "🔀 混合分析", "reject": "⚠️ 无法回答"}.get(cat, cat)


def category_class(cat: str) -> str:
    return {"doc_qa": "cat-doc", "data_qa": "cat-data",
            "hybrid": "cat-hybrid", "reject": "cat-reject"}.get(cat, "")


# ============================================================
# Helper — 渲染引用
# ============================================================
def render_sources(sources: list[dict]):
    if not sources:
        return
    with st.expander(f"📎 引用来源 · {len(sources)} 条", expanded=False):
        for i, s in enumerate(sources, 1):
            st.markdown(
                f"""<div class="source-card">
                <div class="source-index">{i}</div>
                <div>
                    <strong style="color:#111827;">{s['source'][:70]}</strong>
                    <div class="source-meta">
                        第 <strong>{s['page']}</strong> 页 &nbsp;·&nbsp; 相似度 <strong>{s['score']:.3f}</strong>
                    </div>
                    <div class="source-snippet">{s['snippet'][:200]}…</div>
                </div>
                </div>""",
                unsafe_allow_html=True,
            )


# ============================================================
# Helper — 渲染图表
# ============================================================
def render_chart(chart_data: list[dict]):
    if not chart_data or len(chart_data) < 2:
        return
    sample = chart_data[0]
    df = pd.DataFrame(chart_data)

    st.markdown('<div class="chart-container">', unsafe_allow_html=True)

    if "绝对量_万辆" in sample:
        st.markdown('<div class="chart-title">📈 销量趋势（万辆）</div>', unsafe_allow_html=True)
        chart_df = df.set_index("年份")["绝对量_万辆"]
        st.line_chart(chart_df, height=260, color="#1a56db")

    elif "值" in sample:
        # 区分城镇化率 vs 人口等
        label = "城镇化率 (%)" if any(r.get("地区") for r in chart_data) else "数值"
        st.markdown(f'<div class="chart-title">📈 {label}</div>', unsafe_allow_html=True)
        chart_df = df.set_index("年份")["值"]
        st.line_chart(chart_df, height=260, color="#059669")

    st.markdown('</div>', unsafe_allow_html=True)


# ============================================================
# Welcome Screen
# ============================================================
def render_welcome():
    st.markdown("""
    <div class="welcome-container">
        <div class="welcome-icon">💬</div>
        <div class="welcome-title">开始提问吧</div>
        <div class="welcome-desc">尝试以下示例问题，或直接输入您关心的乘用车领域问题</div>
    </div>
    """, unsafe_allow_html=True)

    suggestions = [
        ("📄", "《关于促进汽车消费的若干措施》中新能源车的支持措施"),
        ("📚", "双积分政策对中国电动车销量有何影响"),
        ("📊", "2015到2024年 SUV 销量变化趋势如何"),
        ("👥", "全国城镇化率从2015到2024年提升了多少"),
    ]

    cols = st.columns(len(suggestions))
    for col, (icon, text) in zip(cols, suggestions):
        with col:
            st.markdown(
                f'<div style="background:white;border:1px solid #e5e7eb;border-radius:12px;'
                f'padding:1rem 0.8rem;text-align:center;cursor:pointer;transition:all 0.15s;'
                f'font-size:0.82rem;color:#374151;line-height:1.5;">'
                f'<div style="font-size:1.2rem;margin-bottom:0.3rem;">{icon}</div>{text}'
                f'</div>',
                unsafe_allow_html=True,
            )


# ============================================================
# Render Chat History
# ============================================================
def render_message(msg: dict):
    role = msg["role"]
    with st.chat_message(role):
        if role == "user":
            st.markdown(msg["content"])
        else:
            cat = msg.get("category", "")
            if cat:
                st.markdown(
                    f'<span class="category-tag {category_class(cat)}">{category_badge(cat)}</span>',
                    unsafe_allow_html=True,
                )
            st.markdown(f'<div class="answer-text">{msg["content"]}</div>', unsafe_allow_html=True)
            render_sources(msg.get("sources", []))
            render_chart(msg.get("chart_data", []))


# ---- 渲染全部历史 ----
if st.session_state.messages:
    for msg in st.session_state.messages:
        render_message(msg)
else:
    render_welcome()

# ============================================================
# Chat Input
# ============================================================
if prompt := st.chat_input("输入问题，如：SUV 销量趋势如何？"):
    # 用户消息
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown('<span class="latest-user-tag">你的提问</span>', unsafe_allow_html=True)
        st.markdown(prompt)

    # 自动滚动到页面底部（让旧回答滚出视口）
    components.html(
        """<script>
            const scrollBottom = () => {
                window.scrollTo({top: document.body.scrollHeight, behavior: 'smooth'});
            };
            scrollBottom();
            setTimeout(scrollBottom, 100);
            setTimeout(scrollBottom, 300);
            setTimeout(scrollBottom, 600);
        </script>""",
        height=0,
    )

    # Assistant — 流式输出
    with st.chat_message("assistant"):
        # 占位区
        placeholder = st.empty()
        category = None
        final_sources = []
        final_chart = []
        full_text = ""

        # 状态步骤（折叠在下面）
        status = st.status("正在处理…", expanded=False)

        with status:
            for chunk in answer_stream(
                prompt,
                top_k=top_k,
                doc_type=doc_type_map[doc_filter],
                score_threshold=score_threshold / 100.0,
            ):
                if chunk.is_final:
                    category = chunk.category
                    final_sources = chunk.sources
                    final_chart = chunk.chart_data
                else:
                    if category is None:
                        category = chunk.category
                        status.write(f"📋 路由：{category_badge(category)}")
                    full_text += chunk.token
                    # 逐字刷新（带闪烁光标）
                    placeholder.markdown(
                        f'<span class="latest-tag">最新回答</span>'
                        f'<span class="category-tag {category_class(category)}">{category_badge(category)}</span>'
                        f'<div class="answer-text">{full_text}▌</div>',
                        unsafe_allow_html=True,
                    )
            status.write("✅ 生成完成")

        # 最终渲染（去掉光标）
        placeholder.empty()
        st.markdown(
            f'<span class="latest-tag">最新回答</span>'
            f'<span class="category-tag {category_class(category)}">{category_badge(category)}</span>',
            unsafe_allow_html=True,
        )
        st.markdown(f'<div class="answer-text">{full_text}</div>', unsafe_allow_html=True)
        render_sources(final_sources)
        render_chart(final_chart)

        status.update(label=f"处理完成 · {category_badge(category)}", state="complete", expanded=False)

    # 保存
    st.session_state.messages.append({
        "role": "assistant",
        "content": full_text,
        "category": category,
        "sources": final_sources,
        "chart_data": final_chart,
    })

# ============================================================
# Footer
# ============================================================
st.markdown(
    '<div class="footer-bar">中国乘用车 RAG 问答助手 · 全程 Hy3 API 驱动 · 无本地推理 · 所有回答可溯源</div>',
    unsafe_allow_html=True,
)
