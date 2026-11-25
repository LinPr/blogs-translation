# Rancher 中的 Kubernetes：继续演进

> 原文标题：Kubernetes in Rancher: the further evolution
> 原文链接：https://kubernetes.io/blog/2016/07/kubernetes-in-rancher-further-evolution/
> 发布日期：2016-07-12
> 原文作者：Alena Prokharchyk（Rancher Labs）

---

## 核心要点

- Ingress 在 Rancher 里不需要改平台本身就能落地：Rancher 已有基于 HAproxy 的软件负载均衡器，补齐的只是一个监听 Ingress 事件、把规则翻译成 LB 配置、再把 LB 公网入口回写给 Ingress 的控制器。
- 控制器作为 Rancher Kubernetes system stack 的一部分部署，由 Rancher 监控健康状态，失败自动重建；还能用 `scale` annotation 横向扩 LB，两个实例会拿到两个公网 IP。
- PetSet 靠「pod 上的 annotation → endpoints → Service 的 DNS」这条链路提供稳定网络身份，`mdb-1.mongodb.namespace.svc.cluster.local` 这类名字因此可以解析。
- Rancher DNS 已经是 SkyDNS 的 drop-in 替代，但要支持 PetSet 还缺 Pod Identity 的解析能力，正在补。
- 集群联邦在 Rancher 的形态是：每个 Kubernetes 集群对应一个 Rancher environment，再额外建一个 environment 专门跑 federation 控制面。
- 1.4 的计划是干掉 Rancher 自己的 Kubernetes 分支，把网络集成改写成 CNI 插件，其余能力（CloudProvider、CredentialProvider、Ingress controller）本来就都是插件。

## 导读

这篇文章回答的是一个平台厂商视角的问题：当上游 Kubernetes 一次性丢出 Ingress、PetSet、Federation 三个新抽象，下游的发行版要动多少东西才能接住。答案分三档——Ingress 几乎零成本（只写控制器），PetSet 卡在 DNS 的 Pod Identity 上，Federation 要重构 environment 布局。读完你能看清「声明式 API + 控制器」这个模式为什么能降低集成的耦合度，以及一个自维护 fork 的代价最终如何把人推回上游。

---

Kubernetes 是 [Rancher](http://rancher.com/kubernetes) 支持的第一个外部编排平台，从发布至今，它已经成为我们用户中使用最广的一个，采纳速度还在快速增长。Kubernetes 在演进，Rancher 适配新特性的方式也在演进。我们最早支持的是 Kubernetes 1.1，1.2 一发布就切了过去，现在我们正在做 1.3 那些令人兴奋的新特性。下面我按阶段讲讲我们分别加了哪些支持。

### Rancher 与 Kubernetes 1.2

Kubernetes 1.2 引入了增强的 Ingress 对象，用来简化「让外部入站连接抵达集群内服务」这件事：这里有一篇讲 ingress 策略的[很好的博客](https://kubernetes.io/blog/2016/03/kubernetes-1-2-and-simplifying-advanced-networking-with-ingress/)。Ingress 资源让用户可以用很友好的方式为 Load Balancer 定义 host 路由规则和 TLS 配置。但它需要由一个 Ingress controller 来兜底——控制器负责把 Ingress 规则配置到对应云厂商的 Load Balancer 上。由于 Rancher 本身已经包含一个基于 HAproxy 的软件定义 Load Balancer，Ingress 资源要求的所有配置项我们本来就支持，Rancher 侧不需要任何改动就能采纳 Ingress。我们要做的，是写一个 Ingress controller：监听 Kubernetes 的 ingress 相关事件，据此配置 Rancher Load Balancer，并把 Load Balancer 的公网入口回写给 Kubernetes：

{{< figure src="/images/posts/kubernetes/092-kubernetes-in-rancher-further-evolution/01-flow.svg" caption="Ingress 对象本身只是声明；真正把声明变成可用入口的是中间那个控制器，以及它驱动的两层负载均衡器。" >}}

现在，这个 ingress controller 作为 Rancher Kubernetes system stack 的一部分部署，由 Rancher 管理。Rancher 会监控 Ingress controller 的健康状态，出现故障就重建它。除了标准 ingress 功能，Rancher 还允许你通过在 Ingress annotation 里指定 scale 来横向扩展支撑 ingress 服务的 Load Balancer。例如：

```
apiVersion: extensions/v1beta1

kind: Ingress

metadata:

 name: scalelb

 annotations:

 scale: "2"

spec:

  rules:

  - host: foo.bar.com

    http:

      paths:

      - path: /foo

        backend:

          serviceName: nginx-service

          servicePort: 80
```

上面的配置会产生这样的结果：两个 Rancher Load Balancer 实例分别起在不同的主机上，Ingress 会被更新为两个公网 IP 地址：

```
kubectl get ingress

NAME      RULE          BACKEND   ADDRESS

scalelb      -                    104.154.107.202, 104.154.107.203  // hosts ip addresses where Rancher LB instances are deployed

          foo.bar.com

          /foo           nginx-service:80
```

关于 Rancher 面向 Kubernetes 的 Ingress Controller 实现，更多细节在：

- [博客文章](http://rancher.com/rancher-controller-for-the-kubernetes-ingress-feature/)
- [Rancher 关于 Ingress 的文档](http://docs.rancher.com/rancher/latest/en/kubernetes/ingress/)
- [Rancher ingress controller 仓库](https://github.com/rancher/ingress-controller)

### Rancher 与 Kubernetes 1.3

Kubernetes 1.3 的发布让我们非常兴奋，里面包含了一大批新特性。其中我们特别关注两个：有状态应用和集群联邦。

#### Kubernetes 有状态应用

有状态应用（Stateful Apps）是 Kubernetes 新增的一种资源，用来表示有状态应用中的一组 pod。它是 Replication Controller 之外的另一种选择——后者最适合跑无状态应用。这个特性对依赖 quorum 与 leader election 的应用（比如 MongoDB、Zookeeper、etcd）以及去中心化 quorum 的应用（Cassandra）特别有用。有状态应用会创建并维护一组 pod，其中每个 pod 都有稳定的网络身份。为了提供这个网络身份，必须能让 pod 拥有一个与 pod 身份绑定、可解析的 DNS 名，这正是 [Kubernetes 设计文档](https://github.com/smarterclayton/kubernetes/blob/961f1f94c35d4979ac83bbad482090cb6c22781c/docs/proposals/petset.md)里的要求：

```
# service mongo pointing to pods created by PetSet mdb, with identities mdb-1, mdb-2, mdb-3

dig mongodb.namespace.svc.cluster.local +short A

172.130.16.50

dig mdb-1.mongodb.namespace.svc.cluster.local +short A

# IP of pod created for mdb-1

dig mdb-2.mongodb.namespace.svc.cluster.local +short A

# IP of pod created for mdb-2

dig mdb-3.mongodb.namespace.svc.cluster.local +short A

# IP of pod created for mdb-3
```

上面的机制是通过 pod 上的一个 annotation 实现的：这个 annotation 会暴露到 endpoints，最终以 DNS 的形式出现在暴露这些 pod 的 Service 上。目前 Rancher 通过用 Rancher DNS 作为 SkyDNS 的 drop-in 替代来简化 DNS 配置。Rancher DNS 快、稳、可扩展——集群里每台主机上都跑着一个 DNS server。Kubernetes 的 Service 会被编程进 Rancher DNS，解析结果要么是 `10.43.x.x` 地址空间里该 Service 的 cluster IP，要么是 headless service 对应的那组 Pod IP。要让 PetSet 通过 Rancher 跑起来，我们得给 Rancher DNS 配置加上 Pod Identity 支持。这个我们正在做，应该会在 Rancher 即将发布的某个版本里得到支持。

> 💡 **译注**：这条 DNS 链路值得记住，因为它解释了 StatefulSet 的「稳定身份」到底靠什么支撑：pod 带着身份 annotation 创建 → 控制器把身份同步到同名的 Endpoints → kubelet 的 DNS（当时是 SkyDNS，后来是 CoreDNS）把 `endpoints` 的 hostname 记录翻译成 A 记录。三层里任何一层不认识这个身份，`mdb-1.mongodb...` 就解析不出来，PetSet 的启动顺序也就无从谈起。

#### 集群联邦

集群联邦（Cluster Federation）是 Kubernetes 中集群联邦的控制面。它通过把应用分散到多个集群来提升应用可用性（下图由 Kubernetes 提供）：

每个 Kubernetes 集群暴露一个 API endpoint，并作为 Federation 对象的一部分注册到 Cluster Federation。之后用 Cluster Federation API 就可以创建联邦服务。这些对象由多个等价的底层 Kubernetes 资源组成。假设上图里的 3 个集群属于同一个 Federation 对象，那么每个通过 Cluster Federation 创建的 Service 都会在 3 个集群里各自得到一个等价的服务。除此之外，Cluster Federation 的 service 还会得到一个可公网解析的 DNS 名，解析到 Kubernetes service 的公网 IP 地址（DNS 记录被编程到下面这些公共 DNS 提供商之一）：

> 💡 **译注**：这里描述的是「联邦」最初的设计意图——一个逻辑服务在多集群各有实体，DNS 负责把客户端按策略导向其中一个。这个方案在实现上非常重（要求每个集群互相可见、etcd 要跨集群同步），最终在 Kubernetes 1.11 之后被逐步弃用，取而代之的是多集群服务网格与 Cluster API 这类「不共享控制面」的路线。

要在 Rancher 里通过 Kubernetes 支持集群联邦，需要做一些改动。今天每个 Kubernetes 集群在 Rancher 里表示为一个 environment。在每个 Kubernetes environment 里，我们会创建一个完整的 Kubernetes system stack，由若干服务组成：Kubernetes API server、Scheduler、Ingress controller、持久化的 etcd、Controller manager、Kubelet 和 Proxy（最后两个在每台主机上运行）。为了搭起 Cluster Federation，我们会额外创建一个 environment，让 Cluster Federation stack 跑在里面：

然后，每个由 Rancher environment 表示的底层 Kubernetes 集群，都应该注册到某个具体的 Cluster Federation。理论上每个集群可以由 Rancher 的 Cluster Federation environment 通过 Kubernetes 集群上的 federation 名称 label 自动发现。这个设计我们还在最终定稿，但对这个特性我们非常兴奋，也看到它能解决大量使用场景。Cluster Federation 文档参考：

- Kubernetes [集群联邦设计文档](https://github.com/kubernetes/kubernetes/blob/master/docs/design/federation-phase-1.md)
- Kubernetes [关于多可用区集群的博客](https://kubernetes.io/blog/2016/03/building-highly-available-applications-using-kubernetes-new-multi-zone-clusters-aka-ubernetes-lite/)
- Kubernetes [联邦服务设计文档](https://github.com/kubernetes/kubernetes/blob/master/docs/design/federated-services.md)

### Kubernetes 1.4 的计划

当初在 Rancher 里推出 Kubernetes 支持时，我们决定维护自己的 Kubernetes 发行版，以便支持 Rancher 原生网络。我们清楚，维护自己的发行版意味着每次 Kubernetes 有变动我们都要跟着更新，但当时觉得为了支撑正在为用户做的那些用例，这是必要的。在 1.4 的工作里，我们重新审视了网络方案，也重新分析了「自己 fork 一份 Kubernetes」最初的必要性。除了网络集成之外，我们围绕 Kubernetes 做的所有工作其实都是以 Kubernetes 插件的形式开发的：

- Rancher 作为 CloudProvider（用于支持 Load Balancer）。
- Rancher 作为 CredentialProvider（用于支持 Rancher 私有镜像仓库）。
- Rancher Ingress controller 为 Kubernetes ingress 资源兜底。

所以我们决定消除对 Rancher Kubernetes 发行版的需求，尽量把我们所有的改动都推到上游 Kubernetes 仓库。为此我们会重做网络集成，把 Rancher 网络作为 [Kubernetes 的 CNI 插件](/docs/admin/network-plugins/#cni)来支持。设计定稿后我们会尽快分享更多细节，预计在接下来两三个月内。我们也会继续投入 Rancher 与 Kubernetes 集成的核心能力，包括但不限于：

- 通过代表 Kubernetes 集群的 Rancher environment 做访问权限管理
- 凭证管理，以及基于 Web 的便捷 kubectl cli 访问
- Load Balancing 支持
- Rancher 内部 DNS 支持
- 面向 Kubernetes 模板的 Catalog 支持
- 增强 UI，呈现更多 Kubernetes 对象，比如 Deployment、Ingress、Daemonset

所有这些，都是为了让 Kubernetes 体验更强大、更符合用户直觉。Kubernetes 社区的所有进展都让我们兴奋，也很荣幸能参与其中。Kubernetes 1.3 是一个极其重要的版本，很快你就能在 Rancher 里升级到它。

## 总结

- 这篇文章最有价值的一点是它展示了「声明式 API + 控制器」的解耦收益：Ingress 落地到 Rancher 只需写一个控制器，平台本身零改动。
- PetSet 卡住的不是调度或存储，而是 DNS——稳定身份最终要落成一条可解析的 A 记录，链路上任何一环不认识身份，整个特性就用不起来。
- 自维护 fork 的成本会在上游快速迭代时集中爆发；Rancher 最终选择把网络改成 CNI 插件、其余能力上游化，这条路后来成为多数发行版的标准做法。
- 联邦方案在 2016 年看起来是「跨集群可用性」的正解，但它对集群间强耦合的假设过重，几年后被彻底放弃——看到这类设计时要特别留意它隐含的信任与连通性前提。
