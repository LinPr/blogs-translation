# 用 Grafana Cloud IRM 的新特性定制你的事件响应流程

> 原文标题：Customize your incident response with new features in Grafana Cloud IRM
> 原文链接：https://grafana.com/blog/customize-your-incident-response-with-new-features-in-grafana-cloud-irm/
> 发布日期：2025-05-21

---


## 核心要点

- 以前，OnCall 与 Incident 中的标签不一定一致，而这次更新把两者统一了起来，并提供了更好的 UI 来跨插件管理标签设置
- 所以你需要 IRM 工具提供灵活性
- 标签提供了一种结构化的方式，用来在 Grafana Cloud IRM 中分类、路由与管理你的集成与告警组
- 无论你在哪工作、如何工作，故障发生时我们都有同一个目标：有效、高效、尽可能快地解决它
- 然而，达成这个目标的方式并不总是相同

## 导读

无论你在哪工作、如何工作，故障发生时我们都有同一个目标：有效、高效、尽可能快地解决它。然而，达成这个目标的方式并不总是相同。（全文分 2 个小节展开。）

---

我们理解不同组织的运作方式各异，所以你需要 IRM 工具提供灵活性。这正是我们设计 [Grafana Cloud IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 的思路——让你能把它嵌入现有的故障响应流程，而不是强迫你接受一套不考虑具体需求的规定式做法。

本文中，我们会带你过一遍近期的一些更新，它们能帮你定制 Grafana Cloud IRM 配置，并更好地控制谁能进入新的故障 channel。

## 按需定制 Grafana Cloud IRM 的新方式

今年早些时候我们[发布了 Grafana Cloud IRM](https://grafana.com/blog/2025/03/11/oncall-management-incident-response-grafana-cloud-irm/?pg=customize-your-incident-response-with-new-features-in-grafana-cloud-irm&plcmt=in-text)，把 Grafana OnCall 与 Grafana Incident 合并为 Grafana Cloud 中的一个统一应用。这一变化让 Incident 与 OnCall 之间有了更一致的用户体验——当你试图理解系统的复杂性并解决潜在问题时，这很重要。

现在，我们加入了以下新特性，帮你进一步定制团队与该应用的交互方式。

### 自定义故障状态

你现在对故障的状态或阶段有了更细粒度的控制。以前，状态选项只有 "Active" 与 "Resolved"，但**活跃**可以有很多不同含义。现在，类似于[自定义严重级别](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/configure/incident-settings/?pg=blog&plcmt=body-txt#incident-severities)，你可以创建自己的状态选项集合，例如 "Identified" 或 "Mitigated"。

这能帮你定义一套更明确的故障响应阶段，以契合组织需求。它也让所有相关方（向上与向下）对正在发生什么有更好的可见性。对拥有多个团队与个人、故障发生时需要保持知情的大型组织来说，这一点尤为重要。

### 自定义元数据字段

想弄清楚哪个团队参与了某次故障？或者哪些服务受影响？用[自定义元数据字段](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/configure/incident-settings/custom-fields/?pg=blog&plcmt=body-txt)，你就能做到。例如，你可以加一个开放式文本字段，让用户填写关于故障的备注；也可以加一个多选文本字段，用来填写涉及的各个团队。

这对故障后的复盘评估尤其有用。而且由于你可以把自定义字段设为"宣告或解决故障时必填"，就能确保相关数据在被淹没于混乱之前都被采集下来。

### 新的故障标签能力

标签提供了一种结构化的方式，用来在 Grafana Cloud IRM 中分类、路由与管理你的集成与告警组。通过应用[标签](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/configure/incident-settings/incident-labels/?pg=blog&plcmt=body-txt)，你可以优化响应工作流、改善告警路由，并获得对服务关系的更好可见性。

以前，OnCall 与 Incident 中的标签不一定一致，而这次更新把两者统一了起来，并提供了更好的 UI 来跨插件管理标签设置。

要启用刚才提到的任何特性，只需进入 **IRM** > **Settings** > **Incident**，导航到相应字段添加或更新定制即可。详见[我们的文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/configure/incident-settings/?pg=blog&plcmt=body-txt)。

## 宣告私有故障

如果你在软件中发现了漏洞，最不需要的就是有人在公司 Slack 线程里看到它，并在修好之前试图利用它。在这类情况下，你需要把故障锁定在组织内一小群相关方之间。

要在 Grafana Cloud IRM 中做到这一点，你现在可以宣告[私有故障](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/use/incident-management/private-incidents/?pg=blog&plcmt=body-txt)，从一开始就限制谁能访问这些信息。做法是在 Incident access 选项中选择 "Private"，应用会在 Slack 中创建一个新的私有 channel 来宣告故障，并按"需要知情"原则拉人进来。之后你可以按需添加人员，从而更紧地控制谁能监控故障状态。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*！*

---

下图示意一次故障从宣告到关闭时的可定制点：

```
 告警触发
    │
    ▼
┌──────────────────────────────────────────────────────────────┐
│ 宣告故障（Declare incident）                                 │
│  ├─ Incident access: Public / Private  ← 新：私有故障         │
│  │    └─ Private → 新建 Slack 私有 channel，按需拉人          │
│  ├─ Severity: 内置级别 / 自定义严重级别                       │
│  └─ 自定义元数据字段（可设为必填，否则无法宣告）              │
└───────────────────────────┬──────────────────────────────────┘
                            ▼
┌──────────────────────────────────────────────────────────────┐
│ 响应过程                                                     │
│  ├─ 状态流转：Active ──▶ Identified ──▶ Mitigated ──▶ Resolved│
│  │            （新：除 Active/Resolved 外均可自定义）          │
│  ├─ 标签：统一 OnCall + Incident 的标签体系 → 影响路由        │
│  └─ 相关方可见性（向上/向下汇报）                             │
└───────────────────────────┬──────────────────────────────────┘
                            ▼
┌──────────────────────────────────────────────────────────────┐
│ 解决与复盘                                                   │
│  └─ 元数据字段已在前置阶段强制采集 → 复盘时数据完整           │
└──────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：自定义状态这件事看似只是改个名字，实质是把 IRM 从"两态开关"变成"**阶段机**"。真实故障里 `Active` 期间可能横跨"已定位""已缓解""正在验证"几个阶段，对外汇报口径完全不同。把它显式建模后，跨团队的同步成本会显著下降——这也是文中强调"向上向下的可见性"的原因。

> 💡 **译注**：私有故障的机制值得注意：它不是"事后隐藏"，而是**从一开始就不在公共 channel 里**。安全类事件的信息扩散是不可逆的——一旦消息进了公司大群、被人截图或转发，就收不回来了。所以这里的设计要点是"创建即私有"，而不是"创建后再收紧"。

> 💡 **译注**：自定义字段设为必填是个小小的流程杠杆。复盘最常缺的恰恰是"哪个团队/哪个服务"这类事后难追溯的信息；把采集动作绑在宣告与解决这两个必发生的时刻，比事后追着人问有效得多。副作用是宣告会变慢，所以字段不宜设太多，三五个关键项足够。

---

## 总结

**关键结论**

- 以前，OnCall 与 Incident 中的标签不一定一致，而这次更新把两者统一了起来，并提供了更好的 UI 来跨插件管理标签设置
- 所以你需要 IRM 工具提供灵活性
- 标签提供了一种结构化的方式，用来在 Grafana Cloud IRM 中分类、路由与管理你的集成与告警组

**行文脉络**

- 按需定制 Grafana Cloud IRM 的新方式
- 宣告私有故障

*（本段由正文结构与核心要点自动整理。）*
