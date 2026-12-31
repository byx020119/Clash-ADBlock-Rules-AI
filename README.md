<p align="center">
  <img src="./assets/banner.png" width="100%" alt="Clash-ADBlock-Rules-AI 分流示例：Claude 经中转使用家宽出口，Muse 走美国节点，日常流量走香港节点" />
</p>

<div align="center">

# Clash-ADBlock-Rules-AI · Beta

**按应用选择出口，专项 DNS 跟随对应策略组**

[核心特色](#核心特色) · [规则链接](#规则链接) · [手机导入](#手机导入) · [电脑导入](#电脑导入) · [选择节点](#五个专项怎么选节点) · [Tailscale](#tailscale-登录与更新) · [更新](#更新方式) · [单独订阅规则](#规则集清单支持单独引用) · [分流与 DNS](#分流顺序与-dns-设计) · [架构与上游](#架构与上游) · [规则来源](SOURCES.md) · [致谢](#致谢)

</div>

面向 [Clash](https://clash.md/zh/guide/macos) 的 iPhone、iPad 与 Mac 客户端。Claude、Meta Muse、Siri 2、Siri 3 与 Telegram 推送均优先于广告过滤和国内直连，既可以按应用独立选节点，也可以统一跟随日常代理。

## 核心特色

- **按应用独立选出口，DNS 严格跟随**：Claude、Meta Muse、Siri 2 解锁、Siri 3 扩展解锁与 Telegram 推送均可单独指定节点（如日常走香港、Claude 走家宽、Muse 走美国），且对应 DoH 查询自动跟随各自策略组；懒得分开选时，只选好 `日常代理` 也能一键管全局。
- **防泄漏与越级保护**：国内白名单经 `felixonmars` 与 `v2fly` 双源核验，海外例外排在国内之前；内置默认拦截的 **`WebRTC 防泄漏`** 策略组（拦 `stun` 及常用 UDP 端口，需要语音或视频通话时可随时切换）；当节点为空或不支持 UDP 时，专项与 WebRTC 均直接拒绝，避免越级漏回直连。
- **低内存 `.mrs` + 双保险更新**：国内直连与广告大表均编译为 mihomo 专属 `.mrs` 二进制格式，对 iPhone 后台内存更友好；专项采用「内置快照 + 在线列表」双保险，节点来源与规则配置分离，机场订阅和规则各自独立更新。
- **原生内置 Tailscale 组网**：配置直接集成 `Tailscale` 节点与真实 IP 的 MagicDNS 解析，一套配置同时搞定日常代理、AI 专项与远程访问内网设备。
- **全局模式直接选节点**。在 `GLOBAL` 里选择已绑定的机场节点，切回规则模式后各策略组保留原来的选择。全局模式下，广告拦截、WebRTC 防泄漏和国内直连规则均不生效。

## 规则链接

> [!NOTE]
> **Beta 试用版** · 本页的配置和在线规则集都来自 `beta` 分支。建议新增一份配置，保留[正式版](<https://github.com/byx020119/Clash-ADBlock-Rules-AI/tree/main>)以便切回。Beta 随测试版本发布，正式版的每日构建不会覆盖这里的规则。

> [!IMPORTANT]
> 本项目不含机场节点。先将机场订阅添加到「节点库」，再从下方任选一版导入为 **原始配置**，最后到[代理集合](#代理集合怎么选)里只开启自己的机场订阅即可。

**[Standard 标准版](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/configs/standard.yaml) · 推荐**　按精确主机、域名后缀与 IPv4 地址拦截广告。

```text
https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/configs/standard.yaml
```

**[Lite 轻量版](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/configs/lite.yaml)**　仅拦截双源共同确认的精确广告主机。

```text
https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/configs/lite.yaml
```

## 手机导入

1. 在 [iPhone / iPad](https://clash.md/zh/guide/ios) 打开「配置 → 节点库」，添加机场订阅。
2. 长按上方版本名复制链接，回到「配置 → ＋ → 粘贴链接」，选择「原始配置」。
3. 点新配置右侧的 **ⓘ → 代理集合**，按[下表](#代理集合怎么选)开启机场订阅，返回列表选中这份配置。

## 电脑导入

1. 在 [Mac](https://clash.md/zh/guide/macos) 打开「配置 → 节点库 → 添加节点来源 → 链接」，粘贴机场订阅并点击「添加」。
2. 从同一入口粘贴上方规则链接，点击 **导入原始配置**。
3. 回到「配置」点开新配置，进入 **代理集合** 按[下表](#代理集合怎么选)开启机场订阅；返回详情点击「检查配置」并选择「使用此配置」（若提示缺少 GeoIP，先到「更多 → Geo 资源」同步）。

## 代理集合怎么选

手机和电脑都按下表设置。**关闭本项目的 GitHub 节点来源不影响使用[内置 Tailscale](#tailscale-登录与更新)。**

| 来源 | 开关 |
| --- | --- |
| 自己的机场订阅 | **开启** |
| 本项目的 GitHub 链接（通常显示为 `raw.githubusercontent.com`，含 1 个节点） | **关闭**（避免重复加载 `Tailscale` 影响内网域名解析） |

接着到「代理 → 日常代理」选好机场节点，回首页用 **规则** 模式连接即可。如果「日常代理」里只看到 `REJECT`，检查机场订阅是否已开启并下载成功。

## 两个版本的规则条目明细

| 规则构成 | Standard 标准版 | Lite 轻量版 |
| :--- | ---: | ---: |
| 专项优先代理 | <!--count:p0.total-->133 | <!--count:p0.total-->133 |
| 国内业务直连 | <!--count:cn.total-->3,784 | <!--count:cn.total-->3,784 |
| 广告拦截 | <!--count:ads.standard.total-->62,552 | <!--count:ads.lite-->661 |
| 海外例外 | <!--count:overseas.total-->42 | <!--count:overseas.total-->42 |
| 本地与私网直连 | <!--count:local.total-->12 | <!--count:local.total-->12 |
| Tailscale 组网 | <!--count:tailnet.total-->2 | <!--count:tailnet.total-->2 |
| WebRTC 防泄漏 | <!--count:webrtc.total-->4 | <!--count:webrtc.total-->4 |
| GEOIP 与兜底 | <!--count:fallback.total-->3 | <!--count:fallback.total-->3 |
| **总计** | **<!--count:standard.total-->66,532** | **<!--count:lite.total-->4,641** |

条目数来自本次[构建清单](manifest.json)，五个专项已合并去重。

<details>
<summary><strong>独立内联版</strong> · 下载包含全部规则的单个 YAML 文件</summary>

如果网络不方便直接拉取 GitHub 规则集，或希望单文件离线使用，可选用独立内联版（导入后仍需绑定机场订阅并同步 GeoIP / ASN 数据）：

- **Standalone Standard**：[`configs/standalone-standard.yaml`](configs/standalone-standard.yaml)
- **Standalone Lite**：[`configs/standalone-lite.yaml`](configs/standalone-lite.yaml)

</details>

---

## 五个专项怎么选节点

如果只需要一个统一出口，选好 `日常代理` 即可；想按应用分流，在「代理」页里分别指定节点即可（例如 `日常代理` 选香港、`Claude专用` 选家宽、`Muse专用` 选美国）。

| 策略组 | 默认跟随 | 可在连接日志中检查的域名 |
| --- | --- | --- |
| `Claude专用` | 日常代理 | `api.anthropic.com` |
| `Muse专用` | Claude专用 | `auth.meta.com` |
| `Siri 2 解锁` | 日常代理 | `guzzoni.apple.com` |
| `Siri 3 扩展解锁` | Siri 2 解锁 | `seed.siri.apple.com` |
| `Telegram 推送` | 日常代理 | `courier.push.apple.com` |

**WebRTC 防泄漏** 默认选 `REJECT`，拦截域名含 `stun` 的请求和发往 UDP 端口 `3478`、`5349`、`19302–19309` 的流量。语音、视频通话或 P2P 连接受影响时，可切到 `日常代理` 并选用支持 UDP 的节点。`DIRECT` 允许直连，可能暴露公网 IP。这组规则只覆盖常见请求，无法关闭浏览器的 WebRTC。

**Siri** 两代共用的入口由 `Siri 2 解锁` 处理。`Siri 3 扩展解锁` 只覆盖新增入口，默认跟随前者。两代共用一个出口时，只需给 `Siri 2 解锁` 选节点。实际可用性还取决于账号、地区和节点。

**[Telegram 推送](SOURCES.md#telegram-推送)** 仅匹配 [Apple APNs 推送域名与网段](https://support.apple.com/en-us/102266)（会一并作用于其他走 APNs 的应用），Telegram 聊天与媒体仍走常规分流。

切完节点后可在连接日志里对照上表确认实际出口；若仍沿用旧解析，到「更多 → DNS → DNS 查询」清空 DNS 和 Fake-IP 缓存后重连即可。

<details>
<summary><strong>静态家宽链式代理</strong> · 让 Claude 或 Muse 使用住宅 IP</summary>

1. 在节点库准备好前置节点和家宽落地节点，新建一条链式代理并起一个独立名称（前置选具体节点，避免指向策略组造成循环）。
2. 将这条链式代理加入当前配置的节点来源，再到 `Claude专用` 或 `Muse专用` 选中它。
3. 两组共用同一家宽时，让 `Muse专用` 保持默认跟随 `Claude专用` 即可。

</details>

## Tailscale 登录与更新

**不访问内网可跳过。** 配置已内置 `Tailscale` 节点，日常代理和五个专项均已排除它。

1. **登录**　在「代理 → Tailscale 组网」确认只有一个 `Tailscale` 并选中它。测一次延迟，等待「登录」按钮出现后按 [Clash 指南](https://clash.md/zh/guide/config/outbound/tailscale)完成浏览器授权（若看到两个同名节点，回到[代理集合](#代理集合怎么选)关掉本项目的 GitHub 来源）。
2. **验证**　先用内网设备的 `100.x` 地址访问服务，再测完整的 `*.ts.net` 域名。未配置出口节点时，公网测速超时属正常现象，以实际内网连通为准。
3. **更新**　普通规则刷新无需重新登录。节点名 `Tailscale` 供 MagicDNS 引用，保持原名即可；若在本地改过设备名或填过密钥，更新整份 YAML 前先留意[更新方式](#更新方式)。

<details>
<summary>没有登录按钮，或需要使用 Auth Key</summary>

客户端没有网页登录按钮时，可将日志级别临时设为 `info`，访问一次内网设备后在本机日志里找到登录链接并用浏览器打开。也可以直接在本机 `Tailscale` 节点的「登录密钥」里填入一条非临时（关闭 Ephemeral）的 Auth Key，确认上线后即可移除。

</details>

---

## 规则集清单（支持单独引用）

已有自用配置时，长按下表中的 **Raw** 复制直链即可填入 `rule-providers` 的 `url`，点击规则名称可查看仓库原文。

### 专项规则

统一使用 `behavior: classical` 与 `format: text`。配置三代 Siri 时需同时引用基础和扩展两份规则，并将扩展排在基础之前。

| 规则集 | 范围 | 条数 | 直链 |
| :--- | :--- | ---: | :---: |
| [Claude / Claude Code](rules/p0/claude.list) | 登录、验证、API 与开发工具 | <!--count:p0.claude-->58 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/rules/p0/claude.list) |
| [Meta Muse](rules/p0/muse.list) | Muse、Meta AI、账号与相关后端 | <!--count:p0.muse-->33 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/rules/p0/muse.list) |
| [Siri 2 解锁](rules/p0/siri2.list) | 两代共用的 Siri、Apple Intelligence 与 PCC | <!--count:p0.siri2-->21 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/rules/p0/siri2.list) |
| [Siri 3 扩展解锁](rules/p0/siri3-extra.list) | 三代新增的 Siri AI 接入点 | <!--count:p0.siri3.extra-->11 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/rules/p0/siri3-extra.list) |
| [Telegram 推送](rules/p0/telegram.list) | Apple APNs 域名与网段 | <!--count:p0.telegram-->10 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/rules/p0/telegram.list) |
| [五项合集](rules/p0/all.list) | 合并去重，适合共用一个出口 | <!--count:p0.total-->133 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/rules/p0/all.list) |

### 国内直连、海外例外与广告过滤

统一使用 `format: mrs`。域名与 IP 网段需分别配置，Standard 广告过滤需同时引用域名和 IPv4 两份文件。

| 规则集 | Behavior | 条数 | 直链 |
| :--- | :--- | ---: | :---: |
| [国内业务直连](rules/domain/cn.mrs) · [文本](rules/domain/cn.txt) | `domain` | <!--count:cn.total-->3,784 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/rules/domain/cn.mrs) |
| [海外例外](rules/domain/overseas.mrs) · [文本](rules/domain/overseas.txt) | `domain` | <!--count:overseas.total-->42 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/rules/domain/overseas.mrs) |
| [Lite 广告](rules/domain/ads-lite.mrs) · [文本](rules/domain/ads-lite.txt) | `domain` | <!--count:ads.lite-->661 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/rules/domain/ads-lite.mrs) |
| [Standard 广告域名](rules/domain/ads-standard.mrs) | `domain` | <!--count:ads.standard.domain-->62,444 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/rules/domain/ads-standard.mrs) |
| [Standard 广告 IPv4](rules/ipcidr/ads-standard-ip.mrs) | `ipcidr` | <!--count:ads.standard.ip-->108 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/rules/ipcidr/ads-standard-ip.mrs) |
| [本地域名](rules/domain/local.mrs) 与 [私网网段](rules/ipcidr/local.mrs) | `domain` / `ipcidr` | <!--count:local.total-->12 | [域名 Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/rules/domain/local.mrs) · [网段 Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/beta/rules/ipcidr/local.mrs) |

Standard 共 **<!--count:ads.standard.total-->62,552 条广告规则**。海外例外（如 `wetv.qq.com`、`google.cn`）应排在国内直连之前。

---

## 分流顺序与 DNS 设计

**五个专项** → Tailscale 组网 → 本地与私网 → WebRTC 防泄漏 → 广告 → 海外例外 → 国内白名单 → `GEOIP,CN` → **日常代理**

- **专项优先**：每组专项使用各自策略组访问 Cloudflare / Google DoH；Siri 业务与 DNS 均先匹配扩展再匹配基础，避免 `apple-relay.akamaized.net` 等条目被基础组的 `apple-relay` 关键词抢先命中。
- **常规分流**：国内白名单直连并走阿里 / 腾讯 DoH；海外例外与未分类域名经日常代理查询 Cloudflare / Google DoH（未分类目标命中 `GEOIP,CN` 时走直连）；局域网域名和 Tailscale 分别保留系统解析与 MagicDNS。
- **Apple 服务**：[系统更新](https://support.apple.com/zh-cn/101555)的目录和下载主机、商店静态资源走直连。国内 iCloud 的 `.cn` 域名直连，共用的 `icloud-content.com` 按目标 IP 分流，境内直连、境外走日常代理。规则无法识别 Apple 账户地区。Siri、专用代理和推送继续走对应专项。
- **兜底保护**：节点组为空或所选节点不支持 UDP 时，专项直接拒绝该连接，防止越级落入国内直连或其他出口（支持 TCP 回退的应用会自动切回 TCP）；订阅中的直连类型节点也会自动过滤。
- **解析引导**：代理节点域名与直连请求走国内 DoH，引导 DNS 使用阿里与腾讯。内核启动时提示 classical 规则集在 DNS 中仅匹配域名属正常现象，IP 与 ASN 仍照常参与业务分流。

## 架构与上游

![本地维护专项，直接读取五个公开数据源，检查规则与 DNS 后发布 Standard 和 Lite](assets/architecture.svg)

| 规则来源 | 本仓库如何使用 |
| --- | --- |
| [本地专项](policy/services/) 与 [策略组定义](policy/services.toml) | 人工维护应用依赖，业务、DNS、内置快照和在线列表共用同一套匹配顺序 |
| [felixonmars](https://github.com/felixonmars/dnsmasq-china-list) 与 [v2fly](https://github.com/v2fly/domain-list-community) | 按[国内策略](policy/cn.toml)核验产品与 CDN，区分精确主机与后缀；海外例外排在国内白名单前 |
| [AWAvenue](https://github.com/TG-Twilight/AWAvenue-Ads-Rule) 与 [anti-AD](https://github.com/privacy-protection-tools/anti-AD) | 提取 AWAvenue 精确主机，排除专项冲突并经 anti-AD 交叉确认后收入 Lite |
| [Johnshall](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever/tree/release) | Standard 读取纯广告文件中的后缀与 IPv4，再补齐 Lite 未覆盖的精确主机 |

[五个专项的规则来源](SOURCES.md) · [本地例外](policy/routes.toml) · [构建输入和哈希](manifest.json)

## 更新方式

客户端会分别更新机场订阅、在线规则集和整份配置。Beta 订阅只获取 `beta` 分支已发布的版本。

| 更新内容 | 操作方式 |
| --- | --- |
| 机场节点 | 在「节点库」查看订阅链接与更新间隔。「代理集合」直接按链接拉取整份订阅，节点库里对单个节点的修改不会同步；节点改名或下线后记得复查各组出口 |
| 在线规则 | 按规则集设定间隔自动刷新；Mac 版也可在「配置 → 全部更新」一键刷新 |
| 完整 YAML | 在配置详情保持开启「随链接更新」即可点「更新来源」。DNS、策略组、内置专项变动以及独立内联版均通过更新整份配置生效 |

> [!TIP]
> 如果在本地改过内置节点，配置会转为本地副本（机场和在线规则仍可照常更新，整份 YAML 不再跟随远程链接）。日后重新开启「随链接更新」会拉回远程版本，注意提前备份本地修改。

<details>
<summary>每日构建与专项快照</summary>

正式版每日从最新上游重新筛选并自动反映增删，校验或测试不通过时会暂停发布，仅在规则有变化时向 `main` 追加提交，详见[构建记录](https://github.com/byx020119/Clash-ADBlock-Rules-AI/actions/workflows/sync-clash.yml)。

远程版内置了完整的专项快照，同时用在线列表补充新增规则；即使首次拉取在线列表失败，内置快照仍可生效。若上游删改了已有专项，刷新整份 YAML 即可同步清理旧快照。

</details>

---

## 维护与复现

<details>
<summary><strong>维护专项、锁定上游版本与离线重建</strong></summary>

增删专项请直接编辑 [policy/services/](policy/services/) 与 [policy/services.toml](policy/services.toml)，不要手改 `rules/` 和 `configs/`。

本地构建需要 Python 3.12、PyYAML 与 [mihomo v1.19.36](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.36)，将下方路径替换为本机可执行文件即可：

```bash
python3 -m pip install PyYAML
export MIHOMO=/path/to/mihomo

# 读取清单锁定的原始数据，输出到单独目录
python3 -B scripts/build_clash.py --mihomo "$MIHOMO" --locked --out .cache/replay
# 缓存齐全时可断网重建
python3 -B scripts/build_clash.py --mihomo "$MIHOMO" --offline --out .cache/offline
# 按当前策略和最新上游更新本地仓库
python3 -B scripts/build_clash.py --mihomo "$MIHOMO"
python3 -B -m unittest discover -s tests -v
```

</details>

## 许可

本项目自有代码与文档采用 [MITNC-1.1](LICENSE)（[MIT + No Capture](https://github.com/the-shop/mitnc/tree/v1.1)）。

---

## 致谢

感谢所有维护规则、分享测试结果和排查经验的开源贡献者。

本项目使用 [MetaCubeX/mihomo](https://github.com/MetaCubeX/mihomo) 编译 MRS 规则集并验证配置，每日构建从以下仓库获取数据：

- **国内分流与海外例外** · [felixonmars/dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list)、[v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)
- **广告过滤** · [TG-Twilight/AWAvenue-Ads-Rule](https://github.com/TG-Twilight/AWAvenue-Ads-Rule)、[privacy-protection-tools/anti-AD](https://github.com/privacy-protection-tools/anti-AD)、[Johnshall/Shadowrocket-ADBlock-Rules-Forever](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever)（仅 Standard 使用其广告数据）

五个专项由本仓库独立维护，以下项目在早期整理、复核与规则对比过程中提供了重要参考：

- **Meta Muse** · [juner922/muse-loon-rules](https://github.com/juner922/muse-loon-rules)、[mahdi-salmanzade/meta-muse-teardown](https://github.com/mahdi-salmanzade/meta-muse-teardown)、[VPSDance/ai-proxy-rules](https://github.com/VPSDance/ai-proxy-rules)
- **Siri / Apple Intelligence** · [BrownieCoder/SiriAI-RouteKit](https://github.com/BrownieCoder/SiriAI-RouteKit)、[ma-wenqian/ai-proxy-rules](https://github.com/ma-wenqian/ai-proxy-rules)、[iab0x00/ProxyRules](https://github.com/iab0x00/ProxyRules)、[LingJingMaster/Shadowrocket-Rules](https://github.com/LingJingMaster/Shadowrocket-Rules)、[Accademia/Additional_Rule_For_Clash](https://github.com/Accademia/Additional_Rule_For_Clash)、[blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script)、[Hawaiine/mihomo-rules](https://github.com/Hawaiine/mihomo-rules)
- **规则对比与筛选思路** · [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat)、[Loyalsoldier/clash-rules](https://github.com/Loyalsoldier/clash-rules)、[AdAway/adaway.github.io](https://github.com/AdAway/adaway.github.io)、[SukkaW/Surge](https://github.com/SukkaW/Surge)

各专项的详细来源与取舍记录见 [专项规则来源](SOURCES.md)，构建版本与文件哈希见 [manifest.json](manifest.json)。

友情链接 · [<img src="assets/linux-do.svg" width="20" height="20" align="absmiddle" alt="" /> LINUX DO](https://linux.do/)
