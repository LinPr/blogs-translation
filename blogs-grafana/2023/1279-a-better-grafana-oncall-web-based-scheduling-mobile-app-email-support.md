# 更好的 Grafana OnCall：Web 排班、移动应用、邮件支持

> 原文标题：A better Grafana OnCall: web-based scheduling, mobile app, email support
> 原文链接：https://grafana.com/blog/a-better-grafana-oncall-web-based-scheduling-mobile-app-email-support/
> 发布日期：2023-09-01

---


## 核心要点

- 这些只是我们根据你的反馈对排班 UI 所做的 100 多项 UI 与性能改进中的一部分
- 但这并不意味着值班必须是一大团焦虑与疲惫
- 对希望减少值班恐惧的团队来说，一部分要靠文化与流程，另一部分则要靠给团队配上合适的工具——这就是 Grafana OnCall 的用武之地
- 此外还有排班质量评分（schedule quality scoring），帮助避免典型的值班排班问题，比如某个值班人负载过重
- 另外，我们现在提供基于 Web、iCalendar 与 Terraform 的排班编辑方式

## 导读

真的有人喜欢值班（on-call）吗？那种「不知道会出什么事」的悬着的恐惧？以及所有事情真的都出问题时，半夜响起的警报？（全文分 4 个小节展开。）

---

当然没有！但这并不意味着值班必须是一大团焦虑与疲惫。这是 Grafana Labs 非常在意的事，因为我们大多数工程师都参与值班。

对希望减少值班恐惧的团队来说，一部分要靠文化与流程，另一部分则要靠给团队配上合适的工具——这就是 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=blog&plcmt=body-txt) 的用武之地。

过去一年，我们对 Grafana OnCall 做了几十项重大改动——包括 OSS 版与 Grafana Cloud 中的版本——以改进体验与功能。这篇博客是「这些升级」系列的第一篇，我们会聚焦今年加入的三个被要求最多的特性：原生移动应用、基于 Web 的排班编辑，以及邮件通知。

## 基于 Web 的排班 UI

能轻松创建与编辑值班排班，对任何值班应用都至关重要，所以我们加了一个 Web UI 来帮助管理排班。我们的 Web UI 里有些不错的小设计，包括可视化团队成员所在的时区，这样无论队友在哪，都更容易排出合理的班次。

此外还有排班质量评分（schedule quality scoring），帮助避免典型的值班排班问题，比如某个值班人负载过重。另外，我们现在提供[基于 Web、iCalendar 与 Terraform](https://registry.terraform.io/providers/grafana/grafana/latest/docs/resources/oncall_on_call_shift) 的排班编辑方式。

这些只是我们根据你的反馈对排班 UI 所做的 100 多项 UI 与性能改进中的一部分。（谢谢你们！）现在排班编辑器准确得多，消除了不一致与用户错误，即便对分布式团队也能提供可预测、可理解的班次表。看下面的视频了解实际效果。

## 原生移动应用

我们最近发布了原生 iOS 与 Android 应用，它能覆盖设备的勿扰（do-not-disturb）模式，并有一大批通知设置可选，让手机上的值班管理更轻松、更直观。你现在可以直接在设备上确认（acknowledge）、解决（resolve）与管理你的告警呼叫（page）。

无论你用的是 OSS 版还是 Grafana Cloud 托管版，移动应用都与 Grafana OnCall 完整集成。你还可以自定义通知策略，定义何时、以何种方式接收事故告警。更多内容见我们[关于该应用的深度博客](https://grafana.com/blog/2023/06/12/on-call-management-on-the-go-introducing-the-grafana-oncall-mobile-app/?pg=blog&plcmt=body-txt)。

## 邮件支持

你现在可以用 Grafana OnCall 通过邮件投递通知与[消费告警](https://grafana.com/docs/oncall/latest/integrations/inbound-email/?pg=a-better-grafana-oncall-web-based-scheduling-mobile-app-email-support&plcmt=in-text)！Grafana OnCall 此前已支持通过 SMS、Slack、Teams 等方式做这些事，所以这次是在我们努力适配团队各种沟通方式时，又加了一层灵活性。当然，这对重度依赖邮件的组织尤其有用：用户可以把邮件纳入日常工作流，不必为了收发通知而在应用之间来回跳。

只需导航到 **Integrations** 标签，点击 **+ New integration to receive alerts**，从可用集成列表里选择 **Inbound Email**，即可从邮件消费告警。

而如果你想通过邮件投递通知，可以用我们强大的模板工具轻松配置邮件的标题与正文。如果你的监控系统集成能力有限，或者你想把 OnCall 用于其他场景（比如服务台 service desk），这会极其有用。

> 💡 **译注**：这篇里最值得展开的其实是一句不起眼的话：**「能覆盖设备的勿扰模式（override do-not-disturb）」**。这看起来只是个权限申请，实际上它决定了整个值班工具链在凌晨三点是否有效。
>
> 现代手机的勿扰/专注模式默认会**静音所有通知**，而用户打开勿扰恰恰是为了睡觉——也就是值班场景最常见的时间窗。于是产生了一个结构性矛盾：
>
> ```
>   一份告警的生命周期（夜间）
>
>   01:12  监控判定异常
>            │
>            ▼
>   01:12  OnCall 判定该值班 → 生成 page
>            │
>            ▼
>   01:12  推送到手机
>            │
>            ▼
>   ┌────────────────────────────────────────┐
>   │  手机系统层：勿扰模式（Do Not Disturb） │  ◀── 分界线
>   │                                          │
>   │  ▸ 普通应用通知 → 静音，进通知中心        │
>   │  ▸ 白名单/关键告警 → 允许响铃            │
>   └────────────────────────────────────────┘
>            │
>            ▼
>   01:12  值班人被叫醒 ← 或者永远不被叫醒
> ```
>
> 关键在最后一步：**如果这个应用没有拿到「穿透勿扰」的资格，整个告警链路前面做得再好，最终也只是安静地躺进了通知中心**。第二天早上你会看到一条「01:12 严重告警」，而这条告警已经过时了 8 小时。
>
> 这也是为什么移动端值班应用必须拿到系统级特殊权限（Android 的通知渠道重要性 / iOS 的关键警报），而这通常需要用户在系统设置里显式授予、并且在应用里做引导。它不是一个「功能」，而是一个**前置条件**：
>
> | 层级 | 谁负责 | 失败的表现 |
> |------|-------|-----------|
> | 告警产生 | 监控系统 | 没有告警（另一个问题） |
> | 路由到正确的人 | OnCall 排班 | 打给了不值班的人 |
> | 送达设备 | 推送通道 | 通知延迟、丢失 |
> | **穿透勿扰** | **系统权限** | **静默，看起来一切正常** |
>
> 最后一行之所以最危险，是因为它**不报错**。排班上有人、告警发出了、通知也「投递成功」了，监控面板上全是绿的——只是没人被叫醒。这类故障无法从工具侧发现，只能靠「定期做一次真实的告警演练，确认凌晨真的会响」来验证。
>
> 顺带说另一个容易被忽略的改进：**排班质量评分**。多人轮值排班最容易出的问题不是「没人」，而是「某人被排得太密」——这在表格里看不出来，因为每个人确实都在名单里，只是某个人连续承担了大部分夜间时段。把「负载是否均衡」变成一个可计算的分数，等于把一类靠人肉复盘才能发现的问题变成了排班时就能看到的提示。
>
> 三种排班编辑方式（Web / iCalendar / Terraform）也值得对比一下，它们对应三种不同的组织成熟度：
>
> | 方式 | 适合谁 | 好处 | 局限 |
> |------|-------|------|------|
> | Web UI | 小团队、临时调整 | 直观、可视化时区 | 变更无版本记录 |
> | iCalendar | 已有日历工作流的团队 | 与现有日历同步、员工熟悉 | 语义映射会丢失细节（如 severity 路由） |
> | Terraform | 平台/SRE 团队 | 可评审、可回滚、多团队统一 | 改一次要走 PR，不适合紧急调整 |
>
> 三者并存的意义在于：**排班既是「人」的事，也是「基础设施」的事**。把它只能手工改，就没办法在组织扩张时保持一致；只能代码改，就没办法应对「今晚小李发烧了」。

## 进一步了解 Grafana OnCall

再说一次，值班本身已经够紧张了。当你最需要工具的时候，它应该帮你灭火，而不是让火更大。而在风平浪静时，同一套工具应该尽可能不打扰人。这些 Grafana OnCall 更新能帮你更快识别与响应事故，同时给你灵活性，以最适合你和团队工作生活平衡的方式盯住系统。

Grafana OnCall 也是我们在 Grafana Cloud 中更广泛的 [Grafana IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 产品的一部分，其中还包括 Grafana Incident。查看我们的[文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/?pg=a-better-grafana-oncall-web-based-scheduling-mobile-app-email-support&plcmt=in-text)了解更多，并观看这个[网络研讨会](https://grafana.com/go/webinar/getting-started-with-grafana-incident-response-and-management-irm-and-slo/?pg=blog&plcmt=body-txt)了解 OnCall 以及 Grafana Cloud 中 Grafana IRM 其余产品的情况。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、追踪与仪表盘最简单的方式。我们最近给慷慨的永久免费套餐加了新特性，包括三个用户可以访问所有 Enterprise 插件。而且每个使用场景都有对应的套餐。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 这些只是我们根据你的反馈对排班 UI 所做的 100 多项 UI 与性能改进中的一部分
- 但这并不意味着值班必须是一大团焦虑与疲惫
- 对希望减少值班恐惧的团队来说，一部分要靠文化与流程，另一部分则要靠给团队配上合适的工具——这就是 Grafana OnCall 的用武之地

**行文脉络**

- 基于 Web 的排班 UI
- 原生移动应用
- 邮件支持
- 进一步了解 Grafana OnCall

*（本段由正文结构与核心要点自动整理。）*
