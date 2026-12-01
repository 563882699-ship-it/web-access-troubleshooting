#!/usr/bin/env bash
# 一次性把本目录发布为 GitHub 公开仓库
#
# 用法（在本目录下执行）：
#   GH_USER=你的用户名 GH_TOKEN=个人访问令牌 bash push.sh
#   令牌在 GitHub → Settings → Developer settings → Personal access tokens 生成，勾 repo 权限
#
# 说明：token 只在推送那一条命令里出现，不会写进 .git/config，推完不带凭据残留。
set -euo pipefail
cd "$(dirname "$0")"

REPO="${REPO:-web-access-troubleshooting}"
DESC="${DESC:-分层排查网站打不开问题的清单与命令}"
: "${GH_USER:?需要 GH_USER（GitHub 用户名）}"
: "${GH_TOKEN:?需要 GH_TOKEN（个人访问令牌，勾 repo 权限）}"

echo "== 1. 建仓（已存在会返回 422，忽略即可）"
curl -s -o /dev/null -w '  HTTP %{http_code}\n' -X POST \
  -H "Authorization: token $GH_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/user/repos \
  -d "{\"name\":\"$REPO\",\"description\":\"$DESC\",\"private\":false,\"has_issues\":true,\"has_wiki\":false}" || true

echo "== 2. 本地提交"
if [ ! -d .git ]; then git init -q; fi
git add -A
git -c user.name="$GH_USER" -c user.email="$GH_USER@users.noreply.github.com" \
    commit -m "docs: 网站打不开的四层排查清单" >/dev/null 2>&1 && echo "  已提交" || echo "  无新增变更"
git branch -M main

echo "== 3. 推送"
git push "https://x-access-token:$GH_TOKEN@github.com/$GH_USER/$REPO.git" main

echo "== 4. 添加 topics（便于被发现）"
curl -s -o /dev/null -w '  HTTP %{http_code}\n' -X PUT \
  -H "Authorization: token $GH_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/"$GH_USER"/"$REPO"/topics \
  -d '{"names":["troubleshooting","networking","dns","tls","http","checklist"]}' || true

echo
echo "完成：https://github.com/$GH_USER/$REPO"
echo "两步收尾（建议做）："
echo "  1) 仓库页右上 Edit → Website 填 https://www.2132027.company ，About 描述里不要堆关键词"
echo "  2) 直接访问 raw 文件确认可读："
echo "     https://raw.githubusercontent.com/$GH_USER/$REPO/main/README.md"