# Clash-ADBlock-Rules-AI

面向 **Clash / mihomo** 内核（兼容 `clash.md`、Clash Verge Rev、FlClash 等）的 AI 增强分流与去广告配置，规则**单一来源自动同步**自 [Shadowrocket-ADBlock-Rules-AI](https://github.com/byx020119/Shadowrocket-ADBlock-Rules-AI)（`main` 分支 V2 正式版），并自动编译为低内存占用的 **`.mrs` 二进制规则集**。

> [!NOTE]
> **当前为私人仓库阶段**：私有仓库的 `raw.githubusercontent.com` 链接无法被客户端直接免鉴权拉取。建议先下载本仓库生成的 **`configs/standalone-lite.yaml`**（或 `standalone-standard.yaml`）独立版文件，填入你的机场订阅链接后直接导入 `clash.md` 使用；日后将仓库转为公开后，即可直接改用超轻量的远程 MRS 版本（`configs/lite.yaml` / `configs/standard.yaml`）。

---

## 同步规则构成

所有规则均由 [每日同步工作流](.github/workflows/sync-clash.yml) 自动拉取上游最新 V2 产物、校对 SHA-256 并编译 `.mrs` 后生成（下方数量随构建自动更新）：

| 规则集 | 用途 | 规则数 | 产物路径 |
| :--- | :--- | ---: | :--- |
| **Claude / Claude Code** | Anthropic、登录认证、KYC、API 与开发工具 | <!--count:p0.claude-->60 | `rules/p0/claude.list` |
| **Meta Muse** | Muse、Meta AI、账号与相关后端 | <!--count:p0.muse-->33 | `rules/p0/muse.list` |
| **三代 Siri（含二代）** | Apple Intelligence、PCC 与新版 Siri AI 接入点 | <!--count:p0.siri3-->32 | `rules/p0/siri3.list` |
| **Telegram 推送** | Apple APNs 域名与网段 | <!--count:p0.telegram-->10 | `rules/p0/telegram.list` |
| **专项去重合集（P0）** | 以上全部专项（另单独保留 `siri2.list` 共 <!--count:p0.siri2-->21 条） | <!--count:p0.total-->135 | `rules/p0/all.list` |
| **国内业务直连** | `felixonmars` + `v2fly` 双源核验、精准根域与苹果基础直连 | <!--count:cn.total-->3,763 | `rules/domain/cn.mrs` |
| **海外例外** | `wetv.qq.com`、`tiktok.com`、`vibes.ai`、`google.cn` 等 | <!--count:overseas.total-->42 | `rules/domain/overseas.mrs` |
| **广告拦截（Lite）** | 仅拦截经 AWAvenue + anti-AD 交叉复核的精确广告主机 | <!--count:ads.lite-->636 | `rules/domain/ads-lite.mrs` |
| **广告拦截（Standard）** | 精确主机 + 广告后缀（<!--count:ads.standard.domain-->60,853）+ IPv4 拦截（<!--count:ads.standard.ip-->108） | <!--count:ads.standard.total-->60,961 | `rules/domain/ads-standard.mrs` + `rules/ipcidr/ads-standard-ip.mrs` |
| **本地与私网直连** | `localhost`、`.lan`/`.local` 与私网网段 | <!--count:local.total-->12 | `rules/domain/local.mrs` + `rules/ipcidr/local.mrs` |

---

## 快速上手（以 `clash.md` 为例）

### 1. 准备配置文件

- **私有仓库阶段（推荐现在用）**：下载 [`configs/standalone-lite.yaml`](configs/standalone-lite.yaml)（体积约 170 KB，规则全部内置为 `type: inline`，无任何外链依赖；如需完整广告拦截可选 [`configs/standalone-standard.yaml`](configs/standalone-standard.yaml)）。
- **日后仓库公开后**：改用 [`configs/standard.yaml`](configs/standard.yaml) 或 [`configs/lite.yaml`](configs/lite.yaml)，通过 `rule-providers` 每天自动同步 `.mrs` 二进制规则集，iPhone 内存占用更低。

### 2. 填入机场订阅并导入

1. 打开下载好的 YAML 文件，找到 `proxy-providers.Airport.url`，将占位符替换成你自己的机场 Clash 订阅链接。
2. 如需给 Claude / Muse 叠加静态家宽落地（链式代理），取消 `proxies` 中 `美国纯净家宽` 与 `Claude专用` 中的对应注释并填入参数即可。
3. 将改好的文件通过隔空投送 / iCloud Drive 传到 iPhone，在 **Clash（clash.md）→ 配置 → 右上角 ＋** 中导入。
4. 进入 **代理** 页面：
   - 为 **`日常代理`** 选择低延迟主力节点，为 **`Claude专用`** 选择干净的美国或新加坡节点；`Muse专用` 和 `Siri与推送` 默认跟随 `Claude专用`，可随时独立切换。
   - 点击节点列表中的 **`Tailscale`**，直接通过浏览器授权登录即可与代理分流共存（若仅偶尔访问内网，可在配置中取消 `idle-session-timeout: 300` 的注释）。
5. 回到 **首页** 确认模式为「规则」并开启连接；首次启用后到 **更多 → DNS → DNS 查询** 依次清空 DNS 缓存与 Fake-IP 缓存即可完成切换。

---

## 分流顺序与 DNS 设计

```text
Tailscale 内网 → 本地与私网直连 → 专项代理（Claude / Muse / Siri 3 / Telegram）→ 广告拦截 → 海外例外 → 国内业务直连 → GEOIP,CN,DIRECT → MATCH,日常代理
```

- **精准复刻 V2 语义**：国内白名单转换为 mihomo `domain` 格式时严格区分精确主机（如 `hupu.com`）与后缀匹配（如 `+.douyin.com`），不会把广告子域连带放行。
- **Fake-IP + 双层 DoH 防泄漏**：默认启用 `fake-ip` 与 `respect-rules: true`，国内直连走阿里 / 腾讯 DoH，海外例外与未命中域名走 Cloudflare / Google DoH；`fake-ip-filter` 不包含 `*.ls.apple.com` 与 `+.ts.net`，兼顾 Apple Intelligence 定位与 Tailscale MagicDNS。
- **单源维护**：平时只需维护 [Shadowrocket-ADBlock-Rules-AI](https://github.com/byx020119/Shadowrocket-ADBlock-Rules-AI)，本仓库会在每天上午自动拉取最新改动、编译 `.mrs` 并通过全部单测后发布。

---

## 本地构建与校验

```bash
python3 -B scripts/build_clash.py --mihomo /path/to/mihomo --mihomo-version v1.19.36
python3 -B -m unittest discover -s tests -v
```

完整构建校验信息见 [manifest.json](manifest.json)，上游规则来源与第三方许可声明见 [NOTICE](NOTICE) 与 [LICENSE](LICENSE)。
