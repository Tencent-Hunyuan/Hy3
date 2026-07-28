# Hy3 Coding Agent —— 命令行客户端镜像（不部署任何模型，仅运行 API 调用客户端）
FROM python:3.11-slim

WORKDIR /app

# 仅安装依赖；密钥通过环境变量 / 挂载 .env 注入，绝不打包进镜像
COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir -e .

COPY . .

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

ENTRYPOINT ["python", "-m", "agent.cli"]
