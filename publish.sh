#!/usr/bin/env bash
# 把纯 Markdown 仓库同步到 ECS 并用 go-grip 渲染。
#
#   ./publish.sh            同步源码 + 重启服务
#   ./publish.sh --check    只检查服务状态，不同步
#
# ECS 侧：systemd 服务 blog-grip，工作目录 /srv/blog，监听 :80
set -euo pipefail

cd "$(dirname "$0")"

REMOTE="${REMOTE:-ecs}"
DEST="${DEST:-/srv/blog}"
SERVICE="${SERVICE:-blog-grip}"

# 只同步内容，排除本地临时物与版本库
EXCLUDES=(
  --exclude='.git/'
  --exclude='.staging/'
  --exclude='.work/'
  --exclude='tech-sharing/'
  --exclude='.bin/'
  --exclude='__pycache__/'
  --exclude='*.pyc'
)

# 需要发布的顶层条目（不存在则跳过）
ITEMS=(
  README.md AGENTS.md HANDOFF.md TRANSLATION_FORMAT.md
  blogs-grafana blogs-cncf blogs-kubernetes blogs-otel
  blogs-victoriametrics blogs-clickhouse
  designing_data_intensive_applications kubernetes_scheduling images notes tools
)

if [ "${1:-}" = "--check" ]; then
  ssh "$REMOTE" "systemctl is-active $SERVICE; systemctl status $SERVICE --no-pager -n 5 | tail -8"
  exit 0
fi

# 只传存在的条目，避免 rsync 因缺目录报错
SEND=()
for it in "${ITEMS[@]}"; do
  [ -e "$it" ] && SEND+=("$it")
done

echo "==> 同步 ${#SEND[@]} 个条目到 $REMOTE:$DEST"
rsync -az --delete "${EXCLUDES[@]}" "${SEND[@]}" "$REMOTE:$DEST/"

echo "==> 重启 $SERVICE"
ssh "$REMOTE" "systemctl restart $SERVICE"

# 等服务起来再探活
for i in 1 2 3 4 5; do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://8.154.17.184/ || true)
  [ "$code" = "200" ] && { echo "==> 完成 → http://8.154.17.184/"; exit 0; }
  sleep 2
done
echo "!! 站点未在预期时间内返回 200" >&2
exit 1
