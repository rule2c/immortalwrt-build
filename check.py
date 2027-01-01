#!/usr/bin/env python3
"""对比上一版发布，判断这台设备值不值得重新编译，并写出更新说明。

在 openwrt 源码目录里跑（feeds 已更新）：../check.py <设备> <更新说明文件>
门槛：KEY 里的组件有安全修复，MAJOR 里的包升了大版本，或与本机有关的更新累计满 THRESHOLD 条。
"""
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

THRESHOLD = 60
# 直接处理外部流量的组件（源码目录名，kernel 指内核和本机平台）；其他包的安全修复太频繁，只计入累计条数
KEY = {"kernel", "dropbear", "dnsmasq", "hostapd", "mt_wifi", "ppp", "netifd", "odhcpd", "odhcp6c",
       "firewall4", "miniupnpd", "uhttpd", "tailscale", "nikki", "mihomo-meta"}
# 版本号前两段变了算大版本，如 1.104.6 → 1.106.4
MAJOR = ("tailscale", "mihomo-meta")
# 正文里单说 security 的多半不是修漏洞，所以正文只认 CVE 编号
CVE = re.compile(r"CVE-\d{4}-\d+")
SECURITY = re.compile(r"\bsecurity\b|vulnerab|\bvulns?\b|\bCVE", re.I)


def run(*cmd):
    return subprocess.run(cmd, check=True, stdout=subprocess.PIPE, text=True, errors="replace").stdout


def strip_abi(name):
    """libopenssl3、libubox20260213 这类包名末尾带 ABI 版本，源码里没有。"""
    return re.sub(r"[-\d.]+$", "", name)


def source_dirs(repo, installed):
    """固件里装了的包，各自对应的源码目录。"""
    dirs = set()
    for f in run("git", "-C", repo, "ls-files", "*/Makefile").split():
        if f.startswith(("target/", "toolchain/", "tools/")):
            continue
        text = Path(repo, f).read_text(errors="replace")
        folder = PurePosixPath(f).parent
        m = re.search(r"^PKG_NAME\s*:?=\s*(\S+)", text, re.M)
        pkg = m[1] if m else folder.name
        names = {pkg, folder.name}
        for kmod, name in re.findall(r"^\s*define (Kernel)?Package/([^/\s]+)\s*$", text, re.M):
            names.add(("kmod-" if kmod else "") + name.replace("$(PKG_NAME)", pkg))
        if any(n in installed or strip_abi(n) in installed for n in names):
            dirs.add(str(folder))
    return dirs


def changes(repo, base, installed, target):
    """base 之后与本机有关的提交：[(标题, 是否关键安全修复)]。"""
    if run("git", "-C", repo, "rev-parse", "HEAD").startswith(base):
        return []
    if run("git", "-C", repo, "rev-parse", "--is-shallow-repository").strip() == "true":
        run("git", "-C", repo, "fetch", "-q", "--unshallow", "--filter=blob:none")
    dirs = source_dirs(repo, installed)
    # 源码没有下载历史文件内容，改名检测会触发逐个下载，慢到跑不完
    log = run("git", "-C", repo, "log", "--no-merges", "--no-renames", "--name-only",
              "--format=%x01%s%x02%b%x03", f"{base}..HEAD")
    result = []
    for entry in log.split("\x01")[1:]:
        title, rest = entry.split("\x02")
        body, files = rest.split("\x03")
        parts = set()
        for f in files.split():
            p = PurePosixPath(f)
            if f.startswith("target/linux/"):
                if p.parts[2] in ("generic", target):
                    parts.add("kernel")
            else:
                parts |= {d.name for d in p.parents if str(d) in dirs}
        if parts:
            security = CVE.search(title + body) or SECURITY.search(title)
            result.append((title, bool(security and parts & KEY)))
    return result


def major_bumps(manifest):
    """MAJOR 里升了大版本的包：["tailscale 1.104.6 → 1.106.4"]。"""
    result = []
    for name in MAJOR:
        old = re.search(rf"^{name} - ([\d.]+)", manifest, re.M)
        if not old:
            continue
        makefile = next(Path("feeds").glob(f"**/{name}/Makefile"))
        new = re.search(r"^PKG_VERSION:=(\S+)", makefile.read_text(), re.M)
        if old[1].split(".")[:2] != new[1].split(".")[:2]:
            result.append(f"{name} {old[1]} → {new[1]}")
    return result


def evaluate(device, config):
    """返回（要不要编, 更新说明）。"""
    tags = [t for t in run("gh", "api", "repos/{owner}/{repo}/releases?per_page=100", "--jq",
                           ".[].tag_name").split() if t.startswith(device + "-")]
    if not tags:
        return True, "首次发布"
    tag = max(tags)  # 标签尾部是编译时间
    assets = run("gh", "release", "view", tag, "--json", "assets", "--jq", ".assets[].name").split()
    if "feeds.buildinfo" not in assets:
        return True, f"上一版 {tag} 没有记录 feed 版本，无法对比"
    body = run("gh", "release", "view", tag, "--json", "body", "--jq", ".body")
    manifest = run("gh", "release", "download", tag, "-p", "*.manifest", "-O", "-")
    feeds = run("gh", "release", "download", tag, "-p", "feeds.buildinfo", "-O", "-")

    installed = {n for line in manifest.splitlines() for n in (line.split(" - ")[0], strip_abi(line.split(" - ")[0]))}
    target = re.search(r"^CONFIG_TARGET_([a-z0-9]+)=y", Path(config).read_text(), re.M)[1]
    bases = [(".", re.search(r"源码 r\d+-([0-9a-f]+)", body)[1])]
    bases += [(f"feeds/{n}", h) for n, h in re.findall(r"^src-git\S* (\S+) \S+\^([0-9a-f]{40})$", feeds, re.M)]

    log = []
    for repo, base in bases:
        try:
            log += changes(repo, base, installed, target)
        except subprocess.CalledProcessError:
            return True, f"{repo} 找不到上一版 {tag} 用的提交 {base}，无法对比"

    security = [t for t, s in log if s]
    major = major_bumps(manifest)
    notes = [f"相比 {tag}：与本机有关的更新 {len(log)} 条，其中关键组件安全修复 {len(security)} 条。"]
    if major:
        notes += ["", "**大版本升级**", ""] + [f"- {m}" for m in major]
    if security:
        notes += ["", "**安全修复**", ""] + [f"- {t}" for t in security]
    if others := [t for t, s in log if not s]:
        notes += ["", "<details><summary>其他更新</summary>", ""] + [f"- {t}" for t in others] + ["", "</details>"]
    return bool(security or major) or len(log) >= THRESHOLD, "\n".join(notes)


if __name__ == "__main__":
    device, out = sys.argv[1:]
    build, notes = evaluate(device, f"../{device}.config")
    Path(out).write_text(notes + "\n")
    build = build or os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
    summary = f"### {device}：{'编译' if build else '更新不多，这次不编'}\n\n{notes}\n"
    print(summary)
    for var, text in (("GITHUB_OUTPUT", f"build={str(build).lower()}\n"), ("GITHUB_STEP_SUMMARY", summary)):
        if path := os.environ.get(var):
            with open(path, "a") as f:
                f.write(text)
