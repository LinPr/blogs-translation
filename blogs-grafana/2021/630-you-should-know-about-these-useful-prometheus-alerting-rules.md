# 你应该知道这些实用的 Prometheus 告警规则

> 原文标题：You should know about… these useful Prometheus alerting rules
> 原文链接：https://grafana.com/blog/you-should-know-about-these-useful-prometheus-alerting-rules/
> 发布日期：2021-04-02

---

## 核心要点

- 最划算的一条规则是 `up == 0` 持续 1 分钟：pull 模型下抓不到目标本身就是最强的信号，作者主要拿它盯 exporter。
- 基础设施层只盯逼近物理上限的 USE 指标：可用内存占比低于 10% 持续 2 分钟、磁盘剩余低于 10% 且 `predict_linear(..., 24 * 3600) < 0` 预测 24 小时内写满。
- 服务层用 RED：`histogram_quantile(0.95, sum(rate(http_request_duration_ms_bucket[1m])) by (le, service, route, method)) > 500`，即 P95 响应超过 500ms。
- Pod 抖动靠 `changes(kube_pod_container_status_restarts_total[5m]) > 2` 捕捉；注意新发布本身就会命中，必要时把阈值和时间窗一起放大。
- 还有一类容易漏的告警是「慢」：HAProxy 的 `avg by (proxy) (haproxy_backend_max_total_time_seconds) > 1` 用来兜住「服务在线但每个请求都慢」的情况。

## 导读

这篇文章回答的是「Prometheus 已经抓上数据了，接下来该写哪些告警规则」。五位 Grafana Labs 解决方案工程师各交出一条自己最常用的规则，覆盖存活探测、基础设施、服务层、Pod 重启和边缘代理五个视角。读完之后你手上会有五段可直接改用的 YAML，也会理解它们各自的取舍：为什么 `up` 只适合盯 exporter、为什么磁盘告警要用 `predict_linear` 而不是固定阈值、以及为什么「慢」需要单独一条规则而不能靠错误率替代。

---

把 [Prometheus](https://grafana.com/oss/prometheus/?pg=you-should-know-about-these-useful-prometheus-alerting-rules&plcmt=in-text) 配好去抓取目标的指标，通常只是你整体可观测性策略的一部分。等式的另一半是：想清楚你希望指标告诉你什么，以及在什么时候、以什么频率让你知道。好在 Prometheus 让你用 [PromQL](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=you-should-know-about-these-useful-prometheus-alerting-rules&plcmt=in-text) 定义[告警规则](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/)非常容易，这样你就能知道事情是在变好、变坏，还是原地不动。

决定什么该告警、什么时候该告警，往往是「理解系统 KPI」与「依赖自己的经验和直觉」的结合。为了给你一些立刻上手的灵感，Grafana Labs 的解决方案工程团队凑了这篇短文，分享我们最喜欢的一些告警规则。

下图是这五类规则在监控栈里的位置，从「机器还在不在」逐层收敛到「用户有没有受影响」：

![五条规则分属四个层次：L0 存活（up）、L1 基础设施 USE（node_exporter）、L2 服务 RED（client library）、L3 变更抖动（kube-state-metrics）；层次越低越该做成 critical。](/images/posts/grafana/630-you-should-know-about-these-useful-prometheus-alerting-rules/01-alert-layers.svg)

## `up` 查询

**来自 Eldin：**

使用 pull 式监控系统最大的好处之一，就是你能更好地掌握服务是活着还是挂了。我认为第一个必须知道的规则就是 `up` 查询。它简单得不可思议，却又强大得不可思议。*注：我主要把它用在 exporter 上。*

```yaml
# Alert for any target that is unreachable for >1 minute.
  - alert: TargetMissing
    expr: up == 0
    for: 1m
    labels:
      severity: critical
    annotations:
      summary: “Prometheus Target Missing (instance {{ $labels.instance }})”
      description: “A Prometheus Target has gone missing, please investigate”
```

> 💡 **译注**：为什么 `up == 0` 只能算「最便宜」而不能算「最全」？因为 `up` 是 Prometheus 自己合成的指标：它记录的是「这次 scrape 有没有成功」，而不是目标内部的健康状况。进程还在、端口还通，但业务逻辑已经死了，`up` 依然是 1。Eldin 特意加的那句「我主要把它用在 exporter 上」就是这个意思——对 exporter 这类纯采集器，抓不到基本等同于它没在工作；对业务服务，还得靠 RED 指标补齐。另外 `for: 1m` 在这里不是可选项：一次网络抖动或一次热重启就会让 `up` 闪断，没有 `for` 会制造大量噪声告警。

## USE 与 RED 的告警

**来自 Mike Johnson：**

很多熟悉监控的人担心，迁移到 Prometheus 这类新平台时，自己只是在制造又一个告警泛滥的来源。有些人甚至认为，不该对指标告警，而只该对应用或服务指标告警。我们相信，你依然需要在某种程度上建立基于指标的告警……只是也许不必为 CPU 或内存的每一次波动都告警。

相反，我们建议你把精力放在 USE（基础设施的 utilization、saturation、errors）和 [RED（服务的 rate、errors、duration/延迟）](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=you-should-know-about-these-useful-prometheus-alerting-rules&plcmt=in-text) 这两组关键绩效指标上。

对于 USE 指标，`node_exporter` 会替你生成这些指标。那些「正在逼近基础设施物理上限」的告警是关键，比如内存：

```yaml
- alert: HostOutOfMemory
    expr: node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes * 100 < 10
    for: 2m
    labels:
      severity: warning
    annotations:
      summary: Host out of memory (instance {{ $labels.instance }})
      description: Node memory is filling up (< 10% left)\n  VALUE = {{ $value }}\n  LABELS: {{ $labels }}
```

或者磁盘：

```yaml
  # Please add ignored mount points in node_exporter parameters like
  # "--collector.filesystem.ignored-mount-points=^/(sys|proc|dev|run)($|/)".
  # Same rule using "node_filesystem_free_bytes" will fire when disk fills for non-root users.
  - alert: HostDiskWillFillIn24Hours
    expr: (node_filesystem_avail_bytes * 100) / node_filesystem_size_bytes < 10 and ON (instance, device, mountpoint) predict_linear(node_filesystem_avail_bytes{fstype!~"tmpfs"}[1h], 24 * 3600) < 0 and ON (instance, device, mountpoint) node_filesystem_readonly == 0
    for: 2m
    labels:
      severity: warning
    annotations:
      summary: Host disk will fill in 24 hours (instance {{ $labels.instance }})
      description: Filesystem is predicted to run out of space within the next 24 hours at current write rate\n  VALUE = {{ $value }}\n  LABELS: {{ $labels }}
```

并非所有告警都是平等的，所以有选择性很重要（你身边的 Grafana Labs 解决方案工程师可以帮你）。

关于应用层：在 Prometheus 场景下，开发者通常会用 [Prometheus 客户端库](https://prometheus.io/docs/instrumenting/clientlibs/)生成 RED 指标，以便更好地理解应用状态与性能——并且能按元数据字段（URL、host、数据中心等等）切分这些数据——从而比只靠翻日志排障更快地发现问题。

对 RED 指标来说，追踪 95 分位延迟大概长这样：

```yaml
ALERT High95thResponseTime
IF histogram_quantile(0.95, sum(rate(http_request_duration_ms_bucket[1m])) by (le, service, route, method)) > 500
  FOR 60s
  ANNOTATIONS {
    summary = "95th percentile response time exceeded on {{ $labels.service }} and {{ $labels.method }} {{ $labels.route }}",
    description = "{{ $labels.service }}, {{ $labels.method }} {{ $labels.route }} has a 95th percentile response time above 500ms (current value: {{ $value }}ms)",
  }
```

> 💡 **译注**：上面这段用的是 Prometheus 1.x 时代的 `ALERT ... IF ... FOR` 语法，现在写规则要用 `alert:` / `expr:` / `for:` 的 YAML 形式（也就是本文其他几段的样子）；照抄会加载失败。真正值得学的是查询本身的两个细节：`by (le, service, route, method)` 必须带上 `le`，否则 `histogram_quantile` 拿不到桶边界、算出来的分位数没有意义；而 `sum(rate(...))` 先按标签求和再算分位，是把「每个实例的延迟分布」聚合成「每个路由的延迟分布」的标准做法——反过来先算分位再求和，得到的数字是错的。
>
> 至于为什么磁盘那条要用 `predict_linear`：固定阈值只能告诉你「现在快满了」，而 `predict_linear(node_filesystem_avail_bytes[1h], 24*3600) < 0` 用最近一小时的趋势外推 24 小时后的剩余空间，能在盘写满之前就留出处理时间。再叠加 `node_filesystem_readonly == 0` 是为了排除只读挂载（它本来就不会再增长）。

## Pod 重启的告警

**来自 Heds Simons：**

**最初的版本：** Summit 部署得不对，初始化有问题。或者你的节点烧了。

**修改后：** 要是我早知道 Eldin 会把我们的对话原样发出来，我就不会用我伯明翰（英国）口音说话了。:D

这条告警是一个精简过的例子：用 `changes` 聚合器看指定的 pod 或容器在一段时间内重启了多少次——这里取的是最近 5 分钟。其实有理由把这个数字稍微调高一点，同时把时间窗拉长，免得新发布时误报（一般来说你自己知道什么时候在发布）。也有人主张加一个 `for` 子句，不过说实话，我们确实想知道 pod 是不是在重启，不管它在这段时间里发生了很多次还是只有几次。

```yaml
alert: ETOOMANYRESTARTS
 expr: changes(kube_pod_container_status_restarts_total{<container/pod>=~"|.*"}[5m]) > 2
 labels:
   severity: warning
 annotations:
   summary: "Pod restarts are occurring frequently"
```

## 当某个东西太慢时的告警

**来自 Éamon Ryan：**

在某个东西缺失、或者处于错误状态时告警固然很好，但当事情表现得比预期慢很多时也一定要告警。如果你的负载均衡器还活着，但每个请求都要 10 秒，这有什么意义呢？把这一点写进规则的方式取决于可用的指标，下面是一个 HAProxy 的例子：

```yaml
  - alert: HaproxyHttpSlowingDown
    expr: avg by (proxy) (haproxy_backend_max_total_time_seconds) > 1
    for: 1m
    labels:
    severity: warning
    annotations:
    summary: HAProxy HTTP slowing down (instance {{ $labels.instance }})
    description: Average request time is increasing\n  VALUE = {{ $value }}\n  LABELS: {{ $labels }}
```

## 一些最后的说明

对于我们的 [Grafana Cloud](https://grafana.com/products/cloud?pg=you-should-know-about-these-useful-prometheus-alerting-rules&plcmt=in-text) 客户，想提醒一下我们有 [Prometheus 风格的告警 UI](https://grafana.com/blog/2020/09/15/introducing-prometheus-style-alerting-for-grafana-cloud/?pg=you-should-know-about-these-useful-prometheus-alerting-rules&plcmt=in-text)、recording rules 和 Alertmanager。如果你不确定从哪开始，我们还有很漂亮的[集成](https://grafana.com/blog/2021/01/13/how-to-get-started-quickly-with-metrics-logs-and-traces-using-grafana-cloud-integrations/?pg=you-should-know-about-these-useful-prometheus-alerting-rules&plcmt=in-text)，会给你合适的 scrape 配置、规则/告警和 dashboard。如果你还没在用 Grafana Cloud，我们有[免费和付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=you-should-know-about-these-useful-prometheus-alerting-rules&plcmt=in-text)适配各种用例——[现在就去免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)。

向最好的 SE 团队致敬，谢谢他们分享自己的最爱。我们已经聊过 [Grafana transformations](https://grafana.com/blog/2021/02/24/you-should-know-about-transformations-in-grafana/?pg=you-should-know-about-these-useful-prometheus-alerting-rules&plcmt=in-text) 和 Prometheus 告警规则。接下来你想让我们聊什么，告诉我们！

## 总结

- **先分层，再写规则**：存活 → 基础设施 → 服务 → 变更，四层的 `severity` 和处理路径完全不同；把所有规则都设成 critical，等于没有 critical。
- **`for` 子句是噪声过滤器，不是可选项**：`up` 用 1 分钟、内存用 2 分钟、P95 用 60 秒，都是在「反应速度」和「抖动抑制」之间取的折中，抄规则时这三个值要按自己的抓取间隔重算。
- **`predict_linear` 比固定阈值更适合预测型场景**：磁盘这种单调增长的资源，用趋势外推才能提前 24 小时拿到工单时间窗；固定阈值只能事后通知。
- **区分「挂了」和「慢了」**：`up == 0` 和错误率都覆盖不到「在线但每个请求 10 秒」，HAProxy 那条规则补的正是这个洞。
- **别照抄文章里的查询语法**：RED 那段是 Prometheus 1.x 的 `ALERT/IF` 老写法，现代版本要用 YAML 的 `alert/expr/for`，直接把老语法贴进 `rules.yml` 会加载失败。
