# Loki 迈向 GA 之路：给无结构的日志加上结构

> 原文标题：Loki’s Path to GA: Adding Structure to Unstructured Logs
> 原文链接：https://grafana.com/blog/lokis-path-to-ga-adding-structure-to-unstructured-logs/
> 发布日期：2019-07-26

---

## 核心要点

- Loki 把「处理日志行」的能力做成可串联的 pipeline stage 链：先用 `json` 或 `regex` 阶段把字段提取到一张临时 map，再用后续 stage 决定时间戳、标签、输出内容和指标。
- 所有 stage 共用同一个 `Stage` 接口，签名只接收标签集、提取出来的 map、时间戳指针和日志行指针四项，任何 stage 都可以改这四样东西中的任意几个。
- 标签就是 Loki 的索引，标签值越少越固定，查询开销越小；把 level、component 这类低基数维度抽成标签，`{app="metrictank",component="memberlist"}` 这类查询才能只扫必要的数据。
- 官方用 `match` stage 做 fallthrough 式的多级匹配，把 Metrictank 的日志依次归入 Macaron、Sarama、memberlist 等组件，匹配不上就落到默认值。
- 发表时 Loki 已接近 GA，GitHub 上约 6,500 星；当时设计上已知的短板是「一行日志拆成多行」无法优雅支持，官方在考虑把 `Process` 的四个参数打包成 struct、改成传数组。
- pipeline 的调试体验在 2019 年仍然偏难，官方把它和「配置共享仓库」一起列为下一步要解决的问题。

## 导读

日志天生是无结构的字符串，而 Loki 的检索模型建立在标签之上——这两件事之间的落差，就是这篇文章要填的坑：日志行在写入前先过一条 stage 流水线，被解析、被标注、被改写。文章先用一个 Docker 日志的例子把 `json` / `labels` / `timestamp` / `output` 四个阶段的配合讲清楚，再展开到 Metrictank 那种带多级 `match` 的真实配置，最后交代 pipeline 的接口设计与当时尚未解决的问题。读完你能自己写出解析日志行的 pipeline_stages 配置，也能理解为什么官方对标签基数的态度那么谨慎。

---

Loki 于去年 12 月在 KubeCon 北美站发布，它是一个[受 Prometheus 启发的服务](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/)，针对存储、搜索与聚合做优化，同时让日志能在 Grafana 里被原生地轻松探索。Loki 被设计成[既可作为微服务、也可作为单体运行](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/)，并且[能把日志与指标关联起来](https://grafana.com/blog/2019/05/06/how-loki-correlates-metrics-and-logs--and-saves-you-money/)，从而帮用户省钱。

不到一年，Loki 在 GitHub 上已有近 6,500 颗星，如今正[快速逼近 GA](https://grafana.com/blog/2019/05/23/grafana-labs-at-kubecon-lokis-march-toward-ga/)。在 Grafana Labs，我们一直在努力开发让这一切成为可能的关键特性，接下来几周会陆续介绍其中一些。本文聚焦于 Loki 的 pipeline stage。

从一开始，Loki 最受期待、被要求最多的功能之一就围绕着同一件事：操作日志行。这件事的用例很多，包括提取标签、提取指标、从日志内容里设置时间戳，或者在日志行被发送给 Loki 之前先把它改掉。

本文讲讲我们解决这个问题的思路。

## 工作原理

下图是一条日志行在 Promtail 里经过 pipeline 时的大致路径，注意标签与日志正文在出口处分道扬镳：标签成为索引，正文只被压缩存储。

![提取阶段负责把无结构文本拆成字段，改写阶段决定哪些字段升级为标签、时间戳取哪个值、正文留什么，最后的标签集进入 Loki 索引，正文则被压缩后落盘。](/images/posts/grafana/231-lokis-path-to-ga-adding-structure-to-unstructured-logs/01-pipeline.svg)

目前有两类从日志中提取信息的阶段：JSON 与 regex。两者都会把提取出来的数据放进一张 *metadata map*（元数据映射，下文沿用代码里的叫法 `extracted`）。在此基础上，还有若干阶段可以用这些数据设置时间戳、改变输出、设置标签，以及/或者提取指标。

一个很好的简单例子是处理 Docker 的日志行。在 JSON 格式下，Docker 的日志行长这样：

```
{"log":"some log message","stream":"stderr","time":"2019-04-30T02:12:41.8443515Z"}
```

我们发现按这种原始 JSON 格式把整条消息存下来通常没什么用，因为格式里那几个组成部分本身可以更直接地被利用。下面是一个更高效地处理这种日志行的例子：

```
pipeline_stages:
  - json:
      output: log
      stream: stream
      timestamp: time
  - labels:
      stream: ‘’
  - timestamp:
      source: timestamp
      format: RFC3339Nano
  - output:
      source: output
```

拆开看这段配置：首先 `json` 阶段把 `log`、`stream`、`time` 三个 JSON 值提取进 extracted map；接着把 stream 的值写进名为 `stream` 的标签；然后按照指定的格式解析时间戳，并把它用作这条日志的时间戳；最后用 `output` 阶段把发往 Loki 的日志条目内容改成原始 JSON 中 `log` 键的值。

标签在 Loki 里非常强大，因为它们是日志数据的索引。查询日志时，你可以用标签提升查询性能——它会减少为了展示查询结果而拉取的数据量。

要记住标签存在基数（cardinality）上限。你不会希望标签出现大量不同的取值。举例来说，你通常会给日志打上一个 level，用来表示它的重要程度：info 或 debug；或者 warn 或 error，表示出了问题。这类维度的取值是有限的，于是你可以查询「level 等于 error 的所有日志」，从而拿到与错误相关的关键信息。

所有日志阶段的详细说明以及更多示例可以在[文档](https://grafana.com/docs/loki/latest/clients/promtail/pipelines)里找到。

用这些积木，可以做出相当精巧的日志解析。下面是我们某个环境里的一个例子：

```
  pipeline_stages:
  - docker: {}
  - regex:
      expression: (level|lvl|severity)=(?P<level>\w+)
  - labels:
      level: ""
  - regex:
      expression: (?P<panic>panic:)
  - metrics:
      panic_total:
        config:
          action: inc
        description: 'total count of panic: found in log lines'
        source: panic
        type: Counter
  - match:
      selector: '{app="metrictank"}'
      stages:
      - regex:
          expression: \[(?P<component>Macaron)\]
      - template:
          source: component
          template: '{{ .Value | ToLower }}'
      - labels:
          component: ""
      - match:
          selector: '{component=""}'
          stages:
          - regex:
              expression: \[(?P<component>Sarama)\]
          - template:
              source: component
              template: '{{ .Value | ToLower }}'
          - labels:
              component: ""
      - match:
          selector: '{component=""}'
          stages:
          - regex:
              expression: '(?P<component>memberlist):'
          - labels:
              component: ""
      - match:
          selector: '{component=""}'
          stages:
          - template:
              source: component
              template: metrictank
          - labels:
              component: ""
```

这段配置利用 `match` 阶段串起一套 fallthrough 逻辑，把 [Metrictank](https://github.com/grafana/metrictank) 的日志归入若干 `components` 之一，再把它设成标签，这样就能按指定组件查询，例如 `{app="metrictank",component="memberlist"}`。

上面的配置里还能看到，我们匹配了所有带 key=value 形式日志级别的日志行，并且在找 golang panic 的出现，以便给一个计数器做自增。

> 💡 **译注**：这里的关键是「先匹配、再落标」的顺序。`match` 阶段按 selector 判断当前标签集是否满足条件，满足才执行内部子 stage；把多个 `match` 串起来、每个只在前一个没匹配到时生效（`selector: '{component=""}'` 就是在利用「标签还不存在」这个状态），就等价于一段 if / else-if 链。所以这段 YAML 缩进层层嵌套并不是排版冗余，而是逻辑本身的结构——Loki 的 stage 配置本质上是一门用 YAML 写的迷你匹配语言。

## 日志处理管道

上面那些 YAML 示例在底层对应的是一条日志处理管道。我们意识到需要一种把不同工具串联起来处理日志行的方式，于是从一个公共接口出发，让处理阶段可以串成一条 pipeline：

```
type Stage interface {
    Process(labels model.LabelSet, extracted map[string]interface{}, time *time.Time, entry *string)
}
```

思路是：任何 pipeline 阶段都可以改动日志行的标签、时间戳和/或输出。我们还意识到处理过程中需要一份临时元数据，于是造了 `extracted` 这张 map。它让各个阶段之间可以传递数据，并在日志处理过程中保留少量状态。

这个接口让我们造出了许多不同类型的阶段，到目前为止它被证明能覆盖我们见过的*几乎*所有用例；不过就像任何好设计一样，它看起来还有迭代空间。

我们正在讨论的一个用例是把一条日志行拆成多条。看这个取值复杂的标签：

```
“group”: “syslog,sshd,invalid_login,authentication_failed,”,
```

它可以原样存下来，你也可以用正则匹配去搜 authentication_failed，例如：

```
{group=~”.+authentication_failed.+”}
```

但假如这条日志行被复制成多份，每份都带上 `group` 标签，并且每份只保留一个逗号分隔值呢？这会带来一些不必要的日志行重复，但同时也能简化 `group` 标签本身以及对它的使用，让人不必再写正则，并且让 [Explore](https://grafana.com/docs/features/explore/) 里标签值的自动补全变得直观得多。这种做法可能很值得，尤其考虑到 Loki 的压缩能相当高效地处理这种重复。

把一条日志行拆成多条的另一个用例，是既保留原始未改动的日志行，又单独提取其中最常用的那部分、用标签区分：

```
{source=”original”}
{source=”abbreviated”}
```

按当前实现，`Stage` 接口无法优雅地处理这种日志行拆分，所以我们在考虑替代方案：也许可以把接口里这四个参数放进一个 struct，然后以 struct 数组的形式传给 `Process`。

## 接下来

我们目前 pipeline 里已经有一批预置阶段，覆盖了大多数常规用例，另外还随附了少量预配置的 pipeline，用于处理 Docker 或 CRI 的日志。这条 pipeline 是通用的——任何东西都能加成阶段；我们也一直在内部和社区里物色新的阶段，以尽可能覆盖更多用例。

我们也在不断重新审视 pipeline 的设计本身，以补上更多能力，比如前面提到的日志行拆分，或者改进调试体验（目前调试确实有点挑战）。

最后，我们也在探索并乐于听取关于「如何让用户分享自己的日志处理 pipeline 配置」的想法：可能是在 Loki 仓库里维护一份精选列表，也可能是更花哨的方案——让 Promtail 指向某个「仓库」来下载共享配置。

去看[文档](https://grafana.com/docs/loki/latest/clients/promtail/pipelines)，了解如何开始操作并提取日志行里的数据。

## 更多关于 Loki

在其他博文里，我们聚焦了 Loki 的关键特性，包括 [loki-canary 对日志缺失的早期发现](https://grafana.com/blog/2019/07/18/lokis-path-to-ga-loki-canary-early-detection-for-missing-logs/)、[Docker 日志驱动插件与对 systemd 的支持](https://grafana.com/blog/2019/07/15/lokis-path-to-ga-docker-logging-driver-plugin-support-for-systemd/)，以及查询优化。欢迎回来看更多关于 Loki 的内容。

## 总结

- 处理日志行的正解不是「存下来再说」，而是在写入前用 stage 流水线把无结构字符串拆成结构化的标签、时间戳和指标——Loki 的检索性能直接取决于这一步做得好不好。
- 例子里 `json` → `labels` → `timestamp` → `output` 的顺序值得照抄：先提取，再决定哪些字段升级为标签，最后才改写时间戳与正文。
- 标签是索引，也是成本：只把 level、component 这类取值有限的维度做成标签，别把请求 ID 之类的高基数字段塞进去，否则索引本身就会成为负担。
- 用 `match` + `selector: '{label=""}'` 做 fallthrough，是把一堆互斥的正则判断压进一条 pipeline 的标准手法。
- 需要注意的边界：一行拆多行在当时的 `Stage` 接口下做不到，只能等接口迭代；另外 pipeline 的调试在 2019 年并不友好，写复杂规则时要留出试错时间。
