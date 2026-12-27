# 专项规则来源

这里记录 Claude / Claude Code、Meta Muse、Siri 2、Siri 3 和 Telegram 推送五个专项的出处、选取理由与适用范围。点击专项名称查看依据，点击「维护清单」查看人工审核的原始规则。已有 Clash 配置时，可复制「订阅直链」用于 `rule-providers`。

| 专项 | 维护清单 | 订阅直链 |
| :--- | :--- | :---: |
| [Claude / Claude Code](#claude--claude-code) | [claude.list](policy/services/claude.list) | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/claude.list) |
| [Meta Muse](#meta-muse) | [muse.list](policy/services/muse.list) | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/muse.list) |
| [Siri 2 基础 / Apple Intelligence](#siri-2-基础) | [siri2.list](policy/services/siri2.list) | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/siri2.list) |
| [Siri 3 扩展](#siri-3-扩展) | [siri3-extra.list](policy/services/siri3-extra.list) | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/siri3-extra.list) |
| [Telegram 推送](#telegram-推送) | [telegram.list](policy/services/telegram.list) | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/telegram.list) |

> [!TIP]
> 单独订阅时使用 `behavior: classical` 和 `format: text`。Siri 3 需要同时引用两份 Siri 清单，扩展排在基础之前。单独引用列表时，出口和 DNS 策略由你的配置决定。

[选择节点](README.md#五个专项怎么选节点) · [规则集与订阅方式](README.md#规则集清单支持单独引用) · [策略组与匹配顺序](policy/services.toml)

---

## Claude / Claude Code

**核心请求**　参考 [Anthropic 的 Claude Code 网络要求](https://code.claude.com/docs/en/network-config#network-access-requirements)，核对 `api.anthropic.com`、`claude.ai`、`platform.claude.com` 和 `bridge.claudeusercontent.com`。清单还涵盖登录、下载和 MCP，例如 `anthropic.auth0.com`、`downloads.claude.ai` 和 `mcp-proxy.anthropic.com`。

**第三方依赖**　对照 [Net.Coffee](https://ip.net.coffee/claude/site.html)、[cleanip.io 的 Claude 清单](https://cleanip.io/claude/rules)与 [Claude Code 清单](https://cleanip.io/claude/site)，补充支付、身份验证、客服和监控服务。社区资料也用于核对 IP 网段与 ASN 规则。

**匹配范围**　Stripe、Persona 和 `challenges.cloudflare.com` 等服务由多个应用共用。`datadog`、`sentry`、`sift` 按关键词匹配，其他应用访问相关域名时也可能走 `Claude专用`。这些补充项超出了官方核心接入点的范围。

---

## Meta Muse

- [juner922 的 MuseAI.list](https://github.com/juner922/muse-loon-rules/blob/main/MuseAI.list) 和 [Meta Muse 客户端分析](https://github.com/mahdi-salmanzade/meta-muse-teardown)用于核对 Muse 后端、内容分发与登录依赖，例如 `muse.ai`、`metaaivm.com` 和 `ecto1usercontent.com`。
- [VPSDance 的 Meta AI 规则](https://github.com/VPSDance/ai-proxy-rules/blob/main/rules/clash/meta-ai.yaml)用于补充 `ai.meta.com`、`llama.com` 等 Meta AI 与 Llama 服务。

**匹配范围**　`Muse专用` 还包含 `auth.meta.com` 以及 Facebook、Instagram、WhatsApp 的部分共享域名。单独为 Muse 更换节点时，这些域名的出口也会改变。

---

## Siri 2 基础

这份清单收录两代共用的 Siri、听写、搜索和 Apple Intelligence 请求。可在日志中检查 `guzzoni.apple.com`、`smoot.apple.com` 和 `apple-relay.apple.com`。

- **官方资料**　[Apple 企业网络主机清单](https://support.apple.com/en-us/101555)用于核对 Siri、搜索与 Private Cloud Compute 等服务的接入点。
- **社区清单**　对照 [ma-wenqian](https://github.com/ma-wenqian/ai-proxy-rules/blob/main/rules/apple-intelligence.list)、[iab0x00](https://github.com/iab0x00/ProxyRules/blob/main/Rule/AppleIntelligence.txt)、[Accademia](https://github.com/Accademia/Additional_Rule_For_Clash/blob/main/AppleAI/AppleAI_Domain.yaml) 和 [SiriAI-RouteKit](https://github.com/BrownieCoder/SiriAI-RouteKit/blob/main/modules/siri-ai.module) 的中继域名和匹配方式。
- **社区反馈**　[Johnshall #565](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever/issues/565) 提供了早期用户测试过的域名组合，可用于排查 `gspe1-ssl.ls.apple.com` 和 `cp4.cloudflare.com` 等补充项。

**匹配范围**　两代设备使用同一个域名时，请求都走 `Siri 2 基础`。部分搜索、定位和中继域名也会服务于其他系统功能。

---

## Siri 3 扩展

扩展清单只维护基础组之外的条目。根据 [V2EX 社区记录](https://www.v2ex.com/t/1241284)、[Hawaiine 的 SiriAI.yaml](https://github.com/Hawaiine/mihomo-rules/blob/main/ruleset/SiriAI/SiriAI.yaml) 和 [LingJingMaster 的 AI.list](https://github.com/LingJingMaster/Shadowrocket-Rules/blob/main/AI.list)，核对 `seed.siri.apple.com`、`api-siri-prod.apple.com`、`apple-relay.akamaized.net` 等接入点。

**为什么扩展先匹配**　`apple-relay.akamaized.net` 既是扩展组的精确域名，也包含基础组的 `apple-relay` 关键词。完整配置在业务分流和 DNS 中都先检查扩展组，让这条请求使用 `Siri 3 扩展` 选定的出口。

**匹配范围**　`probe.icloud.com`、`metrics.icloud.com` 等共用主机可能承载其他系统请求。需要两组共用出口时，让扩展组保持默认跟随基础组即可。

---

## Telegram 推送

这个专项用于排查 iPhone 锁屏后 Telegram 通知延迟或收不到的问题。完整配置将匹配到的 Apple 推送服务（APNs）连接交给 `Telegram 推送` 策略组，默认跟随 `日常代理`，也可单独选节点。

- **官方资料**　[Apple 企业网络主机清单](https://support.apple.com/en-us/101555)列出了 `*.push.apple.com`。[Apple 的 APNs 连接说明](https://support.apple.com/en-us/102266)列出了推送服务使用的 IPv4 和 IPv6 网段。本项目采用 `push.apple.com` 后缀和文档中的 5 个 IPv4、4 个 IPv6 网段，避免将整个 `17.0.0.0/8` 交给代理。
- **社区与实测**　为 APNs 单独选择代理出口的做法来自社区分享和[维护者在 Shadowrocket 上的锁屏通知测试](https://github.com/byx020119/Shadowrocket-ADBlock-Rules-AI/blob/f7ad90c8991de940a6d802e36afe098811e8c7d8/RULES_SOURCES.md#telegram-推送)。原记录中的客户端开关和 Apple Watch 测试结果仅适用于当时的 Shadowrocket 环境。

**匹配范围**　多个应用共用 APNs，调整此组也可能影响其他应用的通知。Telegram 聊天、图片和视频仍按常规规则分流。排查时可在 Clash 连接日志中搜索 `courier.push.apple.com` 或清单中的目标 IP，核对命中的策略组和实际节点。

---

## 人工专项与边界

早期整理依据见[原始来源记录](https://github.com/byx020119/Shadowrocket-ADBlock-Rules-AI/blob/f7ad90c8991de940a6d802e36afe098811e8c7d8/RULES_SOURCES.md)和 [Clash 初始专项快照](https://github.com/byx020119/Clash-ADBlock-Rules-AI/tree/c300ad3/rules/p0)。目前由本仓库独立维护，社区资料仅供复核。

调整规则时，修改 [policy/services/](policy/services/) 中的清单，在本页记录依据，并补充[回归测试](tests/test_build_clash.py)。每日构建会校验清单、生成订阅文件和配置，不会从参考仓库自动增删专项规则。
