<p align="center">
  <img src="./assets/banner.png" width="100%" alt="Clash-ADBlock-Rules-AI 分流示例：Claude 经中转使用家宽出口，Muse 走美国节点，日常流量走香港节点" />
</p>

<div align="center">

# Clash-ADBlock-Rules-AI

**按应用选择出口，专项 DNS 跟随对应策略组**

[规则链接](#规则链接) · [手机导入](#手机导入) · [电脑导入](#电脑导入) · [选择节点](#五个专项怎么选节点) · [Tailscale](#tailscale-登录与更新) · [更新](#更新方式) · [单独订阅规则](#规则集清单支持单独引用) · [分流与 DNS](#分流顺序与-dns-设计) · [架构与上游](#架构与上游) · [规则来源](SOURCES.md) · [致谢](#致谢)

</div>

适用于 [Clash](https://clash.md/zh/guide/macos) 的 iPhone、iPad 和 Mac 客户端。Claude、Meta Muse、Siri 2、Siri 3 和 Telegram 推送优先于广告过滤和国内直连，可分别选节点，也可共用日常代理。

## 规则链接

> [!IMPORTANT]
> 本项目不提供机场节点。先把机场订阅加入「节点库」，再从下方任选一版，导入为 **原始配置**。最后进入[代理集合](#代理集合怎么选)，只开启机场订阅。

**[Standard 标准版](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/configs/standard.yaml) · 推荐**　按精确主机、域名后缀和 IPv4 地址拦截广告。

```text
https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/configs/standard.yaml
```

**[Lite 轻量版](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/configs/lite.yaml)**　只拦截两个来源共同确认的广告主机。

```text
https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/configs/lite.yaml
```

## 手机导入

1. 在 [iPhone / iPad](https://clash.md/zh/guide/ios) 打开「配置 → 节点库」，添加机场订阅。
2. 长按上方版本名复制链接，回到「配置 → ＋ → 粘贴链接」，选择「原始配置」。
3. 点新配置右侧的 **ⓘ → 代理集合**，按[下表](#代理集合怎么选)开启机场订阅。返回列表，选中这份配置。

## 电脑导入

1. 在 [Mac](https://clash.md/zh/guide/macos) 打开「配置 → 节点库 → 添加节点来源 → 链接」，粘贴机场订阅并点「添加」。
2. 再从同一入口粘贴上方规则链接，点 **导入原始配置**。
3. 回到「配置」，单击新配置的名称，进入 **代理集合**，按[下表](#代理集合怎么选)开启机场订阅。返回详情，点「检查配置」后选择「使用此配置」。缺少 GeoIP 时，先到「更多 → Geo 资源」同步。

## 代理集合怎么选

手机和电脑都按下表设置。**关闭本项目的 GitHub 节点来源，仍可使用[内置 Tailscale](#tailscale-登录与更新)。**

| 来源 | 开关 |
| --- | --- |
| 自己的机场订阅 | **开启** |
| 本项目的 GitHub 链接（通常显示为 `raw.githubusercontent.com`，仅 1 个节点） | **关闭**，重复加载 `Tailscale` 可能影响内网域名解析 |

打开「代理 → 日常代理」，选择机场节点，回首页用 **规则** 模式连接。若只看到 `REJECT`，检查当前配置是否已绑定机场、订阅是否下载成功。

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

初次导入时，若只用一个出口，选好 `日常代理` 即可。想分开走，在「代理」里分别选择节点。例如，`日常代理` 选香港，`Claude专用` 选家宽，`Muse专用` 选美国。

| 策略组 | 默认跟随 | 可在连接日志中检查的域名 |
| --- | --- | --- |
| `Claude专用` | 日常代理 | `api.anthropic.com` |
| `Muse专用` | Claude专用 | `auth.meta.com` |
| `Siri 2 基础` | 日常代理 | `guzzoni.apple.com` |
| `Siri 3 扩展` | Siri 2 基础 | `seed.siri.apple.com` |
| `Telegram 推送` | 日常代理 | `courier.push.apple.com` |

**Siri** 的共用请求走基础组。只用一个出口时，调整基础组即可。扩展组只处理三代新增的请求，无法按设备代际拆分共用域名。

**[Telegram 推送](SOURCES.md#telegram-推送)** 匹配 [Apple 推送服务（APNs）的域名和网段](https://support.apple.com/en-us/102266)，也可能影响其他 App 的苹果推送。聊天与媒体仍按常规规则分流。

在连接日志中对照上表检查实际出口。切换节点后若仍沿用旧解析，可到「更多 → DNS → DNS 查询」清空 DNS 和 Fake-IP 缓存，再重新连接。

<details>
<summary><strong>静态家宽链式代理</strong> · 让 Claude 或 Muse 使用住宅 IP</summary>

1. 在节点库准备前置节点和家宽落地节点，添加链式代理，给它一个唯一名称。前置请选择具体节点，避免把可能选中该链的策略组设为前置。
2. 将链式代理加入当前配置的节点来源，再到 `Claude专用` 或 `Muse专用` 选择这条链。
3. 若两组共用同一出口，让 `Muse专用` 跟随 `Claude专用` 即可。请勿把个人订阅、账号或密钥提交到仓库。

</details>

## Tailscale 登录与更新

**不访问内网可跳过。** 配置已内置 `Tailscale`，日常代理和五个专项不会选用它。

1. **登录**　在「代理 → Tailnet」确认只有一个 `Tailscale` 并选中它。测一次延迟，出现「登录」后按 [Clash 指南](https://clash.md/zh/guide/config/outbound/tailscale)完成浏览器授权。若出现两个同名节点，先检查[代理集合](#代理集合怎么选)。
2. **验证**　先用内网设备的 `100.x` 地址访问已知服务，再用完整的 `*.ts.net` 域名访问同一服务。若 IP 能访问、域名却不行，先检查 MagicDNS。公网测速超时不能说明内网不通。
3. **更新**　普通规则刷新无需重填密钥。节点名 `Tailscale` 供 MagicDNS 引用，请勿改名。若改过设备名或填过密钥，更新整份配置前先检查[随链接更新](#更新方式)。

<details>
<summary>没有登录按钮，或需要使用密钥</summary>

将日志级别临时设为 `info`，访问内网设备，在本机日志中打开登录链接。也可在本机节点的「登录密钥」中填写一次性 Auth Key（创建时关闭 Ephemeral），确认上线后移除。请勿分享订阅、登录链接、密钥或设备状态文件。清除应用数据、更换设备或授权过期后可能需要重新登录。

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
- **选组与缓存**。需要固定出口时请手动选定稳定节点，切换后核对实际出口。轮换节点的公网 IP 仍可能变化。Fake-IP 下部分域名由代理远端解析，应用自带的加密 DNS 和未识别的裸 IP 也可能绕过域名策略。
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

仓库通过 [GitHub Actions](.github/workflows/sync-clash.yml) **每日自动更新**。客户端的机场、在线规则和整份配置分别更新。

| 更新内容 | 操作与注意事项 |
| --- | --- |
| 机场节点 | 在「节点库」检查订阅链接和更新间隔。「代理集合」直接从链接下载整份订阅，节点库里对单个节点的编辑不会同步。节点改名或下线后，复查各组出口 |
| 在线规则 | 按各自间隔刷新。Mac 也可点「配置 → 全部更新」，此操作还会刷新节点库和跟随链接的配置 |
| 完整 YAML | 在配置详情检查「随链接更新」，开启时可点「更新来源」。DNS、策略组、内置专项的变更，以及独立内联版的规则都需要更新整份配置 |

> [!WARNING]
> 编辑内置节点后，配置可能变成本地副本。机场和在线规则仍可更新，但整份 YAML 不再跟随链接。重新开启「随链接更新」可能覆盖本地修改，请先备份，更新后核对机场绑定和内网访问。

<details>
<summary>每日构建与专项快照</summary>

每日按当前上游重新筛选，反映新增和撤回。上游获取失败、异常增删、专项冲突或测试失败时暂停发布。仅在内容变化时向 `main` 追加提交，详见[构建记录](https://github.com/byx020119/Clash-ADBlock-Rules-AI/actions/workflows/sync-clash.yml)。

远程版内置完整专项快照，在线列表补充新增规则。下载失败时快照仍生效，仅刷新在线列表无法撤回快照中的旧规则。国内直连和广告等远程 MRS 首次使用时需成功下载。

</details>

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
