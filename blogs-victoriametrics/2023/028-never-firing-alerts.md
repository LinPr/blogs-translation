# 永不触发的告警：它们是什么，以及如何处理

> 原文标题：Never-firing alerts: What they are and how to deal with them
> 原文链接：https://victoriametrics.com/blog/never-firing-alerts/
> 发布日期：2023-05-19

---


## 核心要点

- expr: increase(http_errors_total[5m]) 0 在该指标最近有增长时触发
- vmalert 并不理解 http_errors_total 与 increase(http_errors_total[5m]) 0 之间的区别
- 如果我们把表达式换成一个我们基本不可能满足的条件，比如 expr: increase(http_errors_total[5m]) 10000，那么我们会得到空响应
- 从 v1.90 起，VictoriaMetrics 在读取查询的响应中额外返回一个对象
- 因此如果你得到 seriesFetched: 0，它实际上意味着该表达式没有匹配到任何一条 time series

## 导读

告警是拥有监控系统的主要原因之一。在不高兴的用户或客户找上门之前就得知问题，永远更好。为此，工程师会构建日夜不停检查某些条件的系统。当系统检测到异常时——它触发告警。（全文分 6 个小节展开。）

---

监控可能**坏掉**，所以工程师让它**可靠**。

监控可能被**压垮**，所以工程师让它**可扩展**。

但如果监控只是被错误地指示了呢？如果它检查的是一个错误的条件呢？这就是监控领域所说的「永不触发的告警」（never-firing alerts）。本文探讨它们是什么、意味着什么，以及如何处理。

---

## 告警规则

VictoriaMetrics 的告警思路与 Prometheus 非常相似。区别在于 [ruler](https://github.com/prometheus/compliance/blob/main/alert_generator/specification.md) 并非内建于数据库，而是一个独立服务——[vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/)：

[](https://victoriametrics.com/blog/never-firing-alerts/vmalert.webp)vmalert 作为 VictoriaMetrics 的外部 Ruler

vmalert 接受与 Prometheus 相同格式的规则配置。例如，一个简单的告警规则定义看起来如下：

```
  - alert: TooManyErrors
    expr: increase(http_errors_total[5m]) > 0
```

规则求值的逻辑非常简单：

1. 如果字段 `expr` 中的表达式没有返回结果，那么告警条件未满足，不会触发任何告警；
2. 如果字段 `expr` 中的表达式返回了结果，那么为每个返回的 time series 触发一个告警。

例如：

- `expr: http_errors_total` 只要数据库里至少存在 `http_errors_total` 这个指标就会触发告警。
- `expr: increase(http_errors_total[5m]) > 0` 在该指标最近有增长时触发。
- `expr: increase(http_errors_total[5m]) > 10` 仅在 `http_errors_total` 至少增长了 10 时才触发。

vmalert 并不理解 `http_errors_total` 与 `increase(http_errors_total[5m]) > 0` 之间的区别。它们只是它需要通过 [query API](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#query-data) 求值并检查是否返回响应的表达式。仅此而已。

query API 的响应格式如下：

```
{
  "status": "success",
  "data": {
    "result": [
      {
        "metric": {<labels>},
        "value": [<timestamp>, "<value>"]
      },
      ...
    ]
  }
}
```

如果我们把表达式换成一个我们基本不可能满足的条件，比如 `expr: increase(http_errors_total[5m]) > 10000`，那么我们会得到空响应：

```
{
  "status": "success",
  "data": {
    "result": []
  }
}
```

对 vmalert（以及 Prometheus）来说，得到空响应意味着条件未满足。因此无需触发任何告警。但问题在于，我们无法区分究竟是「因为没达到某个阈值而得到空响应」，还是「因为根本没有抓取 `http_errors_total` 所以这个指标不存在」，还是「我们在指标名里打错了字」。

这类错误非常隐蔽且危险。用户可能以为没收到告警是因为一切**正常**。而实际上，告警规则里只是一个拼写错误，它将永远不会触发。

> 💡 **译注**：这里的关键是「空结果」的语义有二义性。PromQL/MetricsQL 的表达式中存在两类过滤：一类是 **series selector**（如 `http_errors_total`），它决定「读哪些 series」；另一类是**比较运算符**（如 `> 10000`），它决定「哪些 series 的值达到条件」。两者都可能导致结果为空，但含义完全不同——前者为空说明**规则写错了**（指标名不存在），后者为空才是**正常的健康状态**。`seriesFetched` 字段的价值就在于把这个二义性拆开：它记录的是「比较运算之前从存储里读到了多少条 series」，从而能区分这两种空。

## 如何校验告警规则里的拼写错误？

Prometheus 或 vmalert 可以检查语法正确性，但它们无法发现指标名里的拼写错误。用户可以手动验证查询是否正确、是否没有拼错。但这是一次性动作。如果某个指标在应用的新版本中不复存在了——如何验证？

来自 Cloudflare 的 [Lukasz Mierzwa](https://blog.cloudflare.com/author/lukasz/) 发表了一篇非常详细的[博客文章](https://blog.cloudflare.com/monitoring-our-monitoring/)，进一步阐述这个问题。我很喜欢读它！Lukasz 建议使用 [pint](https://github.com/cloudflare/pint)——一个由 Cloudflare 开发的开源工具，用来对规则做额外校验。例如，pint 能理解 `increase(http_errors_total[5m]) > 10000` 这个表达式，并通过只求值 `increase(http_errors_total[5m])` 来做额外检查，看它是否至少返回了东西。

这是个好方案，如果你认真对待告警规则，我推荐看看 pint。但 pint 是一个额外工具，你需要安装并集成到 CI/CD 流水线才能获得这种额外校验。能否更简单一些？

## 永不触发的告警

从 [v1.90](https://docs.victoriametrics.com/victoriametrics/changelog/#v1900) 起，VictoriaMetrics 在读取查询的响应中额外返回一个对象：

```
"stats": {"seriesFetched": "42"}
```

`stats` 对象包含一个字段 `seriesFetched`，其值是应用比较运算符之前从存储中读取到的 time series 数量。因此如果你得到 `seriesFetched: 0`，它实际上意味着该表达式没有匹配到任何一条 time series。如果它是 `> 0` 但你仍得到空响应——那么是匹配到的 time series 被比较运算符过滤掉了。

从 [v1.91](https://docs.victoriametrics.com/victoriametrics/changelog/#v1910) 起，vmalert 可以[读取并理解](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/4039) VictoriaMetrics 响应中的这个新字段。基于它，vmalert 暴露了一个新指标 `vmalert_alerting_rules_last_evaluation_series_fetched`，显示上次求值时读取了多少条 time series。下面的表达式会返回那些很可能包含拼写错误或 time series selector 写错的告警规则：

```
max(vmalert_alerting_rules_last_evaluation_series_fetched) by(group, alertname) ==0
```

在求值时没有匹配任何 series 的告警规则，会在 vmalert web UI 中被高亮显示：

[](https://victoriametrics.com/blog/never-firing-alerts/vmalert-ui.webp)vmalert 显示未匹配任何 time series 的告警规则

下图示意判定一条告警规则是否「永不触发」的流程：

```
   vmalert 定期求值 expr
            │
            ▼
   ┌──────────────────────────────────────┐
   │ query API 返回 stats.seriesFetched   │
   └──────────────┬───────────────────────┘
                  │
        ┌─────────┴──────────┐
        ▼                    ▼
  seriesFetched == 0    seriesFetched > 0
        │                    │
        ▼                    ▼
  ┌───────────────┐    ┌──────────────────────────┐
  │ 指标名不存在  │    │ 是否返回了 result[] ？   │
  │ 或 selector   │    └──────────┬───────────────┘
  │ 写错          │      ┌────────┴────────┐
  │               │      ▼                 ▼
  │ ⚠ 永不触发    │  result 为空      result 非空
  │   → 规则有 bug│      │                 │
  └───────────────┘      ▼                 ▼
                  ┌───────────────┐  ┌──────────────┐
                  │ 比较运算符把  │  │ 条件成立     │
                  │ 全部过滤掉了  │  │ → 正常告警   │
                  │ 健康状态 ✓    │  └──────────────┘
                  └───────────────┘
```

## Recording rules

相比告警规则，失效的 recording rules 要容易发现得多。因为 recording rules 本来就应当无条件地持续产出数据 sample。要找出没有产出任何数据的 recording rules，运行以下查询：

```
sum(vmalert_recording_rules_last_evaluation_samples) by(group, recording) < 1
```

*你可以在[这里](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/7ea2531db0bdc3e68d2503f665f6c487a1f3cd29/deployment/docker/alerts-vmalert.yml#L42-L52)找到[这条](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/master/deployment/docker/rules/alerts-vmalert.yml)以及许多其他有用的告警规则。*

## 误报

检测永不触发的告警帮助我们发现了内部基础设施中配置不当的告警规则。不过，我们也遇到了一些误报。例如，我们用 [ArgoCD](https://github.com/argoproj/argo-cd) 做 CI/CD，并使用了一些[推荐告警规则](https://samber.github.io/awesome-prometheus-alerts/rules.html#argocd-1)，如下所示：

```
- alert: ArgoCDAppNotSynced
  expr: argocd_app_info{sync_status!="Synced"} > 0
```

这条告警规则会被 vmalert 标记为永不触发，因为改变 `argocd_app_info` 指标的 `sync_status` label 意味着上一种状态的指标会被删除。这会导致短命的 time series，被认为是[监控中的反模式](https://github.com/argoproj/argo-cd/issues/3549)。正因如此，上述告警规则在 `sync_status` 不再为 `Synced` 之前匹配不到任何 series。

## 结论

永不触发的告警在现代监控中是真实存在的问题。在复制粘贴告警规则时，或在部署带有指标名 breaking change 的新版本软件时，都很容易犯错。这类隐蔽错误直到为时已晚才会暴露。我们希望 vmalert 能帮助用户更快地识别这类问题。在新的 [v1.91](https://docs.victoriametrics.com/victoriametrics/changelog/#v1910) 里试试吧！

---

## 总结

**关键结论**

- expr: increase(http_errors_total[5m]) 0 在该指标最近有增长时触发
- vmalert 并不理解 http_errors_total 与 increase(http_errors_total[5m]) 0 之间的区别
- 如果我们把表达式换成一个我们基本不可能满足的条件，比如 expr: increase(http_errors_total[5m]) 10000，那么我们会得到空响应

**行文脉络**

- 告警规则
- 如何校验告警规则里的拼写错误？
- 永不触发的告警
- Recording rules
- 误报
- 结论

*（本段由正文结构与核心要点自动整理。）*
