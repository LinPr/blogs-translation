# 提前看 Kubernetes v1.30 有哪些变化

> 原文标题：A Peek at Kubernetes v1.30
> 原文链接：https://kubernetes.io/blog/2024/03/12/kubernetes-1-30-upcoming-changes/
> 发布日期：2024-03-12
> 原文作者：Amit Dsouza, Frederick Kautz, Kristin Martin, Abigail McCarthy, Natali Vlatko

---

## 核心要点

- 动态资源分配（DRA）在 v1.26 以 alpha 引入，v1.30 的重点是 **Structured Parameters**（KEP-4381）：让 claim 参数不再对核心 Kubernetes 完全不透明，使调度器、Cluster Autoscaler 这类上层组件能自行判断分配效果。
- **节点内存 swap**（KEP-2400）在 v1.30 移除 `UnlimitedSwap` 行为，`NodeSwap` 特性门控默认开启，默认模式为 `NoSwap`；`LimitedSwap` 才真正让 Pod 使用页文件，且不得超出内存 limit。
- **Pod user namespaces**（KEP-127）迁入 beta，支持带卷与不带卷的 Pod、自定义 UID/GID 范围。
- **结构化授权配置**（KEP-3221）转 beta 并默认启用，支持多 webhook 串成授权链、失败时的显式 Deny，以及用 CEL 规则在派发前预过滤请求。
- **基于容器资源的 HPA 扩缩**（KEP-1610）在 v1.30 达到 stable，可按单容器资源用量而非 Pod 聚合用量扩缩。
- **准入控制中的 CEL**（KEP-3488）让策略直接写在 API 里，不必为每条规则都维护一个 webhook。

## 导读

这是 Kubernetes 1.30 发布前的中期预告，作者群来自 Release Team，逐个点名本周期最值得关注的增强特性。脉络很清楚：三条是「把此前不透明的决策变得可推理」——DRA 的结构化参数让调度器不必再询问第三方驱动，结构化授权配置让 webhook 链的失败语义可声明，CEL 准入让策略不必依赖外部服务；另两条是安全与稳定性收口——用户命名空间进 beta，swap 支持砍掉会危及节点稳定性的 `UnlimitedSwap`；还有一条是 HPA 的容器级指标转正。每条都附了 KEP 编号与官方文档链接，可以直接顺着读细节。

---

新年份，新版本。发布周期已经过半，v1.30 带来了一批相当有意思、令人兴奋的增强。从全新的 alpha 特性，到成熟特性转为 stable，再到期盼已久的改进，这个版本总有值得每个人关注的地方！

为了让你在正式发布之前先解解渴，这里先剧透一下本周期我们最兴奋的那些增强。

## Kubernetes v1.30 的主要变化

### 动态资源分配的结构化参数（[KEP-4381](https://kep.k8s.io/4381)）

[动态资源分配](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/)（Dynamic Resource Allocation，DRA）在 v1.26 作为 alpha 特性加入 Kubernetes。它为申请访问第三方资源定义了一套替代传统 device-plugin API 的方案。按设计，动态资源分配对资源的参数对 Kubernetes 核心完全**不透明**。这种做法给 Cluster Autoscaler（CA）或任何需要为一组 Pod 做决策的上层控制器（例如作业调度器）带来一个问题：它无法模拟随着时间推移分配或回收 claim 的效果。只有第三方的 DRA 驱动才掌握做这件事所需的信息。

​​动态资源分配的结构化参数（Structured Parameters）是对原始实现的扩展，它通过构建一套框架来支持让 claim 参数变得不那么不透明，从而解决这个问题。驱动不再自己处理所有 claim 参数的语义，而是可以用 Kubernetes 预先定义的特定「结构化模型」来管理并描述资源。这样，了解该「结构化模型」的组件就能对这些资源做决策，而不必把决策外包给某个第三方控制器。例如，调度器可以快速分配 claim，无需与 DRA 驱动来回通信。本次发布所做的工作集中在定义启用不同「结构化模型」所需的框架，并实现「命名资源」（named resources）模型。该模型允许列出单个资源实例，并且相比传统 device plugin API，新增了通过属性逐个挑选这些实例的能力。

> 💡 **译注**：这里的关键词是「不透明」。DRA 最初把 claim 参数当成黑盒交给驱动处理，这对单个 Pod 没问题，但一旦上层要做批量决策（扩容、抢占、作业打包），黑盒就没法模拟。结构化参数的本质是把「这个 claim 需要什么」从驱动私有的字符串，变成 Kubernetes 能理解的字段——不是让 Kubernetes 接管驱动的逻辑，而是给它一个足够做算术的模型。

这个差别决定了谁能做决策：

![不透明参数下，每次分配判断都得回问驱动；结构化之后，调度器与 Cluster Autoscaler 拿到预定义模型就能自行推导，驱动只负责如实描述资源。](/images/posts/kubernetes/569-kubernetes-1-30-upcoming-changes/01-dra-structured.svg)

### 节点内存 swap 支持（[KEP-2400](https://kep.k8s.io/2400)）

在 Kubernetes v1.30 中，Linux 节点上的内存 swap 支持在工作方式上有了很大变化——重点强调提升系统稳定性。在此前的 Kubernetes 版本中，`NodeSwap` 特性门控默认关闭，而一旦开启，默认行为是 `UnlimitedSwap`。为了获得更好的稳定性，v1.30 将**移除** `UnlimitedSwap` 行为（它可能危及节点稳定性）。

更新后仍处于 beta 的 Linux 节点 swap 支持将默认可用。不过默认行为是把节点设为 `NoSwap` 模式（而不是 `UnlimitedSwap`）。在 `NoSwap` 模式下，kubelet 支持运行在 swap 空间处于开启状态的节点上，但 Pod 不使用任何页文件。你仍然需要为 kubelet 设置 `--fail-swap-on=false` 才能在该节点上运行。而真正的大变化是另一种模式：`LimitedSwap`。在该模式下，kubelet 会实际使用该节点上的页文件，并允许 Pod 的部分虚拟内存被换出。容器（及其父 Pod）无法访问超出其内存 limit 的 swap，但系统仍然可以在有 swap 空间时使用它。

Kubernetes 的节点兴趣小组（SIG Node）还将更新文档，基于最终用户、贡献者以及更广泛 Kubernetes 社区的反馈，帮助你理解如何使用这一修订后的实现。

关于 Kubernetes 中 Linux 节点 swap 支持的更多细节，可阅读此前的[博客文章](https://kubernetes.io/blog/2023/08/24/swap-linux-beta/)或[节点 swap 文档](https://kubernetes.io/docs/concepts/architecture/nodes/#swap-memory)。

### 在 Pod 中支持用户命名空间（[KEP-127](https://kep.k8s.io/127)）

[用户命名空间](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/)（user namespaces）是仅限 Linux 的特性，能更好地隔离 Pod，从而预防或缓解多个被评为高危及严重的 CVE，包括 2024 年 1 月公布的
[CVE-2024-21626](https://github.com/opencontainers/runc/security/advisories/GHSA-xr7r-f8xq-vfvv)。在 Kubernetes 1.30 中，用户命名空间支持迁移到 beta，并且现在同时支持带卷和不带卷的 Pod、自定义 UID/GID 范围等等！

### 结构化授权配置（[KEP-3221](https://kep.k8s.io/3221)）

对[结构化授权配置](https://kubernetes.io/docs/reference/access-authn-authz/authorization/#configuring-the-api-server-using-an-authorization-config-file)的支持正迁移到 beta，并将默认启用。该特性允许创建由多个 webhook 组成的授权链，每个 webhook 带有明确定义的参数，按特定顺序校验请求，并支持细粒度控制——例如失败时显式 Deny。通过配置文件的方式，你甚至可以指定 [CEL](https://kubernetes.io/docs/reference/using-api/cel/) 规则，在请求被派发给 webhook 之前先做预过滤，从而避免不必要的调用。当配置文件被修改时，API server 还会自动重新加载授权链。

你必须通过 `--authorization-config` 命令行参数指定该授权配置文件的路径。如果你希望继续使用命令行标志而不是配置文件，那些标志仍会照旧工作。想用上新的授权 webhook 能力（多 webhook、失败策略、预过滤规则），就需要改用 `--authorization-config` 文件来配置。从 Kubernetes 1.30 起，配置文件格式处于 beta 级别，且由于特性门控默认开启，只需指定 `--authorization-config` 即可。包含所有可能取值的示例配置在[授权文档](https://kubernetes.io/docs/reference/access-authn-authz/authorization/#configuring-the-api-server-using-an-authorization-config-file)中提供。更多细节请阅读[授权文档](https://kubernetes.io/docs/reference/access-authn-authz/authorization/#configuring-the-api-server-using-an-authorization-config-file)。

### 基于容器资源的 Pod 自动扩缩（[KEP-1610](https://kep.k8s.io/1610)）

基于 `ContainerResource` 指标的 Pod 水平自动扩缩将在 v1.30 转为 stable。HorizontalPodAutoscaler 的这一新行为允许你基于**单个容器**的资源用量来配置自动扩缩，而不是基于整个 Pod 的聚合资源用量。更多细节见我们[此前的文章](https://kubernetes.io/blog/2023/05/02/hpa-container-resource-metric/)，或阅读[容器资源指标](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/#container-resource-metrics)。

### 用于准入控制的 CEL（[KEP-3488](https://kep.k8s.io/3488)）

在 Kubernetes 准入控制中集成 Common Expression Language（CEL），引入了一种更具动态性、表达力更强的方式来校验准入请求。该特性允许直接通过 Kubernetes API 定义并执行复杂、细粒度的策略，在不牺牲性能与灵活性的前提下增强安全与治理能力。

CEL 进入 Kubernetes 准入控制，让集群管理员可以编写复杂的规则，根据集群期望状态与策略来评估 API 请求的内容，而不必借助基于 Webhook 的准入控制器。这种控制粒度对维持集群操作的完整性、安全性与效率至关重要，能让 Kubernetes 环境更加健壮、更适应各种用例与需求。关于使用 CEL 做准入控制的更多信息，见 ValidatingAdmissionPolicy 的 [API 文档](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/)。

我们希望你和我们一样对这个版本感到兴奋。请留意几周后的正式发布博客，那里会有更多亮点！

---

## 总结

- **1.30 的主线是「让决策可推理」**：DRA 结构化参数、结构化授权配置、CEL 准入，三者都在把原本藏在驱动 / webhook / 外部服务里的判断，搬到 Kubernetes 能解析的声明式配置里。
- **swap 的变化是收紧而非放开**：`NodeSwap` 默认开启但默认 `NoSwap`，`UnlimitedSwap` 被删除。想要 Pod 真正使用页文件必须显式选 `LimitedSwap`，并且仍受内存 limit 约束——这是稳定性优先的取舍。
- **升级前要检查的东西**：如果此前显式依赖 `UnlimitedSwap`，升级到 1.30 会直接失效；使用 `--authorization-config` 之外的标志仍然可用，但用不上多 webhook 与预过滤等新能力。
- **两个「转正」项可以放心用**：`ContainerResource` 指标 HPA 达到 stable，user namespaces 进入 beta 且补齐了带卷 Pod 与自定义 UID/GID 范围。
- **仍处 alpha 的部分要用特性门控**：Structured Parameters 是 DRA 的扩展而非替代，alpha 阶段字段仍可能变动，不要用它做长期容量规划的唯一依据。
- 一句话：v1.30 没在 API 面上大改，动的是「控制平面的决策从哪里拿到信息」，以及 swap、用户命名空间这些底层稳定性与安全边界。
