# Clash-ADBlock-Rules-AI

面向 **Clash / mihomo** 内核（兼容 [`clash.md`](https://clash.md/)、Clash Verge Rev、FlClash、Mihomo Party 等）的 AI 增强分流与去广告配置。

**[五个专项可独立选节点](#五个专项怎么选节点)**，业务和 DNS 跟随同一策略组。Standard 和 Lite 均支持。

所有规则**单一来源每日自动同步**自 [Shadowrocket-ADBlock-Rules-AI](https://github.com/byx020119/Shadowrocket-ADBlock-Rules-AI)（`main` 分支 V2 正式版），经 SHA-256 校验后自动拆分为独立的 `rule-providers`，并调用官方 `mihomo` 编译为低内存占用的 **`.mrs` 二进制规则集**，兼顾 iOS Packet Tunnel 内存限制与桌面端全平台复用。

---

## 扫码导入（推荐远程 MRS 热更新版）

> [!IMPORTANT]
> **已在使用旧版的用户，请先备份个人订阅地址和本地修改，再更新整份 YAML 或重新扫码。** 单独刷新规则集无法更新 DNS、策略组和专项保护。导入后检查 `Airport` 地址与各组选项，重连并清空 DNS 和 Fake-IP 缓存。以下行为使用 mihomo v1.19.36 验证，客户端需保留原始规则和 DNS 设置。

首次使用建议选择 **Standard**。用 iPhone 相机扫码，或在 **Clash（`clash.md`）→ 配置 → 右上角 ＋ → 扫二维码** 中扫描下方二维码，弹窗确认添加即可（二维码内置 `clash://install-config?rules=original&url=...`）。

| **Standard 标准版（推荐）** | **Lite 轻量版** |
| :---: | :---: |
| <img src="configs/qr/standard.png" width="220" alt="Standard 扫码导入二维码"> | <img src="configs/qr/lite.png" width="220" alt="Lite 扫码导入二维码"> |
| [`configs/standard.yaml`](configs/standard.yaml) | [`configs/lite.yaml`](configs/lite.yaml) |
| 精确广告主机 + 广告后缀 + IPv4 拦截（`.mrs` 压缩加载） | 仅拦截经双源复核的精确广告主机，误拦风险最低 |

> **导入后请填写订阅地址**。配置不含机场节点，请到这份配置的 **代理集合（`proxy-providers` → `Airport`）** 中，将占位地址 `https://example.com/your-clash-subscription` 替换为你自己的机场 Clash 订阅链接并保存。机场订阅默认直连下载，请使用本地网络能直接访问的 HTTPS 地址。若订阅只能通过代理访问，需为 `Airport.proxy` 指定独立可用的引导节点，避免依赖该订阅自身。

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

### 独立内联版（Standalone）

如果所处网络不方便直接拉取 GitHub 规则集，或希望将全部规则打包在单文件中离线使用，可选用独立内联版。此版本内置全部规则集，首次使用仍需准备机场订阅、GeoIP 和 ASN 数据。


- **Standalone Standard**：[`configs/standalone-standard.yaml`](configs/standalone-standard.yaml)
- **Standalone Lite**：[`configs/standalone-lite.yaml`](configs/standalone-lite.yaml)

</details>

---

## 五个专项怎么选节点

导入后打开 **代理**，先设置 `日常代理`，再点开要调整的专项。每组都能直接选择机场节点，也能使用下表中的默认设置。切换节点后请重连并清理 DNS 和 Fake-IP 缓存。

| 策略组 | 默认跟随 | 可在连接日志中检查的域名 |
| --- | --- | --- |
| `Claude专用` | 日常代理 | `api.anthropic.com` |
| `Muse专用` | Claude专用 | `auth.meta.com` |
| `Siri 2 基础` | 日常代理 | `guzzoni.apple.com` |
| `Siri 3 扩展` | Siri 2 基础 | `seed.siri.apple.com` |
| `Telegram 推送` | 日常代理 | `courier.push.apple.com` |

- **Siri 共用一个出口**。为 `Siri 2 基础` 选择节点，保留 `Siri 3 扩展` 的默认跟随即可。要让三代新增请求单独走另一个节点，只需调整扩展组。两代共用的服务仍走基础组，域名规则无法区分使用同一地址的设备代际。
- **Telegram 推送**。此组匹配 Apple 推送服务（APNs）。其他 App 的苹果推送也可能受影响，Telegram 聊天和媒体流量仍按常规规则分流。
- **从旧版升级**。更新整份 YAML 后，原 `Siri与推送` 的选择不会自动分配到三个新组。要复用旧出口，可让基础组与推送组选择原节点或 `Claude专用`，扩展组保持跟随基础组。

## 规则集清单（支持单独引用）

已有自用 Clash / mihomo 配置的用户，可直接点开下表任意文件复制 **Raw** 直链，通过 `rule-providers` 按需订阅（均每日随 [同步工作流](.github/workflows/sync-clash.yml) 自动更新）：

| 规则集 | 用途 | 规则数 | Behavior / Format | 产物路径 |
| :--- | :--- | ---: | :--- | :--- |
| **Claude / Claude Code** | Anthropic、登录认证、KYC、API 与开发工具 | <!--count:p0.claude-->60 | `classical` / `text` | [`rules/p0/claude.list`](rules/p0/claude.list) |
| **Meta Muse** | Muse、Meta AI、账号与相关后端 | <!--count:p0.muse-->33 | `classical` / `text` | [`rules/p0/muse.list`](rules/p0/muse.list) |
| **Siri 2 基础** | 两代共用的 Siri、Apple Intelligence 与 PCC 接入点 | <!--count:p0.siri2-->21 | `classical` / `text` | [`rules/p0/siri2.list`](rules/p0/siri2.list) |
| **Siri 3 扩展** | 三代新增规则，手动引用时请排在基础组之前 | <!--count:p0.siri3.extra-->11 | `classical` / `text` | [`rules/p0/siri3-extra.list`](rules/p0/siri3-extra.list) |
| **Siri 3 完整版（兼容原链接）** | 两代共用一个策略时可单独引用，包含基础和扩展 | <!--count:p0.siri3-->32 | `classical` / `text` | [`rules/p0/siri3.list`](rules/p0/siri3.list) |
| **Telegram 推送** | Apple APNs 域名与网段 | <!--count:p0.telegram-->10 | `classical` / `text` | [`rules/p0/telegram.list`](rules/p0/telegram.list) |
| **专项去重合集（P0）** | 五项合并去重，适用于只需一个出口的配置 | <!--count:p0.total-->135 | `classical` / `text` | [`rules/p0/all.list`](rules/p0/all.list) |
| **国内业务直连** | `felixonmars` + `v2fly` 双源核验、精准根域与苹果基础直连 | <!--count:cn.total-->3,763 | `domain` / `mrs` | [`rules/domain/cn.mrs`](rules/domain/cn.mrs) · [`cn.txt`](rules/domain/cn.txt) |
| **海外例外** | `wetv.qq.com`、`tiktok.com`、`vibes.ai`、`google.cn` 等 | <!--count:overseas.total-->42 | `domain` / `mrs` | [`rules/domain/overseas.mrs`](rules/domain/overseas.mrs) · [`overseas.txt`](rules/domain/overseas.txt) |
| **广告拦截（Lite）** | 仅拦截经 AWAvenue + anti-AD 交叉复核的精确广告主机 | <!--count:ads.lite-->644 | `domain` / `mrs` | [`rules/domain/ads-lite.mrs`](rules/domain/ads-lite.mrs) · [`ads-lite.txt`](rules/domain/ads-lite.txt) |
| **广告拦截（Standard）** | 精确主机 + 广告后缀（<!--count:ads.standard.domain-->61,238）+ IPv4 拦截（<!--count:ads.standard.ip-->108） | <!--count:ads.standard.total-->61,346 | `domain` + `ipcidr` / `mrs` | [`ads-standard.mrs`](rules/domain/ads-standard.mrs) · [`ads-standard-ip.mrs`](rules/ipcidr/ads-standard-ip.mrs) |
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
   - **Tailscale 方式一：Auth Key 密钥登录（推荐，全版本通用）**
     配置中的 `Tailscale` 节点默认直连；若所在网络直连控制服务器或 DERP 中继受阻，可在源码中取消 **`# dialer-proxy: 日常代理`** 注释借主力代理握手。前往 Tailscale 网页后台 **Settings → Keys** 生成一条 Auth Key（`tskey-auth-...`，建议不勾选 Ephemeral 临时设备），回到 Clash 打开当前配置的 **ⓘ → 节点 → `Tailscale`** 填入 **「登录密钥」**（或在底部的 **「编辑源码」** 中取消 `auth-key` 行注释填入）。保存并重连 Clash 后，主动访问一次 Tailnet 里的 `100.x` 内网地址唤醒注册（首次约 10–15 秒，超时刷新重试即可）。
   - **Tailscale 方式二：网页免密钥登录（`clash.md >= 1.0.22`）**
     配置已内置 **`Tailnet`** 策略组。连上 Clash 后进入 **代理** 页面展开 `Tailnet`，给 `Tailscale` 测一次延迟并停留等待约 10–30 秒，节点旁（或节点详情页 **ⓘ**）出现 **「登录」** 按钮后点击跳浏览器授权即可。1.0.21 及更早版本可将 `log-level` 改为 `info`，访问一次 `100.x` 地址后在日志中找到 `https://login.tailscale.com/a/...` 链接并在浏览器打开授权。
   - **使用提示**：未配置 `exit-node` 时，`Tailscale` 节点公网测速显示失败或超时属正常现象，直接访问 `100.x` 或 `*.ts.net` 内网设备即可；若仅偶尔访问内网，可取消 `idle-session-timeout: 300` 注释以在闲置 5 分钟后自动休眠省电（`clash.md >= 1.0.23`）。
4. **选定策略组出口并开启防泄漏设置**
   - 进入 **代理** 页面，按[五个专项怎么选节点](#五个专项怎么选节点)为各组选择出口。
   - 回到 **首页** 确认模式为「规则」并开启连接（iOS / macOS 上 `clash.md` 通过 Apple Packet Tunnel 原生接管全机流量，无需另行配置 `tun:`）。
   - 建议在 **更多 → 客户端设置** 中开启 **「不让网页查到真实 IP」**（拦截 STUN 防止 WebRTC 泄漏真实公网 IP；网页音视频通话异常时可临时关闭），若使用不支持 UDP 的节点可将 **「UDP 兜底」** 设为 **「拒绝 QUIC」**。
   - 首次切换配置后，到 **更多 → DNS → DNS 查询** 依次点击「清空 DNS 缓存」与「清空 Fake-IP 缓存」。连接后查看日志，确认 `api.anthropic.com` 命中 `Claude专用`、`auth.meta.com` 命中 `Muse专用`，并检查两组实际选中的节点。

---

## 分流顺序与 DNS 设计

```text
五个专项 → Tailnet → 本地与私网 → 广告 → 海外例外 → 国内白名单 → GEOIP,CN → 日常代理
```

- **专项优先**。每组使用自己的策略访问 Cloudflare 和 Google DoH。构建时从三代完整列表中减去二代基础规则，自动生成扩展列表。业务和 DNS 都先匹配扩展再匹配基础，例如 `apple-relay.akamaized.net` 优先命中扩展组，避免基础组的 `apple-relay` 关键词抢先匹配。
- **常规分流**。国内白名单直连并使用阿里和腾讯 DoH。海外例外和未分类域名使用日常代理查询 Cloudflare 和 Google DoH，未分类目标命中 GEOIP CN 时业务直连。局域网域名和 Tailscale 分别保留系统解析与 MagicDNS。
- **失效保护**。没有可用订阅缓存且节点组为空时，日常代理和专项拒绝连接。若所选节点不支持 UDP，专项拒绝该数据包，防止继续匹配国内直连或其他出口。支持 TCP 回退的应用可以重新发起 TCP 连接。订阅中的直连类型已过滤。
- **选组与缓存**。需要固定出口时请手动选定稳定节点，切换后重连并清理缓存。策略组相同无法保证轮换节点的公网 IP 固定。Fake-IP 下部分域名由代理远端解析，应用自带的加密 DNS 和未识别的裸 IP 也可能绕过域名策略。
- **解析引导**。代理节点域名和直连请求使用国内 DoH。引导解析使用阿里、腾讯 DNS。内核提示 classical 规则集在 DNS 中仅匹配域名属于预期行为，IP、ASN 仍参与业务分流。

## 更新方式

[同步任务](.github/workflows/sync-clash.yml)计划每天北京时间 10:47 从 Shadowrocket 正式版构建。GitHub 可能延迟执行，实际来源提交见 [manifest.json](manifest.json)。

- **远程版**内置发布时的完整专项快照，远程列表按 24 小时间隔检查新增规则。即使首次下载失败或返回空文件，内置专项仍生效。国内直连、广告等 MRS 随远程规则集更新，首次使用需要成功加载规则集。
- **上游删除或调整已内置的专项时，请刷新整份 YAML**，仅更新远程列表会保留旧快照。独立内联版的所有规则都随整份 YAML 刷新。

---

## 本地构建与校验

```bash
python3 -B scripts/build_clash.py --mihomo /path/to/mihomo --mihomo-version v1.19.36
python3 -B -m unittest discover -s tests -v
```

完整构建校验与上游版本信息见 [manifest.json](manifest.json)，规则来源与第三方许可声明见 [NOTICE](NOTICE) 与 [LICENSE](LICENSE)。
