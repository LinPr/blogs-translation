# 用 Kyverno 实现策略驱动的 Kubernetes 资源优化

> 原文标题：Kubernetes policy driven resource optimization with Kyverno
> 原文链接：https://www.cncf.io/blog/2024/09/03/kubernetes-policy-driven-resource-optimization-with-kyverno/
> 发布日期：2024-09-03
> 原文作者：Boris Kurktchiev

---

## 核心要点

- 方案只启用 VPA 三个组件中的 Recommender，关掉 Updater 与 admission webhook，把「改不改配置」的决定权留给应用团队，避免生产环境被自动改资源引发滚动重启。
- 两条 Kyverno 策略就构成闭环：一条为每个 pod controller 自动生成 VPA 资源，另一条定期比对 resource request 与推荐值，越界就写进 policy report。
- 为了压掉推荐值抖动带来的报告噪声，检查策略只评估运行满最低时长之后才产生的推荐，并容忍 20%（可自定义）的偏差。
- 缺失 resource request 会让 Kubernetes 无法判定 QoS 等级，高负载时该 Pod 最先被驱逐；emptyDir 卷类型和配错的 PDB 也会卡住缩容——这些都是策略能在上游拦下的典型误配。
- 责任边界清晰：平台团队管策略与集群，应用团队只读自己命名空间里的 violation，不需要登录任何第三方 GUI 才能看到推荐值。

## 导读

这篇文章要解决的是 Kubernetes 里那个老问题：资源 request 和 limit 该由谁来定、凭什么定。作者的答案是「平台团队写策略、应用团队做决定」——把 VPA 降级成纯粹的推荐器，再用 Kyverno 自动生成 VPA 对象、定期核对资源配置，并把差异变成 policy report 推回给应用团队。读完你会看到一条不用改任何应用代码、也不打开额外控制台就能落地的闭环，以及它相对于「开 VPA 自动改资源」的取舍。文章后半段还列出了 In-place Resize、Cluster Proportional Autoscaler、HPA 联动等后续可扩展的方向。

---

## 引言

随着越来越多组织转向用 Kubernetes 部署和管理容器化应用，他们在高效分配资源这件事上也遇到了特有的难题。Kubernetes 的动态特性往往会带来不理想的默认值、性能不达标的应用程序，以及不断膨胀的云账单。虽然 Kubernetes 与 CNCF 生态提供了大量工具，但大多数组织在起步阶段仍然需要帮助。

本文剖析这些复杂性，并给出一个易于采纳、直观的解决方案：借助 Kyverno 策略，简化并自动化 Kubernetes 环境中的资源管理。

1. **目标冲突**：在多数组织里，平台团队管理 Kubernetes 集群及其工作节点，应用团队负责部署和管理工作负载。应用的所有者希望分配尽可能多的可用资源来优化性能，平台团队则希望把浪费降到最低、在负载之间优化资源使用。面对这些相互竞争的要求，究竟谁该负责把资源配置调到合适的尺寸？
2. **动态负载与波动的利用率**：云原生负载是动态的，会快速、自动地响应资源需求的波动。这种波动常常导致过度供给或供给不足，从而造成低效。举例来说，应用在高峰期可能需要更多 CPU 和内存，而在低谷期这些资源又处于闲置状态。此外，同一个应用在不同环境中的表现也可能不一样。
3. **配置错误的工作负载**：Kubernetes 的配置是声明式且细粒度的，支持大量工作负载与用例。灵活的配置选项加上并非最优的默认值，使应用团队很容易把资源配置错，导致意料之外的行为。例如，使用 emptyDir 卷类型，或者把 Pod Disruption Budget（PDB）配错，都可能阻止 Pod 缩容，造成资源浪费。同样，缺失 resource request 会影响 Kubernetes 如何解读该工作负载期望的 Quality of Service（QoS）等级，并在高负载时引发驱逐。

## 为什么需要策略驱动的自动化

Kubernetes 策略（policy）是用来管理其他配置或工作负载的配置资源。策略让应用开发者、平台团队以及其他干系人（例如安全团队）能够就组织层面的要求与目标开展协作。

借助策略，平台团队可以在所有工作负载上启用通用行为与最佳实践。

对于资源管理这样一个复杂话题，理想的方案必须既直截了当又足够健壮，能在没有陡峭学习曲线的前提下，立刻为平台团队和应用团队带来价值。它需要满足以下要求：

- 基于真实使用数据自动给出资源推荐
- 允许灵活的 opt-in / opt-out 能力
- 通过原生 API 与工具提供标准化报告
- 提供自助服务能力，便于跨团队协作
- 缩小新开发团队的知识差距
- 在简单易用与强大的云原生能力之间取得平衡

## 技术深入

方案基于 Kubernetes Vertical Pod Autoscaler（VPA）。

Kubernetes VPA 由[三个组件](https://github.com/kubernetes/autoscaler/tree/master/vertical-pod-autoscaler#components-of-vpa)组成：1) Recommender，2) Updater，3) Admission Plugin。

在这个方案里只使用 Recommender 组件。不需要 VPA updater 和 webhook。

下面是一个初始且有效的策略。组织可以用 Kyverno 策略自动化管理处于「仅推荐」（recommendation-only）模式的 VPA 资源，并借助 policy report 把违规与配置错误告知应用团队。随后应用团队通过合理配置资源来消除违规，violation 也就随之清空。

这套方案干净地切分了责任，并用原生工具和 API 把有用的信息送到忙碌的开发者手上，从而省去了打开并翻查某个专用界面的必要。

更成熟的组织可以很容易地把这套方案扩展为自动调整（mutate）资源。如果还需要额外灵活性，还可以叠加 VPA updater 或更多策略。

下一节描述初始策略所用到的策略规则，后续文章会深入更进阶的话题。

下图示意这条闭环：Kyverno 负责生成与核对，VPA Recommender 负责给出数字，policy report 负责把差异送回应用团队。

{{< figure src="/images/posts/cncf/916-kubernetes-policy-driven-resource-optimization-with-kyverno/01-policy-loop.svg" caption="仅推荐模式的资源优化闭环：Kyverno 为 pod controller 生成 VPA，Recommender 基于真实用量算出推荐值，检查策略定期比对 request 并写入 policy report；应用团队改完 request，violation 自动消失。" >}}

### Kyverno 策略实战

Kyverno 策略是这套方案的骨架。它们是用途广泛的工具，可以校验（validate）、变更（mutate）、生成（generate）、清理（clean up）资源，也能验证镜像签名与 attestation。它们很容易与 VPA 这类 Kubernetes 控制器集成。

方案使用下面两条 Kyverno 策略：

#### 生成 VerticalPodAutoscaler 资源

这条 Kyverno 策略为 Deployment、StatefulSet、DaemonSet 这类 pod controller 自动生成 VPA 资源。这种自动化方式保证了策略在整个集群中一致生效：

该策略为每个 pod controller 自动创建一个 VPA 资源，让 VPA Recommender 能够观测并给出推荐，而不会做任何自动变更。

策略见[这个 GitHub 文件](https://github.com/nirmata/demo-resource-optimizer/blob/main/config/kyverno/policies/generate-vpa.yaml)。

**注意**：策略规则并没有为每个容器设置最小或最大允许值。取而代之的是，在 VPA recommender 上配置一个全局的最小值。

#### 检查资源配置

另一条 Kyverno 策略执行周期性检查，确保已配置的容器资源与 VPA 推荐值一致，从而维持最佳性能与成本效率。

在这条[ issue 评论](https://github.com/kubernetes/autoscaler/issues/5569#issuecomment-1456422015)里，Marco Voelz 描述了该策略规则用来判断「何时应当调整资源配置」的逻辑。

策略规则检查 resource request 是否超出上界或下界，并给出目标配置建议，从而防止过度供给或供给不足。

由于 VPA recommender 的推荐结果会随时间逐步变好，策略规则只评估达到最低时长之后产生的推荐。同时它还允许 20%（可自定义）的偏差，以抑制报告噪声。

完整策略见[这个 GitHub 文件](https://github.com/nirmata/demo-resource-optimizer/blob/main/config/kyverno/policies/check-resources.yaml)。

> 💡 **译注**：为什么强调「仅推荐」而不是让 VPA 直接改？VPA 的 Updater 组件是通过驱逐并重建 Pod 来落实新 request 的，任何一次推荐值抖动都会变成滚动重启，对有状态服务或长连接业务来说代价很高。把 Updater 和 webhook 摘掉之后，VPA 退化成一个「基于历史用量的离线计算器」：它只读 metrics 数据、只输出数字，变更动作由人来确认。这样既拿到了数据驱动的推荐，又不把生产稳定性押在一个会自动改配置的控制器上——这也是这套方案能绕开「谁有权改我的资源」这个组织矛盾的根因。

## 与 Nirmata Policy Manager 集成

Nirmata 的统一治理平台构建在 Kyverno 之上，提供了组织在协作和有效管理策略时所需的多种能力。Nirmata Policy Manager 提供全局策略执行、统一治理，以及面向 DevSecOps 的协作工作流，覆盖集群、流水线与云服务。

借助 Nirmata，Kubernetes 命名空间与工作负载可以很容易地自动分配给应用团队，所有策略违规都能通过团队自己选择的界面路由给他们。

把方案接入 Nirmata Policy Manager（NPM）很直接。将集群纳管到 NPM 之后，就可以把违规归到名为「Resource Optimization」的分类下。

## 核心收益

Kubernetes 的解决方案市场相当拥挤，从开源工具到企业级平台应有尽有。但 Nirmata 的策略驱动资源优化方案凭借其独特做法脱颖而出：

**自动化与集成**：Kyverno 与 VPA 的无缝集成提供了全自动的推荐与调整，消除了配置错误和资源浪费。

**使用体验**：Nirmata 优先考虑简单与易用，提供友好的界面，降低复杂度、加快团队采纳速度。

**灵活性**：与僵化的方案不同，这套方案高度可定制，能够适配多样的工作负载需求与部署场景。

## 与替代方案的比较

市面上已有若干 Kubernetes 成本管理方案，但它们并不阻止资源配置错误，也不帮助优化资源设置。

Kubernetes VPA 的 Updater 与 webhook 组件很强大，但它们并不总是适合在生产环境使用，也不容易按工作负载定制，并且缺少报告能力。

其他与 VPA 集成的方案能提供可见性，但需要访问 GUI 才能查看推荐值。

## 扩展与后续工作

本文给出的方案，为那些希望根据用量模式开始做资源 right-sizing 的组织提供了一条很好的起步路径。

### 自动更新资源

Kubernetes VPA Updater 本身已经支持自动更新资源。把 VPA 与 Kyverno 策略组合起来，同样可以更新资源，并在需要时提供更多灵活性或控制点。

### Pod 资源原地调整（In-place Resize）

[In-Place Pod Resource Resize](https://kubernetes.io/docs/concepts/workloads/autoscaling/#requirements-for-in-place-resizing) 特性允许在不重启的情况下调整 CPU 与内存。这一特性带来了新的可能性，可以与策略逻辑组合使用。

### 集群比例自动伸缩

[Cluster Proportional Autoscaler](https://github.com/kubernetes-sigs/cluster-proportional-autoscaler) 支持根据集群规模对工作负载做水平与垂直的自动伸缩。当同一个工作负载要运行在规模各异的多个集群上时这很有用，也可以与策略逻辑集成。

### 与 Horizontal Pod Autoscaler（HPA）的交互

最佳实践建议是：水平和垂直自动伸缩使用不同的指标。

不过，对同一个工作负载安全地把 VPA recommender 与 HPA 一起使用，可以洞察资源使用模式，并基于长期观测给出建议。在其他情况下，组合使用水平与垂直伸缩可能是更合适的选择。例如，当使用了 limit 时，你应当采用垂直伸缩并创建多个副本。这些交互还需要更多研究才能形成最佳实践。

## 结论与行动建议

在如今竞争激烈的环境中，云成本可能迅速失控、远超预期，有效的资源管理已经不只是运维必需，也可以成为一项战略优势。

Nirmata 的策略驱动资源优化正是为正面应对这一挑战而设计的：它提供了一套精巧但易用的 Kubernetes 资源优化方法，能同时契合技术要求与业务目标。这套方案易于采纳，不会给最终用户增加额外步骤与门槛，让他们用得放心。用户因此可以专注在自己想做的事上，因为他们知道工作负载始终会被调到合适的尺寸。

在一个云成本与应用性能都是关键业务问题的时代，有效的 Kubernetes 资源优化是一种战略必需。通过用 Kyverno 策略自动化资源管理，Nirmata 帮助组织在达成云原生目标的同时，在当下快节奏的市场中保持竞争力。

访问 [Nirmata 网站](https://nirmata.com/) 了解更多关于 [Nirmata Policy Manager](https://nirmata.com/nirmata-cloud-native-policy-manager/)、[Nirmata Enterprise for Kyverno](https://nirmata.com/nirmata-enterprise-for-kyverno/) 和 [Kyverno OSS](https://nirmata.com/kyverno-oss/) 的信息。

欢迎通过 [hello@nirmata.com](mailto:hello@nirmata.com) 联系我们，讨论并观看该方案的演示！

---

## 总结

- **方案的实质是「把 VPA 当测量仪，而不是当执行器」**：只跑 Recommender，关掉 Updater 与 webhook，推荐值以 policy report 的形式交回应用团队，组织里关于「谁能改资源」的争论被绕开了。
- **两条策略各管一段**：一条赋值（为 pod controller 生成 VPA），一条校对（周期比对 request 与推荐值并出报告），合起来才是闭环；只部署第一条，你只会得到一堆没人看的 VPA 对象。
- **两个降噪旋钮很关键**：只评估运行满最低时长之后的推荐，并允许 20% 的默认偏差，否则刚上线的服务会因为冷启动期的数据不足而频繁报违规。
- **适用边界**：这是起步方案，不是终点。想全自动就叠加 VPA Updater 或让策略去 mutate，但要接受 Pod 重建的代价；想更平滑则等项目支持 In-place Resize 成熟。
- **真正的收益是责任划分**：平台团队定义标准与阈值，应用团队在自己的命名空间里看到具体该改哪个值，中间不需要开会，也不需要额外控制台。
- 一句话概括：资源配置的难题不是缺数据，而是缺一个「谁说了算」的机制——策略把数据变成可追责的建议。
