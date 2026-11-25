# LitmusChaos 2025 Q4 更新：社区、贡献与项目进展

> 原文标题：LitmusChaos Q4 2025 update: community, contributions, and project progress
> 原文链接：https://www.cncf.io/blog/2026/01/22/litmuschaos-q4-2025-update-community-contributions-and-project-progress/
> 发布日期：2026-01-22
> 原文作者：Pritesh Kiri（LitmusChaos 社区经理）

---

## 核心要点

- Q4 连发 **3.22.0、3.23.0、3.24.0** 三个版本，三个版本合计迎来 **28 名新贡献者**。
- 3.23.0 是安全导向版本，修补了多个 CVE，包括授权绕过类漏洞 **CVE-2024-45337、CVE-2025-22868、CVE-2025-22869**，并加长了 JWT secret 的 salt。
- 10 月发布 **LitmusChaos MCP Server**，基于 Anthropic 的 Model Context Protocol，让 Claude 这类 AI 助手用自然语言直接驱动混沌实验。
- Hacktoberfest 期间 Litmus 仓库新增 **112+ star**、**23 名**新贡献者，Litmus Docs 仓库新增 **18 名**新贡献者。
- Q4 在 Bangalore 与 Hyderabad 办了 **3 场**线下 meetup，其中 10 月 4 日 Bangalore 场到场 **130 余人**。
- 3.24.0 支持在 fault settings 中编辑步骤名、允许 registry 名为空，并修复了实验运行历史页白屏等 UI 问题。

## 导读

这是一篇典型的 CNCF 项目季度通讯：把三个月里的发版、安全修复、社区活动、贡献者名单和用户故事打包成一份可核查的进展报告。真正值得留意的有三处——3.23.0 集中处理授权绕过类 CVE，说明这类平台组件已经是攻击面的现实一部分；MCP Server 把混沌实验的门槛从「会写 ChaosEngine YAML」降到「会说人话」；以及 Hacktoberfest 带来的新贡献者数量，这是判断一个项目造血能力最直接的指标。如果你在评估要不要把 LitmusChaos 放进生产，或者只是想看看一个孵化期项目如何运营社区，这份更新提供了具体数字而不是口号。

---

步入新的一年，我们很高兴分享 LitmusChaos 社区的 Q4 更新。过去几个月里，混沌工程生态与 LitmusChaos 社区持续稳步成长，动力来自全球范围内积极的参与、用心的贡献和实实在在的协作。

本文汇总 **10 月、11 月、12 月**的亮点，把项目更新、社区举措、贡献者活动和生态进展放在一起。我们的目标是让社区保持知情、为项目里正在发生的工作喝彩，并回望这个季度共同取得的进展。

## 关于 LitmusChaos

[LitmusChaos](https://litmuschaos.io/) 是一个开源的混沌工程平台，通过运行受控的混沌实验，帮助团队发现基础设施中的弱点和潜在故障。LitmusChaos 基于云原生原则构建，让团队能够验证系统韧性，并主动加固 DevOps 流水线，以抵御真实世界中会发生的软件与基础设施故障。

项目始于 2017 年末，最初只做面向 Kubernetes 的简单混沌任务；2020 年成为 CNCF Sandbox 项目，2022 年 1 月晋升为 CNCF 孵化（Incubating）项目。今天，项目由来自云原生厂商、解决方案提供商和最终用户等多个组织的贡献者共同维护。

LitmusChaos 已在全球范围内的组织生产中投入使用，包括 Adidas、FIS、iFood、Cyren、Intuit、Lenskart、Orange 等公司，以及 Red Hat、VMware 这样的技术领导者。

## 项目更新与版本发布

### 3.24.0 版本（2025 年 12 月）

最新版本在用户体验和系统稳定性上有显著增强。详情见[发布说明](https://github.com/litmuschaos/litmus/releases/tag/3.24.0)。

#### 主要亮点：

- 增强实验管理：fault settings 中的步骤名可编辑，用户对混沌实验有更好的控制力
- 改进 ChaosHub 定制能力，团队可以更好地裁剪自己的混沌工程工作流
- 修复关键 UI 问题，包括实验运行历史页白屏渲染、概览页缓存问题
- 更新 Kubernetes 品牌标识，移除已废弃元素以精炼视觉界面
- 增强镜像仓库灵活性，支持空的 registry 名称

**新贡献者：** @LipsaDas0710、@Kamalesh-Seervi、@Poswark、@1spyral、@SharanRP

### 3.23.0 版本（2025 年 11 月）

一个以安全为核心的版本，同时也带来了大量文档改进和 UI 增强。详情见[发布说明](https://github.com/litmuschaos/litmus/releases/tag/3.23.0)。

#### 主要亮点：

- 关键安全补丁，修复多个 CVE，包括授权绕过类漏洞（CVE-2024-45337、CVE-2025-22868、CVE-2025-22869）
- 加强 JWT secret 生成：增加 salt 长度以提升认证安全性
- 增强 chaos probe 功能，允许不同项目中存在同名 probe
- 文档大幅更新，新增 AWS SSM 与 GCP 相关的实验覆盖
- 全平台视觉更新：替换云厂商 logo（AWS、Azure、GCP、Spring Boot），改善 UI 一致性
- 修复镜像仓库问题，改进 command probe 的错误处理

**新贡献者：** @thisis-gp、@Coder-pro1、@Devankguptaa、@VIDHITTS、@72umesh、@khushi1310、@Ayushi-Maurya2904、@harshneyy、@kunalsinghdadhwal、@Avirup-001、@yashgoyal0110、@adi-ray

### 3.22.0 版本（2025 年 10 月）

聚焦安全加固与运维改进。详情见[发布说明](https://github.com/litmuschaos/litmus/releases/tag/3.22.0)。

#### 主要亮点：

- 关键安全修复：处理通过 hostPID 造成命名空间被攻破的风险，以及潜在的服务拒绝（DoS）漏洞
- 改进资源管理，限制 CPU / 内存用量
- 增强日志可见性，修复故障执行容器的日志
- 解决实验中 Pod 日志缺失的问题，提升可调试性
- 移除 Kubernetes manifest 中硬编码的 namespace，提高灵活性
- 修复 manifest 重新下载时的 server address scheme 处理

**新贡献者：** @prateekch33、@zyue110026、@PriteshKiri、@Gmerold、@UJESH2K、@harshit12339

三个版本合计，Litmus Chaos 迎来了 28 名新贡献者，社区势头强劲。这个季度的重心是安全加固、用户体验改进和定制能力增强，同时保持平台在混沌工程工具链完整性上的承诺。

## 创新聚焦：LitmusChaos MCP Server

10 月对 LitmusChaos 是一个分水岭：我们发布了 [**Model Context Protocol（MCP）Server**](https://docs.litmuschaos.io/docs/mcp-server/overview)——这项集成把自然语言界面带进了混沌工程。

### 什么是 LitmusChaos MCP Server？

LitmusChaos MCP Server 基于 Anthropic 的 Model Context Protocol，让 Claude 这类 AI 助手通过自然语言直接与 LitmusChaos 交互。这项集成去掉了技术门槛，让韧性测试对所有人都可用，从而改变了团队做混沌工程的方式。

> 💡 **译注**：为什么「能被自然语言调用」对混沌工程是件大事？混沌实验的实操成本一直不在「想不想测」，而在「怎么把意图翻译成资源」——你得知道该用哪个 ChaosExperiment、填哪些 ENV、scope 到哪些标签的 Pod，还要在实验前后手工核对 SLO。MCP 提供的是标准化的工具调用层：LLM 不需要理解 CRD 结构，只要按 MCP server 暴露的接口发起调用。这意味着「测一下订单服务在 Redis 延迟 200ms 时会不会 5xx」这样一句话可以变成一次真实实验，而平台团队仍然通过 RBAC 和实验模板控制边界。风险同样明确——把写操作交给模型，必须限定可用实验集合与命名空间范围，否则自动化会把故障放大。

## Hacktoberfest 2025（开源之月）

Hacktoberfest 对 LitmusChaos 一直很特别，今年我们把它做得更大。社区一起为 LitmusChaos 和 Litmus Docs 做贡献，围绕 Litmus 4.0 改善了项目的安全、用户体验与可访问性。

以下是我们 10 月共同达成的成绩：

- [GitHub](https://github.com/litmuschaos/litmus) star：新增 112+ star
- Litmus 仓库新增 23 名贡献者
- Litmus Docs 仓库新增 18 名贡献者

这些数字反映了贡献者在整个 Hacktoberfest 期间展现的热情。感谢每一位通过代码、文档和讨论帮助 LitmusChaos 变强的人！

## 线下 meetup 活动

这个季度，我们在 Bangalore 和 Hyderabad 举办了 3 场线下 meetup。

### LitmusChaos x Hacktoberfest Meetup – Bangalore（10 月 4 日）

10 月以一场热闹的聚会开场，迎来了 **130 多位参会者**，他们来庆祝开源、了解混沌工程。活动片段见[这里](https://www.youtube.com/watch?v=RPXbq4pypns)。

### Hacktoberfest Hyderabad Meetup（10 月 11 日）

我们在 Hyderabad 又办了一场 Hacktoberfest meetup，继续把热爱开源的伙伴聚在一起。活动短视频见[这里](https://www.youtube.com/watch?v=NO_Vfaqnk7E)。

### 韧性与混沌测试 Meetup（12 月 6 日）

这是我主办的第一场以混沌与韧性测试为主题的 meetup，现场气氛非常好，社区反馈也很棒。活动详情见[这里](https://www.linkedin.com/pulse/my-first-resilience-testing-meetup-new-harness-office-pritesh-kiri-mwcqc/?trackingId=YB6wAcKAQPejftX4aoH7WA%3D%3D)。

## LitmusChaos 社区最新动态

### 用户故事：

先剧透一下 [**Intertech**](https://www.intertech.com.tr/) 带来的采用者故事，看看他们怎么用 LitmusChaos：

Intertech 是土耳其最大的金融科技软件公司，用 Litmus 主动保障其关键银行基础设施的韧性。Litmus 集成进他们基于 Kubernetes 平台的 SRE 实践中，让 Intertech 可以运行 Pod 故障、网络延迟、资源压力等混沌实验，以验证系统在真实故障场景下的行为。借助 Litmus 的 Kubernetes 原生且可定制的混沌工程框架，Intertech 提升了事件响应准备度，改善了银行应用的总体可靠性，帮助守护数百万客户的服务。

## 社区内容

社区在成长，内容也在成长。这个季度，社区成员产出了许多精彩内容，提升了 LitmusChaos 在云原生版图上的存在感。看看社区为社区整理的最新内容：

### 月度社区会议

每月第三个周三举行，时间为 10 PM IST / 6:30 PM CET / 5:30 PM BST / 11:30 AM CT / 9:30 AM PST。整个 Q4，社区会议都是讨论的活跃据点。所有会议的[录像](https://www.youtube.com/playlist?list=PLmM1fgu30seVxbGPRTG8sRwILwDTHhuUn)都在我们的 YouTube 频道上，会议记录见[这里](https://hackmd.io/a4Zu_sH4TZGeih-xCimi3Q?view)。

### 月度贡献者会议

每月第二个和最后一个周四举行，时间为 7:00 PM IST / 1:30 PM GMT / 3:30 PM CEST / 9:30 AM ET，参与度一直很高。议题包括技术实现讨论、代码评审、文档改进、新功能提案，以及 bug 分流与优先级排序。[视频在 YouTube](https://www.youtube.com/playlist?list=PLmM1fgu30seUavpD-pBRsmWiUCZ2EaM_G)上，会议记录见[这里](https://docs.google.com/document/d/1AoXIPofrl1qEsPENVuYCJJxdB0kTjvRC3j5JRXmz8d4/edit?tab=t.0)。

### 视频与博客：

除了入门内容和深度技术讲解，你还可以在[YouTube 频道](https://www.youtube.com/@litmuschaos)看到以往线下与线上 meetup 的录像。

博客内容请访问 [LitmusChaos blog](https://litmuschaos.io/blog) 和 [DEV.to](http://dev.to) 获取最新社区动态。

## 结语

2025 Q4 体现了开源社区为何强大：协作、创新与共同的目标。从开创性的 MCP Server 到创纪录的 Hacktoberfest 参与，从企业采用里程碑到热闹的线下 meetup——每一项成绩都反映着这个社区的投入与热情。

步入 2026，我们对前方的可能性充满干劲。混沌工程正在从一项专门实践演变为一门必备纪律，而 LitmusChaos 正站在这场转变的前沿。

为共同构建更有韧性的系统干杯。为人人都能用的混沌工程干杯。为精彩的 2026 干杯。

Keep Learning. Keep Testing. Keep Building Resilience

## 与 LitmusChaos 建立联系

LitmusChaos 社区持续在贡献（问题识别、建议和 PR）中成长，也期待新一年的贡献与成长。

- 访问 [LitmusChaos 官网](https://litmuschaos.io/) 了解项目详情并参与社区。

资源

- 加入 Kubernetes Slack 上的 #litmus 频道，参与社区交流、提问和贡献。
- 关注博客动态；想投稿可在 DEV.to 使用 #litmuschaos 标签。
- 填写[这份](https://forms.gle/TYGmnCfGjuQDYHMc7)表单，获取贡献者与社区会议的邀请。
- 阅读 [Contributing Guide](https://github.com/litmuschaos/litmus/blob/master/CONTRIBUTING.md) 开始贡献。
- 订阅 [LitmusChaos YouTube 频道](https://www.youtube.com/channel/UCa57PMqmz_j0wnteRa9nCaw) 获取最新视频。

在 X/Twitter 上关注 [@LitmusChaos](https://twitter.com/LitmusChaos) 获取最新社交动态。

---

## 总结

- **版本节奏是健康的**：一个季度三个 minor 版本（3.22.0 → 3.24.0），每个版本都有明确主题——10 月修 hostPID 提权与 DoS，11 月清 CVE 并加长 JWT salt，12 月收 UI 与 ChaosHub 定制。这种「安全一个版本、体验一个版本」的交替节奏，比堆功能更容易被运维团队接受。
- **28 名新贡献者、112+ star 是运营指标而非营销指标**：Hacktoberfest 带来的新人分别在 Litmus 主仓库与 Docs 仓库落地，说明项目把「文档」也当成了可贡献的一等公民——对一个安装即涉及集群权限的平台，文档质量直接决定误用率。
- **MCP Server 要按「委托权限」对待**：把混沌实验暴露给 AI 助手，等价于给模型一份可以主动注入故障的能力。落地时的边界是 RBAC 与实验模板白名单，而不是靠提示词约束。
- **3.22.0 的 hostPID 修复值得单独回看**：通过 hostPID 攻破命名空间是典型的容器逃逸路径，凡是在集群里跑过旧版本 Litmus 的环境，都应确认已升级，并检查 Pod Security Admission 是否已把 hostPID 挡在门外。
- **企业采用故事集中在受监管行业**：Intertech 用 Pod 故障、网络延迟、资源压力验证银行基础设施，这类场景对「实验可审计、可回滚」的要求远高于互联网业务，也是 Litmus 这类 Kubernetes 原生框架的差异化所在。
