# Hy3 Coding Agent —— 常用命令
PYTHON ?= python

.PHONY: install test lint bench smoke demo-write clean

install:
	$(PYTHON) -m pip install -e ".[dev]"

test:
	$(PYTHON) -m pytest -q

lint:
	$(PYTHON) -m ruff check . || $(PYTHON) -m flake8 .

bench:
	$(PYTHON) -m bench

# 真实 API 只读冒烟（需配置 API_KEY；缺 key 时自动退出）
smoke:
	$(PYTHON) live_smoke.py

# 真实 API 写操作端到端 demo（需配置 API_KEY）
demo-write:
	$(PYTHON) demos/demo_write.py

# 清理运行产物（均为 gitignore 覆盖的临时文件）
clean:
	$(PYTHON) -m find . -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
	find . -name '*.pyc' -delete 2>/dev/null || true
	rm -f plan_*.md out.txt demos/out_*.txt 2>/dev/null || true
