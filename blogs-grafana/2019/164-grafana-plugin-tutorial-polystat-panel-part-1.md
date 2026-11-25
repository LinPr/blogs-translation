# Grafana 插件教程：Polystat Panel（上篇）

> 原文标题：Grafana Plugin Tutorial: Polystat Panel (Part 1)
> 原文链接：https://grafana.com/blog/grafana-plugin-tutorial-polystat-panel-part-1/
> 发布日期：2019-04-03

---

## 核心要点

- Polystat panel 解决的问题是「把多条指标卷成一个整体健康度」：一个 Polygon 对应一条 timeseries，再通过 composite 把 CPU / Memory / Disk 收成单个多边形。
- 完整链路是「三条 PromQL（CPU、磁盘、内存）→ 按指标名配 threshold → 建 composite → 配 clickthrough」，缺任何一环都出不来「整体状态 + 下钻」的效果。
- counter 类指标（`container_cpu_usage_seconds_total`）必须先套 `irate(...[1m])`，否则显示的是开机以来的累计秒数，阈值判断完全失真。
- composite 的颜色取所有成员里「最差」的那一档，tooltip 按从差到好排序列出各成员状态——这才是「一眼看出哪里坏了」的机制。
- 三种 clickthrough 的优先级从具体到宽泛依次是 composite > override > default，配错层级就会出现「点了跳不到想去的地方」。
- 硬编码的 `namespace` / `cluster` / `pod_name` 最后要换成 Grafana template variable，否则这套面板只能用于一个集群。

## 导读

这是一篇动手向的教程，回答「怎么用 Polystat 面板把一堆散落的指标拼成一张能下钻的健康度视图」。作者用 Cassandra on Kubernetes 做例子，从 cAdvisor 的 CPU / 磁盘 / 内存三条 PromQL 起手，一路走到阈值、composite、clickthrough 和模板变量。真正值得学的是它示范的建模顺序：先把「单个指标的好坏」定义清楚（threshold），再定义「指标之间的合成规则」（composite），最后才定义「点进去看什么」（clickthrough）。读完你能照着复刻这套面板，也能避开两个最常见的坑——counter 没套 `rate`，以及 composite 的正则没按节点拆分导致只有一个大方块。

---

## Polystat

[grafana-polystat-panel 插件](/plugins/grafana-polystat-panel?pg=grafana-plugin-tutorial-polystat-panel-part-1&plcmt=in-text)的诞生，是为了提供一种把多条指标卷起来、并实现灵活下钻到其他仪表盘的方式。

本示例聚焦于为 [Cassandra](http://cassandra.apache.org/) 创建一个面板，用的是我们 [Kubernetes](https://kubernetes.io) 集群上 [Prometheus](https://prometheus.io) 采集到的真实数据。我们会聚焦 cAdvisor 提供的 CPU / 内存 / 磁盘这几项基础指标，但一个插桩良好的服务会有很多反映整体健康状况的指标，比如每秒请求数、错误率等等。

这个面板让你可以把这些指标归组为一个整体健康状态，并据此下钻到更细的仪表盘。就这个 Cassandra 示例而言，最终效果如下：

*（截图：面板的最终效果）*

## 基础

拿到 CPU、内存、磁盘利用率，就足以演示「合成指标并在 Grafana 中展示」这个想法了。下面的 PromQL 查询都很简单，可以用模板变量改造，让面板更「通用」。我们先从几条简单查询起步，之后再改。

### CPU

```
container_cpu_usage_seconds_total{namespace="metrictank", pod_name=~"cassandra-sfs-.*", container_name="cassandra"}
```

上面这条查询配合 polystat 会显示大量多边形（每条指标一个）：

*（截图：所有 cassandra pod）*

显示的 Pod 数量相当多（我们有多套 Cassandra 集群），所以先收窄到单个集群：

```
container_cpu_usage_seconds_total{namespace="metrictank", pod_name=~"cassandra-sfs-.*", container_name="cassandra", cluster="ops-tools1"}
```

名字仍然显示不出来，因为它们太长了（提示：tooltip 里能看到）。在 Legend 字段里加上 `{{pod_name}}` 会得到更好的显示效果：

*（截图：加上 legend 后的所有 cassandra pod）*

结果：

*（截图：加上 legend 后的实际效果）*

这条查询还需要再处理一下——该指标是 counter——所以我们用 `irate` 拿到每秒的瞬时值。

```
irate(container_cpu_usage_seconds_total{namespace="metrictank", pod_name=~"cassandra-sfs-.*", container_name="cassandra", cluster="ops-tools1"}[1m])
```

*（截图：所有 cassandra pod 的 CPU rate）*

> 💡 **译注**：`container_cpu_usage_seconds_total` 是典型的 counter，单调递增，单位是「CPU 秒」。直接画它只会得到一条一直往右上爬的曲线，跟「现在负载多高」没有关系。必须用 `rate` / `irate` 做一次差分再除以时间窗口：`rate` 用窗口首尾两点算平均，曲线平滑；`irate` 只用最后两个点，对突发更敏感但更抖。教程这里选 `irate`，是为了让多边形上的数值更接近「此刻」的负载。这个「counter 必须先差分」的顺序，就是 PromQL 里 rate-then-sum 规则的另一面。

### 磁盘

CPU 固然有意思，但 Cassandra 里通常先耗尽的是磁盘空间，所以我们加上这条查询来展示磁盘使用情况：

```
container_fs_usage_bytes{namespace="metrictank", pod_name=~"cassandra-sfs-.*", container_name="cassandra", cluster="ops-tools1"}

container_fs_limit_bytes{namespace="metrictank", pod_name=~"cassandra-sfs-.*", container_name="cassandra", cluster="ops-tools1"}

container_fs_limit_bytes{namespace="metrictank", pod_name=~"cassandra-sfs-.*", container_name="cassandra", cluster="ops-tools1"} - container_fs_usage_bytes{namespace="metrictank", pod_name=~"cassandra-sfs-.*", container_name="cassandra", cluster="ops-tools1"}
```

### 内存

为了补齐统计项，再加上这条内存查询：

```
container_memory_usage_bytes{namespace="metrictank", pod_name=~"cassandra-sfs-.*", container_name="cassandra", cluster="ops-tools1"}
```

现在可以看到结果了：

*（截图：所有 cassandra pod 的全部统计项）*

### 格式化

这些统计值在 Grafana 里的 value type 都是 "short"。切到 polystat 的 options，可以把它们调成更有意义的表示：

*（截图：CPU 的 overrides）*

*（截图：磁盘的 overrides）*

*（截图：内存的 overrides）*

### 阈值

下一步是为每个指标创建阈值。在 thresholds 区域新增一个阈值，把名字设成与指标匹配，再按需配置。这个示例给 CPU 利用率设了 60% 的 warning 和 80% 的 critical。

*（截图：CPU 阈值设置）*

面板现在长这样：

*（截图：CPU 阈值生效后的效果）*

### 复合（Composites）

有了基础指标和阈值，就可以创建 composite 了。（注：这里创建的 composite 只针对单个节点，以保持简单；但最终结果会显示所有节点。）

Composites 让你把多条指标归成一组、只显示一个条目，并把阈值状态反映出来。多边形会被赋予「最差」状态对应的颜色。tooltip 会展示各个成员的独立状态，按从最差到最好排序。

要创建 composite，在 Composites 区域点 Add：

*（截图：composites 区域）*

这会新建一个名为 "Cassandra" 的 composite，包含所有匹配 CPU/Memory/Disk 的指标。

*（截图：composite cassandra）*

composite 生效后，polystat 会变成只显示一个多边形，它代表三种不同的指标，并会做动画依次展示每个指标的值。

*（截图：动画效果）*

下图把这套「从单指标判定到整体状态」的层次关系画出来：

{{< figure src="/images/posts/grafana/164-grafana-plugin-tutorial-polystat-panel-part-1/01-layers.svg" caption="Polystat 的状态是自下而上合成的：每条 timeseries 先按阈值得到一个状态，composite 再把同组指标收成一个多边形并取最差状态上色，clickthrough 决定点击后去哪一层。">}}

### 点击跳转（Clickthroughs）

这个面板提供三个层级的 clickthrough：

1. Default clickthrough
2. Override clickthrough
3. Composite clickthrough

优先级顺序是从最具体到最宽泛（3、2、1）。

#### Default Clickthrough

当某个多边形没有定义 override 或 composite 的 clickthrough 时，可以设置一个全局生效的 clickthrough。

本示例中，clickthrough 设为：

```
dashboard/db/cassandra
```

*（截图：默认 clickthrough）*

点击多边形会把你带到同一个 Grafana 服务器上的 Cassandra 仪表盘。clickthrough 可以是任何合法 URL。

插件还包含一些可以传给其他仪表盘的参数：

```
dashboard/db/cassandra?var-environment=$Cluster&var-instance=All
```

*（截图：默认 clickthrough）*

还可以传更多变量，细节见：<https://github.com/grafana/grafana-polystat-panel#single-metric-variables>。

#### Override Clickthrough

在 overrides 区域，你可以为某个具体的 override 指定 clickthrough。这主要在没有使用 composites 时用。

把 CPU 的 clickthrough 设为……

```
dashboard/cpu?var-node=${__cell_name}
```

……点击后会跳到名为 "CPU" 的仪表盘，并把你点击的那个多边形的值传过去。

#### Composite Clickthrough

第三种 clickthrough 用于指定点击一个被复合的多边形时去哪。实现方式与上面相同。

composites 还有另一组可以传给 clickthrough 的变量，见：<https://github.com/grafana/grafana-polystat-panel#composite-metric-variables>。

### 模板化

为了保持上面的示例简单，名字都是硬编码的。利用 Grafana 的模板变量会让仪表盘更灵活。

这些查询用到了 "namespace" 和 "cluster"，我们把它们建出来。

新增一个模板变量，用于选择不同的集群：

*（截图：模板变量）*

## 快要完成了

仪表盘现在长这样，显示单个节点的三种不同指标。

*（截图：完成的仪表盘）*

*（截图：带动画的完成版）*

## 收尾

要完成这个面板，只需把 composites 改成按节点匹配的正则。

改完 composites 之后，最终效果如下：

*（截图：面板的最终效果）*

## 关于下篇

下篇会详细介绍更多 composite 选项和高级特性，让它们创建起来更简单。

如果你已经用 polystat 做过一些仪表盘，我们很想看看！

## 总结

- Polystat 的价值在「卷起来 + 能下钻」两件事上，所以建模顺序必须是：单指标查询 → threshold → composite → clickthrough；先把 composite 做出来再补阈值，颜色语义会乱。
- counter 指标不套 `rate` / `irate` 是这个面板最常见的错误，表现为数值一直增长、阈值永不回落。教程到 CPU 那一步才补 `irate`，正说明这类错误容易在早期被忽略。
- composite 的正则决定了粒度：写 `cassandra.*` 只会得到一个代表整集群的大方块，只有按节点（如 `cassandra-sfs-0`、`-1`……）分别匹配，才能实现「一格一节点」的经典使用方式。
- 三个层级 clickthrough 的优先级是 3 > 2 > 1，最具体的赢。想「大部分格子跳 A、个别格子跳 B」时应给个别项配 override / composite，而不是覆盖全局默认。
- 硬编码 namespace / cluster 只适合演示；落到生产必须换成 template variable，否则每换一个集群就要复制一份面板。
