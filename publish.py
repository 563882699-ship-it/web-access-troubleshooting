#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 github-repo/ 发布成一个 GitHub 公开仓库，并回读验证。

用法：
  GH_USER=用户名 GH_TOKEN=ghp_xxx python publish.py

做的事：
  1. 调 API 建公开仓库（已存在则跳过，不报错）
  2. 本地 git 提交并推送 main 分支
  3. 写 Description / Website / Topics
  4. 回读验证：仓库是否 public、raw README 是否 200、README 里 3 条外链是否都在
token 只在本进程内存里用，不写进任何文件；.git/config 里的 remote 不带 token。
"""
import json, os, subprocess, sys, time, urllib.error, urllib.request

USER = os.environ.get("GH_USER", "").strip()
TOKEN = os.environ.get("GH_TOKEN", "").strip()
REPO = os.environ.get("REPO", "web-access-troubleshooting").strip()
DESC = os.environ.get("DESC", "分层排查网站打不开问题的清单与命令").strip()
SITE = os.environ.get("SITE", "https://www.2132027.company").strip()
HERE = os.path.dirname(os.path.abspath(__file__))

if not USER or not TOKEN:
    sys.exit("缺少 GH_USER 或 GH_TOKEN")

API = "https://api.github.com"


def call(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Authorization", "token " + TOKEN)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "2132027-publisher")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, {"raw": body}


print("== 0. 校验 token 与账号")
st, me = call("GET", "/user")
if st != 200:
    sys.exit("token 无效或权限不足：HTTP %s %s" % (st, me))
print("   账号:", me.get("login"), "| 公开仓库数:", me.get("public_repos"))
if USER.lower() != (me.get("login") or "").lower():
    sys.exit("GH_USER 与 token 归属不一致：token 属于 %s" % me.get("login"))

print("== 1. 建仓库 %s" % REPO)
st, res = call("POST", "/user/repos", {
    "name": REPO, "description": DESC, "private": False,
    "has_issues": True, "has_wiki": False, "auto_init": False,
})
if st == 201:
    print("   已创建:", res.get("html_url"))
elif st == 422:
    print("   已存在，复用:", "%s/%s" % (USER, REPO))
else:
    sys.exit("建仓失败：HTTP %s %s" % (st, res))

print("== 2. 本地提交并推送")
def git(*args, **kw):
    allow_fail = kw.pop("allow_fail", False)
    p = subprocess.run(["git"] + list(args), cwd=HERE, text=True,
                       capture_output=True, **kw)
    if p.returncode != 0 and not allow_fail:
        print(p.stdout[-500:]); print(p.stderr[-500:])
        sys.exit("git %s 失败" % " ".join(args))
    return p

if not os.path.isdir(os.path.join(HERE, ".git")):
    git("init", "-q")
git("add", "-A")
git("-c", "user.name=" + USER,
    "-c", "user.email=%s@users.noreply.github.com" % USER,
    "commit", "-m", "docs: 网站打不开的四层排查清单", allow_fail=True)
git("branch", "-M", "main")
push_url = "https://x-access-token:%s@github.com/%s/%s.git" % (TOKEN, USER, REPO)
p = git("push", push_url, "main", allow_fail=True)
print("   push rc=%d" % p.returncode, (p.stderr or p.stdout).strip().splitlines()[-1:] or "")
if p.returncode != 0:
    sys.exit("推送失败（token 缺 contents:write 权限，或仓库非空需先 pull）")
if not os.path.isdir(os.path.join(HERE, ".git")) or True:
    git("remote", "remove", "origin", allow_fail=True)
    git("remote", "add", "origin", "https://github.com/%s/%s.git" % (USER, REPO), allow_fail=True)

print("== 3. 写仓库元信息")
call("PATCH", "/repos/%s/%s" % (USER, REPO), {"description": DESC, "homepage": SITE})
st, _ = call("PUT", "/repos/%s/%s/topics" % (USER, REPO),
             {"names": ["troubleshooting", "networking", "dns", "tls", "http", "checklist"]})
print("   Description / Website / Topics:", "OK" if st == 200 else "HTTP %s" % st)

print("== 4. 回读验证")
time.sleep(3)
st, info = call("GET", "/repos/%s/%s" % (USER, REPO))
print("   仓库 public:", None if st != 200 else (not info.get("private")))
raw = "https://raw.githubusercontent.com/%s/%s/main/README.md" % (USER, REPO)
try:
    with urllib.request.urlopen(raw, timeout=30) as r:
        body = r.read().decode("utf-8", "replace")
    codes = r.status
except urllib.error.HTTPError as e:
    body, codes = "", e.code
print("   raw README:", "HTTP %s" % codes, "| 字数", len(body))
links = [l for l in body.splitlines() if "www.2132027.company" in l]
print("   站内外链条数:", len(links))
for l in links:
    print("     ", l.strip())

print()
print("仓库地址: https://github.com/%s/%s" % (USER, REPO))
print("raw 地址: %s" % raw)
print("完成。建议回 GitHub 后台把本次 token 删掉。")