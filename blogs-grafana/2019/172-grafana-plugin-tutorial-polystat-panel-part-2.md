# Grafana 插件教程：Polystat Panel（第二部分）

> 原文标题：Grafana Plugin Tutorial: Polystat Panel (Part 2)
> 原文链接：https://grafana.com/blog/grafana-plugin-tutorial-polystat-panel-part-2/
> 发布日期：2019-04-17
> 原文作者：Brian Gann

---

## 核心要点

- Polystat 的核心抽象是 composite（复合项）：一个多边形对应一个 composite，composite 绑定一条或多条 PromQL 查询，多边形的颜色反映这些指标里「最坏」的那个状态。
- 想做集群级汇总，不需要新面板，只要把 composite 的匹配条件从「单节点」放宽到「整个 statefulset」（`pod_name=~"cassandra-sfs-.*"`），一个多边形就代表一个集群。
- 用模板变量 `$Cluster` + `Multi-Value` 就能一次渲染多个集群的汇总，Legend 用 `{{cluster}} {{pod_name}} CPU` 让每个多边形可辨识。
- 下钻靠 dashboard 的 default clickthrough，把 `${Cluster}` 拼进目标 dashboard 的 URL 参数（`var-Cluster=${Cluster}`），形成「总览 → 单节点 → 明细指标」三层链路。
- 2019 年这套流程的痛点是 composite 必须手工逐个添加，作者把「模板变量插值进 composite 名称」「自动生成 composite」列为最想要的后续能力。

## 导读

这是 Polystat 插件教程的第二部分，承接第一部分「把每个 Cassandra 节点画成一个多边形」。这一篇解决的是规模问题：一个集群几十个节点，多个集群几十个多边形，怎么在一屏里放得下、又怎么从汇总点进细节。文章给出的三件工具是 composite 放宽匹配、模板变量多选、clickthrough 串联 dashboard。读完你能照着搭出一套三层下钻的监控总览，也能知道当年这套做法在哪些地方还需要手工重复劳动。

---

## Polystat [grafana-polystat-panel 插件](https://grafana.com/plugins/grafana-polystat-panel?pg=grafana-plugin-tutorial-polystat-panel-part-2&plcmt=in-text)

接续 [Grafana 插件教程：Polystat Panel（第一部分）](https://grafana.com/blog/2019/04/02/grafana-plugin-tutorial-polystat-panel-part-1/?pg=grafana-plugin-tutorial-polystat-panel-part-2&plcmt=in-text)……

第一部分结束时，我们得到了一组多边形，每个多边形代表 [Kubernetes](https://kubernetes.io) statefulset 里的一个 [Cassandra](http://cassandra.apache.org/) 节点。基于 cAdvisor 的 CPU / 内存 / 磁盘使用率指标由 Prometheus 抓取。

这第二篇教程聚焦于把 [Kubernetes](https://kubernetes.io) 内运行的多个 [Cassandra](http://cassandra.apache.org/) 集群汇总起来。

最终我们会得到三个互相关联的 dashboard，用来提供 Cassandra 集群的整体视图。

下图是这条下钻链路的结构：

![每一层都是同一个 polystat 面板，只是 composite 的粒度和 clickthrough 的目标不同，靠 URL 参数把上下文传下去。](/images/posts/grafana/172-grafana-plugin-tutorial-polystat-panel-part-2/01-flow.svg)

dashboard 从总览开始：

*（截图：总览 dashboard——每个多边形代表一个集群）*

把鼠标悬停在某个集群上，Tooltip 里会显示该集群包含的指标：

*（截图：悬停时展开的 Tooltip 指标列表）*

点击其中一个集群（本例中是 Ops），会进入单节点视图：

*（截图：dashboard 2 的目标效果）*

*（截图：dashboard 2 的 Tooltip）*

点击某个节点，则进入明细指标视图：

*（截图：dashboard 3 的目标效果）*

### 高层级汇总（High-Level Rollups）

上一个面板展示的是集群中的每个节点，并显示与每个节点关联的指标。要表达更高层级的视图，只需修改 composite，让它匹配所有节点即可。

下面是其中一条查询：

```
irate(container_cpu_usage_seconds_total{namespace="$namespace", pod_name=~"cassandra-sfs-.*", container_name="cassandra", cluster=~"$Cluster"}[1m])
```

只用一个 composite 就是这样配置的：

*（截图：单个 composite 的配置界面）*

*（截图：面板的最终效果）*

把鼠标悬停在某个集群上，就能看到指标：

*（截图：面板的 Tooltip）*

此时这个多边形代表的是集群的「最坏」状态——它综合考虑了每个节点的所有指标。

但只看到一个多边形，并不如看到所有 Cassandra 集群有用。

接下来我们用模板变量让它更容易维护。

### 多集群汇总

添加以下模板变量：

```
label_values(kube_pod_container_info{namespace=~"metrictank"}, cluster)
```

在 Selection Options 下启用 Multi-Value。

接着调整查询，让 cluster 作为参数参与匹配：

```
irate(container_cpu_usage_seconds_total{namespace="$namespace", pod_name=~"cassandra-sfs-.*", container_name="cassandra", cluster=~"$Cluster"}[1m])
```

同时把 Legend 设为：

```
{{cluster}} {{pod_name}} CPU
```

对每条查询重复同样的改动。

最后，为每个集群各加一个 composite。（这件事很快就会变简单！）

再把默认 clickthrough 更新为：

```
dashboard/db/polystat-part-2-drilldown1?var-namespace=metrictank&var-Cluster=${Cluster}
```

*（截图：composite 1 的配置）*

现在你在顶部选中多个集群时，就会得到每个集群各自的汇总：

*（截图：选中多个集群后的效果）*

*（截图：面板的 Tooltip）*

### 把一切串起来

整体思路是提供一个所有 Cassandra 集群的顶层视图，同时支持下钻到细节更多的 dashboard（本例中就是另一个基于 polystat 的 dashboard）。

要跳到下一个 dashboard，先更新默认 clickthrough：

```
dashboard/db/polystat-part-2-drilldown1?var-namespace=metrictank&var-Cluster=${Cluster}
```

然后新建一个 dashboard。注意：可以直接复制第一部分最终产出的 dashboard，或者下载示例文件。

把这个新 dashboard 里的默认 clickthrough 改成指向：

```
dashboard/db/polystat-part-2-drilldown2?var-namespace=metrictank&var-Cluster=${Cluster}
```

修改指标，把集群名包含进来。

修改 composite，把集群名包含进来。

最后，我们会在下钻层里再更新一次 composite，让它跳到另一个指标更细的 dashboard。

*（截图：dashboard 3 的目标效果）*

作为额外奖励，可以让其中一个节点跳到另一个不同的明细 dashboard：在 `COMPOSITE4` 里加一条 clickthrough：

```
dashboard/db/cassandra?var-environment=ops-us-east
```

*（截图：dashboard 3 的备用下钻）*

*（截图：dashboard 3 目标效果的另一版本）*

### 面板！

这些面板已经发布到 [grafana.com](https://grafana.com/?pg=grafana-plugin-tutorial-polystat-panel-part-2&plcmt=in-text)，可以在这里下载：

1. Basic Rollup
2. Templated Rollup
3. Drilldown to Polystat (templated)
4. Drilldown to Metrics (templated)

### 接下来是什么？

#### Tooltip 宽度

Tooltip 可能太窄，装不下单行显示的所有指标。能自定义宽度会非常有用，自动调整尺寸也是个不错的补充。

#### Composite 里的模板变量

上面的例子说明，有几处地方需要模板变量插值。

如果 composite 能把模板变量用作名称的一部分（或者直接用作名称本身），多选器就能正确工作，每个汇总也会被恰当地打上标签。

#### 自动 composite

一个很受欢迎的诉求是实现自动 composite。对基础面板来说，用多个指标手工拼一个 composite 还算容易，但如果能动态构建 composite，用起 polystat 会更省事（也没那么枯燥）。

#### 多行标签

一旦加上 tag，标签就可能非常长。能在多边形内部自动换行会是个很棒的特性。

#### 多行指标名

和标签类似，指标名也可能非常长。让指标名换行、并把数值拆到另一行，两种做法都会有用。

#### 排序

这个带更多排序选项的 PR 已经可以合并，它提供了更好的排序能力，与其他 Grafana 核心面板类似。

#### 形状

D3 本身还提供其他多边形形状，但受布局计算限制，Polystat 目前只暴露了两种。

## 收尾

Polystat 是一个非常灵活的「multi-stat」类面板，可用于总览和下钻。更多特性正在实现中，欢迎提出进一步增强它的想法。

> 💡 **译注**：为什么 composite 是这套方案的关键？Polystat 的渲染逻辑是「一个 composite → 一个多边形 → 一个聚合状态」，所以「汇总」这个需求本质上不是在视图层做聚合，而是在 composite 的查询范围上做聚合——把 `pod_name=~"cassandra-sfs-.*"` 的匹配范围从一个 pod 放大到一个 statefulset，就得到集群级多边形。这也解释了作者为什么反复抱怨「每个集群都要手工加一个 composite」：因为 composite 是面板里的静态配置项，而 `$Cluster` 是个变量，变量能改变查询的匹配值，却不能在当年动态地「多复制出几个 composite」。等到模板变量可以在 composite 名称里插值，这个多选器才真正完整。

一定要在 [grafana.com](https://grafana.com/?pg=grafana-plugin-tutorial-polystat-panel-part-2&plcmt=in-text) 上分享你的 Polystat dashboard！

## 总结

- 汇总和下钻都不是面板的新功能，而是同一个 polystat 面板在不同「查询匹配粒度 + clickthrough 目标」下的复用，理解这一点比记配置项更重要。
- 模板变量把「一个集群一套面板」变成「一个面板覆盖 N 个集群」，Legend 里的 `{{cluster}}` 是让多选结果可辨认的必要条件。
- clickthrough 的参数传递是 `${Cluster}` 这类变量插值，目标 dashboard 必须声明同名变量（`var-Cluster=`），否则跳过去就是空的。
- 2019 年的这套流程有明显的人工成本：composite 需要逐个添加、宽度不能自适应、标签和指标名不能换行。原文把这些列为「接下来要做的」，说明当时这只是可用状态而非完善状态。
- 原文的截图在归档中已丢失，本文以*（截图：…）*标注其位置，不影响文字说明的完整性。
