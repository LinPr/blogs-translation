# 用全新的 Grafana Cloud 集成监控实时分布式消息平台 NSQ

> 原文标题：Monitor real-time distributed messaging platform NSQ with the new integration for Grafana Cloud
> 原文链接：https://grafana.com/blog/monitor-real-time-distributed-messaging-platform-nsq-with-the-new-integration-for-grafana-cloud/
> 发布日期：2022-03-08

---

## 核心要点

- NSQ 原生只会把指标推到 StatsD daemon，不支持 Prometheus 格式；集成选择在 nsqd 旁跑一个 Grafana Agent，用内置 `statsd_exporter` 把 StatsD 指标转成 Prometheus 指标。
- 选 Prometheus 而不是直连 Graphite 的核心理由有两条：能用 Prometheus 告警规则盯住 topic 队列堆积，且 Agent 本来就是你采集 metrics/logs/traces 的统一入口。
- 转换靠 `mapping_config` 里的 glob 映射：把 `nsq.<host>_<port>.topic.<topic>.channel.<channel>.<field>` 拆成 `nsq_topic_channel_<field>` 指标，并把 instance/topic/channel 提取成 label。
- 集成提供两块互相联动的 dashboard——按 topic/channel 的逻辑视图与按 nsqd 实例的基础设施视图（带内存指标），用 Dashboard links 与 Data links 跳转时能带上已选的 topic。
- 除 dashboard 外还附带告警规则，装完集成后到 Grafana 的 Alerts 区即可看到，用于发现 NSQ 集群的关键问题。

## 导读

NSQ 这类消息队列最难排查的问题不是「挂了」，而是「topic 的 channel 在悄悄堆积」。这款 Grafana Cloud 集成要解决的正是这件事：先打通指标格式——NSQ 只会 StatsD，Grafana Cloud 侧则靠 Grafana Agent 转成 Prometheus；再用两块 dashboard 把「哪个 topic 堵了」和「哪个 nsqd 实例在受影响」这两个视角连起来；最后用告警规则把堆积变成主动通知。读完之后你会知道为什么集成放弃了更直接的 Graphite 路径，以及那段看起来很长的 `mapping_config` 到底在做什么映射。

---

今天我很高兴介绍面向 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的 NSQ 集成——Grafana Cloud 是把你的所有指标、日志和 trace 与 Grafana 汇聚在一起、实现全栈可观测性的平台。

[NSQ](https://nsq.io/) 是一个为大规模运行而设计的实时分布式消息平台，每天能处理数十亿条消息。相对于 Kafka、RabbitMQ、ActiveMQ 这类消息队列，它是一个简单且轻量的替代选择。

下面带你了解如何把这个集成的价值用满。

## 上手

NSQ 可以把指标[发到](https://nsq.io/components/nsqd.html#statsd--graphite-integration) StatsD daemon，但并不原生支持 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 指标格式。[Grafana Cloud Metrics](https://grafana.com/products/cloud/features/?pg=monitor-real-time-distributed-messaging-platform-nsq-with-the-new-integration-for-grafana-cloud&plcmt=in-text#cloud-metrics?pg=blog&plcmt=body-txt) 同时支持 Graphite 与 Prometheus 两种时序数据库，所以把指标推进 Grafana Cloud 有三条路：

1. 在 nsqd daemon 旁边跑 statsd，把指标中继到 [Graphite](https://grafana.com/docs/grafana-cloud/metrics-graphite/?pg=blog&plcmt=body-txt)
2. 用社区的 Prometheus [nsq exporter](https://github.com/lovoo/nsq_exporter)
3. 用 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt) 把 statsd 指标转换成 Prometheus 格式，存进 [Grafana Cloud Prometheus](https://grafana.com/docs/grafana-cloud/metrics-prometheus/?pg=blog&plcmt=body-txt)

这个集成选了最后一条路，因为用 Prometheus 的话，我们可以用告警来补充指标，跟踪 NSQ topic 队列的堆积。它同时让部署更稳健——你很可能已经在用一个统一的 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt) 把各类可观测性数据（指标、日志、trace）送进 Grafana Cloud。

为了让集成生效，用 `-statsd-address` 把 `nsqd` 指向 Grafana Agent，像这样：

```
nsqd -statsd-address=agent.default.svc.cluster.local:9125 \ 

 -e2e-processing-latency-percentile=1.0,0.99,0.95 \

 -e2e-processing-latency-window-time=1m0s
```

然后按下面这样配置 Grafana Agent 内嵌的 statsd_exporter：

```yaml
integrations:
 statsd_exporter:
   enabled: true
   metric_relabel_configs:
     - source_labels: [exported_job]
       target_label: job
       replacement: 'integrations/$1'
     - source_labels: [exported_instance]
       target_label: instance
     - regex: (exported_instance|exported_job)
       action: labeldrop
   mapping_config:
     defaults:
       match_type: glob
       glob_disable_ordering: false
       ttl: 1m30s
     mappings:
      - match: "nsq.*.topic.*.channel.*.message_count"
        name: "nsq_topic_channel_message_count"
        match_metric_type: counter
        labels:
          instance: "$1"
          job: "nsq"
          topic: "$2"
          channel: "$3"

      - match: "nsq.*.topic.*.channel.*.requeue_count"
        name: "nsq_topic_channel_requeue_count"
        match_metric_type: counter
        labels:
          instance: "$1"
          job: "nsq"
          topic: "$2"
          channel: "$3"

      - match: "nsq.*.topic.*.channel.*.timeout_count"
        name: "nsq_topic_channel_timeout_count"
        match_metric_type: counter
        labels:
          instance: "$1"
          job: "nsq"
          topic: "$2"
          channel: "$3"

      - match: "nsq.*.topic.*.channel.*.*"
        name: "nsq_topic_channel_${4}"
        match_metric_type: gauge
        labels:
          instance: "$1"
          job: "nsq"
          topic: "$2"
          channel: "$3"

     #nsq.<nsq_host>_<nsq_port>.topic.<topic_name>.backend_depth [gauge]
      - match: "nsq.*.topic.*.message_count"
        name: "nsq_topic_message_count"
        help: Total number of messages for the topic
        match_metric_type: counter
        labels:
          instance: "$1"
          job: "nsq"
          topic: "$2"

      - match: "nsq.*.topic.*.message_bytes"
        name: "nsq_topic_message_bytes"
        help: Total number of bytes of all messages
        match_metric_type: counter
        labels:
          instance: "$1"
          job: "nsq"
          topic: "$2"

      - match: "nsq.*.topic.*.*" #depth, backend_depth and e2e_processing_latency_<percent>
        name: "nsq_topic_${3}"
        match_metric_type: gauge
        labels:
          instance: "$1"
          job: "nsq"
          topic: "$2"
     # mem
     # nsq.<nsq_host>_<nsq_port>.mem.gc_runs
      - match: "nsq.*.mem.gc_runs"
        name: "nsq_mem_gc_runs"
        match_metric_type: counter
        labels:
          instance: "$1"
          job: "nsq"

      - match: "nsq.*.mem.*"
        name: "nsq_mem_${2}"
        match_metric_type: gauge
        labels:
          instance: "$1"
          job: "nsq"
```

这样就好了！

这条链路可以这样理解：nsqd 只会把「点分命名」的 StatsD 指标推出去，Grafana Agent 里的 statsd_exporter 按上面的映射把它们重命名、并把路径里的 topic/channel 提成 label，之后写入 Grafana Cloud Prometheus，由 dashboard 与告警消费。

![指标链路：nsqd 只输出 StatsD，statsd_exporter 在转换为 Prometheus 格式的同时把 instance/topic/channel 提升为 label，最终落到 Grafana Cloud Prometheus。](/images/posts/grafana/872-monitor-real-time-distributed-messaging-platform-nsq-with-the-new-integration-for-grafana-cloud/01-statsd-bridge.svg)

> 💡 **译注**：为什么非要多这一层转换？因为 StatsD 的名字是纯字符串、没有 label 概念，而 Prometheus 的判断全压在 label 上——只有把 topic、channel 变成 label，你才能写出 `nsq_topic_channel_message_count{topic="orders"}` 这样的查询，才能按 topic 分组画曲线、才能让告警规则精确到某一个堆积的 channel。`mapping_config` 本质上就是把 StatsD 的命名层级「重新解释」成 Prometheus 的维度。另外 `ttl: 1m30s` 决定了一条没再出现的映射关系保留多久，写短了会让指标名忽有忽无。

## 查看 NSQ 的 topic 与实例

为了帮你排查和分析 NSQ 集群，这个集成提供两块互相联动的 dashboard。

这一块按 NSQ 的 topic 和 channel 对指标分组，提供逻辑视图：

![按 NSQ topic 与 channel 分组的 dashboard](https://a-us.storyblok.com/f/1022730/daca0c48f0/nsqblog1.png)

而这一块给出基础设施视图，指标按 nsqd 实例分组，还能看到内存统计：

![按 nsqd 实例分组的 dashboard，带内存统计](https://a-us.storyblok.com/f/1022730/c496c78ad5/nsqblog2.png)

做临时分析时，想从一个视图跳到另一个视图？或者你发现某个 topic 堵了，现在想看它在影响哪个 nsqd 实例？用 [Dashboard links](https://grafana.com/docs/grafana/latest/linking/dashboard-links/?pg=blog&plcmt=body-txt) 和 [Data links](https://grafana.com/docs/grafana/latest/linking/data-links/?pg=blog&plcmt=body-txt) 就能在这两者之间切换，而且不会丢掉你已经选中的 topic。

![用 dashboard link 在逻辑视图与基础设施视图之间带参跳转](https://a-us.storyblok.com/f/1022730/4719103021/nsqblog3.png)

除了 dashboard，告警规则也是这个集成的一部分，可以就关键问题通知你。装好集成之后，直接到你 Grafana 栈的 [Alerts](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt) 区块即可。

## 试一试！

NSQ 集成现在已经对 Grafana Cloud 用户开放。如果你还没在用 Grafana Cloud，我们有一个慷慨的永久免费套餐，以及适合每种用例的方案。[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！这是开始观测指标、日志、trace 和 dashboard 最省事的方式。

关于在 Grafana Cloud 与 NSQ 上做监控和告警的更多信息，可以看我们的[文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-nsq/?pg=blog&plcmt=body-txt)，或者加入 [Grafana Labs 社区 Slack](https://grafana.slack.com/?redir=%2Farchives%2FC02258LJ6HY) 的 #integrations 频道。

敬请期待后续关于如何最好地使用 [Grafana Cloud 集成](https://grafana.com/docs/grafana-cloud/integrations/integrations/?pg=blog&plcmt=body-txt)的内容。也欢迎告诉我们你想看到什么！

## 总结

- 集成的核心动作不是「加个 exporter」，而是选定了统一的 Agent 路径：NSQ 保持只讲 StatsD，格式转换的责任交给 `statsd_exporter`，与 metrics/logs/traces 共用同一个 Agent。
- 选 Prometheus 而非 Graphite 的两个实际收益：能用告警规则表达「队列堆积」这类条件；不必为 NSQ 单独引入一套中继组件。
- `mapping_config` 用 glob 捕获组完成重命名与 label 提取，四条 channel 级映射与三条 topic 级映射几乎覆盖了 nsqd 暴露的全部指标，外加内存类指标。
- 两块 dashboard 的设计目标是缩短「发现异常 → 定位实例」的路径：逻辑视图看 topic/channel，基础设施视图看 nsqd，靠带参链接串起来。
- 适用边界要清楚：这套集成只解决指标面，NSQ 本身没有日志与 trace 可采；排查仍需结合 dashboard 的 topic/channel 维度与 nsqd 实例维度一起看。
