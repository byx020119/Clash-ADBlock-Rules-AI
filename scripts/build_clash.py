#!/usr/bin/env python3
"""Build native Clash / mihomo rulesets from local policy and pinned public data."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile
import shutil
from urllib.parse import quote

from qr_gen import encode_qr, render_png
from selection import (
    DAILY,
    POLICY,
    P0_GROUPS,
    P0_ROUTES,
    check_changes,
    select,
    service_lists,
)
from sources import check, digest, load

ROOT = Path(__file__).resolve().parents[1]
TARGET_REPO = "byx020119/Clash-ADBlock-Rules-AI"
TARGET_BRANCH = "main"
PLACEHOLDER_SUBSCRIPTION_URL = "https://example.com/your-clash-subscription"
TAILNET_RULES = (
    "DOMAIN-SUFFIX,ts.net,Tailnet",
    "IP-CIDR,100.64.0.0/10,Tailnet,no-resolve",
)
FALLBACK_RULES = ("GEOIP,CN,DIRECT", "MATCH,日常代理", "MATCH,REJECT")


def yaml_quote(item: str) -> str:
    escaped = item.replace("'", "''")
    return f"'{escaped}'"


def render_inline_provider(name: str, behavior: str, items: list[str]) -> list[str]:
    lines = [
        f"  {name}:",
        "    type: inline",
        f"    behavior: {behavior}",
        "    payload:",
    ]
    lines.extend(f"      - {yaml_quote(item)}" for item in items)
    return lines


def render_http_provider(name: str, behavior: str, fmt: str, url: str) -> list[str]:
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
        lines.extend(
            [
                f"  - name: {group}",
                "    type: select",
                "    empty-fallback: REJECT",
                "    proxies:",
            ]
        )
        lines.extend(f"      - {option}" for option in options)
        if service == "claude":
            lines.append("      # - 美国纯净家宽")
        lines.extend(["    use:", "      - Airport", ""])
    return lines


def render_config(
    *,
    profile: str,
    standalone: bool,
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
            p0_providers.extend(
                render_http_provider(
                    names[-1],
                    "classical",
                    "text",
                    f"{raw_base}/rules/p0/{service}.list",
                )
            )
        p0_dns.append(f"    'rule-set:{','.join(names)}':")
        p0_dns.extend(overseas_doh(group, 6))
        for provider in names:
            p0_rules.append(f"  - RULE-SET,{provider},{group}")
            # mihomo skips an outbound without UDP support. Never continue to CN/GEOIP.
            p0_rules.append(f"  - RULE-SET,{provider},REJECT")

    header = [
        f"# Clash-ADBlock-Rules-AI / {profile} ({mode_label})",
        f"# https://github.com/{TARGET_REPO} | Sources and licenses: manifest.json, NOTICE",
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
        providers.extend(
            render_inline_provider("local-domain", "domain", domains["local"])
        )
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
        providers.extend(
            render_inline_provider("overseas", "domain", domains["overseas"])
        )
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
        *(f"  - {rule}" for rule in TAILNET_RULES),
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
            *(f"  - {rule}" for rule in FALLBACK_RULES),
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
        timeout=45,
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


def policy_hashes():
    return {
        f.relative_to(ROOT).as_posix(): digest(f.read_bytes())
        for f in sorted(POLICY.rglob("*"))
        if f.is_file() and f.suffix in (".list", ".toml")
    }


def generate(out_dir, inputs, p0, domains, ipcidrs, stats, mihomo_bin, mihomo_version):
    # Write plain text rulesets
    for name, items in p0.items():
        write_text(out_dir / "rules" / "p0" / f"{name}.list", "\n".join(items) + "\n")

    for name, items in domains.items():
        src = out_dir / "rules" / "domain" / f"{name}.txt"
        write_text(src, "\n".join(items) + "\n")
        compile_mrs(mihomo_bin, "domain", src, src.with_suffix(".mrs"))

    for name, items in ipcidrs.items():
        src = out_dir / "rules" / "ipcidr" / f"{name}.txt"
        write_text(src, "\n".join(items) + "\n")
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
            p0=p0,
            domains=domains,
            ipcidrs=ipcidrs,
        )
        write_text(out_dir / "configs" / filename, content)

    # Generate clash:// QR codes for Standard & Lite
    qr_links = build_qr_codes(out_dir)

    counts = {
        "p0.total": len(p0["all"]),
        **{"p0." + key.replace("-", "."): len(p0[key]) for key in P0_GROUPS},
        "local.total": len(domains["local"]) + len(ipcidrs["local"]),
        "tailnet.total": len(TAILNET_RULES),
        "fallback.total": len(FALLBACK_RULES),
        "overseas.total": len(domains["overseas"]),
        "cn.total": len(domains["cn"]),
        "ads.lite": len(domains["ads-lite"]),
        "ads.standard.domain": len(domains["ads-standard"]),
        "ads.standard.ip": len(ipcidrs["ads-standard-ip"]),
        "ads.standard.total": len(domains["ads-standard"])
        + len(ipcidrs["ads-standard-ip"]),
    }
    # Count the shipped rules once, regardless of live mirrors or repeated RULE-SET references.
    shared = sum(
        counts[f"{key}.total"]
        for key in ("p0", "cn", "overseas", "local", "tailnet", "fallback")
    )
    counts["standard.total"] = shared + counts["ads.standard.total"]
    counts["lite.total"] = shared + counts["ads.lite"]

    shutil.copyfile(ROOT / "README.md", out_dir / "README.md")
    update_readme_markers(out_dir / "README.md", counts, qr_links)

    outputs: dict[str, dict[str, object]] = {}
    for folder in ("rules", "configs"):
        base = out_dir / folder
        for path in sorted(p for p in base.rglob("*") if p.is_file()):
            rel = path.relative_to(out_dir).as_posix()
            raw = path.read_bytes()
            outputs[rel] = {"bytes": len(raw), "sha256": digest(raw)}

    manifest = {
        "inputs": inputs,
        "policy": policy_hashes(),
        "selection": stats,
        "compiler": {"mihomo": mihomo_version},
        "counts": counts,
        "outputs": outputs,
    }
    write_text(
        out_dir / "manifest.json",
        json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
    )
    print(
        "Built Clash rules: "
        f"P0={counts['p0.total']}, CN={counts['cn.total']}, "
        f"Overseas={counts['overseas.total']}, "
        f"Ads(Lite={counts['ads.lite']}, Standard={counts['ads.standard.total']})"
    )
    return manifest


def build(out_dir, cache, mihomo_bin, mihomo_version, *, locked=False, offline=False):
    baseline = json.loads((ROOT / "manifest.json").read_text("utf-8"))
    if locked or offline:
        check(policy_hashes() == baseline["policy"], "local policy differs from lock")
        check(
            mihomo_version == baseline["compiler"]["mihomo"],
            "compiler version differs from lock",
        )
    p0 = service_lists()
    data, inputs = load(
        cache, baseline["inputs"] if locked or offline else None, offline
    )
    domains, ipcidrs, stats = select(data, p0["all"])
    check_changes(ROOT, domains, ipcidrs)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        manifest = generate(
            stage, inputs, p0, domains, ipcidrs, stats, mihomo_bin, mihomo_version
        )
        if locked or offline:
            check(manifest == baseline, "rebuild differs from committed manifest")
        for rel in [*manifest["outputs"], "README.md", "manifest.json"]:
            dest = out_dir / rel
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(stage / rel, dest)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT)
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache")
    parser.add_argument("--locked", action="store_true", help="Reproduce manifest.json")
    parser.add_argument(
        "--offline", action="store_true", help="Use locked local snapshots only"
    )
    parser.add_argument("--mihomo", type=Path, required=True)
    parser.add_argument("--mihomo-version", default="v1.19.36")
    args = parser.parse_args()
    binary = args.mihomo.resolve()
    version = subprocess.check_output([str(binary), "-v"], text=True, timeout=15)
    check(args.mihomo_version in version.split(), "unexpected mihomo version")
    build(
        args.out,
        args.cache,
        binary,
        args.mihomo_version,
        locked=args.locked,
        offline=args.offline,
    )


if __name__ == "__main__":
    main()
