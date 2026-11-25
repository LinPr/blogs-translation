# Loki v0.4.0 有哪些新东西

> 原文标题：What’s New in Loki v0.4.0
> 原文链接：https://grafana.com/blog/whats-new-in-loki-v0-4-0/
> 发布日期：2019-10-29

---

## 核心要点

- Loki v0.4.0 支持从日志里算指标，并对外提供 Prometheus 兼容 API：在 Grafana 里新建一个 **Prometheus** 数据源指向 `https://[your-loki-url]/loki`，就能直接做指标面板。
- 新增 `/loki/api/v1/*` 端点，用于取代已废弃的 `/api/prom/*`；换端点的原因是做 Prometheus 兼容必须改 labels 格式，属于破坏性变更。
- `/api/prom/*` 在可预见的未来仍然可用，但官方明确标记为 deprecated，建议尽早迁移。
- 该版本合入近 150 个 PR，同时补齐了 Loki 配置文档与 HTTP API 文档（贡献者 Robert Fratto）。
- 项目正逼近 v1.0.0：性能与稳定性表现良好，且本轮 API 改动之后官方不再预期有大的接口变化。

## 导读

这篇是 Loki v0.4.0 的发布说明，回答的是「这个版本里有什么值得马上升级的东西」。答案是一个能力上的跨越：Loki 不再只能「查日志原文」，而是能用 `sum`、`rate`、`topk` 这类 PromQL 风格的函数从日志里算出时间序列，并通过一个 Prometheus 兼容接口暴露出去——这意味着 Loki 可以直接复用 Grafana 的指标面板和告警生态。文章同时交代了 API 端点更替的原因与迁移建议，以及项目距离 v1.0.0 还有多远。读完你能拿到升级动作（换数据源 URL、迁 `/loki/api/v1/*`）和版本定位。

---

## v0.4.0 已发布！

> 更频繁的发布！我们持续推进 Loki 走向首个 GA 版本，为了配合这个过程，接下来会以两周一版到一周一版为目标，视改动而定。 —— Ed Welch 2019-08-12

是我搞错了，上一篇里显然有个笔误，我说 *bi-weekly*（每两周）的时候，其实想说的是 *bi-monthly*（每两月）。；）

不过好消息是，这个项目一直很忙，Loki v0.4.0 里有一些非常令人兴奋的新特性！

## 从日志里查指标

从 v0.4.0 开始，Loki 支持从日志计算指标，并提供一个 Prometheus 兼容的 API！你现在可以直接用日志做指标面板：

要在 Grafana 里立刻用上这个能力，新建一个 **Prometheus** 数据源，把它指向 `https://[your-loki-url]/loki`。然后就能像上面那个例子一样创建指标面板和 dashboard。

Grafana 那边也在积极开发，目标是让这类指标风格的查询能直接打在 Loki 数据源上，所以请留意后续的 Grafana 版本！

关于从日志查指标的更多信息，[看文档](https://github.com/grafana/loki/blob/v0.4.0/docs/logql.md#counting-logs)，在那里你能学到如何对日志使用 `sum`、`rate`、`topk` 以及许多其他 PromQL 风格的查询。

下图示意这条查询链路：

{{< figure src="/images/posts/grafana/285-whats-new-in-loki-v0-4-0/01-flow.svg" caption="Loki 只索引标签、不索引正文，因此「算指标」是在查询期对选中的 log stream 做聚合；v0.4.0 把它包装成 Prometheus 兼容接口，于是 Grafana 侧可以完全复用已有的指标面板与告警。" >}}

> 💡 **译注**：Loki 的「从日志算指标」和 Prometheus 的 recording rule 不是一回事。Prometheus 是**写入时**就把序列算好存下来；Loki v0.4.0 是**查询时**对匹配到的日志行做聚合，代价落在查询期。所以日志量越大、时间范围越宽，指标查询越慢，这也解释了后来 Loki 为什么要做查询分片与结果缓存。

## 文档

说到文档！Robert Fratto 花了很多时间改进 [Loki 文档](https://github.com/grafana/loki/tree/master/docs)，其中包括此前急需的 [Loki 配置](https://github.com/grafana/loki/blob/v0.4.0/docs/configuration/README.md)和 [HTTP API](https://github.com/grafana/loki/blob/v0.4.0/docs/api.md) 章节。

## 新 API

继续我优秀的段落衔接……如果你去看 [HTTP API](https://github.com/grafana/loki/blob/v0.4.0/docs/api.md) 文档，会看到新的 `/loki/api/v1/*` 端点。它们最终会取代已废弃的 `/api/prom/*` 端点。

我们决定启用一套新端点，是因为要做 Prometheus 兼容的 API 就必须引入破坏性变更（具体来说，现有 API 里的 labels 格式为了兼容 [Prometheus](/oss/prometheus/?pg=whats-new-in-loki-v0-4-0&plcmt=in-text) 必须改）。我们也想顺带把 API 的路径和 JSON 模型整理一遍。

在可预见的未来，`/api/prom/*` 端点会继续按今天的样子工作。不过你应该把它们视为已废弃，尽快开始迁移到 `/loki/api/v1/*`。

## 还有什么？

这个版本合入了将近 150 个 PR。欢迎查看 [CHANGELOG](https://github.com/grafana/loki/blob/v0.4.0/CHANGELOG.md#040-2019-10-24) 获取完整列表。

## 接下来

Loki 正一步步逼近 v1.0.0。性能和稳定性对我们来说表现良好，而且经过这最后一轮 API 改动，我们不再预期未来会有太多接口变化。

我们正在制定 roadmap 并给 issue 排优先级。如果你想要某些特性，去 GitHub 提 issue，或者给已有的 issue 点个赞。

不过眼下，希望你喜欢 Loki v0.4.0！

## 总结

- 升级动作有两件：Grafana 侧新建 Prometheus 数据源指向 `https://<loki-url>/loki`；调用方把 `/api/prom/*` 迁到 `/loki/api/v1/*`。
- 兼容性边界：旧端点短期不删，只是标记 deprecated；但 labels 格式的破坏性变更已经发生，自己写客户端解析 JSON 的代码要检查。
- 「日志算指标」的能力边界在查询期聚合——适合低频、窄时间窗的聚合指标，不适合当高频 recording rule 用。
- 这个版本号仍是 0.4.0，离 1.0.0 还有距离；生产使用要接受后续接口与配置字段仍可能变动。
