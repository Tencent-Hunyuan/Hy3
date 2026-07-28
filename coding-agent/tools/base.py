"""工具统一契约、注册表、结构化结果与 workspace 校验。

每个工具用 @tool 装饰器注册，提供 OpenAI tool-calling 所需的
name / description / parameters(JSON Schema)。运行时的审批通过
approve(prompt) -> bool 回调注入，使工具逻辑与交互解耦（便于测试）。

结构化结果（ToolResult）
------------------------
早期实现中工具一律返回字符串，错误用 "ERROR: ..." 前缀表达，模型无法
区分“缺参数 / 找不到文件 / 权限拒绝 / 执行异常 / 部分成功”，于是无法
针对性重试或换工具——这是导致 tool-loop 不闭环的根因之一。

现在每个工具返回 ToolResult：
- status: ok | error | cancelled | partial
- content: 回传给模型的人类可读文本（兼容旧版字符串协议）
- error_type: 错误分类，供模型/引擎分支决策
  （unknown_tool / missing_required / invalid_arguments / type_error /
   not_found / not_a_file / not_a_dir / permission_denied /
   timeout / execution_error / partial_success ...）
- meta: 可选结构化元数据（如部分成功时成功的条目）

dispatch() 仍返回字符串以兼容既有测试与调用方；新的 run_tool() 返回
结构化结果，供 AgentEngine 主循环做更精细的决策与可观测记录。
"""
from __future__ import annotations

import inspect
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

# approve(prompt: str) -> bool
Approver = Callable[[str], bool]
# ask(question: str, options: list[str]) -> 选中的那一项原文
Asker = Callable[[str, list], str]

WORKSPACE: Path = Path.cwd()


def set_workspace(p) -> None:
    global WORKSPACE
    WORKSPACE = Path(p).resolve()


def resolve_path(p) -> Path:
    """相对路径基于 workspace 解析；绝对路径原样返回。"""
    pp = Path(p)
    return pp if pp.is_absolute() else (WORKSPACE / p)


def within_workspace(p: Path) -> bool:
    """p 是否位于 workspace 内（含 workspace 本身）。"""
    try:
        p.resolve().relative_to(WORKSPACE.resolve())
        return True
    except ValueError:
        return False


@dataclass
class ToolResult:
    """工具执行的结构化结果。"""

    status: str  # ok | error | cancelled | partial
    content: str
    error_type: Optional[str] = None
    meta: Optional[dict] = None

    @property
    def is_error(self) -> bool:
        return self.status == "error"

    @property
    def is_ok(self) -> bool:
        return self.status == "ok"


def ok(content: str, meta: Optional[dict] = None) -> ToolResult:
    return ToolResult("ok", content, meta=meta)


def err(error_type: str, message: str, meta: Optional[dict] = None) -> ToolResult:
    # content 保留 ERROR: 前缀，兼容旧协议（模型/测试仍可识别）
    return ToolResult("error", f"ERROR: {message}", error_type=error_type, meta=meta)


def cancelled(message: str, meta: Optional[dict] = None) -> ToolResult:
    return ToolResult("cancelled", f"CANCELLED: {message}", error_type="cancelled", meta=meta)


def partial(content: str, error_type: str = "partial_success", meta: Optional[dict] = None) -> ToolResult:
    return ToolResult("partial", content, error_type=error_type, meta=meta)


# ---- 入参校验（轻量、零依赖，覆盖 JSON Schema 常用子集）----
def _coerce_integer(val):
    if isinstance(val, bool):
        return val, False
    if isinstance(val, int):
        return val, True
    try:
        return int(val), True
    except (TypeError, ValueError):
        return val, False


def _coerce_number(val):
    if isinstance(val, bool):
        return val, False
    if isinstance(val, (int, float)):
        return val, True
    try:
        return float(val), True
    except (TypeError, ValueError):
        return val, False


def _coerce_boolean(val):
    if isinstance(val, bool):
        return val, True
    if isinstance(val, str) and val.strip().lower() in ("true", "false"):
        return val.strip().lower() == "true", True
    return val, False


def _coerce_string(val):
    if isinstance(val, bool):  # 明确拒绝布尔
        return val, False
    if isinstance(val, str):
        return val, True
    if isinstance(val, (int, float)):  # 数字路径宽容强制为字符串，避免误杀
        return str(val), True
    return val, False  # dict/list 等会被判为类型错误


_COERCERS = {
    "integer": _coerce_integer,
    "number": _coerce_number,
    "boolean": _coerce_boolean,
    "string": _coerce_string,
}


def validate_args(schema: dict, args: dict):
    """校验并宽容强制转换工具入参。

    返回 (ok, message, error_type, coerced_args)。
    - 缺失必填项 -> missing_required
    - 类型不匹配（且无法强制转换） -> type_error
    - 取值不在 enum 内 -> invalid_arguments
    对 integer/number/boolean 做宽容强制转换（如模型偶发把数字当字符串），
    避免已能工作的调用被误杀。
    """
    if not isinstance(args, dict):
        return False, f"参数必须是对象，收到 {type(args).__name__}", "type_error", args
    coerced = dict(args)
    props = schema.get("properties", {}) or {}
    required = schema.get("required", []) or []

    for name in required:
        if name not in args or args[name] is None:
            return False, f"缺少必填参数: {name}", "missing_required", coerced

    for name, val in args.items():
        if val is None:
            continue
        spec = props.get(name)
        if not spec:
            continue  # 未声明的可选参数：宽松透传
        typ = spec.get("type")
        if typ in _COERCERS:
            newval, ok_coerce = _COERCERS[typ](val)
            if not ok_coerce:
                return (
                    False,
                    f"参数 {name} 类型错误：期望 {typ}，收到 {type(val).__name__}",
                    "type_error",
                    coerced,
                )
            coerced[name] = newval
        if "enum" in spec and val not in spec["enum"]:
            return (
                False,
                f"参数 {name} 取值 {val!r} 不在允许范围 {spec['enum']}",
                "invalid_arguments",
                coerced,
            )

    return True, None, None, coerced


@dataclass
class ToolSpec:
    name: str
    description: str
    parameters: dict
    run: Callable[[dict, Approver], object]  # 可返回 str（兼容）或 ToolResult


TOOLS: dict[str, ToolSpec] = {}


def tool(name: str, description: str, parameters: dict):
    def deco(func: Callable[[dict, Approver], object]) -> Callable[[dict, Approver], object]:
        TOOLS[name] = ToolSpec(name, description, parameters, func)
        return func

    return deco


def get_tool_schemas() -> list[dict]:
    return [
        {
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,
                "parameters": t.parameters,
            },
        }
        for t in TOOLS.values()
    ]


def _normalize(raw) -> ToolResult:
    """兼容旧版字符串返回：解析 ERROR:/CANCELLED: 前缀。"""
    if isinstance(raw, ToolResult):
        return raw
    text = raw if isinstance(raw, str) else str(raw)
    if text.startswith("CANCELLED:"):
        return ToolResult("cancelled", text, error_type="cancelled")
    if text.startswith("ERROR:"):
        return ToolResult("error", text, error_type="execution_error")
    return ToolResult("ok", text)


def run_tool(name: str, args: dict, approve: Approver, ask: "Asker | None" = None) -> ToolResult:
    """结构化执行：先校验入参，再调用工具，最后统一异常兜底。

    校验失败不会调用工具本体；工具抛出的任何异常都被兜底为 execution_error，
    保证 agentic 循环不被单个工具打断。

    ask 为可选的多选项选择回调（ask_user 在提供 options 时使用）；
    工具若声明了第三个参数则透传，否则仅接收 (args, approve)，向后兼容。
    """
    spec = TOOLS.get(name)
    if not spec:
        avail = ", ".join(sorted(TOOLS))
        return err("unknown_tool", f"未知工具 '{name}'。可用工具: {avail}")

    ok_args, msg, etype, coerced = validate_args(spec.parameters, args or {})
    if not ok_args:
        return err(etype or "invalid_arguments", msg)

    try:
        params = inspect.signature(spec.run).parameters
        if len(params) >= 3:
            raw = spec.run(coerced, approve, ask)
        else:
            raw = spec.run(coerced, approve)
    except Exception as e:  # 工具异常不应打断 agentic 循环
        return err("execution_error", f"工具 '{name}' 执行失败: {e}")

    return _normalize(raw)


def dispatch(name: str, args: dict, approve: Approver) -> str:
    """向后兼容入口：返回结构化结果的文本内容（旧测试/调用方无需改动）。"""
    return run_tool(name, args, approve).content


def available_tools() -> list[str]:
    return sorted(TOOLS)
