# 别慌：Kubernetes 与 Docker

> 原文标题：Don't Panic: Kubernetes and Docker
> 原文链接：https://kubernetes.io/blog/2020/12/02/dont-panic-kubernetes-and-docker/
> 发布日期：2020-12-02
> 原文作者：Jorge Castro, Duffie Cooley, Kat Cosgrove, Justin Garrison, Noah Kantrowitz, Bob Killen, Rey Lejano, Dan "POP" Papandrea, Jeffrey Sica, Davanum "Dims" Srinivas

---

## 核心要点

- v1.20 起 Kubernetes 弃用 Docker 作为容器运行时，但**你不会因此无法构建、也无法运行镜像**——被弃用的是 dockerd 这一层，不是镜像格式。
- 关键区分：Docker 是一个完整技术栈，其中 `containerd` 才是 Kubernetes 真正需要的部分；Docker 不实现 CRI，所以需要 dockershim 这个中间层。
- 用 `docker build` 产出的其实是 OCI 镜像，任何符合 OCI 的镜像对 Kubernetes 来说都一样，containerd 和 CRI-O 都能拉取运行。
- 托管集群（AKS、EKS、GKE）用户需要确认工作节点在 Docker 支持移除前已切到受支持的运行时；自建集群用户需要自己换运行时。
- 依赖 `/var/run/docker.sock` 的工作流（常被称为 Docker in Docker）在换运行时后会断掉，替代方案有 kaniko、img、buildah。
- 原文在 v1.20 时预告「最早 1.23 移除」，后经更新确认 dockershim 已在 v1.24 移除。

## 导读

这条公告发布时，社交媒体上流传的说法是「Kubernetes 要抛弃 Docker 了」，而原文第一句就是「你不需要恐慌」。文章做的工作其实很简单：把「Docker 这个工具」和「Docker 这个运行时」拆开，解释为什么一个完整的开发栈（含 CLI、构建、网络、卷）不适合塞进 kubelet，以及为什么换运行时不会影响你已有的镜像。对开发者来说，结论是继续写 Dockerfile、继续 `docker build`；对自建集群的运维来说，结论是趁早把运行时换掉并检查周边脚本。

---

**更新：** *Kubernetes 通过 `dockershim` 对 Docker 的支持现已被移除。更多信息请阅读[移除 FAQ](https://kubernetes.io/dockershim)。你也可以通过专门的 [GitHub issue](https://github.com/kubernetes/kubernetes/issues/106917) 讨论这次弃用。*

---

Kubernetes 在 v1.20 之后[弃用 Docker](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.20.md#deprecation) 作为容器运行时。

**你不需要恐慌。事情没有听起来那么戏剧化。**

TL;DR：作为底层运行时的 Docker 正在被弃用，取而代之的是使用为 Kubernetes 创造的 [Container Runtime Interface（CRI）](https://kubernetes.io/blog/2016/12/container-runtime-interface-cri-in-kubernetes/)的运行时。Docker 产出的镜像会一如既往地在你的集群里与所有运行时配合工作。

如果你是 Kubernetes 的最终用户，对你来说不会有太多变化。这不意味着 Docker 的死亡，也不意味着你不能再把 Docker 当作开发工具使用。Docker 仍然是构建容器的有用工具，运行 `docker build` 得到的镜像依然可以在你的 Kubernetes 集群里运行。

如果你使用的是 AKS、EKS 或 GKE 这类托管 Kubernetes 服务，那么在 Docker 支持于未来某个 Kubernetes 版本中被移除之前，你需要确保工作节点使用的是受支持的容器运行时。如果你对节点做过定制，可能需要根据你的环境和运行时要求更新它们。请与服务提供商合作，确保做好升级测试与规划。

如果你自己搭建集群，你也需要做一些调整，以免集群出问题。在 v1.20 中，使用 Docker 会收到一条弃用警告。当 Docker 运行时支持在未来的某个版本中被移除时（~~目前计划是 2021 年底的 1.22 版本~~），它将不再被支持，你需要切换到其他合规的容器运行时，例如 containerd 或 CRI-O。只要确保你选择的运行时支持你当前使用的 docker daemon 配置（例如日志）即可。

## 那为什么会有混乱，大家在慌什么？

我们在这里谈的是两个不同的环境，混乱正来自这里。在你的 Kubernetes 集群内部，有一个叫做容器运行时的东西，负责拉取并运行你的容器镜像。Docker 是这个运行时的一个流行选择（其他常见选项包括 containerd 和 CRI-O），但 Docker 并不是为嵌入 Kubernetes 而设计的，问题就出在这里。

你看，我们称之为「Docker」的东西其实并不是单一的东西——它是一个完整的技术栈，其中一部分叫做「containerd」，本身就是一个高层容器运行时。Docker 之所以好用，是因为它做了大量 UX 增强，让开发阶段的人工交互变得非常容易；但对 Kubernetes 来说这些 UX 增强并不必要，因为 Kubernetes 不是人。

由于这层对人类友好的抽象，你的 Kubernetes 集群不得不借助另一个叫做 Dockershim 的工具，去够到它真正需要的东西，也就是 containerd。这并不理想，因为它多给了我们一个需要维护、也可能出问题的东西。实际发生的事情是：最早在 v1.23 版本，Dockershim 会从 Kubelet 中移除，其结果就是不再支持 Docker 作为容器运行时。你可能会想：既然 containerd 已经包含在 Docker 技术栈里，为什么 Kubernetes 还需要 Dockershim？

因为 Docker 不符合 CRI，也就是 [Container Runtime Interface](https://kubernetes.io/blog/2016/12/container-runtime-interface-cri-in-kubernetes/)。如果它符合，我们就不需要这个 shim，也就没有这回事了。但这不是世界末日，你不需要恐慌——你只需要把容器运行时从 Docker 换成另一个受支持的容器运行时。

> 💡 **译注**：为什么「符合 CRI」这么关键？CRI 是 kubelet 与运行时之间的唯一契约：kubelet 只会说 CRI 这一种语言，凡是能听懂它的运行时都能被直接驱动。Docker 有自己的 API（dockerd），于是 Kubernetes 只能额外维护一段把 CRI 调用翻译成 Docker API 的代码，也就是 dockershim。这段翻译代码要同时跟随 Docker 与 CRI 两边演进，是纯粹的维护成本——移除它，不是移除 Docker。

下图展示「Docker 是一个技术栈」这件事，以及 Kubernetes 真正需要的是其中哪一层：

![Docker 从 CLI 到 runc 是一整条栈：Kubernetes 需要的只是 containerd 及其以下的运行时能力，CLI、构建、网络、卷这些 UX 层对它没有意义。](/images/posts/kubernetes/358-dont-panic-kubernetes-and-docker/01-docker-stack.svg)

有一点需要注意：如果你今天在集群内的工作流依赖底层的 docker socket（`/var/run/docker.sock`），那么换用其他运行时会让你无法再使用它。这种模式通常被称为 Docker in Docker。针对这个具体用例有很多可选方案，包括 [kaniko](https://github.com/GoogleContainerTools/kaniko)、[img](https://github.com/genuinetools/img) 和 [buildah](https://github.com/containers/buildah)。

## 那这对开发者意味着什么？我们还要写 Dockerfile 吗？还用 Docker 构建东西吗？

这次变更针对的是另一个环境，与大多数人日常使用 Docker 的方式并不是同一个。你在开发机上安装的 Docker，和 Kubernetes 集群内部的 Docker 运行时没有关系。这确实容易混淆，我们理解。作为开发者，Docker 对你的用处和这条公告发布之前完全一样。Docker 产出的镜像其实并不是 Docker 专属的镜像——它是 OCI（[Open Container Initiative](https://opencontainers.org/)）镜像。任何符合 OCI 的镜像，无论你用什么工具构建，对 Kubernetes 来说看起来都一样。[containerd](https://containerd.io/) 和 [CRI-O](https://cri-o.io/) 都知道如何拉取并运行这些镜像。这正是我们为「容器应该长什么样」制定标准的原因。

所以，这个变化要来了。它会给一些人带来麻烦，但并不灾难性，总体上是件好事。取决于你与 Kubernetes 交互的方式，这可能对你毫无影响，也可能需要做一点工作。长远来看，它会让事情更简单。如果这仍然让你困惑，那没关系——这里面的东西很多，Kubernetes 有太多活动部件，没有人是其中 100% 的专家。无论经验水平高低、问题复杂与否，我们都欢迎任何提问！我们的目标是尽可能让每个人都了解即将到来的变化。希望这篇文章解答了你的大部分疑问，也安抚了一些焦虑！❤️

想找更多答案？看看配套的 [Dockershim 移除 FAQ](https://kubernetes.io/blog/2022/02/17/dockershim-faq/) *（2022 年 2 月更新）*。

---

## 总结

- **两层含义要分清。** 「Docker 作为开发工具」和「Docker 作为 kubelet 的容器运行时」是两个独立的事，被弃用的是后者中的适配层。
- **镜像不变，运行时可变。** 镜像遵循 OCI 规范，`docker build` 的产物在 containerd、CRI-O 上照跑；因此迁移不需要重建镜像。
- **危险区在 socket。** 真正会被打断的是依赖 `/var/run/docker.sock` 的构建与 CI 工作流，需要提前换成 kaniko/buildah 这类无 daemon 方案。
- **托管集群不是免检。** 服务商什么时候切换节点运行时不在你的控制之内，但节点定制（日志、私有仓库配置）需要你自己对齐。
- **原文的时间线有两处修正。** 初版写「最早 1.23」，随后划掉并改为 v1.24；顶部的更新说明还确认移除已经发生——引用时以最新状态为准。
- 一句话概括：Kubernetes 去掉的是一层为兼容 Docker API 而存在的翻译代码，Docker 作为构建容器的工具仍然完好。
