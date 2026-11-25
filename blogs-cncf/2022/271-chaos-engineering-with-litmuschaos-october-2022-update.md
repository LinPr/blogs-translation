# LitmusChaos 混沌工程：2022 年 10 月更新

> 原文标题：Chaos engineering with LitmusChaos: October 2022 update
> 原文链接：https://www.cncf.io/blog/2022/11/21/chaos-engineering-with-litmuschaos-october-2022-update/
> 发布日期：2022-11-21
> 原文作者：LitmusChaos maintainers

---

## 核心要点

- LitmusChaos 2.14.0 发布：DNS 实验支持 containerd CRI，http-chaos 实验可在 service mesh 环境执行，网络实验支持在源/目的 FQDN、IP 上指定端口。
- 运维侧增强：chaos-runner Pod 支持自定义 label（`spec.components.runner.labels`）；HTTP probe 用全局 probe timeout 作为响应超时；probe 新增可选 `retry` 参数，允许 0 次重试。
- 依赖与安全：operator-sdk 从 0.15.2 升级到 1.19.0，用于移除间接引入的未授权依赖；chaos-operator 重构了日志与事件创建逻辑。
- ChaosCenter：MyHub 支持只克隆单个分支且深度为 1；httpProbe 的 UI 移除了 responseTimeout 参数，统一走全局超时。
- 10 月最大的事件是 **LitmusChaos 3.0 Beta** 公布，新版本会有完全重做的 UI 控制台，官方正在征集 review 与反馈。
- 社区线下活动重启：11 月 26 日在班加罗尔 Harness.io 办公室举办疫情后首场线下 Chaos Engineering meetup（IST 9:00–13:00）。

## 导读

这是一份典型的社区月度更新：把一个月里散落在 PR、CI 与会议里的变化收拢成一份可检索的清单。技术上有价值的主要是 2.14.0 的那批改动——containerd CRI 支持、service mesh 里的 HTTP chaos、网络实验的端口粒度，以及 probe 语义的几处修正（重试次数、超时来源、命名）。另一半篇幅是社区运营：3.0 Beta 的征集、班加罗尔的线下 meetup、社区会议录像与几段 demo 视频。想跟进 LitmusChaos 的人，读完这份就能知道该看哪几个 PR。

---

在密歇根州底特律举办的 KubeCon North America 2022 之后，LitmusChaos 社区有很多东西要分享，于是又带来了这一期社区月度更新。随着混沌工程社区与 LitmusChaos 社区一同成长，我们感谢这样大规模的参与和深度投入，并致力于让社区繁荣发展、反哺项目本身。

本文用于向社区同步 2022 年 10 月的最新动态，介绍 LitmusChaos 项目近期的进展与更新。

## 关于 LitmusChaos

[**LitmusChaos**](https://litmuschaos.io/) 是一个动态的开源混沌工程平台，通过以受控方式注入混沌工程测试/实验，帮助团队发现基础设施中的薄弱点与潜在故障。LitmusChaos 由云原生创新的理念驱动，并由此提出了云原生混沌工程的原则。混沌工程验证业务服务的韧性，帮助 DevOps 流水线主动构建对软件与基础设施故障更具韧性的代码。

LitmusChaos 项目始于 2017 年底，最初只是为 Kubernetes 提供简单的混沌任务。它在 2020 年成为 CNCF 沙箱项目，并于 2022 年 1 月晋升为 CNCF 孵化项目。如今，它的维护者来自 5 家不同组织，覆盖云原生厂商、解决方案提供商与最终用户。

该项目已有超过 30 家[**组织**](https://github.com/litmuschaos/litmus/blob/master/ADOPTERS.md)在生产环境使用，包括 Adidas、FIS、iFood、Cyren、Intuit、Lenskart、Orange 等大型最终用户，以及 Red Hat、VMware 等技术型组织。

网站：<https://litmuschaos.io>

GitHub：<https://github.com/litmuschaos/litmus>

## LitmusChaos 2.14.0 发布

LitmusChaos 2.13.0 已于 10 月 15 日发布，核心组件、混沌中心（ChaosCenter）与 Litmusctl 都带来了一些重要更新。

一次 Litmus 实验从声明到出结果的链路如下，本期发布说明里的多数改动都落在这条链路的某一段上：

{{< figure src="/images/posts/cncf/271-chaos-engineering-with-litmuschaos-october-2022-update/01-experiment-flow.svg"
    caption="ChaosEngine 声明目标，chaos-operator 建 chaos-runner，runner 拉起 experiment Pod 注入故障，probe 按定义判定是否通过，结果写进 chaos-result——本次发布分别收敛了其中 probe 判定与结果 schema 两段。" >}}

### 发布说明（2.14.0）

#### 核心组件更新

- DNS 实验增加对 containerd CRI 的支持 [litmuschaos/litmus-go#577](https://github.com/litmuschaos/litmus-go/pull/577)
- 支持在 service mesh 环境中执行 http-chaos 实验 [litmuschaos/litmus-go#578](https://github.com/litmuschaos/litmus-go/pull/578)
- 增强网络实验，支持在注入故障时指定源与目的 FQDN/IP 的端口 [litmuschaos/litmus-go#570](https://github.com/litmuschaos/litmus-go/pull/570)
- 新增为 chaos-runner Pod 提供自定义 label 的选项，可在 chaosengine 内的 `spec.components.runner.labels` 中定义 [litmuschaos/chaos-operator#427](https://github.com/litmuschaos/chaos-operator/pull/427)
- 增强 cmdprobe-source Pod，使其继承实验 Pod 的 spec 属性，从而可以继承 ENVs、volumes 与 volumeMounts [litmuschaos/chaos-operator#421](https://github.com/litmuschaos/chaos-operator/pull/421)
- 增强 chaos-result 中 probe 状态的结构表示，新增 probe 结论（verdict）、描述与模式 [litmuschaos/chaos-operator#419](https://github.com/litmuschaos/chaos-operator/pull/419) [litmuschaos/litmus-go#566](https://github.com/litmuschaos/litmus-go/pull/566)
- 将 operator-sdk 版本从 0.15.2 升级到 1.19.0，以移除间接引入的未授权依赖 [litmuschaos/chaos-operator#420](https://github.com/litmuschaos/chaos-operator/pull/420)
- 增强 HTTP probe，使用全局 probe timeout 作为响应超时 [litmuschaos/chaos-operator#422](https://github.com/litmuschaos/chaos-operator/pull/422)
- 在 probe 内新增 probe 重试作为可选参数，支持 0 次重试（单次迭代），并将 `defaultAppHealthCheck` 重命名为 `defaultHealthCheck` [litmuschaos/chaos-operator#424](https://github.com/litmuschaos/chaos-operator/pull/424)
- 重构 chaos-operator，改善日志与事件创建 [litmuschaos/chaos-operator#428](https://github.com/litmuschaos/chaos-operator/pull/428)
- 修复中止（abort）场景下 chaosresult 更新冲突的问题 [litmuschaos/litmus-go#567](https://github.com/litmuschaos/litmus-go/pull/567)
- 修复 probe 失败时 `probeSuccessPercentage` 评估不一致的问题 [litmuschaos/litmus-go#568](https://github.com/litmuschaos/litmus-go/pull/568)
- 修复 stress 实验在 abort 期间未清理全部 stress-ng 子进程的问题 [litmuschaos/litmus-go#569](https://github.com/litmuschaos/litmus-go/pull/569)
- 在 chaosengine 内基于 `appHealthChecks` 参数把稳态检查做成可调项，并从节点与基础设施实验中移除 AUT 状态检查 [litmuschaos/litmus-go#576](https://github.com/litmuschaos/litmus-go/pull/576)


> 💡 **译注**：DNS 实验增加 containerd CRI 支持看似小众，但对生产集群是关键改动。DNS chaos 需要在目标节点上进入容器网络命名空间才能改 `/etc/resolv.conf` 或劫持 DNS 流量，之前这套动作依赖节点上存在 Docker CLI；当集群运行时从 dockershim 换成 containerd 后，实验会直接失败。这类「实验能不能跑」的问题，比「实验跑得好不好」更早劝退用户。

#### ChaosCenter 更新

- 增强 MyHub，支持只克隆单个分支且深度为 1 [#3776](https://github.com/litmuschaos/litmus/pull/3776) [#3792](https://github.com/litmuschaos/litmus/pull/3792)
- 更新 httpProbe 的 UI 页面，从 httpProbes/inputs 中移除 responseTimeout 参数，改用全局超时 [#3796](https://github.com/litmuschaos/litmus/pull/3796)
- 将 probe 重试参数改为可选字段 [#3797](https://github.com/litmuschaos/litmus/pull/3797)

## 致谢

感谢本次发布中既有与新加入的贡献者：

@asashiskumarnaik [@chinmaym07](https://github.com/chinmaym07) [@SaptarshiSarkar12](https://github.com/SaptarshiSarkar12) [@amityt](https://github.com/amityt) [@avaakash](https://github.com/avaakash) [@imrajdas](https://github.com/imrajdas) [@ispeakc0de](https://github.com/ispeakc0de) [@Jonsy13](https://github.com/Jonsy13) [@neelanjan00](https://github.com/neelanjan00) [@uditgaurav](https://github.com/uditgaurav)

### 安装

Litmus-2.14.0（Stable）集群范围 manifest：

```
kubectl apply -f https://raw.githubusercontent.com/litmuschaos/litmus/2.14.0/mkdocs/docs/2.14.0/litmus-2.14.0.yaml
```

或者使用 Litmus-2.14.0（Stable）命名空间范围 manifest：

```
# 创建命名空间，例如 litmus
kubectl create ns litmus

# 若 SELF_AGENT 环境变量为 TRUE，需要安装 CRD
kubectl apply -f https://raw.githubusercontent.com/litmuschaos/litmus/master/mkdocs/docs/2.14.0/litmus-portal-crds-2.14.0.yml

# 安装 ChaosCenter
kubectl apply -f https://raw.githubusercontent.com/litmuschaos/litmus/master/mkdocs/docs/2.14.0/litmus-namespaced-2.14.0.yaml -n litmus
```

### 从 2.13.0 升级到 2.14.0

```
kubectl apply -f https://raw.githubusercontent.com/litmuschaos/litmus/2.14.0/mkdocs/docs/2.14.0/upgrade-agent.yaml
```

## LitmusChaos 社区最新动态

### 社区内容

随着社区不断成长，内容也在增长。这个月社区成员创作了不少精彩内容，提升了 LitmusChaos 在云原生版图上的存在感。以下是社区为社区整理的最新内容：

### CNCF 博客

10 月最重要的公告是 **LitmusChaos 3.0 Beta**。LitmusChaos 维护者公布了下一个大版本 **Litmus 3.0** 的开发计划。项目团队目前正在[征集](https://github.com/litmuschaos/litmus/discussions/3801)围绕这个 Beta 版本的 review、贡献与反馈。Litmus 3.0 将带来全新的 UI 控制台，以及为更直观地创建实验而全面改进的 UX。

延伸阅读：

> [LitmusChaos expands adoption, contributors, and announces 3.0 Beta](https://www.cncf.io/blog/2022/10/26/litmuschaos-expands-adoption-contributors-and-announces-3-0-beta/)

以下是我们 2022 年 9 月的月度更新，欢迎查看：

> [Chaos engineering with LitmusChaos: September 2022 update](https://www.cncf.io/blog/2022/10/14/chaos-engineering-with-litmuschaos-september-2022-update/)

## 混沌工程 Meetup

由于 KubeCon NA 的缘故，10 月没有举办混沌工程 Meetup。LitmusChaos 社区很高兴能在班加罗尔的 Harness.io 办公室举办疫情后的首场线下混沌工程 Meetup，议程涵盖多种用例、用 Litmus 跑 gameday 等丰富内容。

如果你在班加罗尔，别错过这场混沌工程 Meetup。

***时间***：2022 年 11 月 26 日

***时段***：IST 上午 9 点至下午 1 点

***地点***：

*Harness.io*

Indiqube Qrion, Ground Floor

24th Main Rd, Agara Village, 1st Sector, HSR Layout Bengaluru, Karnataka 560102

更多信息与详细议程见：<https://www.meetup.com/chaos-engineering-meetup-group/events/289083048/>

### 社区会议

LitmusChaos 社区会议以每月一次的节奏持续进行，用于讨论最新更新、动态以及社区提出的问题，固定在每月第三个周三举行。欢迎查看 10 月 19 日那场会议的最新内容：会议由 LitmusChaos 维护者 Shubham Chaudhary 详细过了一遍发布说明，随后社区负责人 Prithvi Raj 做了简短的社区更新，最后是开放问答，社区成员分享了用户故事，也列出了推进过程中一些重要的问题。

会议录像：

[LitmusChaos-Community-Sync-up- October 2022| Open Source Chaos Engineering |](https://youtu.be/LhwhBQVTq2Y)

### 视频

社区成员发布了一个 KubeCon NA 播放列表，包含两段有见地的视频，分别介绍 LitmusChaos SDK 与 Online Boutique 示例应用的 demo，让 10 月成为视频内容满满的一个月，对社区而言相当有信息量、也很有用。

- 在这段视频里，LitmusChaos 维护者 Shubham Chaudhary 深入介绍了 LitmusChaos SDK，讲清如何用它创建你自己的实验。

  用例：创建一个 Pod CPU 压力实验，在目标 Pod 内执行并运行 `md5sum` 命令。

  [LitmusChaos SDK Demo](https://youtu.be/3oueCZ-O_gM)

- 播放列表中的第二段视频由 LitmusChaos 维护者 Udit Gaurav 带来，涵盖以下用例：这个 demo 帮助我们理解如何对应用施加负载，并在此基础上做混沌测试。为此，混沌场景先在 boutique 应用的前端服务上启动一个 Forio 负载任务，再对同一服务运行 cpu-chaos 实验，检查负载下的韧性。

  [LitmusChaos Demo on Online Boutique Sample Application](https://youtu.be/100brq0P6cI)

- 社区成员 Dharmesh Vaya 同时也是 Google Developers Program 下知名的讲者，他参加了 Google Cloud Next – Innovators Hive 2022 大会，讲解混沌工程的多个方面，并介绍了 LitmusChaos 项目以及它为什么是开源领域最受欢迎的混沌工具之一。

  [Time for some Chaos!!](https://youtu.be/lbxLc5OLZg4)

- 视频系列的最后一段，是 LitmusChaos 维护者 Uma Mukkara（Harness 混沌工程负责人）在 KubeCon NA 与性能工程专家、知名播客主持人 [Scott Moore](https://www.linkedin.com/in/scottmooreconsulting/) 的简短对谈，聊混沌工程在 KubeCon 上受到的关注：一家公司应该何时、以何种方式把混沌理念引入组织？答案就在这一期里。

  [KubeCon 2022: Litmus Chaos](https://youtu.be/FK7SDtwZm-I)

## 写在最后

10 月发生了很多事情，尤其是 KubeCon NA 的 Chaos Day 同期活动，以及今年 KubeCon NA 上的各种演讲与社区关注。这些内容会在另一篇专门讲 LitmusChaos 在 KubeCon NA 2022 体验的博客中呈现。

LitmusChaos 社区持续成长，来自社区的贡献（issue、建议、PR）源源不断，我们也期待更多成员加入，共同推动项目发展。

欢迎加入 [Kubernetes Slack](https://slack.k8s.io/) 的 #litmus 频道，成为社区的一员。在社区里学习、提问、贡献。

想看如何开始贡献，请查看[贡献指南](https://github.com/litmuschaos/litmus/blob/master/CONTRIBUTING.md)。

## 总结

- **2.14.0 的主线是「让实验在真实集群里跑得动」**：containerd CRI 支持、service mesh 中的 HTTP chaos、网络实验的端口粒度，都是为了让实验适配现代运行时与网格环境。
- **probe 语义被认真修了一遍**：重试次数可选（含 0 次）、HTTP probe 的超时改由全局 timeout 决定、`defaultAppHealthCheck` 更名，`probeSuccessPercentage` 在失败时的不一致也修了。做 CI 门禁的团队应重点关注这几条，它们直接影响判定结果。
- **供应链清理值得学**：把 operator-sdk 从 0.15.2 抬到 1.19.0 的直接动机是移除间接引入的未授权依赖，这类「因为依赖树里混进了许可不明组件」的升级，往往比功能升级更该优先排期。
- **ChaosCenter 的改动偏体验**：MyHub 单分支浅克隆减少拉取量，httpProbe UI 去掉冗余的 responseTimeout，都是降低误配概率的动作。
- **3.0 Beta 是下一个观察点**：重做的 UI 会改变实验创建的心智模型，官方正在讨论区征集反馈，现在参与的成本最低。
- **注意原文的版本号笔误**：小节标题写的是 2.14.0，正文却说「2.13.0 于 10 月 15 日发布」，按上下文这批发布说明对应的是 2.14.0。看发布说明时以 PR 链接为准。
