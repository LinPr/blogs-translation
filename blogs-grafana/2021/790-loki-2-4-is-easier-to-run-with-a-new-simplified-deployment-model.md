# Loki 2.4 更易运维：一套全新的简化部署模型

> 原文标题：Loki 2.4 is easier to run with a new simplified deployment model
> 原文链接：https://grafana.com/blog/loki-2-4-is-easier-to-run-with-a-new-simplified-deployment-model/
> 发布日期：2021-11-11

---

## 核心要点

- Loki 2.4 接受乱序写入（out of order writes）：不再强制日志行必须按时间戳有序到达，这是长期困扰 Loki 用户的最大限制之一。
- 新增「简单可扩展部署（simple, scalable deployment）」：同一个二进制/镜像加 `-target=read` 或 `-target=write` 启动，就把读写路径拆成两类独立进程，介于单二进制与完整微服务之间。
- 单二进制（monolithic）模式本身也变强了：内置 `query frontend` 后单实例即可并行化查询；多实例通过共享 hash ring 组网，`compactor` 由 ring 自动选主，只跑一个。
- 三档形态按运维复杂度递进：单二进制 → simple scalable（推荐给非 Kubernetes 环境与需要读写独立伸缩的团队）→ 完整微服务（可到每天数百 TB 日志）。
- 乱序写入的难点在于已压缩 block 无法高效插入新行，解压—修改—重压的代价过高，因此团队重新设计了写入路径（详细方案由后续博客给出）。
- 其他更新包括按日志流／按租户的自定义保留策略，以及便于清理不需保留数据的删除 API。

## 导读

Loki 长期有两个「劝退点」：日志必须按时间戳有序写入，以及一旦想要高可用就必须接受微服务配置的复杂度。2.4 同时动了这两处。这篇文章由 Loki 维护者撰写，先讲乱序写入为什么难、他们怎么绕开，再沿着「单二进制 → 简单可扩展 → 微服务」这条路径解释新增的两种 `-target` 启动模式各自适合谁。对正在为日志集群选部署形态的人来说，这是判断「我到底需不需要微服务」的直接依据。

---

Grafana Loki 2.4 来了！

它带来一长串很酷的新功能，但这里有几点我特别想强调。

1. [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 现在可以接受乱序写入
2. 运行 Loki 比以往更容易了

请务必查看完整的[发布说明](https://grafana.com/docs/loki/latest/release-notes/v2-4/?pg=blog&plcmt=in-text)，当然还有[升级指南](https://grafana.com/docs/loki/latest/upgrading/?pg=loki-2-4-is-easier-to-run-with-a-new-simplified-deployment-model&plcmt=in-text#240/?pg=blog)，以获取关于升级 Loki 的所有最新信息。也欢迎参加我们在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 上的专场[《为什么 Loki 比以往任何时候都更易用、更易运维》](https://grafana.com/go/observabilitycon/2021/easy-to-use-loki/?pg=blog&plcmt=in-text)。

## 支持乱序日志

Loki 上严格的顺序约束长期以来困扰着许多用户，请相信我，我们这么做不是为了刁难人。以内存高效的方式快速摄入日志数据本身就是个难题！

今天，Loki 会把传入的日志分组成 block，当 block 达到特定大小时被压缩。然而一旦传入的日志行被压缩，要插入乱序到达的新条目就变得非常困难，尤其当这个条目需要插入一个已经压缩好的 block 时。解压、记录、再重新压缩既慢又昂贵。

在努力平衡性能与顺序灵活性的前提下，我们探索了若干支持乱序的方案。最终我们做出了一个自己非常满意的方案，现在已在 v2.4 版本中提供。后续会有一篇博客详细讲解这个方案的细节；如果你感兴趣，也可以直接看[设计文档](https://grafana.com/docs/loki/latest/design-documents/2021-01-ordering-constraint-removal/?pg=blog&plcmt=in-text)。

简而言之，我们非常激动终于关闭了这个长期存在的问题，通过允许日志无序发送给 Loki，让许多用户的生活更简单！

> 💡 **译注**：为什么「有序写入」曾经是 Loki 的硬约束，而不是一个可以打个补丁的小限制？因为 Loki 的存储模型是「按流（stream）+ 时间窗口切成 chunk/block，压缩后写对象存储」。Chunk 一旦封口就不能再改，所以写入端必须先排序、攒够再落盘；乱序到达的行要么被丢弃，要么触发昂贵的解压重写。放开这个约束意味着写入路径要能同时维护多个可写块、并处理重叠窗口的收敛——这也解释了为什么 Loki 之前宁可让用户改客户端也不改存储层：改动落在写入放大和查询去重这两处，收益全在可用性上。对使用者的实际好处是：不必再为时钟漂移、批量回补、多副本采集器之间的时序差异而丢日志。

## 简单、可扩展的部署

接下来我想聊聊我们为了让 Loki 更易运行所做的工作。我们讲了很久 [Loki 上手有多容易](https://grafana.com/go/webinar/loki-getting-started/?pg=blog&plcmt=in-text)——把它作为单个进程运行，既能摄入日志又能提供查询。

但如果你想以高可用配置运行 Loki 呢？或者你想利用我们在[会议演讲](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text)和[网络研讨会](https://grafana.com/videos/?pg=blog&plcmt=in-text)里经常提到的查询并行化能力呢？你会很快发现自己撞到了单二进制的上限，然后大概只能疲惫地盯着 Loki 微服务配置的 Helm 或 jsonnet。

别误会——我们热爱微服务。我们自己在 Grafana Labs 就是这么跑 Loki 的，它提供了最大的灵活性和可配置性，也有能力扩展到每天数百 TB 日志。但我们也清楚，运行 Loki 是我们的*本职*，而微服务很复杂。对大多数人来说，这种复杂度既没必要，也是采纳的障碍。

这就是为什么我们投入了大量精力做了一个混合模式，我们称之为**简单、可扩展的部署（simple, scalable deployment）**。思路是：保留单二进制运行 Loki 的简单性，同时给出一条通往高可用与可扩展的便捷路径。

### 第 1 步：单二进制

也就是所谓的*单体模式（monolithic mode）*，这是上手 Loki 最简单的方式，我们也对这个运行模式做了几项重要改进。首先，单二进制模式现在会运行 `query frontend`，这个组件负责拆分与分片查询。于是单二进制 Loki 也能并行化查询了！

其次，单二进制 Loki 还可以通过增加实例、用共享 hash ring 把它们连接起来实现扩展。我们还确保 `compactor` 在运行，并且自动只让一个实例运行它！

增加更多实例，可以把写入分片到更多进程上，也能提供更多 CPU 用于查询并行化，于是你可以轻松地为了性能而扩展 Loki 单二进制实例，同时获得运行时的高可用。

*注意：上图中没有显示 compactor，它会利用 ring 选举出单个实例来执行 compaction。*

### 第 2 步：简单、**可扩展**的部署

这个模式是单二进制／单体模式与完整微服务之间的桥梁。它的思路是给用户更大的伸缩灵活性，并提供 Loki 中读写路径分离带来的好处。

对于想在 Kubernetes 之外运行 Loki 的人来说，这应该特别有吸引力。

它的工作方式是：使用同一个二进制／镜像，传入 `-target=read` 和 `-target=write` 配置 flag。

*注意：上图中没有显示 compactor，它会利用 ring 选举出单个 read 实例来执行 compaction。*

这些新 flag 把读／写所需的内部组件拆分到各自独立的进程中，让你能更容易地分别扩展和监控读写路径。这也让你可以增减 *read* 实例来提升或降低 Loki 能做的查询并行度，从而按需扩展读性能，就像微服务模型那样。

![三种部署形态：同一个二进制通过 -target 参数决定装载哪些组件；simple scalable 模式把写路径（distributor + ingester）与读路径（query frontend + querier）拆成两类可独立伸缩的进程，共享同一套对象存储与 hash ring。](/images/posts/grafana/790-loki-2-4-is-easier-to-run-with-a-new-simplified-deployment-model/01-deployment-modes.svg)

### 第 3 步：微服务

对于追求极致灵活性、可观测性和性能的人，Loki 依然可以像以前一样按组件拆成微服务来运行。

不过我认为，很多人会发现这个模式并不必要，而增加的组件数量带来的可能是阻碍而非收益。我们把选择权留给你，也很高兴能为你提供更多运行 Loki 的选项，让方式最贴合你的需求！

## 结语

Loki 团队非常努力，让 v2.4 成为迄今最容易使用的 Loki 版本。我们正在更新 [Grafana Loki 文档](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=in-text)，所以请留意后续更多关于以这些模式运行 Loki 的文章和示例！

*上手 [Grafana Loki](https://grafana.com/oss/loki/?pg=loki-2-4-is-easier-to-run-with-a-new-simplified-deployment-model&plcmt=in-text) 最简单的方式是 Grafana Cloud，有[免费与付费方案](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=blog&plcmt=in-text) 适配所有场景。如果你还没在用 Grafana Cloud，[今天就免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)。*

---

## 总结

- **乱序写入改变的是可用性而不是性能**：它消除了「客户端必须排序」这一前提，代价转移到写入端的多块维护与查询端的去重；对时钟漂移、批量回补、多采集器并存的场景收益最直接。
- **三档部署的关键差别是「部署单元数」而不是「组件能力」**：同一个二进制、同一套组件，`-target` 只决定这次启动装载哪些；所以从单体迁到 simple scalable 不需要换镜像、换配置体系。
- **simple scalable 的真正价值在非 Kubernetes 环境**：读写分离用两个进程就能拿到，不必先引入 Helm / jsonnet 与完整的编排依赖。
- **单二进制模式的两个隐含改进容易被忽略**：内置 `query frontend` 意味着单实例就能并行查询；compactor 通过 ring 自动选主意味着多实例部署不需要额外处理「只跑一个」的问题。
- **边界要清楚**：微服务仍然是唯一能支持每天数百 TB 日志的形态；simple scalable 是通往它的桥，不是替代品。
- 一句话：2.4 把 Loki 的「简单」和「可扩展」从二选一变成了可以沿着一条路径逐步走过去。
