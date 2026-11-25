# 基于容器的应用设计原则

> 原文标题：Principles of Container-based Application Design
> 原文链接：https://kubernetes.io/blog/2018/03/principles-of-container-app-design/
> 发布日期：2018-03-15

---

## 核心要点

- 「能塞进容器里跑」和「云原生」是两件事：云原生应用默认会遭遇失败，要靠平台自动化和编排活下去，因此必须接受平台强加的一组契约与约束。
- 共七条原则，按生命周期分成两组：构建期三条（Single Concern、Self-Containment、Image Immutability），运行期四条（High Observability、Lifecycle Conformance、Process Disposability、Runtime Confinement）。
- 构建期原则负责「粒度、一致性、结构」：一个容器只做一件事、只依赖 Linux 内核 + 镜像内的库、构建一次就不再变。
- 运行期原则负责「能被平台管住」：实现可观测 API、读平台事件并对齐生命周期、进程随时可被替换、声明并限制资源用量。
- 这些契约正是 Kubernetes 能对应用做自动化管理的前提——不遵守它们，平台就只能把容器当黑盒进程对待。

## 导读

这篇文章是 Red Hat 的 Bilgin Ibryam 为 Kubernetes 官方博客写的一份「设计原则清单」，回答的问题是：为什么有些应用放进容器就能被 Kubernetes 顺畅地调度、扩缩、自愈，另一些却处处别扭？作者的答案是七条容器设计原则，分构建期与运行期两组，前者决定容器长什么样，后者决定容器能否与平台对话。文章本身很短，本质是一份白皮书与《Kubernetes Patterns》一书的导言，但它是理解后面几年「云原生应用」话语体系的入门材料：后续的 health probe、PDB、resource requests/limits、graceful shutdown，几乎都能在这七条里找到出处。

---

如今几乎任何应用都可以放进容器里跑起来。但要构建云原生应用——即能被 Kubernetes 这类云原生平台有效自动化与编排的容器化应用——还需要额外的努力。云原生应用预设了失败会发生：即使基础设施出现故障，它们仍能可靠运行与扩缩。为了提供这种能力，像 Kubernetes 这样的云原生平台会对应用施加一组契约与约束。这些契约确保平台上运行的应用符合特定约束，从而让平台能够自动化地管理应用。

为了让容器化应用真正成为云原生，我归纳了[七条原则](https://www.redhat.com/en/resources/cloud-native-container-design-whitepaper)供遵循。

这七条原则同时覆盖构建期与运行期的关注点。

#### 构建期（Build time）

- **单一关注点（Single Concern）**：每个容器只解决一个关注点，并把它做好。
- **自包含（Self-Containment）**：容器只依赖 Linux 内核的存在，其余库在构建镜像时一并打包进去。
- **镜像不可变（Image Immutability）**：容器化应用应当是不可变的，镜像一旦构建完成，就不应在不同环境之间发生变化。

#### 运行期（Runtime）

- **高度可观测（High Observability）**：每个容器都必须实现必要的 API，让平台能以最优的方式观测和管理该应用。
- **生命周期一致性（Lifecycle Conformance）**：容器必须能读取来自平台的事件，并通过响应这些事件来与平台保持一致。
- **进程可丢弃（Process Disposability）**：容器化应用应尽可能短暂，随时准备被另一个容器实例替换。
- **运行时约束（Runtime Confinement）**：每个容器都必须声明自己的资源需求，并把资源使用限制在声明的范围内。

构建期原则确保容器具备正确的粒度、一致性和结构；运行期原则规定了容器化应用必须具备哪些功能，才算拥有云原生的能力。遵循这些原则，有助于确保你的应用适合在 Kubernetes 中被自动化管理。

> 💡 **译注**：这七条里最容易被忽略的是 Runtime Confinement——它要求容器**既声明又限制**资源。只写 `requests` 不写 `limits`，调度器会按声明分配，但节点上的实际用量无人兜底，一个内存泄漏的容器就能把同节点的邻居一起拖下水；这也是后续 Kubernetes 引入 QoS class 与 eviction 的直接动机。而「Process Disposability」之所以重要，是因为在编排平台上 Pod 被杀是常态而非异常：进程必须能在收到 SIGTERM 后优雅退出，而不是依赖「机器不会重启」这个假设。

白皮书可以免费下载：[Cloud-Native Container Design Whitepaper](https://www.redhat.com/en/resources/cloud-native-container-design-whitepaper)。

想进一步了解如何为 Kubernetes 设计云原生应用，可以看看我的 [Kubernetes Patterns](http://leanpub.com/k8spatterns/) 一书。

Bilgin Ibryam（@bibryam，博客 [ofbizian.com](http://www.ofbizian.com/)）是 Red Hat 的首席架构师、ASF 的开源 committer，同时也是博主、作者与演讲者。他是《Camel Design Patterns》和《Kubernetes Patterns》两本书的作者。在日常工作中，Bilgin 乐于指导与培训团队，帮助他们在分布式系统、微服务、容器以及广义的云原生应用上取得成功。

## 总结

1. **七条原则是「平台契约」的具象化**：Kubernetes 不是在限制应用，而是在用一组可预期的契约换取自动化能力——probe、滚动更新、驱逐、重调度全都建立在这些契约之上。
2. **构建期三条决定粒度与可复现性**：单一关注点让扩缩有意义（否则你只能整体复制），自包含消解了「宿主 OS 恰好有这些库」的假设，镜像不可变让「同一镜像从 dev 到 prod」成为可验证的事实。
3. **运行期四条决定能否被托管**：可观测 API（liveness/readiness）、事件驱动的生命周期、可丢弃的进程、受约束的资源，缺一条平台就得降级为「尽力而为」。
4. **原则是组合而非清单**：例如没有 Process Disposability，Lifecycle Conformance 就没有意义——收到终止事件却不肯退出，等于没有对齐生命周期。
5. 一句话：容器化只是打包方式的改变，云原生化是**应用与平台之间责任边界的重新划分**。
