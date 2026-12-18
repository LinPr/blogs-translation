# 用 Grafana Cloud 的查询缓存降低成本、提升性能

> 原文标题：Reduce costs and increase performance with query caching in Grafana Cloud
> 原文链接：https://grafana.com/blog/reduce-costs-and-increase-performance-with-query-caching-in-grafana-cloud/
> 发布日期：2021-09-03

---

## 核心要点

- 查询缓存（query caching）正式在 Grafana Cloud 上线，同一查询被重复提交时直接由缓存返回结果，不再回源到数据源。
- 官方给的典型收益：一块加载耗时 5 秒的看板，100 人团队的总等待时间下降 **79.2%**，首人加载后其他人降到 **1 秒**。
- 同一天内的 API 调用数下降 **99%**，既省钱也降低被数据源限流（rate-limit / throttle）的概率。
- 缓存默认 TTL 为 5 分钟，需在**数据源**级别手动开启；不支持缓存的数据源不会显示 **Cache** 标签页。
- 支持缓存的有全部 Grafana Enterprise 数据源，以及内置的 CloudWatch、Google Cloud Monitoring、InfluxDB、Microsoft SQL Server、MySQL、Postgres、Tempo。
- 想让某个面板比数据源 TTL 更频繁地刷新，调高该面板 query options 里的 **Max Data Points** 即可。

## 导读

这篇是 Grafana Cloud 查询缓存功能的上线公告，回答的是「全公司都在刷同一块看板时，等待时间和数据源 API 账单能不能压下来」。Grafana Labs 给出的答案是：在数据源层开一个 TTL 默认 5 分钟的缓存，重复查询走缓存、不回源，于是加载时间从 5 秒降到 1 秒、API 调用量降 99%。文章很短，重点是把「谁支持、怎么开、TTL 与面板刷新如何取舍」讲清楚。读完你能判断自己的数据源能不能用、在哪里点开关，以及为什么「面板刷新更勤」这件事不一定要靠调低数据源 TTL 来实现。

---

我们很高兴地宣布，[查询缓存](https://grafana.com/docs/grafana/latest/enterprise/query-caching/?pg=reduce-costs-and-increase-performance-with-query-caching-in-grafana-cloud&plcmt=in-text#query-caching)已在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=reduce-costs-and-increase-performance-with-query-caching-in-grafana-cloud&plcmt=in-text) 上线。它能显著缩短你最热门的那几块 Grafana 看板的加载时间，同时降低成本。

现在，当同一条查询被反复提交时，结果会从缓存返回，而不是回到数据源本身去取。这不仅降低了热门看板的加载时间，也会减少你在数据源上的 API 开销，并降低这些 API 触发限流或节流（rate-limit / throttle）的可能性。

举一个查询缓存能对组织产生巨大影响的常见场景。对我们的很多用户来说，「黑色星期五」和「网购星期一」是一年里最忙的两天，全公司上下都在看看板。在这类关键日子里，绝不能把时间浪费在等看板加载上。有了查询缓存：

- 对于一块加载需要 5 秒的看板，100 名团队成员合计的**总等待时间可以下降 79.2%**。
- 第一个人加载完看板之后，**后续所有人的加载时间都降到 1 秒**。
- 当天的运营成本也会下降，因为 **API 调用次数减少了 99%**。

![查询缓存开启前后：首次请求回源，其余请求由缓存应答，于是加载时间与数据源 API 调用量同时下降。](/images/posts/grafana/738-reduce-costs-and-increase-performance-with-query-caching-in-grafana-cloud/01-cache-compare.svg)

## 如何开启查询缓存

要使用查询缓存，必须在数据源本身开启它。所有 [Grafana Enterprise 数据源](https://grafana.com/grafana/plugins/?type=datasource&enterprise=1&pg=reduce-costs-and-increase-performance-with-query-caching-in-grafana-cloud&plcmt=in-text)，以及下面这些[内置数据源](https://grafana.com/docs/grafana/latest/datasources/?pg=reduce-costs-and-increase-performance-with-query-caching-in-grafana-cloud&plcmt=in-text)支持查询缓存：

- CloudWatch
- Google Cloud Monitoring
- InfluxDB
- Microsoft SQL Server
- MySQL
- Postgres
- Tempo

要在受支持的数据源上开启查询缓存，进入该数据源页面，点击 **Cache** 标签页。（如果没有显示 cache 标签页，说明这个数据源不支持缓存。）在 cache 标签页里点击 **Enable**。

功能开启之后，你可以通过修改 **Time to Live****（TTL）**来决定数据多久刷新一次，也可以保留默认的 5 分钟 TTL。如果你希望某个数据源用较长的 TTL，但某一块面板要刷新得更勤，这也能做到：只要把该面板[查询选项](https://grafana.com/docs/grafana/latest/panels/queries/?pg=reduce-costs-and-increase-performance-with-query-caching-in-grafana-cloud&plcmt=in-text#query-options)里的 **Max Data Points** 调高即可。

> 💡 **译注**：为什么调 **Max Data Points** 能影响缓存命中？因为 Grafana 发给数据源的查询里带了一个 `maxDataPoints` 参数（还带 `intervalMs`），它决定了后端按多粗的粒度下采样、返回多少个点。缓存 key 是按「查询是否完全相同」来算的，`maxDataPoints` 不同就是不同的查询——所以把某个面板的 Max Data Points 改大或改小，会把它从共享缓存里「拆」出去，用自己的粒度重新取数。换句话说，这不是「让缓存过期得更快」，而是「换一条缓存 key」。真想让数据新鲜度提高，正确做法是缩短 TTL；想单独调整某块面板的采样密度，才用 Max Data Points。

你会注意到，面板标题旁边会出现一个信息图标，表示它展示的是缓存响应。

从这里开始，享受更快的看板加载速度和更低的 API 成本吧。

## 开始使用

查询缓存现已面向所有 Grafana Cloud Pro 和 Advanced 用户开放。如果你还没有使用 Grafana Cloud Pro 或 Advanced，可以[立即注册 14 天 Pro 免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，或者在 [cloud portal](https://grafana.com/docs/grafana-cloud/fundamentals/cloud-portal/?pg=reduce-costs-and-increase-performance-with-query-caching-in-grafana-cloud&plcmt=in-text#your-grafana-cloud-stack) 的 **Billing/Manage Subscriptions** 里升级订阅。

后续我们还会带来更多关于 Grafana Cloud Pro 与 Advanced 新功能的文章，敬请期待。也欢迎告诉我们你希望看到什么！你可以在 Grafana Cloud 的 [Community Slack](https://grafana.slack.com/archives/C0Y4MB3U1) 里和 Cloud 团队聊聊。

---

## 总结

- **收益来自「重复」而非「更快」**：缓存不加速单次查询，它消灭的是同一时间窗内重复的回源请求。人越多、看板越热门、刷得越勤，收益越大；单人低频查询基本感觉不到差别。
- **开启位置在数据源，不在看板**：必须进入数据源页面的 Cache 标签页点 Enable。看不到这个标签页就等于不支持，别在看板设置里找了。
- **TTL 与 Max Data Points 是两回事**：TTL 控制数据新鲜度（默认 5 分钟），Max Data Points 改变查询本身的粒度。想「某块面板刷新更勤」时，先想清楚自己是要更新鲜的数据，还是要更细的采样——前者该动 TTL，后者才动 Max Data Points。
- **适用边界**：公告只承诺 Grafana Cloud Pro / Advanced 可用，并列出 CloudWatch、Google Cloud Monitoring、InfluxDB、Microsoft SQL Server、MySQL、Postgres、Tempo 与全部 Enterprise 数据源；OSS 自建实例上的 query caching 是 Enterprise 能力，别把这篇当成自建版的配置指南。
- **容易踩的坑**：缓存会掩盖数据源的实时变化，排障时如果看到「面板数据没动」，先确认标题旁那个信息图标是不是亮着，再怀疑管道。
- 一句话：这是给「很多人看同一块看板」场景准备的成本开关，代价是数据最多旧一个 TTL。
