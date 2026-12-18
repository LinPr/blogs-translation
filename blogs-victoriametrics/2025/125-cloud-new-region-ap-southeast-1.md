# 你好，新加坡！VictoriaMetrics Cloud 扩展到亚太地区

> 原文标题：Hello Singapore! VictoriaMetrics Cloud Expands to Asia Pacific
> 原文链接：https://victoriametrics.com/blog/cloud-new-region-ap-southeast-1/
> 发布日期：2025-07-11

---


## 核心要点

- 这一新增补齐了我们此前在欧洲和美国已有的区域，直接回应了客户希望 VictoriaMetrics Cloud 更贴近其亚洲基础设施与团队的需求
- 从 Prometheus、OpenTelemetry 集成到告警规则，以及对数十种工具的原生支持，看看这篇博文里集成有多简单
- 更令人兴奋的是：如果你在做日志相关工作，并且想为 Cloud 版 VictoriaLogs 的下一步贡献力量，可以通过告诉我们你的使用场景来帮我们定义未来
- 如果你已经是用户（或只是来探索的），请花一点时间分享你的想法，让我们从你的经验中学习
- nt 到集成和 API 使用

## 导读

我们很高兴地宣布 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/)推出新的 deployment 选项：用户现在可以在**亚太地区**启动 VictoriaMetrics deployment——具体来说是 AWS 的 **ap-southeast-1（新加坡）**！（全文分 3 个小节展开。）

---

这一新增补齐了我们此前在**欧洲**和**美国**已有的区域，直接回应了客户希望 VictoriaMetrics Cloud 更贴近其亚洲基础设施与团队的需求。简而言之，这意味着**更低的延迟和区域数据主权**。

![](https://victoriametrics.com/blog/cloud-new-region-ap-southeast-1/regions.webp)在 VictoriaMetrics Cloud 中选择区域

正如我们在 [2025 Q2 更新](https://victoriametrics.com/blog/q2-2025-whats-new-victoriametrics-cloud/)博文中已经预告的，这次新扩展紧随一系列新功能之后：Access Token 的增强多租户支持、新的 [MCP Server 集成](https://victoriametrics.com/blog/q2-2025-whats-new-victoriametrics-cloud/)，以及帮助你识别哪些 metrics 真正被使用的分析工具——让你做得更多的同时省得更多。

## 今天就试用

想看看实际效果？[注册 VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp)——无需信用卡——即可获得 **200 美元免费额度**，探索我们的全部功能。

想知道这些额度能做什么？从 Prometheus、OpenTelemetry 集成到告警规则，以及对数十种工具的原生支持，看看[这篇博文](https://victoriametrics.com/blog/integrations-made-easy-with-victoriametrics-cloud/)里集成有多简单。

## 帮我们塑造未来

你的反馈对我们非常有价值。
如果你已经是用户（或只是来探索的），请花一点时间[分享你的想法](https://forms.gle/ZCg5ajH8ovzvTUjE8)，让我们从你的经验中学习。

更令人兴奋的是：如果你在做**日志**相关工作，并且想为 Cloud 版 VictoriaLogs 的下一步贡献力量，可以通过[告诉我们你的使用场景](https://forms.gle/GVNkt2Bmu5qNCfqw5)来帮我们定义未来。

## 文档与支持

想快速上手？我们的[文档](https://docs.victoriametrics.com/victoriametrics-cloud/)会带你走完全部流程——从 deployment 到集成和 API 使用。

如果你需要在更多区域使用 VictoriaMetrics Cloud，[告诉我们](https://victoriametrics.com/contact-us)！

> 💡 **译注**：这里的区域（region）是云服务商的地理分区概念，例如 AWS 的 `ap-southeast-1` 指新加坡、`us-east-1` 指弗吉尼亚北部。选择区域会影响三件事：网络往返延迟（RTT）、跨区数据传输费用，以及数据驻留（data residency）合规要求。多区域部署通常意味着每个区域各自是一份独立的 VictoriaMetrics 实例，而不是一个跨区域集群。

下图示意区域选择对写入与查询延迟的影响：

```
   你的团队 / 基础设施                         VictoriaMetrics Cloud 区域
   ┌────────────────────┐       低延迟      ┌──────────────────────┐
   │ 亚太（新加坡、东京 │──────────────────▶│ ap-southeast-1 新加坡│  ← 本次新增
   │ 悉尼、孟买……）     │                   └──────────────────────┘
   └────────────────────┘
   ┌────────────────────┐                   ┌──────────────────────┐
   │ 欧洲（法兰克福、   │──────────────────▶│ 欧洲区域             │
   │ 伦敦……）           │                   └──────────────────────┘
   └────────────────────┘
   ┌────────────────────┐                   ┌──────────────────────┐
   │ 北美               │──────────────────▶│ 美国区域             │
   └────────────────────┘                   └──────────────────────┘
        就近选区域 ⇒ 更低 RTT、数据不出境、传输成本更低
```

感谢你成为社区的一员 🚀

---

## 总结

**关键结论**

- 这一新增补齐了我们此前在欧洲和美国已有的区域，直接回应了客户希望 VictoriaMetrics Cloud 更贴近其亚洲基础设施与团队的需求
- 从 Prometheus、OpenTelemetry 集成到告警规则，以及对数十种工具的原生支持，看看这篇博文里集成有多简单
- 更令人兴奋的是：如果你在做日志相关工作，并且想为 Cloud 版 VictoriaLogs 的下一步贡献力量，可以通过告诉我们你的使用场景来帮我们定义未来

**行文脉络**

- 今天就试用
- 帮我们塑造未来
- 文档与支持

*（本段由正文结构与核心要点自动整理。）*
