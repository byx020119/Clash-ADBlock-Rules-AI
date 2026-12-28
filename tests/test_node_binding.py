"""Exercise actual mihomo selections across source changes without user subscriptions."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import tomllib
import unittest
from urllib.parse import quote

import yaml


ROOT = Path(__file__).resolve().parents[1]
MIHOMO = os.environ.get("MIHOMO")
if not MIHOMO and os.environ.get("GITHUB_ACTIONS") == "true":
    MIHOMO = str(Path(os.environ["RUNNER_TEMP"]) / "mihomo")


@unittest.skipUnless(MIHOMO, "set MIHOMO to the local mihomo binary for runtime checks")
class NodeBindingTests(unittest.TestCase):
    def test_selection_survives_node_and_profile_refresh(self):
        # Only exercise the selector layer here. No tunnel, public listener or downloads.
        source = yaml.safe_load((ROOT / "configs/standard.yaml").read_text())
        groups = [
            g["name"]
            for g in source["proxy-groups"]
            if g.get("include-all") and not g.get("filter")
        ]
        services = tomllib.loads((ROOT / "policy/services.toml").read_text())
        self.assertCountEqual(
            groups, ["GLOBAL", "日常代理"] + [item["name"] for item in services.values()]
        )
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            sock = base / "api.sock"
            config = {
                "external-controller-unix": str(sock),
                "profile": source["profile"],
                "proxies": source["proxies"],
                "proxy-groups": source["proxy-groups"],
                "rules": ["MATCH,日常代理"],
            }

            def api(path, data=None, method="PUT"):
                command = [
                    "curl",
                    "-q",
                    "-fsS",
                    "--noproxy",
                    "*",
                    "--max-time",
                    "5",
                    "--unix-socket",
                    str(sock),
                ]
                if data is not None:
                    command.extend(["-X", method, "-d", json.dumps(data)])
                raw = subprocess.check_output(command + ["http://localhost/" + path])
                return json.loads(raw or "{}")

            path = base / "config.yaml"
            path.write_text(json.dumps(config))
            proc = subprocess.Popen(
                [MIHOMO, "-d", tmp, "-f", str(path)], stdout=subprocess.DEVNULL
            )
            try:
                for _ in range(100):
                    if sock.exists() or proc.poll() is not None:
                        break
                    time.sleep(0.05)
                self.assertIsNone(proc.poll())
                initial = api("proxies")["proxies"]
                self.assertEqual(initial["GLOBAL"]["all"], ["REJECT"])
                self.assertEqual(initial["日常代理"]["all"], ["REJECT"])
                self.assertEqual(initial["WebRTC 防泄漏"]["now"], "REJECT")
                self.assertEqual(initial["Tailscale 组网"]["now"], "Tailscale")
                self.assertEqual(initial["Tailscale"]["type"].lower(), "tailscale")
                names = [f"Test-{i}" for i in range(len(groups))]
                nodes = [
                    dict(name=name, type="http", server="127.0.0.1", port=10000 + i)
                    for i, name in enumerate(names)
                ]
                nodes.append(dict(name="NotAnExit", type="direct"))
                local = dict(name="Local", type="http", server="127.0.0.1", port=11000)
                nodes.append(dict(local, name="套餐到期日期：2028-01-01"))
                config["proxies"].append(local)
                config["proxy-providers"] = {
                    "TestSource": {"type": "inline", "payload": nodes}
                }
                api("configs", {"payload": json.dumps(config)})
                self.assertCountEqual(api("proxies")["proxies"]["GLOBAL"]["all"], names + ["Local"])
                for group, node in zip(groups, names):
                    api("proxies/" + quote(group), {"name": node})

                api("proxies/" + quote("WebRTC 防泄漏"), {"name": "日常代理"})

                for mode in ("global", "rule"):
                    api("configs", {"mode": mode}, method="PATCH")
                    self.assertEqual(api("configs")["mode"], mode)
                    active = api("proxies")["proxies"]
                    for group, node in zip(groups, names):
                        self.assertEqual(active[group]["now"], node)

                # Only the node source changes. The public YAML has no provider name.
                nodes.reverse()
                nodes.append(dict(local, name="Added"))
                api("configs", {"payload": json.dumps(config)})
                proxies = api("proxies")["proxies"]
                for group, node in zip(groups, names):
                    self.assertEqual(proxies[group]["now"], node)
                    members = set(proxies[group]["all"])
                    self.assertTrue({"Added", "Local"} <= members)
                    self.assertFalse({"NotAnExit", "Tailscale", "DIRECT"} & members)
                self.assertCountEqual(proxies["GLOBAL"]["all"], names + ["Local", "Added"])
                self.assertNotEqual(proxies["GLOBAL"]["now"], proxies["日常代理"]["now"])
                self.assertEqual(proxies["WebRTC 防泄漏"]["now"], "日常代理")
                self.assertEqual(proxies["Tailscale 组网"]["now"], "Tailscale")
            finally:
                proc.terminate()
                proc.wait(timeout=5)
