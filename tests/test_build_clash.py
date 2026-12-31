"""Regression and structural checks for generated Clash / mihomo rulesets, README links, and configs."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_clash as bc  # noqa: E402
import sources
import selection
from unittest.mock import patch


class IndependentBuildTests(unittest.TestCase):
    def test_rule_library_refresh_preserves_groups_and_replaces_snapshots(self):
        def render(revision):
            return yaml.safe_load(bc.render_config(
                profile="lite",
                standalone=False,
                p0={key: [f"DOMAIN,{key}-{revision}.example.org"] for key, _ in bc.P0_ROUTES},
                domains={key: ["example.org"] for key in ("local", "ads-lite", "overseas", "cn")},
                ipcidrs={"local": ["127.0.0.0/8"]},
            ))

        old, new = render(1), render(2)
        self.assertEqual(old["proxy-groups"], new["proxy-groups"])
        for key, group in bc.P0_ROUTES:
            base = f"p0-{key}"
            live = f"{base}-live"
            self.assertEqual(old["rule-providers"][live], new["rule-providers"][live])
            snapshot = bc.snapshot_key(base, [f"DOMAIN,{key}-2.example.org"])
            self.assertNotIn(snapshot, old["rule-providers"])
            self.assertIn(snapshot, new["rule-providers"])
            self.assertIn(f"RULE-SET,{snapshot},{group}", new["rules"])
            self.assertIn(f"rule-set:{snapshot},{live}", new["dns"]["nameserver-policy"])

    def test_manual_lists_are_the_only_source_of_service_rules(self):
        for key, items in selection.service_lists().items():
            self.assertEqual(
                items, (ROOT / "rules/p0" / (key + ".list")).read_text().splitlines()
            )

    def test_invalid_service_fallback_and_duplicate_priority(self):
        first = dict(name="A", priority=1, follow=["日常代理"])
        for other in [
            dict(name="B", priority=2, follow=["DIRECT"]),
            dict(name="B", priority=1, follow=["A"]),
            dict(name="A", priority=2, follow=["日常代理"]),
        ]:
            with self.assertRaises(ValueError):
                selection.service_groups({"a": first, "b": other})

    def test_upstream_failure_does_not_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp)
            with patch.object(bc, "load", side_effect=ValueError("offline")):
                with self.assertRaisesRegex(ValueError, "offline"):
                    bc.build(dst, dst, None, "test")
            self.assertEqual(list(dst.iterdir()), [])

    def test_locked_snapshot_refuses_tampering_without_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            key = "felix"
            rev = "a" * 40
            (Path(tmp) / f"{key}-{rev}").write_bytes(b"modified")
            with patch.dict(
                sources.SOURCES, {key: sources.SOURCES[key]}, clear=True
            ), patch.object(sources, "fetch", side_effect=AssertionError("network")):
                with self.assertRaisesRegex(ValueError, "snapshot mismatch"):
                    sources.load(tmp, {key: {"revision": rev}}, offline=True)

    def test_bad_coverage_is_rejected(self):
        with self.assertRaises(ValueError):
            selection.catalog({"geolocation-cn": "include:geolocation-cn"})
        with self.assertRaises(ValueError):
            selection.parse_lite("#Total lines: 2\nDOMAIN,a.example")
        with self.assertRaisesRegex(ValueError, "unsafe ad IP"):
            selection.parse_ads("[Rule]\nIP-CIDR,10.0.0.0/8,REJECT")
        with self.assertRaisesRegex(ValueError, "excessive churn"):
            selection.check_changes(ROOT, {"ads-standard": []}, {})

    def test_additions_and_withdrawals(self):
        files = {"geolocation-cn": "include:app", "app": "first.example"}

        def current():
            return selection.products(files["app"])[0]

        self.assertEqual(current(), {"first.example"})
        files["app"] = "next.example\nfirst.example @!cn\nads.example @ads"
        self.assertEqual(current(), {"next.example"})

    def test_no_service_parent_on_cn_or_ads(self):
        p0 = selection.service_lists()["all"]
        for target in ("cn", "ads-standard"):
            domains = {
                k: [] for k in ("cn", "local", "overseas", "ads-standard", "ads-lite")
            }
            domains[target].append("+.anthropic.com")
            with self.assertRaisesRegex(ValueError, "service"):
                selection.guard(p0, domains, {})

    def test_only_named_public_inputs_and_local_policies(self):
        m = json.loads((ROOT / "manifest.json").read_text())
        self.assertEqual(set(m["inputs"]), set(sources.SOURCES))
        self.assertEqual(m["policy"], bc.policy_hashes())
        for key, meta in m["inputs"].items():
            repo, _, path = sources.SOURCES[key]
            self.assertFalse(repo.startswith("byx020119/"))
            self.assertEqual((meta["repo"], meta["path"]), (repo, path))
            self.assertRegex(meta["revision"], r"^[a-f0-9]{40}$")
            self.assertRegex(meta["sha256"], r"^[a-f0-9]{64}$")

    def test_service_precedence_after_adding_another_group(self):
        groups, routes = selection.service_groups(
            {
                "app": dict(name="App", priority=20, follow=["日常代理"]),
                "extra": dict(name="Extra", priority=10, follow=["App"]),
            }
        )
        self.assertEqual(list(groups), ["app", "extra"])
        self.assertEqual(routes, (("extra", "Extra"), ("app", "App")))


@unittest.skipUnless(
    (ROOT / "manifest.json").is_file(),
    "generated artifacts not present yet",
)
class BuiltArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads((ROOT / "manifest.json").read_text("utf-8"))

    def test_manifest_hashes_and_mrs_artifacts(self) -> None:
        for rel, meta in self.manifest["outputs"].items():
            path = ROOT / rel
            self.assertTrue(path.is_file(), f"missing artifact: {rel}")
            raw = path.read_bytes()
            self.assertEqual(len(raw), meta["bytes"], rel)
            self.assertEqual(bc.digest(raw), meta["sha256"], rel)

        if self.manifest["compiler"]["mihomo"] != "skipped":
            for rel in (
                "rules/domain/local.mrs",
                "rules/domain/overseas.mrs",
                "rules/domain/cn.mrs",
                "rules/domain/ads-lite.mrs",
                "rules/domain/ads-standard.mrs",
                "rules/ipcidr/local.mrs",
                "rules/ipcidr/ads-standard-ip.mrs",
            ):
                path = ROOT / rel
                self.assertTrue(path.is_file() and path.stat().st_size > 0, rel)

    def test_readme_rule_links_match_published_profiles(self) -> None:
        readme = (ROOT / "README.md").read_text("utf-8")
        base = f"https://raw.githubusercontent.com/{bc.TARGET_REPO}/{bc.TARGET_BRANCH}"
        for profile in ("standard", "lite"):
            path = f"configs/{profile}.yaml"
            url = f"{base}/{path}"
            self.assertIn(path, self.manifest["outputs"])
            self.assertIn(f"]({url})", readme)
            self.assertIn(f"```text\n{url}\n```", readme)
            providers = yaml.safe_load((ROOT / path).read_text("utf-8"))["rule-providers"]
            urls = [v["url"] for v in providers.values() if v["type"] == "http"]
            self.assertTrue(urls)
            for remote in urls:
                self.assertTrue(remote.startswith(f"{base}/rules/"), remote)
                self.assertIn(remote.removeprefix(f"{base}/"), self.manifest["outputs"])

    def test_readme_count_refresh_preserves_links(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "README.md"
            text = (ROOT / "README.md").read_text("utf-8")
            dest.write_text(text, encoding="utf-8")
            counts = dict(self.manifest["counts"])
            old = counts["standard.total"]
            counts["standard.total"] += 1
            bc.update_readme_counts(dest, counts)
            marker = "<!--count:standard.total-->"
            self.assertEqual(
                dest.read_text("utf-8"),
                text.replace(f"{marker}{old:,}", f"{marker}{old + 1:,}"),
            )

    def test_service_and_domestic_canaries(self) -> None:
        cn_lines = set((ROOT / "rules/domain/cn.txt").read_text("utf-8").splitlines())
        overseas_lines = set(
            (ROOT / "rules/domain/overseas.txt").read_text("utf-8").splitlines()
        )
        ads_lite = set(
            (ROOT / "rules/domain/ads-lite.txt").read_text("utf-8").splitlines()
        )
        ads_std = set(
            (ROOT / "rules/domain/ads-standard.txt").read_text("utf-8").splitlines()
        )
        claude_lines = set(
            (ROOT / "rules/p0/claude.list").read_text("utf-8").splitlines()
        )

        # Domestic canaries & apex-only guard
        self.assertIn("+.douyin.com", cn_lines)
        self.assertIn("cdn.ynuf.aliapp.org", cn_lines)
        self.assertIn("v3-dy-o.zjcdn.com", cn_lines)
        self.assertIn("hupu.com", cn_lines)
        self.assertNotIn("+.hupu.com", cn_lines)

        # Overseas exceptions & ad controls
        self.assertIn("+.wetv.qq.com", overseas_lines)
        self.assertIn("+.tiktok.com", overseas_lines)
        self.assertIn("+.vibes.ai", overseas_lines)
        self.assertIn("googleads.g.doubleclick.net", ads_lite)
        self.assertTrue(
            "googleads.g.doubleclick.net" in ads_std or "+.doubleclick.net" in ads_std
        )

        # P0 Claude rules
        self.assertIn("DOMAIN-SUFFIX,claude.ai", claude_lines)
        self.assertIn("IP-ASN,399358,no-resolve", claude_lines)

        def service(key):
            return set((ROOT / f"rules/p0/{key}.list").read_text("utf-8").splitlines())

        self.assertEqual(
            {f.stem for f in (ROOT / "rules/p0").glob("*.list")},
            {"all", "claude", "muse", "siri2", "siri3-extra", "telegram"},
        )
        self.assertIn("DOMAIN,guzzoni.apple.com", service("siri2"))
        self.assertIn("DOMAIN,auth.meta.com", service("muse"))
        self.assertIn("DOMAIN-SUFFIX,push.apple.com", service("telegram"))
        self.assertIn("DOMAIN,api.anthropic.com", claude_lines)
        self.assertEqual(
            service("all"), set.union(*(service(k) for k, _ in bc.P0_ROUTES))
        )
        self.assertEqual(self.manifest["counts"]["p0.total"], len(service("all")))

    def test_apple_routes(self):
        cn = set((ROOT / "rules/domain/cn.txt").read_text().splitlines())
        overseas = set((ROOT / "rules/domain/overseas.txt").read_text().splitlines())
        for host in (
            "updates.cdn-apple.com", "updates-http.cdn-apple.com", "gdmf.apple.com", "appldnld.apple.com",
            "mesu.apple.com", "swcdn.apple.com", "updates.g.aaplimg.com", "is1-ssl.mzstatic.com",
            "p01.icloud.com.cn", "p01.icloud-content.com.cn",
        ):
            self.assertTrue(selection.matches(host, cn), host)
            self.assertFalse(selection.matches(host, overseas), host)
        for host in (
            "not-approved.hupu.com", "adx.hupu.com", "tad.suning.com",
            "appleid.cdn-apple.com", "unlisted.aaplimg.com", "unlisted.apple.com",
            "unlisted.icloud.com", "mask.icloud.com", "mask-h2.icloud.com",
            "mask-api.icloud.com", "metrics.icloud.com", "gateway.icloud.com",
            "gspe1-ssl.ls.apple.com", "chatgpt.com", "api.openai.com",
        ):
            self.assertFalse(selection.matches(host, cn), host)
        # Leave shared iCloud content endpoints to GEOIP and the final proxy.
        for rules in (cn, overseas):
            self.assertFalse(selection.matches("cvws.icloud-content.com", rules))

    def test_claude_telemetry_does_not_override_unrelated_ads(self):
        claude = selection.service_lists()["claude"]
        for word in ("sift", "sentry", "datadog"):
            self.assertNotIn("DOMAIN-KEYWORD," + word, claude)
        for domain in ("us5.datadoghq.com", "browser-intake-us5-datadoghq.com",
                       "sentry.io", "siftscience.com", "sift.com"):
            self.assertIn("DOMAIN-SUFFIX," + domain, claude)
        self.assertLessEqual(
            set(self.manifest["selection"]["priority_overrides"]), {"+.metrics.icloud.com"}
        )

    def test_siri_groups_partition_shared_and_extension_rules(self) -> None:
        def read(key):
            return (ROOT / f"rules/p0/{key}.list").read_text("utf-8").splitlines()

        base, extra = read("siri2"), read("siri3-extra")
        self.assertTrue(set(base).isdisjoint(extra))
        self.assertEqual(len(base), self.manifest["counts"]["p0.siri2"])
        self.assertEqual(len(extra), self.manifest["counts"]["p0.siri3.extra"])
        self.assertIn("DOMAIN,guzzoni.apple.com", base)
        self.assertIn("DOMAIN,seed.siri.apple.com", extra)
        # This host matches both a shared keyword and an extension exact rule.
        self.assertIn("DOMAIN-KEYWORD,apple-relay", base)
        self.assertIn("DOMAIN,apple-relay.akamaized.net", extra)
        self.assertNotIn("DOMAIN,apple-relay.akamaized.net", base)

    def test_readme_profile_totals(self) -> None:
        readme = (ROOT / "README.md").read_text("utf-8")
        table = readme.split("| 规则构成 |", 1)[1].split("\n\n", 1)[0]
        rows = [line.split("|")[2:4] for line in table.splitlines()[2:]]
        for column, profile in enumerate(("standard", "lite")):
            counts = self.manifest["counts"]
            values = []
            for row in rows:
                cell = row[column].strip(" *")
                key = cell.removeprefix("<!--count:").split("-->")[0]
                self.assertEqual(cell, f"<!--count:{key}-->{counts[key]:,}")
                values.append(counts[key])
            self.assertEqual(sum(values[:-1]), values[-1])
            self.assertEqual(values[-1], counts[f"{profile}.total"])

    def test_all_yaml_configs_parse_and_keep_priority_order(self) -> None:
        for name in (
            "lite.yaml",
            "standard.yaml",
            "standalone-lite.yaml",
            "standalone-standard.yaml",
        ):
            with self.subTest(config=name):
                raw_text = (ROOT / "configs" / name).read_text("utf-8")
                data = yaml.safe_load(raw_text)
                self.assertEqual(data["mode"], "rule")
                self.assertFalse(data["ipv6"])
                self.assertNotIn("proxy-providers", data)
                self.assertEqual(data["proxies"], [{
                    "name": "Tailscale",
                    "type": "tailscale",
                    "hostname": "clash-device",
                    "udp": True,
                    "accept-routes": True,
                    "ephemeral": False,
                }])
                self.assertNotIn("your-clash-subscription", raw_text)
                self.assertTrue(data["profile"]["store-selected"])

                # Verify the actual snapshot references before normalizing names for
                # the shared remote/standalone assertions below.
                providers = data["rule-providers"]
                aliases = {}
                for key, spec in providers.items():
                    if spec["type"] == "inline":
                        base = key.rsplit("-", 1)[0]
                        self.assertEqual(key, bc.snapshot_key(base, spec["payload"]))
                        aliases[key] = base
                self.assertEqual(len(set(aliases.values())), len(aliases))
                used = {r.split(",")[1] for r in data["rules"] if r.startswith("RULE-SET,")}
                self.assertEqual(used, set(providers))
                for key in data["dns"]["nameserver-policy"]:
                    if key.startswith("rule-set:"):
                        self.assertTrue(set(key[9:].split(",")) <= used)
                for key, base in aliases.items():
                    raw_text = raw_text.replace(key, base)
                data = yaml.safe_load(raw_text)

                # DNS checks
                dns = data["dns"]
                self.assertEqual(dns["enhanced-mode"], "fake-ip")
                self.assertTrue(dns["respect-rules"])
                domestic = [
                    f"https://{h}/dns-query#DIRECT"
                    for h in ("dns.alidns.com", "doh.pub")
                ]
                policy = dns["nameserver-policy"]
                self.assertEqual(dns["direct-nameserver"], domestic)
                self.assertEqual(dns["proxy-server-nameserver"], domestic)
                self.assertEqual(policy["rule-set:cn-direct"], domestic)
                self.assertNotIn("fallback", dns)

                def remote(group):
                    return [
                        f"https://{h}/dns-query#{group}"
                        for h in ("1.1.1.1", "dns.google")
                    ]

                self.assertEqual(dns["nameserver"], remote("日常代理"))
                self.assertEqual(policy["rule-set:overseas"], remote("日常代理"))
                self.assertNotIn("*.ls.apple.com", dns["fake-ip-filter"])
                self.assertIn("+.ts.net", dns["fake-ip-filter"])
                self.assertEqual(
                    dns["nameserver-policy"]["+.ts.net"],
                    ["tailscale://Tailscale"],
                )
                policy_keys = list(dns["nameserver-policy"].keys())
                self.assertLess(
                    policy_keys.index("+.ts.net"),
                    policy_keys.index("rule-set:local-domain"),
                )
                self.assertLess(
                    policy_keys.index("rule-set:overseas"),
                    policy_keys.index("rule-set:cn-direct"),
                )

                # The client binds node sources without changing the rule scheme.
                groups_by_name = {g["name"]: g for g in data["proxy-groups"]}
                self.assertEqual(sum(g["name"] == "GLOBAL" for g in data["proxy-groups"]), 1)
                self.assertFalse(any("GLOBAL" in r.split(",") for r in data["rules"]))
                options = {
                    "GLOBAL": [],
                    "日常代理": [],
                    "Claude专用": ["日常代理"],
                    "Muse专用": ["Claude专用", "日常代理"],
                    "Siri 2 解锁": ["日常代理", "Claude专用"],
                    "Siri 3 扩展解锁": ["Siri 2 解锁", "日常代理", "Claude专用"],
                    "Telegram 推送": ["日常代理", "Claude专用"],
                }
                self.assertNotIn("Siri与推送", groups_by_name)
                self.assertIn("广告拦截", groups_by_name)
                for group, choices in options.items():
                    spec = groups_by_name[group]
                    self.assertEqual(spec["empty-fallback"], "REJECT")
                    self.assertNotIn("use", spec)
                    self.assertTrue(spec["include-all"])
                    self.assertTrue(
                        {"direct", "dns", "pass", "compatible", "reject", "rejectdrop", "tailscale"}
                        <= set(spec["exclude-type"].split("|"))
                    )
                    self.assertEqual(spec["type"], "select")
                    self.assertEqual(spec.get("proxies", []), choices)

                self.assertEqual(
                    groups_by_name["WebRTC 防泄漏"],
                    {"name": "WebRTC 防泄漏", "type": "select",
                     "proxies": ["REJECT", "日常代理", "DIRECT"]},
                )
                tailnet = groups_by_name["Tailscale 组网"]
                self.assertEqual(tailnet["type"], "select")
                self.assertEqual(tailnet["filter"], "^Tailscale$")
                self.assertTrue(tailnet["include-all"])
                self.assertEqual(tailnet["default-selected"], "Tailscale")
                self.assertEqual(tailnet["proxies"], ["REJECT", "DIRECT"])
                self.assertEqual(groups_by_name["广告拦截"]["proxies"], ["REJECT", "DIRECT"])

                # Exact priority order
                rules = data["rules"]
                first = []
                routes = [
                    ("claude", "Claude专用"),
                    ("muse", "Muse专用"),
                    ("siri3-extra", "Siri 3 扩展解锁"),
                    ("siri2", "Siri 2 解锁"),
                    ("telegram", "Telegram 推送"),
                ]
                providers = data["rule-providers"]
                if name.startswith("standalone-"):
                    # Recount the actual inline payloads independently of the builder.
                    profile = name.removeprefix("standalone-").removesuffix(".yaml")
                    services = set()
                    total = sum(not rule.startswith("RULE-SET,") for rule in rules)
                    for key, provider in providers.items():
                        if key.startswith("p0-"):
                            services.update(provider["payload"])
                        else:
                            total += len(provider["payload"])
                    self.assertEqual(
                        total + len(services), self.manifest["counts"][f"{profile}.total"]
                    )
                for i, (svc, group) in enumerate(routes):
                    key = "p0-" + svc
                    items = (
                        (ROOT / f"rules/p0/{svc}.list").read_text("utf-8").splitlines()
                    )
                    self.assertEqual(
                        providers[key],
                        {
                            "type": "inline",
                            "behavior": "classical",
                            "payload": items,
                        },
                    )
                    keys = [key]
                    if not name.startswith("standalone-"):
                        keys.append(key + "-live")
                        live = providers[keys[-1]]
                        self.assertEqual(live["type"], "http")
                        self.assertTrue(live["url"].endswith(f"/rules/p0/{svc}.list"))
                    self.assertEqual(policy_keys[i], "rule-set:" + ",".join(keys))
                    self.assertEqual(policy[policy_keys[i]], remote(group))
                    for k in keys:
                        first.extend([f"RULE-SET,{k},{group}", f"RULE-SET,{k},REJECT"])
                self.assertEqual(rules[: len(first)], first)
                self.assertEqual(
                    rules[len(first) : len(first) + 2],
                    [
                        "DOMAIN-SUFFIX,ts.net,Tailscale 组网",
                        "IP-CIDR,100.64.0.0/10,Tailscale 组网,no-resolve",
                    ],
                )
                self.assertLess(
                    rules.index("RULE-SET,p0-claude,Claude专用"),
                    rules.index("RULE-SET,overseas,日常代理"),
                )
                ad_rule = (
                    "RULE-SET,ads-standard,广告拦截"
                    if "standard" in name
                    else "RULE-SET,ads-lite,广告拦截"
                )
                self.assertEqual(
                    rules[len(first) + 4 : rules.index(ad_rule)],
                    [
                        "DOMAIN-KEYWORD,stun,WebRTC 防泄漏",
                        "DOMAIN-KEYWORD,stun,REJECT",
                        "AND,((NETWORK,UDP),(DST-PORT,3478/5349/19302-19309)),WebRTC 防泄漏",
                        "AND,((NETWORK,UDP),(DST-PORT,3478/5349/19302-19309)),REJECT",
                    ],
                )
                self.assertLess(
                    rules.index("RULE-SET,p0-telegram,Telegram 推送"),
                    rules.index(ad_rule),
                )
                self.assertLess(
                    rules.index(ad_rule),
                    rules.index("RULE-SET,overseas,日常代理"),
                )
                self.assertLess(
                    rules.index("RULE-SET,overseas,日常代理"),
                    rules.index("RULE-SET,cn-direct,DIRECT"),
                )
                self.assertEqual(
                    rules[-3:], ["GEOIP,CN,DIRECT", "MATCH,日常代理", "MATCH,REJECT"]
                )


if __name__ == "__main__":
    unittest.main()
