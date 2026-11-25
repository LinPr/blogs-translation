#!/usr/bin/env bash
# 一键构建 + 部署到 ECS。
#
# 构建策略（自动选择）：
#   1. 本地有 hugo（`./.bin/hugo` 或 PATH 里的 hugo）→ **本地构建**，只把 public/ 推上去
#      本地全站 5000 页约 30 秒；ECS 只有 1.6GB 内存，要跑十几分钟且容易 OOM。
#   2. 本地没有 hugo → 回退到 ECS 上构建（源码 rsync 上去再跑）
#
# 用法：
#   ./deploy.sh                # 自动：本地构建 + 发布
#   ./deploy.sh --remote       # 强制在 ECS 上构建（本地没 hugo 时的备选）
#   ./deploy.sh --fast         # 跳过构建，直接推现有 public/
#
# 环境变量：
#   DEPLOY_HOST  默认 ecs
#   REMOTE_DIR   默认 /srv/blog
#   REMOTE_SRC   默认 blogs-build（仅 --remote 用）
set -euo pipefail

cd "$(dirname "$0")"
ROOT="$(cd .. && pwd)"
HOST="${DEPLOY_HOST:-ecs}"
REMOTE_DIR="${REMOTE_DIR:-/srv/blog}"
REMOTE_SRC="${REMOTE_SRC:-blogs-build}"

MODE=auto
case "${1:-}" in
  --fast) MODE=fast ;;
  --remote) MODE=remote ;;
  "") ;;
  *) echo "未知参数：$1" >&2; exit 2 ;;
esac

# ---- 找 hugo ----
find_hugo() {
  if [ -x "${ROOT}/.bin/hugo" ]; then echo "${ROOT}/.bin/hugo"; return; fi
  if command -v hugo >/dev/null 2>&1; then command -v hugo; return; fi
  echo ""
}
HUGO="$(find_hugo)"

if [ "$MODE" = auto ] && [ -z "$HUGO" ]; then
  echo "==> 本地没有 hugo，回退到 ECS 构建"
  MODE=remote
fi

publish() {
  local src="$1"
  echo "==> 发布到 ${HOST}:${REMOTE_DIR}/site"
  ssh "$HOST" "sudo rm -rf ${REMOTE_DIR}/nginx.conf && sudo mkdir -p ${REMOTE_DIR}/site && sudo chown -R \$(id -u):\$(id -g) ${REMOTE_DIR}"
  rsync -az --delete "$src/" "${HOST}:${REMOTE_DIR}/site/"
  rsync -az nginx.conf "${HOST}:${REMOTE_DIR}/nginx.conf"
}

reload_nginx() {
  echo "==> 确保 nginx 容器运行"
  ssh "$HOST" 'bash -s' <<'REMOTE'
set -e
DIR=/srv/blog
if ! docker ps --format '{{.Names}}' | grep -qx blog; then
  docker rm -f blog 2>/dev/null || true
  docker run -d --name blog --restart unless-stopped \
    -p 80:80 \
    -v "$DIR/site:/usr/share/nginx/html:ro" \
    -v "$DIR/nginx.conf:/etc/nginx/conf.d/default.conf:ro" \
    nginx:alpine
else
  docker exec blog nginx -s reload 2>/dev/null || docker restart blog
fi
docker ps --filter name=blog --format '{{.Names}} {{.Status}} {{.Ports}}'
REMOTE
}

if [ "$MODE" = fast ]; then
  echo "==> 跳过构建，直接推现有 public/"
  publish public
elif [ "$MODE" = auto ]; then
  echo "==> 本地生成 content"
  ( cd "${ROOT}" && python3 site/build.py | tail -8 )
  echo "==> 本地 Hugo 构建（${HUGO}）"
  ( cd "${ROOT}/site" && "$HUGO" --minify --gc --cleanDestinationDir 2>&1 | tail -12 )
  publish "${ROOT}/site/public"
else
  # --remote：在 ECS 上构建
  echo "==> 同步源码到 ${HOST}:${REMOTE_SRC}/"
  ssh "$HOST" "mkdir -p ${REMOTE_SRC}"
  for d in blogs-otel blogs-grafana blogs-victoriametrics blogs-kubernetes blogs-cncf; do
    [ -d "${ROOT}/$d" ] || continue
    rsync -az --delete --exclude '.staging' --exclude '.git' \
      --include '*/' --include '*.md' --include '_manifest.json' --exclude '*' \
      "${ROOT}/$d" "${HOST}:${REMOTE_SRC}/"
  done
  rsync -az --delete --exclude 'public' --exclude 'content' --exclude 'resources' \
    "${ROOT}/site" "${HOST}:${REMOTE_SRC}/"

  echo "==> ECS 上生成 content"
  # 远端 /bin/sh 是 dash，不支持 `set -o pipefail`，必须显式用 bash：
  # 否则 `cmd | tail` 的退出码是 tail 的，构建失败会被静默吞掉。
  ssh "$HOST" "bash -o pipefail -c 'cd ${REMOTE_SRC}/site && python3 build.py | tail -8'"
  echo "==> ECS 上 Hugo 构建"
  ssh "$HOST" "bash -o pipefail -c 'cd ${REMOTE_SRC}/site && hugo --minify --gc --cleanDestinationDir 2>&1 | tail -20'"

  echo "==> 发布到 ${REMOTE_DIR}/site"
  ssh "$HOST" "sudo rm -rf ${REMOTE_DIR}/nginx.conf && sudo mkdir -p ${REMOTE_DIR}/site && sudo chown -R \$(id -u):\$(id -g) ${REMOTE_DIR}"
  ssh "$HOST" "rsync -a --delete ${REMOTE_SRC}/site/public/ ${REMOTE_DIR}/site/"
  rsync -az nginx.conf "${HOST}:${REMOTE_DIR}/nginx.conf"
fi

reload_nginx

IP=$(ssh "$HOST" 'curl -s --max-time 8 ifconfig.me' || true)
echo
echo "完成 → http://${IP:-<ECS-IP>}/"
