# 宣布 Linkerd 2.18：经验伤疤、踩坑教训，以及初步的 Windows 支持

> 原文标题：Announcing Linkerd 2.18: Battlescars, lessons learned, and preliminary Windows support
> 原文链接：https://www.cncf.io/blog/2025/05/09/announcing-linkerd-2-18-battlescars-lessons-learned-and-preliminary-windows-support/
> 发布日期：2025-05-09

---

## 核心要点

- Linkerd 2.18 的主题是「battlescars」——三处改动全部来自在生产极限规模下跑 Linkerd 的真实教训：协议声明、GitOps 兼容的多集群、Gateway API 解耦。
- 新增按需的协议声明：读取 Kubernetes Service 的 `appProtocol` 字段，跳过代理的协议嗅探。此前集群高负载时应用来不及发数据，连接会被降级成裸 TCP，HTTP 特性突然消失。
- 多集群能力全面声明式化，所有 `Link` 资源可用 YAML 创建，从而兼容 GitOps；Linkerd 用户中已有跑数百到数千个集群的案例。
- 2.18 是**最后一个默认安装 Gateway API 类型**的版本，此后由用户自行管理；本版已支持 Gateway API 1.2.1。
- 首次提供 Windows 平台的实验性 proxy 构建，是通往完整 Windows 支持的第一步。
- 企业版 BEL 2.18.0 将随后发布，非生产环境免费，员工数少于 50 人的公司可免费用于生产。

## 导读

Linkerd 的卖点一直是「装上就不出事」，而这条承诺在 2.18 里第一次被反过来用：三个改动都不是加功能，而是修掉「协议嗅探在高负载下失效」「多集群资源没法进 GitOps」「捆绑的 Gateway API 类型和其他项目打架」这三处运维痛点。文章按改动逐条交代了动机与做法，末尾给出 Windows 实验构建和 BEL 的获取方式。读完你能判断自己该不该显式声明 `appProtocol`，以及升级 2.18 时 Gateway API 的所有权要怎么交接。

---

我们很高兴地宣布 Linkerd 2.18 发布。本版本的主题是*经验伤疤（battlescars）*：我们针对真实世界里那些来之不易的教训，增加功能、更新行为，以减少运维上的痛苦——这些教训来自我们的客户，他们把 Linkerd（以及 Kubernetes 本身！）推到了极限。本版本还引入了面向 Windows 环境的实验性 proxy 构建，这是 Linkerd 一个令人兴奋的新领域。

基础设施软件如果不可靠，就毫无意义。Linkerd 至今已持续改进和演进了 9 年多，我们的目标是构建一个用户能信赖 100 年的服务网格。Linkerd 2.18 是[去年十月宣布 Buoyant 实现盈利、Linkerd 获得可持续性](https://buoyant.io/blog/linkerd-forever)以来的第二个大版本，它延续了我们对*运维简洁性*的专注——用人类可以管理的方式，交付那套众所周知极为复杂的服务网格功能。

# Battlescars（经验伤疤）

本版本包含三项重要变更，都来自我们帮助客户在规模边界上运行 Linkerd 的经验：协议声明、GitOps 兼容的多集群，以及对 Gateway API 支持的改动。

**协议声明**。自 Linkerd 诞生之初，我们就遵循一条本质上是希波克拉底誓言的原则：如果你把一个正常工作的 Kubernetes 应用接入 Linkerd，这个应用应该继续正常工作！这句话听起来理所当然，做起来却极其困难，但它是 Linkerd「简单」口碑的关键。这里的一项基础能力是*协议探测*：Linkerd 不需要用户配置应用使用的协议，而是通过观察流过代理的数据自动判断。这让你可以「丢进去」Linkerd 而无需配置，应用继续照常工作。

在大多数情况下，协议探测就是能用。但在极端场景下，它会让事情变复杂。一个特别典型的麻烦是：如果集群负载极高，应用可能来不及发出数据，协议探测就无从发生！Linkerd 会退化成把连接当作原始 TCP 数据处理，那条连接上的 HTTP 专属功能会突然消失。

为了避免这种不可预测的行为，Linkerd 2.18 现在可以选择性地从 Kubernetes Service 对象的 *appProto* 字段读取端口协议。一旦指定了该字段，Linkerd 就不再执行协议探测，而是直接使用配置的协议。底层有一些有意思的实现细节（为了提升效率，Linkerd 会在客户端与服务端代理之间透明地把 HTTP/1.1 连接升级为 HTTP/2，我们正是利用这一点在代理之间传递协议信息），但最终结果是：为一个 Service 免除协议探测，只需配置 `appProtocol` 字段这么简单：

```
apiVersion: v1
kind: Service
metadata:
  name: myService
spec:
  ports:
  - name: myPort
    port: 8090
    protocol: tcp
    appProtocol: http
    targetPort: 8090
```

我们还新增了一批指标来刻画 Linkerd 的协议探测行为，让未来诊断这类问题更容易。

> 💡 **译注**：为什么「探测失败降级成 TCP」比「探测不到就报错」更危险？因为降级是静默的——连接照样能通，只是 mTLS 之上的 HTTP 语义（重试、超时、按路由的指标、按路径的流量切分）全部消失。你在 Grafana 上看到的是「请求成功」，实际上重试策略已经失效。给 Service 显式写上 `appProtocol` 本质上是把运行时的猜测变成声明式配置，代价是端口协议不能再随意更换；这也是为什么 Linkerd 把它做成可选而非强制。

**GitOps 兼容的多集群连接**。Linkerd 的多集群能力让应用可以跨 Kubernetes 集群通信，方式安全、可跨越公网、且对应用完全透明。Linkerd 在 2020 年的 2.8 版本首次引入多集群连接，让采用者可以启用完整的多集群选项，包括多云与混合云部署。

在那个时间点，Kubernetes 生态里的多集群实践很大程度上是临时性的，只有少量「宠物型」集群。今天情况已大不相同。Linkerd 的采用者有时会在数百甚至数千个集群上运行 Linkerd，并且通常通过 GitOps 管理基础设施。

在 Linkerd 2.14 中，我们迈出了支持新多集群模式的第一步，为扁平网络平台引入了[Pod 到 Pod 多集群](https://linkerd.io/2/tasks/pod-to-pod-multicluster/)。在 2.17 中，我们引入了联邦服务（federated services），这是一种跨多个集群的服务新模型。在 2.18 中，我们进一步改进多集群：允许以声明式方式创建所有 `Link` 资源，使其完全兼容 GitOps。

**Gateway API 解耦**。自 2022 年 Linkerd 2.12 发布以来，Linkerd 一直走在把 [Gateway API](https://gateway-api.sigs.k8s.io/) 作为核心配置机制的前列。随着 2.14 发布，Linkerd 成为首个通过 Gateway API *mesh* profile 一致性认证的服务网格。

我们最初的做法是「开箱即用」：由于大多数采用者还没有 Gateway API 类型，Linkerd 默认会捆绑安装它们。随着 Gateway API 自身成熟、采用范围扩散到更多项目，这种做法开始产生摩擦——*其他*项目也开始安装或要求特定版本的 Gateway API 类型。

Linkerd 2.18 将是最后一个默认安装 Gateway API 类型的版本。本版本中我们提升了所安装类型的版本，新增对最新可用的 Gateway API 1.2.1 的支持，并改进了文档，给出用户应如何在 Linkerd 与其他项目之间[管理 Gateway API](https://linkerd.io/2-edge/features/gateway-api/#managing-the-gateway-api) 的建议。

下图示意 2.18 中三处改动各自作用的层级：

{{< figure src="/images/posts/cncf/1209-announcing-linkerd-2-18-battlescars-lessons-learned-and-preliminary-windows-support/01-three-changes.svg"
    caption="三处改动分别落在数据面协议判定、跨集群控制面资源、以及集群内 CRD 所有权三个层面，共同点是「把运行时的隐式行为换成显式声明」。" >}}

## 实验性 Windows 构建

2.18 版本附带一个面向 Windows 机器的实验性 proxy 构建。这是我们通往完整 Windows 支持道路上的关键第一步。如果你有兴趣在 Windows 环境中运行 Linkerd，欢迎联系我们！

## 其他有趣的东西

2.18 还修复了一堆较小的问题。联邦服务现在会随着底层服务集合的变化动态传播元数据。多集群的 Service 标签与注解现在可以过滤，以避免共享集群特有的元数据（例如来自 ArgoCD 这类工具的元数据）。同时，proxy 的 CPU 占用现在可以按机器可用核数来配置，简化了某些类型的资源配置。

## 如何获取 Linkerd 2.18

在接下来的几天里，我们将发布 Buoyant Enterprise for Linkerd 的官方稳定版包 BEL 2.18.0，以及完整的变更日志和面向现有 Linkerd 用户的升级指引。BEL 是 Linkerd 的企业发行版，任何人在非生产环境中都可以免费下载使用，员工数少于 50 人的公司可免费用于生产。BEL 也是我们自己运行的 Linkerd 发行版。你可以[在五分钟内上手 BEL](https://docs.buoyant.io/)！

---

## 总结

- **三处改动的共同逻辑**：把「代理运行时猜测」换成「集群里可声明的字段」，无论是 `appProtocol`、声明式 `Link` 资源，还是 Gateway API 类型的显式管理。
- **`appProtocol` 是对症药，不是默认配置**：只有当高负载下确实出现 HTTP 特性丢失时才需要；写了它，端口协议就固定下来，协议变更必须先改 Service。
- **多集群规模假设已经变了**：2.8 时代的「少量宠物集群」假设失效，数百到数千集群 + GitOps 才是 2.18 的设计目标，因此 `Link` 资源必须能进版本库。
- **升级前先处理 Gateway API 所有权**：2.18 是最后一个默认安装类型的版本，若集群里已有其他项目安装 Gateway API，需先规划版本归属，否则会出现 CRD 版本冲突。
- **Windows 还是实验性**：proxy 构建可用但不承诺生产就绪，有意向者应主动联系维护者以影响后续路线。
