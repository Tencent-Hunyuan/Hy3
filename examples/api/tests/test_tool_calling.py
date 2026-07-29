from __future__ import annotations

import pytest

tool_calling = __import__("04_tool_calling")


def test_dilution_calculation() -> None:
    result = tool_calling.calculate_dilution(
        stock_mm=10, target_um=25, final_volume_ml=2
    )
    assert result["stock_volume_ul"] == 5.0


def test_dispatch_rejects_extra_arguments() -> None:
    with pytest.raises(ValueError, match="不得包含额外字段"):
        tool_calling.dispatch(
            "calculate_dilution",
            '{"stock_mm":10,"target_um":25,"final_volume_ml":2,"shell":"rm -rf /"}',
        )


def test_tool_loop_stops_after_final_answer() -> None:
    config = tool_calling.Hy3Config.from_env(require_key=False)
    result = tool_calling.run_tool_loop(None, config, demo=True)
    assert result["tool_trace"][0]["result"]["stock_volume_ul"] == 5.0
    assert "5.0" in result["answer"]
