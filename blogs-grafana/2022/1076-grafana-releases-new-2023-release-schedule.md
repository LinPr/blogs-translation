# Grafana 发布计划：2023 年新的发布节奏

> 原文标题：Grafana releases: New 2023 release schedule
> 原文链接：https://grafana.com/blog/grafana-releases-new-2023-release-schedule/
> 发布日期：2022-12-14

---

## 核心要点

- 从 **2023 年 1 月 10 日**起，自管理 Grafana 改为**每月发布**：偶数月（2、4、6…）发 minor 版本，含新功能、缺陷修复与安全更新；奇数月（3、5、7…）发 patch 版本，只含缺陷修复与安全更新。
- 背景是节奏失控：过去四年发布频率涨了 **70%**，2022 年全年发了 **65 个版本**，比每周一个还多。
- 构建时间提前到发布前一周，用于内部验证；目的是换来更稳定、更可预期的版本，以及更好的文档、release notes、沟通与支持。
- **Grafana Cloud 用户不受影响**，Cloud 的发布流程保持无缝且透明。
- 计划外的高危安全事件与功能退化事件仍走**带外紧急发布**，不受月度节奏约束；反过来，计划内发布变少后，团队有更多资源更快响应这类事件。
- **2022 年 12 月 15 日至 2023 年 1 月 4 日冻结发布**（运维或安全事件所需的变更除外）。

## 导读

2022 年的 Grafana 一年发了 65 个版本，几乎每周都在升级，社区、客户和插件开发者都要跟着重新验证，内部团队也被发布工作吃掉了改进产品的时间。这篇文章宣布从 2023 年 1 月起改用月度节奏，并说明偶数月发 minor、奇数月发 patch 的具体规则，以及哪些情况不走这条常规路径。对于维护自管理 Grafana 的团队，这直接决定了你的升级窗口怎么排、什么时候需要做完整回归。

---

过去几年，[Grafana 开源项目](https://github.com/grafana/grafana)以令人咋舌的速度增长，如今线上已有[超过 100 万个活跃 Grafana 实例](https://grafana.com/blog/2022/11/23/grafana-crosses-1-million-mark-for-active-instances/?pg=blog&plcmt=body-txt)。

随着这种增长，我们的流程也不得不跟上。在「多久发布一次 Grafana 新版本」这件事上尤其如此。目前我们的发布节奏是：

- 每年一次 major 版本（[Grafana 9.0](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=blog&plcmt=body-txt) 于 6 月发布）
- 每六到八周一次 [minor 版本](https://grafana.com/docs/grafana/latest/release-notes/?pg=blog&plcmt=body-txt)
- 每月一次[安全更新](https://grafana.com/tags/security/?pg=blog&plcmt=body-txt)
- 每周一次 patch 版本
- 以及不定期的安全漏洞补丁

**过去四年，我们推出 Grafana 版本的速度提高了 70%，今年（2022）累计 65 个版本——比每周一个还多！**

我们一直在把 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 做得更好，也希望改进和修复一准备好就送到你手上。然而，当前的发布节奏给内部和用户都带来了挑战。

对运行 Grafana OSS 或 Grafana Enterprise 的社区成员和客户来说，频繁升级是件费劲的事。每次升级都意味着要了解最新变更，然后部署并测试新版本，确认它与你的 dashboard、alert、集成和自定义插件兼容。对插件开发者来说，新版本 Grafana 有时会[以意想不到的方式影响他们的插件](https://grafana.com/blog/2022/09/14/is-your-plugin-compatible-with-grafana-theres-a-tool-for-that/?pg=blog&plcmt=body-txt)，需要他们跟进修改和更新。对我们内部团队来说，发布 Grafana 占用的精力本可以用来改进 Grafana，而且留给每个版本测试的时间也很有限。

因此，我们很高兴宣布一个更可预期的 Grafana 发布节奏，相信它能给所有相关方带来更好、更有价值的体验。

## Grafana 发布：新的月度节奏

从 2023 年 1 月 10 日开始，自管理 Grafana 将转为**月度发布周期**。Grafana Cloud 用户不受这次变更影响，因为 Cloud 的发布流程会保持无缝且透明，Cloud 用户可以继续无中断地使用服务。

在偶数月（2 月、4 月等），我们会发布 minor 版本，包含新功能、缺陷修复和安全更新。在奇数月（3 月、5 月等），我们会发布 patch 版本，只包含缺陷修复和安全更新。

我们会提前一周构建版本，以便有更多时间在内部完成验证和准备。这样做的结果是：在可预期的时间间隔上，交付更稳定、更可靠、质量更高的版本，同时改进 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、[Grafana release notes](https://grafana.com/docs/grafana/latest/release-notes/?pg=blog&plcmt=body-txt)、沟通与支持。

下面是未来一年 Grafana 发布计划的大致样子。*请注意：不可预见的事件与情况可能导致日期变化。若计划有变，我们会尽力提前告知社区。*

> 💡 **译注**：为什么「偶数月 minor、奇数月 patch」这个规则值得记住？因为这个交替结构意味着你一年只有 6 次升级真正带新功能，另外 6 次是低风险的修复累积。团队的回归测试（尤其是自定义插件与 dashboard 兼容性）可以只针对偶数月的 minor 版本做完整一轮，奇数月只需做冒烟验证。这也是 Grafana 把「构建提前一周」单独提出来的原因：它把验证窗口从「发布后发现问题」移到了「发布前」，配合固定日期，运维侧才能真正把升级排进变更日历。

当然，转向月度发布不会影响我们的运维与安全事件响应。对于高危安全事件和功能退化事件，我们仍会保持快速的带外发布。而且由于每月计划内发布变少，我们将能投入更多资源、更快地响应这些意外事件，让客户和社区在处理这类问题时更有信心。

希望你会觉得这个新节奏更可预期、噪音更少，从而把你的 Grafana 更新流程理顺，并在新功能、修复和安全更新一可用时就享受到它们。

## Grafana 发布冻结（毕竟每个人都该有假期）

在切换到新的 Grafana 发布流程之前，**我们将在假期期间冻结发布，时间为 2022 年 12 月 15 日至 2023 年 1 月 4 日**。若运维或安全事件期间需要做出变更，则不受此限制。

Grafana 团队祝大家节日快乐——新年回来，再拆开一个新版本 Grafana 的礼物！

---

## 总结

- **规则本身**：月度发布，偶数月 minor（功能 + 修复 + 安全），奇数月 patch（修复 + 安全），构建提前一周。
- **受影响范围**：只有自管理 Grafana OSS / Enterprise 的发布节奏变了，Grafana Cloud 不受影响。
- **不受约束的部分**：高危安全漏洞和功能退化事件仍走带外紧急发布，月度节奏不是「按住不发」的借口。
- **对使用方的实际含义**：升级窗口从「随时可能来」变成「每月一个固定日期」；升级前的兼容性检查（dashboard、alert、插件）可以按 minor 版本一次性规划。
- **容易踩的坑**：官方明确写了日期可能因不可预见情况变化；把它当作「承诺的节奏」而不是「承诺的日期」，变更管理里保留缓冲。
- **冻结期**：2022-12-15 至 2023-01-04，跨年前后不要期待常规版本。
