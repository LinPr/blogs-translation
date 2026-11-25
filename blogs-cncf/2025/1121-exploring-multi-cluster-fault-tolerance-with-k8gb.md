# 用 k8gb 探索多集群容错

> 原文标题：Exploring multi-cluster fault tolerance with k8gb
> 原文链接：https://www.cncf.io/blog/2025/02/19/exploring-multi-cluster-fault-tolerance-with-k8gb/
> 发布日期：2025-02-19
> 原文作者：Gerardo Lopez

---

## 核心要点

- k8gb（Kubernetes Global Balancer）用 **DNS 层**做全局负载均衡，不代理业务流量，只动态改写 DNS 应答。
- 上游 DNS 只承担一次性的 **zone delegation**（由 external-dns 配置），之后的子域记录全部由各集群内嵌的 coreDNS 就地维护。
- 每个集群的 k8gb 都读本集群 Ingress、做健康检查，并与其他集群**互相交换健康状态**，据此决定应答里放哪些地址。
- 支持 **active-active** 与 **active-passive** 两种策略；故障时旧地址从 DNS 应答中消失，客户端下一次解析自然切到健康集群。
- 典型用例是全球双集群部署（如 us-cluster + eu-cluster），代价是切换速度受 **DNS TTL 与客户端缓存**约束。

## 导读

多集群最容易被低估的一件事是「入口怎么指」。把同一个应用同时部署到美国和欧洲两个 Kubernetes 集群只是第一步，真正的难题是：当其中一个集群挂了，全球用户的请求如何自己找到另一个？k8gb 的答案是回到最古老也最通用的分发机制——DNS。它让每个集群各跑一套 coreDNS，把健康检查结果在集群间互相同步，再按你选的策略动态生成应答记录。这篇文章从原理讲到一次完整的两集群实操：安装、定义全局流量策略、部署应用、配置 DNS 记录、模拟故障切走。读完你会有清晰的心智模型：k8gb 不是又一个 Ingress Controller，也不是要接管流量的网关，它是「让 DNS 记录跟着健康状态走」的那一层。

---

作为 CNCF Ambassador 和一名自豪的 Kubestronaut，我总是在寻找能提升云原生架构韧性与可扩展性的新工具。生态里让我眼前一亮的一个工具是 **k8gb**——一个面向 Kubernetes 集群的全局负载均衡器。本文会深入 k8gb 的理论基础，并演示它如何落地实现多集群容错。

### k8gb 是什么？

k8gb 是 Kubernetes Global Balancer 的缩写，用来为跨多个 Kubernetes 集群运行的应用提供全局负载均衡。它以容错和高可用为核心原则：

- 基于实时健康检查，确保流量被导向健康的集群。
- 与外部 DNS provider 集成，管理故障切换（failover）场景。
- 支持多种部署策略，包括 active-active 和 active-passive。

借助 k8gb，组织可以放心地把应用跑在地理上分散的集群上，获得最优性能与最小的停机时间。

### 为什么要多集群？

在云原生世界里，多集群部署正变得越来越必要，原因有三：

1. **容错**：把工作负载分散到多个集群，确保某一个集群故障不会导致服务中断。
2. **低延迟**：离用户更近的集群能更快地响应请求，改善用户体验。
3. **合规与治理**：多地域部署让组织能够满足数据主权要求。

然而，管理集群之间的流量并不容易。这正是 k8gb 的能力所在。

### k8gb 如何工作

k8gb 的核心是基于 DNS 的负载均衡。下面是它工作方式的简化概览：

1. **健康检查**：k8gb 持续监控各集群中服务的健康状况。
2. **DNS 更新**：k8gb 通过内嵌的 coreDNS 动态生成 DNS 应答，因此 DNS 记录是在本地更新的，上游 DNS 只为 zone delegation 而配置（使用 external-dns）。

首先，k8gb 会用 external-dns 在你的上游 DNS provider 上配置 zone delegation，让它能够控制某个子域，比如 `cloud.example.com`。

接着，k8gb 会读取你的 Ingress 配置、检查应用的健康状况、与其他集群交换这些信息，并按你选择的策略更新 coreDNS 中的 DNS 记录。

之后，当用户查询 `app.cloud.example.com` 这条记录时，域名会由 k8gb 控制的一个 coreDNS 实例解析，请求被路由到健康的集群。

3. **故障切换管理**：一旦某个集群故障，k8gb 会确保流量无缝重定向到其他健康集群。

这种做法不仅保证了高可用，也简化了复杂多集群环境下的流量管理。

下图是这条解析路径的全貌——注意 k8gb 不在数据面里，它只影响「域名解析成哪个地址」：

{{< figure src="/images/posts/cncf/1121-exploring-multi-cluster-fault-tolerance-with-k8gb/01-dns-flow.svg"
    caption="客户端照常递归查询，上游 DNS 仅把子域委派给 k8gb；真正的 A 记录由各集群的 coreDNS 依据健康状态动态给出。" >}}

> 💡 **译注**：为什么用 DNS 而不是在数据面做全局负载均衡？因为 DNS 是唯一「客户端一定已经实现好」的全局寻址机制——不需要改应用、不需要在每个入口部署代理、也不要求跨集群打通网络。代价也很明确：DNS 记录会被客户端和本地解析器缓存，TTL 决定了故障后「还有多少比例的请求会继续打到坏集群」，因此 k8gb 类方案的切换速度上限由 TTL 而非控制器延迟决定。

### 实战：用 k8gb 做多集群部署

设想一个实际场景：用一个高度可用的 Web 应用，部署到两个 Kubernetes 集群——一个在美国，一个在欧洲。

##### 环境概览

1. **集群**：
   - us-cluster：位于美国区域。
   - eu-cluster：位于欧洲区域。
2. **应用**：一个简单的基于 NGINX 的 Web 应用。
3. **DNS Provider**：外部 DNS provider（例如 AWS Route53 或 Google Cloud DNS）。
4. **k8gb**：在两个集群中均安装，用于管理全局负载均衡。

##### 部署步骤

1. **安装 k8gb**：
   - 把 k8gb 部署到两个集群。
   - 配置 k8gb 与 DNS provider 集成。
2. **定义全局流量策略**：
   - 使用 active-active 策略，把流量导向最近的集群。
   - 配置回退（fallback），在故障时切到另一个集群。
3. **部署应用**：
   - 在两个集群中部署相同的应用。
   - 确保每个应用暴露相同的主机名（例如 `app.example.com`）。
4. **配置 DNS 记录**：
   - 把应用的域名指向 k8gb 管理的 DNS 入口。
5. **模拟故障**：
   - 关掉 us-cluster，观察流量自动重定向到 eu-cluster。

同一个域名、两种应答的差别如下：

{{< figure src="/images/posts/cncf/1121-exploring-multi-cluster-fault-tolerance-with-k8gb/02-failover.svg"
    caption="健康时两个集群地址都在应答里（active-active，就近访问）；故障时该地址从记录中消失，解析结果只剩健康集群。" >}}

### 使用 k8gb 的好处

- **无缝切换**：即使集群宕机，用户也不会感受到服务中断。
- **更好的性能**：流量被导向最近的集群，降低延迟。
- **简化的多集群管理**：k8gb 把全局负载均衡的复杂度抽象掉了。

### 最后的思考

k8gb 是一个有力的工具，让组织能够有信心地拥抱多集群部署。通过自动化流量管理与故障切换流程，k8gb 保证了高可用与容错——这在当今的云原生应用中是必备品质。

如果你想探索多集群策略、或者想提升应用的韧性，k8gb 是一个很好的起点。欢迎在评论区分享你的经验或问题——让我们作为社区一起学习、一起成长！

想看 k8gb 的实际效果，可以看我曾在 **CNCF 的 ChatLoopBackOff Show** 上做的现场演示。那一期里我走了一遍 k8gb 的主要特性，并演示了如何有效地使用它们。演示地址：[ChatLoopBackOff – Episode 42 (K8gb)](https://www.youtube.com/watch?v=tKUNI6E1_7c)。

如果你对软件开发与云原生技术充满热情，欢迎连接我！🌟 我会定期分享技术世界的洞察、技巧与最新趋势。从 Kubernetes 到多集群架构，你能找到旨在启发与教学的内容。

关注我的社交媒体，随时加入讨论。让我们一起探索创新的最前沿！🚀

- [Linkedin](https://www.linkedin.com/in/gerardo-falcon/)
- [Newsletter](https://www.linkedin.com/newsletters/7282242458413895680/)

*（原文在英文正文之后另附同一篇文章的西班牙语版本，内容与上文一致，此处不再重复。）*

---

## 总结

- **定位先弄清**：k8gb 是 DNS 层的全局负载均衡器，不是 Ingress Controller、不是网关、不碰数据面。它只回答「这个域名现在该解析到哪些集群」。
- **两级 DNS 分工是设计关键**：上游 provider 只负责一次 zone delegation，所有易变的记录都留在集群内的 coreDNS，避免把高频健康状态写到外部 provider 上。
- **状态靠集群间互相同步**：每个集群都自己判断健康、彼此交换结果，因此不存在「必须有一个全局控制面活着」的单点。
- **适用场景与边界**：适合跨地域双活/主备的入口容灾，不适合需要秒级、无损切换的强一致场景——DNS 缓存决定了切换存在一个 TTL 量级的窗口。
- 一句话概括：k8gb 用最朴素的 DNS 换来了跨集群入口容灾，复杂度从「改流量路径」转到「管解析结果」。
