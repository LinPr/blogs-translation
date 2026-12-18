# Grafana Enterprise Metrics 1.5 新特性：按租户的用量指标与查询用通配租户

> 原文标题：What’s new in Grafana Enterprise Metrics 1.5: Per-tenant usage metrics and a wildcard tenant for queries
> 原文链接：https://grafana.com/blog/whats-new-in-grafana-enterprise-metrics-1-5-per-tenant-usage-metrics-and-a-wildcard-tenant-for-queries/
> 发布日期：2021-08-27

---

## 核心要点

- GEM 1.5 增加按租户的用量指标：基于 1.4 的自监控能力，GEM 采集每个租户的用量与 limit 配置，写入专用的 system monitoring 租户，可用 PromQL 像普通时间序列一样查询。
- 配套一批随 GEM 插件自动安装的预置 dashboard：从全租户总览下钻到单租户详情，并标出用量相对 limit 的位置。
- dashboard 会高亮没有设置 limit 的租户，因为官方建议为每个租户都设 limit，避免单一租户拖垮整个 GEM 集群。
- 查询侧新增通配租户：`user` 字段填通配符即可对读权限策略覆盖的所有租户发一条查询，不必再枚举 `Tenant1|Tenant2|Tenant3`。
- 配合已有的通配读权限策略，用通配符 + token 即可始终覆盖集群内全部租户，增删租户无需改查询。

## 导读

这篇文章讲 GEM 1.5 的两个新能力：一是把「谁在用多少」变成可查询的指标，二是让「查所有我能查的租户」从拼字符串变成一个符号。前者解决计费与容量归属，后者解决多租户查询写起来痛苦、还容易拼错名字的问题。读完之后你能知道这条用量数据的完整链路（产生 → 自抓取 → 落到 system monitoring 租户 → PromQL 查），也能看清通配租户带来的便利与风险各是什么。

---

我们很高兴宣布 [Grafana Enterprise Metrics（GEM）](https://grafana.com/products/enterprise/metrics/) 1.5 发布。这个版本塞进了大量增强与 bug 修复，但我们想深入讲两个特别令人兴奋的特性：按租户的用量指标，以及查询用的通配租户。

## 按租户的用量指标

对想在公司内部提供 [Prometheus](https://grafana.com/oss/prometheus/) 即服务（Prometheus-as-a-service）的可观测性团队来说，GEM 之所以好用，其中一个原因是它原生支持多租户。这让可观测性团队能用一套 GEM 集群服务多个团队，同时让每个团队获得「有自己专属指标数据库」的体验。因为每个团队被分配到自己的租户，它们的数据与查询彼此隔离。运维人员还可以为每个租户设置 limit，确保集群资源在用户之间公平共享。

考虑到许多 GEM 运维人员如此重度地依赖多租户，我们知道让他们按租户粒度理解系统用量会很有价值。TenantA 的活跃 series 相对于 TenantB 是多少？TenantB 发起的查询数相对于 TenantC 是多少？在租户直接对应开发者团队的组织里，回答这些问题能让可观测性团队判断谁在发送最多的 metrics、写最多的告警与 recording 规则、跑最重的查询。在分摊成本或识别谁的用量正在失控时，这非常重要。

那我们做了什么？我们借用了在 [GEM 1.4 实现自监控](https://grafana.com/blog/2021/07/09/whats-new-in-grafana-enterprise-metrics-1.4-cross-cluster-query-federation-and-self-monitoring/)时已完成的工作，为 GEM 增加了针对每个租户用量与 limit 设置的 telemetry 指标。随后 GEM 抓取自身来收集这些指标，并把它们写入专用的系统监控租户（system monitoring tenant），在那里它们可以像任何其他时间序列一样用 PromQL 查询。

为了让这些信息更容易消费，我们做了一套预置 dashboard，随 GEM 插件自动安装。可观测性团队可以从一个展示所有租户的总览 dashboard 开始，再下钻到任意感兴趣的租户的详细视图。

这些 dashboard 还会展示某个租户的用量相对于其 limit 处在什么位置。GEM 运维人员现在可以轻松发现正在逼近 limit 的租户，并决定是提高这些 limit，还是与相关团队一起降低用量。

我们建议为每个租户都设置用量 limit，以避免任何一个租户拖垮 GEM 的风险。为此，按租户的用量 dashboard 也会高亮没有设置 limit 的租户，好让 GEM 管理员回头把它们配置好。

![按租户用量指标的闭环：GEM 暴露每个租户的用量与 limit telemetry，再抓取自身写入专用 system monitoring 租户，最终由预置 dashboard 通过 PromQL 消费。](/images/posts/grafana/733-whats-new-in-grafana-enterprise-metrics-1-5-per-tenant-usage-metrics-and-a-wildcard-tenant-for-queries/01-usage-metrics-flow.svg)

> 💡 **译注**：「GEM 抓取自己」这个设计值得多说一句。它没有把用量数据另存到一个新组件，而是复用 Prometheus 生态里现成的 remote read 路径——数据一旦落到 system monitoring 租户，查询、告警、dashboard 全都不需要新增接口。代价是这份数据也占一套租户的存储与 series 配额，所以你会看到它被单独隔离成一个租户，而不是混在业务租户里。

## 查询用通配租户名

GEM 的 admin-api 允许用户创建访问策略，授予对多个租户的读权限。例如，你可以创建一个读权限策略，让你能读 Tenant1、Tenant2 和 Tenant3 的 metrics。

查询 GEM 时，你用 `user` 字段指定想读其中哪些租户。如果你想查 Tenant1，把 `user` 设为 `Tenant1`。如果你想同时查 Tenant1 和 Tenant2，用管道符（`|`），把 `user` 设为 `Tenant1|Tenant2`。如果你想一次查全部三个租户，把 `user` 设为 `Tenant1|Tenant2|Tenant3`。

虽然在我上面这个简单例子里这样能正常工作，但你可以想见，当你要查询一大批租户时，这会开始变得难受。即便租户数量不多，如果你忘记或拼错了你有权访问的某个租户名，也会出问题。

所以在 GEM 1.5 中，我们着手用通配符（wildcard）来缓解这些痛点。在查询里把 `user` 字段设为通配符，GEM 就会对你的读权限策略所覆盖的所有租户运行查询，而无需显式枚举它们。在上面的例子里，笨重的 `Tenant1|Tenant2|Tenant3` 字符串被替换成了一个字符。

之前：

`curl -u "TeamA|TeamB|TeamC|TeamD:$API_TOKEN" 'http://enterprise-metrics/api/v1/query?query=up&time=2015-07-01T20:10:51.781Z'`

之后：

`curl -u "*:$API_TOKEN" 'http://enterprise-metrics/api/v1/query?query=up&time=2015-07-01T20:10:51.781Z'`

> 💡 **译注**：原文在这个符号上前后不一致：正文先写「通配符（`_`）字符」、`user` 设为 `_`，示例和结论处用的是 `*`。以官方示例（`curl -u "*:$API_TOKEN"`）为准，实际可用的是 `*`。踩坑提醒：`-u` 的格式是 `用户名:密码`，所以通配符是**用户名那一侧**，token 仍在冒号后；写反了会得到认证失败而不是查询错误。

这是个小改动，但对用户来说是相当不错的生活质量提升。而当它与 GEM 已有的「创建通配读权限策略」能力一起使用时，会解锁一个特别强大的用例。通配读权限策略允许用户查询 GEM 集群中的任意租户。把 `user` 字段指定为 `*`、密码用通配读权限策略的 token，GEM 就会对集群内所有租户运行你的查询。用这种方式，你能保证总是拿到集群内所有租户的数据，而无需在 GEM 中新增或删除租户时更新 `user` 字段。

注意：通配符虽然极其强大，但如果用错了也可能非常危险。你可能跑出巨大的查询把集群打翻，或者把本打算保私的数据开放出去。请审慎使用！

有了这个提醒，我鼓励你去看看 GEM 1.5，亲手试试这些新特性！

如果想进一步了解 Grafana Enterprise Metrics，你可以点播观看 [「Running Prometheus-as-a-service with Grafana Enterprise Metrics」](https://grafana.com/go/webinar/adopting-prometheus-enterprise/) webinar，并在今天（8 月 26 日）9:30 PT / 12:30 ET / 16:30 UTC 准时收看「[Intro to metrics with Grafana: Prometheus, Graphite, and beyond](https://grafana.com/go/webinar/intro-to-metrics-with-grafana-prometheus-graphite-and-beyond/)」。你也可以[在文档里了解更多关于 GEM 的内容](https://grafana.com/docs/metrics-enterprise/latest/)，如果想试用，[联系我们](https://grafana.com/contact?about=grafana-enterprise-metrics)。

---

## 总结

- **用量指标的价值在归属，不在监控**：同一套 series 数据既能回答「谁在发多少」，也能支撑成本分摊；把租户映射到团队的组织收益最大。
- **自抓取 + 专用租户是一个可复用的模式**：不新增组件、复用 PromQL 与 dashboard 生态，但这份用量数据本身也消耗存储与 series 配额，需要与业务租户隔离。
- **通配租户的适用边界**：适合「一次查询覆盖权限内全部租户」和「租户频繁增删、不想维护查询」两种场景；不适合需要按租户做资源隔离或限流的查询。
- **最容易踩的坑**：`-u` 里用户名与 token 的位置，以及原文 `_` / `*` 的混用；另外通配查询会把扇出放大到全集群，一条写错的查询影响面是 N 倍。
- **安全边界**：通配读权限策略相当于把「可读全集群」写进凭证，凭证一旦泄露就是全量数据泄露，权限应当按需授予而非默认开启。
