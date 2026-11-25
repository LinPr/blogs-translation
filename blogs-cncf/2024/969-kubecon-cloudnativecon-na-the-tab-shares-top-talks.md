# KubeCon + CloudNativeCon 北美站：终端用户 TAB 推荐的重点演讲

> 原文标题：KubeCon + CloudNativeCon NA: the End User TAB shares top talks
> 原文链接：https://www.cncf.io/blog/2024/10/14/kubecon-cloudnativecon-na-the-tab-shares-top-talks/
> 发布日期：2024-10-14

---

## 核心要点

- CNCF 终端用户技术咨询委员会（End User TAB）的 6 位成员各自点名了 2–3 场 Salt Lake City 站演讲，共约 14 场推荐。
- 推荐集中在四类主题：**供应链安全与策略引擎**、**Kubernetes 资源调度与自动扩缩**、**平台抽象与 GitOps**、**可观测性（OpenTelemetry / Prometheus）**。
- 规模数字是这些推荐的共同底色：ATLAS 实验要在一分钟内拉起 **25000 个 Pod**、处理 **5TB/s** 数据；Databricks 在 **AWS、Azure、GCP** 上管理**超过一千个**托管集群。
- 多位推荐人来自 Intuit、Adobe、Boeing 等终端用户公司，推荐理由偏"我要解决什么问题"，而不是"这个项目多酷"。
- 这份清单不是议程，而是**选场指南**：同一时段有多场时，按"我下周要落地的能力"来挑。

## 导读

KubeCon + CloudNativeCon 北美站 2024 在盐湖城举办，议程长到几乎没人能凭标题挑完。CNCF 终端用户 TAB 的成员做了一件实用的事：每人挑几场自己一定会去的演讲，并写清"我为什么感兴趣"。本文按推荐人分段，把 14 场演讲的选择理由原样保留。读它的正确方式不是通读，而是先扫一遍你所在角色的那一段——平台工程师看 Henrik 与 Joseph，安全/合规看 Mario，GPU 与 HPC 看 Ricardo，成本与 LLM 推理看 Mike。文末附注册入口。

---

下个月要去盐湖城参加 KubeCon + CloudNativeCon 北美站？[CNCF 终端用户技术咨询委员会（End User TAB）](https://www.cncf.io/people/end-user-technical-advisory-board/)的成员们汇总了他们最推荐的演讲，并写下了推荐理由 🙂 值得一看！

## Mario Constanti

[Practical Supply Chain Security: Implementing SLSA Compliance from Build to Runtime](https://kccncna2024.sched.com/event/1i7r7/practical-supply-chain-security-implementing-slsa-compliance-from-build-to-runtime-enguerrand-allamel-ledger?iframe=no&w=100%&sidebar=yes&bg=no)——Enguerrand Allamel，Ledger

*Mario 为什么感兴趣：*

现代软件越来越依赖开源包与库。供应链攻击影响巨大，能让攻击者在你自己的系统里获得大范围授权。因此，开源项目提升自身供应链安全、而我们作为使用者在构建与发布流程中采用同样的模式，正变得越来越重要。

[The Policy Engines Showdown](https://kccncna2024.sched.com/event/1i7qp/the-policy-engines-showdown-gabriel-l-manor-permitio-andres-aguiar-okta-omri-gazitt-aserto-anders-eknert-styra-sarah-cecchetti-aws?iframe=no&w=100%&sidebar=yes&bg=no)——Gabriel L. Manor（Permit.io）、Andres Aguiar（Okta）、Omri Gazitt（Aserto）、Anders Eknert（Styra）、Sarah Cecchetti（AWS）

*Mario 为什么感兴趣：*

搭建平台仍然需要越来越多的安全策略、最佳实践或其他治理规则，才能达到统一的内部标准。把这类策略当作代码来对待，是执行与维护它们最有效的方式。看这些不同框架的维护者互相辩论会非常有意思，希望借此大致判断哪个引擎最适合我的需求。

> 💡 **译注**：策略引擎选型之所以难，是因为它们的**执行点**不同——OPA/Gatekeeper 走准入控制，Kyverno 用 Kubernetes 原生资源表达规则，Cedar、Permit.io 更偏应用侧授权。选型前先确定"策略要在哪一层拦"，比比较 DSL 语法更重要。

## Joseph Sandoval

**[The Maintainer Monologues](https://kccncna2024.sched.com/event/1i7p6/the-maintainer-monologues-sarah-christoff-defense-unicorns-jason-hall-chainguard-scott-rigby-karen-chu-independent-ryan-nowak-microsoft?iframe=no)**——Sarah Christoff（Defense Unicorns）、Jason Hall（Chainguard）、Scott Rigby、Karen Chu（独立）、Ryan Nowak（Microsoft）

*Joseph 为什么感兴趣：*

我特别期待 The Maintainer Monologues，因为它深入讲了项目维护者在 CNCF 生态里真实的幕后历程。讨论维护者是如何"炼成"的——靠苦干、试错，以及在复杂格局中摸索前行——让人很有共鸣。维护者是我们社区的命脉，听他们的故事很重要。

**[The Node Tetris Rabbit Hole: Why Your Binpacking Might Be Underperforming](https://sched.co/1i7rY)**——Hannah Taub（Adobe）

*Joseph 为什么感兴趣：*

好吧，这确实是我在 Adobe Ethos 团队同事的一次"硬广"，但我真心期待 *The Node Tetris Rabbit Hole*。如果你曾困惑为什么自动扩缩没能把节点容量用满，这场演讲会深入讲大规模场景下提升装箱（bin packing）效率的真实策略。对任何做 Kubernetes 资源优化的人来说，这都是必看的一场。

## Ricardo Rocha

[Best of Both Worlds: Integrating Slurm with Kubernetes in a Kubernetes Native Way](https://sched.co/1i7s5)——Eduardo Arango Gutierrez（NVIDIA）、Angel Beltre（Sandia National Laboratories）

*Ricardo 为什么感兴趣：*

整个世界都渴求 GPU。云厂商在扩大供给的同时，大量新旧 HPC 中心正在新建或升级到最新一代加速器，但它们大多对云原生世界是封闭的。打通云与科学计算基础设施之间的这道缝，会为需要这类硬件的终端用户打开新的大门。

**Orchestrating Quasi-Real Time Data Processing in the Computing Farm of the ATLAS Experiment at CERN**——Giuseppe Avolio，CERN

> 💡 **译注**：原文此处给出的是一个指向标题本身的坏链接（站点抓取时的 bug），故这里按无链接的演讲名保留，可在 KubeCon NA 2024 议程中按标题检索。

*Ricardo 为什么感兴趣：*

扩展性问题出现在不同领域、不同规模上。但当你要把集群扩到 5000 个节点、并保证 25000 个 Pod 在一分钟内全部起来时，事情就变得有意思了。再加 5TB/s 的数据处理量和一个造价数十亿美元的科学实验——这故事讲给云原生圈的朋友听，绝对精彩。

## Mike Bowen

[Optimizing Load Balancing and Autoscaling for Large Language Model (LLM) Inference on Kubernetes](https://sched.co/1i7lb)——David Gray，Red Hat

*Mike 为什么感兴趣：*

随着生成式 AI 语言模型（LLM）在业务应用中越来越核心，管理 LLM 推理的计算密集特性变得至关重要。David 的演讲介绍了用 KServe 平台在 Kubernetes 上部署 LLM，重点是如何高效利用 GPU 硬件来控制成本与功耗。

**[Automated Multi-Cloud Blue-Green Cluster Rotations: Zero Downtime Upgrades at Scale](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)**——Sourav Khandelwal，Databricks

*Mike 为什么感兴趣：*

我很期待听 Sourav 讲 Databricks 如何管理横跨 AWS、Azure、GCP、规模超过一千个云托管 Kubernetes 集群的集群轮转系统。大规模执行蓝绿集群轮转或集群切换，复杂度绝不低。我很有兴趣了解他们采用的方法论、遇到的挑战，以及由此识别出的"大规模自动化多云 Kubernetes 升级"的显著收益。

## Chad Beaudin

**OpenTelemetry 与 Prometheus 相关议程**

我很期待看到 OTEL 生态取得的进展和新增特性。随着 Prometheus 不断成熟，看到用户痛点被解决、以及将给波音内部带来业务价值的新特性，感觉非常好。

最后，我喜欢去发现那些我本该知道却一直不知道的东西。要做的事太多了，跟上节奏始终是个挑战。

## Henrik Blixt

[Evolving Reddit's Infrastructure via Principled Platform Abstractions](https://kccncna2024.sched.com/#)——Karan Thukral、Harvey Xia，Reddit

*Henrik 为什么感兴趣：*

Kubernetes 已是入场券，但复杂性依然高企。在 Intuit，和许多公司一样，我们专注于通过抽象基础设施来简化这种复杂性，让开发者专注于创新而非运维。目标是自助服务与 AI 驱动的自动化，避免依赖庞大的基础设施团队，同时保持高效并贴合开发者需求。Reddit 应对这些挑战的历程一定会引起共鸣，对任何正在面对（或即将面对）类似障碍的人都能提供有价值的洞察，我很期待看他们是怎么解决的。

[Space Age GitOps: Lifting off with Argo Promotions (Live Demo!)](https://colocatedeventsna2024.sched.com/#)——Michael Crenshaw、Zach Aller，Intuit

*Henrik 为什么感兴趣：*

GitOps 已经确立为开发云原生应用时应遵循的流程，但当我们学习、适应、演进时，技术与工具也必须同步演进。这场演讲由 Intuit 的两位 Argo CD 维护者主讲，讨论我们面临的一些挑战，以及我们对 Argo CD 在 GitOps 工具链中未来的设想，对 GitOps 实践者和 Argo CD 用户都会很有价值。

（而且现场演示永远都很酷！）

[Platform Engineering for Software Developers and Architects](https://kccncna2024.sched.com/#)——Daniel Bryant，Syntasso

*Henrik 为什么感兴趣：*

最好的留到接近最后……平台工程的核心是打造真正赋能开发者的理想平台，但这不只是交付酷炫功能。它还包括对"平台将如何驱动开发者生产力"建立正确预期，并提供有效度量这种影响的方法。同样重要的是平台、架构与开发流程如何对齐以最大化效率。这场演讲承诺覆盖上述全部内容，我非常期待 Daniel 会如何回应这些挑战。

如果你还没注册，现在仍有充足时间亲临现场听这些——以及更多——演讲。[立即注册！](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

---

## 总结

- **这是一份带理由的选场清单**，不是议程复述；每条推荐的价值在于"推荐人想用它解决什么问题"。
- **供应链安全是最大公约数**：SLSA 从构建到运行时的落地、以及策略引擎横向对比，出现在两位推荐人的首选里。
- **规模化数字值得记住**：25000 Pod / 一分钟、5TB/s、上千个多云集群——这些是判断一场演讲是否讲真问题的快捷信号。
- **平台抽象派与可观测性派各占一边**：Henrik 关心把复杂性藏起来（Reddit、Argo CD、平台工程），Chad 关心把系统照亮（OTel、Prometheus）。
- 若只能挑一场且你是平台工程师，Joseph 推荐的 bin packing 那场性价比最高——它直接对应账单。
