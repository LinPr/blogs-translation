# Grafana Alerting 中的简化路由：简单、安全且强大

> 原文标题：Simplified routing in Grafana Alerting: Easy, secure, and powerful
> 原文链接：https://grafana.com/blog/simplified-routing-in-grafana-alerting-easy-secure-and-powerful/
> 发布日期：2024-04-03

---


## 核心要点

- 简化路由今天已对所有 Grafana Cloud 用户可用，并且在 Grafana 10.4 里默认启用（不过 feature toggle 依然存在，以防你想关掉它）
- %3Aquality(90)%2F&w=3840&q=75)
- 如下图所示，有一个实例被路由到带 cp1 的紫节点，另一个实例被送到了蓝节点 —— 后者我们用的是哈希
- 正如前面所暗示的，Grafana Alerting 引入了一套基于 notification policy 与 label 的树状路由方式
- 相比其他 IRM 方案，这提供了很多优势

## 导读

简化路由今天已对所有 Grafana Cloud 用户可用，并且在 Grafana 10.4 里默认启用（不过 feature toggle 依然存在，以防你想关掉它）；%3Aquality(90)%2F&w=3840&q=75)；如下图所示，有一个实例被路由到带 cp1 的紫节点，另一个实例被送到了蓝节点 —— 后者我们用的是哈希。全文分 4 个小节展开。

---

能力越大，随之而来的就越是…… 复杂度？

几年前我们推出 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=simplified-routing-in-grafana-alerting-easy-secure-and-powerful&plcmt=in-text) 时，它包含了一个强大的路由功能，团队可以用它把告警发送到不同的 contact point。遗憾的是，这个功能也带来了相当多的复杂度和一套陌生的 UX。这让许多用户没能用起来，但我们依然坚信它能帮到用户。所以我们很高兴地告诉你一个新功能 —— **简化路由（simplified routing）**，它保留了全部能力，同时把相应的复杂度抽象掉了。

本文会讲我们是怎么一路走到这儿的，并演示今天上手简化路由有多么容易。

## Notification policy：强大之处与问题所在

在进入新的简化路由之前，我们先看看底层有什么（以及多年来一直有什么）。正如前面所暗示的，Grafana Alerting 引入了一套基于 [notification policy](https://grafana.com/docs/grafana-cloud/alerting-and-irm/alerting/fundamentals/notifications/notification-policies/?pg=simplified-routing-in-grafana-alerting-easy-secure-and-powerful&plcmt=in-text) 与 label 的树状路由方式。你可以用这些 policy 把告警路由到不同的 receiver（email、Slack、Grafana OnCall 等），而当你在 notification policy 上加一个 label 时，你就能改变这条告警被投递到哪里。

相比其他 IRM 方案，这提供了很多优势。例如，假设你想改通知发送的位置。用其他工具，你得为每一个依赖该告警规则的服务器修改告警规则，这可能意味着成千上万次改动。但有了 notification policy，你只要加一个 label，剩下的交给 Grafana Alerting。

我们有用户非常喜欢这个功能（尤其是在熟稔 Prometheus 的人当中）。例如，如果你想给某个大客户提供「白手套」服务，只要为这个特定客户加一个嵌套 label，那么告警触发时就会被直接路由到一个专属服务台或更高层级的团队。这种动态路由非常强大，也让维护轻松了很多。

然而，这种方式对很多用户来说很让人困惑。许多人干脆完全绕过它，另一些人则发现自己把告警规则的 label 打错了，还不知道这些告警跑到哪儿去了。这显然不是我们想看到的，所以我们决定让动态告警路由更简单、更直观。

## 为什么你应该改用简化路由

好消息是，我们刚才谈到的那些能力一点都没少，只是被抽象掉了，这样你就不必操心它。现在你只要在 Grafana Alerting 里选定 contact point，我们就会在后台自动生成一条 policy。你依然可以修改 policy、设置 mute timing、更改分组等等 —— 你唯一失去的就是那些复杂度。

简化路由的另一个大好处是，它继承了告警规则的 RBAC，这让你对路由有了更强的控制。这也能帮你避免这样一种场景：别的团队的某个人误删了某条 policy，或者加了一条相冲突的 policy，然后你的通知突然就收不到了。你可以按团队或个人限制访问，只有具备 admin 身份的人才能修改这些设置。

> *注意：简化路由目前仅适用于 Grafana 托管的告警与 Grafana Alertmanager。对于其他 Alertmanager，你可以继续使用 notification policy。*

## 如何使用简化路由

简化路由今天已对所有 Grafana Cloud 用户可用，并且在 [Grafana 10.4](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-4/?pg=simplified-routing-in-grafana-alerting-easy-secure-and-powerful&plcmt=in-text) 里默认启用（不过 feature toggle 依然存在，以防你想关掉它）。

开始使用：在新版告警表单里进入 **Configure labels and notifications**，然后点击 **Select contact point**。

%3Aquality(90)%2F&w=3840&q=75)

接着，从你已有的选项里选择 contact point。你可以直接在这个表单里配置路由，所有通知都会直接路由到这个 contact point。其他什么都不用做。

如果你想新增一个 endpoint，点击下拉菜单旁边的 **View or create contact point** 链接。如果你有相应的 RBAC 权限，可以直接在那里创建新的 contact point。

%3Aquality(90)%2F&w=3840&q=75)

这里还有配置路由设置的选项，例如 mute timing、覆盖分组（override groups）或覆盖时间（override timings）。

%3Aquality(90)%2F&w=3840&q=75)

## 自动生成的 policy：仅 admin 用户可见

在简化路由里，告警会在策略树中的一个新节点下自动生成特殊 policy。这个新节点默认折叠，且只有 admin 能看到。

在这个新节点下，我们为每个 contact point 生成一条 policy。如果某条告警规则保存时使用了与默认不同的路由设置，我们会为该 contact point 生成一条新的嵌套 policy，名字里带上该告警规则路由设置的哈希。

%3Aquality(90)%2F&w=3840&q=75)

如下图所示，有一个实例被路由到带 **cp1** 的**紫节点**，另一个实例被送到了**蓝节点** —— 后者我们用的是哈希。

%3Aquality(90)%2F&w=3840&q=75)

再强调一次，这只对 admin 用户显示。

需要特别注意的是，所有这些自动生成的 policy 都是只读的。如果 admin 想改什么，必须回到告警表单里去更新那里的路由字段。

想进一步了解 Grafana Alerting，可以查看我们的[技术文档](https://grafana.com/docs/grafana/latest/alerting/?pg=simplified-routing-in-grafana-alerting-easy-secure-and-powerful&plcmt=in-text)以及其他[近期博客文章](https://grafana.com/tags/alerting/?pg=simplified-routing-in-grafana-alerting-easy-secure-and-powerful&plcmt=in-text)。

下图对比了传统 notification policy 与简化路由的差别：

```
  ── 传统方式：手写策略树 ──────────────────────────────

    ┌───────────────────────────────┐
    │ 默认策略（default policy）      │
    └───────────────┬───────────────┘
                    │ 匹配 label
        ┌───────────┴───────────┐
        ▼                       ▼
  team=platform            customer=vip
  → Slack #platform        → 白手套服务台
        │
        │ 再嵌套一层
        ▼
  severity=critical → PagerDuty

  使用者要自己设计树、自己保证 label 打对

  ── 简化路由：选 contact point 就行 ────────────────────

    ┌──────────────────────────────────────────┐
    │ 告警规则表单                                │
    │  Configure labels and notifications       │
    │   → Select contact point: [ Slack #ops ]  │
    │   （可选）mute timing / 分组 / 覆盖时间      │
    └────────────────────┬─────────────────────┘
                         │ 保存时自动生成
                         ▼
    ┌──────────────────────────────────────────┐
    │ 策略树里的自动节点（默认折叠，仅 admin 可见）│
    │   ├─ cp = Slack #ops        （只读）      │
    │   └─ cp = Slack #ops + hash （只读，非默认 │
    │                                 路由设置时）│
    └──────────────────────────────────────────┘
        想改？回到告警规则表单里改路由字段
```

两条路的最终产物是同一棵策略树，区别在于：前者把「设计树」的负担交给使用者，后者把它藏起来 —— 但代价是**这条路只能从告警规则表单走**，不能直接编辑树。

> 💡 **译注**：几个关键点。**Notification policy 与 contact point 是两个层次**：contact point 只说「往哪儿发」（一个出口配置），notification policy 说「什么告警、在什么条件下、发到哪个出口」，两者是多对一的关系，所以改出口位置只需改 label 而不动规则。**RBAC 继承**是简化路由在运维上的实质收益 —— 在多团队共用一个 Grafana 的组织里，策略树是全局共享资源，一条误删会静默影响所有人的通知，而这个故障最难发现，因为「没有告警」和「告警被丢掉了」看起来一样。**哈希命名的嵌套 policy** 是因为同一 contact point 可能对应多组不同路由设置，用设置内容的哈希做区分，保证幂等且不会互相覆盖。最后注意范围限制：Grafana 托管的告警 + Grafana Alertmanager 才支持，如果你把告警转发到外部 Prometheus Alertmanager，那还得继续用 notification policy。

---

## 总结

**关键结论**

- 简化路由今天已对所有 Grafana Cloud 用户可用，并且在 Grafana 10.4 里默认启用（不过 feature toggle 依然存在，以防你想关掉它）
- %3Aquality(90)%2F&w=3840&q=75)
- 如下图所示，有一个实例被路由到带 cp1 的紫节点，另一个实例被送到了蓝节点 —— 后者我们用的是哈希

**行文脉络**

- Notification policy：强大之处与问题所在
- 为什么你应该改用简化路由
- 如何使用简化路由
- 自动生成的 policy：仅 admin 用户可见

*（本段由正文结构与核心要点自动整理。）*
