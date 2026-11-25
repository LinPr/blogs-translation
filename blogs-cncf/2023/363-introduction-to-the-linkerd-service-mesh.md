# Linkerd 服务网格入门

> 原文标题：Introduction to the Linkerd Service Mesh
> 原文链接：https://www.cncf.io/blog/2023/04/06/introduction-to-the-linkerd-service-mesh/
> 发布日期：2023-04-06
> 原文作者：Michael Levan

---

## 核心要点

- Kubernetes 本身只负责把 Pod 调度到有资源的节点上，**不提供**网络安全、流量可见性等能力——服务网格是补这一层的第三方组件。
- 服务网格的价值可以拆成三块：**安全**（用 mTLS 加密默认明文的 east-west 流量）、**可靠性**（负载均衡把流量送到健康实例）、**可观测性**（成功率、延迟、流量体量）。
- Linkerd 的定位与其他网格不同：它把「降低运维复杂度」当作首要目标，因此可以做到**零配置**，从 Day One 就用起来，而不必等到 Day Two。
- 落地路径是四步：装示例应用（Sock Shop）→ 装 Linkerd CLI → 用 Helm 装 CRD 与控制平面 → `linkerd inject` 注入 sidecar 并重启。
- 生产中优先用 Helm 而不是 CLI 安装，因为版本化与升级更容易；控制平面有**高可用**与**单节点**两套 values。

## 导读

这篇文章回答一个很具体的问题：我在 Kubernetes 里跑着一堆 Pod，怎么知道流量到底加没加密、应用到底可不可靠？作者先解释服务网格为什么存在（K8s 只管调度，安全与可见性得自己补），再把网格的价值归纳成安全、可靠性、可观测性三点，然后落地到 Linkerd——一个以「零配置、低复杂度」为卖点的网格。后半部分是完整的动手流程，从 Sock Shop 示例应用一路装到 Viz 面板。跟着做完，你会得到一套带 mTLS 的本地演示环境。

---

当你部署一个 Pod 时，你知道应用是否在按预期运行吗？它的流量加密了吗？应用性能符合预期吗？是不是一直在超时？一直在重试？这些问题，是你在生产环境运行任何应用（容器化与否）时都必须问自己的。

在这篇博客里，你会学到如何用一个正在成为网络安全与可观测性事实上标准的框架/平台来回答这些问题：服务网格（[service mesh](https://buoyant.io/service-mesh-manifesto)）。

## **为什么需要服务网格？**

从高层看，服务网格让你能在网络层面理解容器化应用到底在做什么。

我们稍微展开一点。

Kubernetes 只承担一件主要任务：调度容器。是的，它有自愈、自动扩缩容以及其他若干特性，但核心是——Kubernetes 调度 Pod（由一个或多个容器组成），把它们放到具备足够资源运行它们的节点上。

开箱的 Kubernetes 并不是为了给你安全、网络可见性或任何其他能力而设计的。它给你的平台本质上是在说「自己选一条冒险路线」。由于 Kubernetes 是开源的，加上它在工程领域的曝光度，许多厂商开始构建各种插件、框架和第三方工具：你不仅可以用它们来决定 Kubernetes 长什么样，还可以用它们把平台定制成生产就绪的形态。

服务网格就是这类用于网络可见性与管理的第三方「工具」（或者叫服务，取决于你怎么分类）之一。

理解服务网格做了什么，可以从三个主要角度看：

        1. 安全
        2. 可靠性
        3. 可观测性

### 服务网格的安全能力

安全对任何环境都至关重要，在 Pod 网络这块尤其是个大问题。默认情况下，所有 Pod 与 Service 之间的数据包都是完全不加密的（通常称为东西向流量，east-west traffic）。服务网格用 [mTLS](https://buoyant.io/mtls-guide/) 解决这个问题。它是怎么做到的？

服务网格会向每个运行容器化应用的 Pod 注入一个容器。这样，Pod 网络内的所有流量都被加密。这个实现很棒，因为通常你会看到非常扁平的网络：出入网络（egress 与 ingress）的流量有防火墙，但一旦进入网络内部，任何 Pod 通常都能直接与任何其他 Pod 通信。有了服务网格，你在 Pod 网络内部受到保护，而防火墙保护网络外部的流量。这是每一层都赢的安全方案！

安全——尤其是 mTLS/加密这一块——正是工程师最初选择服务网格的一大原因。服务网格还有很多其他好处，但数据包/网络加密往往是最先驱动采用的那一项。

{{< figure src="/images/posts/cncf/363-introduction-to-the-linkerd-service-mesh/01-mtls-compare.svg"
    caption="有没有 sidecar 的区别：注入之前东西向流量是明文、网络内部任意 Pod 可直连；注入之后每个 Pod 多一个 linkerd-proxy，流量在网格内被自动加密。" >}}

### 服务网格的可靠性能力

第二个好处是了解你的容器化应用是否可靠。谈到可靠性，你通常既要考虑业务层面的成本/收益分析，**也**要考虑额外的可靠性措施对应用性能的影响。一个 Pod 部署起来后，里面跑的应用未必按预期工作。比如，可能会不断重试直到超时。这当然是个工程问题，但它同时也是业务问题：应用不按预期运行，用户就访问不了，工程师就得放下手头的事去排查，整个业务都受损。服务网格的负载均衡器帮助把流量路由到健康的实例（Service），避开不健康的实例，最终提升应用的可靠性。

### 服务网格的可观测性能力

你需要易于查看的指标，来确认容器化应用是否按预期运行。理解运行中应用的成功率、用户请求的延迟以及整体流量体量，是判断应用当前表现如何、以及之后会如何的关键。简而言之：如果它表现不好，你能明白为什么。

如我们所见，服务网格提供了强大的能力。下一节我们讨论为什么 Linkerd 尤其是个好选择。

## **为什么偏偏选 Linkerd？**

上一节我们聊了为什么你可能需要服务网格。如果你去问工程师，他们通常会建议在 Day Two 运维的末期再引入服务网格，而且你得有个足够有说服力的理由。这是因为服务网格有「复杂」的名声——尤其是在刚接触 Kubernetes 和服务网格概念的工程师眼里——这名声让很多人尽可能久地回避它。

而 Linkerd 的首要目标就是把这层运维复杂度降到最低，让从 Day One 运维一开始就用上服务网格变得可行。我们来看看它是怎么做到的。

## **部署 Linkerd 服务网格**

这一节我们会：

        1. 部署一个应用
        2. 部署 Linkerd
        3. 用 Linkerd 的可视化工具查看这个应用

要跟着做，请准备一个 Kubernetes 集群，例如 Minikube、Kind，或者一个生产就绪的集群。

### **安装应用**

先安装应用。我们不想做一个「装个 Nginx Pod」这样的简单演示，所以用一个流行的微服务演示应用：[Sock Shop](https://microservices-demo.github.io/)。它在许多演示中被使用，非常适合展示 Linkerd 这样的服务网格是如何工作的。

首先，从 GitHub 克隆仓库。

```
 git clone https://github.com/microservices-demo/microservices-demo
```

接着，切换到 microservices-demo 目录。

```
 cd microservices-demo
```

再切换到 Kubernetes 目录。

```
 cd deploy/kubernetes
```

创建一个 Kubernetes Namespace 用于部署 Sock Shop 应用。

```
 kubectl create namespace sock-shop
```

部署应用。

```
 kubectl apply -f complete-demo.yaml
```

你应该会在终端看到创建出来的资源列表。

等几分钟，运行下面的命令确认所有 Sock Shop 的 Kubernetes 资源都已成功创建。

```
 kubectl get all -n sock-shop
```

### **CLI 安装**

接下来安装 Linkerd CLI。它能让你做这些事：检查 Kubernetes 集群是否已为 Linkerd 做好准备、部署 dashboard（后面会看到）。

运行下面的命令安装 Linkerd CLI。

```
 curl --proto '=https' --tlsv1.2 -sSfL https://run.linkerd.io/install | sh
```

安装完成后，运行下面的命令确认已装好。

```
 linkerd version
```

### **安装 Linkerd**

首先你需要安装 Linkerd，有两种方式：

- CLI
- Helm

我们演示用 Helm，因为用 Helm 更容易对 Linkerd 部署做版本管理和升级，某种程度上更适合生产使用。

先确认 Kubernetes 集群已具备运行 Linkerd 的条件。

```
 linkerd check --pre
```

接着添加 Linkerd 的 Helm chart 仓库。

```
 helm repo add linkerd https://helm.linkerd.io/stable
```

安装 Linkerd 的 Custom Resource Definition（CRD）。

```
 helm install linkerd-crds linkerd/linkerd-crds \
-n linkerd --create-namespace
```

用 Helm 安装 Linkerd 控制平面有两种选择：

        1. 高可用
        2. 单节点

高可用安装请运行下面这个 Helm chart。

```
 helm install linkerd-control-plane \
--set-file identityTrustAnchorsPEM=ca.crt \ 
--set-file identity.issuer.tls.crtPEM=issuer.crt \ 
--set-file identity.issuer.tls.keyPEM=issuer.key \ 
-f linkerd-control-plane/values-ha.yaml \ 
linkerd/linkerd-control-plane
```

如果你不想用高可用安装（例如只是演示环境），可以用下面这个 Helm chart：

```
 helm install linkerd-control-plane \
  -n linkerd \
  --set-file identityTrustAnchorsPEM=ca.crt \
  --set-file identity.issuer.tls.crtPEM=issuer.crt \
  --set-file identity.issuer.tls.keyPEM=issuer.key \
  linkerd/linkerd-control-plane
```

要确认 Linkerd 已安装，运行下面的命令查看 Kubernetes 资源。

```
 kubectl get all -n linkerd
```

你应该会看到 Linkerd 的控制平面与数据平面组件都处于运行状态。

部署完成后，你需要一种方式把 Linkerd 的 sidecar 装进 Sock Shop 这个 Namespace。这种情况下最简单的方式，是用 `inject` 命令把 sidecar 注入到每一个容器化部署中。

```
 kubectl get deploy -o yaml -n sock-shop | linkerd inject - | kubectl apply -f -
```

之后你需要重启 Sock Shop 的 Pod：

```
 kubectl rollout restart -n sock-shop deployments
```

{{< figure src="/images/posts/cncf/363-introduction-to-the-linkerd-service-mesh/02-sidecar-path.svg"
    caption="一次东西向调用实际走过的路径：业务容器只和本地 sidecar 打交道，真正的跨 Pod 传输由两侧 linkerd-proxy 建立 mTLS 隧道完成。" >}}

### **用 Linkerd 查看应用**

最后一步是在 Linkerd UI 中查看你在「安装应用」一节里部署的微服务。先安装 Viz。

接着在本地运行 Viz。

```
 linkerd viz dashboard &
```

Viz dashboard 会自动打开。把 Namespace 切换到 Sock Shop 的 Namespace，你会看到运行在 Sock Shop 里的容器化应用已经由 Linkerd 保护起来了。

如果你跟着做了一遍，希望你体会到了安装 Linkerd 有多容易。即使你是 Kubernetes 新手，也没有理由错过服务网格提供的安全、可靠性与可观测性能力。Linkerd 的零配置思路让采用服务网格变得非常容易。另外别忘了加入 [Linkerd Slack](https://slack.linkerd.io/)，社区成员与维护者会很乐意回答你的问题。

> 💡 **译注**：文中反复强调的「零配置」不是营销话术，而是指 Linkerd 的默认路径：sidecar 由准入控制器自动注入、证书由控制平面的 identity 组件自动签发轮转、mTLS 默认开启，你不需要写任何 `PeerAuthentication` 之类的策略对象。这也是它和 Istio 在体感上的主要差别——Istio 的能力更全，但要开启同样的默认安全语义需要显式配置。

---

## 总结

- **先想清楚补的是哪一层**：Kubernetes 只做调度，安全、可见性、流量治理都需要额外组件；服务网格补的正是 Pod 之间那层东西向流量。
- **三块价值按采用顺序排列**：多数团队是被 mTLS 吸引进来的，之后才用上负载均衡带来的可靠性和指标带来的可观测性。
- **Linkerd 的取舍是「少配置」**：它以复杂度最低为目标，所以能在 Day One 就上线，而不必按传统建议拖到 Day Two 末期。
- **安装顺序不能乱**：先 `linkerd check --pre` 验环境，再装 CRD，再装控制平面，最后 `linkerd inject` 注入并重启 Pod——漏掉重启这一步，sidecar 不会生效。
- **生产用 Helm 装**：CLI 装法适合演示，Helm 才能做版本化与灰度升级；生产环境要带 `values-ha.yaml`，否则控制平面本身是单点。
