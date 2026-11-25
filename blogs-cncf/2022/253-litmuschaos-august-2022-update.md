# LitmusChaos 2022 年 8 月更新

> 原文标题：LitmusChaos August 2022 update
> 原文链接：https://www.cncf.io/blog/2022/09/20/litmuschaos-august-2022-update/
> 发布日期：2022-09-20

---

## 核心要点

- LitmusChaos 2.12.0 于 2022 年 8 月 13 日发布，核心组件、ChaosCenter、litmusctl 三条线都有更新。
- 核心组件最大的变化是 HTTP Chaos 引入了 **toxicity**：把 `50` 传给该参数，表示只有一半的 HTTP 请求会被注入故障，而不是每个请求必中。
- HTTP status code 实验支持传入多个状态码并**随机选取**，不再只能固定一个值。
- litmusctl 0.12.0 做了一次大规模命令改名：`agent` → `chaos-delegate`、`workflow` → `chaos-scenario`，旧命令名不再是主路径。
- ChaosHub 目录结构同步调整：`charts/` 改名为 `experiments/`、`workflows/` 改名为 `scenarios/`，用户须在升级到 2.13.0 之前自行迁移。
- 项目已于 2022 年 1 月从 CNCF 沙箱晋升为孵化项目，维护者来自 5 家组织，生产用户超过 30 家，包括 Adidas、FIS、Intuit、Orange。

## 导读

这是 LitmusChaos 社区 2022 年 8 月的月度更新，形式是标准的社区月报：先给项目背景，再逐条列出 2.12.0 的 release notes，最后汇总社区内容、用户故事和线上活动。对已经在用 Litmus 的团队来说，真正需要动手的只有两件事——litmusctl 的命令改名和 ChaosHub 目录结构迁移，后者被明确要求必须在升级到 2.13.0 之前完成。其余部分是生态动态与社区产出，可按需取用。

---

如约而至，我们又带着 LitmusChaos 社区的月度更新回来了。随着混沌工程社区和 LitmusChaos 社区的增长，我们感谢这份大规模的参与和投入，并致力于让社区繁荣发展、反哺项目建设。

本文用于向社区分享 2022 年 8 月的月度更新，同步 LitmusChaos 项目的最新动态与进展。

## 关于 LitmusChaos

[**LitmusChaos**](https://litmuschaos.io/) 是一个动态的开源混沌工程平台，让团队能够以受控方式注入混沌工程测试/实验，从而识别基础设施中的弱点和潜在故障。LitmusChaos 由云原生创新的原则驱动，并催生了云原生混沌工程的原则。混沌工程验证业务服务的韧性，帮助 DevOps 流水线主动构建对软件和基础设施故障更具韧性的代码。

LitmusChaos 项目始于 2017 年末，初衷是在 Kubernetes 中提供简单的混沌作业。它在 2020 年成为 CNCF 沙箱项目，并于 2022 年 1 月晋升为 CNCF 孵化项目。如今，它的维护者来自 5 家不同组织，涵盖云原生厂商、解决方案提供商和最终用户。

该项目已在 30 多家[**组织**](https://github.com/litmuschaos/litmus/blob/master/ADOPTERS.md)的生产环境中使用，包括 Adidas、FIS、iFood、Cyren、Intuit、Lenskart、Orange 等大型最终用户，以及 Red Hat、VMware 等技术组织。

网站：<https://litmuschaos.io>

GitHub：<https://github.com/litmuschaos/litmus>

**LitmusChaos 发布 2.12.0**

LitmusChaos 2.12.0 于 8 月 13 日发布，对核心组件、混沌中心和 Litmusctl 都带来了一些很棒的新更新。

查看 release notes 了解本次发布的更多细节：

## Release Notes（2.12.0）

### 核心组件更新

- 在 HTTP Chaos 实验中加入 toxicity 支持。toxicity 可用于定义应受影响的 HTTP 请求百分比，例如 50% toxicity 意味着只有一半的 HTTP 请求会受影响。[litmuschaos/litmus-go#544](https://github.com/litmuschaos/litmus-go/pull/544)
- 当 HTTP 状态码混沌实验的输入中提供了多个状态码时，引入随机状态码选择。[litmuschaos/litmus-go#545](https://github.com/litmuschaos/litmus-go/pull/545)
- 在 litmus SDK 的 chaoslib 中加入对带 helper pod 的实验的支持；由此，用户可以用同一套 litmus SDK 创建 helper pod 模型的混沌模板。[litmuschaos/litmus-go#546](https://github.com/litmuschaos/litmus-go/pull/546)
- 在 source cmd Probe 中加入 imagePullSecret 支持，用户因而可以用私有镜像运行 cmd probe pod。[litmuschaos/chaos-operator#415](https://github.com/litmuschaos/chaos-operator/pull/415)
- 通过指定创建 k3s 集群的版本来修复 litmus-e2e 流水线和单元测试流水线。[litmuschaos/litmus-e2e#391](https://github.com/litmuschaos/litmus-e2e/pull/391)
- 通过给 chaos-operator 的 service account 授予 finalizer 权限，修复在 openshift-4.x 上的混沌执行问题；随着 litmus 2.11.0 中的 operator 升级，这项要求已被移除。[litmuschaos/chaos-operator#413](https://github.com/litmuschaos/chaos-operator/pull/413)
- 修复构建流水线中由 snyc 和 trivy 检出的 chaos-operator 漏洞。[litmuschaos/chaos-operator#414](https://github.com/litmuschaos/chaos-operator/pull/414)

### ChaosCenter 更新

- 新增按实验单独进行高级调优的特性，支持更多配置项 [#3715](https://github.com/litmuschaos/litmus/pull/3715)
- 新增将远程 ChaosHub 连接到 ChaosCenter 的特性 [#3722](https://github.com/litmuschaos/litmus/pull/3722)
- 新增 API `getServerVersion`，用于获取 GQL server 版本 [#3721](https://github.com/litmuschaos/litmus/pull/3721)
- 为内部 delegate/self-agent 生成端点时默认使用 clusterIP [#3709](https://github.com/litmuschaos/litmus/pull/3709)
- 新增在 openshift 集群中部署执行面所需的额外权限 [#3708](https://github.com/litmuschaos/litmus/pull/3708)
- 将 Chaos-Operator 的 gopkgs 升级到 v2.11.0、Argo 升级到 v3.3.1，减少了 Graphql-server 与 Subscriber 的部分漏洞 [#3718](https://github.com/litmuschaos/litmus/pull/3718)
- 移除 UI 中对 dashboards 与 datasources 配置的支持 [#3716](https://github.com/litmuschaos/litmus/pull/3716)
- 修复使用 dex 或以 email 作为用户名时工作流失败的 bug [#3705](https://github.com/litmuschaos/litmus/pull/3705)
- 修复输入非法 cron 语法时前端崩溃的 bug [#3714](https://github.com/litmuschaos/litmus/pull/3714)
- 修复首次编辑调度时因状态未清理导致的 bug [#3727](https://github.com/litmuschaos/litmus/pull/3727)
- 修复工作流对比图不显示的问题 [#3729](https://github.com/litmuschaos/litmus/pull/3729)
- 修复 install experiments 步骤日志不输出的问题 [#3729](https://github.com/litmuschaos/litmus/pull/3729)
- 修复 admin-account 中用户表停用用户后 UI 不刷新、以及 `created_at` 列显示非法日期的问题 [#3733](https://github.com/litmuschaos/litmus/pull/3733)

### Litmusctl 更新

- 随着 litmusctl 0.12.0 发布，我们按新的术语体系更新了一批命令 ✨：
  - litmusctl connect agent **改为** litmusctl connect chaos-delegate
  - litmusctl disconnect agent **改为** litmusctl disconnect chaos-delegate
  - litmusctl get agents **改为** litmusctl get chaos-delegates
  - litmusctl create workflow **改为** litmusctl create chaos-scenario
  - litmusctl delete workflow **改为** litmusctl delete chaos-scenario
  - litmusctl describe workflow **改为** litmusctl describe chaos-scenario
  - litmusctl get workflows **改为** litmusctl get chaos-scenarios
  - litmusctl get workflowruns **改为** litmusctl get chaos-scenario-runs
  - litmusctl upgrade agent **改为** litmusctl upgrade chaos-delegate
- 改进 upgrade chaos-delegate、describe chaos-scenario 和 disconnect agent 命令的错误处理逻辑。[litmuschaos/litmusctl#81](https://github.com/litmuschaos/litmusctl/pull/81)
- 在 upgrade chaos-delegate 命令中新增 `--kubeconfig` 标志。[litmuschaos/litmusctl#89](https://github.com/litmuschaos/litmusctl/pull/89)
- 修复 SelfSubjectAccessReviews 函数中传 namespace 的问题。[litmuschaos/litmusctl#82](https://github.com/litmuschaos/litmusctl/pull/82)
- 当已安装的 litmusctl 版本与已安装的 litmus 控制面不兼容时，litmusctl 现在会给出提示。[litmuschaos/litmusctl#84](https://github.com/litmuschaos/litmusctl/pull/84)
- 用户可以在 readme 中查看兼容性矩阵，也可以用 `litmusctl version` 命令查看。[litmuschaos/litmusctl#84](https://github.com/litmuschaos/litmusctl/pull/84)

用户也可以在 readme 中找到这些命令：<https://github.com/litmuschaos/litmusctl#readme>

注意：除了上述术语更新，我们还会调整 ChaosHub 的目录结构，以提升实验与场景的可读性和可扩展性。在即将发布的版本中，`charts` 目录将改名为 `experiments` 目录，`workflows` 将改名为 `scenarios` 目录。同样的改动已经在 ChaosHub 的 [2.11.0](https://github.com/litmuschaos/chaos-charts/tree/v2.11.x) 分支/版本中完成。因此，请用户先按提供的改动升级自己的 ChaosHub 目录结构，再升级到即将发布的 ChaosCenter 2.13.0 版本。

> 💡 **译注**：改名不是单纯的措辞洁癖。Litmus 原本用 Argo Workflows 承载混沌流程，`workflow` 一词在用户那里既指「Argo 的工作流对象」又指「一次混沌场景」，排查问题时经常对不上号。改成 `chaos-scenario` 后，术语和背后的 CRD 就不再共享一个名字，同时 `delegate` 取代 `agent` 也避免了和监控 agent 混淆。代价是一次破坏性变更：CI 里写死的 `litmusctl create workflow` 会失效，且 ChaosHub 目录名变化意味着旧的 Git 路径引用全部要跟着改。

## 致谢！

感谢为本版本做出贡献的现有和新加入的贡献者——[@dnielsen](https://github.com/dnielsen) [@deividMatos](https://github.com/deividMatos) [@amityt](https://github.com/amityt) [@Saranya-jena](https://github.com/Saranya-jena) [@SarthakJain26](https://github.com/SarthakJain26) [@Adarshkumar14](https://github.com/Adarshkumar14) [@imrajdas](https://github.com/imrajdas) [@Jonsy13](https://github.com/Jonsy13)

完整变更记录：[2.11.0…2.12.0](https://github.com/litmuschaos/litmus/compare/2.11.0...2.12.0)

### 安装

Litmus-2.12.0（Stable）集群范围 manifest：

```
kubectl apply -f https://raw.githubusercontent.com/litmuschaos/litmus/2.12.0/mkdocs/docs/2.12.0/litmus-2.12.0.yaml
```

或者

Litmus-2.12.0（Stable）命名空间范围 manifest：

```
#Create a namespace eg: litmus
kubectl create ns litmus
#Install CRDs, if SELF_AGENT env is set to TRUE
kubectl apply -f https://raw.githubusercontent.com/litmuschaos/litmus/master/mkdocs/docs/2.12.0/litmus-portal-crds-2.12.0.yml
#Install ChaosCenter
kubectl apply -f https://raw.githubusercontent.com/litmuschaos/litmus/master/mkdocs/docs/2.12.0/litmus-namespaced-2.12.0.yaml -n litmus
```

### 从 2.11.0 升级到 2.12.0

```
kubectl apply -f https://raw.githubusercontent.com/litmuschaos/litmus/2.12.0/mkdocs/docs/2.12.0/upgrade-agent.yaml
```

**LitmusChaos 社区最新动态**

**用户故事：**

下面是 CI&T 以及 AB-Inbev 分享的采用者故事预览，讲他们如何使用 LitmusChaos：

*在评估了一些混沌工程工具之后，我们选择了 LitmusChaos，因为它更成熟，能满足我们的大部分需求。我们正处于实施、配置和流程定义阶段。*

*AB-Inbev 的 BEES 是一个拥有数百个微服务的大项目，在这个进程中适配 Litmus 是个很大的挑战，需要做定制化，并依靠 Litmus 社区的帮助来演进这个工具，从而达成让它服务于各团队的目标。*

*让我们选择 Litmus 的几点原因：*

- *基于 K8S 资源*
- *SSO*
- *攻击可定制、攻击可并行*
- *可安装到多个集群*
- *GitOps*

**社区内容**

随着社区持续增长，内容也在增长。过去一个月里，社区成员创作了一些出色而令人兴奋的内容，提升了 LitmusChaos 在云原生版图上的存在感。看看社区为社区精选的所有最新内容：

**CNCF 博客：**

这是我们 2022 年 7 月的月度更新，看看 LitmusChaos 7 月更新博客：<https://www.cncf.io/blog/2022/08/11/litmuschaos-july-2022-update/>

**混沌工程 Meetup：**

为了传播混沌工程的知识，我们发起了每月组织[混沌工程 Meetup](https://www.meetup.com/chaos-engineering-meetup-group/) 的倡议，聊一切与混沌工程相关的话题，并超越 LitmusChaos 的范围，给社区一个学习混沌原则、概念和更大图景的机会。

在上一期混沌工程 Meetup 中，我们请到 Harness 的 LitmusChaos 项目核心贡献者，分享了对 Litmus SDK 以及最新 HTTP 混沌实验的精彩洞见。以下是议程概览：

主题——Bring Your Own Chaos With Litmus SDK，讲者 Shubham Chaudhary

简介——如果你在找一个能生成自定义混沌实验的 SDK，Litmus SDK 可以帮你。本次演讲将解释用 Litmus SDK 生成新自定义混沌实验的过程。

主题：HTTP Chaos using LitmusChaos，讲者 Akash Srivastava

简介：如果你想测试应用会如何处理损坏的 API 或不正确的数据，HTTP Chaos 就是为此而来。本次演讲将覆盖可以修改响应状态码、响应体或响应头的 HTTP 实验，并随后在一个简单应用上做实机演示。

看看混沌工程 Meetup 八月期的录像：

[Chaos Engineering Meetup – August 2022 Edition](https://youtu.be/GGMFHmbMn4c)

**社区会议：**

LitmusChaos 社区会议以每月一次的节奏继续召开，讨论最新更新、动态以及社区提出的问题。会议在每月第三个周三举行。看看我们 8 月 17 日上一场社区会议的最新内容。会议以社区负责人 Prithvi Raj 的社区动态快报开场，随后由核心贡献者 Vedant Shrotria（Harness 高级软件工程师）详细讨论 release notes。

看看这次会议的录像：

[LitmusChaos-Community-Sync-up- August 2022| Open Source Chaos Engineering |](https://youtu.be/WWTrSTPchSA)

**博客：**

GCP IAM Integration for LitmusChaos with Workload Identity：

<https://dev.to/litmus-chaos/gcp-iam-integration-for-litmuschaos-with-workload-identity-2eai>

**视频：**

八月是一个充满精彩视频的月份，事实证明这些视频对社区非常有信息量且有用。以下是当月推动社区互动的三个热门视频：

在这个视频里，Sayan Mondal（LitmusChaos 贡献者）用几分钟讲解了 LitmusChaos 项目。如果你想快速开启用 LitmusChaos 做混沌工程的旅程，这是最好的入门视频之一：

[LitmusChaos Overview in Under 10 Minutes | Chaos Engineering Made Easy](https://youtu.be/hyZVvWwG4OQ)

**什么是混沌工程？它从何而来？如何参与？**

在这一期由 [@kunalstwt](https://twitter.com/kunalstwt) 主持的 Open Source Cafe 中，LitmusChaos 社区的 Prithvi Raj 和 Neelanjan Manna 加入进来，聊了混沌工程的一切以及 LitmusChaos 提供的特性。

[Introduction to Chaos Engineering With @Litmus Chaos](https://youtu.be/7UKYnbUbzFM)

视频系列的最后一个，是 [Sayan Mondal](mailto:sayan.mondal@harness.io) 和 Neelanjan Manna 在 CNCF Webinar 上做的详尽项目更新，他们分享了项目近期的完整进展，并带了一个有趣的演示：

[Project Update: The latest on Chaos Engineering with LitmusChaos](https://youtu.be/t8F0FAw6K6E)

**最后……**

LitmusChaos 社区在来自社区的精彩贡献（issue、建议、PR）中持续成长，并期待更多成员加入、为项目的发展做出贡献。

加入 [Kubernetes Slack](https://slack.k8s.io/) 的 #litmus 频道，成为社区的一员。在参与社区的过程中学习、提问、贡献。

查看[贡献指南](https://github.com/litmuschaos/litmus/blob/master/CONTRIBUTING.md)开始贡献。

---

## 总结

- **本次要动手的只有两件事**：litmusctl 0.12.0 的命令改名（`agent`→`chaos-delegate`、`workflow`→`chaos-scenario`），以及 ChaosHub 目录结构调整（`charts/`→`experiments/`、`workflows/`→`scenarios/`）。后者被明确要求在升级到 2.13.0 之前完成，属于硬性前置条件。
- **HTTP Chaos 的两个实质增强**：toxicity 让「只有一部分请求被注入故障」成为可调参数，配合多状态码随机选择，能把「API 完全挂掉」这类不真实的故障改成「10% 的请求返回 500」这种更接近生产事故的形态。
- **0.12.0 的兼容性护城河**：litmusctl 现在会主动检测自身版本与控制面版本是否匹配，并在不兼容时提示，同时提供兼容性矩阵。这降低了「CLI 太新/太旧导致操作无声失败」的概率。
- **月报的读法**：release notes 里的 fix 列表（例如 openshift-4.x finalizer 权限、dex 邮箱用户名、cron 语法崩溃）多数是特定环境才踩得到的坑，扫一眼标题即可；真正需要留意的是标注了「移除」「改名」的条目。
- **项目水位**：2022 年 8 月时 LitmusChaos 刚晋升 CNCF 孵化项目半年多，30+ 生产用户、维护者来自 5 家组织，正处在从「能用」走向「好用」的阶段——这也解释了为什么这个版本的重点是术语统一和 UI 细节修复，而不是新架构。
