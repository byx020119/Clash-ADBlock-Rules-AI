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
        sum(bits[i + j] << (7 - j) for j in range(8))
        for i in range(0, total_cw * 8, 8)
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

    def test_round_trip_clash_install_payloads(self) -> None:
        base = f"https://raw.githubusercontent.com/{bc.TARGET_REPO}/{bc.TARGET_BRANCH}/configs"
        for name in ("standard", "lite"):
            payload = bc.clash_install_url(f"{base}/{name}.yaml")
            version, matrix = qr.encode_qr(payload)
            self.assertEqual(_decode_qr_byte_mode(version, matrix), payload)
            png = qr.render_png(matrix, scale=6, border=4)
            w, h = _verify_png(png)
            self.assertEqual(w, (len(matrix) + 8) * 6)
            self.assertEqual(w, h)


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

    def test_synthetic_build_produces_valid_yaml_and_qr(self) -> None:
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
            self.assertEqual(built["counts"]["p0.siri3.extra"], 1)
            self.assertEqual(
                (out / "rules/p0/siri3-extra.list").read_text(), "DOMAIN,seed.siri.apple.com\n"
            )
            for name in (
                "lite.yaml",
                "standard.yaml",
                "standalone-lite.yaml",
                "standalone-standard.yaml",
            ):
                parsed = yaml.safe_load((out / "configs" / name).read_text("utf-8"))
                self.assertEqual(parsed["mode"], "rule")
                self.assertEqual(
                    parsed["proxy-providers"]["Airport"]["url"],
                    bc.PLACEHOLDER_SUBSCRIPTION_URL,
                )
                self.assertIn("+.ts.net", parsed["dns"]["fake-ip-filter"])
                self.assertEqual(
                    parsed["dns"]["nameserver-policy"]["+.ts.net"],
                    ["tailscale://Tailscale"],
                )
                self.assertEqual(parsed["rules"][-3:], ["GEOIP,CN,DIRECT", "MATCH,日常代理", "MATCH,REJECT"])
            for name in ("standard", "lite"):
                _verify_png((out / "configs" / "qr" / f"{name}.png").read_bytes())

            # A same-size change to the merged rules must fail the build.
            (src / "lists/claude.list").write_text("DOMAIN-SUFFIX,other.example\n")
            all_path = src / "lists/all.list"
            all_path.write_text(all_path.read_text().replace("claude.ai", "other.example"))
            with self.assertRaisesRegex(ValueError, "conf P0"):
                bc.build(out, source_dir=src, update_readme=False)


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
                self.assertTrue(
                    links[name]["payload"].startswith(
                        "clash://install-config?rules=original&url=https%3A%2F%2F"
                    )
                )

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
        self.assertEqual(service("all"), set.union(*(service(k) for k, _ in bc.P0_ROUTES)))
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
                self.assertEqual(
                    data["proxy-providers"]["Airport"]["url"],
                    bc.PLACEHOLDER_SUBSCRIPTION_URL,
                )

                # DNS checks
                dns = data["dns"]
                self.assertEqual(dns["enhanced-mode"], "fake-ip")
                self.assertTrue(dns["respect-rules"])
                domestic = [f"https://{h}/dns-query#DIRECT" for h in ("dns.alidns.com", "doh.pub")]
                policy = dns["nameserver-policy"]
                self.assertEqual(dns["direct-nameserver"], domestic)
                self.assertEqual(dns["proxy-server-nameserver"], domestic)
                self.assertEqual(policy["rule-set:cn-direct"], domestic)
                self.assertNotIn("fallback", dns)

                def remote(group):
                    return [f"https://{h}/dns-query#{group}" for h in ("1.1.1.1", "dns.google")]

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

                # Tailscale node & proxy groups
                proxies_by_name = {p["name"]: p for p in data["proxies"]}
                self.assertIn("Tailscale", proxies_by_name)
                self.assertNotIn("dialer-proxy", proxies_by_name["Tailscale"])
                self.assertIn("# dialer-proxy: 日常代理", raw_text)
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
                airport = data["proxy-providers"]["Airport"]
                self.assertEqual(airport["proxy"], "DIRECT")
                self.assertIn("direct", airport["exclude-type"].split("|"))
                for group, choices in options.items():
                    spec = groups_by_name[group]
                    self.assertEqual(spec["empty-fallback"], "REJECT")
                    self.assertEqual(spec["use"], ["Airport"])
                    self.assertEqual(spec["type"], "select")
                    self.assertEqual(spec.get("proxies", []), choices)

                tailnet = groups_by_name["Tailnet"]
                self.assertEqual(tailnet["type"], "select")
                self.assertEqual(tailnet["proxies"][0], "Tailscale")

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
                for i, (svc, group) in enumerate(routes):
                    key = "p0-" + svc
                    items = (ROOT / f"rules/p0/{svc}.list").read_text("utf-8").splitlines()
                    self.assertEqual(providers[key], {
                        "type": "inline", "behavior": "classical", "payload": items,
                    })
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
                self.assertEqual(rules[:len(first)], first)
                self.assertEqual(
                    rules[len(first):len(first)+2],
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
                self.assertEqual(rules[-3:], ["GEOIP,CN,DIRECT", "MATCH,日常代理", "MATCH,REJECT"])


if __name__ == "__main__":
    unittest.main()
