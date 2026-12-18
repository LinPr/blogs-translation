# 告警最佳实践

> 原文标题：Alerting Best Practices
> 原文链接：https://victoriametrics.com/blog/alerting-best-practices/
> 发布日期：2025-08-22

---


## 核心要点

- 例如，一条像 config_reload_error == 1 这样的简单规则，只会在 5 分钟窗口内查找数据点（由 -datasource.queryStep 控制）
- 这种情况下，可以全局延长 lookbehind window，设置 -datasource.queryStep=15m（始终回看 15 分钟），或者修改查询以覆盖超过 5 分钟
- 如果 http_request_errors_total 的 scrape_interval 是 1 分钟，那么这个表达式毫无意义，因为计算 rate 至少需要捕获2 个数据点
- 一个很好的经验法则是把 lookbehind window 设为至少 4 倍 scrape 间隔
- 但如果饱和持续超过 15 分钟，那很可能表示存在一个不会自行解决的真正问题

## 导读

一条触发的告警就像有人按响你的门铃——它要求你立刻关注，打断你正在做的任何事。 它需要专注和快速响应。（全文分 7 个小节展开。）

---

一条触发的告警就像有人按响你的门铃——它要求你立刻关注，打断你正在做的任何事。
它需要专注和快速响应。

但想象一下住在一间门铃永不停歇的公寓里。你可以塞耳塞挡住噪音，
但这只是掩盖问题——并没有解决它。

另一方面，把门铃整个拆掉也不是办法。你仍然想知道外卖或快递什么时候到。

一个永远沉默或永远响个不停的门铃同样没用。
目标在于找到正确的平衡——区分什么是真正重要的，什么不是。

## **每条告警都应该是可行动的**

如果你收到告警通知却总是忽略它们，那这些告警一开始就不该被触发。何必费心设一个「陷阱」，等它触发时又视而不见？

作为工程师，我们并不感激自动告警所做的工作。它不知疲倦地日日夜夜检查我们要求它检查的条件。结果我们反而因为它发来通知而恼火。

想象你请一位同事监控一台服务器，出问题就告诉你。你给出了清晰的指示，而当他照做时——你却不理他。这位同事的热情维持不了多久。

所以，如果你发现自己淹没在告警里，或者干脆对它们麻木了，这本身就是一个信号：有些东西需要改变。**是时候采取行动了。**

请阅读 [Phuong Le](https://victoriametrics.com/authors/phuong-le/) 写的这篇出色文章 [Prometheus Alerting 101: Rules, Recording Rules, and Alertmanager](https://victoriametrics.com/blog/alerting-recording-rules-alertmanager/)，了解 VictoriaMetrics 生态中告警的基础知识。
本文余下部分将专注于改善告警体验的实用技巧。

> 💡 **译注**：vmalert 的告警规则由 `alert`、`expr`、`for`、`keep_firing_for`、`labels`、`annotations` 六个主要字段构成。理解这些字段之间的相互作用是本文的核心：`for` 控制「持续多久才触发」，`keep_firing_for` 控制「多久后才恢复」，而 `expr` 的 lookbehind window 又决定了「能看见多久的数据」。三者配错，就会出现「永远触发」「来回抖动」或「漏报」这三类典型问题。

## **定义告警规则**

告警规则由多个字段组成。我们从最重要的几个开始：

这里我们定义了告警 `RemoteWriteConnectionIsSaturated`，它应该在我们 metrics 采集器无法足够快地推送数据时通知我们。

告警规则的名字应当具有描述性，因为这是 on-call 工程师看到的第一样东西。
它应当在工程师读到告警消息其余部分之前，就一眼传达出问题的基本理解。

### **规则表达式**

一条规则的 `expr` 应满足以下标准：

1. **它必须描述一个确实需要 on-call 工程师采取行动的问题状态。**
   用真实数据测试该表达式，看它是否能「抓住」那个问题状态。
2. **验证该表达式在不止一种情况下都能给出预期结果。**
   在更长的时间区间上试，应用到不同环境中试。
3. **确保该表达式返回你真正需要的 labels。**
   例如，如果你并不关心具体哪个 pod 出现连接问题，那就改写查询表达式，用 `max(...) by(job) > 0.9` 包一层，让告警按 job 聚合。当同一个 `job` 下有多个 pod 受影响时，这种做法有助于减少告警噪声。

用户在配置告警规则时会犯一堆[常见错误](https://docs.victoriametrics.com/victoriametrics/vmalert/#common-mistakes)。但我们想特别强调 lookbehind window（回看窗口）的重要性。

vmalert 对规则执行[即时查询（instant query）](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#instant-query)。即时查询在取数据点时，VictoriaMetrics 向前回看的范围是有限的。例如，一条像 `config_reload_error == 1` 这样的简单规则，只会在 5 分钟窗口内查找数据点（由 `-datasource.queryStep` 控制）。所以如果 `config_reload_error` 的 scrape 间隔 `>= 5 分钟`，这个查询就可能错过有效数据并产生漏报（false negative），因为预期的数据点可能恰好落在查询回看窗口之外。

这种情况下，可以全局延长 lookbehind window，设置 `-datasource.queryStep=15m`（始终回看 15 分钟），或者修改查询以覆盖超过 5 分钟：

注意：即使 scrape_interval <= 5 分钟，你也应始终考虑数据投递延迟的可能性。关于数据延迟的更多细节见[这里](https://docs.victoriametrics.com/victoriametrics/vmalert/#data-delay)。

同样的问题也适用于回看窗口过短的[rollup 函数](https://docs.victoriametrics.com/victoriametrics/metricsql/#rollup-functions)，例如 `rate(http_request_errors_total[1m])`。如果 `http_request_errors_total` 的 scrape_interval 是 `1 分钟`，那么这个表达式毫无意义，因为计算 rate 至少需要捕获**2 个数据点**。

一个很好的经验法则是把 lookbehind window 设为至少 **4 倍 scrape 间隔**。这有助于保证准确性，并容纳潜在延迟或漏掉的 scrape。

下图示意 lookbehind window、scrape 间隔与 rollup 计算所需数据点的关系：

```
    时间轴 →
    ├──────┼──────┼──────┼──────┼──────┼──────┼──────┤
    ●      ●      ●      ●      ●      ●      ●   采样点（scrape_interval = 1m）
    │◀───── rate(...[1m]) ─────▶│
    │            只有 2 个点，勉强可算 rate
    │
    │◀───────────── [5m] 窗口 ─────────────▶│
    │            至少需要 2 个点，安全
    │
    └─ 推荐：窗口 ≥ 4 × scrape_interval，兼顾延迟与漏采
```

### **for 参数**

`for` 参数定义 `expr` 对某条 time series 持续返回数据多久之后，告警才真正触发。它的主要目的是防止短期或瞬时问题导致的[告警抖动（flapping）](https://docs.victoriametrics.com/victoriametrics/vmalert/#flapping-alerts)。

例如，当远端目标正在重启时，vmagent 连接暂时饱和是正常的。但如果饱和持续超过 15 分钟，那很可能表示存在一个不会自行解决的真正问题。

`for` 参数是减少噪声告警最有效的工具之一。有些 metric——比如 CPU 使用率——天生尖峰明显、容易出现短暂高值。通过增加 `for` 时长，你可以过滤掉这些无害尖峰，专注于持续性问题。例如，它能帮你区分一个偶尔处理重负载的 CPU 和一个长时间持续饱和的 CPU。

注意：`for` 时长越长，告警触发所需时间越久。有些告警太重要，等不了 15 或 30 分钟。选择合适的 `for` 值需要你对自己监控的信号有良好理解——它的行为方式，以及出问题时你需要多快反应。

`for` 参数还与 lookbehind window 相关。例如，`increase(http_request_errors_total[5m])` 统计的是**过去 5 分钟**内的错误数。只要这期间有哪怕一次增长，该表达式就会在整个 5 分钟窗口内求值为真，因为那个数据点始终在区间内。

这种情况下，设 `for: 5m` 没多大价值，因为告警很可能本来就会至少活跃那么久。要让 `for` 在这种情况下有意义，应设一个大于 lookbehind window 的值。比如使用 `[5m]` 时设 `for: 10m`，确保你捕获的是持续性状况，而不只是单个事件。

### **keep_firing_for 参数**

与 `for` 参数相反的是 `keep_firing_for`。这个设置通过让告警在指定时长内保持活跃来延迟告警的解除，即使 `expr` 已经不再返回结果。

默认情况下，vmalert 会等满 `for` 间隔才触发告警。然而，它只需要**一次空求值**就会解除告警。这会导致在短暂数据缺口或缺失 sample 的情况下，告警解除得过快。例如，一条 CPU 使用率告警规则的指标已经足够超过阈值，开始触发：

现在想象 CPU 使用率每 30 分钟就轻微掉到阈值以下一次——刚好足以解除告警。
几分钟后它又升回阈值以上，触发一条新告警。

这导致不必要的告警噪声和持续抖动。通过设置 `keep_firing_for` 间隔，你可以平滑掉这些波动，避免对同一个底层问题重复通知。

下图示意 `for` 与 `keep_firing_for` 如何共同塑造告警状态机：

```
   expr 结果   ────┐          ┌──────────────┐
   为真          │          │              │
   为假      ────┘          └──────────────┘
                 │◀── for ──▶│◀─ firing ──▶│◀─ keep_firing_for ─▶│
                 │           │             │                     │
   状态        Pending ─────▶ Firing ─────────────────────────▶ Inactive
                 │                         ▲
                 │  短暂掉到阈值下           │  keep_firing_for 期间
                 └─────────────────────────┘  仍保持 Firing，不重复通知
```

### **Labels**

Labels 是附加在规则生成的每条告警上的元数据。它们有两个主要用途：

1. **分类**——labels 帮助对告警分类（例如按 severity、team 或 environment），使其能被正确路由到合适的目标或 on-call 轮值。
2. **信息补充**——labels 可以添加原始 metric 中没有的额外上下文，例如静态标识符或对下游处理有用的 tag。

对告警通知进行分类对[路由](https://prometheus.io/docs/alerting/latest/configuration/#label-matchers)很有用。例如，按告警的 `severity` label 路由，会把 `warning` 类型的告警通知给 on-call 人员，而 `critical` 类型的告警则会通知工程经理，说明正在发生异常情况。

另一个例子是按部门路由。拥有 `team: platform` 和 `team: engineering` 这样的 labels，可以把应用相关的告警发给开发者，而平台相关的告警发给平台工程师。

在把同一套告警规则部署到多个环境时，用额外信息丰富告警尤其有用。例如，如果一条告警规则运行在 EMEA 区域，你可以附加 `region="EMEA"` 这样的 label。
这让 on-call 工程师能立刻识别哪个区域受影响，而不用深挖 metric 数据。

注意：常见错误之一是把 label 值设成动态变化的东西，比如 `$value`。
由于 `$value` 在每次规则求值时都会变化，它会改变告警的 label 集合，从而重置 `for` 时长。

### **Annotations**

Annotations 是提供更多告警上下文或链接到有用资源的绝佳方式。

在上面的示例中，`summary` 和 `description` 两个 annotation 相当于一份简化版的 runbook。
之所以用 annotations 而不是 labels 承载这些信息，是因为 annotations **不会**存储到 VictoriaMetrics 中。
它们只作为告警的一部分被存储，因此非常适合放详细消息、dashboard 链接，以及其他很长、难以存进 VictoriaMetrics 的字符串。

理想情况下，告警应在通知正文中直接包含清晰、可行动的指示，这样工程师不必去查外部 runbook。如果你能简要说明如何响应某条告警，就把这份指引写进 annotations。

另一个好例子是 `dashboard` annotation。它包含指向 VictoriaMetrics Grafana dashboard 上某个具体 panel 的链接。
点击它会直接把 on-call 工程师带到问题的可视化概览，展示历史上下文、相关 metrics 和其他有助于更有效诊断和解决问题的信号。

如你所见，我们大量使用 [templating](https://docs.victoriametrics.com/victoriametrics/vmalert/#templating) 来为每条告警通知丰富个性化信息。

在 annotations 中使用 `$value` 或 `$labels` 这类模板是没问题的，因为 annotations 不参与 `for` 检查。

Annotations 还可以通过 `query()` 模板函数执行任意 MetricsQL 查询来进一步丰富：

```
annotations:
 message: |
   The configuration of the instances of the Alertmanager cluster `{{ $labels.namespace }}/{{ $labels.service }}` are out of sync.
   {{ range printf "alertmanager_config_hash{namespace=\"%s\",service=\"%s\"}" $labels.namespace $labels.service | query }}
   Configuration hash for pod {{ .Labels.pod }} is "{{ printf "%.f" .Value }}"
   {{ end }}
```

上面这个 `message` annotation 额外发起了一次查询调用，为触发的告警取回 `alertmanager_config_hash` metric，并打印在 annotation 文本中。

## **改善用户体验**

额外的信息，例如指向 Alertmanager 的链接、静默告警的链接，以及查看生成该告警的告警规则的链接，会由 vmalert 和 Alertmanager 自动添加到所有告警上。然而，这些 URL 在多数情况下需要从默认值改掉。vmalert 中的 `-external.url` 和 `-external.alert.source` 命令行 flag 会改变用户在 Alertmanager 及其发送的通知中看到的外部链接。但这些通常默认指向内部服务 URL，用户无法访问。要让这些链接更有用，应把它们配置成指向用户能访问的地址，比如 Grafana。

配置 `-external.url` 后就可以在 annotations 中使用 `$externalURL` 变量，也让跨环境共享规则更容易。例如：

```
- alert: Empty Alert Rules found
  expr: 'max(vmalert_alerting_rules_last_evaluation_series_fetched) by(group, alertname) == 0'
  annotations: 
    summary: empty alerting rules found
    description: "{{ $labels.alertname }} in {{ $labels.group }} does not match any series"
    dashboard: '{{ $externalURL }}/d/LzldHAVnz_vm/victoriametrics-vmalert-vm'
```

上面这条规则可以不做任何改动就应用到多个环境，即使各环境里 dashboard 的 URL 不同。

## **告警历史**

*「如果你想知道未来，就看看过去。」*

在告警规则求值过程中，vmalert 会以名为 **ALERTS** 和 **ALERTS_FOR_STATE** 的 time series 形式持久化[告警状态变化](https://docs.victoriametrics.com/victoriametrics/vmalert/#alerts-state-on-restarts)。借助这些 metrics，我们可以查看告警状态变化的历史。为此，我们（最初由 [Alexander Marshalov](https://github.com/amper) 提出）构建了一个[告警统计 Grafana dashboard](https://github.com/VictoriaMetrics/VictoriaMetrics/pull/9427)：

借助这个 dashboard，我们可以看到哪些告警太吵，或者哪些告警从未触发过。这两种情况都很可疑。

处理告警疲劳时，用这个 dashboard 找出最吵的告警规则，检查它们的配置以便优化。记住，**每条告警都应该是可行动的**。如果一条触发的告警没有任何可采取的行动——它就不该存在。

在[这里查看 Grafana dashboard](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/master/dashboards/alert-statistics.json)。

## 减少噪声

通常，最初的告警是为相对轻量的工作负载定义的。例如，我们为服务创建的第一条告警是这样的：

```
- alert: RequestErrorsToAPI
  expr: increase(http_request_errors_total[5m]) > 0
```

它捕获应用为客户端请求产生错误这一不希望出现的状态。

当我们只运行一两个应用副本时，这条告警非常有帮助。但当我们扩展到多个区域的数百个副本后，为每个过载副本都收到一条告警就太过分了。相反，我们可以修改表达式，只在**特定区域**出现问题时通知我们：

```
- alert: RequestErrorsToAPI
  expr: sum(increase(vm_http_request_errors_total[5m])) by(region) > 0
```

使用更新后的表达式，每个区域只会收到一条告警。所以即使区域内许多副本开始返回错误——我们也只会收到一条触发的告警。它仍然可行动，可以包含指向 dashboard 的链接来展示更详细的情况。但我们不会被过多通知淹没。

也许更好的做法是[定义 error budget](https://sre.google/workbook/implementing-slos/)，只在预算消耗过快时发送告警。这种做法假定错误在某种程度上是可接受的，并且只在承诺的服务等级目标即将被违反时才通知工程师。

有时，告警可能因为一些我们无法控制的事件开始触发：断电、数据中心故障等。
这些事件可能引发告警通知的连锁反应，因为被监控的服务依赖连通性。
一次性收到数千条告警可能让人崩溃，所以我们建议在 Alertmanager 中[配置规则抑制（inhibition）](https://prometheus.io/docs/alerting/latest/configuration/#inhibition-related-settings)。
它实际上允许基于另一组告警的存在来静音一组告警。

## **测试告警**

上面我们建议在应用前先测试告警规则表达式。但仅在 Grafana Explore 或 vmui 里运行可能说明不了问题，因为这类查询不会考虑 `for` 或 `keep_firing_for` 参数。

更好的做法是使用 [vmalert-tool](https://docs.victoriametrics.com/victoriametrics/vmalert-tool/)对规则做单元测试。编写测试能带来信心，并验证表达式的正确性。在修改规则定义时把这类测试纳入持续集成（CI）也是良好实践。

vmalert 还支持一种名为 [replay](https://docs.victoriametrics.com/victoriametrics/vmalert/#rules-backfilling) 的回填机制。
通过 replay，可以对过去的生产数据运行告警规则，看看告警会在什么时候触发、什么时候不触发。
replay 的结果可以用 `Alerts history` dashboard 验证。

## **总结**

恰当的告警是一门艺术。它的核心在于在坏情况发生之前预见它们，从而做好准备。

VictoriaMetrics 生态提供了定义、测试和监控告警流程所需的全部工具。请参考以下资源：

1. [Prometheus Alerting 101: Rules, Recording Rules, and Alertmanager](https://victoriametrics.com/blog/alerting-recording-rules-alertmanager/)
2. [VictoriaMetrics Monitoring](https://victoriametrics.com/blog/victoriametrics-monitoring/)
3. [Never-firing alerts: What are they and how to deal with them](https://victoriametrics.com/blog/never-firing-alerts/)
4. <https://docs.victoriametrics.com/victoriametrics/vmalert>
5. <https://docs.victoriametrics.com/victoriametrics/vmalert-tool/>

---

## 总结

**关键结论**

- 例如，一条像 config_reload_error == 1 这样的简单规则，只会在 5 分钟窗口内查找数据点（由 -datasource.queryStep 控制）
- 这种情况下，可以全局延长 lookbehind window，设置 -datasource.queryStep=15m（始终回看 15 分钟），或者修改查询以覆盖超过 5 分钟
- 如果 http_request_errors_total 的 scrape_interval 是 1 分钟，那么这个表达式毫无意义，因为计算 rate 至少需要捕获2 个数据点

**行文脉络**

- **每条告警都应该是可行动的**
- **定义告警规则**
- **改善用户体验**
- **告警历史**
- 减少噪声
- **测试告警**
- **总结**

*（本段由正文结构与核心要点自动整理。）*
