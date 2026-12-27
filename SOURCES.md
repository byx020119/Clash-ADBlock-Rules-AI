# Clash 规则来源与筛选依据

本项目独立获取与筛选数据。五个专项由维护者审核，第三方数据只参与国内直连、海外例外和广告过滤。最新来源提交、输入哈希、策略哈希、筛选统计及产物大小见 [manifest.json](manifest.json)。以下比较使用 2026-12-27 的构建快照，日期为 UTC。

## 生产数据源

| 数据源与本次快照 | 取用范围与维护方式 | 许可 |
| --- | --- | --- |
| [felixonmars · 12 月 24 日](https://github.com/felixonmars/dnsmasq-china-list/blob/cec9ce1eb38bc8feced1282cf494a82e4e8b1e5f/accelerated-domains.china.conf) | 107,611 个加速域名候选，丢弃上游 DNS 地址 | [WTFPL v2](licenses/felix.txt) |
| [v2fly · 12 月 25 日](https://github.com/v2fly/domain-list-community/tree/2c22408bf551d648cad456c14499ca7a508e8952/data) | 1,564 份产品与分类数据。读取 include 与标签，筛除广告、共享 CDN 和境外业务 | [MIT](licenses/v2fly.txt) |
| [AWAvenue · Only.Ads](https://github.com/TG-Twilight/AWAvenue-Ads-Rule/blob/affa8a51bdbddd5e5a33083bc50e4425461ff851/Filters/AWAvenue-Ads-Rule-Surge-RULE-SET-Only.Ads.list) | 12 月 26 日文件含 684 条规则，提取 654 个精确主机，再排除专项冲突并交叉核验 | [GPL-3.0](licenses/awa.txt) |
| [anti-AD · 12 月 25 日](https://github.com/privacy-protection-tools/anti-AD/blob/87ecaab199af369ead068829dae9f2e950e86365/anti-ad-surge.txt) | 105,430 条后缀用来核验 Lite 和筛查国内候选。Lite 保留 644 个主机，按精确域名拦截 | [MIT](licenses/anti-ad.txt) |
| [Johnshall · 12 月 26 日](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever/blob/216e663f478537c6598a9c232594998089c120f5/sr_ad_only.conf) | 只取纯广告文件。Standard 保留 60,711 条后缀、108 条归并后的 IPv4 网段及 527 个未覆盖的 Lite 主机 | [CC BY-SA 4.0](licenses/johnshall.txt) |

### 国内分流

[国内策略](policy/cn.toml)将人工审核的基础域名与后续扩展分开。基础集按各自指定来源复核，扩展集同时要求 felixonmars、v2fly 产品文件和国内分类支持。只允许指定品牌派生有限的媒体与接口域名。若候选后缀会覆盖海外、广告或共享基础设施，放弃该后缀。另有一小部分[本地例外](policy/routes.toml)，用于精确 CDN、联网检测、私网和区域服务。

本次 3,763 条国内规则中有 3,723 个后缀与 40 个精确主机。比如 `v3-dy-o.zjcdn.com` 只匹配该主机；`wetv.qq.com` 在 `+.qq.com` 前命中海外代理。GEOIP 使用客户端数据库，不额外叠加整个运营商 IP 表。域名匹配、ASN 和 IP 网段都不能反推出请求来自哪个 App。

### 为什么不直接导入大表

将本次国内规则逐项与候选源做精确及父后缀匹配，再对 42 条海外例外和 Standard 的 61,238 个广告域名条目做同样检查。后缀规则按其实际作用域比较。数字表示静态交集，不能解释为真实用户命中率、误分流率或节省流量。

| 候选集 | 去重条目 | 覆盖当前国内条目 | 与海外例外交集 | 与广告主机或后缀交集 |
| --- | ---: | ---: | ---: | ---: |
| felixonmars 原表 | 107,611 | 3,743 | 18 | 1,877 |
| [MetaCubeX cn.list](https://github.com/MetaCubeX/meta-rules-dat/blob/a8dc064e04882da27e3fd19c22c4f9498b235c66/geo/geosite/cn.list) | 108,629 | 3,758 | 18 | 1,624 |
| [Loyalsoldier direct.txt](https://github.com/Loyalsoldier/clash-rules/blob/c51f513e1bd740d35d3d14bb569e04a774bbc614/direct.txt) | 108,094 | 3,758 | 18 | 1,624 |
| 本仓库 | 3,763 | 3,763 | 13 | 770 |

两套成品库在 12 月 27 日均有产物更新，仓库均标注 GPL-3.0。成品库可用于发现漏项，直接合并会放大共用后缀的影响。当前配置仍依靠更高优先级的专项、广告与海外例外消除冲突。Lite 只拦截已确认的少量广告主机。

### 广告与其他备选

- [Johnshall 的聚合脚本](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever/blob/build/factory/ad.py)处理全域拦截和例外。本次逐条检查 Johnshall 后缀是否被 anti-AD 同名或父后缀覆盖，有 11,380 条未覆盖。仅替换成 anti-AD 会丢失这些后缀，直接求并集又会扩大拦截范围。保留两个档位并分别检查高频服务。
- [AdAway](https://github.com/AdAway/adaway.github.io/blob/master/hosts.txt) 的 hosts 文件标注 CC BY 3.0，本次含 6,540 个非注释行。暂作精确主机对照，避免 Lite 失去双源复核约束。
- [Sukka](https://github.com/SukkaW/Surge) 的分类与构建方式值得参考，仓库标注 AGPL-3.0。未直接打包其产物。[blackmatrix7](https://github.com/blackmatrix7/ios_rule_script) 检查时已归档，未纳入定时任务。[gaoyifan](https://github.com/gaoyifan/china-operator-ip) 可用于 IP 排查，当前没有足够的误判样本支持在每台客户端再加载一份 IP 表。

## 人工专项与边界

[服务注册表](policy/services.toml)中较小的 priority 先匹配。业务规则与 DNS 都按这个顺序生成；面板显示顺序独立。原始列表见 [policy/services](policy/services/)。首次独立构建沿用本项目 [c300ad3 的专项](https://github.com/byx020119/Clash-ADBlock-Rules-AI/tree/c300ad3/rules/p0)，自动化不从外部仓库更新这些手工文件。

| 专项 | 人工复核参考 | 使用边界 |
| --- | --- | --- |
| Claude / Claude Code | [Claude Code 网络要求](https://code.claude.com/docs/en/network-config)、[社区清单](https://cleanip.io/claude/rules) | 支付、验证和监控域名存在共享。datadog、sentry、sift 关键词也会命中其他应用，优先于广告拦截。交集列在清单的 priority_overrides |
| Meta Muse | [MuseAI](https://github.com/juner922/muse-loon-rules)、[Meta AI 规则](https://github.com/VPSDance/ai-proxy-rules) | 包含 Meta 登录、Instagram 和 WhatsApp 等共享服务 |
| Siri 2 基础 | [Apple 企业网络](https://support.apple.com/en-us/101555) | 两代共用入口归基础组 |
| Siri 3 扩展 | [SiriAI RouteKit](https://github.com/BrownieCoder/SiriAI-RouteKit)、[社区记录](https://www.v2ex.com/t/1241284) | 独立维护新增入口，先于基础组的宽关键词 |
| Telegram 推送 | [Apple APNs 地址与网络要求](https://support.apple.com/en-us/102266) | 影响共用 APNs 的其他应用，不代表 Telegram 全部业务 |

新增专项时先检查与现有服务的登录域、共享后缀和 IP 范围。选择节点只能影响进入客户端且可识别的请求，无法保证账号可用性或固定公网 IP。

## 维护与复核

每日从 [来源定义](scripts/sources.py) 获取各自分支的提交号，再按提交读取原始文件。v2fly 使用按文件名排序的内容摘要，其余使用原始文件 SHA-256。首次获取的哈希用于复核与重建，不代表独立验证了发布者身份。

[筛选逻辑](scripts/selection.py)对前后两版做集合差分。Standard 广告域名和国内规则的增删合计超过 5%、Lite 超过 10%、海外例外超过 20% 时暂停自动发布，小集合最少容许 3 条变动。广告 IP 按实际地址数单独检查。确认大规模变更前应检查上游提交、域名范围和误拦样本。回滚时在本仓库还原对应提交，保留历史，并先修正导致异常的上游或策略。

编译器采用 [mihomo v1.19.36](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.36)。[MRS 规则集](https://wiki.metacubex.one/config/rule-providers/)用于域名和 IP，专项保留 classical 格式以表达关键词和 ASN。数据及衍生配置授权见 [NOTICE](NOTICE)。
