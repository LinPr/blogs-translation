# LitmusChaos 2026 上半年更新：社区、贡献与项目进展

> 原文标题：LitmusChaos Q1-Q2 2026 update: community, contributions, and project progress
> 原文链接：https://www.cncf.io/blog/2026/08/06/litmuschaos-q1-q2-2026-update-community-contributions-and-project-progress/
> 发布日期：2026-08-06
> 原文作者：Pritesh Kiri

---

## 核心要点

- 2026 上半年连发 **6 个版本**（3.25.0 → 3.30.0），保持每月一版的节奏，共迎来 **26 名**新贡献者，贡献者总数从 241 涨到 279（**+16%**）。
- LinkedIn 关注者 **+39%**（769 → 1,069），主要来自线下活动而非内容运营；GitHub star **+7.4%**（5,118 → 5,496），是稳步爬升而非单点爆发。
- 3.29.0 修补 **CVE-2026-33186**（升级 `google.golang.org/grpc` 到 v1.79.3），并正式提供 **Prometheus 指标**支持及配套入门指南。
- 3.28.0 迎来 Ubuntu 背后的公司 **Canonical** 成为公开采用者，并修复了同类型多 probe 之间的 stale config 泄漏。
- 最大里程碑是 Flipkart 拿下 **CNCF 最终用户案例研究大赛（印度）** 冠军，并因此在 KubeCon + CloudNativeCon India 主舞台获得 keynote。
- Flipkart 在 LitmusChaos 之上做了四项定制（混合多租户、DaemonSet 高可用注入、Script Runner 故障、混合 VM 混沌扩展），并向上游回贡了 **5 个修复**。

## 导读

这是一份标准的 CNCF 项目半年度通讯：发版记录、贡献者名单、社区活动、用户故事，全部打包成可核查的数字。值得多看一眼的地方有三处：3.29.0 同时落了一个 CVE 修复和 Prometheus 指标支持，说明这个平台组件的可观测性开始被当成一等需求；Flipkart 的案例给出了在生产规模上跑混沌工程时具体要改哪四处，比任何功能列表都更能反映框架的真实边界；以及 Canonical 把 LitmusChaos 做成 Juju charm，意味着它正在被纳入声明式基础设施的生态位。如果你在评估混沌工程工具的落地成本，反倒是后面那串具体到 `ChaosGraphQLEndpoint`、`GetActiveProjectMembers` 的改动清单最有信息量——它暴露了这套平台在真实使用中被磨到的边角。

---

## 关于 LitmusChaos

[LitmusChaos](https://litmuschaos.io/) 是一个开源的混沌工程平台，通过运行受控的混沌实验，帮助团队发现基础设施中的弱点和潜在故障。LitmusChaos 基于云原生原则构建，让团队能够验证系统韧性，并主动加固 DevOps 流水线，以抵御真实世界中会发生的软件与基础设施故障。

项目始于 2017 年末，最初只做面向 Kubernetes 的简单混沌任务；2020 年成为 CNCF Sandbox 项目，2022 年 1 月晋升为 CNCF 孵化（Incubating）项目。今天，项目由来自云原生厂商、解决方案提供商和最终用户等多个组织的贡献者共同维护。

2026 年上半年是这个项目经历过最忙碌的一段时间之一。六个版本发布，社区在我们追踪的每个渠道上持续增长，并且我们以上半年在 KubeCon + CloudNativeCon India 的一场 keynote 收尾。以下是 1 月到 6 月之间发生的事。

## 社区增长，从 1 月到现在

| **指标** | **增长 / 变化** | **细节与背景** |
| --- | --- | --- |
| **LinkedIn 关注者** | **+39%**（769 → 1,069） | 主要来自线下活动投入、KubeCon India，以及三场 Resilience Testing meetup，而不是纯线上内容。 |
| **贡献者基数** | **+16%**（241 → 279） | 分散在六个版本里，而不是集中在一次大冲刺。 |
| **GitHub Star** | **+7.4%**（5,118 → 5,496） | 稳步爬升而非尖峰，对处于这个阶段的项目来说通常是更好的信号。 |

## 项目更新与版本发布

在这六个版本中，LitmusChaos 迎来了 26 名新贡献者，发布节奏保持稳定，每月交付一个版本。

### 3.30.0 版本（2026 年 6 月）

这个月主要在做基础设施加固：新增 metrics 端口、修复 GraphQL 配置、收紧项目成员查询的 RBAC。此外还有 Docker 基础镜像与 Go 依赖的安全补丁。

更多细节见 [release](https://github.com/litmuschaos/litmus/releases/tag/3.30.0)。

- **主要亮点：**
  - 在 litmusportal-server 的 manifest 中新增 metrics 端口
  - 把 GraphQL 端点配置更新为使用 `ChaosGraphQLEndpoint`
  - 在 `CreateChaosExperiment` 中为 `experimentID` 增加 nil 保护
  - 对 Docker 基础镜像与 Go 依赖做安全加固
  - 作为 RBAC 修复，把 `GetActiveProjectMembers` 限制为仅项目所有者可调用
- **新贡献者：** @Ram04102007、@wingwogus

### 3.29.0 版本（2026 年 5 月）

一个安全补丁和一个新的可观测性特性落在同一个版本里。CVE-2026-33186 通过升级 gRPC 版本完成修补，Prometheus 指标支持连同入门指南一起发布。

更多细节见 [release](https://github.com/litmuschaos/litmus/releases/tag/3.29.0)。

- **主要亮点：**
  - 通过把 `google.golang.org/grpc` 升到 v1.79.3 修补 CVE-2026-33186
  - 修复了并发 reconcile 下允许重复触发混沌实验的 bug
  - 新增「基础设施失联时停止实验」的支持
  - 发布 Prometheus 指标支持，含入门指南与单元测试
  - 修复 CronWorkflow 运行历史页面的白屏 bug
  - 修复 `useRouteWithBaseUrl` 在 `projectID` 或作用域变化时不刷新的问题
- **新贡献者：** @PietroPasotti、@nXtCyberNet、@Coen90、@suhr25、@xorjnox、@dongjune8931

### 3.28.0 版本（2026 年 4 月）

这个版本修复了跨 probe 的 stale config 泄漏，以及 Workflow ADD 事件上的 subscriber 崩溃，另有一次基础镜像升级关掉了一个 Python 漏洞。它还标记了一个新的公开采用者。

更多细节见 [release](https://github.com/litmuschaos/litmus/releases/tag/3.28.0)。

[Canonical](https://www.linkedin.com/company/canonical/)，也就是 Ubuntu 背后的公司，在这个版本正式加入成为 LitmusChaos 采用者。感谢 Pietro Pasotti 促成了这次连接。

- **主要亮点：**
  - 新增 Canonical 作为采用者
  - 修复同一类型多个 probe 之间的 stale config 泄漏
  - 修复 Workflow ADD 事件（带 ChaosEngine 节点）上的 subscriber 崩溃
  - 在平台上添加 VMware logo
  - 把前端基础镜像升级到 ubi9，解决一个 Python 漏洞
  - 修复影响实验编辑与克隆的镜像仓库 bug
- **新贡献者：** @pcandido

### 3.27.0 版本（2026 年 3 月）

Job 定向能力作为新特性落地，同时一批崩溃修复覆盖 subscriber 与 GitOps 同步路径。UI 修复收尾，从项目页白屏到后端 URL 尾斜杠 bug 都有。

更多细节见 [release](https://github.com/litmuschaos/litmus/releases/tag/3.27.0)。

- **主要亮点：**
  - 新增在混沌实验中对 Job 定向的支持
  - 数据库宕机时返回 503，让 probe 检测保持准确
  - 修复 Workflow ADD 事件上由 nil 指针解引用导致的 subscriber 崩溃
  - 移除 CMD probe 命令的 1024 字符上限
  - 修复非法 YAML 语法导致的崩溃，并为其新增错误控制台
  - 通过启用 sync handler goroutine 修复了双向 GitOps 同步问题
  - 修复 `GitMutexLock.Unlock` 中的死锁
  - UI 修复：在 TuneExperiment 中保留 Chaos Checker 容器资源、修复空 `projectID` 导致的白屏、修复后端 URL 尾斜杠问题
- **新贡献者：** @mihir-dixit2k27、@WHOIM1205、@sagar-h007、@biswarup1290dass、@aditya-systems-hub、@mugiwaraluffy56、@r6mez

### 3.26.0 版本（2026 年 2 月）

一个以维护为主的版本：CI 修复、更新贡献者文档、前端构建的清理。没有大特性，只是让流水线保持健康。

更多细节见 [release](https://github.com/litmuschaos/litmus/releases/tag/3.26.0)。

- **主要亮点：**
  - 更新侧边栏布局，并解决一个 Spring Boot 构建失败
  - 更新 CONTRIBUTING.md，补充新的社区会议信息
  - 为 subscriber 的 k8s 操作新增单元测试
  - 修复 start-dev.sh 中的 MongoDB 就绪检查
  - 修复因 YAMLBuilder 模块类型声明重复导致的 TypeScript 报错
  - 为镜像仓库输入新增校验 schema
- **新贡献者：** @Maximus-08、@Abdelrhmansersawy、@Debjyoti2004、@Skyiesac

### 3.25.0 版本（2026 年 1 月）

用一批 ChaosCenter 门户的可靠性修复开启了这一年，包括一个刷新后持续白屏的 bug。此外还上线了新的 CI linter 和一个用于发布制品的 GitHub Action。

更多细节见 [release](https://github.com/litmuschaos/litmus/releases/tag/3.25.0)。

- **主要亮点：**
  - 通过持久化 `projectID` 修复刷新后白屏
  - CI 中新增 Docker linter
  - 修复名称唯一性检查，忽略已删除的实验
  - 新增用于 ChaosCenter 发布制品生成的 GitHub Action workflow
  - 解决 dashboard 表格中的 DOM 嵌套警告
- **新贡献者：** @khtee、@oglok、@shovan-mondal、@xnaveenx、@intojhanurag、@akhilmukkara

## 案例研究与活动亮点

### Flipkart 赢得 CNCF 最终用户案例研究大赛

这半年最大的项目里程碑发生在 2026 年 6 月 18–19 日于孟买举行的 KubeCon + CloudNativeCon India。

Flipkart 被宣布为 [CNCF End User Case Study Contest India](https://www.cncf.io/case-studies/flipkart/) 的获胜者，参赛的是一个基于 LitmusChaos 构建的案例。这次获奖为 Flipkart 和 LitmusChaos 赢得了主舞台的 keynote 时段。

这场演讲题为《From Afterthought to Practice: How Flipkart Built a Multi-tenant Chaos Platform on LitmusChaos》，由 Flipkart 软件开发工程师 Aditya Sridasyam 与 Resilience Testing 负责人 Uma Mukkara 共同交付。

Flipkart 运行着数百个紧耦合的微服务，它们必须扛住 Big Billion Days 与节庆促销带来的流量。过去，韧性是团队在故障发生之后才去处理的事情。为了改变这一点，Flipkart 的中央可靠性工程团队在 LitmusChaos 之上构建了一个集中式混沌平台，并为了让它在自己的规模上运行，做了四项定制：

- 一套混合多租户架构，介于集群级安装与 namespace 级安装之间
- 一套基于 DaemonSet 的高可用模型，用于混沌注入
- 一个 Script Runner 故障，支持动态目标选择与上下文链式传递
- 一个混合 VM 混沌扩展，覆盖不在 Kubernetes 上运行的工作负载

> 💡 **译注**：为什么「混合多租户」值得单独拎出来说？LitmusChaos 原生只有两种安装粒度：集群级（一个 ChaosCenter 管所有 namespace）和 namespace 级（每个团队自己一套）。大规模组织里两者都不合用——集群级意味着中央团队握有对所有业务 namespace 的故障注入权限，权限边界太粗；namespace 级则要维护几十套控制面，升级和审计都变成体力活。所谓「介于两者之间」，本质是重新画一条权限与运维成本的边界，这也是任何要把混沌工程推给多业务线的平台团队迟早要自己动手的地方。

Flipkart 还向上游回贡了五个修复，包括针对项目作用域 probe 唯一性的数据库索引修复，以及标签编辑期间重复名校验的修补。Uma Mukkara 讲述了这类贡献如何回流、又如何让更广泛的社区受益。

参考架构与影响数字见 CNCF 上的 [Flipkart 完整案例研究](https://www.cncf.io/case-studies/flipkart/)。

### KubeCon India 的项目展台

我们在展区的展位两天里来了 100 到 200 位访客。被问得最多的是这些：

- **AI 时代的韧性测试与可靠性：** AI 推理工作负载的失败方式与传统服务不同，展位上大量对话都围绕混沌工程在这件事里处在什么位置。
- **ChaosHub 是默认的故障库：** 对大多数访客来说，这是他们第一次看到 Kubernetes、Linux、AWS、GCP 等等开箱即用的故障有多少。
- **在 CI/CD 中自动化混沌：** 最常见的诉求是怎么把混沌左移。我们带大家过了一遍如何用 LitmusCTL、SDK 和 Terraform 把 LitmusChaos 集成进流水线，而不需要推翻交付流程。
- **工具对比：** 有几场并排讨论，谈 LitmusChaos 相对其他混沌工程工具处在什么位置，以及为什么 CNCF 背书、社区驱动的模式对长期采用很重要。
- **自定义混沌与成熟度：** 对基础设施形态超出默认库的团队，我们聊了怎么构建自定义实验，以及一个成熟的混沌实践在不同阶段长什么样。
- **LitmusChaos MCP：** 我们介绍了 Model Context Protocol 集成，它让工程师可以用自然语言与混沌工程交互并学习相关知识。
- **新的采用者：** 我们分享了 Canonical 最近成为官方采用者的消息，而 Flipkart 当天的 keynote 又给这段对话增加了分量。

## 社区活动与采用

### 线下 meetup 活动

这半年，我们在班加罗尔办了三场 Resilience Testing meetup。

#### **2 月 21 日的 Resilience Testing Meetup**

与 Cloud Computing Circle 合作举办，90 多位工程师参加了一个下午的活动，内容覆盖大规模混沌工程与 AI agent，讲者阵容全部为女性。详情见[这里](https://www.linkedin.com/posts/pritesh-kiri_saturday-morning-90-people-full-house-ugcPost-7431412263766601728-kXNo/)。

#### **4 月 18 日的 Resilience Testing Meetup**

与 Cloud Computing Circle 合办，讲者阵容非常出色。详情见[这里](https://www.linkedin.com/posts/pritesh-kiri_last-weekend-we-hosted-our-3rd-resilience-ugcPost-7451518275970138112-gb3l/)。

#### **5 月 9 日的 Resilience Testing Meetup**

与 Platform and Resilience Engineering 社区合办，110 多人来到 Harness 办公室。详情见[这里](https://www.linkedin.com/posts/pritesh-kiri_110-people-showed-up-at-the-4th-resilience-ugcPost-7459072826696740864-YkH8/)。

### 用户故事：Canonical

[Canonical](https://canonical.com/)，也就是 Ubuntu 背后的公司，在这半年加入成为 LitmusChaos 采用者。该团队正在构建一套 [Juju](https://juju.is/) charmed operator，用来在 Kubernetes 上部署和管理整个 LitmusChaos 控制平面，目标是让混沌工程成为 Juju 生态里的一等公民，与团队已经用声明式方式管理的数据库、可观测性栈并列。Litmus 基于 CRD 的做法与 CNCF 背书的故障目录让它成为自然的选择，Canonical 正在用它证明自己的 charmed operator 能优雅地处理 Day-2 中断，从 leader 故障转移到基础设施故障后的自动恢复。更多细节见[这里](https://github.com/litmuschaos/litmus/issues/2191%23issuecomment-4160226203)。

## 社区会议与内容

- **月度社区会议：** 每月第三个周三举行，时间为 10 PM IST / 6:30 PM CET / 5:30 PM BST / 11:30 AM CT / 9:30 AM PST。录播在 [YouTube 频道](https://www.youtube.com/playlist?list=PLmM1fgu30seVxbGPRTG8sRwILwDTHhuUn)，会议记录在[这里](https://hackmd.io/a4Zu_sH4TZGeih-xCimi3Q%3Fview)。
- **月度贡献者会议：** 每月第二个和最后一个周四举行，时间为 7:00 PM IST / 1:30 PM GMT / 3:30 PM CEST / 9:30 AM ET。[YouTube 上有视频](https://www.youtube.com/playlist%3Flist%3DPLmM1fgu30seUavpD-pBRsmWiUCZ2EaM_G)，会议记录在[这里](https://docs.google.com/document/d/1AoXIPofrl1qEsPENVuYCJJxdB0kTjvRC3j5JRXmz8d4/edit?tab=t.0#heading=h.gjdgxs)。
- **走出去：** 这半年 LitmusChaos 也走出了班加罗尔，在 DevConf India、曼谷的 FOSSASIA、艾哈迈达巴德的 Open Source Days 做了关于 LitmusChaos MCP Server 与混沌工程的演讲，外加 KubeCon India 的 keynote。

## 结语

六个版本、一个新公开采用者、三场坐满的 meetup，以及一场 KubeCon India 的 keynote。这就是 LitmusChaos 2026 年上半年的样子。Flipkart 的故事尤其提醒了人们这个项目为什么存在：在真实规模上跑混沌工程的团队，撞上真实的生产约束，然后把他们学到的东西回贡给上游。

下半年的轮廓已经围绕同一个主题显现：更多生产采用者、更多上游贡献、更多坐满人的房间，大家一起现场排查韧性问题。

继续学习。继续测试。继续构建韧性。

## 与 LitmusChaos 保持联系

- 访问 [LitmusChaos 官网](https://litmuschaos.io/) 了解更详细的信息，以及如何参与社区。
- 加入 Kubernetes Slack 上的 **#litmus** 频道，与社区互动、学习、提问和贡献。
- 关注博客保持更新，也可以在 DEV.to 上使用 **#litmuschaos** 标签投稿你自己的博客内容。
- 填写[这份表单](https://forms.gle/TYGmnCfGjuQDYHMc7)以获取贡献者会议与社区会议的邀请。
- 查看[贡献指南](https://github.com/litmuschaos/litmus/blob/master/CONTRIBUTING.md)开始参与贡献。
- 订阅 [LitmusChaos YouTube 频道](https://www.youtube.com/channel/UCa57PMqmz_j0wnteRa9nCaw)获取最新视频。
- 在 X/Twitter 上关注 [@LitmusChaos](https://twitter.com/LitmusChaos)获取最新社交动态。

---

## 总结

- **节奏本身就是信号**：六个版本每月一版，26 名新贡献者分散在各版本中，而不是集中在一次活动冲刺——这种分布比 star 数更能说明项目造血能力。
- **3.29.0 是上半年技术含量最高的版本**：一个 CVE 修补 + Prometheus 指标落地 + 并发 reconcile 下重复触发实验的 bug 修复，三件事分别对应安全、可观测性、正确性。
- **3.27.0 的 Job 定向**是能力扩展：混沌实验的目标从 Pod/Deployment 扩到 Job，对批处理与离线任务的故障注入才有意义。
- **Flipkart 的案例给出了真实规模的改造清单**：混合多租户、DaemonSet 注入、Script Runner 动态目标、混合 VM 扩展——这四项恰好是「框架默认能力不够用」的地方，比功能清单更有参考价值。
- **Canonical 的加入指向生态位变化**：通过 Juju charmed operator 把 LitmusChaos 控制面纳入声明式管理，意味着混沌工程正在被当作基础设施的常规组成部分，而不是外挂工具。
- 需要注意的边界：这份更新是社区通讯性质，不含性能基准或对比数据；想评估是否采用，应直接看 Flipkart 案例研究与各版本的 release notes。
