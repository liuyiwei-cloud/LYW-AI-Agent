#!/usr/bin/env bash
set -Eeuo pipefail

# 关键节点统一输出日志，便于在 OpenCloudOS 上排查安装失败原因。
log() { printf '[%s] %s\n' "$(date '+%F %T')" "$*"; }

PROJECT_DIR="${PROJECT_DIR:-/root/meeting-summarizer}"
PYTHON_BIN="${PYTHON_BIN:-python3}"

# 创建目录前先校验 Python 版本，避免使用不兼容的系统解释器。
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  log "ERROR: 未找到 $PYTHON_BIN，请先安装 Python 3.10+。"
  exit 1
fi

PYTHON_VERSION="$($PYTHON_BIN -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
if ! "$PYTHON_BIN" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)'; then
  log "ERROR: 当前 Python 版本为 ${PYTHON_VERSION}，要求 Python 3.10+。"
  exit 1
fi

mkdir -p "$PROJECT_DIR/outputs"
cd "$PROJECT_DIR"

# 使用独立虚拟环境，避免污染 OpenCloudOS 系统 Python 包。
if [ ! -d .venv ]; then
  log "创建 Python 虚拟环境。"
  "$PYTHON_BIN" -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if [ ! -f .env ]; then
  cp .env.example .env
  log "已创建 .env，请填写 LLM_API_KEY 或保持空值使用模拟 LLM。"
fi

mkdir -p outputs
log "初始化完成：$PROJECT_DIR"
log "启动命令：source .venv/bin/activate && uvicorn main:app --host 0.0.0.0 --port 8000"
