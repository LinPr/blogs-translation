# 深入 NetBox Operator

> 原文标题：A deep dive into NetBox operator
> 原文链接：https://www.cncf.io/blog/2024/09/16/a-deep-dive-into-netbox-operator/
> 发布日期：2024-09-16
> 原文作者：Lea Brühwiler、Ashan Senevirathne、Joel Studler、Alexander North、Henry Chun-Hung Tseng、Fabian Schulz

---

## 核心要点

- NetBox Operator 把 NetBox 的 IPAM（IP 地址与前缀管理）搬进 Kubernetes API，用户可以直接用 CR 申请 IP 地址和前缀，不必登 NetBox 界面。
- 核心是 Kubernetes 的 claim 模型：用户写 Claim CR 表达意图，operator 查询 NetBox 找到最合适的前缀，再生成代表实际资源的 CR。
- 并发安全靠 [leaselocker](https://github.com/swisscom/leaselocker) 库（灵感来自 client-go）做分布式锁：申请期间锁住父前缀，避免同一个资源被分配给多个 claim。
- `.spec.preserveInNetbox: true` 让 CR 删除后 IP / 前缀仍保留在 NetBox 里，重建 CR 会拿回同一个 IP——这是「粘性 IP」的实现方式。
- 适用面不限于数据中心网络，5G 核心网这类 Kubernetes 驱动的基础设施同样可以用；代码已开源在 netbox-community 组织下。

## 导读

Swisscom 把网络资源管理做成了 GitOps：NetBox 是唯一事实源，Kubernetes 是操作入口，两者之间由一个 operator 负责对账。这篇文章解释了它最关键的设计选择——为什么用 claim 而不是直接创建资源、为什么需要一个分布式锁、以及为什么「删了 CR 但保留 NetBox 记录」这个看似反直觉的开关对生产系统很重要。它更像一篇设计说明而不是使用手册：没有大段 YAML，讲的是意图（desired）与实际（actual）如何被调和，以及这套模式能推到多远。读完你会理解「把外部系统声明式地接进 Kubernetes」时，claim 与 lock 这两个原语各自解决了什么问题。

---

#### *两周前，我们[宣布了 NetBox Operator for Kubernetes 的可用性](https://www.swisscom.ch/de/about/karriere/getit/tech-hub/software-engineering-netbox-operator-now-open-sourced-getit.html)——这是一个开源工具，旨在把 [NetBox](https://netboxlabs.com/) 的资源管理直接集成进你的 [Kubernetes](https://kubernetes.io/) 环境。今天，我们来深入看看 NetBox Operator 的能力以及它是如何工作的。*

我们采纳了 GitOps 模式，并借助 Kubernetes 彻底改变了网络服务与基础设施的管理方式，同时提升了运维效率与可靠性。NetBox Operator 利用了 Kubernetes API 的能力，让用户可以在 Kubernetes 环境里直接管理 IP 地址、前缀这类关键资源。这种集成通过 reconcile（对账）机制保证了网络维护的自动化，从而显著改善了运维的简洁性与健壮性。

下图示意一次前缀申请的完整链路：

{{< figure src="/images/posts/cncf/931-a-deep-dive-into-netbox-operator/01-claim-flow.svg"
    caption="claim 模型：用户只声明意图，operator 查询 NetBox 选出合适的父前缀区间，再生成 Prefix CR 代表真正被占用的资源；父前缀在申请期间被 leaselocker 锁定。" >}}

NetBox Operator 使用 Kubernetes 的「claim」模型来区分期望状态与实际状态。用户可以通过一个 claim 方便地表达高层意图，比如在某个父前缀里预留一个特定前缀。operator 随后查询 NetBox，找出最符合你要求的前缀。接着，Kubernetes 集群里会创建一个 Prefix CR（自定义资源），它代表由该 prefix claim CR 实际申请到的资源。同样地，IP 地址也可以通过相同机制从父前缀里申请。operator 使用 [leaselocker 库](https://github.com/swisscom/leaselocker)（灵感来自 [client-go](https://github.com/kubernetes/client-go)）提供分布式锁，避免「同一个资源被分配给不同 claim」的竞态条件。借助 leaselocker 库，父前缀会在资源预留完成之前一直处于锁定状态。

> 💡 **译注**：为什么非要绕一层 claim，而不让用户直接写一个 Prefix CR？因为「我要一个 /28」和「NetBox 里现在哪个 /28 还空着」是两类信息——前者是用户知道的意图，后者只有 NetBox 知道。把两者拆成 Claim 与「实际资源」两个对象后，reconcile 就可以反复重试、可以在冲突时重新选地址，而用户的意图对象始终保持不变。分布式锁则是这层抽象的必要代价：选地址和写地址之间存在时间窗，不加锁就会两个 claim 抢到同一个前缀。

此外，对于需要粘性 IP 地址的应用，NetBox Operator 提供了一个很方便的能力：即使对应的自定义资源（CR）已从 Kubernetes 集群中删除，也可以让该 IP 地址继续保留在 NetBox 里——只要把你的 Claim CR 的 `.spec.preserveInNetbox` 标志设为 true。如果之后重新创建这个 CR，它会被分配与之前相同的 IP。通过无缝地保证 IP 地址一致性，这个特性显著提升了应用的可靠性，使重新部署时无需操心 IP 地址，同时保持 IP 的粘性。同样的机制也可用于让前缀保持粘性。

最终，NetBox Operator 可以应用到各类由 Kubernetes 驱动的基础设施上，包括 5G 核心网基础设施。该 operator 提供了简化的资源管理、更高的运维效率和更好的可靠性。通过把网络服务与资源管理中的关键环节自动化，它让工程师能够专注于更高层次的任务，从而在基础设施中带来更强的可扩展性、灵活性与敏捷性。

# 自己动手试试！

从 <https://github.com/netbox-community/netbox-operator> 克隆 NetBox Operator 代码，按 README.md 里的说明，在本地 kind 集群上运行 NetBox Operator 与 NetBox，并用示例来测试它。也欢迎你提供反馈和贡献代码。

# 一起推动行业转型

NetBox Operator 只是我们更宏大的 GitOps 战略中的一个组件，该战略借助 Kubernetes Resource Model 来驱动运维卓越。在 Kubernetes 内部消费 IPAM，使我们能够用同样存在于集群上的值来「灌注」（或生成）配置。如果你想看这方面的例子以及我们的做法，请查看 <https://github.com/swisscom/containerdays-2024-krm> 里的示例。

如果想了解我们这段旅程的全貌，欢迎观看我们的 [KubeCon 演讲](https://www.youtube.com/watch?v=crmTnB6Zwt8)，其中概述了我们 GitOps 的演进过程。

Swisscom 积极邀请技术社区协作，共同增强和扩展 NetBox Operator。欢迎在即将于 9 月 17 日举行的 [Open Source Summit](https://sched.co/1ej4I) 上与我们见面，我们将在那里就 Kubernetes 驱动的网络基础设施做分享并与同行交流。

一起，我们可以推动云原生转型的边界！

---

## 总结

- **claim 与资源分离**是这套设计的骨架：Claim CR 承载用户意图，Prefix / IP CR 承载实际结果，reconcile 负责在两者之间反复对齐，冲突时可以重新选地址而不动用户的声明。
- **分布式锁不是可选项**：选地址与写地址之间存在时间窗，leaselocker 在申请期间锁住父前缀，才让「多个 claim 并发申请」不会撞车。
- **`preserveInNetbox` 解决的是重新部署的连续性问题**：CR 删了、NetBox 记录留着，重建时 IP 不变，对有状态服务或需要对外白名单的场景价值很大；反过来说，如果确实要回收地址，就得显式处理这个开关。
- **它属于 GitOps 拼图的一块**：IPAM 只是「集群内的值生成配置」的一个例子，同一套 Kubernetes Resource Model 可以继续往外扩到更多网络资源。
- **适用边界**：需要 NetBox 作为事实源、且 Kubernetes 能访问到它；如果网络团队并不以 NetBox 为中心，这套抽象的前提就不成立。
