# Kubernetes 为什么不用 libnetwork

> 原文标题：Why Kubernetes doesn’t use libnetwork
> 原文链接：https://kubernetes.io/blog/2016/01/why-kubernetes-doesnt-use-libnetwork/
> 发布日期：2016-01-14
> 原文作者：Tim Hockin（Google）

---

## 核心要点

- Kubernetes 在 1.0 之前就有了自己的网络插件机制，与 Docker 的 libnetwork / CNM 同期出现，但至今仍保留 "alpha" 标记。
- 真正卡点不是 API 形状，而是 Docker 的 global driver 依赖 libkv 做跨机协调——要么让集群管理员再跑一套 consul/etcd/zookeeper，要么由 Kubernetes 提供 libkv 实现，两者在性能、可伸缩性和安全性上都不可接受。
- Docker 1.8/1.9 的 "discovery" 实现会写坏容器的 `/etc/hosts`，1.10 又计划内置 DNS server，而这些都难以关闭；容器级命名与 Kubernetes 已有的 service 命名、发现、绑定模型冲突。
- 绕开 libnetwork 直接驱动 remote plugin 可行，但会失去 in-process 的 "bridge" 与 "overlay"，libnetwork 的价值所剩无几。
- Kubernetes 因此押注 CoreOS/appc 的 CNI：没有 daemon、比 CNM 简单得多、有跨 runtime 的可能，用 shell 脚本就能包装出定制插件；早期原型已能把 kubelet 里几乎 100% 硬编码的网络逻辑外移。

## 导读

这篇文章回答的是一个当时被反复追问的问题：Docker 已经发布了网络插件支持，为什么 Kubernetes 不直接采用 libnetwork？作者给出的答案分两层：技术层是 CNM 的设计假设（local/global driver 划分、libkv 抽象、容器级命名、内置 DNS）与 Kubernetes 的模型不兼容；协作层是这些问题反馈给 Docker 后多被以「按设计如此」关闭。文章也坦承选 CNI 的代价：`docker inspect` 看不到 IP、`docker run` 起的容器可能与 Kubernetes 的容器不通、网络厂商要为 Kubernetes 单独提供 CNI driver。读完你能理解 2016 年容器网络标准之争的实质分歧点，也能明白为什么 CNI 最终成为事实标准。

---

在 1.0 发布之前，Kubernetes 就已经有了一个非常基础的网络插件形态——时间上大约与 Docker 的 [libnetwork](https://github.com/docker/libnetwork) 和 Container Network Model（[CNM](https://github.com/docker/libnetwork/blob/master/docs/design.md)）被引入同期。与 libnetwork 不同，Kubernetes 的插件系统至今仍保留着 "alpha" 标记。既然 Docker 的网络插件支持已经发布并被支持，我们常被问到一个显而易见的问题：为什么 Kubernetes 还没采用它？毕竟厂商几乎肯定会为 Docker 写插件——大家用同样的 driver 不是对所有人都更好吗？

在继续之前要记住一点：Kubernetes 是一个支持多种容器 runtime 的系统，Docker 只是其中之一。配置网络是每个 runtime 各自的一个切面，所以当人们问「Kubernetes 会支持 CNM 吗」，他们真正问的是「Kubernetes 会在 Docker runtime 下支持 CNM driver 吗」。如果能在各个 runtime 之上实现统一的网络支持，那当然很好，但那并不是一个明确的目标。

确实，Kubernetes 没有为 Docker runtime 采用 CNM/libnetwork。事实上，我们一直在考察 CoreOS 提出、属于 App Container（[appc](https://github.com/appc)）规范一部分的另一种模型：Container Network Interface（[CNI](https://github.com/appc/cni/blob/master/SPEC.md)）。为什么？原因不少，既有技术上的，也有非技术上的。

首先也是最重要的：Docker 网络 driver 的设计里有一些根本性假设，这些假设会给我们带来问题。

下图概括了两种模型在关键设计取向上的差异：

{{< figure src="/images/posts/kubernetes/048-why-kubernetes-doesnt-use-libnetwork/01-cni-vs-cnm.svg" caption="CNM 把跨机协调交给 libkv 并引入 local/global driver 之分，driver 只能看到 Docker 内部 network ID；CNI 则是一次调用的插件，输入是 Pod 的网络命名空间与配置，网络语义仍由控制面掌握。" >}}

Docker 有 "local" 与 "global" 两类 driver 的概念。Local driver（例如 "bridge"）以机器为中心，不做任何跨节点协调。Global driver（例如 "overlay"）依赖 [libkv](https://github.com/docker/libkv)（一个 key-value 存储抽象）来做跨机器的协调。这个 key-value 存储又是一个插件接口，而且层次非常低（只有 key 和 value，没有语义）。要在 Kubernetes 集群里跑 Docker 的 overlay driver，我们要么需要让集群管理员另外跑一整套 [consul](https://github.com/hashicorp/consul)、[etcd](https://github.com/coreos/etcd) 或 [zookeeper](https://zookeeper.apache.org/)（见 [multi-host networking](https://docs.docker.com/engine/userguide/networking/get-started-overlay/)），要么就得自己提供一个由 Kubernetes 支撑的 libkv 实现。

后一种听起来很有吸引力，我们也尝试实现过，但 libkv 接口层次太低，而 schema 是 Docker 内部定义的。我们要么直接暴露底层的 key-value 存储，要么在（本身就跑在 key-value 系统之上的）结构化 API 上再提供一层 key-value 语义。出于性能、可伸缩性和安全性的考虑，这两种做法都不太有吸引力。净结果是整个系统会显著变得更复杂——而我们使用 Docker 网络的初衷恰恰是简化事情。

对于愿意且有能力运行 Docker global driver 所需基础设施、并自行配置 Docker 的用户，Docker 网络应该「直接可用」。Kubernetes 不会妨碍这种部署方式，而且无论项目朝哪个方向走，这个选项都应该保持可用。但对默认安装来说，实际的结论是：这对用户是不必要的负担，因此我们不能使用 Docker 的 global driver（包括 "overlay"），这也就消解了使用 Docker 插件的很大一部分价值。

Docker 的网络模型做了许多对 Kubernetes 并不成立的假设。在 Docker 1.8 和 1.9 中，它包含一个根本上就有缺陷的 "discovery" 实现，会导致容器内的 `/etc/hosts` 被写坏（[docker #17190](https://github.com/docker/docker/issues/17190)）——而且这不容易被关掉。在 1.10 版本中 Docker 计划[内置一个新的 DNS server](https://github.com/docker/docker/issues/17195)，而它是否能够被关闭尚不清楚。容器级命名对 Kubernetes 来说并不是正确的抽象——我们已经有自己的 service 命名、发现与绑定概念，也已经有自己的 DNS schema 和 server（基于久经验证的 [SkyDNS](https://github.com/skynetservices/skydns)）。Docker 内置的这些方案不满足我们的需求，却又无法禁用。

与 local/global 之分正交的另一个维度是：Docker 同时有 in-process 和 out-of-process（"remote"）两类插件。我们考察过是否能绕过 libnetwork（从而跳过上面那些问题）直接驱动 Docker remote 插件。不幸的是，这意味着我们不能使用任何 Docker 的 in-process 插件，尤其是 "bridge" 和 "overlay"，这又一次消解了 libnetwork 的大部分用处。

另一方面，CNI 在理念上与 Kubernetes 更契合。它比 CNM 简单得多，不需要 daemon，而且至少看起来是可以跨平台的（CoreOS 的 [rkt](https://coreos.com/rkt/docs/) 容器 runtime 支持它）。跨平台意味着有机会让网络配置在多个 runtime（例如 Docker、Rocket、Hyper）上表现一致。它遵循 UNIX 哲学：把一件事做好。

此外，包装一个 CNI 插件、产出更定制化的 CNI 插件是件轻而易举的事——用一个简单的 shell 脚本就能做到。在这方面 CNM 要复杂得多。这让 CNI 成为快速开发和迭代的一个有吸引力的选项。早期原型已经证明，可以把 kubelet 中当前几乎 100% 硬编码的网络逻辑外移到插件里。

我们研究过为 Docker [写一个运行 CNI driver 的 "bridge" CNM driver](https://groups.google.com/g/kubernetes-sig-network/c/5MWRPxsURUw)。结果发现这非常复杂。首先，CNM 和 CNI 的模型差别很大，两边的「方法」一个都对不上。前面讨论的 global 与 local、以及 key-value 的问题依然存在。假设这个 driver 声明自己是 local 的，那我们就得从 Kubernetes 拿关于逻辑网络的信息。

不幸的是，Docker driver 很难映射到像 Kubernetes 这样的其他控制面上。具体来说，driver 不会被告知容器所接入网络的名称——只有一个 Docker 内部署的 ID。这让 driver 很难反向映射到另一个系统里存在的任何网络概念。

这个问题以及其他问题已经被网络厂商反馈给 Docker 开发者，通常都以「按设计如此」关闭（[libnetwork #139](https://github.com/docker/libnetwork/issues/139)、[libnetwork #486](https://github.com/docker/libnetwork/issues/486)、[libnetwork #514](https://github.com/docker/libnetwork/pull/514)、[libnetwork #865](https://github.com/docker/libnetwork/issues/865)、[docker #18864](https://github.com/docker/docker/issues/18864)），尽管它们让非 Docker 的第三方系统更难集成。在整个调查过程中，Docker 一直明确表示，他们对偏离当前路线或把控制权下放的想法并不太开放。这让我们非常担忧，因为 Kubernetes 是 Docker 的补充、增加了如此多的功能，却又存在于 Docker 本身之外。

基于以上所有原因，我们选择把 CNI 作为 Kubernetes 的插件模型来投入。这会带来一些不幸的副作用。大多数相对次要（例如 `docker inspect` 不会显示 IP 地址），但有些是重要的。特别是，由 `docker run` 启动的容器可能无法与 Kubernetes 启动的容器通信，而网络集成商如果想与 Kubernetes 完整集成，就必须提供 CNI driver。另一方面，Kubernetes 会变得更简单、更灵活，早期引导过程中的许多丑陋之处（例如要配置 Docker 使用我们的 bridge）都会消失。

沿着这条路走下去，我们当然会持续留意更好、更简单的集成方式。如果你有想法，我们非常想听——到 [slack](http://slack.k8s.io/) 或我们的[网络 SIG 邮件列表](https://groups.google.com/g/kubernetes-sig-network)找我们。

> 💡 **译注**：为什么「给 Kubernetes 做一个 libkv 后端」走不通？libkv 抽象的是裸的 key-value，而 Kubernetes 的 API 是有结构、有版本、要经过准入控制的对象。要在其上伪装出裸 KV 语义，就得把结构化对象压平成 key，这既丢掉了 CAS/ watch 的语义优势，也让每次网络操作都要多绕几层序列化，性能和权限模型都会被破坏。CNI 反过来把「配置网络」定义成一次带参数的本地调用（`ADD`/`DEL`，入参含 netns 与 JSON 配置），控制面继续由 kubelet 掌握——谁持有语义、谁只是执行，这条边界划清了，复杂度就不必互相渗透。

## 总结

- 分歧的根因是「控制面归属」：CNM 要求 Docker daemon 持有网络语义并把状态放进 libkv，而 Kubernetes 已经有自己的 service 与 DNS 模型，无法让渡这部分。
- global driver 的跨机协调是最大的现实障碍：它把「多跑一套 etcd/consul/zookeeper」变成使用 overlay 网络的隐含前置条件。
- 绕道 remote plugin 看似能解耦，实际会失去 in-process 的 bridge 与 overlay，收益被抵消。
- 选 CNI 换来的是简单、可组合、可跨 runtime；代价是 `docker run` 与 Kubernetes 容器的互通性，以及要求网络厂商提供 CNI driver。
- 这条决策在文中被明确标注为「仍在 alpha」，说明它的稳定与生态成熟度需要按年计的时间来兑现。
