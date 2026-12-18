# 如何用 Grafana 和 Loki 做自动标注

> 原文标题：How to Do Automatic Annotations with Grafana and Loki
> 原文链接：https://grafana.com/blog/how-to-do-automatic-annotations-with-grafana-and-loki/
> 发布日期：2019-12-10

---

## 核心要点

- Grafana 6.4.0 起，annotation query 可以直接选 Loki 数据源：查询返回的**每一行日志**都会在对应时间戳上变成一条 annotation。
- 信号源是 [kubernetes-diff-logger](https://github.com/grafana/kubernetes-diff-logger)，它把 Deployment / StatefulSet / DaemonSet 的变更以 JSON 行打到 stdout。
- Promtail 的 `json` 阶段抽出 `name` / `namespace` / `type` / `verb`，`labels` 阶段把它们提升为 Loki 标签，于是能用 `{diff_type="deployment", diff_name="ingester"}` 这种选择器精确筛选。
- `output` 阶段把整行日志重写成 `notes` 字段的值——因为 annotation 上显示的文本就是日志行本身，不重写就只是一串 JSON。
- 效果是把 Deployment 滚动更新和内存占用、延迟、成功率的拐点在**同一张时间轴**上对齐。

## 导读

这篇回答的是「怎么让变更事件自动出现在 Grafana 图上」，而不是靠人手点「Add annotation」。做法是三层接力：kubernetes-diff-logger 把 K8s 对象变更写成 JSON 日志，Promtail 把它结构化并提升成标签，Grafana 的 annotation query 再按标签筛选日志、逐行生成标注。读完你会拿到一份可直接照抄的 Promtail `pipeline_stages` 配置，理解 `json` / `timestamp` / `labels` / `output` 四个阶段各自解决什么问题，也会明白为什么 `output` 这一步不是可有可无的装饰。

---

Grafana 的 annotation 很好用！它把事件发生的时刻清楚标出来，帮运维和开发把事件与指标对上。你可能不知道，Grafana 其实可以靠查 Loki 来自动给图表打标注。下面看看怎么用。

## Grafana Loki Annotations

从 6.4.0 起，Loki 查询就可以用来在 Grafana dashboard 上[自动生成 annotation](https://grafana.com/docs/reference/annotations/?pg=how-to-do-automatic-annotations-with-grafana-and-loki&plcmt=in-text#querying-other-data-sources)了。查询返回的每一行日志，其文本都会在对应时间点自动显示为一条 annotation。

要添加 annotation 查询，进 **Dashboard Settings** → **Annotations** → **New**，选一个 Loki 数据源（已选中），写一条挑出你想展示的日志行的查询，就完事了。

注意这里我们查询的是 `loki` namespace 下名为 `ingester` 的 deployment 的任何变更。如果直接查这些日志，长这样：

## kubernetes-diff-logger

上面这个例子里，我们查的日志来自一个叫 [kubernetes-diff-logger](https://github.com/grafana/kubernetes-diff-logger) 的应用。这是一个简单的开源程序，会把我们想监视的一组 Kubernetes 对象的任何变更记下来。它目前支持监视 deployment、statefulset 和 daemonset，但扩展支持更多类型很容易。欢迎来提 issue 或贡献代码！

logger 的原始输出是这样的：

```
{"timestamp":"2019-10-30T12:48:52Z","verb":"updated","type":"deployment","notes":"[Template.Spec.Containers.slice[0].Image: grafana/loki:master-d5758e3 != grafana/loki:master-d080e46]","name":"ingester","namespace":"tempo-dev"}
{"timestamp":"2019-10-30T13:38:59Z","verb":"updated","type":"deployment","notes":"[Template.Spec.Containers.slice[0].Image: grafana/loki:master-d080e46 != grafana/loki:master-38d803a]","name":"ingester","namespace":"tempo-dev"}
{"timestamp":"2019-10-30T18:35:54Z","verb":"updated","type":"deployment","notes":"[Template.Spec.Containers.slice[0].Image: grafana/loki:master-38d803a != grafana/loki:master-dd4c138]","name":"ingester","namespace":"tempo-dev"}
```

注意这个应用是用 JSON 格式打日志的。接下来我们用 Promtail 把关键字段抽出来，好直接当作 Loki 标签查询。

## Promtail 配置

Promtail 带一条[可配置度很高的 pipeline](https://grafana.com/docs/loki/latest/clients/promtail/pipelines?pg=how-to-do-automatic-annotations-with-grafana-and-loki&plcmt=in-text)，我们用它将 JSON 字段提取成 Loki 标签，并重写日志行本身。

```
  - match:
      selector: '{name="kube-diff-logger"}'
      stages:
      - json:
          expressions:
            diff_name: name
            diff_namespace: namespace
            diff_type: type
            diff_verb: verb
            notes: notes
            timestamp: timestamp
      - timestamp:
          format: RFC3339
          source: timestamp
      - labels:
          diff_name: ""
          diff_namespace: ""
          diff_type: ""
          diff_verb: ""
      - output:
          source: notes
```

这份配置抽出 `name`、`namespace`、`type` 和 `verb` 四个 JSON 字段，让它们可以被这样的 [LogQL 查询](https://grafana.com/docs/loki/latest/logql?pg=how-to-do-automatic-annotations-with-grafana-and-loki&plcmt=in-text)直接查：

```
{container_name="kube-diff-logger", diff_namespace="loki", diff_type=”deployment”, diff_name="ingester"}
```

另外，`output` 这一步会把日志行重写成只剩 `notes` 字段的值。这一步很关键，因为下面的 annotation 正是拿它当说明文字用的。

> 💡 **译注**：为什么 `labels` 和 `output` 两个阶段都不能省？Loki 的「标签」是写进索引的维度，annotation query 发出去的是一条 LogQL **流选择器**，花括号里只能写标签——只做过 `json` 阶段没做 `labels` 阶段的字段，在查询入口处根本不存在，你没法用它筛选。反过来，`output` 解决的是另一个问题：Grafana 的 Loki annotation 把**日志行文本本身**当作标注内容，如果保持原始 JSON，鼠标悬停时看到的是一整串 `{"timestamp":...}`；重写成 `[Template.Spec.Containers.slice[0].Image: grafana/loki:master-d5758e3 != ...]` 之后，图上显示的就是「镜像从 A 换成了 B」这句人话。顺带一提，`timestamp` 阶段用日志里的时间覆盖 Promtail 的接收时间，否则一条延迟送达的日志会被标注到错误的位置。

## 把零件拼起来

现在 annotation 查询配好了、想记录的事件也在打了，dashboard 上就该开始出现标注了。

下图是这条链路的全貌：

![从 K8s Deployment 变更到图上标注：diff-logger 写 JSON 日志，Promtail 提取字段并重写行文本，Loki 存储与索引，Grafana 的 annotation query 逐行生成标注。](/images/posts/grafana/313-how-to-do-automatic-annotations-with-grafana-and-loki/01-pipeline.svg)

Promtail 内部的四个阶段是有严格先后顺序的，下图示意这个顺序为什么不能乱：

![Promtail pipeline 阶段顺序：json 先解析出字段，timestamp 覆盖时间戳，labels 把字段提升为索引标签，output 最后把日志行重写为可读文本。](/images/posts/grafana/313-how-to-do-automatic-annotations-with-grafana-and-loki/02-promtail-stages.svg)

下面这张内存占用 dashboard 展示了：当 Loki 的 ingester deployment 更新时，图上会出现 annotation。自然，这与内存占用重置是对应的，因为 Kubernetes 的 pod 在滚动。用这个手法，你可以把延迟、成功率或任何其它指标的变化，直接和 deployment 的变更对上。

鼠标悬停在 annotation 上就能看到具体改了什么！这个例子里是镜像变了，也就是应用的新版本被构建并滚动了出去。

## 最后的想法

自动标注是保证「应用在 Kubernetes 上的一切基础设施变更都被清楚标在 Grafana 图上」的极好办法。今天就试试吧！

另外，如果 [kubernetes-diff-logger](https://github.com/grafana/kubernetes-diff-logger) 缺了你感兴趣的功能，欢迎提 issue 或 PR。这是个潜力很大、适合上手参与开源开发的小项目！

---

## 总结

- **这条链路的价值在「对齐时间」而不是「记日志」**：变更事件本来就在 K8s event 和 CI 里，难点是把它放到指标图的时间轴上；Loki + annotation query 用日志行充当事件载体，恰好绕开了「单独维护一套 annotation API」的成本。
- **标签设计的决定了查询体验**：把 `name` / `namespace` / `type` / `verb` 提升为标签后，一条 annotation query 就能同时覆盖多个对象；但标签是高基数成本项，如果给每个 deployment 的每个 `name` 都建标签，就要留意 Loki 的 series 数量。
- **`output` 阶段是可读性开关**：它决定 annotation 悬停时显示 JSON 还是人话，配了就别忘了同时保留 `notes` 字段（示例里有）。
- **信号有前提**：diff-logger 只覆盖 deployment / statefulset / daemonset，裸 Pod 重启、ConfigMap 修改、HPA 扩缩容这类变更不会自动出现在图上，别把「图上没有标注」当成「没有发生变更」。
- 一句话：把「部署变更」这种离散事件变成一条可查询的日志流，Grafana 就能把它和任何指标叠在一起看。
