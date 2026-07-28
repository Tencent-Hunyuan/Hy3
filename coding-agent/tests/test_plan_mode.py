from core.plan_mode import PlanModeController
from agent.agent import AgentEngine
from agent.llm_client import ChatResult, ToolCall


def test_plan_mode_blocks_writes_in_engine(tmp_path):
    class FakeClient:
        def __init__(self):
            self.calls = 0

        def chat(self, messages, tools=None):
            self.calls += 1
            if self.calls == 1:
                return ChatResult(
                    content="",
                    tool_calls=[
                        ToolCall(
                            id="c1",
                            name="write_file",
                            arguments={"path": "x.py", "content": "y"},
                        )
                    ],
                )
            return ChatResult(content="done", tool_calls=[])

    eng = AgentEngine(FakeClient(), workspace=tmp_path, max_iter=10)
    eng.plan_mode.enter("implement feature")
    events = list(eng.run("implement"))
    blocked = [
        e for e in events if e["type"] == "tool_result" and "计划模式" in e["content"]
    ]
    assert blocked, "计划模式应拦截写操作工具"


def test_enter_exit_plan():
    pm = PlanModeController()
    assert pm.is_active is False
    pm.enter("build feature X")
    assert pm.is_active is True
    assert pm.topic == "build feature X"
    pm.exit()
    assert pm.is_active is False


def test_plan_file(tmp_path):
    pm = PlanModeController(plan_dir=str(tmp_path))
    pm.enter("refactor auth")
    pm.write_step("Step 1: Add tests")
    pm.write_step("Step 2: Implement")
    content = pm.get_plan_content()
    assert "Step 1" in content
    assert "Step 2" in content
    pm.exit()
    assert pm.get_plan_content() == ""


def test_plan_read_only_check():
    pm = PlanModeController()
    pm.enter("test")
    assert pm.is_write_allowed("README.md") is False  # 只允许写 plan 文件
    assert pm.is_write_allowed(str(pm.plan_path)) is True
    pm.exit()
    assert pm.is_write_allowed("README.md") is True
