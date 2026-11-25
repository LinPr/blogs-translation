# 认识 KWOK：Kubernetes WithOut Kubelet

> 原文标题：Introducing KWOK: Kubernetes WithOut Kubelet
> 原文链接：https://kubernetes.io/blog/2023/03/01/introducing-kwok/
> 发布日期：2023-03-01
> 原文作者：Shiming Zhang (DaoCloud), Wei Huang (Apple), Yibo Zhuang (Apple)

---

## 核心要点

- KWOK 是「Kubernetes WithOut Kubelet」：**几秒内造出数千节点的集群**，不需要真机、不需要 kubelet，单机笔记本就能跑。
- 两个工具分工明确：`kwok` 负责模拟节点、Pod 及其他 API 资源的生命周期；`kwokctl` 是帮你一键建/管集群的 CLI。
- 速度快的原因是它**只模拟状态更新**：不调度真实容器、不挂载卷、不跑设备插件，用简单公式近似节点与 Pod 的状态变化。
- 任何人只要用符合 Kubernetes API 的客户端（kubectl、helm、kui）就能操作它，因此对控制器开发者而言几乎零适配成本。
- 典型场景是控制器的规模与边界测试：数千节点下的扩缩容行为、节点故障、网络分区、feature gate 差异，都能用脚本批量制造。
- 它**不是 kubelet 的替代品**：不保证性能与行为准确性，也不实施任何安全策略，默认信任来自 kube-apiserver 的所有请求。

## 导读

写 Kubernetes 控制器最痛的时刻，往往不是写逻辑，而是验证逻辑：你需要一个有一千个节点的集群来观察扩缩容，需要制造节点 NotReady 来测试重调度，需要反复试不同的 feature gate 组合——这些在真实集群上要么贵得离谱，要么根本做不到可重复。KWOK 把这个问题反了过来：既然控制器只关心 API server 里的对象状态，那就不必真的跑容器，只要让对象状态按预期变化即可。这篇文章介绍了 KWOK 的两个组件、五条优势、四类用例和三条明确的局限。理解「它是装出来的，不是跑出来的」这句话，你就知道什么时候该用它、什么时候它会骗你。

---

你有没有想过，怎样在几秒内搭起一个数千节点的集群？怎样用极低的资源占用模拟真实节点？怎样在不花大笔基础设施费用的情况下，对 Kubernetes 控制器做规模化测试？

如果上面任何一个问题的答案是「想过」，那你可能对 KWOK 感兴趣——一个让你几秒内创建数千节点集群的工具包。

## KWOK 是什么？

KWOK 是 Kubernetes WithOut Kubelet 的缩写。目前它提供两个工具：

`kwok`
:   `kwok` 是这个项目的基石，负责模拟假节点、Pod 及其他 Kubernetes API 资源的生命周期。

`kwokctl`
:   `kwokctl` 是一个 CLI 工具，用于简化集群的创建与管理，集群中的节点由 `kwok` 模拟。

> 💡 **译注**：为什么要把 `kwok` 和 `kwokctl` 拆成两层？因为模拟器的本质是一个**控制器**：它 watch API server 里的 Node / Pod，然后按规则回写状态。要让它有用，还得有人先把 etcd、kube-apiserver、controller-manager、scheduler 这套控制平面跑起来——这件事在本地做很琐碎（证书、kubeconfig、端口、进程托管）。`kwokctl` 就是把「起控制平面 + 部署 kwok + 生成 kubeconfig」打包成一条命令，让你得到的是一个 `kubectl get nodes` 有输出的**真集群**，只是节点是空壳。

## 为什么用 KWOK？

KWOK 有几个优势：

- **速度**：几乎瞬间就能创建和删除集群与节点，不需要等待启动或供给（provisioning）。
- **兼容性**：KWOK 可与任何符合 Kubernetes API 的工具或客户端配合使用，例如 kubectl、helm、kui 等。
- **可移植性**：KWOK 对硬件或软件没有特定要求。装好 Docker 或 Nerdctl 后，用预构建镜像就能运行；所有平台也都有二进制包，安装很方便。
- **灵活性**：你可以配置不同的节点类型、label、taint、容量（capacity）、condition 等，也可以配置不同的 Pod 行为和状态，从而测试不同场景与边界情况。
- **性能**：你可以在笔记本上模拟数千个节点，而不会显著消耗 CPU 或内存资源。

## 有哪些使用场景？

KWOK 可用于多种目的：

- **学习**：你可以用 KWOK 学习 Kubernetes 的概念与特性，而无需担心资源浪费或其他后果。
- **开发**：你可以用 KWOK 为 Kubernetes 开发新特性或工具，而不需要访问真实集群，也不需要额外组件。
- **测试**：
  - 你可以衡量应用或控制器在不同节点数和（或）Pod 数下的扩展表现。
  - 你可以创建大量带有不同 resource request 或 limit 的 Pod 或 Service，在集群上制造高负载。
  - 你可以通过修改节点 condition 或随机删除节点来模拟节点故障或网络分区。
  - 你可以通过启用不同的 feature gate 或 API 版本来测试控制器与 Kubernetes 其他组件或特性的交互。

下图展示了 KWOK 集群里一次「创建 Pod」请求经过的路径，可以看到它与真实集群最大的差别就在最后一步：

{{< figure src="/images/posts/kubernetes/494-introducing-kwok/01-architecture.svg"
    caption="KWOK 的模拟回路：kubectl 的请求照常进入 kube-apiserver，kwok 以 watch 的方式看到对象变化后，直接把「模拟出来」的节点 / Pod 状态 patch 回 API server，全程没有 kubelet 参与。" >}}

## 有哪些局限？

KWOK 并不打算完全取代其他方案。有一些局限你需要了解：

- **功能**：KWOK 不是 kubelet，在 Pod 生命周期管理、卷挂载、设备插件等方面可能表现出不同行为。它的主要功能是模拟节点与 Pod 状态的更新。
- **准确性**：需要强调的是，KWOK 不会准确反映真实节点在各种工作负载或环境下的性能与行为，它只是用简单公式去近似某些行为。
- **安全性**：KWOK 不会对模拟节点实施任何安全策略或机制。它假定来自 kube-apiserver 的所有请求都是已授权且合法的。

> 💡 **译注**：这三条局限指向同一个事实——KWOK 模拟的是**状态机**，不是**运行时**。所以它能验证「我的控制器看到 999 个 Pending Pod 时的行为」，却无法验证「我这套调度策略在内存压力下会不会把节点拖垮」；能验证准入 webhook 的返回值，却因为「不实施安全策略」而不能用来验证策略是否真的生效。用它测试时，凡是涉及真实资源消耗、真实 kubelet 行为、真实权限校验的断言，都应该留到真实集群上跑。

下图对比了两种集群在执行体上的差别：

{{< figure src="/images/posts/kubernetes/494-introducing-kwok/02-compare.svg"
    caption="同一套控制平面、同一个 API，区别只在「谁把 Node 和 Pod 的状态写回去」：真实集群由每台机器上的 kubelet 负责，KWOK 集群由模拟器负责。" >}}

## 快速上手

如果你有兴趣试用 KWOK，请查看它的[文档](https://kwok.sigs.k8s.io/)了解详情。

用 kwokctl 管理模拟集群

## 参与进来

如果你有兴趣参与 KWOK 相关未来的讨论或开发，有几种参与方式：

- Slack：日常使用讨论见 [#kwok](https://kubernetes.slack.com/messages/kwok/)，开发讨论见 [#kwok-dev](https://kubernetes.slack.com/messages/kwok-dev/)。（工作区邀请见 [slack.k8s.io](https://slack.k8s.io/)）
- 在 [sigs.k8s.io/kwok](https://sigs.k8s.io/kwok/) 提交 Issue / PR / Discussion。

我们欢迎任何愿意加入这个激动人心的项目的人的反馈与贡献。

---

## 总结

- **它把「集群规模」变成可编程资源**：节点数、节点状态、Pod 状态都可以用 YAML 描述并按需变化，这让「千节点规模的控制器测试」从一次性工程变成可重复的单元测试式流程。
- **省钱省在基础设施，而不是省在验证深度**：KWOK 让你不必为规模测试付真实机器的钱，但代价是性能与行为的真实性，涉及资源争抢、kubelet 行为的结论必须在真集群复核。
- **兼容性来自 API 而非适配层**：kubectl、helm、kui 等工具照常能用，说明 KWOK 没有发明新协议，只是往 API server 里写对象——这也是它能被当作「测试夹具」而不是「另一个产品」的原因。
- **别把它当安全测试环境**：它默认信任来自 kube-apiserver 的所有请求，不实施任何策略，所以准入控制、RBAC 之外的安全断言在这里没有意义。
- **`kwok` 与 `kwokctl` 要分清**：前者是模拟器本体，可以接到任何既有集群；后者是本地一键环境，适合 CI 与个人开发，两者不是二选一的关系。

