# Grafana Enterprise Metrics 1.4 新特性：跨集群查询联邦与自监控

> 原文标题：What’s new in Grafana Enterprise Metrics 1.4: Cross-cluster query federation and self-monitoring
> 原文链接：https://grafana.com/blog/whats-new-in-grafana-enterprise-metrics-1-4-cross-cluster-query-federation-and-self-monitoring/
> 发布日期：2021-07-10

---

## 核心要点

- GEM 1.4 引入「跨集群查询联邦」：由独立组件 federation frontend 接收 PromQL，转发给配置好的所有目标集群，聚合响应后返回用户。
- 该组件基于 Prometheus 的 `remote_read` 与 labels API，因此不只对 GEM 生效——Thanos、Cortex、Prometheus 的指标可以一次查完，从而支持「Grafana Cloud + 本地 GEM」的混合部署。
- 配置只需一个 `target: federation-frontend` 加 `federation.proxy_targets` 列表，每个目标给 `name` / `url` / `basic_auth`。
- 已知限制：目标集群需要手工指定（暂不支持动态发现）；只要有一个子集群返回失败，整个查询就被标记为失败。
- 自监控（self-monitoring）目标是零外部依赖，最简配置只有 `instrumentation.enabled: true`，单二进制部署甚至不需要 `distributor_client` 段。
- 健康指标写入自动创建的 `__system__` 租户，与业务数据隔离；GEM 的 Grafana 插件在安装时自动建好数据源与 dashboard。

## 导读

GEM 1.4 只讲了两件事，但都指向同一个诉求：当一个 Prometheus 集群大到能装下几亿条序列之后，为什么人们还要维护好几个集群，以及怎么跨过这些集群去查询。文章先解释多集群的三个现实理由（开发/生产隔离、限制故障爆炸半径、数据驻留合规），再给出 federation frontend 这个答案；后半段解决「谁来看守看守者」的问题，给出几乎零配置的自监控。读完你能判断这套联邦是否适合自己，也会知道它当前的两处硬限制。

---

去年 9 月我们推出了 [Grafana Enterprise Metrics（GEM）](https://grafana.com/products/enterprise/metrics?pg=whats-new-in-grafana-enterprise-metrics-1-4-cross-cluster-query-federation-and-self-monitoring&plcmt=in-text)，让集中式可观测性团队能够为终端用户提供多租户、可水平扩展的 Prometheus-as-a-Service 体验。从那时起我们一直在持续改进、不断加入新功能。本文想深入聊聊 GEM 1.4 带来的两个令人兴奋的新特性。

## 跨集群查询联邦

单个 GEM 集群就能支撑数亿条唯一时间序列的写入与查询（详见 [Jacob Lisi 的博客](https://grafana.com/blog/2021/04/27/benchmarking-grafana-enterprise-metrics-for-horizontally-scaling-prometheus-up-to-500-million-active-series/?pg=whats-new-in-grafana-enterprise-metrics-1-4-cross-cluster-query-federation-and-self-monitoring&plcmt=in-text)）。但即便一个集群已经大到足以装下你所有的指标，你仍然可能出于一些理由维护多个集群。

1. **生产与开发集群**：很多运维人员会在生产集群之外并行维护一个开发集群，用来在改动上线之前先做验证。
2. **限制故障爆炸半径**：GEM 有大量为抵御机器故障或负载尖峰而设计的能力，包括 shuffle sharding、zone-aware replication，以及可配置的全局与按租户的写入/查询上限。但即便有这些保护，故障依然会发生。因此一些可观测性团队会选择把指标分散到多个集群，确保某个集群挂掉时用户仍然能访问到一部分指标。另一些团队则维护多个持有相同指标的集群，以便在其中一个失效时保持冗余。
3. **数据隐私**：出于合规与隐私要求，某些可观测性团队不被允许把指标存到其产生地所在国家或区域之外。这种情况下，他们必须为每个支持的地理区域各起一个集群。

为满足这些需求，我们做了同时查询多个 GEM 集群的能力，称之为「跨集群查询联邦」（cross-cluster query federation）。它依赖一个名为「federation frontend」的新 GEM 组件，利用的是 Prometheus 的 `remote_read` 与 labels API。

federation frontend 被设计为一个独立运行的组件：它接收 PromQL 查询，转发给所有被配置为目标的 GEM 集群，然后聚合各个响应并把结果返回给用户。

> 💡 **译注**：这里「联邦」发生在**查询时**而不是写入时——数据仍然各自落在原来的集群里，没有任何一份被复制到别的集群。代价是一次查询的延迟取决于最慢的那个下游集群，这也是下一段提到「部分集群失败就整条查询失败」这条限制的由来。

这个组件特别妙的一点是：虽然最初设想是用来聚合多个 GEM 集群的结果，但它对任何 Prometheus 兼容的 API 都有效。这意味着你可以一次查询 Thanos、Cortex、[Prometheus](https://grafana.com/oss/prometheus/?pg=whats-new-in-grafana-enterprise-metrics-1-4-cross-cluster-query-federation-and-self-monitoring&plcmt=in-text) 和 GEM 的指标。对 Grafana Labs 来说，这是个令人兴奋的特性，因为它打开了混合指标部署的可能性——客户可以把一部分指标放在 Grafana Cloud，另一部分放在自己的本地 GEM 集群里。

![跨集群查询联邦：federation frontend 独立部署，把一条 PromQL 通过 remote_read 分发给各目标集群，再合并响应返回。](/images/posts/grafana/697-whats-new-in-grafana-enterprise-metrics-1-4-cross-cluster-query-federation-and-self-monitoring/01-federation.svg)

federation frontend 的配置相当简单。对于刚才描述的混合指标部署，配置大致如下：

```yaml
target: federation-frontend # Run the federation frontend as a standalone module
federation:
  proxy_targets:
    - name: internal-gem-cluster
      url: http://gem/prometheus
      basic_auth:
        username:
        password:
    - name: grafana-cloud
      url: https://prometheus-us-central1.grafana.net/api/prom
      basic_auth:
        username:
        password:
```

我们很期待看到客户怎么使用这个特性，也已经在思考下一步，比如如何支持目标集群的动态发现，而不是要求用户手动指定。类似地，对于「一部分集群没能返回数据」这种情况，我们也许会增加更多灵活性——目前我们直接把整条查询标记为失败。

关于跨集群查询联邦的更多内容，请看[文档页面](https://grafana.com/docs/metrics-enterprise/latest/cluster-query-federation/?pg=whats-new-in-grafana-enterprise-metrics-1-4-cross-cluster-query-federation-and-self-monitoring&plcmt=in-text)。

## 开箱即用的自监控

可观测性领域有个经典问题：谁来看守看守者？在 Grafana Labs，我们认真对待这个问题，也写过好几篇相关博客，包括[《对 Grafana Agent 做元监控的最佳实践》](https://grafana.com/blog/2020/11/18/best-practices-for-meta-monitoring-the-grafana-agent/?pg=whats-new-in-grafana-enterprise-metrics-1-4-cross-cluster-query-federation-and-self-monitoring&plcmt=in-text)和[《对 Prometheus 服务器做元监控》](https://grafana.com/blog/2021/04/08/how-we-use-metamonitoring-prometheus-servers-to-monitor-all-other-prometheus-servers-at-grafana-labs/?pg=whats-new-in-grafana-enterprise-metrics-1-4-cross-cluster-query-federation-and-self-monitoring&plcmt=in-text)。

我们认为 Cortex 和 GEM 也不例外，所以做了 GEM 的自监控（self-monitoring）特性，让用户以最小的配置量和外部依赖，就能了解自己指标集群的健康状况。这是个大挑战，因为部署 GEM 时有太多选择要做：单二进制模式还是微服务模式，跑在 Kubernetes 上、虚拟机上还是裸金属上。

我们的目标是让自监控无论部署架构如何都能开箱即用，而我很自豪地说我们做得相当接近。下面贴出你需要的全部配置上限——用单二进制模式部署的用户甚至不需要 `distributor_client` 这一段。

```yaml
instrumentation:
  enabled: true
  distributor_client:
    address: dns:///distributor.enterprise-metrics.svc.cluster.local:9095
```

启用该特性后，用户会看到 GEM 的系统健康指标出现在一个自动创建的 `__system__` 租户中。这样就把它们与组织中其他指标数据隔离开了。此外，安装时 GEM 的 Grafana 插件会设置好可视化这些健康指标所需的数据源和 dashboard。

![GEM 自监控：一行 instrumentation 配置开启采集，健康指标写入独立的 __system__ 租户，再由 GEM 的 Grafana 插件自动装好数据源与 dashboard。](/images/posts/grafana/697-whats-new-in-grafana-enterprise-metrics-1-4-cross-cluster-query-federation-and-self-monitoring/02-self-monitoring.svg)

关键在于 `__system__` 这个独立租户：自监控指标如果混进业务租户，既会污染用户的查询结果，也会让「按租户计费/限流」的语义变得不可信；单独开一个租户，等于把「系统自身的健康」当成一个特殊的内部用户来处理。

想了解自监控在底层是如何工作的细节，请看我们的[文档](https://grafana.com/docs/metrics-enterprise/latest/self-monitoring/?pg=whats-new-in-grafana-enterprise-metrics-1-4-cross-cluster-query-federation-and-self-monitoring&plcmt=in-text)。

## 了解更多

GEM 1.4 的内容就到这里。

如果你想更深入了解 Grafana Enterprise Metrics，可以按需观看[《用 Grafana Enterprise Metrics 运行 Prometheus-as-a-service》](https://grafana.com/go/webinar/adopting-prometheus-enterprise/?pg=blog&plcmt=in-text)网络研讨会。你也可以[在文档里继续阅读 GEM 相关内容](https://grafana.com/docs/metrics-enterprise/latest/?pg=whats-new-in-grafana-enterprise-metrics-1-4-cross-cluster-query-federation-and-self-monitoring&plcmt=in-text)，如果想试用，欢迎[联系我们](https://grafana.com/contact?about=grafana-enterprise-metrics&pg=whats-new-in-grafana-enterprise-metrics-1-4-cross-cluster-query-federation-and-self-monitoring&plcmt=in-text)。

---

## 总结

- **多集群不是为了扩容，而是为了隔离**：生产/开发、故障爆炸半径、数据驻留合规，这三条才是 GEM 用户维护多个集群的真实原因；容量问题单个集群已经能解。
- **联邦是查询期聚合，不是数据复制**：federation frontend 独立部署、只做转发与合并，底层集群各自持有自己的数据，因此不会带来额外的存储成本。
- **它靠标准 API 吃饭，所以不止服务 GEM**：`remote_read` + labels API 意味着 Thanos、Cortex、Prometheus、Grafana Cloud 都能作为目标，混合部署是它最有价值的使用场景。
- **两处当前限制要提前评估**：目标集群必须手工配置（无动态发现），且任一子集群失败即整条查询失败——在跨区域、跨云的联邦里，这条会显著影响可用性体验。
- **自监控的巧思在租户隔离**：健康指标进 `__system__` 而不是业务租户，既避免污染用户数据，也让多租户的限流与计费语义保持干净。最简配置一行 `enabled: true` 即可。
