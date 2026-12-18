# 在 Kubernetes 中实施网络策略

> 原文标题：Enforcing Network Policies in Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/10/enforcing-network-policies-in-kubernetes/
> 发布日期：2017-10-30
> 原文作者：Ahmet Alp Balkan（Google）

---

## 核心要点

- 默认配置的集群里所有 Pod 可以互相发现、互相通信，没有任何限制；NetworkPolicy 是唯一的内建隔离手段。
- NetworkPolicy 在 Kubernetes 1.7 中成为 stable 特性，1.8 又新增了 egress 规则（限制出向连接的目标 IP 范围）。
- 策略本身不生效，必须由网络插件（Calico、Romana、Weave Net 等）实现；GKE 通过 Calico 提供 beta 支持。
- 两个 selector 分工固定：`spec.podSelector` 决定规则作用于哪些 Pod，`ingress.from` 决定谁被放行。
- 语义是**白名单**：省略 `ingress.from` 等于没有来源被放行；`podSelector: {}` 为空则匹配命名空间内全部 Pod。
- `spec.podSelector` 留空即可做出 default-deny 效果，此后必须为每一对需要通信的 Pod 显式写白名单。

## 导读

这篇文章出自 Kubernetes 1.8 深度系列，作者是 Google 的 Ahmet Alp Balkan。它回答的是一个很实际的问题：集群里跑着多个团队、多个应用，怎样才能像 VM 世界的安全组那样给 Pod 之间加防火墙。文章用两个最短的 manifest 把 NetworkPolicy 的白名单语义讲清楚——「留空等于全拒、空 selector 等于全匹」这条规则几乎所有人第一次都会踩错。读完你会知道策略为什么必须依赖网络插件、`networking.k8s.io/v1` 的两个 selector 各自管什么，以及 1.8 新增的五项能力分别解决什么场景。

---

***编者按：**本文是[探讨 Kubernetes 1.8 新特性的深度系列文章](https://kubernetes.io/blog/2017/10/five-days-of-kubernetes-18)中的一篇。*

Kubernetes 现在提供了这样的能力：通过[网络策略](https://kubernetes.io/docs/concepts/services-networking/network-policies/)来实施「哪些 Pod 可以与哪些 Pod 通信」的规则。该特性在 Kubernetes 1.7 中已成为 stable，可以在受支持的网络插件上直接使用。Kubernetes 1.8 版本又为它增加了更强的能力。

## 网络策略：它意味着什么？

在一个使用默认设置配置的 Kubernetes 集群里，所有 Pod 都可以不受任何限制地发现彼此并相互通信。新的 Kubernetes 对象类型 NetworkPolicy 让你可以允许或阻止到 Pod 的流量。

如果你在一个 Kubernetes 集群里运行多个应用，或者在多个团队之间共享一个集群，那么创建防火墙以允许 Pod 之间通信、同时阻断其他网络流量，是一项安全最佳实践。网络策略对应于虚拟机世界里的 Security Groups 概念。

下图对比有无策略的两种状态：

![NetworkPolicy 是白名单模型：未配置任何策略时 Pod 之间互通无阻；一旦有了 default-deny，命名空间内入向流量默认全部丢弃，必须逐条显式放行。](/images/posts/kubernetes/170-enforcing-network-policies-in-kubernetes/01-whitelist-model.svg)

## 如何为集群添加网络策略？

网络策略由网络插件实现。这些插件通常会在你的集群里安装一套 overlay 网络，以实施所配置的网络策略。包括 [Calico](https://kubernetes.io/docs/tasks/configure-pod-container/calico-network-policy/)、[Romana](https://kubernetes.io/docs/tasks/configure-pod-container/romana-network-policy/) 与 [Weave Net](https://kubernetes.io/docs/tasks/configure-pod-container/weave-network-policy/) 在内的多个网络插件都支持使用网络策略。

Google Container Engine（GKE）也通过 Calico 网络插件为[网络策略](https://cloud.google.com/container-engine/docs/network-policy)提供 beta 支持，用下面的命令创建集群即可启用：

```
gcloud beta container clusters create --enable-network-policy
```

> 💡 **译注**：为什么「策略必须由插件实现」这件事值得强调？NetworkPolicy 只是一个存在于 apiserver 里的声明式对象，Kubernetes 自身并没有强制执行它的数据面——CNI 插件才是那个真正把 iptables / eBPF 规则写进内核的角色。这意味着选了不支持的插件，你 `kubectl apply` 完 manifest 会成功，`kubectl get networkpolicy` 也能看到对象，但流量一条都不受限制：**「对象存在」不等于「策略生效」**，这是排查网络策略问题时的第一个检查点。

## 如何配置一条网络策略？

安装好实现网络策略的网络插件之后，你需要创建一个类型为 NetworkPolicy 的 Kubernetes 资源。这个对象描述了两组基于标签的 Pod 选择器，分别匹配：

1. 该网络策略所作用于的一组 Pod（必填）
2. 被允许相互访问的一组 Pod（可选）。如果省略该字段，它不匹配任何 Pod，因此没有任何 Pod 被允许；如果指定一个空的 Pod 选择器，它匹配所有 Pod，因此所有 Pod 都被允许。

下图说明这两个 selector 的分工：

![一条 ingress 规则里，spec.podSelector 圈定「保护谁」，ingress.from 圈定「谁能进来」；前者必填，后者缺省即全拒——这条不对称是理解 NetworkPolicy 的关键。](/images/posts/kubernetes/170-enforcing-network-policies-in-kubernetes/02-selectors.svg)

## 示例：限制到某个 Pod 的流量

下面这条网络策略示例会阻断集群内到一组 Web 服务器 Pod 的全部流量，只有策略配置中放行的 Pod 例外。

要实现这套设置，请创建一个带如下 manifest 的 NetworkPolicy：

```
kind: NetworkPolicy
apiVersion: networking.k8s.io/v1
metadata:
  name: access-nginx
spec:
  podSelector:
    matchLabels:
      app: nginx
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: foo
```

一旦应用了这份配置，就只有带标签 **app: foo** 的 Pod 能与带标签 **app: nginx** 的 Pod 通信。更详细的教程见 [Kubernetes 文档](https://kubernetes.io/docs/tasks/administer-cluster/declare-network-policy/)。

## 示例：默认阻断所有 Pod 之间的流量

如果你把 `spec.podSelector` 字段指定为空，该网络策略匹配的 Pod 集合就是命名空间内的所有 Pod，从而默认阻断 Pod 之间的全部流量。这种情况下，你必须显式创建网络策略，把 Pod 之间所有的通信都加入白名单。

你可以在 Kubernetes 集群中应用下面的 manifest 来启用这样一条策略：

```
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
spec:
  podSelector:
```

## 其他网络策略特性

除了前面的示例，你还可以让网络策略 API 实施更复杂的规则：

- Egress 网络策略：在 Kubernetes 1.8 中引入，你可以限制工作负载与指定 IP 范围之外的资源建立连接。
- IP 网段支持：除了使用 `podSelector` / `namespaceSelector`，你还可以用 CIDR 块指定 IP 范围，在 ingress 或 egress 规则中放行 / 拒绝流量。
- 跨命名空间策略：使用 `ingress.namespaceSelector` 字段，你可以为集群中特定命名空间或所有命名空间实施网络策略。例如，你可以创建特权 / 系统命名空间，让其中的 Pod 在其他 Pod 被默认策略阻断时仍可通信。
- 限制端口号：使用 `ingress.ports` 字段，你可以指定策略要实施的端口号。如果省略该字段，策略默认匹配所有端口。例如，你可以借此只允许一个监控 Pod 查询应用的监控端口。
- 单条策略包含多条 ingress 规则：由于 `spec.ingress` 字段是数组，你可以在同一个 NetworkPolicy 对象里，用不同的 Pod 选择器放行不同端口的访问。例如，一条 NetworkPolicy 可以有一个 ingress 规则把带 `kind: monitoring` 标签的 Pod 放行到 9000 端口，另一个 ingress 规则把带 `app: foo` 标签的 Pod 放行到 80 端口，而不必额外创建一个 NetworkPolicy 资源。

## 了解更多

- 延伸阅读：[网络策略文档](https://kubernetes.io/docs/concepts/services-networking/network-policies/)
- 延伸阅读：[非官方网络策略指南](https://ahmet.im/blog/kubernetes-network-policy/)
- 动手实践：[声明一条网络策略](https://kubernetes.io/docs/tasks/administer-cluster/declare-network-policy/)
- 试一试：[网络策略配方集](https://github.com/ahmetb/kubernetes-networkpolicy-tutorial)

## 总结

- **先确认插件，再写策略**：Calico、Romana、Weave Net 等插件才提供数据面强制执行；GKE 上需用 `--enable-network-policy` 创建集群。对象创建成功不代表流量被拦截。
- **两个 selector 别混淆**：`spec.podSelector` 是必填的「保护对象」，`ingress.from` 是可选的「允许来源」。省略 `from` 等于不放行任何来源，这与「放行所有来源」正好相反。
- **default-deny 是推荐起点**：`podSelector: {}` 一行即可把命名空间内入向流量全部阻断，之后按需逐条开白，比反过来「先全通再逐个禁」安全得多。
- **1.8 的关键增量是 egress**：在此之前策略只能拦入向流量，出向连接无从约束；再配合 CIDR 网段、端口级规则与跨命名空间选择器，表达能力才接近 VM 世界的 Security Group。
- **跨命名空间用 `namespaceSelector`**：多租户场景下，系统 / 监控命名空间通常需要被单独放行，这正是此字段的用途。
