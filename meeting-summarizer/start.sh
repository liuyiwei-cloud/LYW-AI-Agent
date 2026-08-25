#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_DIR="${PROJECT_DIR:-/root/meeting-summarizer}"
cd "$PROJECT_DIR"

if [ ! -x .venv/bin/uvicorn ]; then
  echo "ERROR: .venv 未初始化，请先执行 ./setup.sh" >&2
  exit 1
fi

# 绑定 0.0.0.0，允许通过腾讯云服务器公网 IP 访问；请同步放通安全组 TCP 8000。
exec .venv/bin/uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}"
