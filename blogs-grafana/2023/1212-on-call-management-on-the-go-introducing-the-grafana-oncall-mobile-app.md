# 移动中的值班管理：Grafana OnCall 移动应用发布

> 原文标题：On-call management on the go: Introducing the Grafana OnCall mobile app
> 原文链接：https://grafana.com/blog/on-call-management-on-the-go-introducing-the-grafana-oncall-mobile-app/
> 发布日期：2023-06-13

---


## 核心要点

- 举例来说，假设你想先收到一条推送通知，如果 15 分钟内未确认，就想接到一通电话
- 同样，你可以专门为重要与默认告警组覆盖音量
- 因此我们把 Grafana OnCall 移动应用设计成能提供更个性化的值班事故处理体验，无论你在什么时候被通知
- 因此我们研究并挑选了特定的声音，温和地、渐进地把用户引入事故响应流程
- 这些音调的响度与强度上升更缓，目的是减少值班带来的压力

## 导读

我们都经历过：周末在床上安睡，在电脑前熬过漫长一周（~~做 AI 生成的梗图~~ 写代码）后终于能休息了。然后凌晨三点，手机发出一声不像话的响动，你惊醒过来，整个人发懵、发慌、还眼花。当你终于输完密码解开手机（因为人脸识别认不出你那眯成一条缝、睡眼惺忪的脸），看到一条告警，所有关于睡眠的梦想就此终结。（全文分 5 个小节展开。）

---

许多工程师逃不开这种「值班生活（On-Call Life）」，Grafana Labs 的工程师也不例外。正因如此，我们一直在通过 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=on-call-management-on-the-go-introducing-the-grafana-oncall-mobile-app&plcmt=in-text) 这一值班管理工具，持续改善值班工程师的生活质量。我们的最新成果？Grafana OnCall 移动应用，现已在 [Google Play](https://play.google.com/store/apps/details?id=com.grafana.oncall.prod&referrer=utm_source%3Dblogpost%26utm_medium%3Dblog%26utm_campaign%3Dga_launch) 与 [Apple App Store](https://apps.apple.com/app/apple-store/id1669759048?pt=125902855&ct=ga_launch_blogpost&mt=8) 上架。新的 OnCall 移动应用基于开源 Flutter 框架构建，为值班管理提供个性化的移动体验，并与 Grafana OnCall OSS 或 Grafana Cloud 中的 Grafana OnCall 无缝集成。

所以，虽然很遗憾我们*无法*阻止事故在随机时刻发生，但我们*可以*改善你的值班体验：接收与管理告警、配置通知策略、解决告警组、查看值班日历——全部都能在手机上顺手完成。

下面看看新 OnCall 移动应用的几个主要特性。

> 💡 **译注**：理解这个应用要抓住「**通知策略（notification policy）**」这个核心概念。在 OnCall 里，一个告警进来后会走一条**升级链（escalation chain）**：先发 push，若干分钟未确认则打电话，再超时则发短信给上级——每一环都是「步骤 + 等待时间 + 通知方式」的组合。移动应用真正解决的不是「能不能收到告警」，而是「**在什么情况下一定能收到、且只在该被打扰时被打扰**」，所以它才要分别处理系统的 DND（勿扰）穿透、音量覆盖与自定义策略。

下图示意一个典型告警从触发到在手机上被处理的路径：

```
   监控/告警源 ──▶ Grafana OnCall（云或 OSS）
                     │
                     │  按「通知策略 / 升级链」逐步升级
                     ▼
        ┌────────────┬──────────────┬─────────────┐
        │ ① 推送通知 │ ② 15 分钟未确认 │ ③ 电话呼叫 │
        │   （即时） │    → 拨打电话  │  （穿透 DND）│
        └─────┬──────┴───────┬──────┴──────┬──────┘
              │              │             │
              ▼              ▼             ▼
        ┌───────────────────────────────────────────┐
        │         OnCall 移动应用（Flutter）        │
        │  · 从通知直接打开告警组                  │
        │  · 处理后状态同步回 OnCall（全平台一致）  │
        │  · 查看值班日历 / 即将到来的班次          │
        └───────────────────────────────────────────┘
```

关键点：手机只是「入口」，状态真源仍在 OnCall 服务端，因此无论你从 Web 还是移动端处理，结果都是一致的。

## 在一处管理值班告警

Grafana OnCall 移动应用与 Grafana OnCall 完全集成，包括 OSS 版与 Grafana Cloud 托管版。你只需用 Grafana 账号登录移动应用，已有的值班日历、告警组与用户设置就都在指尖了。

当需要处理告警时，你可以立即行动，直接从通知中打开告警组。

在分级与解决告警的过程中，移动应用会与 Grafana OnCall 同步，确保告警组的状态在所有平台上都得到反映。

## 在勿扰模式下也能收到关键告警

一个有趣的事实：OnCall 移动应用最初是一个 [Grafana Labs 黑客松项目](https://grafana.com/blog/2022/06/17/inside-grafana-labs-hackathons-how-they-work-and-what-projects-ended-up-on-the-product-roadmap/?pg=on-call-management-on-the-go-introducing-the-grafana-oncall-mobile-app&plcmt=in-text)，起因是某位工程师睡得太沉。结果就是，他值班时会把手机静音关掉睡觉，以免错过升级告警——这让他妻子很崩溃，整夜听着各种通知音。催生这个应用的另一个主要原因？用户发现，手机处于勿扰（DND）模式时，与升级相关的电话会被拦截。

OnCall 移动应用的设计目标是**配合**而非对抗你设备的 DND 模式。对于关键告警，你可以配置 OnCall 移动应用穿透 DND，同时不影响你对其他通知的设置（即不会开始收到其他应用的消息）。同样，你可以专门为重要与默认告警组覆盖音量。这消除了错过关键通知的担忧，同时保留你设备上的个人偏好。

## 个性化你的值班通知

我们理解智能手机是用户的私人空间。因此我们把 Grafana OnCall 移动应用设计成能提供更个性化的值班事故处理体验，无论你在什么时候被通知。在 Grafana OnCall 移动应用中，你可以自定义通知策略，定义何时、以何种方式收到事故告警。举例来说，假设你想先收到一条推送通知，如果 15 分钟内未确认，就想接到一通电话。或者，你希望先收到短信，五分钟后想收到推送通知。这些用 OnCall 移动应用都能做到，因为你可以自定义接收信息的方式。

说到通知，你还可以选择接收班次开始前的有用且及时的提醒。你也能访问团队的值班日历，在移动应用上查看当前与即将到来的班次，确保你始终清楚自己的值班责任。

## 不再有「声音与愤怒」

在 Grafana Labs，很多工程师都体会过被告警叫醒、随即得投入工作的感受。Grafana OnCall 团队最不希望的，就是这个移动应用在已经紧张的处境上再加一层压力。因此我们研究并挑选了特定的声音，温和地、渐进地把用户引入事故响应流程。这些音调的响度与强度上升更缓，目的是减少值班带来的压力。通过把用户的身心健康放在优先位置，Grafana OnCall 移动应用不仅优化了事故管理流程，也努力为值班工程师创造更积极的工作环境。

## 今天就下载 Grafana OnCall 移动应用

Grafana OnCall 移动应用旨在为值班工程师提供无缝体验。未来，我们计划增加按需值班报告能力（你最近这次值班期间到底收到了*多少*条告警？）、在移动端覆盖或交换班次，以及与 Grafana Cloud 上 [Grafana IRM](https://grafana.com/products/cloud/irm/?pg=on-call-management-on-the-go-introducing-the-grafana-oncall-mobile-app&plcmt=in-text) 工具更深的集成。

*你今天就可以下载 Grafana OnCall 移动应用*。如果你希望帮助我们塑造这款应用的未来，并在新功能发布时第一时间体验，我们鼓励你注册我们的*公开测试版*。你的宝贵反馈将帮助我们改进与完善应用，更好地服务值班专业人员的需求。

Android 用户在 Google Play 上，可以[在应用商店中](https://play.google.com/store/apps/details?id=com.grafana.oncall.prod&referrer=utm_source%3Dblogpost%26utm_medium%3Dblog%26utm_campaign%3Dga_launch)直接下载稳定版或注册测试版。

iOS 用户在 Apple App Store 上，可以下载[稳定版](https://apps.apple.com/app/apple-store/id1669759048?pt=125902855&ct=ga_launch_blogpost&mt=8)或注册[测试版](https://testflight.apple.com/join/mGMAjYml)（注册并遵循说明操作）。

想了解更多并开始使用，请查看我们详尽的 [Grafana OnCall 移动应用文档](https://grafana.com/docs/oncall/latest/mobile-app/?pg=on-call-management-on-the-go-introducing-the-grafana-oncall-mobile-app&plcmt=in-text)，并在 [Grafana OnCall GitHub 仓库](https://github.com/grafana/oncall)留下你的反馈或问题。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 举例来说，假设你想先收到一条推送通知，如果 15 分钟内未确认，就想接到一通电话
- 同样，你可以专门为重要与默认告警组覆盖音量
- 因此我们把 Grafana OnCall 移动应用设计成能提供更个性化的值班事故处理体验，无论你在什么时候被通知

**行文脉络**

- 在一处管理值班告警
- 在勿扰模式下也能收到关键告警
- 个性化你的值班通知
- 不再有「声音与愤怒」
- 今天就下载 Grafana OnCall 移动应用

*（本段由正文结构与核心要点自动整理。）*
