# 发布 Sift：在 Grafana Cloud 中自动执行系统检查，加速事故响应

> 原文标题：Announcing Sift: automated system checks for faster incident response times in Grafana Cloud
> 原文链接：https://grafana.com/blog/announcing-sift-automated-system-checks-for-faster-incident-response-times-in-grafana-cloud/
> 发布日期：2023-09-15

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- Grafana Incident通过提供一个跨团队沟通的中心枢纽来协助协作，并与你已经在用的工具无缝集成，例如 Slack 或 Microsoft Teams
- 借助 Sift 提供的信息，你可以更快、更高效地抵达问题根因并解决它
- Sift 发现了 SSL 错误日志的增加，并把这项自动检查作为建议呈现给调查该事故的团队
- Sift 的吵闹邻居检查帮助团队快速定位了这个问题，团队得以优化启动流程，并更智能地调度实例，从而在之后避免争抢

## 导读

面对事故时，有两件事需要你立刻投入精力：事故调查本身，以及解决问题所需的跨职能协作。（全文分 4 个小节展开。）

---

[Grafana Incident](https://grafana.com/products/cloud/incident/?pg=blog&plcmt=body-txt)通过提供一个跨团队沟通的中心枢纽来协助协作，并与你已经在用的工具无缝集成，例如 Slack 或 [Microsoft Teams](https://grafana.com/blog/2023/08/30/how-to-configure-grafana-incident-with-microsoft-teams/?pg=blog&plcmt=body-txt)。但如何才能最好地利用 telemetry 数据来调试应用、让系统重新上线？

在 Grafana Labs，我们理解 on-call 的挑战，因为我们也经历过那些肾上腺素飙升的时刻。我们也乐于寻找更聪明的方案让工程师的日子好过一点，尤其是在事故响应管理（incident response management）这件事上。这就是我们兴奋地推出 [Sift](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/manage/sift/?pg=blog&plcmt=body-txt) 的原因 —— 这是一项目前在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中处于 public preview 的功能，它会执行一组自动化的系统检查，把 Kubernetes 环境中的潜在问题呈现出来。借助 Sift 提供的信息，你可以更快、更高效地抵达问题根因并解决它。

## 认识 Sift：你值得信赖的 IRM 助手

Sift 是 Grafana Cloud 中 [Grafana Incident & Response Management](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt)（IRM）套件里的一项诊断功能，由 [Grafana Machine Learning](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/?pg=blog&plcmt=body-txt) 驱动。

Sift 还与 Grafana LGTM 技术栈（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）深度集成。它知道去哪里找你的指标、日志和 trace，也知道在最常见的各类事故中该找什么模式。

有了这些信息，Sift 把事故调查中一些例行的部分自动化了，例如发现错误日志数量上升，或者识别出可能与问题相关的近期服务部署。它还能显示服务器是否过载或缺内存。它就像多了一双眼睛，在你专注于解决问题时帮你补齐上下文。

%3Aquality(90)%2F&w=3840&q=75)

## Sift 如何定位事故根因

Sift 通过以下几项定制检查开展调查，从而给出 Kubernetes 基础设施的全景视图。

- **错误模式日志。**这项检查搜索你的错误日志，解读那些往往处在事故核心的模式。通过把相似的日志行分组、并突出显示活动量突然飙升的组，Sift 把你引向需要立刻关注的地方。
- **Kube 崩溃。**Kubernetes 容器有时会意外终止。Sift 深入查看 Kubernetes 指标以检测近期的容器崩溃，并给出这些崩溃的根因洞察 —— 无论是应用错误还是 OOM 终止。
- **吵闹邻居（Noisy neighbors）。**Sift 用节点指标识别可能引发高延迟与性能问题的过载主机。它还会分析这些主机上的 pod，找出资源使用超出应有水平的那些。
- **近期部署。**Kubernetes workload 的变更有时会触发事故。Sift 会主动跟踪近期更新的 workload，把被修改、更新或做过任何调整的服务标出来。
- **资源争抢。**CPU throttling 会导致难以定位的应用性能下降。Sift 关注那些因 limit 而遭遇显著 CPU throttling 的容器。此外，如果你的网络有问题，Sift 也会盯住丢包。
- **慢请求。**Sift 查询 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=announcing-sift-automated-system-checks-for-faster-incident-response-times-in-grafana-cloud&plcmt=in-text)中的分布式 trace 数据，找出耗时超过设定阈值（默认：3 秒）的请求。这项检查帮你发现系统性能瓶颈，让你了解任何潜在的效率问题。

我们在 Grafana Labs 的内部集群里运行 Sift 已有一年，它在事故期间呈现出了有价值的洞察。近期一次事故涉及我们生产系统中 [CertMagic](https://github.com/caddyserver/certmagic) 的一个 bug —— 由于自定义域名的证书续期失败，我们的网关崩溃了。Sift 发现了 SSL 错误日志的增加，并把这项自动检查作为建议呈现给调查该事故的团队。

%3Aquality(90)%2F&w=3840&q=75)

另一个例子是 Sift 帮助了我们的 Grafana-as-a-Service 团队。在 Grafana Cloud 中，Grafana 升级时会有数百个实例同时启动，从而产生资源争抢。Sift 的吵闹邻居检查帮助团队快速定位了这个问题，团队得以优化启动流程，并更智能地调度实例，从而在之后避免争抢。

## 如何用 Sift 辅助你的调查

在使用 Grafana IRM 时，Sift 会在某些情形下自动触发。换句话说，当你从 Grafana 告警或 Grafana OnCall 告警组中声明一起事故，且存在相关 Kubernetes 数据时，Sift 会自动运行。当你把看板加入 Grafana Incident 时间线且存在相关 Kubernetes 数据时，它也会自动触发。

你也可以手动运行 Sift：进入事故时间线右侧栏的 **Suggestions** 区块，点击 **Start Sift investigation**。手动输入你服务对应的 `cluster` 与 `namespace`，即可启动一次专门针对该事故的 Sift 调查。

一旦 Sift 识别出任何相关结果，它会在 **Suggestions** 下方的侧栏填充可点击链接。这些链接会带你到该检查的详细信息。之后你可以把建议加入事故时间线，或者在判断其无关后移除。

下图示意 Sift 的触发与输出路径：

```
   触发方式                         Sift 执行的检查            输出
   ────────────────────────────────────────────────────────────────
   自动：声明事故（Grafana 告警 /      ┌─ error pattern logs       │
         OnCall 告警组）                ├─ kube crashes             │
   自动：把看板加入事故时间线           ├─ noisy neighbors          ├─▶ Suggestions
   手动：Suggestions →                 ├─ recent deployments       │   侧栏可点击链接
        Start Sift investigation       ├─ resource contention      │   → 加入/移除时间线
        （填 cluster + namespace）      └─ slow requests            │
```

无论自动还是手动，Sift 的产出都是一组可点击的建议条目 —— 它不替你下结论，而是把值得看的证据摆到你面前。

## Sift 在 Grafana Incident 中的下一步

目前，Sift 仅在 Grafana Cloud 中可用，且主要聚焦 Kubernetes 环境。但我们计划扩展其能力，让 Sift 更加通用、更易使用 —— 包括增加更多系统检查，以及提供在 Grafana IRM 工作流之外使用 Sift 的新方式。

我们邀请你今天就来试试 Sift。把它接入你的事故响应工具箱，并和我们一起持续改进这项有价值的资源。我们很期待看到 Sift 如何为你解决问题提供助力。

想了解更多，请查阅我们的 [Sift 文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/manage/sift/?pg=blog&plcmt=body-txt)，也可以在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=announcing-sift-automated-system-checks-for-faster-incident-response-times-in-grafana-cloud&plcmt=in-text) 的 #grafana-incident 频道联系团队。

> 💡 **译注**：IRM（Incident & Response Management）是 Grafana Cloud 中面向事故管理的一组产品，包含 Grafana Incident（事故协作）、Grafana OnCall（值班轮转与告警升级）、Grafana SLO 等。Sift 属于其中的诊断能力，注意它只在 Grafana Cloud 提供，Grafana OSS 与 Grafana Enterprise 中都没有。

*如果你还没用上 Grafana Cloud —— 开始做可观测性最省事的方式 —— 现在就可以[注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，享受不限量的 metrics、logs、traces 和用户数、长期保留，以及全部 Enterprise 插件。*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- Grafana Incident通过提供一个跨团队沟通的中心枢纽来协助协作，并与你已经在用的工具无缝集成，例如 Slack 或 Microsoft Teams
- 借助 Sift 提供的信息，你可以更快、更高效地抵达问题根因并解决它

**行文脉络**

- 认识 Sift：你值得信赖的 IRM 助手
- Sift 如何定位事故根因
- 如何用 Sift 辅助你的调查
- Sift 在 Grafana Incident 中的下一步

*（本段由正文结构与核心要点自动整理。）*
