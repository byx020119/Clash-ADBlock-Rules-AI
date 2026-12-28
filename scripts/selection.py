"""Local policy and independent selection of native mihomo domain/IP lists."""

from __future__ import annotations

import ipaddress as ip
from pathlib import Path
import re
import tomllib

from sources import check

POLICY = Path(__file__).resolve().parents[1] / "policy"
DAILY = "日常代理"


def service_groups(spec):
    names = {DAILY}
    groups = {}
    priorities = set()
    for key, cfg in spec.items():
        check(re.fullmatch("[a-z0-9-]+", key) and key != "all", "invalid service id")
        name, options, order = cfg["name"], cfg["follow"], cfg["priority"]
        check(
            re.fullmatch(r"[\w -]+", name) and name == name.strip(), "unsafe group name"
        )
        check(
            name
            not in names
            | {
                "DIRECT",
                "REJECT",
                "COMPATIBLE",
                "Tailscale 组网",
                "WebRTC 防泄漏",
                "Tailscale",
                "广告拦截",
                "GLOBAL",
                "PASS",
            },
            "reserved group",
        )
        check(
            isinstance(options, list) and options and set(options) <= names,
            "invalid group fallback",
        )
        check(
            type(order) is int and order not in priorities, "ambiguous service priority"
        )
        names.add(name)
        priorities.add(order)
        groups[key] = (name, options)
    routes = tuple(
        (k, groups[k][0]) for k in sorted(spec, key=lambda k: spec[k]["priority"])
    )
    return groups, routes


P0_GROUPS, P0_ROUTES = service_groups(
    tomllib.loads((POLICY / "services.toml").read_text())
)
FAMILIES = re.compile(
    r"(?:api|app|img|image|pic|video|vod|static|live|media|music|file|res|cache|assets)\.(?:com|net|org)"
)
HOST = re.compile(
    r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+"
)
SHARED = set(
    "apple.com icloud.com cloudflare.com fastly.net amazonaws.com aliyuncs.com aliapp.org zjcdn.com tencent.com bcebos.com akamaized.net googleapis.com azureedge.net github.io cloudfront.net".split()
)
CANARIES = "p3-tt.byteimg.com cdn.ynuf.aliapp.org v3-dy-o.zjcdn.com v5-dy-ov-experiment.zjcdn.com api.doupay.com lf3-static.bytednsdoc.com lf3-infras.bytetos.com v.douyinvod.com www.amemv.com wx.qq.com www.xiaohongshu.com www.bilibili.com www.jd.com www.taobao.com www.meituan.com www.alipay.com".split()


def hosts(h):
    pieces = h.split(".")
    return (".".join(pieces[i:]) for i in range(len(pieces)))


def under(h, parents):
    return any(x in parents for x in hosts(h))


def valid(h):
    return len(h) <= 253 and HOST.fullmatch(h) and not h.split(".")[-1].isdigit()


def rows(text):
    return [
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


def parse_ads(raw):
    suffix = set()
    networks = set()
    malformed = set()
    seen_section = False
    for line in rows(raw):
        if line == "[Rule]" and not seen_section:
            seen_section = True
            continue
        kind, h, action = line.lower().split(",")
        check(seen_section and action == "reject", "unsupported Johnshall format")
        if kind == "domain-suffix":
            check(valid(h), "invalid ad suffix " + h)
            suffix.add(h)
        else:
            check(kind == "ip-cidr", "unexpected ad type")
            net = ip.ip_network(h, strict=False)
            check(
                net.version == 4 and net.is_global and net.prefixlen >= 22,
                "unsafe ad IP " + h,
            )
            (networks if str(net) == h else malformed).add(net)
    check(malformed <= networks, "ambiguous IP range")
    check(
        48000 <= len(suffix) <= 90000 and 60 <= len(networks) <= 300, "Johnshall size"
    )
    return suffix, set(ip.collapse_addresses(networks))


def parse_lite(raw):
    rules = rows(raw)
    total = re.search(r"(?im)^#total lines:\s*(\d+)", raw)
    check(total and len(rules) == int(total[1]), "incomplete AWAvenue")
    exact = set()
    for line in rules:
        k, h, *rest = line.split(",")
        check(
            k in ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "IP-CIDR", "IP-CIDR6"),
            "AWAvenue format",
        )
        if k == "DOMAIN":
            check(not rest and valid(h.lower()), "invalid ad host")
            exact.add(h.lower())
    check(450 <= len(exact) <= 1500, "AWAvenue size")
    return exact


def corroborated(exact, raw, *, include_index=False):
    # anti-AD is a veto, not a source of new hosts or wildcard scopes.
    total = re.search(r"(?m)^#TOTAL_LINES=(\d+)", raw)
    data = rows(raw)
    check(total and len(data) == int(total[1]), "incomplete anti-AD")
    allowed = set()
    for line in data:
        typ, h = line.split(",")
        check(typ == "DOMAIN-SUFFIX" and valid(h.lower()), "anti-AD format " + h)
        allowed.add(h.lower())
    check(80000 <= len(allowed) <= 170000, "anti-AD size")
    confirmed = {h for h in exact if under(h, allowed)}
    check(len(confirmed) >= 0.80 * len(exact), "unexpected ad source divergence")
    return (confirmed, allowed) if include_index else confirmed


def products(text):
    normal = set()
    deny = set()
    foreign = set()
    for line in text.splitlines():
        words = line.partition("#")[0].lower().split()
        if not words:
            continue
        item, *tags = words
        typ, sep, h = item.partition(":")
        if not sep:
            typ, h = "domain", item
        if typ not in ("domain", "full") or not valid(h):
            continue
        if "@!cn" in tags:
            foreign.add(("DOMAIN" if typ == "full" else "DOMAIN-SUFFIX", h))
        if set(tags) - {"@cn"}:
            deny.add(h)
        elif typ == "domain":
            normal.add(h)
    return normal - deny, foreign


def catalog(fly):
    """Follow v2fly include filters as data. Never execute upstream regexes."""
    from functools import lru_cache

    @lru_cache(None)
    def parse(name):
        check(name in fly and fly[name].strip(), "empty or missing file " + name)
        out = []
        for line in fly[name].splitlines():
            fields = line.partition("#")[0].lower().split()
            if not fields:
                continue
            token, *tags = fields
            kind, sep, h = token.partition(":")
            if not sep:
                kind, h = "domain", token
            if kind == "include" or (kind in ("domain", "full") and valid(h)):
                out.append((kind, h, frozenset(tags), name))
        return out

    stack = set()

    @lru_cache(None)
    def expand(name):
        check(name not in stack and len(stack) < 45, "bad include chain at " + name)
        stack.add(name)
        result = set()
        for row in parse(name):
            kind, h, tags, _ = row
            if kind != "include":
                result.add(row)
                continue
            for member in expand(h):
                attrs = member[2]
                if all(
                    ("@" + t[2:] not in attrs) if t.startswith("@-") else t in attrs
                    for t in tags
                ):
                    result.add(member)
        stack.remove(name)
        return frozenset(result)

    china = {
        (group, h)
        for kind, h, tags, group in expand("geolocation-cn")
        if kind == "domain" and not tags - {"@cn"}
    }
    # These catalogs provide vetoes only. They do not expand the project's P0 rules.
    overseas = set()
    for name in (
        "geolocation-!cn",
        "category-ai-!cn",
        "anthropic",
        "meta-ai",
        "apple-intelligence",
        "telegram",
        "openai",
        "category-cdn-cn",
        "category-cdn-!cn",
        "category-ai-cn",
    ):
        for kind, h, tags, _ in expand(name):
            if "@cn" not in tags or name != "geolocation-!cn":
                overseas.add(h)
    ads = {
        h
        for name in (
            "category-ads-all",
            "category-ads-and-telemetry",
            "category-httpdns-cn",
        )
        for _, h, _, _ in expand(name)
    }
    for name in fly:
        for kind, h, tags, _ in parse(name):
            if kind == "include":
                continue
            if "@!cn" in tags:
                overseas.add(h)
            if tags & {"@ads", "@telemetry"}:
                ads.add(h)
    return china, overseas, ads


def domestic(felix, fly, policy, review_ads=()):
    """Keep the reviewed primary set separate from two-source, revocable additions."""
    fast = set()
    for line in rows(felix):
        m = re.fullmatch(r"server=/([a-zA-Z0-9.-]+)/[^/\s]+", line)
        check(m, "felix format")
        fast.add(m[1].lower())
    check(85000 <= len(fast) <= 160000, "felix size")
    base = fast.intersection(policy["felix"])
    china, excluded, ad_names = catalog(fly)
    ad_names.update(review_ads)
    # An ad/foreign child disqualifies a new parent suffix, never an unrelated sibling.
    unsafe = excluded | ad_names | SHARED
    parents = {a for h in unsafe for a in hosts(h)}
    dual, extra, regional, apex = set(), set(), set(), set()
    for name in sorted(
        set(policy["primary"]) | set(policy["dual"]) | set(policy["apex"])
    ):
        check(fly.get(name, "").strip(), "missing product " + name)
        good, foreign = products(fly[name])
        regional.update(foreign)
        base.update(good.intersection(policy["primary"].get(name, [])))
        supported = {h for h in good & fast if (name, h) in china}
        dual.update(supported.intersection(policy["dual"].get(name, [])))
        apex.update(supported.intersection(policy["apex"].get(name, [])))
        for brand in policy["families"].get(name, []):
            for h in supported:
                if h.startswith(brand) and FAMILIES.fullmatch(h[len(brand) :]):
                    extra.add(h)
    approved = dual | extra
    eligible = {h for h in approved if h not in parents and not under(h, unsafe)}
    # Full host matches have no authority over their children.
    apex = {
        h
        for h in apex
        if not under(h, unsafe) and h not in eligible and not under(h, base)
    }
    blocked = {h for k, h in regional if k == "DOMAIN-SUFFIX"}
    direct = {h for h in (base | eligible) if not under(h, blocked)}
    check(
        all(valid(h) and h not in SHARED for h in direct | apex),
        "shared or invalid CN root",
    )
    check(3250 <= len(direct) <= 4550 and len(apex) <= 60, "CN scope changed")
    # AI domains that appear in public product files must never enter the DIRECT layer.
    for name in ("anthropic", "apple-intelligence", "meta-ai", "telegram", "openai"):
        for line in fly[name].splitlines():
            item = line.partition("#")[0].strip().split()
            if not item:
                continue
            h = item[0].lower().removeprefix("full:").removeprefix("domain:")
            if valid(h):
                check(
                    not under(h, direct) and h not in apex,
                    "service alias conflict " + h,
                )
    meta = dict(
        felix_domains=len(fast),
        primary=len(base & direct),
        dual=len((dual - base) & direct),
        new_family=len(direct - base - dual),
        business_apex=sorted(apex),
        vetoed=sorted(approved - eligible),
        active_families=len(policy["families"]),
    )
    return direct, sorted((k, h) for k, h in regional if under(h, direct)), meta


def service_lists(directory=POLICY / "services"):
    """Only maintainer-reviewed sources can select a priority outbound."""
    check(
        {p.stem for p in directory.glob("*.list")} == set(P0_GROUPS),
        "service registry drift",
    )
    result = {}
    seen = set()
    for key, _ in P0_ROUTES:
        items = rows((directory / f"{key}.list").read_text("utf-8"))
        check(items, "empty service " + key)
        for rule in items:
            kind, value, *args = rule.split(",")
            if kind in ("DOMAIN", "DOMAIN-SUFFIX"):
                check(
                    valid(value) and not args and value not in SHARED,
                    "invalid host " + rule,
                )
            elif kind == "DOMAIN-KEYWORD":
                check(
                    re.fullmatch("[a-z0-9-]{4,}", value) and not args, "invalid keyword"
                )
            elif kind in ("IP-CIDR", "IP-CIDR6"):
                net = ip.ip_network(value)
                check(
                    args == ["no-resolve"]
                    and net.is_global
                    and (net.version == 6) == (kind == "IP-CIDR6"),
                    "invalid service network",
                )
            else:
                check(
                    kind == "IP-ASN" and value.isdigit() and args == ["no-resolve"],
                    "invalid rule " + rule,
                )
            check(rule not in seen, "duplicate service rule " + rule)
            seen.add(rule)
        result[key] = items
    # The combined list uses a single outbound. Preserve its established stable order.
    order = ["siri2", "siri3-extra", "muse", "telegram", "claude"]
    order.extend(sorted(set(result) - set(order)))
    result["all"] = [rule for key in order for rule in result[key]]
    return result


def names(items, kind):
    return {s.split(",")[1] for s in items if s.startswith(kind + ",")}


def matches(host, rules):
    return host in rules or any("+." + h in rules for h in hosts(host))


def guard(p0, domains, ipcidrs):
    cn, overseas = set(domains["cn"]), set(domains["overseas"])
    standard, lite = set(domains["ads-standard"]), set(domains["ads-lite"])
    suffix = names(p0, "DOMAIN-SUFFIX")
    keywords = names(p0, "DOMAIN-KEYWORD")
    for h in suffix | names(p0, "DOMAIN"):
        check(not matches(h, cn), "service routed to CN " + h)
        check(h not in lite, "Lite blocks service " + h)
        # The exact Apple metrics endpoint is protected by the P0 rule.
        check(
            not matches("icloud.com" if h == "metrics.icloud.com" else h, standard),
            "blocked service " + h,
        )
    for rule in cn | standard | lite:
        h = rule.removeprefix("+.")
        check(not under(h, suffix), "service suffix conflict " + rule)
        if rule in cn:
            check(not any(k in h for k in keywords), "CN keyword overlap " + rule)
    for h in SHARED:
        check("+." + h not in cn, "shared suffix " + h)
    for h in CANARIES:
        check(
            matches(h, cn) and not matches(h, overseas), "missing domestic service " + h
        )
    for rule in SHARED | cn | overseas | set(CANARIES) | set(domains["local"]):
        h = rule.removeprefix("+.")
        check(
            not matches(h, standard) and h not in lite, "critical domain blocked " + h
        )
    check(
        matches("googleads.g.doubleclick.net", standard)
        and "googleads.g.doubleclick.net" in lite,
        "missing ad canary",
    )
    protected = [ip.ip_network(n) for n in names(p0, "IP-CIDR") | set(ipcidrs["local"])]
    for net in ipcidrs["ads-standard-ip"]:
        check(
            not any(ip.ip_network(net).overlaps(other) for other in protected),
            "protected network overlap",
        )
    return sorted(
        r
        for r in standard | lite
        if any(k in r for k in keywords) or r.removeprefix("+.") == "metrics.icloud.com"
    )


def select(raw, p0):
    policy = tomllib.loads((POLICY / "cn.toml").read_text("utf-8"))
    fixed = tomllib.loads((POLICY / "routes.toml").read_text("utf-8"))
    standard, nets = parse_ads(raw["johnshall"])
    lite = parse_lite(raw["awa"])
    protected = names(p0, "DOMAIN-SUFFIX")
    keywords = names(p0, "DOMAIN-KEYWORD")
    exact = names(p0, "DOMAIN")
    candidates = {
        h
        for h in lite
        if not under(h, protected)
        and h not in exact
        and not any(k in h for k in keywords)
    }
    confirmed, anti = corroborated(candidates, raw["anti"], include_index=True)
    direct, foreign, stats = domestic(
        raw["felix"], raw["v2fly"], policy, anti | standard | confirmed
    )
    cn = set(fixed["cn"]) | set(stats["business_apex"]) | {"+." + h for h in direct}
    overseas = set(fixed["overseas"])
    for kind, h in foreign:
        if "+." + h not in overseas:
            overseas.add(("+." if kind == "DOMAIN-SUFFIX" else "") + h)
    complement = {h for h in confirmed if not under(h, standard)}
    domains = {
        "local": sorted(set(fixed["local"])),
        "cn": sorted(cn),
        "overseas": sorted(overseas),
        "ads-lite": sorted(confirmed),
        "ads-standard": sorted({"+." + h for h in standard} | complement),
    }
    ipcidrs = {
        "local": sorted(str(ip.ip_network(n)) for n in fixed["local_ip"]),
        "ads-standard-ip": sorted(str(n) for n in nets),
    }
    stats.update(
        awa_exact=len(lite),
        anti_suffix=len(anti),
        standard_suffix=len(standard),
        standard_exact=len(complement),
        v2fly_files=len(raw["v2fly"]),
        priority_overrides=guard(p0, domains, ipcidrs),
    )
    return domains, ipcidrs, stats


def check_changes(root, domains, ipcidrs):
    """Compare actual members, including swaps with unchanged counts."""
    for key, cap in (
        ("ads-standard", 0.05),
        ("ads-lite", 0.10),
        ("cn", 0.05),
        ("overseas", 0.20),
    ):
        old = set((root / f"rules/domain/{key}.txt").read_text().splitlines())
        new = set(domains[key])
        print(f"{key} +{len(new-old)} -{len(old-new)}")
        check(len(old ^ new) <= max(3, len(old) * cap), "excessive churn " + key)
        for entry in new - old:
            check(
                not re.fullmatch(r"\+\.(co|org|net|gov|com|edu|ac)\.[a-z]{2}", entry),
                "broad suffix " + entry,
            )

    def addresses(entries):
        nets = [ip.ip_network(s) for s in entries]
        check(all(n.version == 4 and n.prefixlen >= 16 for n in nets), "broad ad IP")
        return {addr for n in nets for addr in n}

    old = addresses(
        (root / "rules/ipcidr/ads-standard-ip.txt").read_text().splitlines()
    )
    new = addresses(ipcidrs["ads-standard-ip"])
    check(
        len(new - old) <= 4 and len(old - new) <= 256,
        "large ad IP changes require review",
    )
