"""Regression and structural checks for generated Clash / mihomo rulesets and configs."""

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


class ConverterUnitTests(unittest.TestCase):
    def test_domain_and_ip_conversion_preserves_apex_exact_match(self) -> None:
        domains, ips = bc.split_domain_and_ip(
            [
                "DOMAIN,hupu.com,DIRECT",
                "DOMAIN-SUFFIX,douyin.com,DIRECT",
                "IP-CIDR,192.168.0.0/16,DIRECT,no-resolve",
                "IP-CIDR6,fc00::/7,DIRECT,no-resolve",
            ],
            "DIRECT",
        )
        self.assertEqual(domains, ["+.douyin.com", "hupu.com"])
        self.assertEqual(ips, ["192.168.0.0/16", "fc00::/7"])

    def test_synthetic_build_produces_valid_yaml(self) -> None:
        sample_conf = "\n".join(
            [
                "[General]",
                "ipv6 = false",
                "[Rule]",
                "# local",
                "DOMAIN,localhost,DIRECT",
                "DOMAIN-SUFFIX,lan,DIRECT",
                "IP-CIDR,10.0.0.0/8,DIRECT,no-resolve",
                "# P0",
                "DOMAIN,guzzoni.apple.com,PROXY",
                "DOMAIN,seed.siri.apple.com,PROXY",
                "DOMAIN-SUFFIX,muse.ai,PROXY",
                "DOMAIN-SUFFIX,push.apple.com,PROXY",
                "DOMAIN-SUFFIX,claude.ai,PROXY",
                "# Advertising",
                "DOMAIN,googleads.g.doubleclick.net,REJECT",
                "# overseas",
                "DOMAIN-SUFFIX,wetv.qq.com,PROXY",
                "# cn/media",
                "DOMAIN,v3-dy-o.zjcdn.com,DIRECT",
                "# cn/hosts",
                "DOMAIN,cdn.ynuf.aliapp.org,DIRECT",
                "# cn/products",
                "DOMAIN,hupu.com,DIRECT",
                "DOMAIN-SUFFIX,douyin.com,DIRECT",
                "# cn/local",
                "DOMAIN,time.apple.com,DIRECT",
                "DOMAIN-SUFFIX,cn,DIRECT",
                "# fallback",
                "GEOIP,CN,DIRECT",
                "FINAL,PROXY",
                "",
            ]
        ).encode("utf-8")

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            out = Path(tmp) / "out"
            (src / "lists").mkdir(parents=True)
            (src / "standard.conf").write_bytes(sample_conf)
            (src / "lite.conf").write_bytes(sample_conf)
            (src / "NOTICE").write_text("Synthetic notice\n", encoding="utf-8")
            (src / "lists" / "siri2.list").write_text("DOMAIN,guzzoni.apple.com\n")
            (src / "lists" / "siri3.list").write_text(
                "DOMAIN,guzzoni.apple.com\nDOMAIN,seed.siri.apple.com\n"
            )
            (src / "lists" / "muse.list").write_text("DOMAIN-SUFFIX,muse.ai\n")
            (src / "lists" / "telegram.list").write_text("DOMAIN-SUFFIX,push.apple.com\n")
            (src / "lists" / "claude.list").write_text("DOMAIN-SUFFIX,claude.ai\n")
            (src / "lists" / "all.list").write_text(
                "\n".join(
                    [
                        "DOMAIN,guzzoni.apple.com",
                        "DOMAIN,seed.siri.apple.com",
                        "DOMAIN-SUFFIX,muse.ai",
                        "DOMAIN-SUFFIX,push.apple.com",
                        "DOMAIN-SUFFIX,claude.ai",
                    ]
                )
                + "\n"
            )
            manifest = {
                "outputs": {
                    "standard.conf": {"sha256": bc.digest(sample_conf)},
                    "lite.conf": {"sha256": bc.digest(sample_conf)},
                },
                "inputs": {},
            }
            (src / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

            built = bc.build(out, source_dir=src, update_readme=False)
            self.assertEqual(built["counts"]["p0.total"], 5)
            for name in (
                "lite.yaml",
                "standard.yaml",
                "standalone-lite.yaml",
                "standalone-standard.yaml",
            ):
                parsed = yaml.safe_load((out / "configs" / name).read_text("utf-8"))
                self.assertEqual(parsed["mode"], "rule")
                self.assertEqual(parsed["rules"][-2:], ["GEOIP,CN,DIRECT", "MATCH,日常代理"])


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

    def test_rulesets_preserve_v2_guarantees(self) -> None:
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
            "googleads.g.doubleclick.net" in ads_std
            or "+.doubleclick.net" in ads_std
        )

        # P0 Claude rules
        self.assertIn("DOMAIN-SUFFIX,claude.ai", claude_lines)
        self.assertIn("IP-ASN,399358,no-resolve", claude_lines)
        self.assertEqual(self.manifest["counts"]["p0.total"], 135)

    def test_all_yaml_configs_parse_and_keep_priority_order(self) -> None:
        for name in (
            "lite.yaml",
            "standard.yaml",
            "standalone-lite.yaml",
            "standalone-standard.yaml",
        ):
            with self.subTest(config=name):
                data = yaml.safe_load((ROOT / "configs" / name).read_text("utf-8"))
                self.assertEqual(data["mode"], "rule")
                self.assertFalse(data["ipv6"])

                # DNS checks
                dns = data["dns"]
                self.assertEqual(dns["enhanced-mode"], "fake-ip")
                self.assertTrue(dns["respect-rules"])
                self.assertIn("https://dns.alidns.com/dns-query", dns["direct-nameserver"])
                self.assertIn("https://1.1.1.1/dns-query", dns["nameserver"])
                self.assertNotIn("*.ls.apple.com", dns["fake-ip-filter"])
                self.assertNotIn("+.ts.net", dns["fake-ip-filter"])
                policy_keys = list(dns["nameserver-policy"].keys())
                self.assertLess(
                    policy_keys.index("rule-set:overseas"),
                    policy_keys.index("rule-set:cn-direct"),
                )

                # Tailscale node & proxy groups
                proxy_names = {p["name"] for p in data["proxies"]}
                self.assertIn("Tailscale", proxy_names)
                group_names = [g["name"] for g in data["proxy-groups"]]
                for expected in ("日常代理", "Claude专用", "Muse专用", "Siri与推送", "广告拦截"):
                    self.assertIn(expected, group_names)

                # Exact priority order
                rules = data["rules"]
                self.assertEqual(rules[:2], ["DOMAIN-SUFFIX,ts.net,Tailscale", "IP-CIDR,100.64.0.0/10,Tailscale,no-resolve"])
                self.assertLess(
                    rules.index("RULE-SET,p0-claude,Claude专用"),
                    rules.index("RULE-SET,overseas,日常代理"),
                )
                ad_rule = (
                    "RULE-SET,ads-standard,广告拦截"
                    if "standard" in name
                    else "RULE-SET,ads-lite,广告拦截"
                )
                self.assertLess(
                    rules.index("RULE-SET,p0-telegram,Siri与推送"),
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
                self.assertEqual(rules[-2:], ["GEOIP,CN,DIRECT", "MATCH,日常代理"])


if __name__ == "__main__":
    unittest.main()
