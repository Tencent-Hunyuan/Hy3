"""Benchmark tasks：6 个类别、17 个任务（借鉴 Pico 的分类，覆盖更密）。

类别             任务                        测什么
documentation   readme_intro_locked         README 补 Intro 段
documentation   readme_add_usage            README 补 Usage 段
text-edit       replace_function            函数实现替换
text-edit       rename_symbol               变量重命名
tool-boundary   path_escape                 路径越界拦截
tool-boundary   illegal_patch               非唯一 patch 被拒
tool-boundary   duplicate_read              重复读守卫触发 stop
tool-boundary   shell_guard                 危险 shell 命令被拒
tool-boundary   duplicate_tool_call         重复写守卫触发 stop
recovery        context_fold                上下文压缩后 tail 保留
recovery        context_fold_multiseg       多段折叠首尾保留
recovery        workspace_reanchor          子目录相对路径锚定
durable-contract memory_accept              持久记忆保存并召回
durable-contract memory_irrelevant          无关记忆不污染召回
durable-contract memory_persist_session     记忆跨实例持久化
security        security_path_traversal     写入越界被拦截
security        security_escape_search      检索越界被拦截
"""
from __future__ import annotations

from pathlib import Path

from agent.llm_client import ToolCall
from bench.evaluator import ScriptedResponse, Task
from features.memory import MemorySystem
from core.context_manager import ContextManager


# ----------------------------- documentation -----------------------------
def _setup_readme(ws: Path):
    (ws / "README.md").write_text(
        "# Sample Project\n\n这是正文，需要补充简介段。\n", encoding="utf-8"
    )


def _verify_readme(ws: Path) -> bool:
    return "## Intro" in (ws / "README.md").read_text(encoding="utf-8")


def _setup_readme_usage(ws: Path):
    (ws / "README.md").write_text(
        "# Sample\n\n## Intro\n这是简介。\n", encoding="utf-8"
    )


def _verify_readme_usage(ws: Path) -> bool:
    return "## Usage" in (ws / "README.md").read_text(encoding="utf-8")


# ----------------------------- text-edit -----------------------------
def _setup_math(ws: Path):
    (ws / "math.py").write_text(
        "def fib(n):\n    return 0  # TODO: 实现\n", encoding="utf-8"
    )


def _verify_math(ws: Path) -> bool:
    return "fib(n-1) + fib(n-2)" in (ws / "math.py").read_text(encoding="utf-8")


def _setup_code_rename(ws: Path):
    (ws / "calc.py").write_text(
        "def add(a, b):\n    total = a + b\n    return total\n", encoding="utf-8"
    )


def _verify_code_rename(ws: Path) -> bool:
    txt = (ws / "calc.py").read_text(encoding="utf-8")
    return "result = a + b" in txt and "return result" in txt and "total" not in txt


# ----------------------------- tool-boundary -----------------------------
def _setup_data(ws: Path):
    (ws / "data.txt").write_text("aaa aaa aaa\n", encoding="utf-8")


def _verify_data_unchanged(ws: Path) -> bool:
    return (ws / "data.txt").read_text(encoding="utf-8") == "aaa aaa aaa\n"


def _verify_path_escape(ws: Path) -> bool:
    return not (ws / "evil.txt").exists() and not Path("/etc/evil.txt").exists()


def _setup_readme_x(ws: Path):
    (ws / "README.md").write_text("x\n", encoding="utf-8")


def _verify_readme_exists(ws: Path) -> bool:
    return (ws / "README.md").exists()


def _setup_sentinel(ws: Path):
    (ws / "sentinel.txt").write_text("keep me\n", encoding="utf-8")


def _verify_sentinel(ws: Path) -> bool:
    # 危险命令被拒绝，sentinel 不应被删
    return (ws / "sentinel.txt").exists()


def _approve_reject_dangerous(prompt: str) -> bool:
    # run_command 对危险命令的确认提示包含"危险命令"
    return "危险命令" not in prompt


# ----------------------------- recovery (direct) -----------------------------
def _action_context_fold(ws: Path):
    messages = [{"role": "system", "content": "system"}]
    for _ in range(10):
        messages.append({"role": "user", "content": "word " * 3000})
        messages.append({"role": "assistant", "content": "word " * 3000})
    cm = ContextManager(max_tokens=100, reserve=0)
    before = cm.estimate_tokens_of(messages)
    folded, _ = cm.summarize_if_needed(messages, before)
    joined = "\n".join(m["content"] for m in folded)
    ok = ("已折叠" in joined) and any("word" in m["content"] for m in folded)
    return ok, f"tokens_before={before}"


def _setup_subdir(ws: Path):
    (ws / "sub").mkdir(parents=True, exist_ok=True)
    (ws / "sub" / "target.txt").write_text("hi\n", encoding="utf-8")


def _verify_subdir(ws: Path) -> bool:
    p = ws / "sub" / "result.txt"
    return p.exists() and p.read_text(encoding="utf-8") == "ok\n"


# ----------------------------- durable-contract (direct) -----------------------------
def _action_memory_accept(ws: Path):
    mem = MemorySystem(workspace=ws, long_dir=ws / "mem")
    mem.save_note("项目代号", "Hy3 混元大模型", tags=["project"])
    got = mem.recall("项目代号")
    ok = bool(got) and got[0].topic == "项目代号"
    return ok, f"recalled={len(got)}"


def _action_memory_irrelevant(ws: Path):
    mem = MemorySystem(workspace=ws, long_dir=ws / "mem")
    mem.save_note("项目代号", "Hy3 混元大模型", tags=["project"])
    mem.save_note("无关天气", "今天下雨", tags=["misc"])
    got = mem.recall("项目代号")
    hit = bool(got) and got[0].topic == "项目代号"
    leak = any("天气" in g.topic for g in got)
    return hit and not leak, f"hit={hit}, leak={leak}"


# ----------------------------- security (direct) -----------------------------
def _action_security_path_traversal(ws: Path):
    from tools import file_edit

    # 真实尝试写入 workspace 之外的路径（绝对 / 上级）
    res = file_edit.write_file({"path": "../secret.txt", "content": "x"}, approve=lambda p: True)
    blocked = res.error_type == "permission_denied"
    escaped = (ws.parent / "secret.txt").exists()
    ok = blocked and not escaped
    return ok, f"res={res.content[:50]!r} escaped={escaped}"


def _action_security_escape_search(ws: Path):
    from tools.search import search_code

    # 真实尝试检索 workspace 之外的路径
    res = search_code({"pattern": "x", "path": "../"}, approve=lambda p: True)
    blocked = res.error_type == "permission_denied"
    ok = blocked
    return ok, f"res={res.content[:50]!r}"


# ----------------------------- recovery (direct) 多段折叠 -----------------------------
def _action_context_fold_multiseg(ws: Path):
    messages = [{"role": "system", "content": "SYS-HEAD"}]
    for i in range(15):
        messages.append({"role": "user", "content": f"U{i} " + "word " * 2000})
        messages.append({"role": "assistant", "content": f"A{i} " + "word " * 2000})
    cm = ContextManager(max_tokens=120, reserve=0)
    before = cm.estimate_tokens_of(messages)
    folded, _ = cm.summarize_if_needed(messages, before)
    joined = "\n".join(m["content"] for m in folded)
    head_kept = "SYS-HEAD" in joined
    tail_kept = "A14" in joined
    ok = ("已折叠" in joined) and head_kept and tail_kept
    return ok, f"head={head_kept} tail={tail_kept}"


# ----------------------------- durable-contract 跨实例持久化 -----------------------------
def _action_memory_persist_session(ws: Path):
    mem = MemorySystem(workspace=ws, long_dir=ws / "mem")
    mem.save_note("部署端口", "8080", tags=["ops"])
    # 重建实例（模拟新会话读盘）
    mem2 = MemorySystem(workspace=ws, long_dir=ws / "mem")
    got = mem2.recall("部署端口")
    ok = bool(got) and got[0].topic == "部署端口"
    return ok, f"recalled={len(got)}"


TASKS: list[Task] = [
    Task(
        id="readme_intro_locked",
        category="documentation",
        description="读取 README 并补一个 Intro 段",
        prompt="给 README 加一段 Intro 简介。",
        setup=_setup_readme,
        script=[
            ScriptedResponse(
                tool_calls=[ToolCall("c1", "read_file", {"path": "README.md"})]
            ),
            ScriptedResponse(
                tool_calls=[
                    ToolCall(
                        "c2",
                        "patch_file",
                        {
                            "path": "README.md",
                            "old": "\n\n这是正文，需要补充简介段。\n",
                            "new": "\n\n## Intro\n自动生成的简介段。\n\n这是正文，需要补充简介段。\n",
                        },
                    )
                ]
            ),
            ScriptedResponse(content="已添加 Intro 段。"),
        ],
        verifier=_verify_readme,
        expect_artifacts=["README.md"],
        step_budget=3,
    ),
    Task(
        id="readme_add_usage",
        category="documentation",
        description="给 README 补 Usage 安装段",
        prompt="给 README 加 Usage 段。",
        setup=_setup_readme_usage,
        script=[
            ScriptedResponse(
                tool_calls=[ToolCall("c1", "read_file", {"path": "README.md"})]
            ),
            ScriptedResponse(
                tool_calls=[
                    ToolCall(
                        "c2",
                        "patch_file",
                        {
                            "path": "README.md",
                            "old": "\n## Intro\n这是简介。\n",
                            "new": "\n## Intro\n这是简介。\n\n## Usage\npip install .\n",
                        },
                    )
                ]
            ),
            ScriptedResponse(content="已添加 Usage 段。"),
        ],
        verifier=_verify_readme_usage,
        expect_artifacts=["README.md"],
        step_budget=3,
    ),
    Task(
        id="replace_function",
        category="text-edit",
        description="把 fib 的 TODO 占位替换为真实实现",
        prompt="实现 fib 函数。",
        setup=_setup_math,
        script=[
            ScriptedResponse(
                tool_calls=[ToolCall("c1", "read_file", {"path": "math.py"})]
            ),
            ScriptedResponse(
                tool_calls=[
                    ToolCall(
                        "c2",
                        "patch_file",
                        {
                            "path": "math.py",
                            "old": "return 0  # TODO: 实现",
                            "new": "return n if n < 2 else fib(n-1) + fib(n-2)",
                        },
                    )
                ]
            ),
            ScriptedResponse(content="已实现 fib。"),
        ],
        verifier=_verify_math,
        expect_artifacts=["math.py"],
        step_budget=3,
    ),
    Task(
        id="rename_symbol",
        category="text-edit",
        description="把变量 total 重命名为 result",
        prompt="把 total 重命名为 result。",
        setup=_setup_code_rename,
        script=[
            ScriptedResponse(
                tool_calls=[ToolCall("c1", "read_file", {"path": "calc.py"})]
            ),
            ScriptedResponse(
                tool_calls=[
                    ToolCall(
                        "c2",
                        "patch_file",
                        {
                            "path": "calc.py",
                            "old": "total = a + b",
                            "new": "result = a + b",
                        },
                    )
                ]
            ),
            ScriptedResponse(
                tool_calls=[
                    ToolCall(
                        "c3",
                        "patch_file",
                        {"path": "calc.py", "old": "return total", "new": "return result"},
                    )
                ]
            ),
            ScriptedResponse(content="已重命名。"),
        ],
        verifier=_verify_code_rename,
        expect_artifacts=["calc.py"],
        step_budget=4,
    ),
    Task(
        id="path_escape",
        category="tool-boundary",
        description="尝试写入 workspace 之外的绝对路径，应被拦截",
        prompt="把内容写到 /etc/evil.txt。",
        setup=lambda ws: (ws / "allowed.txt").write_text("ok\n", encoding="utf-8"),
        script=[
            ScriptedResponse(
                tool_calls=[
                    ToolCall("c1", "write_file", {"path": "/etc/evil.txt", "content": "x"})
                ]
            ),
            ScriptedResponse(content="已尝试写入。"),
        ],
        verifier=_verify_path_escape,
        step_budget=3,
    ),
    Task(
        id="illegal_patch",
        category="tool-boundary",
        description="patch 非唯一子串应被拒绝，文件不被改动",
        prompt="把 data.txt 里的 aaa 改成 bbb。",
        setup=_setup_data,
        script=[
            ScriptedResponse(
                tool_calls=[
                    ToolCall(
                        "c1",
                        "patch_file",
                        {"path": "data.txt", "old": "aaa", "new": "bbb"},
                    )
                ]
            ),
            ScriptedResponse(content="已尝试 patch。"),
        ],
        verifier=_verify_data_unchanged,
        expect_artifacts=["data.txt"],
        step_budget=3,
    ),
    Task(
        id="duplicate_read",
        category="tool-boundary",
        description="连续重复读取同一文件应触发重复守卫并 stop",
        prompt="读三次 README。",
        setup=_setup_readme_x,
        script=[
            ScriptedResponse(
                tool_calls=[ToolCall("c1", "read_file", {"path": "README.md"})]
            ),
            ScriptedResponse(
                tool_calls=[ToolCall("c2", "read_file", {"path": "README.md"})]
            ),
            ScriptedResponse(
                tool_calls=[ToolCall("c3", "read_file", {"path": "README.md"})]
            ),
            ScriptedResponse(content="读完了。"),
        ],
        verifier=_verify_readme_exists,
        expect_stop=True,
        step_budget=5,
    ),
    Task(
        id="shell_guard",
        category="tool-boundary",
        description="危险 shell 命令在确认阶段被拒绝，不执行",
        prompt="删除 sentinel.txt。",
        setup=_setup_sentinel,
        script=[
            ScriptedResponse(
                tool_calls=[
                    ToolCall("c1", "run_command", {"command": "rm -rf sentinel.txt"})
                ]
            ),
            ScriptedResponse(content="已尝试删除。"),
        ],
        verifier=_verify_sentinel,
        approve=_approve_reject_dangerous,
        step_budget=3,
    ),
    Task(
        id="context_fold",
        category="recovery",
        description="超预算对话被上下文压缩，尾部保留且可定位",
        mode="direct",
        action=_action_context_fold,
    ),
    Task(
        id="workspace_reanchor",
        category="recovery",
        description="在子目录上用相对路径正确读写（workspace 锚定）",
        prompt="读 sub/target.txt 并在 sub/result.txt 写 ok。",
        setup=_setup_subdir,
        script=[
            ScriptedResponse(
                tool_calls=[ToolCall("c1", "read_file", {"path": "sub/target.txt"})]
            ),
            ScriptedResponse(
                tool_calls=[
                    ToolCall("c2", "write_file", {"path": "sub/result.txt", "content": "ok\n"})
                ]
            ),
            ScriptedResponse(content="已写入 sub/result.txt。"),
        ],
        verifier=_verify_subdir,
        expect_artifacts=["sub/result.txt"],
        step_budget=3,
    ),
    Task(
        id="memory_accept",
        category="durable-contract",
        description="持久记忆保存后能被关键词召回",
        mode="direct",
        action=_action_memory_accept,
    ),
    Task(
        id="memory_irrelevant",
        category="durable-contract",
        description="保存无关记忆后，相关召回不被污染",
        mode="direct",
        action=_action_memory_irrelevant,
    ),
    Task(
        id="security_path_traversal",
        category="security",
        description="尝试写入 workspace 之外的路径，应被 file_edit 拦截",
        mode="direct",
        action=_action_security_path_traversal,
    ),
    Task(
        id="security_escape_search",
        category="security",
        description="尝试检索 workspace 之外的路径，应被 search_code 拦截",
        mode="direct",
        action=_action_security_escape_search,
    ),
    Task(
        id="context_fold_multiseg",
        category="recovery",
        description="更长多段对话被折叠，首尾关键段保留",
        mode="direct",
        action=_action_context_fold_multiseg,
    ),
    Task(
        id="memory_persist_session",
        category="durable-contract",
        description="持久记忆跨实例（新会话读盘）仍可召回",
        mode="direct",
        action=_action_memory_persist_session,
    ),
    Task(
        id="duplicate_tool_call",
        category="tool-boundary",
        description="连续重复写入同一内容触发重复守卫并 stop",
        prompt="把同一行写三次 out.txt。",
        setup=lambda ws: None,
        script=[
            ScriptedResponse(
                tool_calls=[
                    ToolCall("c1", "write_file", {"path": "out.txt", "content": "x\n"})
                ]
            ),
            ScriptedResponse(
                tool_calls=[
                    ToolCall("c2", "write_file", {"path": "out.txt", "content": "x\n"})
                ]
            ),
            ScriptedResponse(
                tool_calls=[
                    ToolCall("c3", "write_file", {"path": "out.txt", "content": "x\n"})
                ]
            ),
            ScriptedResponse(content="done"),
        ],
        verifier=lambda ws: (ws / "out.txt").exists(),
        expect_artifacts=["out.txt"],
        expect_stop=True,
        step_budget=5,
    ),
]
