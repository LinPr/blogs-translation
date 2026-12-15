# ClickHouse Cloud 中的水平扩展

> 原文标题：Horizontal Scaling in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/horizontal-scaling-in-clickHouse-cloud
> 发布日期：2024-06-18
> 原文作者：Aashish Kohli

---

## 核心要点

- ClickHouse Cloud 在 **Private Preview** 中引入**水平扩展**：用户可自行控制服务内的副本数量，以匹配负载需求；面向 Cloud 上的 **Production 实例**。
- 预览阶段只能通过 **ClickHouse Cloud API**（PATCH scaling 设置）操作，控制台入口"很快推出"，需要开通可联系 support@clickhouse.com。
- API 的 `minTotalMemoryGb` / `maxTotalMemoryGb` 默认按 **3 副本**推导：24 与 96 对应每节点 **8 GiB** 与 **32 GiB**；从 3 副本扩到 6 副本只需改 `numReplicas`，总量随之变为 96 GiB。
- 控制台里显示的副本数是**期望值**而非当前实际值——这是一个容易误判的细节。
- 水平扩展提供更好的容错（负载摊到更多副本）、扩容更快（加小机器而不是给现有副本换规格），并且通常比纵向扩展的干扰更小。
- 路线图是**水平自动扩展**：用户设定副本数上下界，ClickHouse 按实际利用率自动伸缩，最终目标是水平与纵向自动扩展混用以达到最优性价比。

## 导读

这是 ClickHouse Cloud 水平扩展功能的发布说明。它回答的问题是：当单个副本的规格已经到顶、或者请求速率在短时间内陡增时，该怎么办。文章的答案是给服务增加副本数——先讲清水平与纵向扩展各自适配什么负载，再用一个 3 副本 48 GiB 扩到 6 副本 96 GiB 的例子走完 API 操作流程。对正在规划 Cloud 服务容量边界、或者想知道"为什么扩容后 CPU 还是没跑满"的团队，这篇给出了具体的 API 字段语义与一个容易踩的坑。

---

### 引言

从一开始，我们对 ClickHouse Cloud 的使命就是让用户能够规模化地开发分析应用，而不必操心基础设施规划、容量规格和复杂扩缩容操作带来的运维开销。正因为如此，这个服务从诞生起就支持纵向自动扩展，用户永远不必过度预置或盯着用量。基于内存和 CPU 使用率，服务会在用户指定的范围内伸缩以适配负载。

现在，我们很高兴把**水平扩展**以 Private Preview 的形式带到 ClickHouse Cloud。这个功能面向 ClickHouse Cloud 中的 Production 实例。水平扩展让客户能够控制服务里的副本数量，以匹配自身的负载需求。

作为 Private Preview 的一部分，该功能通过 ClickHouse Cloud API 提供。我们很快也会在 Cloud 控制台里开放水平扩展。要为你的服务启用水平扩展，请联系 ClickHouse 支持团队 support@clickhouse.com。

### 为什么需要水平扩展

在深入 ClickHouse Cloud 水平扩展的细节之前，我们先看看水平扩展与纵向扩展有何不同。

纵向扩展通常是指增加单台机器（或集群中一组机器）可用的资源——更多内存或 CPU。更大的机器能承受更大的负载，尤其是那些希望把所有资源都装进单机内存的场景，比如支撑跨表的大规模 join。但纵向扩展存在物理上限——机器的规格总有天花板。

而水平扩展是指增加更多机器。通常这些机器规格相同，从而把一个由同构机器（或副本）组成的集群横向铺开。负载随后被分散到大量较小的机器上（相对于纵向扩展的少数几台大机器）。

水平扩展提供更好的容错能力，因为负载被摊到更多副本上。通过增加较小的机器来横向扩容，通常比通过增大现有副本来纵向扩容更快。而且从水平扩展的实现机制看，它可以比纵向扩展干扰更小，因为这里是在*新增*副本，而不是对现有副本改规格或替换。

水平扩展与纵向扩展服务于不同类型的负载。需要单机提供大量资源的负载受益于纵向扩展。而对高并发的负载，水平扩展可以是很好的替代方案。例如，你可能需要把大量数据摄入 ClickHouse——增加副本能让摄入快得多。在请求速率持续上升、而你需要在不影响现有容量的前提下快速给集群加容量的场景里，水平扩展也比纵向扩展好用得多。

### 水平扩展实战

一旦在服务上启用了水平扩展，你就可以用 ClickHouse Cloud [公开 API](https://clickhouse.com/docs/en/cloud/manage/api/swagger#/paths/~1v1~1organizations~1:organizationId~1services~1:serviceId~1scaling/patch) 通过更新服务的[扩缩容设置](https://clickhouse.com/docs/en/cloud/manage/api/swagger#/paths/~1v1~1organizations~1%7BorganizationId%7D~1services~1%7BserviceId%7D~1scaling/patch)来扩缩服务。

来看看水平扩展是怎么工作的。

1. 首先，检查分配给集群的内存以及副本数量。你可以从 Cloud 控制台仪表盘查看内存，从服务设置里查看副本数。这里我们有一个 3 副本集群，每个副本分配 16 GiB 内存，因此集群总共分配了 48 GiB 内存。

   ![unnamed (3).png](https://clickhouse.com/uploads/unnamed_3_8227247d97.png)

   ![unnamed (4).png](https://clickhouse.com/uploads/unnamed_4_fe1f1310f3.png)
   *ClickHouse Cloud 控制台中的服务扩缩容设置*

2. 假设我们现在想把集群水平扩展到 6 个各 16 GiB 的副本。这意味着扩缩容完成后，六个副本的总内存应该是 96 GiB。

  > **Note**：API 目前假定最小与最大总内存是按 **3 副本**（即默认生产 ClickHouse 集群的副本数）推导的。也就是说 `minTotalMemoryGb` 和 `maxTotalMemoryGb` 的值分别等于 24 和 96，换算下来每节点内存下限为 `8GiB`、上限为 `32GiB`，这与 UI 上显示的一致。如果我们想从 3 副本水平扩到 6 副本，只需要改 API 里的 `numReplicas`（或 UI 里的 `Number of Nodes`），不必改动最小和最大内存值。于是对 `16GiB` 的副本规格来说，6 个副本的总内存就是 `96GiB`。

  为此，我们发一个 patch 请求来调整集群里的副本数，如下所示（截图来自 Postman 客户端）。

   ![unnamed (5).png](https://clickhouse.com/uploads/unnamed_5_24d9c7cab6.png)
   *用于更新 numReplicas 的 PATCH 请求*

   ![unnamed (6).png](https://clickhouse.com/uploads/unnamed_6_9a4ad59745.png)
   *PATCH 请求的响应*

> 💡 **译注**：这里 `minTotalMemoryGb` / `maxTotalMemoryGb` 的语义是"**整个集群**的总内存上下界"，而不是单节点内存——字段名里的 `Total` 就是这个意思。之所以按 3 副本做默认换算，是因为生产集群的默认规格就是 3 副本，所以 24 GiB / 3 = 8 GiB、96 GiB / 3 = 32 GiB 正好落在 UI 展示的每节点区间里。反过来说，如果你把副本数从 3 改到 6 却不动总内存界，那么单节点内存会被压到 4 GiB——这正是官方提示"只想改副本数就只改 `numReplicas`"的原因：改的是节点数，单机规格靠总量除以节点数隐式决定。

3. 发出 PATCH 请求之后，你会看到扩缩容设置页面现在把集群的副本数显示为 "6"。需要注意的是，这不是集群当前的副本数，而是**期望**的副本数。

   ![unnamed (7).png](https://clickhouse.com/uploads/unnamed_7_d528dc717c.png)

4. 再回到这个集群的监控页面，可以看到集群确实已经扩到总共 96 GiB 内存。

   ![unnamed (8).png](https://clickhouse.com/uploads/unnamed_8_7700054f43.png)

### 展望未来

如前所述，我们很快会直接在 Cloud 控制台里提供水平扩展。在 Private Preview 期间，我们会根据客户反馈改进水平扩缩 ClickHouse Cloud 服务的 UI 与 API 体验，然后再把这个能力推向普遍可用（GA）。

让水平扩展自助可用并 GA 只是第一步。在不久的将来，我们还会启用**水平自动扩展**：ClickHouse Cloud 用户可以给服务设定最小与最大副本数，作为自动扩展的边界。我们会基于集群上的负载自动水平扩缩，尽量贴合实际利用率。我们的最终目标是混合使用水平与纵向自动扩展，让服务根据负载达到最优性能。

## 总结

- **两种扩展解决不同问题**：纵向扩展适合"单机要装下大 join、大聚合"的负载，水平扩展适合高并发与高摄入速率；前者有物理天花板，后者可以按需加机器。
- **水平扩展的优势不只是容量**：负载摊到更多副本带来更好的容错，且因为新增副本而不用给现有副本改规格，操作对在线负载的干扰通常更小。
- **API 语义容易踩坑**：`minTotalMemoryGb` / `maxTotalMemoryGb` 是集群总内存的上下界，单节点内存 = 总量 ÷ 副本数；默认值按 3 副本推导，所以扩副本时只改 `numReplicas` 即可，同时改总量会意外改变单机规格。
- **界面上显示的是期望值**：PATCH 之后控制台立刻显示 "6"，但副本是异步创建的，用监控页面的实际内存总量来确认扩缩容真正完成。
- **当前边界**：Private Preview 阶段仅 Production 实例、仅 API，需要联系支持开通；控制台入口与水平自动扩展都在路线图上。
- 一句话：这次发布补上了 ClickHouse Cloud 在"加副本"这一维度的控制权，但自动化（按副本数区间自动伸缩）还要等下一阶段。
