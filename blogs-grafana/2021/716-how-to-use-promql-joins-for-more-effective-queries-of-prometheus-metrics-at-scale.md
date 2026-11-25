# 如何用 PromQL join 高效查询大规模 Prometheus 指标

> 原文标题：How to use PromQL joins for more effective queries of Prometheus metrics at scale
> 原文链接：https://grafana.com/blog/how-to-use-promql-joins-for-more-effective-queries-of-prometheus-metrics-at-scale/
> 发布日期：2021-08-05

---

## 核心要点

- 一个客户为了给每条聚合指标补上一个 `reference_label`，生成了 18,000 个 rule group——规则数随指标数线性膨胀，维护成本失控。
- 解法是把「标签映射关系」从规则里挪出来，变成一条 info metric（`sli_info`，值恒为 1），由 textfile collector 采集进 Prometheus/Cortex。
- 真正生成指标时只用一条规则，靠 PromQL 的 `* on (labelone,labeltwo) group_left(reference_label)` 在求值时把映射标签拼到聚合序列上。
- info metric 是 Prometheus 的既有惯例：它不编码测量值，只承载高基数标签（`node_uname_info` 就是典型例子），配合 `group_left` 常被用来按维度重新聚合。
- textfile collector 让「生成静态指标」变得极轻：写一个 exposition 格式的文本文件即可，不需要开发新的 exporter 或改采集配置。
- 迁移路径是机械的：把原来生成 18,000 条规则的工具，改成生成一份指标文本文件，再把规则模板收敛成一条带 join 的表达式。

## 导读

Prometheus 里给聚合结果「贴标签」看起来是小事：`labels:` 里写一行就够了。但当指标规模到上万条、每条都要贴一个由两个已有标签拼出来的 `reference_label` 时，这行 `labels:` 就变成了 18,000 个 rule group，每次新增指标都要改规则。这篇文章给出的是一个结构性解法：把映射关系从「规则配置」搬到「一条 info metric」，让 join 在求值时完成拼接。读完你能理解 info metric 为什么存在、textfile collector 怎么把映射变成可抓取的数据、以及 `group_left` 在这个场景里到底做了什么。

---

我们最近听说，有一位客户——Prometheus 的重度用户——正为它的指标写了 18,000 条独立规则而焦头烂额，因为它的配置方式是「每生成一个指标就建一个 rule group」。面对这种指标规模，显然应该有更好、更高效的做法。

事实上我们确实想出了一个方案，本文就带你看清楚，你可能如何从中受益。

## 我们面对的现状

这个组织为每一个生成的指标都建了一个独立的 rule group。

例如：

```
groups:
  - name: slo_metric
    expr: count(api_response_latency_ms{labelone="xyz", labeltwo="abc"} > 100)
    labels:
      reference_label: xyzabc123
```

上面这条 recording rule 的来由是：客户想给指标的聚合版本加上 *reference_label*。这个 reference label 对应的是每条序列上本来就有的两个标签。眼下的问题是——如何在不改动底层序列的前提下，创建一个带有期望 reference label 的新聚合序列？

在构思替代方案时，我们考虑了以下几点：

### Info metrics

Prometheus 里的 info metric 是一种不编码测量值的指标，专门用来承载高基数的标签值。一个例子是 *node_uname_info*。

```
node_uname_info{cluster="dev-us-central-0", domainname="(none)", instance="localhost", job="default/node-exporter", machine="x86_64", namespace="default", nodename="dev-host-1", release="4.19.150+", sysname="Linux", version="#1 SMP Tue Nov 24 07:54:23 PST 2020"} 1
```

上面的指标由 node exporter 暴露，是一个 measurement 恒为 1 的 gauge。虽然这个指标单独看没什么用，但与其他指标配合时就有用了。比如，如果你想按操作系统发行版（release）来确定 CPU 空闲时间，你会用这样的查询：

```
sum by (release) (rate(node_cpu_seconds_total{mode="idle"}[5m]) * on (instance) group_left(release) node_uname_info)
```

> 💡 **译注**：`group_left(release)` 的含义是「多对一」：左侧 `node_cpu_seconds_total` 每条序列按 `instance` 去右侧找唯一匹配的 info 序列，然后把右侧的 `release` 标签复制到结果上。因为 info metric 每个 instance 只有一条、值恒为 1，乘法在数值上不改变左侧，只起到「搬运标签」的作用——这就是用 join 做标签注入的原理，也是全文方案的基础。

你接下来可能会问：怎么才能轻松创建出标签值正确的 info metric，并快速把它们抓进 Prometheus？你当然可以写一个应用来暴露想要的指标，但还有个更简单的办法：利用 *textfile_collector*。

### Textfile exporter

Prometheus Node Exporter 和 [Grafana Agent](/docs/grafana-cloud/agent/?pg=how-to-use-promql-joins-for-more-effective-queries-of-prometheus-metrics-at-scale&plcmt=in-text)都支持 [*textfile* collector](https://github.com/prometheus/node_exporter#textfile-collector)。它让 agent 能够解析并采集一个文本文件，文件内容是按 [Prometheus exposition 格式](https://prometheus.io/docs/instrumenting/exposition_formats/)书写的指标。这个能力对于快速生成「包含元数据、可供 PromQL 查询使用的静态指标」很重要。

利用上面这个能力，你可以创建包含唯一标签组合的 info metric，再在 PromQL join 查询里与其他指标配合使用。你要做的只是创建一个包含所需 info metric 的文件并暴露给 Prometheus——手写或者写脚本都可以。

关于可用来生成这类指标文件的示例脚本（供 textfile collector 采集），见 [Prometheus 社区脚本仓库](https://github.com/prometheus-community/node-exporter-textfile-collector-scripts)。

### PromQL 中的 join

PromQL 支持把两个指标 join 到一起：你可以在查询时把一条指标的标签集追加到另一条上。这在 Prometheus 的规则求值里很有用，因为它让你能通过追加来自另一个 info metric 的标签，为某条序列生成一个新的指标。

关于 join 操作符的更多信息，见 [Prometheus 查询操作符文档](https://prometheus.io/docs/prometheus/latest/querying/operators/#many-to-one-and-one-to-many-vector-matches)，也可以看看这几篇博客：

- [Left joins in PromQL](https://www.robustperception.io/left-joins-in-promql)
- [How to join Prometheus metrics by label with PromQL](https://ypereirareis.github.io/blog/2020/02/21/how-to-join-prometheus-metrics-by-label-with-promql/)

## 把方案拼起来

你可以改造那套原本生成 18,000 个 rule group 的工具，让它改为生成一个 Prometheus 指标文件，其中包含 *sli_info* 指标。这个指标将携带 seal reference 以及 sealID、checkID 和其他它恰当映射到的标签。

接下来，用 Grafana Agent 内置的 textfile collector 采集这些指标，并把它们写入 Cortex。

然后为每个指标只跑一条规则，用 PromQL join 把合适的 reference label 注入到生成的序列中。

例如，基于上面那个 rule group：

```
groups:
  - name: slo_metric
    expr: count(api_response_latency{labelone="xyz", labeltwo="abc"} > 100)
    labels:
      reference_label: xyzabc
```

你会创建下面这个 info metric 文件：

```
sli_info{labelone="xyz", labeltwo="abc", reference_label="xyzabz"} 1
```

这个文件会被 Grafana Agent 采集。然后就可以在 Cortex 里使用下面这个 rule group：

```
groups:
  - name: slo_metric
    expr: count by (reference_label) ((api_response_latency * on (labelone,labeltwo) group_left(reference_label) sli_info > 100)
```

这对所有具有这些标签名和相应映射的指标都适用。

搞定！你得到了与原有 rule group 相同的结果，只是不再需要那 18,000 条独立规则。

下图对比了两种做法，以及 `sli_info` 在链路里的位置：

{{< figure src="/images/posts/grafana/716-how-to-use-promql-joins-for-more-effective-queries-of-prometheus-metrics-at-scale/01-compare.svg"
    caption="两种「给聚合序列补标签」的做法：从「每指标一条规则」收敛为「一份映射文件 + 一条 join 规则」，规则数不再随指标数增长。" >}}

{{< figure src="/images/posts/grafana/716-how-to-use-promql-joins-for-more-effective-queries-of-prometheus-metrics-at-scale/02-info-metric-path.svg"
    caption="sli_info 的数据通路：生成脚本写出 exposition 格式文本，Grafana Agent 的 textfile collector 采集后 remote_write 到 Cortex，供带 join 的规则求值使用。" >}}

> 💡 **译注**：上面的示例表达式在原文中括号并不配平（`count by (...) ((... > 100)` 少一个右括号），照抄会报 parse error，实际使用时需要补上。另外要注意 join 的方向与匹配键：`* on (labelone,labeltwo) group_left(reference_label)` 表示以左侧的指标为主体、按两个标签去右侧找唯一一条 `sli_info`；如果 `labelone`/`labeltwo` 的组合在 info 文件里不唯一（同一组合出现多行），就会命中 `many-to-one` 匹配错误，因此生成文件时要保证这组键是去重的。

---

## 总结

- **规则数与指标数解耦**：把「映射」和「聚合」拆成两类对象后，新增一个指标不再需要新增一条 rule group，只需要在映射文件里加一行。
- **info metric 是官方惯例，不是 hack**：值恒为 1、只承载标签，正是为了让 `group_left` 做纯标签注入时不影响数值。
- **textfile collector 是低成本的注入通道**：一次写文件、Agent 自动采集，不用为静态元数据专门写 exporter；代价是它依赖文件与 Agent 同机（或共享卷）可达。
- **适用边界**：这套方案适合「映射关系相对稳定、规模大」的场景；如果映射本身需要频繁、实时地变更，重新生成文件并等待下一轮 scrape 的延迟要算进去。
- **容易踩的坑**：join 键必须在 info 侧唯一，否则 `many-to-one` 报错；`group_left` 列出的标签必须在右侧存在；示例里的括号需要自己补齐。
- 一句话概括：把「标签映射」当成一种指标来管理，让 PromQL 在求值时做拼接，18,000 条规则就退化成了 1 条。
