# Security Slam 2026 秋季版：一场 30 天的开源安全冲刺

> 原文标题：Security Slam 2026 – Fall edition
> 原文链接：https://www.cncf.io/blog/2026/09/25/security-slam-2026-fall-edition/
> 发布日期：2026-09-25
> 原文作者：Eddie Knight、Stacey Potter（Security Slam）

---

## 核心要点

- Security Slam 2026 秋季版是一场为期 30 天的线上活动，时间从 2026 年 10 月 5 日到 11 月 6 日，与 KubeCon + CloudNativeCon North America 衔接。
- 参赛资格首次大幅放开：此前因评估工具的性质只限 CNCF 项目，现在**任何开源项目**都可以报名。
- 这是 Security Slam 的第六届，回到 2023 年产出最好的 30 天赛制，而非 2025 年的「数周预热 + 45 分钟现场会」形式。
- 新增一项专门面向欧盟《网络韧性法案》（CRA, Cyber Resilience Act）准备的度量指标，帮项目提前对齐合规要求。
- 奖励分两条线：11 月 6 日截止的实体奖（KubeCon 现场 OpenSSF 展位 #313 领取），11 月 11 日截止的 Credly 数字徽章。

## 导读

这是一篇活动公告，但它透露的信号比日程表更有意思：开源安全治理正在从「核心圈自查」转向「面向合规的通用工程实践」。Slam 的组织方把 OpenSSF 的安全工具链包装成一个按项目成熟度分级的挑战库——项目不必从零想清楚该做什么，只要沿着里程碑往前走。对维护者来说，这几乎是成本最低的一次安全基线对齐机会。而对准备 CRA 的项目，新增的那项指标可能是今年最值得关注的部分，因为它把「安全卫生」这件事第一次和法规时限挂上了钩。

---

### *Security Slam 2026 秋季版是一场从 2026 年 10 月 5 日持续到 11 月 6 日的 30 天线上活动。*

## 什么是 Security Slam？

Open Source Security Foundation（OpenSSF）正与 Cloud Native Computing Foundation（CNCF）Security Technical Advisory Group（TAG Security）合作，在 KubeCon + CloudNativeCon North America 期间支持 2026 年的 Security Slam。

这项 30 天挑战从 10 月 5 日跑到 11 月 6 日，重点是展示 OpenSSF 的各项目如何作为实用工具，帮助改善项目的安全姿态。参与者将使用 OpenSSF 项目（以及其他工具）完成与其项目成熟度相匹配的安全卫生里程碑。

OpenSSF 的项目负责人、员工和维护者参与了「Slam Library」的搭建——那是一组网页资源，用来引导参与者走完每一项挑战；在整个活动月里，他们也都会通过[官方 Security Slam 网站](http://securityslam.com/)持续在线。

> 💡 **译注**：这里的关键设计是「按成熟度分级」而不是「统一清单」。安全基线一刀切会让成熟项目觉得浪费时间、让新项目直接放弃；分级里程碑让每个项目都能从自己够得着的那一级起步，这也是 Slam 能在不同规模项目上重复举办六届的原因。

## 如何参与

现在就[报名](http://securityslam.com/slam26/register)，以便在 10 月 5 日活动正式开始前收到提醒和操作说明。在 11 月 10–12 日那一周的任何时间，都可以到 KubeCon Solutions Showcase 的 OpenSSF 展位 #313 领取参与者成就奖。

## 一场不断壮大的社区行动

Security Slam 是 CNCF 的一项社区活动，这些年来形态变化过很多次。如今是第六届，Slam 的目标是帮助项目理解并改善其高层的安全姿态。

## 参赛资格扩大

过去由于可用的评估工具所限，Slam 只对 CNCF 项目开放；现在它借助新工具大幅拓宽了参赛门槛：**任何开源项目都受邀参加！**

这项活动在时长上有过好几种变体。以 [Kubernetes Lightning Round](https://www.cncf.io/reports/lightning-round-at-security-slam-2023/) 为例，那次 Slam 用一天时间帮 Kubernetes 引入新贡献者，重点是改善七个子项目的安全卫生。再往前走一步，2025 年的活动包含数周与维护者的准备工作，以及在 KubeCon + CloudNativeCon Europe 上由维护者和任何想加入的现场观众共同参与的 45 分钟直播场次。

今年回到了 2023 年产出最好的 30 天赛制。当时，项目会拿到属于自己的[熨烫徽章和装框铭牌](https://www.cncf.io/reports/security-slam-2023/)，用来标示它们在 30 天里完成的里程碑。这些铭牌在活动结束很久之后还摆在项目展台上；我们也收到了不少反馈，说项目因为那次活动中的努力取得了显著进展。2026 秋季 Security Slam 建立在此前活动成功的基础之上，包括[春季场](https://openssf.org/blog/2026/04/10/security-slam-2026-celebrating-our-security-champions-and-project-milestones/)，那一届项目达成了多项重大安全里程碑。

## 2026 秋季版的看点

以下是你会看到的一些延续之处：

- 项目持续约一个月，收尾正好接上 KubeCon
- CNCF TAG Security & Compliance 会发布一套支持资源库，用来加速推进较复杂的目标
- 整个月都有顾问在专门的 CNCF Slack 频道值守，澄清并回答与安全卫生相关的问题
- 参与项目会获得定制化的荣誉标识，以展示其成果
- 个人贡献者会按项目已完成的目标，获得实体与数字徽章

也有新东西：

- *Slam Library* 在活动全程托管于 [Security Slam 网站](https://securityslam.com/slam26)
- 来自 CNCF 与 Linux Foundation 之外的项目也受邀参加
- 新增一项度量指标，帮项目为欧盟《网络韧性法案》（CRA）做准备

需要记住的关键日期：

- **10 月 5 日（周一）**：公布活动目标；Slam Library 开放
- **11 月 6 日（周五）**：KubeCon NA 现场实体奖项的截止日期
- **11 月 11 日（周三）**：参与者 Credly（数字）徽章的截止日期
- **11 月 12 日（周四）**：在 OpenSSF 展位（Solutions Showcase 4 号馆 #313 展位）领取纸质奖状的最后机会

[报名](http://securityslam.com/slam26/register)现已开放：[注册](https://securityslam.com/slam26/register)即可收到活动相关的提醒与说明！

---

## 总结

- **谁该参加**：任何开源项目——这是 Slam 六届以来第一次真正把门打开；如果你的项目一直卡在「不知道安全该从哪下手」，Slam Library 就是现成的切入点。
- **时间成本**：30 天、按里程碑推进，而不是一次性冲刺；对维护者来说这是可以塞进正常迭代节奏的增量任务。
- **值得留意的新增项**：面向 EU CRA 的新指标。它意味着开源项目的安全实践正在被纳入法规合规的语境，越早对齐越省力。
- **两个截止日期别记混**：11 月 6 日是实体奖，11 月 11 日是数字徽章；两者不是同一件事。
- **一句话概括**：Slam 卖的不是奖杯，而是一条「照做就能提升安全基线」的路径，奖杯只是让你愿意走完它。
