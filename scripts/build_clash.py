#!/usr/bin/env python3
"""Sync Shadowrocket-ADBlock-Rules-AI (main) and compile Clash / mihomo rulesets & configs."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import quote
from urllib.request import Request, urlopen

from qr_gen import encode_qr, render_png

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM_REPO = "byx020119/Shadowrocket-ADBlock-Rules-AI"
UPSTREAM_BRANCH = "main"
TARGET_REPO = "byx020119/Clash-ADBlock-Rules-AI"
TARGET_BRANCH = "main"
PLACEHOLDER_SUBSCRIPTION_URL = "https://example.com/your-clash-subscription"

DAILY = "日常代理"
# Display order and default selection (first option) are independent of matching order.
P0_GROUPS = {
    "claude": ("Claude专用", (DAILY,)),
    "muse": ("Muse专用", ("Claude专用", DAILY)),
    "siri2": ("Siri 2 基础", (DAILY, "Claude专用")),
    "siri3-extra": ("Siri 3 扩展", ("Siri 2 基础", DAILY, "Claude专用")),
    "telegram": ("Telegram 推送", (DAILY, "Claude专用")),
}
# Some new hosts also match Siri 2's apple-relay keyword. Use this order for DNS and routing.
P0_ROUTES = tuple(
    (key, P0_GROUPS[key][0])
    for key in ("claude", "muse", "siri3-extra", "siri2", "telegram")
)
P0_NAMES = ("siri2", "siri3", "muse", "telegram", "claude", "all")
UPSTREAM_FILES = (
    "standard.conf",
    "lite.conf",
    "manifest.json",
    "NOTICE",
    *(f"lists/{name}.list" for name in P0_NAMES),
)
EXPECTED_SECTIONS = (
    "local",
    "P0",
    "Advertising",
    "overseas",
    "cn/media",
    "cn/hosts",
    "cn/products",
    "cn/local",
    "fallback",
)
CN_SECTIONS = ("cn/media", "cn/hosts", "cn/products", "cn/local")


def check(cond: object, msg: str) -> None:
    if not cond:
        raise ValueError(msg)


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def rows(text: str) -> list[str]:
    return [
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


def fetch(url: str, limit: int = 12_000_000) -> bytes:
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            headers = {"User-Agent": "Clash-ADBlock-Rules-AI-Builder/1"}
            token = os.getenv("GH_READ_TOKEN") or os.getenv("GITHUB_TOKEN")
            if url.startswith("https://api.github.com/") and token:
                headers["Authorization"] = f"Bearer {token}"
            with urlopen(Request(url, headers=headers), timeout=35) as resp:
                data = resp.read(limit + 1)
                check(
                    resp.status == 200 and 0 < len(data) <= limit,
                    f"invalid HTTP response from {url}",
                )
                return data
        except OSError as exc:
            last_err = exc
            if attempt < 2:
                time.sleep(2**attempt)
    assert last_err is not None
    raise last_err


def load_upstream(source_dir: Path | None = None) -> tuple[str, dict[str, bytes]]:
    if source_dir is not None:
        rev = "local"
        blobs = {rel: (source_dir / rel).read_bytes() for rel in UPSTREAM_FILES}
    else:
        commit_url = (
            f"https://api.github.com/repos/{UPSTREAM_REPO}/commits/{UPSTREAM_BRANCH}"
        )
        rev = json.loads(fetch(commit_url))["sha"]
        check(re.fullmatch(r"[a-f0-9]{40}", rev), f"invalid upstream sha: {rev}")
        blobs = {}
        for rel in UPSTREAM_FILES:
            raw_url = f"https://raw.githubusercontent.com/{UPSTREAM_REPO}/{rev}/{rel}"
            blobs[rel] = fetch(raw_url)

    upstream_manifest = json.loads(blobs["manifest.json"])
    for key in ("standard.conf", "lite.conf"):
        expected = upstream_manifest["outputs"][key]["sha256"]
        check(digest(blobs[key]) == expected, f"upstream checksum mismatch: {key}")
    return rev, blobs


def parse_conf_sections(conf_text: str) -> dict[str, list[str]]:
    check("[Rule]" in conf_text, "missing [Rule] section")
    rule_body = conf_text.split("[Rule]", 1)[1]
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for raw_line in rule_body.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("# "):
            current = line[2:].strip()
            sections.setdefault(current, [])
            continue
        if line.startswith("#"):
            continue
        check(current is not None, f"rule before section header: {line}")
        sections[current].append(line)
    for name in EXPECTED_SECTIONS:
        check(name in sections, f"missing expected section: {name}")
    check(
        sections["fallback"] == ["GEOIP,CN,DIRECT", "FINAL,PROXY"],
        f"unexpected fallback rules: {sections['fallback']}",
    )
    return sections


def split_domain_and_ip(
    lines: list[str], expected_action: str
) -> tuple[list[str], list[str]]:
    domain_items: list[str] = []
    ip_items: list[str] = []
    for line in lines:
        parts = [p.strip() for p in line.split(",")]
        check(len(parts) >= 3, f"malformed rule: {line}")
        kind, value, action = parts[0], parts[1], parts[2]
        check(action == expected_action, f"unexpected action in {line}")
        if kind == "DOMAIN":
            domain_items.append(value.lower())
        elif kind == "DOMAIN-SUFFIX":
            domain_items.append(f"+.{value.lower()}")
        elif kind in ("IP-CIDR", "IP-CIDR6"):
            ip_items.append(value)
        else:
            raise ValueError(f"unsupported rule type in domain/ip section: {line}")
    return sorted(set(domain_items)), sorted(set(ip_items))


def normalize_p0_list(text: str) -> list[str]:
    out = list(dict.fromkeys(rows(text)))
    check(bool(out), "empty P0 list")
    for line in out:
        kind = line.split(",", 1)[0]
        check(
            kind
            in (
                "DOMAIN",
                "DOMAIN-SUFFIX",
                "DOMAIN-KEYWORD",
                "IP-CIDR",
                "IP-CIDR6",
                "IP-ASN",
            ),
            f"unexpected P0 rule type: {line}",
        )
    return out


def yaml_quote(item: str) -> str:
    escaped = item.replace("'", "''")
    return f"'{escaped}'"


def render_inline_provider(
    name: str, behavior: str, items: list[str]
) -> list[str]:
    lines = [
        f"  {name}:",
        "    type: inline",
        f"    behavior: {behavior}",
        "    payload:",
    ]
    lines.extend(f"      - {yaml_quote(item)}" for item in items)
    return lines


def render_http_provider(
    name: str, behavior: str, fmt: str, url: str
) -> list[str]:
    return [
        f"  {name}:",
        "    type: http",
        f"    behavior: {behavior}",
        f"    format: {fmt}",
        f"    url: {url}",
        "    interval: 86400",
    ]


def clash_install_url(config_url: str) -> str:
    return f"clash://install-config?rules=original&url={quote(config_url, safe='')}"


def overseas_doh(group: str, indent: int) -> list[str]:
    return [
        " " * indent + "- " + yaml_quote(f"https://{host}/dns-query#{group}")
        for host in ("1.1.1.1", "dns.google")
    ]


def render_p0_groups() -> list[str]:
    lines = []
    for service, (group, options) in P0_GROUPS.items():
        lines.extend([
            f"  - name: {group}",
            "    type: select",
            "    empty-fallback: REJECT",
            "    proxies:",
        ])
        lines.extend(f"      - {option}" for option in options)
        if service == "claude":
            lines.append("      # - 美国纯净家宽")
        lines.extend(["    use:", "      - Airport", ""])
    return lines


def render_config(
    *,
    profile: str,
    standalone: bool,
    upstream_rev: str,
    p0: dict[str, list[str]],
    domains: dict[str, list[str]],
    ipcidrs: dict[str, list[str]],
) -> str:
    check(profile in ("lite", "standard"), f"unknown profile: {profile}")
    mode_label = "Standalone (Inline)" if standalone else "Remote MRS"
    raw_base = f"https://raw.githubusercontent.com/{TARGET_REPO}/{TARGET_BRANCH}"

    # Keep the shipped snapshot independent of the download, even on a 200
    # response containing a partial list. Live lists can add coverage immediately.
    p0_dns = []
    p0_rules = []
    p0_providers = []
    for service, group in P0_ROUTES:
        name = f"p0-{service}"
        names = [name]
        p0_providers.extend(render_inline_provider(name, "classical", p0[service]))
        if not standalone:
            names.append(f"{name}-live")
            p0_providers.extend(render_http_provider(
                names[-1], "classical", "text", f"{raw_base}/rules/p0/{service}.list"
            ))
        p0_dns.append(f"    'rule-set:{','.join(names)}':")
        p0_dns.extend(overseas_doh(group, 6))
        for provider in names:
            p0_rules.append(f"  - RULE-SET,{provider},{group}")
            # mihomo skips an outbound without UDP support. Never continue to CN/GEOIP.
            p0_rules.append(f"  - RULE-SET,{provider},REJECT")

    header = [
        f"# Clash / mihomo Routes / V2 / {profile} ({mode_label})",
        f"# Synced from https://github.com/{UPSTREAM_REPO}/commit/{upstream_rev}",
        "# 导入后请将 proxy-providers.Airport.url 替换为你的机场 Clash 订阅链接",
        "# 请勿公开包含个人订阅 Token 或代理凭据的配置文件",
        "",
        "mode: rule",
        "ipv6: false",
        "",
        "dns:",
        "  enable: true",
        "  ipv6: false",
        "  enhanced-mode: fake-ip",
        "  fake-ip-range: 198.18.0.1/16",
        "  fake-ip-filter:",
        "    - '+.ts.net'",
        "    - '*.lan'",
        "    - '*.local'",
        "    - '*.internal'",
        "    - 'localhost.ptlogin2.qq.com'",
        "    - 'captive.apple.com'",
        "    - 'time.apple.com'",
        "    - 'time-ios.apple.com'",
        "    - 'time.*.com'",
        "    - 'ntp.*.com'",
        "    - '+.msftconnecttest.com'",
        "    - '+.msftncsi.com'",
        "    - 'dns.alidns.com'",
        "    - 'doh.pub'",
        "  default-nameserver:",
        "    - 223.5.5.5",
        "    - 119.29.29.29",
        "  proxy-server-nameserver:",
        "    - 'https://dns.alidns.com/dns-query#DIRECT'",
        "    - 'https://doh.pub/dns-query#DIRECT'",
        "  direct-nameserver:",
        "    - 'https://dns.alidns.com/dns-query#DIRECT'",
        "    - 'https://doh.pub/dns-query#DIRECT'",
        "  respect-rules: true",
        "  nameserver:",
        *overseas_doh(DAILY, 4),
        "  nameserver-policy:",
        "    # 与业务共用专项规则和策略组，优先于通用 DNS 分流",
        *p0_dns,
        "    '+.ts.net':",
        "      - tailscale://Tailscale",
        "    'rule-set:local-domain':",
        "      - system",
        "    'rule-set:overseas':",
        *overseas_doh(DAILY, 6),
        "    'rule-set:cn-direct':",
        "      - 'https://dns.alidns.com/dns-query#DIRECT'",
        "      - 'https://doh.pub/dns-query#DIRECT'",
        "",
        "proxy-providers:",
        "  Airport:",
        "    type: http",
        "    # 首次拉取订阅不能依赖尚未加载的节点",
        "    proxy: DIRECT",
        "    exclude-type: 'direct|dns|pass|compatible|reject|reject-drop'",
        "    # 将下方示例链接替换为你自己的机场 Clash 订阅链接",
        f"    url: '{PLACEHOLDER_SUBSCRIPTION_URL}'",
        "    interval: 86400",
        "    health-check:",
        "      enable: true",
        "      url: https://www.gstatic.com/generate_204",
        "      interval: 600",
        "",
        "proxies:",
        "  - name: Tailscale",
        "    type: tailscale",
        "    hostname: my-iphone",
        "    # Auth Key 登录（全版本通用）：前往 Tailscale 后台 Settings -> Keys 生成密钥后取消下方注释填入",
        "    # auth-key: 'tskey-auth-xxxxxxxxxxxx'",
        "    # 默认直连；若所在网络直连控制服务器或 DERP 中继受阻，可取消下方注释借主力代理握手",
        "    # dialer-proxy: 日常代理",
        "    udp: true",
        "    accept-routes: true",
        "    # 仅偶尔访问内网时可取消下方注释，闲置 5 分钟自动断开省电（clash.md >= 1.0.23）",
        "    # idle-session-timeout: 300",
        "",
        "  # 如需给 Claude / Muse 叠加静态家宽落地（链式代理），取消注释并按实际参数填写：",
        "  # - name: 美国纯净家宽",
        "  #   type: socks5",
        "  #   server: 1.2.3.4",
        "  #   port: 1080",
        "  #   username: your_user",
        "  #   password: your_password",
        "  #   udp: true",
        "  #   dialer-proxy: 日常代理",
        "",
        "proxy-groups:",
        "  - name: 日常代理",
        "    type: select",
        "    empty-fallback: REJECT",
        "    use:",
        "      - Airport",
        "",
        *render_p0_groups(),
        "  - name: Tailnet",
        "    type: select",
        "    proxies:",
        "      - Tailscale",
        "      - DIRECT",
        "",
        "  - name: 广告拦截",
        "    type: select",
        "    proxies:",
        "      - REJECT",
        "      - DIRECT",
        "",
        "rule-providers:",
    ]

    providers: list[str] = p0_providers
    ad_domain_key = "ads-standard" if profile == "standard" else "ads-lite"

    if standalone:
        providers.extend(render_inline_provider("local-domain", "domain", domains["local"]))
        providers.extend(render_inline_provider("local-ip", "ipcidr", ipcidrs["local"]))
        providers.extend(
            render_inline_provider(ad_domain_key, "domain", domains[ad_domain_key])
        )
        if profile == "standard":
            providers.extend(
                render_inline_provider(
                    "ads-standard-ip", "ipcidr", ipcidrs["ads-standard-ip"]
                )
            )
        providers.extend(render_inline_provider("overseas", "domain", domains["overseas"]))
        providers.extend(render_inline_provider("cn-direct", "domain", domains["cn"]))
    else:
        providers.extend(
            render_http_provider(
                "local-domain", "domain", "mrs", f"{raw_base}/rules/domain/local.mrs"
            )
        )
        providers.extend(
            render_http_provider(
                "local-ip", "ipcidr", "mrs", f"{raw_base}/rules/ipcidr/local.mrs"
            )
        )
        providers.extend(
            render_http_provider(
                ad_domain_key,
                "domain",
                "mrs",
                f"{raw_base}/rules/domain/{ad_domain_key}.mrs",
            )
        )
        if profile == "standard":
            providers.extend(
                render_http_provider(
                    "ads-standard-ip",
                    "ipcidr",
                    "mrs",
                    f"{raw_base}/rules/ipcidr/ads-standard-ip.mrs",
                )
            )
        providers.extend(
            render_http_provider(
                "overseas", "domain", "mrs", f"{raw_base}/rules/domain/overseas.mrs"
            )
        )
        providers.extend(
            render_http_provider(
                "cn-direct", "domain", "mrs", f"{raw_base}/rules/domain/cn.mrs"
            )
        )

    rule_lines = [
        "",
        "rules:",
        "  # 专项优先。第二条拒绝不支持 UDP 等情况下的越级回退",
        *p0_rules,
        "",
        "  # Tailscale 内网与 MagicDNS（已配合 fake-ip-filter 与 tailscale:// 解析真实 100.x IP）",
        "  - DOMAIN-SUFFIX,ts.net,Tailnet",
        "  - IP-CIDR,100.64.0.0/10,Tailnet,no-resolve",
        "",
        "  # 本地与私网直连",
        "  - RULE-SET,local-domain,DIRECT",
        "  - RULE-SET,local-ip,DIRECT,no-resolve",
        "",
        "  # 广告拦截",
        f"  - RULE-SET,{ad_domain_key},广告拦截",
    ]
    if profile == "standard":
        rule_lines.append("  - RULE-SET,ads-standard-ip,广告拦截,no-resolve")

    rule_lines.extend(
        [
            "",
            "  # 海外例外（优先于国内白名单）",
            "  - RULE-SET,overseas,日常代理",
            "  - RULE-SET,overseas,REJECT",
            "",
            "  # 双源核验国内业务直连（含精准根域、媒体 CDN 与苹果国内基础服务）",
            "  - RULE-SET,cn-direct,DIRECT",
            "",
            "  # 兜底",
            "  - GEOIP,CN,DIRECT",
            "  - MATCH,日常代理",
            "  - MATCH,REJECT",
            "",
        ]
    )

    return "\n".join(header + providers + rule_lines)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def compile_mrs(mihomo_bin: Path, behavior: str, src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [str(mihomo_bin), "convert-ruleset", behavior, "text", str(src), str(dst)],
        capture_output=True,
        text=True,
        check=False,
    )
    check(
        proc.returncode == 0 and dst.is_file() and dst.stat().st_size > 0,
        f"mihomo convert-ruleset failed for {src}: {proc.stderr or proc.stdout}",
    )


def build_qr_codes(out_dir: Path) -> dict[str, dict[str, object]]:
    raw_base = f"https://raw.githubusercontent.com/{TARGET_REPO}/{TARGET_BRANCH}"
    links: dict[str, dict[str, object]] = {}
    for name in ("standard", "lite"):
        url = f"{raw_base}/configs/{name}.yaml"
        payload = clash_install_url(url)
        version, matrix = encode_qr(payload)
        png = render_png(matrix, scale=6, border=4)
        qr_path = out_dir / "configs" / "qr" / f"{name}.png"
        write_bytes(qr_path, png)
        links[name] = {
            "url": url,
            "payload": payload,
            "qr_version": version,
            "modules": len(matrix),
            "sha256": digest(png),
        }
    write_text(
        out_dir / "configs" / "qr" / "links.json",
        json.dumps(links, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
    )
    return links


def update_readme_markers(
    readme_path: Path, counts: dict[str, int], qr_links: dict[str, dict[str, object]]
) -> None:
    if not readme_path.is_file():
        return
    text = readme_path.read_text(encoding="utf-8")

    def repl_count(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in counts:
            raise ValueError(f"unknown README counter marker: {key}")
        return f"<!--count:{key}-->{counts[key]:,}"

    updated = re.sub(r"<!--count:([a-z0-9.]+)-->[0-9,]*", repl_count, text)

    replacements = {
        "standard-url": str(qr_links["standard"]["url"]),
        "lite-url": str(qr_links["lite"]["url"]),
        "standard-install": str(qr_links["standard"]["payload"]),
        "lite-install": str(qr_links["lite"]["payload"]),
    }

    def repl_raw(match: re.Match[str]) -> str:
        key = match.group(2)
        if key not in replacements:
            raise ValueError(f"unknown README raw marker: {key}")
        return f"{match.group(1)}\n```text\n{replacements[key]}\n```\n{match.group(3)}"

    updated = re.sub(
        r"(<!--raw:([a-z0-9._-]+)-->).*?(<!--/raw:\2-->)",
        repl_raw,
        updated,
        flags=re.DOTALL,
    )
    write_text(readme_path, updated)


def build(
    out_dir: Path,
    *,
    source_dir: Path | None = None,
    mihomo_bin: Path | None = None,
    mihomo_version: str = "none",
    update_readme: bool = True,
) -> dict:
    upstream_rev, blobs = load_upstream(source_dir)
    upstream_manifest = json.loads(blobs["manifest.json"])

    std_sections = parse_conf_sections(blobs["standard.conf"].decode("utf-8"))
    lite_sections = parse_conf_sections(blobs["lite.conf"].decode("utf-8"))

    # Verify non-ad sections stay identical between standard and lite
    for sec in ("local", "P0", "overseas", *CN_SECTIONS, "fallback"):
        check(
            std_sections[sec] == lite_sections[sec],
            f"standard/lite mismatch in section {sec}",
        )

    p0 = {
        name: normalize_p0_list(blobs[f"lists/{name}.list"].decode("utf-8"))
        for name in P0_NAMES
    }
    # Upstream Siri 3 includes the shared base. Publish only the extension here.
    base = set(p0["siri2"])
    siri3_full = p0.pop("siri3")
    check(base <= set(siri3_full), "siri3 must include siri2")
    p0["siri3-extra"] = [rule for rule in siri3_full if rule not in base]
    check(p0["siri3-extra"], "empty Siri 3 extension")
    combined_p0 = list(dict.fromkeys(rule for key, _ in P0_ROUTES for rule in p0[key]))
    check(
        set(combined_p0) == set(p0["all"]) and len(combined_p0) == len(p0["all"]),
        "P0 list union drift",
    )
    expected_p0 = set()
    for item in combined_p0:
        kind, value, *flags = item.split(",")
        expected_p0.add(",".join([kind, value, "PROXY", *flags]))
    check(
        len(std_sections["P0"]) == len(expected_p0)
        and set(std_sections["P0"]) == expected_p0,
        "conf P0 rules or actions differ from the service lists",
    )

    local_domains, local_ips = split_domain_and_ip(std_sections["local"], "DIRECT")
    overseas_domains, overseas_ips = split_domain_and_ip(
        std_sections["overseas"], "PROXY"
    )
    check(not overseas_ips, "unexpected IP rules in overseas section")

    cn_raw = [line for sec in CN_SECTIONS for line in std_sections[sec]]
    cn_domains, cn_ips = split_domain_and_ip(cn_raw, "DIRECT")
    check(not cn_ips, "unexpected IP rules in CN sections")

    ads_lite_domains, ads_lite_ips = split_domain_and_ip(
        lite_sections["Advertising"], "REJECT"
    )
    check(not ads_lite_ips, "unexpected IP rules in Lite Advertising")

    ads_std_domains, ads_std_ips = split_domain_and_ip(
        std_sections["Advertising"], "REJECT"
    )

    domains = {
        "local": local_domains,
        "overseas": overseas_domains,
        "cn": cn_domains,
        "ads-lite": ads_lite_domains,
        "ads-standard": ads_std_domains,
    }
    ipcidrs = {
        "local": local_ips,
        "ads-standard-ip": ads_std_ips,
    }

    # Write plain text rulesets
    for name, items in p0.items():
        write_text(out_dir / "rules" / "p0" / f"{name}.list", "\n".join(items) + "\n")

    for name, items in domains.items():
        src = out_dir / "rules" / "domain" / f"{name}.txt"
        write_text(src, "\n".join(items) + "\n")
        if mihomo_bin is not None:
            compile_mrs(mihomo_bin, "domain", src, src.with_suffix(".mrs"))

    for name, items in ipcidrs.items():
        src = out_dir / "rules" / "ipcidr" / f"{name}.txt"
        write_text(src, "\n".join(items) + "\n")
        if mihomo_bin is not None:
            compile_mrs(mihomo_bin, "ipcidr", src, src.with_suffix(".mrs"))

    # Write Clash / mihomo YAML configs (both remote MRS & standalone inline)
    config_specs = (
        ("lite.yaml", "lite", False),
        ("standard.yaml", "standard", False),
        ("standalone-lite.yaml", "lite", True),
        ("standalone-standard.yaml", "standard", True),
    )
    for filename, profile, standalone in config_specs:
        content = render_config(
            profile=profile,
            standalone=standalone,
            upstream_rev=upstream_rev,
            p0=p0,
            domains=domains,
            ipcidrs=ipcidrs,
        )
        write_text(out_dir / "configs" / filename, content)

    # Generate clash:// QR codes for Standard & Lite
    qr_links = build_qr_codes(out_dir)

    # Sync NOTICE
    notice_text = (
        f"Clash-ADBlock-Rules-AI | Synced from {UPSTREAM_REPO}@{upstream_rev}\n"
        "Build and conversion scripts are MIT licensed (see LICENSE).\n"
        "Upstream notice and third-party rule licenses follow below:\n\n"
        + blobs["NOTICE"].decode("utf-8").strip()
        + "\n"
    )
    write_text(out_dir / "NOTICE", notice_text)

    counts = {
        "p0.total": len(p0["all"]),
        "p0.claude": len(p0["claude"]),
        "p0.muse": len(p0["muse"]),
        "p0.siri2": len(p0["siri2"]),
        "p0.siri3.extra": len(p0["siri3-extra"]),
        "p0.telegram": len(p0["telegram"]),
        "local.total": len(local_domains) + len(local_ips),
        "overseas.total": len(overseas_domains),
        "cn.total": len(cn_domains),
        "ads.lite": len(ads_lite_domains),
        "ads.standard.domain": len(ads_std_domains),
        "ads.standard.ip": len(ads_std_ips),
        "ads.standard.total": len(ads_std_domains) + len(ads_std_ips),
    }

    if update_readme:
        update_readme_markers(out_dir / "README.md", counts, qr_links)

    outputs: dict[str, dict[str, object]] = {}
    for folder in ("rules", "configs"):
        base = out_dir / folder
        for path in sorted(p for p in base.rglob("*") if p.is_file()):
            rel = path.relative_to(out_dir).as_posix()
            raw = path.read_bytes()
            outputs[rel] = {"bytes": len(raw), "sha256": digest(raw)}

    manifest = {
        "upstream": {
            "repo": UPSTREAM_REPO,
            "branch": UPSTREAM_BRANCH,
            "revision": upstream_rev,
            "inputs": upstream_manifest.get("inputs", {}),
        },
        "compiler": {
            "mihomo": mihomo_version if mihomo_bin is not None else "skipped",
        },
        "counts": counts,
        "outputs": outputs,
    }
    write_text(
        out_dir / "manifest.json",
        json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
    )
    print(
        f"Built Clash rules from {UPSTREAM_REPO}@{upstream_rev[:12]}: "
        f"P0={counts['p0.total']}, CN={counts['cn.total']}, "
        f"Overseas={counts['overseas.total']}, "
        f"Ads(Lite={counts['ads.lite']}, Standard={counts['ads.standard.total']})"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT)
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=None,
        help="Optional local Shadowrocket-ADBlock-Rules-AI checkout for offline builds",
    )
    parser.add_argument(
        "--mihomo",
        type=Path,
        default=None,
        help="Path to mihomo binary for compiling .mrs rulesets",
    )
    parser.add_argument("--mihomo-version", default="unknown")
    parser.add_argument("--no-readme", action="store_true")
    args = parser.parse_args()
    build(
        args.out,
        source_dir=args.source_dir,
        mihomo_bin=args.mihomo,
        mihomo_version=args.mihomo_version,
        update_readme=not args.no_readme,
    )


if __name__ == "__main__":
    main()
