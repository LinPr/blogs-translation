# K8s-Infrastructure 工作组介绍

> 原文标题：An Introduction to the K8s-Infrastructure Working Group
> 原文链接：https://kubernetes.io/blog/2020/05/27/an-introduction-to-the-k8s-infrastructure-working-group/
> 发布日期：2020-05-27
> 原文作者：Kiran "Rin" Oliver（Kubernetes Upstream Marketing Team）

---

## 核心要点

- 2018 年 8 月 Google 向 CNCF 提供 900 万美元信用额度用于运行 Kubernetes，其态度是这类项目应由社区自己维护和运营，而不是由单一厂商掌舵。
- 该工作组的治理形状是「跨 SIG 的横向组织」：所有权横跨 Architecture、Contributor Experience、Release、Testing 四个 SIG，由 Steering Committee 批准成立，2019 年正式成为官方工作组。
- 首要任务是把全部项目基础设施**原样**从 Google 拥有的环境迁移到 CNCF 名下，因为不是重写而是搬家，所以第一步是盘点：跑什么、跑在哪、源码在哪、哪些自研、哪些现成、服务之间如何依赖。
- 已落地的成果包括：自动化账单报告、社区自有的 k8s.io / kubernetes.io DNS、社区自有的容器镜像仓库、跑在社区集群上的 publishing-bot 与 gcsweb.k8s.io。
- 最大的障碍是文档而非技术：项目完全由志愿者驱动，迁移对象中有些组件多年未更新、原作者已经离开，导致「怎么运维」这件事本身失传。
- 参与方式很轻：加入 `#wg-K8s-infra` Slack 频道，会议 60 分钟，每两周的周三 8:30 PT / 16:30 UTC。

## 导读

这篇是「K8s-Infrastructure 工作组」系列的第一篇，讲的是 Kubernetes 项目自身那套基础设施由谁拥有、怎么从 Google 手里交到社区手里。它回答了一个平时很少被追问的问题：`registry.k8s.io`、`gcsweb.k8s.io`、`publishing-bot` 这些你天天在用的服务，到底跑在谁的集群上、谁有权改它。文章的核心判断是「迁移的瓶颈不是技术而是文档」——组件能长年不动地跑着是好事，但也意味着没人记得该怎么动它。想参与上游、又不想写 Go 的人，这里是门槛最低的入口之一。

---

*欢迎阅读介绍 K8s-Infrastructure 工作组的新系列的第一篇！*

Kubernetes 在 2014 年成立时，Google 承担了构建并维护「让项目平稳运行所需的基础设施」这项任务。工具本身是开源的，但用来运行这些基础设施的 Google Cloud Platform 项目是内部专用的，这使贡献者无法参与帮忙。2018 年 8 月，Google 授予云原生计算基金会 [900 万美元信用额度用于 Kubernetes 的运营](https://cloud.google.com/blog/products/gcp/google-cloud-grants-9m-in-credits-for-the-operation-of-the-kubernetes-project)。这背后的态度是：像 Kubernetes 这样的项目，应当由社区自己来维护和运营，而不是由某一家厂商来运营。

一群社区成员热情地接下了「共同规划前路」这项任务，他们意识到需要一套[更正式的治理结构](https://github.com/kubernetes/community/issues/2715)。他们组成了一个跨团队的工作组，所有权横跨多个 Kubernetes SIG（Architecture、Contributor Experience、Release 与 Testing）。[Aaron Crickenberger](https://twitter.com/spiffxp) 与 Kubernetes Steering Committee 合作推动了工作组的成立，并与长期合作者 [Davanum Srinivas](https://twitter.com/dims) 共同起草了章程；到 2019 年，工作组正式成立。

## K8s-Infrastructure 工作组处理哪些问题？

团队接下的复杂任务是：管理支撑 Kubernetes 这个项目的、由许多活动部件组成的基础设施。

需求最初来自必要性：他们接手的第一个问题是把项目的全部基础设施从 Google 拥有的环境完整迁移到云原生计算基金会（CNCF）。这样做的目的是让项目能够自我维持，不需要任何单一厂商的直接协助。这项工作可以拆成以下几块：

- 弄清 Kubernetes 项目依赖哪些基础设施。
  - 有哪些应用在跑？
  - 它跑在哪里？
  - 它的源码在哪里？
  - 哪些是自研的？
  - 哪些是现成的？
  - 哪些服务互相依赖？
  - 它是如何被管理的？
- 记录「以社区方式运行这套基础设施」的指南与政策。
  - 我们的访问策略是什么？
  - 我们如何跟踪账单？
  - 我们如何保证隐私与安全？
- 把基础设施原样迁移到 CNCF 名下。
  - 阻力最小的迁移路径是什么？
- 为可持续性改善基础设施的状态。
  - 从「人跑脚本」转向更自动化的 GitOps 模型（一切皆 YAML！）
  - 支持希望开发新基础设施的社区成员
- 记录我们工作的状态，更好地定义目标与完成度指标。
  - 把这项工作传达给[庞大的贡献者社区](https://kubernetes.io/blog/2020/04/21/contributor-communication/)所需要的项目与计划管理

> 💡 **译注**：这里刻意用「工作组（working group）」而不是新建一个 SIG，是因为它要动的东西横跨多个既有 SIG 的边界——集群属于谁（Architecture）、谁能提交变更（Contributor Experience）、发布流水线怎么走（Release）、以及跑在上面的测试设施（Testing）。工作组的章程由 Steering Committee 批准，成员来自各 SIG，因此能就「跨域的公共资源」做决策，而不需要改造任何一个 SIG 的职责范围。

## K8s-Infrastructure 的挑战是文档

工作组试图解决的最关键问题是：这个项目完全由志愿者主导。这导致贡献者、主席以及其他参与者很快就被日程排满。结果是，文档与组织之类的领域常常缺少信息，推进这些事情所花的时间也比团队期望的要长。

一些正在迁移的基础设施已经很久没有更新，其原始作者或直接负责人也已经不再参与 Kubernetes。从「代码可以长期不动地运行」的角度看这是好事，但从迁移的角度看，这让人难以弄清这些组件该如何运维、以及该如何有效地把这些基础设施挪到该去的地方。

文档的缺失正由组员 [Bart Smykla](https://twitter.com/bartsmykla) 正面解决，但显然还需要更多人来支持。如果你正在寻找[参与进来](https://github.com/kubernetes/community/labels/wg%2Fk8s-infra)并学习这套基础设施的方式，你可以成为工作组的新贡献者！

## 庆祝工作组的几项成果

过去几个月里团队取得了值得庆祝的进展。

- K8s-Infrastructure 工作组发布了自动化账单报告，他们每次会议开场都会一起过一遍这份报告。
- k8s.io 与 kubernetes.io 的 DNS 也已完全[归社区所有](https://groups.google.com/g/kubernetes-dev/c/LZTYJorGh7c/m/u-ydk-yNEgAJ)，社区成员可以[提交 issue](https://github.com/kubernetes/k8s.io/issues/new?assignees=&labels=wg%2Fk8s-infra&template=dns-request.md&title=DNS+REQUEST%3A+%3Cyour-dns-record%3E)来管理记录。
- 容器镜像仓库 [registry.k8s.io](https://github.com/kubernetes/k8s.io/tree/main/registry.k8s.io) 同样完全归社区所有，并对所有 Kubernetes 子项目开放使用。
  *注：* 容器镜像仓库已改为 registry.k8s.io，2022 年 8 月 25 日更新。
- 负责把 k8s.io/kubernetes/staging 下的仓库发布到各自顶层仓库（例如 [kubernetes/api](https://github.com/kubernetes/api)）的 Kubernetes [publishing-bot](https://github.com/kubernetes/publishing-bot)，运行在社区拥有的集群上。
- 用于为 Kubernetes 制品提供 GCS bucket 匿名访问的 gcsweb.k8s.io 服务，运行在社区拥有的集群上。
- 还有一套自动推进所有容器镜像的流程。它包括一套完整记录在案、由 Kubernetes 社区管理的基础设施，以及用于分配权限的自动化流程。

下图示意迁移完成后这些服务的归属关系：

{{< figure src="/images/posts/kubernetes/336-an-introduction-to-the-k8s-infrastructure-working-group/01-ownership.svg"
    caption="经由 wg-k8s-infra 迁移的几项服务：DNS、镜像仓库、publishing-bot 与 gcsweb 都跑在社区拥有的集群上，权限与账单由社区流程而非某个厂商管理。" >}}

需要强调的是，上面每一项的「社区所有」都不只是换个账号：DNS 记录由社区成员提 issue 来改，镜像仓库对所有子项目开放，publishing-bot 与 gcsweb 的集群本身也归社区。基础设施的所有权，最终体现在「谁能改它」这件事上。

这些只是 K8s-Infrastructure 工作组当前正在做的事情中的一小部分。

如果你有兴趣参与，请务必加入 [#wg-K8s-infra Slack 频道](https://app.slack.com/client/T09NY5SBT/CCK68P2Q2)。会议时长 60 分钟，每两周的周三 8:30 PT / 16:30 UTC 举行。

为文档而来，为认识支撑 Kubernetes 社区的这套出色基础设施而留下。

---

## 总结

- **这是一次「所有权转移」而非「技术重写」**：工作组要做的不是把工具换掉，而是把运行它们的账号、集群、流水线从 Google 内部项目搬到 CNCF 名下，因此盘点与文档的权重远高于编码。
- **跨 SIG 的横向组织是刻意的设计**：基础设施同时牵动架构、贡献者体验、发布与测试四条线，任何单一 SIG 都无法独立决策，所以章程由 Steering Committee 批准、所有权横跨四个 SIG。
- **已落地的可验证成果有六项**：自动账单报告、社区自有 DNS、社区自有镜像仓库、社区集群上的 publishing-bot、gcsweb.k8s.io，以及镜像自动推进流程。它们共同点是「跑在社区集群上 + 权限由社区流程分配」。
- **文档欠账会直接转化为迁移风险**：组件长期无人改动既是稳定性的证明，也是知识流失的证据；原作者离开后再想迁移，就得先重建「它怎么工作」的认知。
- **参与门槛低**：不需要写 Go，标 `wg/k8s-infra` 标签的 issue 与每两周一次的会议就是入口，文档是最缺人的方向。
- 提醒一句：`registry.k8s.io` 那一条带有一条 2022 年的更新注记，说明镜像仓库地址后来变过；照着更老的教程或清单配置镜像源时，先确认地址是否仍是当前有效的那个。
