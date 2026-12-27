<p align="center">
  <img src="./assets/banner.png" width="100%" alt="Clash-ADBlock-Rules-AI 分流示例：Claude 经中转使用家宽出口，Muse 走美国节点，日常流量走香港节点" />
</p>

<div align="center">

# Clash-ADBlock-Rules-AI

**按应用选择出口，专项 DNS 跟随对应策略组**

[规则链接](#规则链接) · [手机导入](#手机导入) · [电脑导入](#电脑导入) · [选择节点](#五个专项怎么选节点) · [单独订阅规则](#规则集清单支持单独引用) · [分流与 DNS](#分流顺序与-dns-设计) · [架构与上游](#架构与上游) · [规则来源](SOURCES.md) · [致谢](#致谢)

</div>

面向支持节点库和规则方案的 **Clash（clash.md）**。Claude、Meta Muse、Siri 2、Siri 3 和 Telegram 推送可独立选节点，也可跟随日常代理。五个专项优先于广告过滤和国内直连。

## 规则链接

> [!IMPORTANT]
> **先把机场订阅放进「节点库」，再把本项目链接导入为「原始配置」。** 打开这份配置的详情，在 **「代理集合」只开启机场来源**。本项目已内置 `Tailscale`，请保持同一 GitHub 链接对应的单节点来源关闭。

两版都支持五个专项、国内直连和分组 DNS。选一个版本，复制对应的完整网址即可。

**[Standard 标准版](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/configs/standard.yaml) · 推荐**　按精确主机、域名后缀和 IPv4 地址拦截广告。

```text
https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/configs/standard.yaml
```

**[Lite 轻量版](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/configs/lite.yaml)**　只拦截两个来源共同确认的广告主机。

```text
https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/configs/lite.yaml
```

## 手机导入

适用于 [Clash for iPhone / iPad](https://clash.md/zh/guide/ios)。在 iPhone 底栏或 iPad 侧边栏打开「配置」。使用 1.0.21 或更早版本时，点首页左上角的配置名。

1. **添加机场**　在「节点库」添加机场订阅。已经导入过的可跳过。
2. **导入规则**　长按上方 Standard 或 Lite 版本名复制链接。点「配置 → ＋ → 粘贴链接」，选择「原始配置」。
3. **绑定机场**　点本项目配置行末的 **ⓘ** 打开详情，进入 **「代理集合」**，打开机场订阅对应的开关。本项目的 GitHub 来源保持关闭。
4. **连接**　回到配置列表，点选刚导入的原始配置。在「代理 → 日常代理」选择机场节点，按需设置[五个专项](#五个专项怎么选节点)，回首页选择「规则」模式并连接。

## 电脑导入

适用于 [Clash for Mac](https://clash.md/zh/guide/macos)。从左侧边栏打开「配置」。

1. **添加机场**　进入「节点库 → 添加节点来源 → 链接」，粘贴机场订阅并点「添加」。已有机场来源可跳过。
2. **导入规则**　再次进入「节点库 → 添加节点来源 → 链接」，粘贴上方 Standard 或 Lite 网址，点 **「导入原始配置」**。Mac 版 1.0.21 用普通「添加」可能提示「未找到节点」。
3. **绑定机场**　回到「配置」，单击本项目的配置名称进入详情，打开 **「代理集合」**。只开启机场订阅，保持本项目的 GitHub 来源关闭。无需再创建一份组合配置。
4. **检查并连接**　在详情点「检查配置」。缺少 GeoIP 时先到「更多 → Geo 资源」同步。选择「使用此配置」，到「代理 → 日常代理」选择机场节点，再以「规则」模式启动。

### 代理集合怎么选

| 本项目原始配置中的来源 | 开关 | 作用 |
| --- | --- | --- |
| 自己的机场订阅 | 开启 | 为日常代理和五个专项提供出口，按订阅链接更新 |
| 本项目的 GitHub 链接，通常显示为 `raw.githubusercontent.com`，含 1 个节点 | 关闭 | 原始配置已带 `Tailscale`，重复加载可能出现两个同名节点，影响 MagicDNS |

**核对结果**　「日常代理」应列出机场节点。如果只显示 `REJECT`，检查机场来源是否打开、下载是否成功。使用内网时，在「代理 → Tailnet」选中唯一的 `Tailscale`，按[登录说明](#tailscale-登录与更新)完成授权。关闭重复来源不会移除原始配置里的内置节点。若曾出现两个同名节点，关闭重复来源后用内网设备的完整域名复测。若按 IP 可以访问而域名失败，优先检查 MagicDNS。

> [!NOTE]
> 上表适用于本项目的 **原始配置**。旧版通过「规则库」组合的配置可能没有内置节点。若当前只有一个可用的 `Tailscale`，保留它的来源即可。迁移时先保留旧配置，验证新配置能访问内网后再切换。

## 两个版本的规则条目明细

| 规则构成 | Standard 标准版 | Lite 轻量版 |
| :--- | ---: | ---: |
| 专项优先代理 | <!--count:p0.total-->135 | <!--count:p0.total-->135 |
| 国内业务直连 | <!--count:cn.total-->3,763 | <!--count:cn.total-->3,763 |
| 广告拦截 | <!--count:ads.standard.total-->61,346 | <!--count:ads.lite-->644 |
| 海外例外 | <!--count:overseas.total-->42 | <!--count:overseas.total-->42 |
| 本地与私网直连 | <!--count:local.total-->12 | <!--count:local.total-->12 |
| Tailnet 内网 | <!--count:tailnet.total-->2 | <!--count:tailnet.total-->2 |
| GEOIP 与兜底 | <!--count:fallback.total-->3 | <!--count:fallback.total-->3 |
| **总计** | **<!--count:standard.total-->65,303** | **<!--count:lite.total-->4,601** |

条目数随[每日构建](manifest.json)自动更新。远程版和独立内联版按同一口径统计。五个专项合并去重，内置快照、在线副本和重复引用只计一次。

<details>
<summary><strong>独立内联版</strong> · 下载包含全部规则的单个 YAML 文件</summary>

如果所处网络不方便直接拉取 GitHub 规则集，或希望将全部规则打包在单文件中离线使用，可选用独立内联版。此版本内置全部规则集，仍需自行绑定节点来源并准备 GeoIP 和 ASN 数据。

- **Standalone Standard**：[`configs/standalone-standard.yaml`](configs/standalone-standard.yaml)
- **Standalone Lite**：[`configs/standalone-lite.yaml`](configs/standalone-lite.yaml)

</details>

---

## 五个专项怎么选节点

打开 **代理**，先选好 `日常代理`，再按需调整下表中的策略组。回到首页，选择 **规则** 模式并连接。

例如，想让 Claude 走家宽、Muse 走美国、日常流量走香港，可以把 `日常代理` 设为香港节点，`Claude专用` 设为家宽节点，再把 `Muse专用` 从默认的跟随 Claude 改为美国节点。

| 策略组 | 默认跟随 | 可在连接日志中检查的域名 |
| --- | --- | --- |
| `Claude专用` | 日常代理 | `api.anthropic.com` |
| `Muse专用` | Claude专用 | `auth.meta.com` |
| `Siri 2 基础` | 日常代理 | `guzzoni.apple.com` |
| `Siri 3 扩展` | Siri 2 基础 | `seed.siri.apple.com` |
| `Telegram 推送` | 日常代理 | `courier.push.apple.com` |

**Siri** 的共用请求走基础组。只用一个出口时，调整基础组即可。扩展组只处理三代新增的请求，无法按设备代际拆分共用域名。

**[Telegram 推送](SOURCES.md#telegram-推送)** 匹配 [Apple 推送服务（APNs）的域名和网段](https://support.apple.com/en-us/102266)，也可能影响其他 App 的苹果推送。聊天与媒体仍按常规规则分流。

> [!TIP]
> 初次导入或切换出口后，在 **更多 → DNS → DNS 查询** 清空 DNS 和 Fake-IP 缓存，再重新连接。打开应用后，对照上表在连接日志里核实策略组和实际节点。

## 快速上手（以 `clash.md` 为例）

以下均为可选设置。

<details>
<summary><strong>节点与更新</strong> · 来源选择、换订阅与排查</summary>

- 换机场时，在本项目的「配置详情 → 代理集合」选择新的订阅来源，核对各策略组后再关闭旧来源。代理集合按链接加载整份订阅。只需要部分节点时，可在「出站代理」中选择。
- 节点名称应保持唯一。订阅改名或删除节点后，请重新检查各策略组的实际选择。若日常代理只显示 `REJECT`，请先确认来源已绑定、下载成功且包含代理节点。
- 其他 mihomo 客户端需自行合并节点和规则，保留本方案的 `proxy-groups`、`rule-providers`、`rules` 与 `dns`。只在另一个配置中保存订阅，当前配置无法使用它。

</details>

<details>
<summary><strong>静态家宽链式代理</strong> · 让 Claude 或 Muse 使用住宅 IP</summary>

1. 在节点库准备前置节点和家宽落地节点，添加链式代理，给它一个唯一名称。前置请选择具体节点，避免把可能选中该链的策略组设为前置。
2. 将链式代理加入当前配置的节点来源，再到 `Claude专用` 或 `Muse专用` 选择这条链。
3. 若两组共用同一出口，让 `Muse专用` 跟随 `Claude专用` 即可。请勿把个人订阅、账号或密钥提交到仓库。

</details>

### Tailscale 登录与更新

四份 YAML 都内置名为 `Tailscale` 的节点，默认设备名为 `clash-device`。设备名可按需在本地调整，节点名供 `Tailnet` 和 MagicDNS 引用，请保持不变。登录前不需要准备密钥，公共配置不包含任何账号凭据。

- **流量范围**　五个专项先匹配，再处理 `*.ts.net` 和 `100.64.0.0/10`。MagicDNS 使用 `tailscale://Tailscale`。日常和专项策略组都排除了 Tailscale。内置节点默认接受 Tailnet 发布的子网路由，未设置公网出口节点。
- **网页登录**　先选好日常代理。按 [Clash 登录指南](https://clash.md/zh/guide/config/outbound/tailscale)，1.0.22 起可在「代理 → Tailnet」给 `Tailscale` 测一次延迟，等「登录」出现后打开浏览器授权。1.0.21 及更早版本将日志级别设为 `info`，尝试访问内网设备，在本机日志中打开登录链接。请勿公开登录链接、密钥或设备状态文件。
- **密钥登录（可选）**　若客户端支持本地编辑，可使用非临时、一次性的 Auth Key，只在本机节点的「登录密钥」中填写。确认设备上线后移除密钥。远程更新可能覆盖本地编辑，建议优先使用网页登录。
- **验证**　直接访问自己的 Tailnet 设备地址，再试它的完整 `*.ts.net` 主机名。没有设置出口节点时，公网延迟测试可能超时。
- **更新**　保留原配置、节点来源和本机登录数据，分别更新机场和规则。普通规则更新无需在 YAML 里重填密钥。清除应用数据、更换设备、使用临时设备或授权过期时可能需要重新登录。切换到系统 Tailscale 客户端时，`DIRECT` 只改变流量路径，配置中的 MagicDNS 仍引用内置节点。

<details>
<summary><strong>客户端设置</strong> · WebRTC、UDP 与 QUIC</summary>

iOS 和 macOS 上的 `clash.md` 通过 Apple Packet Tunnel 接管流量，无需额外配置 `tun:`。以下选项位于 **更多 → 客户端设置**。

- **不让网页查到真实 IP** 会拦截 STUN，减少 WebRTC 泄漏风险。若网页通话异常，可临时关闭。
- 若节点不支持 UDP，可将 **UDP 兜底** 设为 **拒绝 QUIC**。

</details>

---

## 规则集清单（支持单独引用）

已有配置时，可长按下表中的 **Raw** 复制直链，填入 `rule-providers` 的 `url`。点击规则名称可查看仓库中的文件。

### 专项规则

统一使用 `behavior: classical` 和 `format: text`。配置三代 Siri 时请同时引用基础和扩展两份规则，并将扩展排在基础之前。

| 规则集 | 范围 | 条数 | 直链 |
| :--- | :--- | ---: | :---: |
| [Claude / Claude Code](rules/p0/claude.list) | 登录、验证、API 与开发工具 | <!--count:p0.claude-->60 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/claude.list) |
| [Meta Muse](rules/p0/muse.list) | Muse、Meta AI、账号与相关后端 | <!--count:p0.muse-->33 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/muse.list) |
| [Siri 2 基础](rules/p0/siri2.list) | 两代共用的 Siri、Apple Intelligence 与 PCC | <!--count:p0.siri2-->21 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/siri2.list) |
| [Siri 3 扩展](rules/p0/siri3-extra.list) | 三代新增的 Siri AI 接入点 | <!--count:p0.siri3.extra-->11 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/siri3-extra.list) |
| [Telegram 推送](rules/p0/telegram.list) | Apple APNs 域名与网段 | <!--count:p0.telegram-->10 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/telegram.list) |
| [五项合集](rules/p0/all.list) | 合并去重，适合共用一个出口 | <!--count:p0.total-->135 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/all.list) |

### 国内直连、海外例外与广告过滤

统一使用 `format: mrs`。域名与 IP 网段需分别配置，Standard 的广告过滤需要同时引用域名和 IPv4 两份文件。

| 规则集 | Behavior | 条数 | 直链 |
| :--- | :--- | ---: | :---: |
| [国内业务直连](rules/domain/cn.mrs) · [文本](rules/domain/cn.txt) | `domain` | <!--count:cn.total-->3,763 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/domain/cn.mrs) |
| [海外例外](rules/domain/overseas.mrs) · [文本](rules/domain/overseas.txt) | `domain` | <!--count:overseas.total-->42 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/domain/overseas.mrs) |
| [Lite 广告](rules/domain/ads-lite.mrs) · [文本](rules/domain/ads-lite.txt) | `domain` | <!--count:ads.lite-->644 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/domain/ads-lite.mrs) |
| [Standard 广告域名](rules/domain/ads-standard.mrs) | `domain` | <!--count:ads.standard.domain-->61,238 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/domain/ads-standard.mrs) |
| [Standard 广告 IPv4](rules/ipcidr/ads-standard-ip.mrs) | `ipcidr` | <!--count:ads.standard.ip-->108 | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/ipcidr/ads-standard-ip.mrs) |
| [本地域名](rules/domain/local.mrs) 与 [私网网段](rules/ipcidr/local.mrs) | `domain` / `ipcidr` | <!--count:local.total-->12 | [域名 Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/domain/local.mrs) · [网段 Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/ipcidr/local.mrs) |

Standard 共 **<!--count:ads.standard.total-->61,346 条广告规则**。海外例外（如 `wetv.qq.com` 和 `google.cn`）应排在国内直连之前。

---

## 分流顺序与 DNS 设计

**五个专项** → Tailnet → 本地与私网 → 广告 → 海外例外 → 国内白名单 → `GEOIP,CN` → **日常代理**

- **专项优先**。每组使用自己的策略访问 Cloudflare 和 Google DoH。Siri 基础和扩展清单分别维护。业务和 DNS 都先匹配扩展再匹配基础，例如 `apple-relay.akamaized.net` 优先命中扩展组，避免基础组的 `apple-relay` 关键词抢先匹配。
- **常规分流**。国内白名单直连并使用阿里和腾讯 DoH。海外例外和未分类域名使用日常代理查询 Cloudflare 和 Google DoH，未分类目标命中 GEOIP CN 时业务直连。局域网域名和 Tailscale 分别保留系统解析与 MagicDNS。
- **失效保护**。没有可用订阅缓存且节点组为空时，日常代理和专项拒绝连接。若所选节点不支持 UDP，专项拒绝该数据包，防止继续匹配国内直连或其他出口。支持 TCP 回退的应用可以重新发起 TCP 连接。订阅中的直连类型已过滤。
- **选组与缓存**。需要固定出口时请手动选定稳定节点，切换后重连并清理缓存。策略组相同无法保证轮换节点的公网 IP 固定。Fake-IP 下部分域名由代理远端解析，应用自带的加密 DNS 和未识别的裸 IP 也可能绕过域名策略。
- **解析引导**。代理节点域名和直连请求使用国内 DoH。引导解析使用阿里、腾讯 DNS。内核提示 classical 规则集在 DNS 中仅匹配域名属于预期行为，IP、ASN 仍参与业务分流。

## 架构与上游

![本地维护专项，直接读取五个公开数据源，检查规则与 DNS 后发布 Standard 和 Lite](assets/architecture.svg)

| 规则来源 | 本仓库如何使用 |
| --- | --- |
| [本地专项](policy/services/) 与 [策略组定义](policy/services.toml) | 人工复核应用依赖。业务、DNS、内置快照和在线列表共用一套匹配顺序 |
| [felixonmars](https://github.com/felixonmars/dnsmasq-china-list) 与 [v2fly](https://github.com/v2fly/domain-list-community) | 根据[国内策略](policy/cn.toml)复核产品和 CDN，保留精确主机与后缀的差别。海外例外先于国内白名单 |
| [AWAvenue](https://github.com/TG-Twilight/AWAvenue-Ads-Rule) 与 [anti-AD](https://github.com/privacy-protection-tools/anti-AD) | 只选 AWAvenue 精确主机，经专项排除和 anti-AD 后缀确认后进入 Lite |
| [Johnshall](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever/tree/release) | Standard 只读取纯广告文件中的后缀和 IPv4，再补上 Lite 中尚未覆盖的精确主机 |

[五个专项的规则来源](SOURCES.md) · [本地例外](policy/routes.toml) · [构建输入和哈希](manifest.json)

## 更新方式

本项目通过 [GitHub Actions](.github/workflows/sync-clash.yml) **每日自动更新**。可在[构建记录](https://github.com/byx020119/Clash-ADBlock-Rules-AI/actions/workflows/sync-clash.yml)查看结果。

**客户端更新**　机场订阅、在线规则集和整份 YAML 分别更新。保留原有绑定，勿把私人订阅或密钥写入公共配置。

| 想更新的内容 | 在 Mac 版 Clash 中操作 |
| --- | --- |
| 机场节点 | 在「节点库」选择机场订阅，核对链接及更新间隔。在「代理集合」中开启整条订阅时，配置会直接从链接下载，节点库里对单个节点的编辑不会同步过来 |
| 在线专项列表和远程 MRS | 按各规则集间隔刷新，也可使用「配置 → 全部更新」 |
| 原始配置的完整 YAML，包括内置专项、DNS 和策略组 | 在配置详情检查「随链接更新」，保持跟随时可用「更新来源」 |
| 旧版组合配置的规则方案 | 「配置 → 规则库 → 选中方案 → 更新」 |

**修改过内置节点时**，先检查原始配置是否已变成本地副本。此时在线规则集和机场仍可独立更新，整份 YAML 不再跟随链接。重新开启「随链接更新」会换回远程内容，可能覆盖本地设备名、登录密钥等修改。先保留可用副本，再核对机场绑定和内网访问。仅刷新「规则库」不会替换正在使用的原始配置。

**仓库更新**　每次构建都从当前来源重新筛选，自动反映上游的新增与撤回。获取失败、异常增删、专项冲突、离线复现或内核测试失败时，工作流会停止发布。只有文件发生变化时才在 `main` 追加普通提交。

- **远程版**内置发布时的完整专项快照，远程列表每日检查新增规则。即使首次下载失败或返回空文件，内置专项仍生效。国内直连、广告等 MRS 随远程规则集更新，首次使用需要成功加载规则集。
- **上游删除或调整已内置的专项时，需要按上表更新完整 YAML 或所用规则方案**，仅更新远程列表会保留旧快照。独立内联版的所有规则都随整份 YAML 刷新。

---

## 维护与复现

<details>
<summary><strong>维护专项、锁定上游版本与离线重建</strong></summary>

调整专项时编辑 [policy/services/](policy/services/) 和 [policy/services.toml](policy/services.toml)，不要直接编辑 `rules/` 和 `configs/`。新服务需分配独立的匹配顺序、默认跟随关系和测试样本，复核与已有登录域、共享 CDN 和广告域的重叠。日常更新不会改写人工策略。

使用 Python 3.12、PyYAML 和 [mihomo v1.19.36](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.36)。将下方路径替换为本地可执行文件。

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

锁定重建要求相同的策略、内核版本和输入哈希。若上游清理了历史提交，需保留对应的 `.cache/` 原始快照。首次运行内核配置检查还需要 GeoIP 和 ASN 数据。

</details>

## 许可

自有构建代码和文档采用 [MITNC-1.1](LICENSE)（[MIT + No Capture](https://github.com/the-shop/mitnc/tree/v1.1)，源码可用许可）。此前的 MIT 授权保持有效。第三方材料和含广告数据的配置分别适用 [NOTICE](NOTICE) 与 [licenses/](licenses/) 所列条款。

---

## 致谢

感谢所有维护规则、分享测试结果和排查经验的开源贡献者。

本项目使用 [MetaCubeX/mihomo](https://github.com/MetaCubeX/mihomo) 编译 MRS 规则集并验证配置，每日构建从以下仓库获取数据。

- **国内分流与海外例外** · [felixonmars/dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list)、[v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)
- **广告过滤** · [TG-Twilight/AWAvenue-Ads-Rule](https://github.com/TG-Twilight/AWAvenue-Ads-Rule)、[privacy-protection-tools/anti-AD](https://github.com/privacy-protection-tools/anti-AD)、[Johnshall/Shadowrocket-ADBlock-Rules-Forever](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever)（仅 Standard 使用 Johnshall 的广告数据）

五个专项由本仓库独立维护。以下项目为早期专项整理、后续复核和规则对比提供了参考。

- **Meta Muse** · [juner922/muse-loon-rules](https://github.com/juner922/muse-loon-rules)、[mahdi-salmanzade/meta-muse-teardown](https://github.com/mahdi-salmanzade/meta-muse-teardown)、[VPSDance/ai-proxy-rules](https://github.com/VPSDance/ai-proxy-rules)
- **Siri / Apple Intelligence** · [BrownieCoder/SiriAI-RouteKit](https://github.com/BrownieCoder/SiriAI-RouteKit)、[ma-wenqian/ai-proxy-rules](https://github.com/ma-wenqian/ai-proxy-rules)、[iab0x00/ProxyRules](https://github.com/iab0x00/ProxyRules)、[LingJingMaster/Shadowrocket-Rules](https://github.com/LingJingMaster/Shadowrocket-Rules)、[Accademia/Additional_Rule_For_Clash](https://github.com/Accademia/Additional_Rule_For_Clash)、[blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script)、[Hawaiine/mihomo-rules](https://github.com/Hawaiine/mihomo-rules)
- **规则对比与筛选思路** · [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat)、[Loyalsoldier/clash-rules](https://github.com/Loyalsoldier/clash-rules)、[AdAway/adaway.github.io](https://github.com/AdAway/adaway.github.io)、[SukkaW/Surge](https://github.com/SukkaW/Surge)

Claude、Meta Muse、Siri 2、Siri 3 和 Telegram 推送的官方资料、社区参考与取舍见 [专项规则来源](SOURCES.md)。上游版本、文件哈希与第三方许可见 [manifest.json](manifest.json) 和 [NOTICE](NOTICE)。
