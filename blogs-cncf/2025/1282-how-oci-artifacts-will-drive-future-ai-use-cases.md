# OCI Artifact 将如何驱动未来的 AI 用例

> 原文标题：How OCI Artifacts will drive future AI use cases
> 原文链接：https://www.cncf.io/blog/2025/08/27/how-oci-artifacts-will-drive-future-ai-use-cases/
> 发布日期：2025-08-27

---

## 核心要点

- OCI artifact 让任意文件与元数据可以沿用容器镜像仓库来存储和分发，ModelPack 规范在此之上标准化了 AI 模型的打包、分发与执行。
- 用 artifact 承载模型，意味着模型可以像容器镜像一样被版本化、被签名（sigstore）、被漏洞扫描、被追踪溯源。
- Kubernetes 的 Image Volume 特性允许 Pod 把镜像层挂载为只读卷；与 OCI artifact 结合后，大模型文件可在容器间高效共享，并依靠去重层节省带宽。
- CRI-O 已在较新版本中原生支持 OCI artifact，把它们存放在独立目录里；自 v1.33 起支持多架构 manifest，可按架构自动选择变体。
- 尚未补齐的能力包括 sigstore 签名校验、artifact 层压缩、以及读写模式的 Image Volume 挂载，三项都在路线图上。
- Kubernetes 社区已成立 WG AI Conformance、WG AI Integration、WG AI Gateway 三个工作组，把 AI 支持正式纳入议程。

## 导读

AI 工作负载正在进入云原生，但工具链仍然碎片化：模型格式各有各的私有实现，分发靠自制脚本，安全校验无从谈起。这篇文章提出了一条复用既有基础设施的路径——把模型、配置、甚至整条 ML pipeline 都当成 OCI artifact，用容器镜像仓库来做分发，用容器运行时来做挂载。文章从 ModelPack 规范讲到 CRI-O 的实现现状，再列出还缺哪几块能力，最后给出三个可以参与的 Kubernetes 工作组。如果你在考虑「模型该怎么交付到集群里」，这篇提供的是一个已经能跑、但仍需补课的实现路线。

---

近年来，软件行业出现了明显向「支持 AI 工作负载」的转向。像大语言模型（LLM）这样的高层工具已经能支撑通用场景，但很多领域专属的方案要么还不存在，要么开发和风险成本很高——尤其是面对更细分的问题时。

这就引出一个重要挑战：我们如何避免把 AI 工具生态建得支离破碎、在真实世界里没多少适用性？

要真正支撑下一波 AI 创新，尤其是在云原生环境里，我们需要重新思考并加固软件组件的底座。这包括标准化格式、改善跨平台互操作、以及让 Kubernetes 带着 AI 原生的特性继续演进。这个方向上最有前景的发展之一，就围绕 [Open Container Initiative（OCI）](https://opencontainers.org) artifact 展开。

## OCI artifact 在 AI 生态中的角色

OCI artifact 让用户可以用符合 OCI 规范的容器镜像仓库来存储和分发任意文件与元数据。它们最初用于通用目的（比如 [ORAS](https://oras.land) 就支持），如今在 AI/ML 工作流中承担起关键角色，尤其是随着 [CNCF ModelPack](https://github.com/modelpack/model-spec) 这类规范的兴起。

CNCF ModelPack 规范构建在 OCI artifact 之上，目标是标准化 AI 模型在云原生环境中的打包、分发与执行。通过摆脱私有格式，ModelPack 让机器学习工作流具备可复现性、可移植性和厂商中立性。

> 💡 **译注**：为什么「把模型塞进 registry」这件事的意义远超换个存储位置？因为 OCI distribution API 是一个只认 digest 的内容寻址协议：同一个 blob 在仓库里只存在一份，拉取可以按层复用，tag 只是指向 digest 的别名。这意味着几 GB 的模型权重天然具备内容指纹（可校验完整性）、可被 CDN 缓存、可与基础层共享、可回滚到某个确切版本——这些能力容器镜像用了十年才磨出来，模型直接继承而不必重新发明。

这打开了几个重要用例：

- **标准化的 AI/ML 模型打包**：借助 OCI artifact，模型可以像容器镜像那样被版本化、分发和追踪。这带来跨环境的一致性与可追溯性。

- **安全的模型交付**：像 [sigstore](https://www.sigstore.dev) 签名这类成熟方案提供了对 OCI artifact 签名与验签的机制，提升模型的完整性与可信度。它也允许像扫描容器镜像那样扫描 artifact，检查漏洞或其他安全问题。

- **AI/ML 模型开发**：举例来说，可以把 ML pipeline 打包成 OCI artifact，在团队之间复用与共享。配置文件也可以针对特定环境打进 artifact 里。

## Kubernetes 与 OCI artifact 如何契合

围绕 OCI artifact 的标准，是把健壮的 AI 能力做进 Kubernetes 的关键。例如 Kubernetes 的 [Image Volume](https://kubernetes.io/docs/tasks/configure-pod-container/image-volumes) 特性允许 Pod 把容器镜像层挂载为只读卷。Image Volume 也可以把 OCI artifact 作为一种特殊用例来支持。

把 Image Volume 与 OCI artifact 结合起来，这项能力可以实现：

- 在容器之间高效共享大模型文件。
- 借助唯一且去重的层实现网络高效的部署。
- 快速迭代开发——不同模型变体可以复用公共基础层。

下图是模型从 registry 一路到容器文件系统的路径：

{{< figure src="/images/posts/cncf/1282-how-oci-artifacts-will-drive-future-ai-use-cases/01-artifact-path.svg"
    caption="模型以 OCI artifact 形式推送到 registry；Pod 引用 Image Volume，CRI-O 负责把 artifact 层落盘并挂载为只读卷，最终在容器内以文件系统路径出现，无需在镜像里预先烘焙模型。" >}}

ModelPack 生态中的 [modctl](https://github.com/modelpack/modctl) 这类工具提供了 CLI 接口，用来有效管理这些模型与层。

不过 Kubernetes 无法独自完成这一切，生态——尤其是 [CRI-O](https://cri-o.io) 这样的容器运行时——必须充当低层 OCI 标准与高层 Kubernetes 特性之间的桥梁。

## CRI-O 与 OCI Artifact 支持

较新的 CRI-O 版本已经加入对 OCI artifact 的原生支持，把它们存放在一个专用目录里，与传统的容器镜像布局保持分离。这让一系列以 AI 为中心的特性成为可能：

- 在 Kubernetes 中把 OCI artifact 作为 image volume 挂载。
- 附加模型、配置文件，甚至从一组 OCI artifact 组装出完整的容器文件系统。

一个特别有吸引力的好处是架构无关性。OCI artifact 可以是平台无关的，非常适合配置文件或其他跨平台资产。而当需要架构相关的二进制时，CRI-O 也支持多架构 manifest（自 v1.33 起）。例如 [ghcr.io/cri-o/bundle:v1.33.3](https://explore.ggcr.dev/?image=ghcr.io/cri-o/bundle:v1.33.3) 这个发布包，就让运行时能从多架构 manifest 列表中自动选择匹配的架构变体。

CRI-O 还在探索对以 OCI artifact 形式存储的 **WebAssembly（Wasm）** 二进制的支持，目前通过 [crun](https://github.com/containers/crun) 运行时实现。这可能进一步扩展基于 artifact 的用例范围，覆盖轻量、可移植的计算平台。

尽管已有这些进展，OCI artifact 在功能完备度上仍落后于传统容器镜像。例如：

- 通过 [sigstore](https://www.sigstore.dev) 做签名校验尚未完全支持，不过[已在路线图上](https://github.com/cri-o/cri-o/issues/9135)。
- 压缩的 artifact 层——这项特性会让处理大型可压缩文件（如数据集或日志）的工作负载受益——也[计划在未来支持](https://github.com/cri-o/cri-o/issues/9132)。
- 支持[读写模式的 image volume 挂载](https://github.com/kubernetes/kubernetes/issues/131557)，在不牺牲运行时安全的前提下放宽限制，将有助于简化分发方案。

随着这些能力成熟，OCI artifact 会成为构建可扩展、安全、可移植的 AI 系统时更加不可或缺的一环。

## 一起塑造 AI 原生的 Kubernetes

Kubernetes 社区正在通过若干新工作组（WG）把这轮转型的各个方面正式化，以推动对 AI 的支持：

- [**WG AI Conformance**](https://github.com/kubernetes/community/pull/8515)：定义在各类符合规范的 Kubernetes 实现中，AI 支持应该是什么样子。
- [**WG AI Integration**](https://github.com/kubernetes/community/pull/8519)：聚焦于把 AI/ML 组件集成进更广的 Kubernetes 生态。
- [**WG AI Gateway**](https://github.com/kubernetes/community/pull/8521)：探索面向模型服务与推理工作负载的服务化接口。

这些举措说明 AI 工作负载在云原生环境中的重要性正在上升。如果你对 Kubernetes 和 AI 都有热情，现在正是参与的好时机。

感谢阅读！如果这个话题与你产生共鸣，欢迎参与讨论、提出新特性或改进建议。如果你想聊聊这些，也欢迎通过 [Kubernetes Slack](https://kubernetes.slack.com/team/U53SUDBD4) 直接联系我。

---

## 总结

- **核心思路是「复用」而不是「新建」**：registry、签名、扫描、拉取、缓存这一整套容器供应链已经存在，把模型做成 OCI artifact 等于免费继承它们，而不是再造一套模型分发体系。
- **ModelPack 解决的是格式标准化，不是运行时**：它定义模型如何被包装成 artifact、如何分发给执行环境；真正的挂载与组装动作由 CRI-O 这类运行时完成，两者是分层关系。
- **Image Volume 是 AI 场景的关键接口**：它把「模型从哪来」和「容器镜像怎么构建」解耦——模型可以独立于业务镜像更新，基础层还能被不同变体复用，这对动辄几 GB 的权重文件是实打实的带宽与构建时间优化。
- **当前能力的边界要清楚**：artifact 支持已经可用，但签名校验、层压缩、读写挂载都还没落地；在把生产环境的模型交付迁过去之前，需要评估这三项缺失是否触及你的合规或性能底线。
- **社区渠道是开放的**：WG AI Conformance / Integration / Gateway 三个工作组的提案都在 kubernetes/community 仓库里，这不是一个封闭的设计过程。

一句话：OCI artifact 给 AI 模型带来的最大价值不是「新格式」，而是让模型终于进入了容器镜像那套已经被验证十年的供应链。
