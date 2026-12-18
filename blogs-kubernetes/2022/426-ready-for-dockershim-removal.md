# 你的集群准备好迎接 v1.24 了吗？

> 原文标题：Is Your Cluster Ready for v1.24?
> 原文链接：https://kubernetes.io/blog/2022/03/31/ready-for-dockershim-removal/
> 发布日期：2022-03-31
> 原文作者：Kat Cosgrove

---

## 核心要点

- Dockershim 于 2020 年 12 月宣布废弃，在 **v1.24** 中正式移除，间隔一年多，符合项目「废弃后至少支持一年」的策略。
- 如果你用 Docker Desktop 构建应用镜像，那**不算**集群对 Docker 有依赖：Docker 产出的镜像遵循 OCI 规范，在任何 CRI 运行时上都能跑。
- Amazon EKS、Azure AKS、Google GKE 现已默认使用 containerd；若未自行改过运行时，托管集群用户可能什么都不用做。
- 真要用 Docker Engine 当运行时的，装 Mirantis 与 Docker 共同维护的 `cri-dockerd` 即可，不必为此停留在旧版本 Kubernetes 上。
- 无论自建还是托管，都值得排查依赖 Docker Engine 的遥测（telemetry）与安全 agent —— 这是最容易被忽略的一类受影响组件。

## 导读

Kubernetes v1.24 要移除 dockershim，这件事从 2020 年 12 月起已经预告了一年多。这篇短文是给集群运维者的行动清单：先判断自己是否真的受影响（很可能不受影响），再决定换 containerd 还是装 `cri-dockerd`，最后记得检查那些跑在节点上、偷偷依赖 Docker socket 的遥测与安全 agent。作者的核心结论很朴素——这次改动说到底只是「去掉中间人」，只要事先知道自己在做什么，升级过程不会有多少戏剧性。

---

早在 2020 年 12 月，Kubernetes 就宣布了 [Dockershim 的废弃](https://kubernetes.io/blog/2020/12/02/dont-panic-kubernetes-and-docker/)。在 Kubernetes 里，dockershim 是一层软件垫片（shim），让你可以在 Kubernetes 中使用完整的 Docker 引擎作为容器运行时。即将到来的 v1.24 版本中，我们将移除 Dockershim——从废弃到移除之间的这段延迟，符合[项目策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)：特性在废弃后至少还要支持一年。如果你是集群运维者，这篇指南讲的是进入这个版本前你实际需要知道的东西，以及你需要做什么才能保证集群不会倒掉！

## 首先，这件事到底影响你吗？

如果你在自建集群，或者不确定这次移除是否影响你，那就稳妥一点，[检查一下你是否对 Docker Engine 有任何依赖](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/check-if-dockershim-removal-affects-you/)。请注意：用 Docker Desktop 构建应用容器，并不构成集群对 Docker 的依赖。由 Docker 创建的容器镜像符合[开放容器倡议（OCI）](https://opencontainers.org/)——那是 Linux 基金会下的治理结构，定义了容器格式与运行时的行业标准。这些镜像在 Kubernetes 支持的任何容器运行时上都能正常工作。

如果你使用的是云厂商的托管 Kubernetes 服务，且没有显式改过容器运行时，那你可能什么都不用做。Amazon EKS、Azure AKS 和 Google GKE 现在都默认使用 containerd；不过如果你对节点做过定制，还是要确认它们不需要更新。要检查节点的运行时，请参考[查明节点上使用的是哪个容器运行时](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/find-out-runtime-you-use/)。

不管你是自建集群还是使用云厂商的托管 Kubernetes 服务，都可能需要[迁移那些依赖 Docker Engine 的遥测或安全 agent](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/migrating-telemetry-and-security-agents/)。

## 我对 Docker 有依赖，现在该怎么办？

如果你的 Kubernetes 集群依赖 Docker Engine，而你又打算升级到 Kubernetes v1.24（出于安全等考虑，你最终应该升级），那就需要把容器运行时从 Docker Engine 换成别的，或者使用 [cri-dockerd](https://github.com/Mirantis/cri-dockerd)。由于 [containerd](https://containerd.io/) 是 CNCF 的毕业项目，而且本来就是 Docker 内部的运行时，作为替代运行时是个稳妥的选择。幸运的是，Kubernetes 项目已经记录了[更换节点容器运行时](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/change-runtime-containerd/)的流程，并以 containerd 为例。切换到其他受支持运行时的步骤也类似。

## 我想升级 Kubernetes，又需要保持与 Docker 作为运行时的兼容性，有哪些选择？

别担心，你并没有被丢在寒风里，也不必承担停留在旧版 Kubernetes 上的安全风险。Mirantis 与 Docker 联合发布并正在维护一个 dockershim 的替代品，名为 [cri-dockerd](https://github.com/Mirantis/cri-dockerd)。如果你确实需要保持与 Docker 作为运行时的兼容性，按该项目文档中的说明安装 cri-dockerd 即可。

## 就这些？

是的。只要你进入这个版本时清楚知道有哪些改动、自己集群的细节是什么，并且确保与开发团队沟通清楚，这次升级就不会有多少戏剧性。你可能需要对集群、应用代码或脚本做一些改动，但这些要求都有文档记录。从把 Docker Engine 当运行时，切换到[其他受支持容器运行时之一](https://kubernetes.io/docs/setup/production-environment/container-runtimes/)实际上就是去掉中间人——因为 dockershim 存在的目的，本来就是去访问 Docker 自身所使用的那个容器运行时。从实际角度看，这次移除对你和对 Kubernetes 维护者长期都是更好的。

下图对比了移除前后 kubelet 的调用路径：

![1.23 及更早：kubelet 经内置的 dockershim 转译后调用 Docker Engine；1.24 起：kubelet 直接通过 CRI 调用 containerd/CRI-O，想继续用 Docker 则改由 cri-dockerd 独立维护这层适配。](/images/posts/kubernetes/426-ready-for-dockershim-removal/01-before-after.svg)

如果你还有疑问，请先查阅 [Dockershim 移除常见问题](https://kubernetes.io/blog/2022/02/17/dockershim-faq/)。

> 💡 **译注**：为什么这次移除被反复强调「大概率不影响你」？因为受影响的对象不是「用过 Docker」的集群，而是「kubelet 直接对接 Docker Engine」的集群——这两者经常被混淆。镜像格式（OCI）与运行时接入方式（CRI）是两个独立维度：Docker 构建的镜像本来就可以在 containerd 上运行，而 containerd 恰恰是 Docker 引擎自己内部使用的运行时。真正需要动手的只有那些在节点上读取 `docker.sock`、或依赖 `docker` CLI 的组件，比如部分监控与安全 agent。

---

## 总结

- **先分清「镜像」与「运行时」**：用 Docker 构建镜像不等于集群依赖 Docker Engine；OCI 镜像在所有 CRI 运行时上通用，所以镜像不用重建。
- **托管集群用户大概率零操作**：EKS、AKS、GKE 都已默认 containerd，除非你改过节点配置或装了依赖 Docker socket 的 agent。
- **两条可选路径**：换成 containerd/CRI-O 是长期方向，装 `cri-dockerd` 是保留 Docker Engine 的过渡方案，官方文档对两者都有步骤说明。
- **别忽略节点上的「隐性依赖」**：遥测与安全 agent 常常挂载 `docker.sock` 或调用 `docker` CLI，这类组件不会因 Kubernetes API 变更而报警，却会在运行时切换后直接失效。
- **一句话概括**：v1.24 的这次移除在网络与存储层面几乎无感，风险集中在「谁还在直接跟 Docker 说话」这一件事上。

