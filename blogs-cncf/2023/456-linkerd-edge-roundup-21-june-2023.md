# Linkerd edge 版本速览：2023 年 6 月 21 日

> 原文标题：Linkerd edge roundup: 21 June 2023
> 原文链接：https://www.cncf.io/blog/2023/07/14/linkerd-edge-roundup-21-june-2023/
> 发布日期：2023-07-14
> 原文作者：Matei David

---

## 核心要点

- edge-23.6.2（2023-06-20 发布）为 HTTPRoute 引入超时能力，实现的是 Gateway API 的 [GEP-1742](https://gateway-api.sigs.k8s.io/geps/gep-1742/) 提案，目前该提案仍处于 Provisional（暂定）状态。
- 同一版本修复了两个社区贡献的问题：用 Helm 以 HA 模式安装 Linkerd 时 `linkerd check` 不再跳过校验；构建多架构 Docker 产物时可以指定 Docker builder。
- edge-23.6.1（2023-06-13 发布）把 Linkerd CNI 插件改为**只走 chained 模式**，以消除启动期竞态：插件不再自己创建 CNI 配置，而是等待链上其他组件先创建。
- 另外两项社区修复：负载状态下可以正确关闭 topology-aware service routing；multi-cluster Link Helm Chart 支持指定 `logFormat`。
- Linkerd 通常每周发布一个 edge 版本；edge 是稳定版之前的尝鲜通道，GEP-1742 相关实现可能在下一个稳定版前还会调整。

## 导读

这是一篇项目侧的版本更新通报，把 Linkerd 在 2023 年 6 月发布的两个 edge 版本（edge-23.6.1 与 edge-23.6.2）逐条讲清楚。重点有两个：一是紧跟 Gateway API 的 GEP-1742 提案，给 HTTPRoute 加上超时配置；二是把 CNI 插件收敛到 chained 模式，解决启动阶段 CNI 配置被覆盖的竞态问题。其余条目都来自社区贡献者的 PR，作者一一点名致谢。读完之后你应当能判断：这次该不该升级 edge、GEP-1742 的超时语义现在能不能用于生产。

## Linkerd 的 edge 版本

Linkerd 的 edge 版本是我们开发流程中很重要的一环，我们打算以后多聊聊这件事——仅 6 月我们就发了两个 edge 版本，我们认为所有人都应该知道它们。

6 月 20 日，我们发布了 edge-23.6.2。这个版本按 Gateway API [GEP-1742](https://gateway-api.sigs.k8s.io/geps/gep-1742/) 提案所定义的标准，为 HTTPRoutes 引入了超时能力。它还包含一批小的 bug 修复，以及两项来自社区成员的修复：

- 当 Linkerd 通过 Helm 以 HA 模式安装时，`linkerd check` 不会再跳过校验项。感谢 [Takumi Sue](https://github.com/mikutas)！
- 允许在构建多架构 Docker 产物时指定要使用的 Docker builder。感谢 [Mark Robinson](https://github.com/MarkSRobinson)！

6 月 13 日，我们发布了 edge-23.6.1。这个 edge 版本把 Linkerd CNI 插件改成始终以 chained 模式运行，以减少启动期的竞态，同时带来了另外两项社区修复：

- 在仍有负载的情况下，topology-aware service routing 现在可以被正确关闭。再次感谢 [Mark Robinson](https://github.com/MarkSRobinson)！
- 最后但同样重要：multi-cluster Link Helm Chart 现在支持指定 `logFormat`。感谢 [Arnaud Beun](https://github.com/bunnybilou)！

和往常一样，你可以用下面的命令安装最新的 edge 版本：

```
curl --proto '=https' --tlsv1.2 -sSfL https://run.linkerd.io/install-edge | sh
```

## GEP-1742 超时支持（edge-23.6.2）

**G**ateway API **E**nhancement **P**roposal——也就是 GEP——是修改 Gateway API 的正式流程的一部分，而 [GEP-1742](https://gateway-api.sigs.k8s.io/geps/gep-1742/) 引入了在 HTTPRoute 中指定两类超时的能力。超时对可靠性而言是重要特性，所以 Linkerd 一直在密切关注、也一直在参与这个 GEP。

由于该提案目前仍处于「Provisional」状态，在下一个稳定的 Linkerd 版本之前，我们可能还需要在这里做些改动；但它已经推进得足够远（见 Gateway API [PR#1997](https://github.com/kubernetes-sigs/gateway-api/pull/1997)），我们认为值得先实现出来，让大家试用。用得怎么样，请告诉我们！

> 💡 **译注**：超时看起来是「配一个数字」，但它决定的是故障域的形状。没有超时，一个变慢而不是变死的上游会让调用方的连接池、goroutine、请求队列一路堆积，最终把局部故障放大成全链路雪崩。GEP-1742 之所以要分「请求超时」和「后端请求超时」两类，是因为在网关/网格这一层，这两件事的语义完全不同：前者约束客户端到代理的整段耗时，后者约束代理到上游的那一段——只有分开配，才能在「上游慢」和「链路慢」之间做出正确的熔断与重试决策。

## CNI 变更（edge-23.6.1）

Linkerd 在启动时要做的大量工作，是把网络配置好，让 Linkerd 能在网格内部路由，这有时意味着要使用 Linkerd CNI 插件。CNI 插件很棘手，尤其是在顺序方面（如果你看过 [Service Mesh Academy 那期讲启动过程的内容](https://buoyant.io/service-mesh-academy/what-really-happens-at-startup)，应该深有体会），我们遇到了一些情况：与 CNI 插件的竞态会导致问题。

为了对抗这些竞态，我们把 CNI 插件改成只使用 chained 模式。Linkerd CNI 插件以前在找不到 CNI 配置时会自己创建一个；现在它会始终等待 CNI 链上的其他组件先把配置创建好。无论使用哪家 CNI 插件提供方，这都大大降低了其他 CNI 插件意外覆盖 Linkerd 配置的可能性。

> 💡 **译注**：为什么「只等不建」能解决问题？CNI 的配置目录（通常是 `/etc/cni/net.d/`）是多个插件共享的、按文件名字典序生效的一个平面。谁先写、谁后写，决定了最终生效的那份 conflist 里到底链了哪些插件。Linkerd 若在别人之前抢先落一份配置，后面那个插件的安装逻辑就可能整份覆盖掉它——Linkerd 的 iptables 规则随之消失，Pod 起来却没有流量劫持。改成 chained 模式后，Linkerd 只做「往别人的链里追加自己」这一步，把「谁创建」这个不确定性彻底让出去。

两种做法在启动期的差别可以这样对照：

{{< figure src="/images/posts/cncf/456-linkerd-edge-roundup-21-june-2023/01-cni-chained-mode.svg"
    caption="Linkerd CNI 插件从「找不到配置就自己创建」改为「始终等待链上其他组件先创建」：前者在启动期与其他 CNI 插件争抢同一份配置，后者放弃创建权、只做追加，从而消除竞态。" >}}

## 如何反馈

我们非常想知道这些版本在你那里表现如何！完整更新日志见 <https://github.com/linkerd/linkerd2/releases/tag/edge-23.6.1> 与 <https://github.com/linkerd/linkerd2/releases/tag/edge-23.6.2>，也欢迎在 [Slack](https://slack.linkerd.io/) 或新的 [Buoyant Linkerd Forum](https://linkerd.buoyant.io/) 上给我们反馈。期待听到你的声音——happy meshing！！

---

*Linkerd 通常每周都会发新的 edge 版本；请关注这个系列以保持跟进。也欢迎对这个博客系列提出反馈！在 [Linkerd Slack](https://slack.linkerd.io/) 上 ping `@flynn` 即可。*

---

## 总结

- **edge-23.6.2 的核心增量是 HTTPRoute 超时**，实现的是 Gateway API GEP-1742 提案；因为提案仍是 Provisional，属于「先给你用、语义可能变」的功能，生产环境采用需要接受后续升级时的行为调整。
- **edge-23.6.1 的核心增量是 CNI 收敛到 chained 模式**：从「找不到配置就自己创建」改为「始终等待链上其他组件先创建」，用放弃主动权的方式消除了配置覆盖竞态。
- 两个版本合计四项社区贡献（`linkerd check` 的 HA 校验、多架构构建的 builder 选择、负载下关闭 topology-aware routing、Linkerd Helm Chart 的 `logFormat`），说明这个项目对边缘用例的反馈回路很紧。
- edge 是周更的尝鲜通道，不是稳定版；要上生产应等这些改动进入 stable 版本，尤其 GEP-1742 相关代码在稳定版前仍可能变动。
- 升级方式始终是一条 `install-edge` 脚本，真正的评估成本在于验证 CNI 链行为与超时语义是否符合你的集群现状。
