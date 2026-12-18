# Grafana Mimir 如何帮助 Pipedrive 突破 Prometheus 的扩展性极限

> 原文标题：How Grafana Mimir helped Pipedrive overcome Prometheus scalability limits
> 原文链接：https://grafana.com/blog/how-grafana-mimir-helped-pipedrive-overcome-prometheus-scalability-limits/
> 发布日期：2022-07-29

---

## 核心要点

- 聚合 Prometheus 在约 800 万活跃序列、约 2000 万个 chunk、约 20 万对 label 时开始崩溃；加资源只到 32 vCPU / 256GB 为止有效，且重启回放 WAL 最长要 15 分钟——这段时间整个可观测性与告警体系都在「瞎」，这才是必须换掉它的理由。
- 迁移由两名工程师花约 2 至 3 个月完成，方式是双跑：Prometheus federator 持续 remote write 到 Mimir，Mimir 作为新数据源开放试用，数据同步后再把查询透明地切过去。
- 迁移后生产集群跑在 Kubernetes 上、采用微服务模式：12–15M 活跃序列、写入 400K samples/sec、读取平均 600 queries/sec。
- 资源规模：52 个 ingester、30 个 distributor、10 个 store-gateway、2 个 compactor、18 个 querier、18 个 query-frontend，每类 pod 的 CPU / 内存都给出了具体值。
- 最大收益不是「能存更多」，而是故障被局部化：恶意查询最坏只打死几个 query-frontend / querier pod，不会像 Prometheus 那样整机重启、全站 10 分钟不可用。
- per-tenant limits 让高频打爆基数的单个服务被单独限流，从而在定位并修掉根因之前，不拖垮整个可观测性技术栈。

## 导读

这是一篇用户案例，但它的价值不在「Pipedrive 用了 Mimir」这个结论，而在**迁移的临界点是如何被量化的**：800 万活跃序列、2000 万 chunk、20 万 label 对，以及 32 vCPU / 256GB 这个「加资源再也无效」的天花板。文中的迁移路径也值得抄——不是停机割接，而是 federator 双写、PoC 期并行、查询最后一跳切换，全程对用户透明。最后那组 pod 规格清单，基本可以直接当容量规划的起点。

---

*Karl-Martin Karlson 在 Pipedrive 的可观测性团队工作了四年多，负责实施和支持 Grafana、Prometheus、Graylog、New Relic 等多个可观测性平台。*

在销售里，和生活一样，你控制不了结果——但你能控制自己的行动。

带着这个想法，一支销售专家团队在 2010 年出发，去打造一款客户关系管理（CRM）工具，帮用户把自己的销售流程可视化，做成更多的事。于是他们创造了 [Pipedrive](https://www.pipedrive.com/)——第一个由销售人、为销售人打造的 CRM 平台。Pipedrive 围绕基于活动的销售（activity-based selling）构建，这是一套经过验证的方法论，核心是安排、完成并跟踪活动。

但 Pipedrive 很快有了另一个领悟：如果你对自己的可观测性没有掌控，你就控制不了行动（也扩不了业务）。于是我们在五年多前落地了 Prometheus，它很快成为公司内部「服务应该如何暴露监控指标」的标准。

在我们的技术栈里，部署一个新微服务时，开发者只需加上 `prometheus_exporter` 注解、引入正确的库，指标就会被自动抓取，并且在一个 Prometheus 抓取间隔内就能通过 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 查询到。

## 问题：扩展一套联邦式 Prometheus 部署

我们的监控体系随着公司一起长大，从单一物理位置扩展到联邦式部署：三个物理数据中心，外加部署在五个产品区域和五个测试/开发区域的 AWS。Grafana 在全公司范围内使用，大约 500 名活跃用户用它做可视化和[告警](https://grafana.com/products/alerting/?pg=how-grafana-mimir-helped-pipedrive-overcome-prometheus-scalability-limits&plcmt=in-text)。

直到今年之前，我们用的都是联邦部署模型：每个数据中心有一个 Prometheus federator，从所有服务、VM、主机抓取指标；另有两个主 Prometheus（测试与生产），从这些 federator 抓取指标到一个集中的聚合位置。

但大约八个月前，我们开始注意到生产 Prometheus 实例出问题：它开始崩溃、内存耗尽，而且没有明显原因。加资源只在 32 vCPU 和 256GB 内存这个量级以内有效——超过之后，继续加资源是徒劳的，解决不了问题。Prometheus 重启还要花最多 15 分钟回放 WAL。这些延迟我们承受不起，因为整个可观测性和告警策略都依赖 Prometheus 可用。

就那个聚合 Prometheus 实例而言，问题大约在它触及 **800 万活跃序列、约 2000 万个 chunk、约 20 万对 label** 时开始出现。

大约同一时期，我们开始研究替换聚合 Prometheus 实例，Grafana Labs [推出了 Grafana Mimir](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=how-grafana-mimir-helped-pipedrive-overcome-prometheus-scalability-limits&plcmt=in-text)。考虑到 Mimir 引入的所有特性，比如[快速查询性能](https://grafana.com/blog/2022/07/20/how-we-improved-grafana-mimir-query-performance-by-up-to-10x/?pg=how-grafana-mimir-helped-pipedrive-overcome-prometheus-scalability-limits&plcmt=in-text)和[增强的 compactor](https://grafana.com/blog/2022/04/19/how-grafana-mimirs-split-and-merge-compactor-enables-scaling-metrics-to-1-billion-active-series/?pg=how-grafana-mimir-helped-pipedrive-overcome-prometheus-scalability-limits&plcmt=in-text)，我们决定直接动手，把 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 落进我们的技术栈。

下图对比迁移前后的拓扑：瓶颈就在那个「全世界汇到一个 Prometheus」的聚合点上，Mimir 把它拆成了可独立扩展的写入、读取和存储三段。

![迁移前后：联邦式 Prometheus 的聚合实例是全站单点，Mimir 把聚合职责拆给 distributor、ingester 与 store-gateway。](/images/posts/grafana/979-how-grafana-mimir-helped-pipedrive-overcome-prometheus-scalability-limits/01-topology.svg)

## 在 Pipedrive 配置 Grafana Mimir

两名工程师组成的团队花了大约两到三个月，在我们的环境中完整实施、扩展并优化 Grafana Mimir。我们一开始是在整个 Prometheus 技术栈仍在运行的情况下逐步引入 Mimir，并且在不做任何变更、不中断服务的前提下复制了全部数据。

为了从 Prometheus 平滑迁移到 Mimir，我们配置 Prometheus federator 向 Mimir 做 remote write，并把 Mimir 作为一个新的数据源开放给所有人，让团队在 PoC 期间试用。

等 Mimir 的数据与所有 Prometheus 实例同步之后，我们开始把原本发往聚合 Prometheus 实例的查询请求透明地重定向到 Mimir，并逐步针对所有使用 Prometheus 指标的用户与服务优化 Mimir 的配置和部署。我们特别花了一些时间微调 Mimir 的 per-tenant limits，以及每个 Mimir 微服务的 CPU 和内存需求，把配置调整到贴合我们的使用模式。

这次迁移对用户来说完全透明——对我们的可观测性团队来说则是一次巨大的胜利。

> ### Pipedrive 的 Grafana Mimir：关键数字
>
> *Pipedrive 的 Grafana Mimir 生产集群目前运行在 Kubernetes 上，采用微服务部署模式，承载以下流量：*
>
> - 视一天中的时段不同，**1200 万到 1500 万活跃序列**
> - 写入路径接收 **400K samples/sec**
> - 读取路径平均成功执行 **600 queries/sec**
> - Pod 资源：
>
>   - 52 个 ingester（1.5 CPU / 9GB 内存）
>   - 30 个 distributor（1.2 CPU / 1.5GB 内存）
>   - 10 个 store-gateway（3 CPU / 5GB 内存）
>   - 2 个 compactor（2 CPU / 3GB 内存）
>   - 18 个 querier（1.5 CPU / 3GB 内存）
>   - 18 个 query-frontend（0.3 CPU / 0.5GB 内存）

## Grafana Mimir 带来的收益

迁移到 Mimir 最大的收益，是解决了我们面临的 Prometheus 扩展性极限。此前，我们的主 Prometheus 实例在高负载下会内存耗尽，导致 on-call 工程师日夜被叫起，整个公司在 Prometheus 恢复之前持续丢失宝贵的可观测性数据，而恢复通常要花很长时间。迁移到 Mimir 后，随着 Pipedrive 的服务每天暴露越来越多的指标，我们有了大得多的扩展空间。

此外，借助 Grafana Mimir 的[基数分析 API](https://grafana.com/docs/mimir/latest/operators-guide/reference-http-api/?pg=how-grafana-mimir-helped-pipedrive-overcome-prometheus-scalability-limits&plcmt=in-text#label-names-cardinality)和[活跃序列自定义 tracker](https://grafana.com/docs/mimir/latest/operators-guide/configuring/configuring-custom-trackers/?pg=how-grafana-mimir-helped-pipedrive-overcome-prometheus-scalability-limits&plcmt=in-text)，我们能查出哪些服务暴露了基数最高的指标，从而持续对其进行精细调优。

另外，即使出现单条（无意的！）恶意查询，它也打不垮整个 Mimir 技术栈。我们在 Mimir 中观察到的最坏情况是少数 query-frontend 和/或 querier pod 被 OOM kill，但这不会对同时发生的其他请求造成明显影响。在 Prometheus 里，同样的场景会导致整个服务重启，在我们的情况下意味着整个指标技术栈约 10 分钟的停机，以及所有 on-call 工程师收到误报告警。

Mimir 的 per-tenant limits 也非常有用。它帮助限制单个租户接入和查询的数据量，防止整个系统在重负载下过载甚至崩溃。这些限制让我们有能力在产品服务层面解决高基数指标的根因，而不必在整个可观测性技术栈受影响期间做出妥协。

> 💡 **译注**：为什么「能存更多序列」不是最重要的，而「故障被局部化」才是？因为单机 Prometheus 的进程边界就是故障边界：所有租户、所有查询、所有写入共享一个进程的内存与 CPU，一条恶意的重查询就能把整个进程拖到 OOM，然后进程重启、回放 WAL、所有人一起没数据。Mimir 把写入、读取、存储拆成各自独立、各有多副本的服务，一个 querier 被 OOM kill 影响的只是它手上那几个查询，其它请求由别的 querier 继续处理。这也解释了为什么 per-tenant limits 在这里特别有价值——它把「某个服务的坏指标」限制在它自己的租户配额里，而不是让它去挤占全平台的资源。

## Pipedrive 的 Grafana LGTM 技术栈未来

我们会继续优化技术栈中的 Grafana Mimir 配置，找出适合我们的配置和限制。我们也在使用预置的 [Grafana Mimir dashboard 和告警](https://grafana.com/docs/mimir/latest/operators-guide/visualizing-metrics/?pg=how-grafana-mimir-helped-pipedrive-overcome-prometheus-scalability-limits&plcmt=in-text)。

Grafana 加上 Grafana Mimir 已经成为我们监控 Pipedrive 服务与流程的标准工具。而且我们从一入职就开始给工程师「洗脑」：每个加入 Pipedrive 的新工程师都会收到一场入门培训，讲解 Grafana 和 Mimir 的基础知识，帮助他们快速上手我们的技术栈——而这套栈只会从这里继续扩张。由于到目前为止我们在 Grafana 平台上的体验都很好，我们计划在接下来几个月里测试 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 和 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)，用来替换现有的日志和追踪平台。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、追踪和 dashboard 最简单的方式。我们提供慷慨的永久免费额度和适配各种场景的方案。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

## 总结

- **换系统的触发条件应该是可量化的**：本例的临界点是 800 万活跃序列 / 2000 万 chunk / 20 万 label 对，加上「32 vCPU、256GB 之上加资源无效」这个硬天花板。先找到自己的临界点，再谈迁移，比「感觉撑不住了」要有说服力得多。
- **迁移路径可以做到零停机**：federator 双写 Mimir → PoC 期 Mimir 作为新数据源并存 → 数据同步后再切查询。关键在于把「写入切换」和「读取切换」拆成两个独立步骤，每一步都可回滚。
- **成本主要在调优而非搭建**：两人两三个月里，相当一部分时间花在 per-tenant limits 和每类微服务的 CPU / 内存规格上。Mimir 的微服务架构把容量旋钮拆得很细，好处是能精确匹配负载，代价是必须逐个调。
- **把「故障隔离」当作选型的首要指标**：单进程 Prometheus 的故障域是全站，Mimir 的故障域是单个 pod。对可用性要求高的团队来说，这个差别比吞吐量差别重要得多。
- **配套能力决定长期收益**：基数分析 API 与自定义 tracker 让高基数问题可定位，per-tenant limits 让它可以被隔离处理——两者配合，才有了「先限流、再修根因、不拖垮平台」这个处理顺序。下一步 Pipedrive 计划用 Loki 和 Tempo 替换日志与追踪平台，说明这套栈的扩展是按信号逐个推进的。
