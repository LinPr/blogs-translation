# Grafana Cloud k6：新特性与未来计划

> 原文标题：Grafana Cloud k6: What’s new and what’s next?
> 原文链接：https://grafana.com/blog/grafana-cloud-k6-whats-new-and-whats-next/
> 发布日期：2023-05-26

---


## 核心要点

- 「有时我觉得人们在可观测性与测试之间制造了一种虚假的对立，」Grafana k6 开发者布道师 Nicole van der Hoeven 说
- 』」她指出，现在有了 Grafana Cloud k6，「你不必二选一」
- 你也可以在这里观看这期「Office Hours」中 Grafana Cloud k6 的完整演示
- 对于我们的合同客户，他们用虚拟用户小时购买 k6 已经一年多了，大多数人都很喜欢
- 现在有了 Grafana Cloud k6，我们把同样的结构带到了自助服务上

## 导读

为了确保尽可能好的最终用户体验，工程团队必须能无缝地从性能测试过渡到问题定位，打通这两者之间存在的任何孤岛。

---

这正是今年早些时候 Grafana Labs [发布 Grafana Cloud k6](https://grafana.com/blog/2023/03/21/grafana-cloud-k6-performance-testing-announcement/?pg=blog&plcmt=body-txt) 的原因：这是一个统一平台，把 Grafana k6 的性能测试体验原生集成进 Grafana Cloud。

在[最近一期「k6 Office Hours」](https://www.youtube.com/watch?v=oIBNIsZaN_8&list=PLJdv3RhAQXNE1TFXn2pp9h_Ul1q_kJrEZ&index=2)中——这是一档每周五直播的节目，讨论如何用性能测试提升应用的可靠性与可观测性——Grafana k6 团队深入介绍了 Grafana Cloud k6 的细节，包括它的功能集与对用户的整体价值。

「有时我觉得人们在可观测性与测试之间制造了一种虚假的对立，」Grafana k6 开发者布道师 Nicole van der Hoeven 说。「人们会想：『我为什么要跑性能测试？我把所有东西都插桩、盯着生产环境不就行了，根本不需要跑测试。』」她指出，现在有了 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt)，「你不必二选一」。

> 💡 **译注**：这期对谈反复出现的一个概念是 **VUH（Virtual User Hours，虚拟用户小时）**。它是 k6 云服务的计量单位：一个虚拟用户跑满一小时计 1 VUH。比如 200 个 VU 跑 30 分钟，就是 100 VUH。按 VUH 计价的好处是：你不需要再提前一年预测「我要跑 3000 次测试、每次多少 VU、每次多长时间」，而是只关心「这个月我总共需要多少 VU 时间」，跑多跑少都能自适应。Grafana Cloud 免费额度是每月 500 VUH。

请看下面摘自这期「Office Hours」的节选——同场还有 Grafana k6 高级产品经理 Mark Meier 与 Grafana k6 前端负责人 Simon Legander——进一步了解 Grafana Cloud k6 以及这个平台的下一步。*（注：在收购之前使用 k6 Cloud 应用的客户，将在此后某个时间迁移到 Grafana Cloud k6。）*

你也可以在这里观看这期「Office Hours」中 Grafana Cloud k6 的完整演示：

*注：以下节选经过编辑，以保证篇幅与清晰度。*

**Nicole：老版 k6 Cloud 应用与 Grafana Cloud k6 有什么区别？**

**Simon：** Grafana 里有的一些东西，会取代 k6 Cloud（也就是 [app.k6.io](http://app.k6.io)）里的对应功能。举个例子，在 k6 Cloud 的测试结果里，你可以跳进一个叫 **analysis tab** 的标签页。它是给用户绘制并可视化测试所生成指标的画布，本质上就像一个 Grafana 仪表盘。显然我们没法在 Grafana 里塞一个嵌入式仪表盘进去。所以我们在 Grafana Cloud k6 里改成了：允许用户从 Grafana Explore 查询测试指标。另外，你打开 Grafana Cloud k6 会看到每张图上都有一个省略号（kebab）菜单，点开它会有 Explore 选项。这样你就能快速跳到 Explore，查看这次测试运行产生的指标，还能引入你感兴趣的其他指标——比如你在测试脚本里定义的自定义指标。你可以在这里分屏，把测试数据与可观测性数据做关联，这非常强大。之后你还可以把它保存下来，渲染进仪表盘。

**Nicole：能谈谈 Grafana Cloud 免费方案包含什么吗？**

**Mark：** 在 Grafana Cloud 的永久免费额度里，我们提供 500 个虚拟用户小时（VUH），你每个月都能用，想怎么用都行。如果你有个小项目——或者你刚开始用 k6、团队里只有你一个人、想快速搭个测试——这就是最理想的起步方式。你能拿到 Grafana Cloud k6 的全部主要功能，这些额度也够你跑出一些实际价值。

**Nicole：虚拟用户小时到底是什么？**

**Mark：** 在 k6 Cloud 应用上，我们过去是按测试运行次数来卖的，很多客户很难适应这种模式，他们得说：「我要预测整年的用量，我们会跑 3000 次测试，每次到一定数量的虚拟用户、跑一定时长。」我们发现，客户在 1 月 1 日想的，可能到 4 月 1 日或 7 月 1 日就完全不一样了。然后他们又回来找我们说需要改。这推动了我们去改变这套[定价模型]，因为我们想对客户更灵活。于是我们就落到了虚拟用户小时上。

对于我们的合同客户，他们用虚拟用户小时购买 k6 已经一年多了，大多数人都很喜欢。它很灵活，省掉了大量额外的推算。现在有了 Grafana Cloud k6，我们把同样的结构带到了自助服务上。理解虚拟用户小时最简单的方式是：它是一个虚拟用户跑满一小时的任意部分。

**Nicole：老版 k6 Cloud 应用将来会怎样？**

**Mark：** 我们会继续维护它，已经在用的客户可以继续用。我们目前没有把用户迁移[到 Grafana Cloud k6]的时间表。我们会谨慎处理这件事，因为不想打断人们的工作流和习惯，那样很痛苦。我已经听到有人说他们有兴趣迁到 Grafana Cloud，这很棒。所以我们可能先和其中几位合作，看看迁移会长什么样。等我们有了用户如何迁移的具体细节，就会把这些都安排好。

**Nicole：有没有什么具体功能是你们想加到 Grafana Cloud k6 的？**

**Simon：** 我们会引入按你自定义的间隔调度测试运行的能力。我们还会解锁从 Grafana Explore 查询[其他类型]测试数据的能力——也就是能从 Grafana Explore 查询执行日志，并在仪表盘里展示其他类型的测试数据，比如列出你的阈值。目前我们支持的只有时序数据展示。还有什么？通知系统，以及当测试因状态而失败或中止时，能发出邮件、Slack 消息或任何类型的 webhook 集成。

**Nicole：k6 的未来还有什么？**

**Mark：** 现在有很多关注与讨论，都是关于我们如何更好地与其他 Grafana 产品协作。与 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 的集成大概是今年晚些时候你会看到的最接近的一件事。但除此之外还要和其他团队协作。我们还能做什么？我们如何把人们使用其他 Grafana 产品的方式与 k6 结合起来？关键在于找到新颖的方式来呈现数据、给用户带来价值。

下图示意 Grafana Cloud k6 与传统「测试 / 观测」两套体系的分野被打破之处：

```
   传统做法（两座孤岛）
   ┌──────────────┐        ┌──────────────────┐
   │ k6 测试结果  │   ✕    │ 生产可观测性数据 │
   │ 独立控制台   │        │ Metrics/Logs/    │
   └──────────────┘        │ Traces           │
                           └──────────────────┘
   结果对不上、时间轴对不齐、只能靠人肉猜

   Grafana Cloud k6（同一平面）
   ┌─────────────────────────────────────────────────────┐
   │  k6 脚本执行 ──▶ 测试指标（含自定义指标）           │
   │                        │                            │
   │                        ▼                            │
   │            Grafana Explore（分屏、可关联）           │
   │              ▲                    ▲                 │
   │              │                    │                 │
   │      生产 Metrics/Logs/Traces ────┘                 │
   │                        │                            │
   │                        ▼                            │
   │        保存为 Dashboard / 阈值判定 / 通知            │
   └─────────────────────────────────────────────────────┘
```

关键在 Explore：测试数据与生产数据在同一查询界面里对齐时间轴，才能回答「刚才那次压测到底在链路上引发了什么」。

*上手 Grafana Cloud k6 与性能测试最简单的方式就是使用 Grafana Cloud。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *现在就[免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 「有时我觉得人们在可观测性与测试之间制造了一种虚假的对立，」Grafana k6 开发者布道师 Nicole van der Hoeven 说
- 』」她指出，现在有了 Grafana Cloud k6，「你不必二选一」
- 你也可以在这里观看这期「Office Hours」中 Grafana Cloud k6 的完整演示

*（本段由正文结构与核心要点自动整理。）*
