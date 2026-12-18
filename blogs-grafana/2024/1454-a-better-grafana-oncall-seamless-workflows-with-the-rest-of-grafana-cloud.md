# 更好的 Grafana OnCall：与 Grafana Cloud 其余部分无缝衔接的工作流

> 原文标题：A better Grafana OnCall: Seamless workflows with the rest of Grafana Cloud
> 原文链接：https://grafana.com/blog/a-better-grafana-oncall-seamless-workflows-with-the-rest-of-grafana-cloud/
> 发布日期：2024-03-30

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 改进文章其中之一，我们会重点讲一些工作流上的改动 —— 它们能减少重复劳动与上下文切换，让你更快地识别并响应事故
- 让「从通知到宣告」「从仪表盘与查询到事故协同」的转换更顺畅，减少上下文切换
- 随着这个「declare an incident」工作流现在覆盖了各个面板与 Grafana Explore，你和你的团队就能更容易地统一事故响应流程了
- 事故响应与管理（IRM）不是孤立发生的

## 导读

事故响应与管理（IRM）不是孤立发生的。你能否及时响应问题，很大程度上取决于你的 on-call 工程师能否把 IRM 工具与可观测性工具配合起来使用，从而弄清发生了什么变化、以及为什么。（全文分 5 个小节展开。）

---

这就是为什么我们对 Grafana OnCall 一项更强的收益感到兴奋：我们的 on-call 管理工具与你已经在用的 Grafana LGTM Stack 其余部分（日志用 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)、可视化用 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)、链路用 [Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)、指标用 [Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)）相集成。而近几个月，我们一直专注于在 Grafana OnCall、[Grafana IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 套件的其余部分，以及作为整体的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 之间打造无缝的工作流。

本文是我们关于 Grafana OnCall [一系列改进文章](https://grafana.com/blog/2023/08/31/a-better-grafana-oncall-web-based-scheduling-mobile-app-email-support/?pg=blog&plcmt=body-txt)[其中之一](https://grafana.com/blog/2023/09/18/a-better-grafana-oncall-delivering-on-features-for-users-at-scale/?pg=blog&plcmt=body-txt)，我们会重点讲一些工作流上的改动 —— 它们能减少重复劳动与上下文切换，让你更快地识别并响应事故。

## 从 Grafana OnCall 的告警组自动运行 Sift

现在，你可以把 [Sift](https://grafana.com/blog/2024/02/21/ai-powered-diagnostics-for-incident-response-new-sift-features-in-grafana-irm/?pg=a-better-grafana-oncall-seamless-workflows-with-the-rest-of-grafana-cloud&plcmt=in-text) —— 我们在 Grafana Cloud 里由机器学习驱动的诊断功能 —— 配置成每次新的 [Grafana OnCall 告警组](https://grafana.com/docs/oncall/latest/manage/mobile-app/alert-groups-feed/?pg=a-better-grafana-oncall-seamless-workflows-with-the-rest-of-grafana-cloud&plcmt=in-text)被创建时就运行。换句话说，自动诊断会附带在每一次新的寻呼上。Sift 会翻查与该告警组相关的日志、指标与链路，检查常见的故障模式，从而缩短团队理解「为什么被寻呼」所需的时间。

%3Aquality(90)%2F&w=3840&q=75)

你可以通过 Grafana OnCall 里新的 Sift outgoing webhook 获得这个收益。这个 webhook 让你能把一次 Sift 调查作为 on-call 升级链的一环触发，从而对每一个告警组都自动做一次调查。Sift 甚至会把结果回写到告警组的解决备注里，这样你还没确认告警，就能在 Slack 或 Grafana OnCall 里看到结果！

%3Aquality(90)%2F&w=3840&q=75)
> *注意：我们让从仪表盘运行 Sift 变得更简单了，也扩展了它会执行的检查类型。**[详见这里](https://grafana.com/blog/2024/02/21/ai-powered-diagnostics-for-incident-response-new-sift-features-in-grafana-irm/?pg=a-better-grafana-oncall-seamless-workflows-with-the-rest-of-grafana-cloud&plcmt=in-text)**。*

## 把 Grafana OnCall 添加为 Grafana Alerting 的 contact point

我们改进了 Grafana Alerting 里的 contact point 体验，让把 Grafana OnCall 接入 [Grafana Alerting](https://grafana.com/products/cloud/alerting/?pg=blog&plcmt=body-txt) 变得更简单。现在你能在 contact point UI 里看到各种 Grafana OnCall 集成，让团队配置更快。如下方截图所示，只要在 Grafana Alerting 左侧导航里进入 **Contact points**，点击 **+ Add contact point**，给这个 contact point 起个名字，然后在一个全新且令人兴奋的 Grafana OnCall 集成之间选择即可。如果你选的是已有 contact point，下拉菜单会自动填充可选内容。

%3Aquality(90)%2F&w=3840&q=75)

## 从 Grafana OnCall 轻松宣告事故

%3Aquality(90)%2F&w=3840&q=75)

现在你可以用 Grafana OnCall 在 Grafana Incident 里宣告事故，包括通过 Grafana OnCall 发出的 Slack 通知来宣告。Grafana OnCall 的告警组名称会自动用作事故名称。

我们会继续投入，让「从通知到宣告」「从仪表盘与查询到事故协同」的转换更顺畅，减少上下文切换。例如，你现在还可以从 Grafana 内的任何面板轻松宣告事故，缩短从调查到宣告的时间。

大多数时候，工程师在宣告事故之前会看多个仪表盘，有时还会跑几个查询。随着这个「declare an incident」工作流现在覆盖了各个面板与 Grafana Explore，你和你的团队就能更容易地统一事故响应流程了。

%3Aquality(90)%2F&w=3840&q=75)

## 通过 Grafana OnCall 轻松为事故添加响应者

你还可以[直接从活跃事故中通过 Grafana OnCall 寻呼用户或团队](https://grafana.com/blog/2023/12/13/easily-page-participants-to-accelerate-incident-response-in-grafana-irm/?pg=blog&plcmt=body-txt)。有了这个新功能，参与者能访问他们在整个 Grafana 中看到的同一份用户与团队列表，并通过同时使用 Grafana Incident 与 Grafana OnCall，更轻松地跨团队协同。

%3Aquality(90)%2F&w=3840&q=75)

下图把本文几个新工作流的串联关系画出来：

```
   告警触发（Grafana Alerting）
        │
        │ contact point 类型选 Grafana OnCall
        ▼
   ┌────────────────────────┐
   │ Grafana OnCall          │
   │  升级链 escalation chain │
   │   ① 寻呼 on-call        │
   │   ② Sift outgoing       │
   │      webhook ← 自动诊断  │
   │   ③ Slack 通知          │
   └───────┬────────────────┘
           │  告警组（alert group）
           ├──────────────────────────────┐
           │                              │
           ▼                              ▼
   ┌──────────────────┐          ┌─────────────────────┐
   │ Sift 调查结果     │          │ 一键宣告事故          │
   │ 回写解决备注      │          │ → Grafana Incident  │
   │ （Slack/OnCall    │          │   名字 = 告警组名     │
   │   里即可见）      │          │   ↓                  │
   └──────────────────┘          │ 从事故里再寻呼响应者   │
                                 │ （复用 OnCall 用户表） │
                                 └─────────────────────┘
```

整条链路的取向很明确：**让 on-call 工程师不必在 Slack、OnCall、Incident、仪表盘之间反复跳转**，诊断结果和事故操作都尽量出现在「他此刻已经在看的地方」。

> 💡 **译注**：几个概念。**Alert group** 是 Grafana OnCall 里对告警的聚合单位 —— 同一批相关告警会归到一个组里派发给人，而不是一条告警一次寻呼，这也是它能挂「自动诊断」「一键开事故」的前提。**Outgoing webhook** 与 **incoming webhook** 方向相反：incoming 是外部系统把告警送进 OnCall，outgoing 是 OnCall 在升级链的某个环节主动向外调用（这里是触发 Sift），所以它才能嵌进升级链当一步。**Contact point** 是 Grafana Alerting 的「通知出口」，一个 contact point 可以对应多个集成；把 OnCall 做成 contact point 之后，Grafana Alerting 与 OnCall 的告警就能共用同一套路由语义。注意 Sift 属于 Grafana Cloud 的能力，自建 Grafana OSS 里没有。

## 进一步了解 Grafana OnCall

以上只是 Grafana OnCall 近期改进的一部分。如果你想了解更多，可以看看我们的姊妹篇：我们在[用户体验](https://grafana.com/blog/2023/08/31/a-better-grafana-oncall-web-based-scheduling-mobile-app-email-support/?pg=blog&plcmt=body-txt)与[大规模运营](https://grafana.com/blog/2023/09/18/a-better-grafana-oncall-delivering-on-features-for-users-at-scale/?pg=blog&plcmt=body-txt)方面所做的改动。

你也可以查阅我们的文档获取更多信息，并观看我们的[《Incident management with Grafana IRM & SLOS in Grafana Cloud》](https://grafana.com/go/webinar/getting-started-with-grafana-incident-response-and-management-irm-and-slo/?pg=blog&plcmt=body-txt)网络研讨会，进一步了解 Grafana OnCall 以及更广泛的 Grafana IRM 产品。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路与仪表盘最简单的方式。我们最近为慷慨的永久免费套餐增加了新功能，包括三个用户可访问全部 Enterprise 插件。此外还有适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)* *！*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 改进文章其中之一，我们会重点讲一些工作流上的改动 —— 它们能减少重复劳动与上下文切换，让你更快地识别并响应事故
- 让「从通知到宣告」「从仪表盘与查询到事故协同」的转换更顺畅，减少上下文切换

**行文脉络**

- 从 Grafana OnCall 的告警组自动运行 Sift
- 把 Grafana OnCall 添加为 Grafana Alerting 的 contact point
- 从 Grafana OnCall 轻松宣告事故
- 通过 Grafana OnCall 轻松为事故添加响应者
- 进一步了解 Grafana OnCall

*（本段由正文结构与核心要点自动整理。）*
