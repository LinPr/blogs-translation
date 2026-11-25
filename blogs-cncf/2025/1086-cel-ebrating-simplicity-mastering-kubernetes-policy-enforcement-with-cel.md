# CEL 让策略变简单：用 CEL 掌控 Kubernetes 策略执行

> 原文标题：CEL-ebrating simplicity: mastering Kubernetes policy enforcement with CEL
> 原文链接：https://www.cncf.io/blog/2025/01/13/cel-ebrating-simplicity-mastering-kubernetes-policy-enforcement-with-cel/
> 发布日期：2025-01-13
> 原文作者：Kevin Conner

---

## 核心要点

- CEL（Common Expression Language）**内嵌进 kube-apiserver**，不像外部 webhook 那样依赖网络调用，因此没有额外网络延迟，也不会因为外部组件不可用而导致准入链失效。
- CEL **不是图灵完备**：没有循环、没有递归，表达式保证在**线性时间**内执行完，这是它能被放进关键路径的根本原因。
- Validating admission policy 让「拒绝 / 告警」类规则直接在 API server 内执行，**不再需要额外部署 webhook 服务**。
- Kubernetes **v1.32** 引入 mutating admission policy，通过 server-side apply 或 JSON Patch 实现资源变更；同一版本还引入了 **cost estimator**，让表达式受预置资源预算约束。
- 配合 CEL 变量（含 optional 类型）与参数化，同一份策略可按命名空间 / 环境动态调值，**无需重新部署**。
- [CEL Playground](https://playcel.undistro.io/) 是纯浏览器本地运行的开源实验工具，可以喂样例数据、实时看结果与成本评估，不会影响集群稳定性。

## 导读

Kubernetes 的准入控制长期依赖 webhook：把策略写成服务、部署到集群里、让 API server 回调。这套机制能干活，但把策略执行变成了一个分布式系统问题——你要为网络调用、可用性、超时和 TLS 负责。这篇文章介绍另一条路：把 CEL 直接嵌进 API server，让策略变成一段在进程内、按线性时间执行的表达式。文章由 Getup Cloud 的首席工程师撰写，内容基于 KubeCon NA 2024 的一场演讲，覆盖了 validating / mutating admission policy、v1.32 的成本估算、若干实战策略写法，以及用于安全试错的 CEL Playground。

---

随着 Kubernetes 部署的规模与复杂度增长，策略执行成为维持安全、可靠运行的关键一环。Common Expression Language（CEL）已经成为简化 Kubernetes 策略管理的一件有力工具。CEL 与 Kubernetes 的集成，使得构建既人类可读、又对资源友好的精细策略成为可能。

CEL 是专门为快速、可预测地求值表达式而设计的，这让它非常适合那些性能与资源效率至关重要的环境。与依赖网络调用的外部工具不同，CEL **直接内嵌在 Kubernetes API server 中**。这消除了延迟问题、提升了可靠性，同时避开了图灵完备语言带来的不可预测性。通过剔除循环、递归这类构造，CEL 保证表达式在线性时间内执行完，使它成为性能敏感场景下稳健的选择。

> 💡 **译注**：为什么「线性时间」这件事在准入控制里如此重要？admission 位于每一次写请求的同步路径上——一个表达式慢 100ms，整个集群的 API 写入就慢 100ms，而且会被重试和 list-watch 放大。图灵完备的语言（比如用 Rego、或用脚本引擎写策略）理论上可以写出死循环或指数级展开，因此必须靠超时兜底，而超时本身就是不确定性的来源。CEL 用「砍掉循环与递归」换来「执行时间可被静态估算」，代价是表达能力受限——不能遍历任意长度数组、不能在策略里发外部请求。这个取舍正是它能被内嵌进 API server 的前提。

CEL 在 Kubernetes 中的应用面很广。以 validating admission policy 为例，它允许直接在 API server 内部执行声明式规则，对非法的资源请求予以拒绝或告警。这种集成免去了对外部 webhook 的需要，简化了运维，也提升了策略执行的可靠性。Kubernetes v1.32 中新引入的 mutating admission policy 进一步扩展了 CEL 的能力，通过 server-side apply 或 JSON Patch 配置实现资源变更，为集群合规与运维一致性提供了一套完整的工具箱。

下图对比了两种准入路径的差异：

{{< figure src="/images/posts/cncf/1086-cel-ebrating-simplicity-mastering-kubernetes-policy-enforcement-with-cel/01-webhook-vs-cel.svg"
    caption="webhook 式准入把策略判断放到 API server 之外，多一跳网络调用和一套需要独立运维的服务；CEL 把判断搬进 API server 进程内，策略只是一段线性时间求值的表达式。" >}}

[CEL Playground](https://playcel.undistro.io/) 是一件用于试验 CEL 表达式的开源工具，为策略的测试与验证提供了极有价值的资源。这个基于浏览器的应用完全在本地运行，用户可以安全地测试 CEL 表达式以及诸如 admission policy 这样的集成点，而不必冒影响集群稳定性的风险。它直观的界面支持输入表达式、提供样例数据、实时查看结果，包括成本评估。这个环境降低了 CEL 的采纳门槛，让经验丰富的专业人士和刚接触 Kubernetes 策略执行的人都能上手。

实际用例展示了 CEL 的灵活性与实用性。可以编写策略来阻止特权容器的部署、强制 Deployment 的最小副本数、以及管理 Pod Disruption Budget（PDB）以避免冲突。使用 CEL 变量与运算符——例如那些支持 optional 类型的——能简化表达式、减少冗余，产出更易维护的策略。参数化则进一步提升了灵活性，让策略可以动态调整取值而无需重新部署。这项能力在把规则裁剪到特定命名空间或环境时尤其有效。

性能考量是 CEL 在 Kubernetes 中被采纳的固有部分。Kubernetes v1.32 中引入的 cost estimator 确保 CEL 表达式遵守预置的资源预算，避免 API server 过载。这道防护既维持了集群稳定性，也保证了基于 CEL 的策略的效率，使它成为高性能环境中可靠的框架。

CEL 通过支持声明式、内嵌的规则，改变了 Kubernetes 的策略管理方式——这些规则更易创建、管理和执行。凭借其稳健的语法、可扩展性与资源效率，CEL 为传统的基于 webhook 的方案提供了一个更优的替代选择。像 CEL Playground 这样的工具进一步增强了它的实用性，为试验与开发提供了一个安全、易达的平台。

通过采纳 CEL，Kubernetes 管理员与开发者可以增强安全性、提升运维标准、简化集群管理。CEL 与 Kubernetes API server 的集成，代表策略执行向前迈出的重要一步，为管理复杂的云原生环境提供了一条现代、高效的路径。

想探索它的能力并开始编写有效的 Kubernetes 策略，请访问 [CEL Playground](https://playcel.undistro.io/)。

本文基于 Kevin Conner（Getup Cloud）与 Anish Ramasekar（Microsoft）在 **KubeCon + CloudNativeCon North America 2024** 上的演讲。完整演讲可在 [KubeCon NA 2024 视频存档](https://youtu.be/7NO8HXzjLAk?si=JTxjR5YZ2HS2sRLs)观看。

---

## 总结

- **CEL 的卖点不是「表达力强」，而是「可被静态估算」。** 放弃循环与递归，换来确定性的执行时间上界，这才让 API server 敢把用户写的表达式放进同步请求路径。理解这一点，才能理解后面所有限制（不能用 `range`、不能发网络请求）都不是缺陷而是前提。
- **validating 与 mutating 是两类不同的问题。** 前者只判断、返回拒绝或告警，天然适合 CEL；后者要真正改动对象，因此 v1.32 走的是 server-side apply / JSON Patch，而不是让表达式直接返回修改后的对象。混为一谈会低估变更类策略的复杂度。
- **成本估算（cost estimator）是把「性能」变成「可执行约束」的关键。** 没有它，防住慢表达式的办法只有超时；有了它，超预算的表达式在写入时就被拦下，问题从运行时前移到编写时。
- **参数化解决的是「同一策略、多处不同值」的运维痛点。** 用参数替代复制粘贴，业务上意味着命名空间级或环境级的差异不必演化成多份策略文件——这也直接决定了策略库能不能长期维护。
- **动手之前先在 Playground 里跑一遍。** 它完全在浏览器本地执行，可以喂样例对象、看真实求值结果和成本评估。对刚接触 CEL 的团队，这是成本最低的入门路径；对老手，也是验证 optional 类型与边界条件的最快方式。
- 一句话：CEL 把 Kubernetes 策略从「部署一个服务」降级成「写一行表达式」，代价是你必须在它的表达力边界内思考问题。
