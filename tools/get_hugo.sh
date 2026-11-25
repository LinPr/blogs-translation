#!/usr/bin/env bash
# 安装 hugo 到 ./.bin/hugo（站点的 deploy.sh 会自动用它）。
#
# 为什么需要这个脚本：本机装 hugo 有三条路，成功率从高到低：
#   1. 直接下官方 release 二进制（github.com，时通时不通）
#   2. 走 goproxy.cn 用本地 Go 工具链编译（go install）
#   3. apt（版本太老，Hugo 0.68 不支持本仓库的配置项，不推荐）
#
# 用法：
#   ./tools/get_hugo.sh              # 自动选路
#   ./tools/get_hugo.sh 0.170.1      # 指定版本
#   ./tools/get_hugo.sh --check      # 只检查现有 hugo 是否可用
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT="$(pwd)"
BIN="${ROOT}/.bin"
VERSION="${1:-0.170.1}"
mkdir -p "$BIN"

if [ "${1:-}" = "--check" ]; then
  for h in "${BIN}/hugo" hugo; do
    if command -v "$h" >/dev/null 2>&1 || [ -x "$h" ]; then
      echo "找到 $h: $("$h" version 2>/dev/null | head -1)"
      exit 0
    fi
  done
  echo "未找到 hugo，请跑 ./tools/get_hugo.sh"
  exit 1
fi

# 已经装好就不重复下载
if [ -x "${BIN}/hugo" ]; then
  echo "已存在 ${BIN}/hugo: $("${BIN}/hugo" version | head -1)"
  echo "要重装请先删除它。"
  exit 0
fi

echo "==> 目标：hugo v${VERSION} → ${BIN}/hugo"

# ---- 路线 1：官方 release ----
url="https://github.com/gohugoio/hugo/releases/download/v${VERSION}/hugo_${VERSION}_linux-amd64.tar.gz"
echo "==> 尝试官方 release"
if curl -fsSL --connect-timeout 15 --max-time 300 -o "${BIN}/hugo.tgz" "$url"; then
  tar xzf "${BIN}/hugo.tgz" -C "${BIN}" hugo
  rm -f "${BIN}/hugo.tgz"
  chmod +x "${BIN}/hugo"
  echo "==> 完成：$("${BIN}/hugo" version | head -1)"
  exit 0
fi
echo "    下载失败（github 可能不通）"

# ---- 路线 2：goproxy.cn + go install ----
if command -v go >/dev/null 2>&1 || [ -x /usr/local/go/bin/go ]; then
  GO="$(command -v go || echo /usr/local/go/bin/go)"
  echo "==> 改用 goproxy.cn 编译"
  GOBIN="${BIN}" GOPROXY="https://goproxy.cn,direct" \
    "$GO" install "github.com/gohugoio/hugo@v${VERSION}"
  if [ -x "${BIN}/hugo" ]; then
    echo "==> 完成：$("${BIN}/hugo" version | head -1)"
    exit 0
  fi
fi

# ---- 路线 3：提示用户开代理 ----
cat <<'EOF'
==> 都失败了。请试试：

  1) 开本地代理后重跑本脚本：
       proxyon            # zsh 函数，开 http://localhost:1080
       ./tools/get_hugo.sh

  2) 或者让 ECS 代建（慢但可用）：
       cd site && ./deploy.sh --remote

  3) 或者手工下载后放到 ./.bin/hugo 并 chmod +x
EOF
exit 1
