# Security Slam 2026 回归——现已向所有开源项目开放

> 原文标题：Security Slam Returns for 2026 — Now Open to All Open Source Projects
> 原文链接：https://www.cncf.io/blog/2026/02/11/security-slam-returns-for-2026-now-open-to-all-open-source-projects/
> 发布日期：2026-02-11

---

## 核心要点

- 2026 年 Security Slam 于 **2 月 20 日**启动、**3 月 20 日**截止评分提交，是第五届活动。
- 参与资格大幅放宽：只要项目在截止日期前被收录进 **LFX Insights**，即使不属于 CNCF 或 Linux Foundation 也可获得 Slam 认证。
- 本届首次引入 **Cyber Resilience Act（CRA）** 相关的顾问与材料。
- 活动结构回归 2023 年效果最好的形态：30 天周期、项目定制铭牌、贡献者徽章。
- Slam Library 首次上线托管站点 [securityslam.com](http://securityslam.com/)，预报名已开放。

## 导读

Security Slam 是 CNCF 技术咨询组（TAG Security & Compliance）办的社区活动，核心目标很朴素：让开源项目在 30 天内把「安全卫生」这件日常小事做一遍。往届受限于评估工具的适用范围，只对 CNCF 项目开放；2026 年借助 LFX Insights 打通了评估口径，所有发布到该平台的开源项目都能参与。这届还首次覆盖欧盟 Cyber Resilience Act 议题——对面向欧洲市场的项目来说，这可能是最实际的收获。下面是赛制、时间线与往届效果的完整说明。

---

*CNCF 安全与合规技术咨询组* 很高兴地宣布，2026 年 Security Slam 将在 KubeCon + CloudNativeCon Europe 期间举办，合作方为 Sonatype 与 OpenSSF。

活动将从 **2 月 20 日（周五）** 持续到 **3 月 20 日（周五）**。

**Security Slam** 是 CNCF 的社区活动，这些年来形态变化过多次。如今已是第五届，Slam 的目标是帮助项目理解并改善其高层级的安全态势。

> 「安全卫生是每个项目都该做的事——而且只要有那么一点指引，每个项目都做得到。它就是日常琐事，相当于刷牙。学会一次，之后每天都能轻松做到。」——
> Christopher "CRob" Robinson，OpenSSF CTO 兼首席架构师

以往受可用评估工具的性质所限，Slam 仅对 CNCF 项目开放。如今 Slam 借助新的 [LFX Insights](https://insights.linuxfoundation.org/) 面板，大幅拓宽了参与资格：只要你的项目在截止日期前被发布到 LFX Insights，就有资格获得 Slam 认可。

往届活动曾设置过各种激励，鼓励项目落实推荐改进，例如 Google 在 2022 年[替达成特定里程碑的项目捐款](https://www.cncf.io/reports/security-slam-north-america-2022/)，以及 2025 年[向各参与项目的顶尖贡献者发放 LEGO 奖品](https://www.cncf.io/reports/security-slam-2025/)。

活动时长也变过好几个版本。以 [Kubernetes Lightning Round](https://www.cncf.io/reports/lightning-round-at-security-slam-2023/) 为例，那场 Slam 用一天时间为 Kubernetes 引入新贡献者，聚焦七个不同子项目的安全卫生改进。更进一步的是 2025 年：先与 maintainer 进行了数周准备工作，然后在 KubeCon + CloudNativeCon Europe 现场举办 45 分钟的实时会议，maintainer 与任何想加入的观众一起参与。

不过今年的做法，会沿用统计结果最显著的那一届。2023 年，各项目获得了专属的[可熨烫徽章与装框铭牌](https://www.cncf.io/reports/security-slam-2023/)，用来彰显它们在 30 天活动期内完成的里程碑。活动结束*很久*之后，这些铭牌仍出现在项目展台上；我们还收到报告称，正因为那届活动期间的努力，项目取得了重大收益。

> 「我们在 Security Slam 期间为 Argo 完成的工作，在 tj-actions GitHub action 被投毒时带来了巨大回报。我们所有 workflow 的版本在上一届 Slam 中就都固定住了——要是没固定，我们就得花大量时间轮换 secret。」—— Michael Crenshaw

以下是你会看到的一些关键共同点：

- 活动持续约一个月，在 KubeCon 之前收官
- CNCF TAG Security & Compliance 会发布一套支持资源库，加速推进较复杂的目标
- 整个月内，顾问会通过专门的 CNCF Slack 频道在线，提供澄清并解答与安全卫生相关的问题
- 参与项目将获得定制铭牌，展示其成果
- 个人贡献者将获得与项目已完成目标相对应的徽章

同时也有新元素：

- 欢迎 CNCF 与 Linux Foundation 之外的项目参与
- 将提供 Cyber Resilience Act（CRA）主题的顾问与材料
- 本届的 Slam Library 将在线托管于 [securityslam.com](http://securityslam.com/)

关键日期：

- **2 月 20 日（周五）**：公布活动目标；Slam Library 开放
- **3 月 20 日（周五）**：最终评分提交截止；开始评分
- **3 月 26 日（周四）**：在 KubeCon Project Pavillion 舞台颁奖

**[预报名](http://securityslam.com/slam26/register)现已开放：注册即可收到与活动相关的提醒与指引！**

> 💡 **译注**：为什么「刷一遍安全卫生」值得单独办一场活动？因为绝大多数开源项目的安全问题不是「被高级攻击者攻破」，而是基础项缺失——依赖没固定版本、CI 权限过宽、没有 SECURITY.md、分支保护形同虚设。这类问题单看每一条都很小，但需要有人把它拆成可勾选的清单、给出对应工具、并给完成者一个公开可见的凭证，项目才有动力在 30 天内集中做完。Slam 的设计就是「清单 + 顾问 + 铭牌」这套组合拳。

---

## 总结

- **资格门槛的核心变化是 LFX Insights**：评估口径统一到公开面板后，「是不是 CNCF 项目」不再是限制条件，非 LF 系项目同样可以拿到认可。
- **时间窗口很紧**：2 月 20 日公布目标、3 月 20 日截止，实际可用的改进周期只有一个月，适合做「已经知道该做但一直没排期」的事。
- **往届最有说服力的证据是 Argo 的 tj-actions 事件**：Slam 期间固定 workflow 版本这一动作，在后来的供应链投毒事件中直接省下了大量 secret 轮换成本。
- **CRA 材料是本届新增的实用项**：面向欧盟市场的项目可以把 Slam 目标与合规要求对齐，一次投入两处收益。
- **参与方式**：先在 [securityslam.com](http://securityslam.com/) 预报名，确认项目已发布到 LFX Insights，再按 Slam Library 的清单推进。
