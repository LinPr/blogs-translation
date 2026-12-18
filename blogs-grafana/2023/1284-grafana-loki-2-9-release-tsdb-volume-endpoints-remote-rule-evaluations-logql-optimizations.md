# Grafana Loki 2.9 发布：TSDB volume 端点、远程规则评估、LogQL 优化

> 原文标题：Grafana Loki 2.9 release: TSDB volume endpoints, remote rule evaluations, LogQL optimizations
> 原文链接：https://grafana.com/blog/grafana-loki-2-9-release-tsdb-volume-endpoints-remote-rule-evaluations-logql-optimizations/
> 发布日期：2023-09-08

---


## 核心要点

- Loki 团队很高兴宣布 Grafana Loki 2.9 正式发布！
- 本次发布与 Grafana Enterprise Logs（GEL）1.8 同步，因此本文讨论的所有功能在 Loki 2.9 和 GEL 1.8 中均可使用
- 为简洁起见，下文统一称 Loki 2.9
- 在 Loki 2.9 中，rulers 可以把查询发给 query-frontend 组件，由后者把查询并行分发到所有 querier 上执行
- %3Aquality(90)%2F&w=3840&q=75)

## 导读

Loki 团队很高兴宣布 [Grafana Loki 2.9](https://github.com/grafana/loki/releases/tag/v2.9.0) 正式发布！本次发布中，我们新增了若干 TSDB 端点，帮助你更好地理解日志量；引入了查询语言优化，让解析性能更好；还重组了文档结构，使其更易用。（全文分 5 个小节展开。）

---

本次发布与 Grafana Enterprise Logs（GEL）1.8 同步，因此本文讨论的所有功能在 Loki 2.9 和 GEL 1.8 中均可使用。为简洁起见，下文统一称 Loki 2.9。

让我们来看看这次发布最重要的几个亮点！

## 用 TSDB 端点洞察数据量

我们曾[详细讨论过](https://grafana.com/blog/2022/12/01/grafana-loki-2-7-release/?pg=blog&plcmt=body-txt) TSDB 索引，以及它在资源利用率、查询性能和成本节省方面带来的好处。但对于它解锁的额外能力，我们谈得不多 —— 今天就来补上这一课！

在索引重设计的工作中，我们也着手构建一套「只查索引」的 API，能以低延迟回答你关于日志的任何问题。我们最初要解决的使用场景是：

- **数据量分析。**「帮我搞清楚这些日志是从哪来的。」
- **日志探索。**「帮我更快地导航到相关日志。」

为此我们新增了 `/volume` 与 `/volume_range` 端点，让你可以查询索引中标签与标签值组合的数据量信息！来看几个例子。

> 💡 **译注**：Loki 的 chunk 存储只放压缩后的日志正文，而标签、各标签组合的条数与字节数全在 TSDB 索引里；volume 端点因此只扫索引、不解压任何 chunk，查询成本与日志总量脱钩，只随标签基数增长。这也解释了它为什么能在几秒内回答「哪个团队日志最多」——换成 `sum by (team) (count_over_time(...))` 这类 LogQL，就必须把匹配到的日志正文全部读出来。

假设你的环境里有 `alpha`、`beta`、`gamma` 三个团队，你想知道 `alpha` 团队过去两周发送了多少日志量。可以调用 `/volume` 端点，并把 `query` 参数指定为 `{team="alpha"}`：


```
```
curl -G http://127.0.0.1:3100/loki/api/v1/index/volume?query={team="alpha"}&start=1693540800&end=1694750400
```

你会得到一个 Prometheus 格式的时序响应，类似下面这样：

{
  "status": "success",
  "data": {
    "resultType": "vector",
    "result": [
      {
        "metric": {
          "team": "alpha",
        },
        "value": [
          1693932712.003,
          "14928180160"
        ]
      }
    ]
  }
}
____
```

注意 `query parameter` 恰好就是一个合法的 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt) 参数 —— 这很贴心！

这个能力还可以扩展。假设你想看**每个** team 标签各自的量，可以把 query 参数改成：


```
{team=~".+"}
```

再进一步，假设你想通过过滤器看到不同的标签组合，比如想知道每个「team」标签在 `prod` 环境下的数据量。query 参数就是：


```
{team=~".+", env="prod"}
```

你可以按需用不同方式切分、组合这些参数 —— 哪些服务日志最多、多少日志带 debug 标签，等等。值得注意的是还有一个时序端点（`/volume_range`），加上 `step` 参数就能看到这些数据随时间的变化。

请查阅[我们的文档](https://grafana.com/docs/loki/next/reference/api/?pg=blog&plcmt=body-txt)了解这些 TSDB volume 端点的工作方式，并自行试用。我们很期待继续扩展这些 API，并在未来基于它们提供围绕日志探索、成本管理等场景的全新精选体验！

下图示意 volume 类端点的请求路径：

```
  curl / LogQL 查询
  ┌────────────────────┐        ┌──────────────┐       ┌─────────────┐
  │ {team="alpha"}     │───────▶│  query       │──────▶│  TSDB index │
  │ /volume            │        │  frontend    │       │  (只读索引) │
  │ /volume_range      │        └──────────────┘       └─────────────┘
  └────────────────────┘                                      │
                                                              ▼
                                                     仅访问索引，不读 chunk
                                                     因此延迟极低
```

关键在于这类查询只触碰索引、不读取日志内容，因此即使数据量很大也能快速返回。

## 用远程规则评估提升 ruler 可靠性

现在，告警规则与 recording rule 可以利用 Loki 查询引擎的并行能力与速度来评估了。此前，规则是在 Loki 的 `ruler` 组件上以单线程方式评估的。如果某条规则的执行时间超过 group interval，或者待评估的规则数量很大，就可能出现漏评估 —— 进而导致告警没被发出、recording rule 产生的指标出现缺口。

在 Loki 2.9 中，`rulers` 可以把查询发给 query-frontend 组件，由后者把查询并行分发到所有 querier 上执行。详见[这里](https://grafana.com/docs/loki/latest/lids/0002-remoteruleevaluation/?pg=blog&plcmt=body-txt)。

下图对比两种评估方式：

```
  旧方式（单线程）                     新方式（远程评估）
  ┌──────────────┐                    ┌──────────────┐
  │    ruler     │                    │    ruler     │
  │  逐条规则串行│                    └──────┬───────┘
  │  执行        │                           │ query
  └──────────────┘                           ▼
                                      ┌──────────────┐
                                      │query-frontend│
                                      └──────┬───────┘
                                             │ 并行分发
                              ┌──────────────┼──────────────┐
                              ▼              ▼              ▼
                          querier-1      querier-2      querier-3
```

把执行下推到 query-frontend 后，规则评估从串行变为并行，长耗时规则不再挤占后续规则的评估窗口。

## 重组文档，助你更快上手探索

我们重新组织了文档结构，让你更容易导航到需要的信息。新的命名约定更贴合你使用 Loki 时实际执行的操作。值得一提的是，我们也把结构对齐到姊妹团队 [Grafana Mimir](https://grafana.com/docs/mimir/latest/?pg=blog&plcmt=body-txt) 与 [Grafana Tempo](https://grafana.com/docs/tempo/latest/?pg=blog&plcmt=body-txt) 的组织方式。

%3Aquality(90)%2F&w=3840&q=75)

我们很想听听你的看法！同时也很期待接下来的工作 —— 我们会继续改进并刷新内容本身。

## 更多亮点

除上面讨论的内容外，还有几项 Loki 2.9 的更新值得指出：

- **查询性能提升。**我们加入了 LogQL 优化，加速行解析与正则解析。
- **索引多存储支持。**现在可以通过配置新的 period config，使用一个新的存储桶（同一云厂商或其他云厂商均可）。
- **支持 IBM Cloud Object Storage。**这来自社区贡献 —— 感谢 @athira_vargese！

其余值得注意的改进请查看 Loki 2.9 [release notes](https://grafana.com/docs/loki/latest/release-notes/v2-9/?pg=blog&plcmt=body-txt)。

## 现在就试试 Loki 2.9！

完整变更列表请查阅我们的 CHANGELOG。如果你准备升级到 Loki 2.9，请先阅读[升级指南](https://grafana.com/docs/loki/latest/upgrading/?pg=grafana-loki-2-9-release-tsdb-volume-endpoints-remote-rule-evaluations-logql-optimizations&plcmt=in-text)以确保正确操作。

如果你在用 Grafana Enterprise Logs，也请查看 GEL 1.8 的[release notes](https://grafana.com/docs/enterprise-logs/latest/release-notes/v1-8/?pg=blog&plcmt=body-txt) 与[文档](https://grafana.com/docs/enterprise-logs/v1.8.x/?pg=blog&plcmt=body-txt) —— GEL 1.8 基于 Loki 2.9，因此你可以享受上游 OSS 项目的全部改进！

感谢我们的用户与贡献者社区，是你们让 Loki 成为一个成功的项目。欢迎到 [Slack](https://slack.grafana.com/?pg=grafana-loki-2-9-release-tsdb-volume-endpoints-remote-rule-evaluations-logql-optimizations&plcmt=in-text) 或我们的[月度社区会议](https://docs.google.com/document/d/1MNjiHQxwFukm2J4NJRWyRgRIiK7VpokYyATzJ5ce-O8/edit?usp=sharing)来聊聊你对 Loki 2.9 的看法。

*如果你还没用上 Grafana Cloud —— 开始做可观测性最省事的方式 —— 现在就可以[注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，享受不限量的 metrics、logs、traces 和用户数、长期保留，以及全部 Enterprise 插件。*

---

## 总结

**关键结论**

- Loki 团队很高兴宣布 Grafana Loki 2.9 正式发布！
- 本次发布与 Grafana Enterprise Logs（GEL）1.8 同步，因此本文讨论的所有功能在 Loki 2.9 和 GEL 1.8 中均可使用
- 为简洁起见，下文统一称 Loki 2.9

**行文脉络**

- 用 TSDB 端点洞察数据量
- 用远程规则评估提升 ruler 可靠性
- 重组文档，助你更快上手探索
- 更多亮点
- 现在就试试 Loki 2.9！

*（本段由正文结构与核心要点自动整理。）*
