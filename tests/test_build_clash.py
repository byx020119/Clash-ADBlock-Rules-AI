"""Regression and structural checks for generated Clash / mihomo rulesets, QR codes, and configs."""

from __future__ import annotations

import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_clash as bc  # noqa: E402
import qr_gen as qr  # noqa: E402
import sources
import selection
from unittest.mock import patch


def _eval_gf_poly(coeffs: list[int], x: int) -> int:
    acc = 0
    for c in coeffs:
        acc = qr.gf_mul(acc, x) ^ c
    return acc


def _decode_qr_byte_mode(version: int, matrix: list[list[bool]]) -> str:
    """Independent ISO/IEC 18004 verification: format, version, RS syndromes, and Byte payload."""
    size = len(matrix)
    if size != 17 + 4 * version:
        raise AssertionError("unexpected matrix size")

    # Verify dark module
    if not matrix[size - 8][8]:
        raise AssertionError("missing fixed dark module")

    # Read format bits from both copies and confirm they match
    fmt1 = 0
    for i in range(6):
        fmt1 |= int(matrix[i][8]) << i
    fmt1 |= int(matrix[7][8]) << 6
    fmt1 |= int(matrix[8][8]) << 7
    fmt1 |= int(matrix[8][7]) << 8
    for i in range(9, 15):
        fmt1 |= int(matrix[8][14 - i]) << i

    fmt2 = 0
    for i in range(8):
        fmt2 |= int(matrix[8][size - 1 - i]) << i
    for i in range(8, 15):
        fmt2 |= int(matrix[size - 15 + i][8]) << i

    if fmt1 != fmt2:
        raise AssertionError(f"format bit copies differ: {fmt1:#x} != {fmt2:#x}")

    unmasked_fmt = fmt1 ^ 0x5412
    ec_bits = (unmasked_fmt >> 13) & 0b11
    mask = (unmasked_fmt >> 10) & 0b111
    if ec_bits != qr._EC_M_FORMAT_BITS:
        raise AssertionError(f"expected EC M format bits, got {ec_bits:#b}")
    if fmt1 != qr.format_bits(ec_bits, mask):
        raise AssertionError("format BCH check failed")

    # Check both version info blocks for V >= 7
    if version >= 7:
        v1 = 0
        v2 = 0
        for i in range(18):
            a = size - 11 + (i % 3)
            b = i // 3
            v1 |= int(matrix[b][a]) << i
            v2 |= int(matrix[a][b]) << i
        expected_v = qr.version_bits(version)
        if v1 != expected_v or v2 != expected_v:
            raise AssertionError("version info blocks mismatch")

    _, is_func = qr._build_base_matrix(version)

    # Read unmasked bits in zigzag order
    bits: list[int] = []
    upward = True
    right = size - 1
    while right >= 1:
        if right == 6:
            right = 5
        ys = range(size - 1, -1, -1) if upward else range(size)
        for y in ys:
            for dx in (0, 1):
                x = right - dx
                if not is_func[y][x]:
                    val = matrix[y][x] ^ qr._mask_bit(mask, x, y)
                    bits.append(int(val))
        upward = not upward
        right -= 2

    total_cw = qr._total_codewords(version)
    codewords = [
        sum(bits[i + j] << (7 - j) for j in range(8)) for i in range(0, total_cw * 8, 8)
    ]

    # De-interleave blocks and verify Reed-Solomon syndromes == 0
    ec_len, num_blocks = qr._EC_M_SPECS[version]
    num_short = num_blocks - (total_cw % num_blocks)
    short_data = (total_cw // num_blocks) - ec_len
    data_blocks: list[list[int]] = [[] for _ in range(num_blocks)]
    ec_blocks: list[list[int]] = [[] for _ in range(num_blocks)]

    pos = 0
    max_data = short_data + (1 if num_short < num_blocks else 0)
    for i in range(max_data):
        for b in range(num_blocks):
            if i < short_data or b >= num_short:
                data_blocks[b].append(codewords[pos])
                pos += 1
    for _ in range(ec_len):
        for b in range(num_blocks):
            ec_blocks[b].append(codewords[pos])
            pos += 1

    for b in range(num_blocks):
        full_block = data_blocks[b] + ec_blocks[b]
        root = 1
        for _ in range(ec_len):
            if _eval_gf_poly(full_block, root) != 0:
                raise AssertionError(f"non-zero RS syndrome in block {b}")
            root = qr.gf_mul(root, 0x02)

    stream: list[int] = []
    for block in data_blocks:
        for byte in block:
            for shift in range(7, -1, -1):
                stream.append((byte >> shift) & 1)

    def take(n: int) -> int:
        nonlocal cursor
        val = 0
        for _ in range(n):
            val = (val << 1) | stream[cursor]
            cursor += 1
        return val

    cursor = 0
    mode = take(4)
    if mode != 0b0100:
        raise AssertionError(f"expected Byte mode 0b0100, got {mode:#b}")
    length = take(8 if version <= 9 else 16)
    decoded = bytes(take(8) for _ in range(length))
    return decoded.decode("utf-8")


def _verify_png(data: bytes) -> tuple[int, int]:
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise AssertionError("invalid PNG signature")
    offset = 8
    width = height = 0
    seen_end = False
    while offset < len(data):
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        tag = data[offset + 4 : offset + 8]
        payload = data[offset + 8 : offset + 8 + length]
        crc = struct.unpack(">I", data[offset + 8 + length : offset + 12 + length])[0]
        if (zlib.crc32(tag + payload) & 0xFFFFFFFF) != crc:
            raise AssertionError(f"corrupt PNG CRC in {tag!r}")
        if tag == b"IHDR":
            width, height = struct.unpack(">II", payload[:8])
        elif tag == b"IEND":
            seen_end = True
        offset += 12 + length
    if not seen_end or width <= 0 or width != height:
        raise AssertionError("incomplete or non-square PNG")
    return width, height


class QRCodeTests(unittest.TestCase):
    def test_known_iso_format_and_version_vectors(self) -> None:
        self.assertEqual(qr.format_bits(0b01, 0), 0x77C4)
        self.assertEqual(qr.format_bits(0b00, 0), 0x5412)
        self.assertEqual(qr.version_bits(7), 0x07C94)

    def test_round_trip_rule_source_urls(self) -> None:
        base = f"https://raw.githubusercontent.com/{bc.TARGET_REPO}/{bc.TARGET_BRANCH}/configs"
        for name in ("standard", "lite"):
            payload = f"{base}/{name}.yaml"
            version, matrix = qr.encode_qr(payload)
            self.assertEqual(_decode_qr_byte_mode(version, matrix), payload)
            png = qr.render_png(matrix, scale=6, border=4)
            w, h = _verify_png(png)
            self.assertEqual(w, (len(matrix) + 8) * 6)
            self.assertEqual(w, h)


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

        links_path = ROOT / "configs" / "qr" / "links.json"
        if links_path.is_file():
            links = json.loads(links_path.read_text("utf-8"))
            for name in ("standard", "lite"):
                png_bytes = (ROOT / "configs" / "qr" / f"{name}.png").read_bytes()
                _verify_png(png_bytes)
                self.assertEqual(bc.digest(png_bytes), links[name]["sha256"])
                url = f"https://raw.githubusercontent.com/{bc.TARGET_REPO}/{bc.TARGET_BRANCH}/configs/{name}.yaml"
                self.assertEqual(links[name]["url"], url)
                self.assertEqual(links[name]["payload"], url)
                version, matrix = qr.encode_qr(url)
                self.assertEqual(qr.render_png(matrix, scale=6, border=4), png_bytes)
                self.assertEqual(_decode_qr_byte_mode(version, matrix), url)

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
                self.assertNotIn("proxies", data)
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
                options = {
                    "日常代理": [],
                    "Claude专用": ["日常代理"],
                    "Muse专用": ["Claude专用", "日常代理"],
                    "Siri 2 基础": ["日常代理", "Claude专用"],
                    "Siri 3 扩展": ["Siri 2 基础", "日常代理", "Claude专用"],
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

                tailnet = groups_by_name["Tailnet"]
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
                    ("siri3-extra", "Siri 3 扩展"),
                    ("siri2", "Siri 2 基础"),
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
                        "DOMAIN-SUFFIX,ts.net,Tailnet",
                        "IP-CIDR,100.64.0.0/10,Tailnet,no-resolve",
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
