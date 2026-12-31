# 专项规则来源

记录五个专项的规则来源与整理说明。已有自用 Clash 配置时，可直接复制下表的 **Raw** 链接填入 `rule-providers`。

| 专项 | 维护清单 | 订阅直链 |
| :--- | :--- | :---: |
| [Claude / Claude Code](#claude--claude-code) | [claude.list](policy/services/claude.list) | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/claude.list) |
| [Meta Muse](#meta-muse) | [muse.list](policy/services/muse.list) | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/muse.list) |
| [Siri 2 解锁 / Apple Intelligence](#siri-2-解锁) | [siri2.list](policy/services/siri2.list) | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/siri2.list) |
| [Siri 3 扩展解锁](#siri-3-扩展解锁) | [siri3-extra.list](policy/services/siri3-extra.list) | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/siri3-extra.list) |
| [Telegram 推送](#telegram-推送) | [telegram.list](policy/services/telegram.list) | [Raw](https://raw.githubusercontent.com/byx020119/Clash-ADBlock-Rules-AI/main/rules/p0/telegram.list) |

> [!TIP]
> 单独订阅时统一使用 `behavior: classical` 和 `format: text`。配置 Siri 3 需同时引用两份 Siri 清单，且扩展排在基础之前。

[选择节点](README.md#五个专项怎么选节点) · [规则集与订阅方式](README.md#规则集清单支持单独引用) · [策略组与匹配顺序](policy/services.toml)

---

## Claude / Claude Code

- **核心服务**：对照 [Anthropic Claude Code 网络文档](https://code.claude.com/docs/en/network-config#network-access-requirements) 整理 `api.anthropic.com`、`claude.ai`、`platform.claude.com`、`bridge.claudeusercontent.com` 等主域名，并覆盖登录、下载与 MCP 入口（如 `anthropic.auth0.com`、`downloads.claude.ai`、`mcp-proxy.anthropic.com`）。
- **关联依赖**：结合 [Net.Coffee](https://ip.net.coffee/claude/site.html)、[cleanip.io Claude 清单](https://cleanip.io/claude/rules) 与 [Claude Code 清单](https://cleanip.io/claude/site) 补充支付、人机验证、身份认证、客服及监控域名，同时核对 IP 网段与 ASN。

> 监控和风控按域名匹配，包括 Datadog US5、`sentry.io`、`siftscience.com` 和 `sift.com`。其他应用访问相同域名、Stripe、Persona 或 `challenges.cloudflare.com` 时也会走 `Claude专用`。

---

## Meta Muse

- 结合 [juner922 的 MuseAI.list](https://github.com/juner922/muse-loon-rules/blob/main/MuseAI.list) 与 [Meta Muse 客户端分析](https://github.com/mahdi-salmanzade/meta-muse-teardown) 整理后端、分发与登录域名（如 `muse.ai`、`metaaivm.com`、`ecto1usercontent.com`）。
- 参考 [VPSDance 的 Meta AI 规则](https://github.com/VPSDance/ai-proxy-rules/blob/main/rules/clash/meta-ai.yaml) 补充 `ai.meta.com`、`llama.com` 等 Meta AI 与 Llama 入口。

> 说明：`Muse专用` 同时包含 `auth.meta.com` 及部分 Facebook、Instagram、WhatsApp 共享域名，单独切换该组节点时这些流量会一并跟随。

---

## Siri 2 解锁

收录两代共用的 Siri、听写、搜索与 Apple Intelligence 入口，排查时可在日志中核对 `guzzoni.apple.com`、`smoot.apple.com` 和 `apple-relay.apple.com`。

- **官方资料**：参考 [Apple 企业网络主机清单](https://support.apple.com/en-us/101555) 核对 Siri、搜索与 Private Cloud Compute 接入点。
- **社区清单**：对照 [ma-wenqian](https://github.com/ma-wenqian/ai-proxy-rules/blob/main/rules/apple-intelligence.list)、[iab0x00](https://github.com/iab0x00/ProxyRules/blob/main/Rule/AppleIntelligence.txt)、[Accademia](https://github.com/Accademia/Additional_Rule_For_Clash/blob/main/AppleAI/AppleAI_Domain.yaml) 和 [SiriAI-RouteKit](https://github.com/BrownieCoder/SiriAI-RouteKit/blob/main/modules/siri-ai.module) 整理中继域名与匹配规则。
- **社区反馈**：结合 [Johnshall #565](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever/issues/565) 补充 `gspe1-ssl.ls.apple.com`、`cp4.cloudflare.com` 等实测域名。

---

## Siri 3 扩展解锁

仅维护基础组之外的新增入口，参考 [V2EX 社区记录](https://www.v2ex.com/t/1241284)、[Hawaiine 的 SiriAI.yaml](https://github.com/Hawaiine/mihomo-rules/blob/main/ruleset/SiriAI/SiriAI.yaml) 与 [LingJingMaster 的 AI.list](https://github.com/LingJingMaster/Shadowrocket-Rules/blob/main/AI.list)，收录 `seed.siri.apple.com`、`api-siri-prod.apple.com`、`apple-relay.akamaized.net` 等域名。

扩展组在业务分流与 DNS 策略中均排在基础组之前，确保 `apple-relay.akamaized.net` 等精确域名优先命中 `Siri 3 扩展解锁`，不被基础组的 `apple-relay` 关键词提前截走。若两组想共用同一出口，保持默认跟随基础组即可。

---

## Telegram 推送

用于解决 iPhone 锁屏后 Telegram 通知延迟或漏收的问题。完整配置会将命中的 Apple APNs 连接交给 `Telegram 推送` 策略组（默认跟随 `日常代理`，也可单独选节点）。

- **官方资料**：依据 [Apple 企业网络主机清单](https://support.apple.com/en-us/101555) 与 [APNs 连接说明](https://support.apple.com/en-us/102266)，收录 `push.apple.com` 及文档列出的 5 个 IPv4、4 个 IPv6 网段，避免把整个 `17.0.0.0/8` 全部交给代理。
- **社区实测**：沿用社区方案与[前期 Shadowrocket 锁屏通知测试记录](https://github.com/byx020119/Shadowrocket-ADBlock-Rules-AI/blob/f7ad90c8991de940a6d802e36afe098811e8c7d8/RULES_SOURCES.md#telegram-推送)。

> 说明：APNs 为系统级推送通道，调整此组会一并作用于其他走 APNs 的应用；Telegram 聊天与媒体仍走常规分流。排查时可在连接日志中搜索 `courier.push.apple.com` 确认实际出口。

---

## 维护说明

早期整理脉络见[原始来源记录](https://github.com/byx020119/Shadowrocket-ADBlock-Rules-AI/blob/f7ad90c8991de940a6d802e36afe098811e8c7d8/RULES_SOURCES.md)与 [Clash 初始专项快照](https://github.com/byx020119/Clash-ADBlock-Rules-AI/tree/c300ad3/rules/p0)。

五个专项均由本仓库独立维护，不随参考仓库自动增删。调整规则时直接编辑 [policy/services/](policy/services/) 下的清单，同步更新本页说明并补充[回归测试](tests/test_build_clash.py)即可。
