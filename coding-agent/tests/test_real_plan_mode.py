"""真实 Plan Mode 控制器：进入/退出、写方案、计划模式只读拦截。"""
from pathlib import Path

from core.plan_mode import PlanModeController


def test_enter_creates_plan_file(tmp_path):
    c = PlanModeController(plan_dir=str(tmp_path))
    p = c.enter("重构登录模块")
    assert c.is_active
    assert p.exists()
    assert "重构登录模块" in p.read_text(encoding="utf-8")
    assert c.plan_path == p


def test_write_step_appends(tmp_path):
    c = PlanModeController(plan_dir=str(tmp_path))
    c.enter("主题")
    c.write_step("第一步：分析现状")
    c.write_step("第二步：实施")
    text = c.get_plan_content()
    assert "- [ ] 第一步：分析现状" in text
    assert "- [ ] 第二步：实施" in text


def test_write_only_allowed_on_plan_file(tmp_path):
    c = PlanModeController(plan_dir=str(tmp_path))
    plan = c.enter("主题")
    # 计划模式下只有 plan 文件本身可写
    assert c.is_write_allowed(str(plan)) is True
    assert c.is_write_allowed(str(tmp_path / "other.txt")) is False
    assert c.is_write_allowed(str(tmp_path / "sub" / "x.md")) is False


def test_write_allowed_when_inactive(tmp_path):
    c = PlanModeController(plan_dir=str(tmp_path))
    c.enter("主题")
    c.exit()
    assert c.is_active is False
    # 退出后任何路径都允许写
    assert c.is_write_allowed(str(tmp_path / "any.txt")) is True


def test_active_without_plan_path_allows_nothing(tmp_path):
    c = PlanModeController(plan_dir=str(tmp_path))
    c.is_active = True  # 模拟异常状态：active 但无 plan_path
    assert c.is_write_allowed(str(tmp_path / "x")) is False
