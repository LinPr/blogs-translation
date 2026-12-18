# 面向 Kubernetes 环境的分布式性能测试：Grafana k6 Operator 1.0 来了

> 原文标题：Distributed performance testing for Kubernetes environments: Grafana k6 Operator 1.0 is here
> 原文链接：https://grafana.com/blog/distributed-performance-testing-for-kubernetes-environments-grafana-k6-operator-1-0-is-here/
> 发布日期：2025-09-16

---


## 核心要点

- 截至本文撰写时，k6 Operator 代码库共有 63 位外部贡献者，328 个已合并的 PR 中有 99 个来自这些社区成员
- 完整的修复在社区贡献者的帮助下发布于 v0.0.9，至今仍是这个项目所克服过的最复杂的挑战
- 现在，我们承诺采用更可预期的节奏——每 8 周发布一个新的次版本
- k6 Operator 1.0 的准备过程中带来了一些破坏性变更（breaking change），但它们都已在 operator 之前的版本中发布过了
- 1.0 版本本身包含 bug 修复和其他改进，例如 Helm chart 的新配置项，以及可以在 PrivateLoadZone 测试中传入组织专属的 metrics 聚合变量

## 导读

性能测试对于构建可靠的应用程序至关重要，但要做大规模测试——尤其是在现代 Kubernetes 环境里——却并不容易。比如：你如何跨多个节点协调测试？如何在不牺牲安全性的前提下压测私有服务？甚至如何同时做到这两点？而最重要的是，**如何在不让技术栈背负过多运维复杂度的前提下完成这些事**？（全文分 4 个小节展开。）

---

这就是 [Grafana k6 Operator](https://github.com/grafana/k6-operator) 登场的地方。它最初只是 k6 开发者布道师 [Simon Aronsson](https://github.com/simskij) 在 2020 年的一个实验，如今已经成长为一个强大的开源项目，让你可以直接在 Kubernetes 集群上更轻松地运行、管理和扩展分布式性能测试。今天，我们很自豪地宣布：k6 Operator 正式达到 [1.0 版本](https://github.com/grafana/k6-operator/releases/tag/v1.0.0)。🎉

本文会带你看清 k6 Operator 是怎么工作的、这些年来它如何演进，以及 1.0 版本带来了什么新东西。

## k6 Operator 是什么，它如何工作？

[Grafana k6](https://grafana.com/products/k6/?pg=blog&plcmt=body-txt) 是一个开源的负载与性能测试平台。而 [k6 Operator](https://github.com/grafana/k6-operator) 具体来说是一个 [Kubernetes operator](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/)，你可以用它在你自己的 Kubernetes 集群里运行分布式 k6 测试。

当你的应用部署在 Kubernetes 上时，k6 Operator 让你可以**在同一个环境里**部署和管理 k6 测试。它的工作方式是：用一个 [Custom Resource Definition（CRD）](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/) 描述一次测试运行，然后引导（bootstrap）出执行它所需的一组 pod。

k6 Operator 定义了两个主要 CRD：

- **`TestRun`**：以声明式方式[在 Kubernetes 中运行一个 k6 测试](https://grafana.com/docs/k6/latest/set-up/set-up-distributed-k6/?pg=blog&plcmt=body-txt)。就目前而言，只要你有一个 Kubernetes 集群，`TestRun` CRD（如下图所示）就是用 OSS 工具运行分布式 k6 测试**最简单的方式**。
- **`PrivateLoadZone`**：注册一个 [Private Load Zone（PLZ）](https://grafana.com/docs/grafana-cloud/testing/k6/author-run/private-load-zone/?pg=blog&plcmt=body-txt)，使得 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt)——由 k6 OSS 驱动的全托管性能测试平台——可以在你的 Kubernetes 集群内运行测试。这样你就可以用一条简单的 `k6 cloud run` 命令完成测试，而不必手工创建 `TestRun` 这类 Kubernetes 资源。

![一张示意图，展示 TestRun CRD 的工作流程：Kubernetes 集群中含 k6 Operator、initializer pod、starter pod、runner pod，以及通过 HTTP 和日志连接的私有服务。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1280x1098%2F6e7e8ccada%2Ftestrun-crd-diagram.jpg&w=3840&q=75)

下图把 `TestRun` 的生命周期展开，可以看到 operator 如何按阶段"造"出不同的 pod：

```
                     kubectl apply -f testrun.yaml
                                │
                                ▼
   ┌────────────────────────────────────────────────────────────┐
   │                  Kubernetes 集群                            │
   │                                                            │
   │   ┌──────────────────┐                                     │
   │   │   k6 Operator    │  watch  TestRun CR                  │
   │   │   (controller)   │                                     │
   │   └────────┬─────────┘                                     │
   │            │ ①先创建                                        │
   │            ▼                                               │
   │   ┌──────────────────┐   ②分发测试脚本/配置                  │
   │   │ initializer pod  │──────────────┐                      │
   │   └────────┬─────────┘              │                      │
   │            │ ③启动                   │                      │
   │            ▼                        ▼                      │
   │   ┌──────────────────┐   ④ 协调     ┌──────────────────┐    │
   │   │   starter pod    │─────────────▶│   runner pods    │    │
   │   │  (可选，分布式)   │              │  runner-0/1/2…   │    │
   │   └──────────────────┘              └────────┬─────────┘    │
   │                                              │ HTTP/VU 流量  │
   └──────────────────────────────────────────────┼─────────────┘
                                                  ▼
                                    ┌──────────────────────────┐
                                    │  私有服务（集群内）        │
                                    │  无需对外暴露即可压测      │
                                    └──────────────────────────┘
```

关键在于**所有 runner pod 都留在集群内**：测试脚本由 initializer 分发、由 starter 协调各 runner 同步起跑，因此流量走的是集群内部网络，**不需要为了压测而把私有服务暴露到公网**。

总体来看，k6 Operator 最大的优势是它[简化了跨多台机器运行分布式 k6 测试](https://grafana.com/docs/k6/latest/set-up/set-up-distributed-k6/?pg=blog&plcmt=body-txt)这件事。这些测试之间保持完全同步，从而在规模上依然得到准确可靠的结果。它同时也简化了**私有网络内**应用的测试，不必破坏安全或隐私策略。

最后，如上所述，k6 Operator [可以与 Grafana Cloud k6 集成](https://grafana.com/docs/k6/latest/set-up/set-up-distributed-k6/usage/k6-operator-to-gck6/?pg=blog&plcmt=body-txt)，让你把这些好处与 Grafana Cloud k6 额外的[功能集](https://grafana.com/docs/grafana-cloud/testing/k6/?pg=blog&plcmt=body-txt)结合起来。

## k6 Operator 的演进：一个社区驱动的项目

Kubernetes operator 是一门相对较新的技术，关于它们应该如何实现并没有正式的规范。可以这么说：**我们是在用户社区不断壮大的同时，一起积累对它的认识的**。这些年里越多人使用 k6 Operator、并友善地给出反馈，我们就越清楚缺什么、哪里可以改进。

在开发 k6 Operator 的过程中发生过几次重大变化。其中最大的难关出现在 2023 年，我们内部称之为「idempotency epic」（幂等性史诗）。**Kubernetes operator 本应是幂等的，但它所交互的那个 API 并不是**。完整的修复在社区贡献者的帮助下发布于 [v0.0.9](https://github.com/grafana/k6-operator/releases/tag/v0.0.9)，至今仍是这个项目所克服过的最复杂的挑战。

其他重大变化都是为了提升可用性，比如支持现代的安装方式：一个简单的[打包文件](https://grafana.com/docs/k6/latest/set-up/set-up-distributed-k6/install-k6-operator/?pg=blog&plcmt=body-txt/#deploy-with-bundle)（只需一条 CLI 命令，适合快速原型验证或复杂环境），以及用于管理 Kubernetes 应用的 [Helm chart](https://grafana.com/docs/k6/latest/set-up/set-up-distributed-k6/install-k6-operator/?pg=blog&plcmt=body-txt/#deploy-with-helm)。

开源社区在 k6 Operator 的演进中扮演了关键角色。截至本文撰写时，k6 Operator 代码库共有 **63 位外部贡献者**，328 个已合并的 PR 中有 **99 个**来自这些社区成员。他们为 CRD 扩展了新特性、修复了 bug、打磨了 Helm chart，而且常常**把自己提出的需求自己实现了**——从 [init container](https://github.com/grafana/k6-operator/pull/184) 到[增强的 affinity 规则](https://github.com/grafana/k6-operator/issues/168)。

特别感谢 [Hans Knecht](https://github.com/knechtionscoding)，他在 2021 年为 k6 Operator 打下了基础，包括最初的 Istio 支持与 CI 流水线；也感谢 [Rogerio Kino](https://github.com/knmsk)，他提交了外部贡献者中最大的一个 PR，即 Helm chart 的初始实现。

当然，还有无数其他人在这个过程中塑造了 k6 Operator，我们向每一位贡献者致以诚挚的谢意。💛💙

## k6 Operator 1.0 有哪些新东西？

k6 Operator 1.0 的准备过程中带来了一些破坏性变更（breaking change），但它们都已在 operator 之前的版本中发布过了。

1.0 版本本身包含 bug 修复和其他改进，例如 Helm chart 的新配置项，以及可以在 `PrivateLoadZone` 测试中传入组织专属的 metrics 聚合变量。但**最主要的变化在于我们对版本管理、发布节奏与维护更新的承诺**。

### 定期维护更新

k6 Operator **不依赖**最新版本的 Kubernetes 才能运行。因为我们对这个 operator 的目标是简化你的 k6 测试之旅，而不是逼着你升级 Kubernetes。

不过我们清楚 Kubernetes 生态在不断演进，因此会有定期的维护更新，以确保 k6 Operator 包含来自 Kubernetes 社区的最新 bug 修复与重大改进。

如果 Kubernetes 发布了一个新特性，并且它在 k6 Operator 的场景下确实值得复用，那么它会在某次维护更新或收到用户特性请求时被考虑。想了解更多关于我们维护策略的内容，请查看[这份文档](https://github.com/grafana/k6-operator/blob/main/docs/maintenance.md)。

### 支持语义化版本

k6 Operator 现在遵循[语义化版本 2.0](https://semver.org/#semantic-versioning-200)。总体而言，这意味着我们对 k6 Operator 未来发展的方式有了更强的一致性保证。此外，语义化版本现在会通过相应版本号的递增来传达一次发布的影响范围。下面简要总结这对 k6 Operator 具体意味着什么。

主版本号（major）递增可能发生在以下情况：

1. 现有 CRD 类型发生版本升级。
2. 现有 CRD 类型发生重大向后不兼容变更，无论其版本如何。
3. 应用功能发生重大变化。
4. 由 Grafana Labs 内部优先级决定的其他重大变化。

新特性或改进会以次版本号（minor）递增的形式发布。如果正在为某个重大破坏性变更做准备，那么会在之前的某个次版本里提前给出弃用警告（deprecation warning）。Bug 修复则以补丁版本（patch）发布。

需要说明的是，破坏性变更可以有不同的类型，而「破坏性变更」的含义可能取决于各自的定义。具体到 k6 Operator 项目，它里面有若干种 API。**我们保留这样的权利：当某个破坏性变更很小、且仅局限于 `v1alpha1` 版本的某个 CRD 类型时，可以在次版本中发布它**。但任何重大破坏性变更都将触发一次主版本发布。

想了解更多关于我们的版本策略与稳定性保证，请访问[这份文档](https://github.com/grafana/k6-operator/blob/main/docs/releases.md)。

### 更可预期的发布节奏

过去，k6 Operator 的发布通常由合并进 main 分支的工作量驱动：如果合并数量不够，就不发版。现在，我们承诺采用更可预期的节奏——**每 8 周发布一个新的次版本**。

反过来说，我们**不承诺**每个次版本都包含新特性：它可能只是一次简单的维护更新，但仍会按计划作为次版本发布。新特性的规律性取决于用户需求与内部优先级排序，并可能发生变化。

补丁版本——尤其是在遇到 bug 时——可以更频繁地发布。如果有严重 bug，我们会尽快推出补丁版本。

主版本发布目前没有固定的计划。一旦关于下一个主版本有明确安排，我们会与社区分享。

即使我们在演进发布流程，我们依然坚持「用户优先」的方式，并通过 issue、PR 和 release notes 保持直接沟通。我们仍会密切关注并仔细评估每一个使用场景，再决定是否加入新特性，尤其是在涉及 CRD 破坏性变更时。我们会继续通过 GitHub 公布任何弃用或重大变更——另外请放心，release notes 依然会手写，并且依然带 emoji！

## 下一步

我们已经发布了一份关于如何升级 k6 Operator 的[指南](https://grafana.com/docs/k6/latest/set-up/set-up-distributed-k6/upgrade-k6-operator/?pg=blog&plcmt=body-txt)——这是一项用户长期以来一直想要的内容。你也可以参考 [1.0 发布说明](https://github.com/grafana/k6-operator/releases/tag/v1.0.0)了解本次发布的更多细节。

最后，再次感谢所有社区成员这些年帮助塑造了 k6 Operator。我们很高兴与你分享这个里程碑，并期待继续协作。

测试愉快！

> 💡 **译注**：**「idempotency epic」这个说法值得单独理解，因为它是理解「云原生 operator」这个范式的关键入口**。**Kubernetes 的整个控制循环（control loop）建立在「调和」（reconcile）这个概念上**：controller 不断比较「期望状态」与「实际状态」，然后采取动作消除差异。**这个模型天然要求幂等**——因为 controller 会**反复**执行 reconcile（每隔几秒、或在任何事件后），所以「创建 3 个 runner pod」这个动作不管执行 1 次还是 10 次，结果都必须是 3 个 pod，而不是 30 个。**而文中说 "the API that k6 Operator interacts with isn't [idempotent]"**——这里的 API 指的是 **Grafana Cloud k6 的云端 API**（用于 PLZ 场景下发测试、上报结果）。**云 API 的天然语义是「每次调用都创建一条新记录」**（想想 `POST /tests`），于是当 operator 因为某种原因重试（网络抖动、超时、被中断的 reconcile），就会**在云端多出一份重复的测试任务**——**用户看到的是"我明明只跑了一次，怎么跑了三遍、还多花了两倍的钱"**。**这类问题极难发现**，因为它只在失败重试路径上出现，正常路径完全看不出来。**解决它需要引入某种「客户端生成的唯一标识」**——让服务端能识别"这个请求我已经处理过了"，也就是**幂等键（idempotency key）**。**这解释了为什么它被称为"最复杂的挑战"**：它不是一个功能，而是**要在两个语义不一致的系统（声明式的 K8s 与命令式的云 API）之间架一座桥**，而且要改的是所有调用路径。**这是所有"用 operator 包装非云原生系统"的项目都会遇到的同构问题**，值得记住。

> 💡 **译注**：**`TestRun` 与 `PrivateLoadZone` 这两个 CRD 的区别，本质上对应了「自建」与「托管」两条路径，值得对照理解**。**`TestRun`**：你在自己的集群里声明"跑这个测试"，operator 造 pod、跑完、收结果——**全部发生在你的集群，Grafana 不参与**。这是纯 OSS 用法，**适合已经把 CI/CD 建在 K8s 上、且不希望测试数据外流的团队**。**`PrivateLoadZone`**：你在集群里"注册"一个负载区，于是 Grafana Cloud k6 **可以把测试任务调度到你的集群里执行**——**控制面在云端（你怎么配置、怎么看结果、怎么做脚本版本管理），数据面在你自己的集群（流量从哪发出去）**。**这个拆分非常经典，它同时解决了两个相反方向的诉求**：一方面，**合规/安全团队要求"压测流量必须从我们的网络里发出"**（测内网服务、测受 IP 白名单保护的系统，流量必须来自"内部"）；另一方面，**工程团队又不想自己维护一套测试调度、结果存储、报告展示的系统**。**`PrivateLoadZone` 就是这两者的交点：把"执行位置"留在本地，把"管理能力"交给云**。**注意一个实际推论**：用 PLZ 时，命令行仍然是熟悉的 `k6 cloud run`，**用户完全感觉不到自己跨了两个环境**——**这是好的抽象的标志：能力边界扩展了，但心智模型没有变复杂**。**文中把这条明确写成"rather than create a TestRun Kubernetes resource manually"，正是在强调这一点：PLZ 的价值不是"多了一个 CRD"，而是"你不再需要懂 CRD"**。

> 💡 **译注**：**「每 8 周发一个次版本」这条承诺的分量，比它看起来重得多，因为它改变了「发布」这件事的含义**。文中对过去的描述很坦率：「发布由合并进 main 的**工作量**驱动，如果合并数量不够就不发版」。**这是绝大多数开源项目（以及很多商业产品）的真实状态**——**版本号是"成果的副产品"，而不是"时间的函数"**。**这带来几个具体问题**：**（1）下游无法做计划**——运维团队想知道"下个季度要不要安排升级窗口"，但你无法回答；**（2）版本号失去信息量**——从一个版本到下一个版本可能隔了 3 周也可能隔了 8 个月，光看版本号完全无法判断「我要不要现在升级」；**（3）"憋大招"效应**——为了凑一个"像样的版本"，维护者会倾向于把改动攒起来一起发，于是**每个版本都变得更大、更难验证、更容易出问题**。**改成固定节奏后，逻辑反过来了：版本是"时间的函数"**，**这就允许"空的次版本"存在**——文中特意点明「我们不承诺每个次版本都包含新特性，它可能只是一次维护更新」。**这句话看着像免责声明，其实是最重要的部分**：**只有当"一个版本可以什么都不带"被明确允许，固定节奏才可能真正维持下去**；否则维护者一旦遇到"这 8 周没啥可发的"，就会被迫拖延或硬塞功能。**同时它也让下游获得了一个可依赖的节奏**——「每 8 周有一个版本，其中可能没有新功能，但一定有 bug 修复」。**这是"可预期性"优于"信息密度"的典型取舍**。

> 💡 **译注**：**语义化版本那一段里有个容易被跳过的细节，但它恰恰是 SemVer 在真实项目中"必须被软化"的地方**：文中说**「我们保留这样的权利：当破坏性变更很小、且仅局限于 `v1alpha1` 版本的某个 CRD 类型时，可以在次版本中发布它」**。**严格按 SemVer 2.0 的字面意思，只要不兼容，就该升 major**。**但把这个规则套到 Kubernetes CRD 上会立刻撞墙**：**（1）大量 CRD 都处于 `v1alpha1`，而 alpha 的契约本来就是"随时可能变"**——如果每次改 alpha 字段都要升 major，那 major 号会涨到几十，**版本号彻底失去意义**（想想 Chrome 那种大版本号，没人真的用它在判断兼容性）。**（2）CRD 有 `v1alpha1`/`v1beta1`/`v1` 这样自带的成熟度分级**，**这个分级本身就在表达"稳定性承诺的强弱"**，SemVer 的 major/minor 只是把它重复表达了一遍，两者会打架。**（3）"破坏性"本身取决于使用者的用法**——删一个没人用的字段算不算破坏性？**这没有客观答案**。**所以文中的处理方式是：把 SemVer 当作"承诺的方向"，而不是"数学公理"**——**真正的重大破坏一定升 major（这条不移），而"仅限 alpha 类型的小改动"留一个例外，并且这个例外被写进文档、被公开声明**。**这个做法值得学习的地方在于它的"诚实"**：**与其假装严格遵循 SemVer 然后在实践中偷偷破例，不如一开始就把例外写清楚**。**对使用者的实际建议**：**看到 `v1alpha1` 的东西，就默认它可能在任何 minor 版本里变**，别指望 SemVer 保护你。

> 💡 **译注**：**最后，这篇发布公告里最值得注意的其实不是 1.0 本身的功能（文中坦承 1.0 主要是 bug 修复和 Helm 配置改进），而是「63 位外部贡献者 / 328 个 PR 中 99 个来自社区」这组数字，以及那个关于贡献者的细节：「他们常常把自己提出的需求自己实现了」**。**这组比例（约 30% 的 PR 来自外部）在 CNCF 生态的项目里属于健康水平，而它揭示的是一个项目的"代谢方式"**：**当用户不只是报 bug、而是直接提 PR 时，项目就获得了额外的产能，而这份产能恰好投向了"内部团队优先级排不上、但对用户很痛"的长尾需求**——文中举的两个例子（init container 支持、增强的 affinity 规则）**都不是"酷炫的新功能"，而是"部署在真实集群里绕不过去的细节"**。**这也解释了为什么维护者愿意在发布公告里花整整一段点名感谢两位具体贡献者，并说清他们各自做了什么**：**这是在明确"什么样的贡献是被看见、被记住的"**，对社区是一种信号。**同时文中也给了另一个同样重要的信号——「我们会仔细评估每个使用场景，尤其是涉及 CRD 破坏性变更时」**。**这两句话合起来才是完整的态度：欢迎你来改，但改什么、怎么改，仍然要过设计评审**。**对于一个已经达到 1.0、开始承诺稳定性契约的项目来说，这个平衡点会越来越难维持**——**因为 1.0 之前"快速接受社区 PR"是净收益，1.0 之后每一个合并进来的改动都要被未来的兼容性承诺绑住**。**所以「1.0」对开源项目而言往往不是"功能成熟"的标记，而是"开始需要说不"的转折点**。

---

## 总结

**关键结论**

- 截至本文撰写时，k6 Operator 代码库共有 63 位外部贡献者，328 个已合并的 PR 中有 99 个来自这些社区成员
- 完整的修复在社区贡献者的帮助下发布于 v0.0.9，至今仍是这个项目所克服过的最复杂的挑战
- 现在，我们承诺采用更可预期的节奏——每 8 周发布一个新的次版本

**行文脉络**

- k6 Operator 是什么，它如何工作？
- k6 Operator 的演进：一个社区驱动的项目
- k6 Operator 1.0 有哪些新东西？
- 下一步

*（本段由正文结构与核心要点自动整理。）*
