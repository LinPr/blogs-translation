# Prometheus 里的 relabeling 是怎么工作的

> 原文标题：How relabeling in Prometheus works
> 原文链接：https://grafana.com/blog/how-relabeling-in-prometheus-works/
> 发布日期：2022-03-22

---

## 核心要点

- relabeling 的本质是在指标的**生命周期不同阶段**改写标签集，同一个 `<relabel_config>` 语法挂在三个位置，语义完全不同。
- `relabel_configs` 在抓取**前**生效，只能看到 Service Discovery 产出的 `__meta_*` 标签，用来选 target；`metric_relabel_configs` 在抓取**后**生效，用来决定哪些 series 入库；`write_relabel_configs` 在 `remote_write` **发送前**生效，用来过滤或按端点路由。
- 一个 `<relabel_config>` 只有 7 个字段：`source_labels`、`separator`、`target_label`、`regex`、`modulus`、`replacement`、`action`，全部有默认值，所以实际写出来通常很短。
- 7 种 action：`keep` / `drop` 过滤 target 和 metric，`labelkeep` / `labeldrop` 过滤标签名本身，`replace` 写标签（默认 action），`hashmod` 做水平分片，`labelmap` 把一组标签批量改名。
- `hashmod` 用 `MD5(拼接值) % N` 把 target 摊到 N 台 Prometheus 上；文中 `node-42` 对 8 取模得 5，配上 `keep` 就能让第 5 号实例只抓自己那一份。
- 以双下划线开头的标签在 relabel 结束后会被**删除**，想留下 `__meta_kubernetes_*` 必须用 `labelmap` 显式改名（如映射成 `k8s_*`）。

## 导读

标签是 Prometheus 里唯一能区分数十条时间序列的维度，也正因如此，标签的改写能力几乎等价于对整个采集链路的控制权。这篇文章从「标签是什么」讲起，先说明 Prometheus 自己注入的内部标签（`__name__`、`__address__`、`__meta_*` 等），再解释为什么同一个 `relabel_config` 会出现在配置文件的三个不同位置，然后拆解 7 个字段与 7 种 action 的语义，最后给出四类常见用法对应的落点选择。读完你拿到的是一套可复用的判断规则：想在哪个阶段省资源，就把规则放在那个阶段。

---

relabeling 是件很好用的工具：它通过重写标签集，让你可以对 Prometheus 的 target 和 metric 做分类与过滤。

本文要讲的是 Prometheus `relabel_config` 块有什么用、它可以出现在哪几个位置，以及它在管住 Prometheus 指标规模这件事上能帮上什么忙。这里的大部分内容对 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/) 用户同样适用。

作为参考，可以配合阅读我们另一篇指南：[用 relabeling 降低 Prometheus 指标用量](https://grafana.com/docs/grafana-cloud/metrics-control-usage/control-prometheus-metrics-usage/usage-reduction/)。

那就直接开始吧。

## Prometheus 的标签

标签是一组键值对，用来刻画和组织 Prometheus 指标里「真正被度量的是什么」。

举例来说，度量 HTTP 延迟时，我们可以用标签记录 HTTP 方法、返回状态码、被调用的 endpoint，以及是哪台服务器处理的请求。

每一个唯一的键值对组合，在 Prometheus 中都会被存成一条新的时间序列。因此标签对理解数据的 [cardinality](https://grafana.com/blog/2022/02/15/what-are-cardinality-spikes-and-why-do-they-matter/)（基数）至关重要，而且**不应该把取值无界的字段用作标签**。

## 内部标签

那没有标签的指标怎么办？Prometheus 其实还给我们提供了一些*内部*标签。它们以两个下划线开头，并且在所有 relabel 步骤执行完毕之后会被移除——也就是说，除非我们显式地配置把它们保留下来，否则它们不会出现在最终的标签集里。

其中一部分可用的特殊标签如下：

| 标签名 | 说明 |
| --- | --- |
| `__name__` | 被抓取的指标名 |
| `__address__` | 抓取目标的 host:port |
| `__scheme__` | 抓取目标的 URI scheme |
| `__metrics_path__` | 抓取目标的 metrics 端点路径 |
| `__param_<name>` | 传给目标的第一个 URL 参数的值 |
| `__scrape_interval__` | 目标的抓取间隔（实验性） |
| `__scrape_timeout__` | 目标的超时时间（实验性） |
| `__meta_*` | Service Discovery 机制设置的特殊标签 |
| `__tmp` | 特殊前缀，用于在丢弃前临时存放标签值 |

现在我们已经知道各种 `relabel_config` 规则的输入是什么了，那这个规则怎么写？它究竟能拿来干什么？

## 生效阶段的划分

relabeling 规则最容易让人困惑的一点是：它们可以出现在 Prometheus 配置文件的多个位置。

```
# A list of scrape configurations.
scrape_configs:
    - job_name: "some scrape job"
    ...

    # List of target relabel configurations.
    relabel_configs:
    [ - <relabel_config> ... ]

    # List of metric relabel configurations.
    metric_relabel_configs:
    [ - <relabel_config> ... ]

# Settings related to the remote write.
remote_write:
    url: https://remote-write-endpoint.com/api/v1/push
    ...

    # List of remote write relabel configurations.
    write_relabel_configs:
    [ - <relabel_config> ... ]
```

原因在于：指标的生命周期中有多个位置都可以施加 relabeling——从「在可用 target 里挑出要抓哪些」，到「筛出哪些要存进 Prometheus 的时序数据库」、再到「哪些要发往远端存储」。

首先，`relabel_configs` 键出现在抓取任务（scrape job）的定义里。这些 relabel 步骤在抓取发生**之前**执行，并且只能访问 Prometheus Service Discovery 添加的标签。它们让我们可以过滤 SD 机制返回的 target，也可以操纵 SD 设置的标签。

target 确定之后，`metric_relabel_configs` 步骤在抓取**之后**执行，让我们选择哪些 series 要写入 Prometheus 的存储。

最后，`write_relabel_configs` 块在数据即将发往远端端点**之前**应用 relabel 规则。它可以用来过滤 [高基数](https://grafana.com/blog/2022/02/28/how-to-manage-cardinality-with-out-of-the-box-dashboards-in-grafana-cloud/)的指标，或者把指标路由到特定的 `remote_write` 目标。

下图把这三个位置放回指标生命周期里：

{{< figure src="/images/posts/grafana/882-how-relabeling-in-prometheus-works/01-stages.svg"
    caption="relabeling 的三个生效位置：relabel_configs 在抓取前选 target，metric_relabel_configs 在入库前选 series，write_relabel_configs 在发送前决定去哪个远端端点。" >}}

> 💡 **译注**：为什么强调「阶段」而不只是「语法」？因为这三个块能看到的标签集是不一样的——`relabel_configs` 阶段 `__name__`、真实 metric 标签都还不存在（还没抓），只有 SD 给的 `__meta_*`；到了 `metric_relabel_configs`，标签已经齐全，但网络请求已经发出去了，带宽和序列解析的开销已经花掉。所以「在哪一层丢数据」直接决定你省下的是存储、还是连采集开销一起省掉，这也是为什么成本优化文档总是先劝你在 `relabel_configs` 里砍 target。

## `<relabel_config>` 基础结构

一个 `<relabel_config>` 由七个字段组成：

- `source_labels`
- `separator`（默认 `;`）
- `target_label`
- `regex`（默认 `(.*)`）
- `modulus`
- `replacement`（默认 `$1`）
- `action`（默认 `replace`）

一份 Prometheus 配置里可以包含一组 relabel 步骤，它们按定义顺序依次作用于标签集。未写的字段取默认值，所以实际写出来的步骤通常比上面这七个字段短得多。

### `source_labels` 与 `separator`

先从 `source_labels` 说起。它接收一个或一组标签名，这些名字被用来**选取**对应的标签值。如果 `source_labels` 数组里给了不止一个名字，结果就是这些值的内容按 `separator` 拼接起来。

举个例子，考虑下面两个指标：

```
my_custom_counter_total{server="webserver01",subsystem="kata"} 192  1644075044000
my_custom_counter_total{server="sqldatabase",subsystem="kata"} 147  1644075044000
```

下面这个 `relabel_config`：

```
source_labels: [subsystem, server]
separator: "@"
```

会提取出这样的值：

```
kata@webserver01
kata@sqldatabase
```

### `regex`

`regex` 字段接收一个合法的 RE2 正则表达式，用来**匹配**由 `source_label` 与 `separator` 组合提取出来的值。正则支持带括号的捕获组，后面可以引用。

下面这个块**会**匹配上我们刚刚提取的两个值：

```
source_labels: [subsystem, server]
separator: "@"
regex: "kata@(.*)"
```

而下面这个块则**不会**匹配前面的标签，并且会中止这一条 relabel 步骤的执行：

```
source_labels: [subsystem, server]
separator: "@"
regex: "(.*)@redis"
```

`regex` 的默认值是 `(.*)`，所以不指定时它会匹配整个输入。

### `replacement`

如果提取出的值匹配上了给定的正则，那么 `replacement` 就会通过一次正则替换被填充出来，替换过程中可以引用前面定义的捕获组。回到我们提取出的那些值，配上这样一个块：

```
source_labels: [subsystem, server]
separator: "@"
regex: "(.*)@(.*)"
replacement: "${2}/${1}"
```

结果就是把 `@` 前后的内容分别捕获下来、交换位置，再用斜杠连接：

```
webserver01/kata
sqldatabase/kata
```

`replacement` 的默认值是 `$1`，所以它会取正则的第一个捕获组；如果没有指定正则，就取整个提取出来的值。

### `target_label`

如果 relabel 动作的结果是往某个标签写入值，`target_label` 就定义了 `replacement` 应该写到**哪个**标签上。例如下面这个块会加上一个 `{env="production"}`：

```
replacement: "production"
target_label: "env"
action: "replace"
```

接着上面的例子，下面这条 relabel 步骤会把 `replacement` 的值写到 `my_new_label`：

```
- source_labels: [subsystem, server]
  separator: "@"
  regex: "(.*)@(.*)"
  replacement: "${2}/${1}"
  target_label: "my_new_label"
  action: "replace"
```

结果就是：

```
{my_new_label="webserver01/kata"}
{my_new_label="sqldatabase/kata"}
```

### `modulus`

最后，`modulus` 字段接收一个正整数。relabel 步骤会用这个数，把 `MD5(提取出的值) % modulus` 表达式的结果写入 `target_label`。

## 可用的 action

讲到这里已经铺垫得差不多了。那么用这些积木块到底能**做**什么？它们能在日常工作中帮上什么忙？

一共有七种可用 action，我们逐一来看。

### `keep` / `drop`

`keep` 和 `drop` 让我们根据标签值是否匹配给定的正则，来过滤**target** 和 **metric**。

回到之前的例子：

```
my_custom_counter_total{server="webserver01",subsystem="kata"} 192  1644075074000
my_custom_counter_total{server="sqldatabase",subsystem="kata"} 14700  1644075074000
```

把 `subsystem` 与 `server` 两个标签的内容拼接之后，我们可以用下面这个块把暴露 `webserver-01` 的 target 丢掉：

```
- source_labels: [subsystem, server]
  separator: "@"
  regex: "kata@webserver"
  action: "drop"
```

或者，如果你所在的环境里有多个 subsystem、但只想监控 `kata`，那就可以只保留与它相关的 target 或 metric，把其他服务统统丢掉：

```
- source_labels: [subsystem, server]
  separator: "@"
  regex: "kata@(.*)"
  action: keep
```

很多情况下，这正是内部标签发挥作用的地方。

比如你可以只保留特定的指标名：

```
- source_labels: [__name__]
  regex: "my_custom_counter_total|my_custom_counter_sum|my_custom_gauge"
  action: keep
```

或者，如果你在用 Prometheus 的 Kubernetes 服务发现，可能想丢掉 `testing` 和 `staging` 两个 namespace 里的所有 target：

```
- source_labels: [__meta_kubernetes_namespace]
  regex: "testing|staging"
  action: drop
```

### `labelkeep` / `labeldrop`

`labelkeep` 和 `labeldrop` 作用的对象是标签集本身，而不是整条序列。

在上一个例子里，我们可能已经不想再跟踪具体的 `subsystem` 标签了。

下面这条 relabel 会移除所有 `{subsystem="<name>"}` 标签，但保留其他标签不变：

```
- regex: "subsystem"
  action: labeldrop
```

当然也可以反过来，只保留指定的一组标签、其他全部丢掉：

```
- regex: "subsystem|server|shard"
  action: labelkeep
```

必须注意的是，应用 `labelkeep` 和 `labeldrop` 规则之后，所有指标仍然要保持标签唯一——否则原本不同的 series 会被合并成同一条。

### `replace`

如果没有指定 action，`replace` 就是默认值；它让我们用 `replacement` 字段的内容覆盖某个标签的值。

如前所述，下面这个块会把 `env` 标签设成给定的 `replacement`，于是 `{env="production"}` 会被加到标签集里：

```
- action: replace
  replacement: production
  target_label: env
```

`replace` 最有用的时候，是把它和其他字段组合起来用。

再看一个例子：

```
- action: replace
  source_labels: [__meta_kubernetes_pod_name,__meta_kubernetes_pod_container_port_number]
  separator: ":"
  target_label: address
```

上面这段会把 `__meta_kubernetes_pod_name` 和 `__meta_kubernetes_pod_container_port_number` 里的值拼接起来，把提取出的字符串写进 `target_label`，结果可能是 `{address="podname:8080"}`。

### `hashmod`

`hashmod` 提供了一种让 Prometheus **水平扩展**的机制。

这条 relabel 步骤会计算拼接后标签值的 MD5 哈希，再对一个正整数 N 取模，得到一个落在 [0, N-1] 区间内的数字。

看个例子会更清楚。考虑下面这个指标和这条 relabel 步骤：

```
my_custom_metric{name="node",val="42"} 100

- action: hashmod
  source_labels: [name, val]
  separator: "-"
  modulus: 8
  target_label: __tmp_hashmod
```

拼接的结果是字符串 `node-42`，该字符串的 MD5 对 8 取模得 `5`。

```
$ python3
>>> import hashlib
>>> m = hashlib.md5(b"node-42")
>>> int(m.hexdigest(), 16) % 8
5
```

所以最终会有一个 `{__tmp=5}` 被追加到该指标的标签集里。

这个动作最常见的用途，是把大量 target 分片到一组 Prometheus 实例上。下面这条规则可以把负载分散到 8 台 Prometheus 实例：每台只负责抓取那部分最终算出 [0, 7] 区间内某个特定值的 target，其余一律忽略。

```
- action: keep
  source_labels: [__tmp_hashmod]
  regex: 5
```

把 8 台实例的分片关系画出来是这样的：

{{< figure src="/images/posts/grafana/882-how-relabeling-in-prometheus-works/02-hashmod.svg"
    caption="hashmod 分片：先用 hashmod 把 target 映射到 [0,7]，再用 keep 让每台 Prometheus 只保留自己那一份，实现抓取负载的水平切分。" >}}

### `labelmap`

`labelmap` 用来把一个或多个标签对映射到不同的标签名。

凡是名字匹配给定正则的标签对，都会被按 `replacement` 里给出的新名字复制一份，复制时可以用组引用（`${1}`、`${2}` 等）。

`replacement` 默认就是 `$1`，也就是第一个正则捕获组，所以有时会省略不写。

举个例子。如果我们用的是 Prometheus 的 Kubernetes SD，target 会临时暴露一些这样的标签：

```
    __meta_kubernetes_node_name: The name of the node object.
    __meta_kubernetes_node_provider_id: The cloud provider's name for the node object.
    __meta_kubernetes_node_address_<address_type>: The first address for each node address type, if it exists.
…
    __meta_kubernetes_namespace: The namespace of the service object.
    __meta_kubernetes_service_external_name: The DNS name of the service. (Applies to services of type ExternalName)
    __meta_kubernetes_service_name: The name of the service object.
    __meta_kubernetes_service_port_name: Name of the service port for the target.
…
    __meta_kubernetes_pod_name: The name of the pod object.
    __meta_kubernetes_pod_ip: The pod IP of the pod object.
    __meta_kubernetes_pod_container_init: true if the container is an InitContainer
    __meta_kubernetes_pod_container_name: Name of the container the target address points to.
…
```

以双下划线开头的标签会在 relabel 步骤执行完之后被 Prometheus 移除，所以我们可以用 `labelmap` 把它们映射成别的名字，从而保留下来：

```
- action: labelmap
  regex: "__meta_kubernetes_(.*)"
  replacement: "k8s_${1}"
```

> 💡 **译注**：这里藏着 relabeling 的一个隐含约束——`__` 前缀的标签是「临时工」，只在 relabel 管道存活。所以想把 Kubernetes 的 namespace、pod 名带进最终序列，不是「顺便写个 `target_label`」就行，而必须显式复制成非 `__` 开头的名字。反过来说，这也是控制基数的抓手：`__meta_*` 动辄几十个，全量 `labelmap` 进来会直接把基数放大到不可控，实践中通常只挑三五个真正要用于查询和聚合的维度。

## Prometheus relabeling 的常见用例

下面是一份简短清单，列出 relabeling 的常见用例，以及对应的规则该加在哪里。

- 想忽略一部分应用时：用 `relabel_config`
- 想把 target 分给多台 Prometheus 时：用 `relabel_config` + `hashmod`
- 想忽略一部分高基数指标时：用 `metric_relabel_config`
- 想把不同指标发往不同端点时：用 `write_relabel_config`

## 延伸阅读

今天的内容就到这里。希望你学到了 relabeling 规则的一两点门道，用起来也更顺手了。更多信息可以看我们的[文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/metrics-costs/client-side-filtering/)，以及 [Prometheus 官方文档](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#relabel_config)。

*Grafana Cloud 是上手指标、日志、追踪和看板最便捷的方式。我们提供慷慨的永久免费额度和适配各种场景的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user)！*

---

## 总结

- **先想清楚在哪一层省。** `relabel_configs` 省的是采集与存储，`metric_relabel_configs` 只省存储（抓取开销已经发生），`write_relabel_configs` 只影响远端，本地照样会存。成本优化的顺序应该是从这个链条的最上游开始。
- **默认值让规则变短，也让人误读。** `regex` 默认 `(.*)`、`replacement` 默认 `$1`、`action` 默认 `replace`——这意味着一条只写了 `regex` 的 `labeldrop` 和一条只写了 `target_label` 的 `replace` 行为差别很大，读别人的配置时务必把默认值补全再理解。
- **`keep` / `drop` 是黑名单与白名单的对称。** 它们作用于 target 时是整个 target 的生死，作用于 metric 时是整条 series 的生死；`labelkeep` / `labeldrop` 才是动标签维度，但改完标签必须保证序列仍然唯一。
- **`hashmod` 是水平分片最常用的原生手段。** `MD5(拼接值) % N` 的分配是确定性的，所以只要 N 不变、标签值不变，target 就会稳定落在同一台实例上；代价是扩缩容 N 会引起大量分片迁移。
- **`__meta_*` 与 `__tmp*` 都有生命周期。** 前者由 SD 注入、relabel 后消失，后者是给自己传递中间值的草稿纸；想把它们带进最终序列，只能用 `labelmap` 或 `replace` 复制到普通标签名。
- **一句话概括：** relabeling 不是「改标签的语法糖」，而是 Prometheus 采集管线上唯一一个可以在「选谁、存什么、发到哪」三个阶段做决策的通用钩子。
