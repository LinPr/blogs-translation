# Grafana Labs 与 GitHub 合作启用机密扫描

> 原文标题：Grafana Labs partners with GitHub to enable secret scanning
> 原文链接：https://grafana.com/blog/grafana-labs-partners-with-github-to-enable-secret-scanning/
> 发布日期：2023-06-01

---


## 核心要点

- Grafana Labs 目前仅支持自动吊销 Grafana 服务账号令牌
- 其他机密类型的支持正在积极开发中，应该很快就会推出
- 左边是「事前拦截」，右边是「事后补救」；两者都靠哈希比对来避免明文流转
- Grafana 机密扫描默认对所有实例关闭，包括自托管与 Grafana Cloud 上的实例
- 想了解更多 Grafana Labs 近期的安全版本发布与更新——包括我们新的漏洞赏金计划——请查看我们的安全类博客文章

## 导读

作为我们对安全持续承诺的一部分，我们很高兴地宣布已与 GitHub 合作，通过 GitHub 的机密扫描（secret-scanning）功能保护公开仓库上的用户。（全文分 2 个小节展开。）

---

通过[这项合作](https://github.blog/changelog/2023-04-28-grafana-labs-is-now-a-github-secret-scanning-partner/)，当以下任一类型的机密在公开仓库的代码中泄露时，GitHub 会通知 Grafana Labs：

- [Grafana 服务账号令牌（Service account token）](https://grafana.com/docs/grafana/latest/administration/service-accounts/?pg=blog&plcmt=body-txt)
- [Grafana API key](https://grafana.com/docs/grafana/latest/administration/api-keys/?pg=blog&plcmt=body-txt)
- [Grafana Cloud API key](https://grafana.com/docs/grafana-cloud/reference/create-api-key/?pg=blog&plcmt=body-txt)
- [Grafana Cloud Access Policies 令牌](https://grafana.com/docs/grafana-cloud/authentication-and-permissions/access-policies/?pg=blog&plcmt=body-txt)

GitHub 会主动监控公开仓库中泄露的机密。当检测到某个机密时，它的哈希会被存入 Grafana Labs 的 Secret Scanning API。

Grafana Labs 的内部服务，以及 Grafana 实例——无论是本地部署还是在云端——都可以调用这个 API 来验证自己的机密是否已被公开。这项验证是通过把机密的哈希与 GitHub 上报的已泄露机密的哈希做比对来完成的。

> 💡 **译注**：这里的关键设计是**只传哈希、不传明文**。机密扫描的整个链路里，GitHub 交给 Grafana Labs 的是 `sha256(secret)` 之类的摘要，而不是 token 本身；Grafana 实例自查时也只在本地对自家 token 求哈希，然后拿这个哈希去 API 做「是否命中」的比对。这样即使 API 数据被第三方获取，也无法反推出可用凭据。这是把「必须共享信息才能协作」的压力降到最低的典型做法。

目前，如果仓库所有者已启用相应功能，GitHub 会阻止大多数类型的 Grafana 机密被推送到公开仓库。如果仓库所有者未启用推送保护（push protection）而机密被推送出去，GitHub 会向 Grafana Labs 发送该密钥已泄露的通知。Grafana Labs 目前仅支持自动吊销 Grafana 服务账号令牌。其他机密类型的支持正在积极开发中，应该很快就会推出。

请查看我们关于 [Grafana 机密扫描与通知](https://grafana.com/docs/grafana/next/setup-grafana/configure-security/secret-scan/?pg=blog&plcmt=body-txt)的文档，了解如何为 Grafana 服务账号令牌配置自动吊销，以及如何配置 [Grafana OnCall](https://grafana.com/docs/grafana-cloud/oncall/?pg=blog&plcmt=body-txt) 以便在发生机密外泄时及时通知你。

下图示意从泄露检测到吊销/告警的完整链路：

```
   开发者                      GitHub                    Grafana Labs
   ┌──────────┐   git push   ┌──────────────────┐        ┌────────────────────┐
   │ 提交含   │─────────────▶│ 机密扫描         │        │ Secret Scanning    │
   │ token 的 │              │  · 识别 Grafana  │        │ API                │
   │ 代码     │              │    类型机密      │        │ （只存哈希）       │
   └──────────┘              └────────┬─────────┘        └─────────┬──────────┘
                                      │                            ▲
                     ①推保护已开启     │ ②未开启推保护             │ ③写入泄露哈希
                     ──────▶ 直接拦截  │ ──────▶ 通知 ─────────────┘
                                      │
                                      ▼
                        ┌───────────────────────────────┐
                        │ 你的 Grafana / 内部服务       │
                        │  本地算 sha256(token)         │
                        │  ──▶ 向 API 查询是否命中      │
                        └───────────┬───────────────────┘
                                    │ 命中
                                    ▼
                        ┌───────────────────────────────┐
                        │ 自动吊销（当前仅服务账号令牌）│
                        │ + Grafana OnCall 告警通知     │
                        └───────────────────────────────┘
```

左边是「事前拦截」，右边是「事后补救」；两者都靠哈希比对来避免明文流转。

## 如何在 Grafana 中启用机密扫描

Grafana 机密扫描默认对所有实例关闭，包括自托管与 Grafana Cloud 上的实例。要在 Grafana Cloud Pro 与 Grafana Cloud Advanced 上启用 Grafana 机密扫描，请联系 [Grafana Labs 支持](https://grafana.com/contact/?pg=blog&plcmt=body-txt)并提供有效的 OnCall webhook URL。要为自托管实例启用机密扫描，请参阅[这份文档](https://grafana.com/docs/grafana/next/setup-grafana/configure-security/secret-scan/?pg=grafana-labs-partners-with-github-to-enable-secret-scanning&plcmt=in-text#configure-grafana-secret-scanning-and-notifications/?pg=blog&plcmt=body-txt)。

## 下一步

敬请期待：我们正在改进对泄露的开源与云上机密的补救流程——包括与 Grafana Mimir（指标）、Grafana Loki（日志）、Grafana Tempo（trace）以及 Grafana Cloud 中的告警服务相关的机密——以确保你能被通知到并及时采取行动。

想了解更多 Grafana Labs 近期的安全版本发布与更新——包括[我们新的漏洞赏金计划](https://grafana.com/blog/2023/05/04/introducing-the-grafana-labs-bug-bounty-program/?pg=blog&plcmt=body-txt)——请查看我们的[安全类博客文章](https://grafana.com/tags/security/?pg=blog&plcmt=body-txt)。

---

## 总结

**关键结论**

- Grafana Labs 目前仅支持自动吊销 Grafana 服务账号令牌
- 其他机密类型的支持正在积极开发中，应该很快就会推出
- 左边是「事前拦截」，右边是「事后补救」；两者都靠哈希比对来避免明文流转

**行文脉络**

- 如何在 Grafana 中启用机密扫描
- 下一步

*（本段由正文结构与核心要点自动整理。）*
