# Clash-ADBlock-Rules-AI

面向 **Clash / mihomo** 内核（兼容 [`clash.md`](https://clash.md/)、Clash Verge Rev、FlClash、Mihomo Party 等）的 AI 增强分流与去广告配置。

所有规则**单一来源每日自动同步**自 [Shadowrocket-ADBlock-Rules-AI](https://github.com/byx020119/Shadowrocket-ADBlock-Rules-AI)（`main` 分支 V2 正式版），经 SHA-256 校验后自动拆分为独立的 `rule-providers`，并调用官方 `mihomo` 编译为低内存占用的 **`.mrs` 二进制规则集**，兼顾 iOS Packet Tunnel 内存限制与桌面端全平台复用。

---

## 扫码导入（推荐远程 MRS 热更新版）

首次使用建议选择 **Standard**。用 iPhone 相机扫码，或在 **Clash（`clash.md`）→ 配置 → 右上角 ＋ → 扫二维码** 中扫描下方二维码，弹窗确认添加即可（二维码内置 `clash://install-config?rules=original&url=...`，会自动保持原始规则与防泄漏 DNS 不被覆盖）。

| **Standard 标准版（推荐）** | **Lite 轻量版** |
| :---: | :---: |
| <img src="configs/qr/standard.png" width="220" alt="Standard 扫码导入二维码"> | <img src="configs/qr/lite.png" width="220" alt="Lite 扫码导入二维码"> |
| [`configs/standard.yaml`](configs/standard.yaml) | [`configs/lite.yaml`](configs/lite.yaml) |
| 精确广告主机 + 广告后缀 + IPv4 拦截（`.mrs` 压缩加载） | 仅拦截经双源复核的精确广告主机，误拦风险最低 |

> **导入后唯一必填项**：配置不含任何节点，导入后请到这份配置的 **代理集合（`proxy-providers` → `Airport`）** 中，将占位地址 `https://example.com/your-clash-subscription` 替换为你自己的机场 Clash 订阅链接并保存。在 `clash.md` 中修改过链接后，App 会保留你的本地机场地址不被覆盖，同时底层所有 `.mrs` 与 `.list` 规则集仍会每天自动热更新。

<details>
<summary>同一台手机复制订阅链接，或下载离线独立内联版（Standalone）</summary>

### 远程 MRS 版原始直链（可在「添加配置」中直接粘贴）

**Standard 标准版**
<!--raw:standard-url-->
```text
https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/configs/standard.yaml
```
<!--/raw:standard-url-->

**Lite 轻量版**
<!--raw:lite-url-->
```text
https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/configs/lite.yaml
```
<!--/raw:lite-url-->

### 一键导入协议链接（`clash://`）

**Standard 标准版**
<!--raw:standard-install-->
```text
clash://install-config?rules=original&url=https%3A%2F%2Fraw.githubusercontent.com%2Fbyx020119%2FClash-ADBlock-Rules-AI%2Fmain%2Fconfigs%2Fstandard.yaml
```
<!--/raw:standard-install-->

**Lite 轻量版**
<!--raw:lite-install-->
```text
clash://install-config?rules=original&url=https%3A%2F%2Fraw.githubusercontent.com%2Fbyx020119%2FClash-ADBlock-Rules-AI%2Fmain%2Fconfigs%2Flite.yaml
```
<!--/raw:lite-install-->

### 离线 / 零外链备用：独立内联版（Standalone）

如果所处网络不方便直接拉取 GitHub 规则集，或希望将全部规则打包在单文件中离线使用，可选用独立内联版（所有规则均以 `type: inline` 内置，不依赖外部 `rule-providers`）：

- **Standalone Standard**：[`configs/standalone-standard.yaml`](configs/standalone-standard.yaml)
- **Standalone Lite**：[`configs/standalone-lite.yaml`](configs/standalone-lite.yaml)

</details>

---

## 规则集清单（支持单独引用）

已有自用 Clash / mihomo 配置的用户，可直接点开下表任意文件复制 **Raw** 直链，通过 `rule-providers` 按需订阅（均每日随 [同步工作流](.github/workflows/sync-clash.yml) 自动更新）：

| 规则集 | 用途 | 规则数 | Behavior / Format | 产物路径 |
| :--- | :--- | ---: | :--- | :--- |
| **Claude / Claude Code** | Anthropic、登录认证、KYC、API 与开发工具 | <!--count:p0.claude-->60 | `classical` / `text` | [`rules/p0/claude.list`](rules/p0/claude.list) |
| **Meta Muse** | Muse、Meta AI、账号与相关后端 | <!--count:p0.muse-->33 | `classical` / `text` | [`rules/p0/muse.list`](rules/p0/muse.list) |
| **三代 Siri（含二代）** | Apple Intelligence、PCC 与新版 Siri AI 接入点 | <!--count:p0.siri3-->32 | `classical` / `text` | [`rules/p0/siri3.list`](rules/p0/siri3.list) |
| **Telegram 推送** | Apple APNs 域名与网段 | <!--count:p0.telegram-->10 | `classical` / `text` | [`rules/p0/telegram.list`](rules/p0/telegram.list) |
| **专项去重合集（P0）** | 以上全部专项（另保留 [`siri2.list`](rules/p0/siri2.list) 共 <!--count:p0.siri2-->21 条） | <!--count:p0.total-->135 | `classical` / `text` | [`rules/p0/all.list`](rules/p0/all.list) |
| **国内业务直连** | `felixonmars` + `v2fly` 双源核验、精准根域与苹果基础直连 | <!--count:cn.total-->3,763 | `domain` / `mrs` | [`rules/domain/cn.mrs`](rules/domain/cn.mrs) · [`cn.txt`](rules/domain/cn.txt) |
| **海外例外** | `wetv.qq.com`、`tiktok.com`、`vibes.ai`、`google.cn` 等 | <!--count:overseas.total-->42 | `domain` / `mrs` | [`rules/domain/overseas.mrs`](rules/domain/overseas.mrs) · [`overseas.txt`](rules/domain/overseas.txt) |
| **广告拦截（Lite）** | 仅拦截经 AWAvenue + anti-AD 交叉复核的精确广告主机 | <!--count:ads.lite-->636 | `domain` / `mrs` | [`rules/domain/ads-lite.mrs`](rules/domain/ads-lite.mrs) · [`ads-lite.txt`](rules/domain/ads-lite.txt) |
| **广告拦截（Standard）** | 精确主机 + 广告后缀（<!--count:ads.standard.domain-->60,853）+ IPv4 拦截（<!--count:ads.standard.ip-->108） | <!--count:ads.standard.total-->60,961 | `domain` + `ipcidr` / `mrs` | [`ads-standard.mrs`](rules/domain/ads-standard.mrs) · [`ads-standard-ip.mrs`](rules/ipcidr/ads-standard-ip.mrs) |
| **本地与私网直连** | `localhost`、`.lan`/`.local` 与私网网段 | <!--count:local.total-->12 | `domain` + `ipcidr` / `mrs` | [`local.mrs`](rules/domain/local.mrs) · [`local.mrs (ip)`](rules/ipcidr/local.mrs) |

---

## 快速上手（以 `clash.md` 为例）

1. **扫码或粘贴链接导入配置**
   直接扫描上方 **Standard** 或 **Lite** 二维码导入配置；若已有机场订阅，也可导入后在配置页点「存成规则方案」套用到原有订阅。
2. **填入你的机场订阅链接**
   点开刚导入配置的详情页，进入 **代理集合（`Airport`）**，将占位地址 `https://example.com/your-clash-subscription` 替换为你自己的机场 Clash 订阅地址并保存（若机场限制客户端 UA，可在节点来源中将下载身份切换为 `FlClash` 或 `Clash Verge`）。
   > **安全提醒**：请勿将包含个人订阅 Token、静态家宽账号或密码的配置文件上传到公开仓库。
3. **（可选）叠加静态家宽落地与 Tailscale 登录**
   - **静态家宽链式代理**：如需给 Claude / Muse 使用静态住宅 IP，编辑源码取消 `proxies` 中 `美国纯净家宽` 与 `Claude专用` 中的对应注释并按实际参数填写即可。
   - **Tailscale 方式一：Auth Key 密钥登录（推荐，全版本通用、国内网络最稳）**
     配置中的 `Tailscale` 节点已默认开启 **`dialer-proxy: 日常代理`**，自动通过主力代理连接控制服务器与 DERP 中继（如果所在网络直连打洞通畅，可在源码中注释掉该行）。前往 Tailscale 网页后台 **Settings → Keys** 生成一条 Auth Key（`tskey-auth-...`，建议不勾选 Ephemeral 临时设备），回到 Clash 打开当前配置的 **ⓘ → 节点 → `Tailscale`** 填入 **「登录密钥」**（或在底部的 **「编辑源码」** 中取消 `auth-key` 行注释填入）。保存并重连 Clash 后，主动访问一次 Tailnet 里的 `100.x` 内网地址唤醒注册（首次约 10–15 秒，超时刷新重试即可）。
   - **Tailscale 方式二：网页免密钥登录（`clash.md >= 1.0.22`）**
     配置已内置 **`Tailnet`** 策略组。连上 Clash 后进入 **代理** 页面展开 `Tailnet`，给 `Tailscale` 测一次延迟并停留等待约 10–30 秒，节点旁（或节点详情页 **ⓘ**）出现 **「登录」** 按钮后点击跳浏览器授权即可。1.0.21 及更早版本可将 `log-level` 改为 `info`，访问一次 `100.x` 地址后在日志中找到 `https://login.tailscale.com/a/...` 链接并在浏览器打开授权。
   - **使用提示**：未配置 `exit-node` 时，`Tailscale` 节点公网测速显示失败或超时属正常现象，直接访问 `100.x` 或 `*.ts.net` 内网设备即可；若仅偶尔访问内网，可取消 `idle-session-timeout: 300` 注释以在闲置 5 分钟后自动休眠省电（`clash.md >= 1.0.23`）。
4. **选定策略组出口并开启防泄漏设置**
   - 进入 **代理** 页面：为 **`日常代理`** 选择低延迟主力节点，为 **`Claude专用`** 选择干净的美国 / 新加坡节点；`Muse专用` 和 `Siri与推送` 默认跟随 `Claude专用`，可随时独立切换。
   - 回到 **首页** 确认模式为「规则」并开启连接（iOS / macOS 上 `clash.md` 通过 Apple Packet Tunnel 原生接管全机流量，无需另行配置 `tun:`）。
   - 建议在 **更多 → 客户端设置** 中开启 **「不让网页查到真实 IP」**（拦截 STUN 防止 WebRTC 泄漏真实公网 IP；网页音视频通话异常时可临时关闭），若使用不支持 UDP 的节点可将 **「UDP 兜底」** 设为 **「拒绝 QUIC」**。
   - 首次切换配置后，到 **更多 → DNS → DNS 查询** 依次点击「清空 DNS 缓存」与「清空 Fake-IP 缓存」即可完成验收。

---

## 分流顺序与 DNS 设计

```text
Tailnet（Tailscale 内网）→ 本地与私网直连 → 专项代理（Claude / Muse / Siri 3 / Telegram）→ 广告拦截 → 海外例外 → 国内业务直连 → GEOIP,CN,DIRECT → MATCH,日常代理
```

- **精准复刻 V2 语义**：国内白名单转换为 mihomo `domain` 格式时严格区分精确根域（如 `hupu.com`）与后缀匹配（如 `+.douyin.com`），避免误放行广告子域；海外例外优先于国内白名单。
- **Fake-IP + 双层 DoH 防泄漏**：默认启用 `fake-ip` 与 `respect-rules: true`，国内直连走阿里 / 腾讯 DoH，海外例外与未命中域名走 Cloudflare / Google DoH；`fake-ip-filter` 不包含 `*.ls.apple.com` 以兼顾 Apple Intelligence 定位，同时将 `+.ts.net` 排除出 Fake-IP 并通过 `tailscale://Tailscale` 解析真实 `100.x` 地址，避免 iOS 客户端访问 Tailscale 内网 HTTPS 服务时触发假地址 TLS 报错。
- **单源自动同步**：日常只需维护上游 [Shadowrocket-ADBlock-Rules-AI](https://github.com/byx020119/Shadowrocket-ADBlock-Rules-AI)，本仓库会在每天上午 10:47（CST）自动拉取最新改动、编译 `.mrs`、校验二维码并通过回归测试后发布。

---

## 本地构建与校验

```bash
python3 -B scripts/build_clash.py --mihomo /path/to/mihomo --mihomo-version v1.19.36
python3 -B -m unittest discover -s tests -v
```

完整构建校验与上游版本信息见 [manifest.json](manifest.json)，规则来源与第三方许可声明见 [NOTICE](NOTICE) 与 [LICENSE](LICENSE)。
