# Grafana Loki 2.7 发布：全新 TSDB 索引、Promtail 增强，以及更多

> 原文标题：Grafana Loki 2.7 release: TSDB index, Promtail enhancements, and more
> 原文链接：https://grafana.com/blog/grafana-loki-2-7-release/
> 发布日期：2022-12-02

---

## 核心要点

- Loki 2.7 引入实验性的 TSDB 索引（schema v12），索引体积缩小 75%，压缩比更低更健康。
- 峰值扫描速度最高 400GB/s，约为旧索引的 4 倍，范围扫描与元数据查询改善最明显。
- 切换方式只是往 `schema_config` 里加一条 `store: tsdb` 的配置，靠 `from` 日期生效，旧数据不做迁移、查询接口对用户完全透明。
- 索引格式直接借鉴 Prometheus TSDB，因此查询规划更准——这既让查询更快，也让查询阶段的计算资源可以更合理地预留。
- 同一版本还带来 Promtail 的 max stream limit、`label_format` 新增 `__timestamp__` / `__line__`，以及更完善的 Azure blob storage 支持。

## 导读

Loki 自 2018 年诞生起就背着「索引要单独一套 KV 存储」的包袱，boltdb-shipper 把这件事简化成「只要有对象存储」，但索引本身的格式没变。2.7 的 TSDB 索引是一次真正的格式替换：把 Prometheus TSDB 的索引拿过来，换来 75% 的体积下降和约 4 倍的扫描速度。这篇文章讲清楚了三件事——旧方案卡在哪三个痛点上、新索引怎么把这些痛点逐个拆掉、以及运维侧需要改动的那十几行 YAML。读完你能判断自己的集群该不该在 2.7 上开这个实验特性。

---

[Grafana Loki 2.7](https://github.com/grafana/loki/releases) 已经发布！

伴随它的是一个让我们相当兴奋的实验性特性：一套重新设计的索引，直接基于 Prometheus TSDB 索引构建。虽然还处在早期阶段，但这个 [Grafana Loki](https://github.com/grafana/loki) 的增强——我们在 [ObservabilityCON 2022 上做过预览](https://grafana.com/go/observabilitycon/2022/lgtm-scale-observability-with-mimir-loki-and-tempo/?pg=blog&plcmt=body-txt)——带来了更小的存储占用、更好的查询性能，以及更多下面会展开讲的东西。

## 我们要解决什么问题？

先简单回顾一下来路。大约四年前 [Grafana Loki 首次亮相](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/?pg=grafana-loki-2-7-release&plcmt=in-text) 时，需要好几套存储系统：日志「chunk」用对象存储，而 chunk 的索引用的是键值存储，比如 Cassandra。[后来 boltdb shipper 登场](https://grafana.com/blog/2020/05/20/loki-v1.5.0-released-with-no-more-dependency-on-a-separate-index-store/?pg=grafana-loki-2-7-release&plcmt=in-text)，去掉了对独立索引存储的依赖，让 Loki 只靠一套对象存储就能跑。

这个方案撑了一段时间。但我们一直想让 Loki 更好用、运维更省钱、也更能承载更大的日志规模。当我们在 Grafana Labs 以规模化方式运行 Loki 时（本文写作时，典型的一天大约是 15TB 日志、50 万条唯一 stream），我们发现有可以改进的空间。具体是三个主题：

1. **应对数据量。** 说白了，我们不想给用户发送、存储、检索日志的能力设任何上限。我们希望 Loki 用户能放心地规模化运行，而不必为了控制成本去削减日志。我们的目标是提升 Grafana Loki 能处理的 stream 数量，同时把查询所需的 CPU 降到最低。
2. **查询性能。** 我们发现某些类型的查询——比如范围扫描和元数据查询——还不够快，没达到我们想要的那种查询体验。
3. **成本。** 用 Grafana Loki，你就要为存储和查询日志付基础设施的钱。对象存储这些年进步很大、也相当便宜了，但数据量一上来，成本仍然会累积。

为了正面解决这些问题，TSDB 索引诞生了。

## Loki 的 TSDB 索引带来哪些好处？

Loki 的 TSDB 索引直接受 [Prometheus TSDB 存储格式](https://prometheus.io/docs/prometheus/latest/storage/) 启发。Loki 的根本工作方式——尽可能高效地存储带标签的数据，同时为日志流提供快速查找——与这套格式在技术上是完美的匹配。

Loki 团队为这个特性投入了大量精力，并且已经在内部运行了一段时间。以下是我们观察到的部分收益：

**对运维者：资源利用率更好。** 最扎眼的一条是对象存储占用的下降，而它直接换算成用户省下的钱。在内部用 TSDB 索引运行 Loki 时，我们看到索引体积**下降了 75%**，压缩比也低得多、健康得多。

TSDB 索引还让我们在查询时能更好地规划资源。这不仅对发起查询的人有实实在在的好处，更聪明的查询规划也让我们能更合理地分配计算资源。

下图对比了两套索引实现的差别：

![boltdb-shipper 与 TSDB index 的取舍：前者把每天每租户的索引整体上传，后者借用 Prometheus TSDB 的索引格式，换来 75% 的体积下降与约 4 倍的扫描速度。](/images/posts/grafana/1067-grafana-loki-2-7-release/01-index-compare.svg)

**对终端用户：查询性能更好。** 在峰值表现下，我们看到 Loki 现在扫描日志行的速度最高可达 **400GB/s，大约是此前的 4 倍**。改进后的查询规划，加上其他一些增强，让查询响应快得多，用户能更快拿到对自己至关重要的日志数据。

## 如何使用 Grafana Loki 的 TSDB 索引

上手非常简单，只需要改配置 YAML 里的 `schema_config` 部分：

```yaml
tsdb_shipper:
    active_index_directory: /data/tsdb-index
    cache_location: /data/tsdb-cache
    index_gateway_client:
        server_address: dns:///index-gateway..svc.cluster.local:9095
    query_ready_num_days: 7
    shared_store: gcs

schema_config:
 configs:
   - from: 2022-10-24
     store: boltdb-shipper <- - -
     object_store: gcs
     schema: v11
     index:
       prefix: index_
       period: 24h
   - from: 2022-11-30
     store: tsdb  < - - -
     object_store: gcs
     schema: v12 < - - -
     index:
       prefix: tsdb_index_  < - - -
       period: 24h  < - - -
```

在这个例子里，我们告诉 Loki：从 2022 年 11 月 30 日起使用 TSDB 索引，在此之前继续用 boltdb shipper。Loki 足够聪明，会在后台自己把这件事处理好。以查询为例，用户的操作完全不变，体验却好了很多。

![schema_config 是按时间段生效的：from 日期划分分界，新写入的索引走 v12/tsdb，历史索引仍可按原格式读取，一次查询可以横跨两种格式。](/images/posts/grafana/1067-grafana-loki-2-7-release/02-schema-timeline.svg)

> 💡 **译注**：`schema_config.configs` 不是一个开关，而是一串带时间戳的规则。Loki 在写入时按「当前时间落在哪一段」决定索引落到哪个前缀、用哪种格式；读取时则按查询的时间范围把请求拆到对应的索引上。所以这次切换**不需要回填或迁移历史索引**——`from: 2022-11-30` 只是划了一条线，线前的数据继续躺在 boltdb 索引里。`period: 24h` 决定索引表的时间粒度（每天一张表），`query_ready_num_days` 则控制索引上传后还要在本地保留多久才彻底转成「只能从对象存储查」，它影响的是查询延迟而不是正确性。也正因为它按日期衔接，两段 `configs` 必须写在同一个文件里、且 `from` 时间递增，中间不能留空档。

> 请注意，这个特性是实验性的。如前面所说，我们还处在这个特性的早期阶段，但非常乐意把它分享出来。随着社区持续试用 TSDB 索引、我们自己在 Grafana Labs 扩大 TSDB 索引的使用范围，我们会继续分享优化、更完善的文档以及其他资源，帮助用户充分释放 TSDB 索引的潜力。

## Loki 2.7 的其他值得一提的增强

Loki 2.7 版本还包含若干其他增强，例如：

- Promtail 支持 max stream limit
- `label_format` 新增 `__timestamp__` 和 `__line__` 字段
- 对 Azure blob storage 的支持更完善

想了解 Loki 最新版本的更多信息，请看我们的 [Loki 2.7 release notes](https://grafana.com/docs/loki/latest/release-notes/v2-7/?pg=blog&plcmt=body-txt)。也请查阅我们的 [Grafana Loki 升级指南](https://grafana.com/docs/loki/latest/upgrading/?pg=blog&plcmt=body-txt#270)，以获得尽可能顺畅的升级体验。

如果你是 Grafana Enterprise Logs（GEL）用户，也请看看 [GEL 1.6 release notes](https://grafana.com/docs/enterprise-logs/latest/release-notes/v1-6/?pg=blog&plcmt=body-txt) 和 [Grafana Enterprise Logs 文档](https://grafana.com/docs/enterprise-logs/latest/?pg=blog&plcmt=body-txt)——GEL 1.6 正是基于 Loki 2.7 的。

如果你还想深入了解完整的 Grafana LGTM 技术栈（Loki 管日志、Grafana 管可视化、Tempo 管 trace、Mimir 管 metrics），可以点播我们在 ObservabilityCON 2022 的分享「[LGTM: Scale observability with Mimir, Loki, and Tempo](https://grafana.com/go/observabilitycon/2022/lgtm-scale-observability-with-mimir-loki-and-tempo/?pg=blog&plcmt=body-txt)」。

感谢所有帮助 Loki 项目成长的使用者和贡献者！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 与看板最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **换的是索引格式，不是使用方式。** TSDB 索引只改了「索引长什么样、怎么写怎么读」，写入路径、查询语言、API 都没变，用户侧的迁移成本约等于零。
- **收益的量级要看清楚**：索引体积 −75%、扫描速度约 4 倍、峰值 400GB/s。这三条针对的正是原文列出的三个痛点（量级、性能、成本），并不是三个互不相干的宣传数字。
- **切换是「按时间划线」，不是「全量重写」。** 理解 `schema_config` 的时间语义，就能明白为什么可以让新旧索引长期并存——这也意味着一旦切过去，回退同样只需再加一条 `from` 更晚的规则。
- **实验性标签要尊重。** 2.7 里它还是 experimental，格式和配置项都可能在后续小版本里调整；生产环境先小流量验证，别把它当成 v11 那样稳定的默认路径。
- **别忽略同版本的运维小改进。** Promtail 的 max stream limit 能在源头挡住 stream 爆炸，`label_format` 新增的 `__timestamp__` / `__line__` 让日志行本身可以参与打标——这些改动对日常运维的影响往往比索引替换来得更直接。

一句话概括：Loki 2.7 把索引换成了 Prometheus 的形状，用 75% 的存储下降和约 4 倍的扫描速度，为「不加限制地记日志」这个目标补上了基础设施那一块。
