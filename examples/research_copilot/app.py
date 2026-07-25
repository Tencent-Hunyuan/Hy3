from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import cast

import streamlit as st
from dotenv import load_dotenv

from src.document_parser import parse_document
from src.hy3_client import Hy3Client
from src.pipeline import (
    answer_question,
    compare_documents,
    generate_report,
)
from src.retriever import DocumentIndex
from src.schemas import TextChunk
from src.text_splitter import split_pages


_=load_dotenv()


@dataclass
class StoredDocument:
    """保存在当前 Streamlit 会话中的文档。"""

    name: str
    chunks: list[TextChunk]
    index: DocumentIndex


st.set_page_config(
    page_title="Hy3 Research Copilot",
    page_icon="📚",
    layout="wide",
)


if "documents" not in st.session_state:
    st.session_state["documents"] = {}

if "reports" not in st.session_state:
    st.session_state["reports"] = {}

if "comparison" not in st.session_state:
    st.session_state["comparison"] = ""


def get_documents() -> dict[str, StoredDocument]:
    """读取会话中的文档字典。"""
    return cast(
        dict[str, StoredDocument],
        st.session_state["documents"],
    )


def get_reports() -> dict[str, str]:
    """读取会话中的研读报告字典。"""
    return cast(
        dict[str, str],
        st.session_state["reports"],
    )


def build_client() -> Hy3Client:
    """根据侧栏中的配置创建 Hy3 客户端。"""
    return Hy3Client(
        base_url=str(st.session_state["base_url"]),
        api_key=str(st.session_state["api_key"]),
        model=str(st.session_state["model"]),
    )


def show_evidence(
    chunks: list[TextChunk],
    title: str = "查看检索证据",
    prefix: str = "S",
) -> None:
    """在可展开区域中显示检索证据。"""
    with st.expander(title):
        for number, chunk in enumerate(chunks, start=1):
            st.markdown(
                f"**{prefix}{number} | {chunk.file_name} | 第 {chunk.page} 页**"
            )

            st.text(chunk.text)
            st.divider()


st.title("📚 Hy3 Research Copilot")

st.caption(
    "上传论文或技术文档，进行带引用问答、"
    +"单文档研读和双文档对比。"
)


with st.sidebar:
    st.header("1. Hy3 API 配置")

    st.text_input(
        "Base URL",
        value=os.getenv("HY3_BASE_URL", ""),
        key="base_url",
        help="通常以 /v1 结尾。请使用活动方提供的真实地址。",
    )

    st.text_input(
        "API Key",
        value=os.getenv("HY3_API_KEY", ""),
        type="password",
        key="api_key",
    )

    st.text_input(
        "Model Name",
        value=os.getenv("HY3_MODEL", "hy3"),
        key="model",
    )

    temperature = st.slider(
        "Temperature",
        min_value=0.0,
        max_value=1.0,
        value=0.9,
        step=0.1,
    )

    if st.button(
        "测试 Hy3 API",
        use_container_width=True,
    ):
        try:
            client = build_client()

            messages: list[dict[str, str]] = [
                {
                    "role": "user",
                    "content": "请只回复：Hy3 API 连接成功",
                }
            ]

            reply = client.complete(
                messages,
                temperature=0.0,
                max_tokens=50,
                reasoning_effort="no_think",
            )

            st.success(reply)

        except Exception as exc:
            st.error(f"连接失败：{exc}")

    st.divider()
    st.header("2. 上传文档")

    uploaded_files = st.file_uploader(
        "选择 PDF、Markdown 或 TXT",
        type=[
            "pdf",
            "md",
            "markdown",
            "txt",
        ],
        accept_multiple_files=True,
    )

    if st.button(
        "解析并建立索引",
        use_container_width=True,
    ):
        if not uploaded_files:
            st.warning("请先选择至少一个文件。")

        else:
            documents = get_documents()

            for uploaded_file in uploaded_files:
                try:
                    pages = parse_document(
                        uploaded_file.name,
                        uploaded_file.getvalue(),
                    )

                    chunks = split_pages(pages)

                    documents[uploaded_file.name] = StoredDocument(
                        name=uploaded_file.name,
                        chunks=chunks,
                        index=DocumentIndex(chunks),
                    )

                    st.success(
                        f"已解析：{uploaded_file.name}"
                    )

                except Exception as exc:
                    st.error(
                        f"{uploaded_file.name} 解析失败：{exc}"
                    )

    if st.button(
        "清空全部文档",
        use_container_width=True,
    ):
        st.session_state["documents"] = {}
        st.session_state["reports"] = {}
        st.session_state["comparison"] = ""
        st.rerun()


documents = get_documents()
reports = get_reports()
document_names = list(documents.keys())


tab_docs, tab_qa, tab_report, tab_compare = st.tabs(
    [
        "文档管理",
        "文档问答",
        "单文档研读",
        "双文档对比",
    ]
)


with tab_docs:
    st.subheader("当前文档")

    if not documents:
        st.info(
            "尚未解析文档。请在左侧上传文件，"
            +"并点击“解析并建立索引”。"
        )

    else:
        for document in documents.values():
            max_page = max(
                chunk.page
                for chunk in document.chunks
            )

            st.markdown(f"### {document.name}")

            st.write(
                f"可检索文本块：{len(document.chunks)}；最高页码：{max_page}"
            )

            st.divider()


with tab_qa:
    st.subheader("针对一个文档提问")

    if not document_names:
        st.info("请先上传并解析文档。")

    else:
        selected_name = st.selectbox(
            "选择文档",
            document_names,
            key="qa_doc",
        )

        question = st.text_area(
            "输入问题",
            placeholder=(
                "例如：论文中的核心算法"
                "分为哪些步骤？"
            ),
        )

        if st.button(
            "开始回答",
            key="qa_button",
        ):
            if not question.strip():
                st.warning("请输入问题。")

            else:
                try:
                    with st.spinner(
                        "正在检索证据并调用 Hy3..."
                    ):
                        answer, evidence = answer_question(
                            build_client(),
                            documents[selected_name].index,
                            question.strip(),
                            temperature=temperature,
                        )

                    st.markdown(answer)

                    show_evidence(
                        evidence,
                        title="查看问答使用的证据",
                    )

                except Exception as exc:
                    st.error(f"问答失败：{exc}")


with tab_report:
    st.subheader("生成结构化研读报告")

    if not document_names:
        st.info("请先上传并解析文档。")

    else:
        selected_name = st.selectbox(
            "选择文档",
            document_names,
            key="report_doc",
        )

        if st.button(
            "生成研读报告",
            key="report_button",
        ):
            try:
                with st.spinner(
                    "正在调用 Hy3 生成报告，"
                    +"可能需要几十秒..."
                ):
                    report, evidence = generate_report(
                        build_client(),
                        documents[selected_name].index,
                        selected_name,
                        temperature=temperature,
                    )

                reports[selected_name] = report

                st.markdown(report)

                show_evidence(
                    evidence,
                    title="查看报告使用的证据",
                )

            except Exception as exc:
                st.error(f"报告生成失败：{exc}")

        saved_report = reports.get(selected_name)

        if saved_report:
            output_name = (
                f"{Path(selected_name).stem}_研读报告.md"
            )

            st.markdown(saved_report)

            st.download_button(
                "下载 Markdown 报告",
                data=saved_report,
                file_name=output_name,
                mime="text/markdown",
            )


with tab_compare:
    st.subheader("比较两篇文档")

    if len(document_names) < 2:
        st.info("至少需要上传并解析两篇文档。")

    else:
        selected = st.multiselect(
            "选择两篇文档",
            document_names,
            default=document_names[:2],
            max_selections=2,
        )

        if st.button(
            "生成对比报告",
            key="compare_button",
        ):
            if len(selected) != 2:
                st.warning("请恰好选择两篇文档。")

            else:
                file_a, file_b = selected

                try:
                    with st.spinner(
                        "正在检索两篇文档并调用 Hy3..."
                    ):
                        (
                            comparison,
                            evidence_a,
                            evidence_b,
                        ) = compare_documents(
                            build_client(),
                            documents[file_a].index,
                            file_a,
                            documents[file_b].index,
                            file_b,
                            temperature=temperature,
                        )

                    st.session_state["comparison"] = comparison

                    st.markdown(comparison)

                    show_evidence(
                        evidence_a,
                        title=f"查看文档 A 证据：{file_a}",
                        prefix="A-S",
                    )

                    show_evidence(
                        evidence_b,
                        title=f"查看文档 B 证据：{file_b}",
                        prefix="B-S",
                    )

                except Exception as exc:
                    st.error(f"对比失败：{exc}")

        comparison_text = str(
            st.session_state["comparison"]
        )

        if comparison_text:
            st.markdown(comparison_text)

            st.download_button(
                "下载 Markdown 对比报告",
                data=comparison_text,
                file_name="Hy3_双文档对比报告.md",
                mime="text/markdown",
            )