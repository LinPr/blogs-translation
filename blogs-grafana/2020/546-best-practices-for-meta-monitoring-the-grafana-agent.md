# Grafana Agent 的元监控（meta-monitoring）最佳实践

> 原文标题：Best practices for meta-monitoring the Grafana Agent
> 原文链接：https://grafana.com/blog/best-practices-for-meta-monitoring-the-grafana-agent/
> 发布日期：2020-11-19

---

## 核心要点

- 问题根源：Agent 把 Prometheus 的 pull 反转成 push，Agent 挂掉时 `up` 序列直接消失，而告警表达式没有返回值就不会触发。
- 方案 1 用 `max_over_time(up[1h]) unless up` 捕捉「刚消失」的序列，实现最快，但只在区间长度内有效，标签一变就误报。
- 方案 2 `absent()` 精确但不可扩展：主机有几台就要写几条告警规则，需靠模板或 Jsonnet 生成。
- 方案 3 `blackbox_exporter` 回到 pull，是「最正确」的做法，但需要外部探针，防火墙环境里可能做不到。
- 方案 5 最完整：用 textfile collector 造一条 `custom_server_info` 当「预期节点清单」，再用 PromQL 在 `up` 缺席时合成 0，可同时支撑告警与 uptime 计算。
- 副作用是要为去重拆成两个 `remote_write` 目标，因为 Cortex 的 HA 去重按写请求判断，混发会导致整批样本被丢弃。

## 导读

Grafana Agent 用 push 把指标送上云，省掉了 Prometheus 那套抓取与存储，但也顺手弄丢了「目标不可达」这个信号——`up` 不再等于 0，而是干脆不存在。这篇回答的是：在这种模型下，怎么监控监控者本身。作者给了五个方案，从一行 PromQL 到「静态清单 + 合成 0 值 + HA 去重」，各自标了优缺点和适用边界。读完你能判断自己该用哪一档，也能看懂方案 5 里那些看起来很奇怪的两个 `remote_write` 和双下划线标签限制。

---

*注：以下建议如有更新，请以[官方文档页](https://grafana.com/docs/grafana-cloud/agent/agent_monitoring/)为准。*

今年早些时候，我们推出了 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/)，它是 [Prometheus](https://grafana.com/oss/prometheus/) 的一个子集，为托管指标而构建，运行时内存占用很低，并使用与 Prometheus 相同的服务发现、relabeling、WAL 和 remote_write 代码。由于只保留了与 Cortex 交互所需的部分，首个版本的测试中，内存占用相比同等配置的 Prometheus 进程[最多降低了 40%](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/)。

但使用 Grafana Agent 时，[元监控](https://prometheus.io/docs/practices/alerting/#metamonitoring)的最佳实践是什么？

在 Prometheus 的[拉取（pull）模型](https://prometheus.io/docs/introduction/faq/#why-do-you-pull-rather-than-push)下，监控一个节点是否可用有很直观的办法：[`up` 指标](https://prometheus.io/docs/concepts/jobs_instances/)会为每个抓取目标自动生成，目标可达时值为 1，不可达时值为 0。

Grafana Agent 把模型反了过来，变成推送（push）模型。这意味着 Agent 在运行时 `up` 的值为 1，Agent 挂掉时这条指标根本不存在。数据缺失的问题在于：[告警引擎依赖告警表达式有返回值](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/)才会触发告警。你也需要若干个值为 0 的数据点，才能算出某段时间内的可用率（值之和 ÷ 值个数）。

> 💡 **译注**：Prometheus 的告警规则是「表达式返回非空向量才可能触发」，所以「指标不存在」和「指标值为 0」在时序库里是两种完全不同的状态：前者连序列都没有，`up == 0` 永远匹配不到它。pull 模型天然把「对端不可达」变成一个 0 值样本（抓取失败也会写一条 `up=0`），push 模型则把「对端消失」变成「一条样本都没有」——这正是本文五个方案都在解的核心矛盾。

这就引出一个问题：如果采集端 Agent、或者它所在的宿主机出了问题，你该怎么监控你的监控系统？如果你把指标托管在 [Grafana Cloud](https://grafana.com/products/cloud/) 上，那么指标送到云端之后，其可用性由 Grafana Labs 团队负责监控，你只需要操心 Agent 自身。（可以在[这里](https://grafana.com/auth/sign-up/create-user?cta=prod-cloud-hero-btn-1)注册 Grafana Cloud 的 30 天免费试用。）

相比之下，用 [Prometheus](https://grafana.com/oss/prometheus/) 时，你会通过并行运行两个 Prometheus 实例来做高可用，并让它们互相抓取来做元监控。用 Grafana Agent 时，这未必是最好的方案：Agent 的全部意义就在于每个节点以推送模型向云端自报状态。

所以，针对「监控监控 Agent」这个场景，我们需要新的方案和最佳实践。

{{< figure src="/images/posts/grafana/546-best-practices-for-meta-monitoring-the-grafana-agent/01-pull-vs-push.svg" caption="同一条 up 在两种模型下的语义差别：pull 下它记录的是对端状态（0/1 都有），push 下它只证明「我自己还活着」，Agent 一挂就连序列一起消失。" >}}

## 方案 1：max_over_time(up[]) unless up

这个巧妙的 PromQL 表达式会为「突然不再存在」的时间序列返回一个向量：

```
max_over_time(up{job="integrations/agent"}[1h]) unless up
```

我们用到了 `max_over_time()` 的区间向量（range vector），它能抓到该时间范围内存在过的所有序列。具体用哪个 [`_over_time()`](https://prometheus.io/docs/prometheus/latest/querying/functions/#aggregation_over_time) 函数其实无所谓，因为这里的 `up` 恒为 1。

我们用了 `unless` 逻辑运算符，[Prometheus 文档](https://prometheus.io/docs/prometheus/latest/querying/operators/#logical-set-binary-operators)里的描述是：

> vector1 unless vector2 得到一个向量，其中的元素来自 vector1，且 vector2 中不存在标签集完全相同的元素。两个向量中所有匹配的元素都被丢弃。

如果一条序列过去一小时内存在过**并且**当前仍然存在，它不会出现在结果集里。如果一条向量过去一小时内存在过、当前**不**存在，它就会出现在结果集里。

因此，最近存在过、而当前不存在的序列，会以值 1 被返回。

告警**最多**会在指标停止上报后 1 小时内触发——也就是你在告警表达式里设置的区间长度。

优点：

- 实现快
- 能立刻发现宕机的宿主机

缺点：

- 只在区间向量覆盖的那段时间内触发告警
- 任何标签值发生变化，都会导致表达式触发告警

记得先在配置里[启用 agent integration](https://grafana.com/docs/agent/latest/configuration/integrations)，这条指标才会被上报。

```
integrations:
  agent:
    enabled: true
```

## 方案 2：absent()

引自 [`absent()` 函数文档](https://prometheus.io/docs/prometheus/latest/querying/functions/#absent)：

> 如果传给 `absent()` 的向量没有元素，它返回一个只含 1 个元素、值为 1 的向量。这在「某个指标名与标签组合不存在任何时间序列」时用于告警很有用。

你没法写一条覆盖所有主机的告警表达式，但借助模板引擎和一些自动化，你可以生成一个规则组，里面要监控多少个对象就有多少条告警规则。

例如 Kubernetes 里的这个 [absent_alert mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin/blob/master/lib/absent_alert.libsonnet)，会为那些「一旦停止上报就需要告警」的组件各生成一条 Prometheus 告警。

下面是一个告警规则组的例子：

```
groups:
  - name: HostAvailability
    rules:
      - alert: HostAvailability
        expr: absent(up{agent_hostname="host01",environment="dev",region="us"})
        for: 10m
        labels:
          severity: critical
        annotations:
          description: |-
            Host availability for VM resources
              VALUE = {{ $value }}
              LABELS: {{ $labels }}
          summary: Host is down (host01)
      - alert: HostAvailability
        expr: absent(up{agent_hostname="host02",environment="prod",region="au"})
        for: 10m
        labels:
          severity: critical
        annotations:
          description: |-
            Host availability for VM resources
              VALUE = {{ $value }}
              LABELS: {{ $labels }}
          summary: Host is down (host02)
      - alert: HostAvailability
        ...
```

下面这个查询用来计算一周内的可用率百分比：

```
count_over_time(up{job="integrations/agent"}[1d:])
/ on () group_left
count_over_time(vector(1)[1d:])
```

要让这个查询成立，每个实例在所选时间范围内至少要有一个采样点曾经 up 过。否则你就得为每个实例把标签值硬编码进同样多的查询里，例如：

```
sum by (agent_hostname) (
  sum_over_time(
    (
    0 * absent(up{job="integrations/agent",agent_hostname="host01"})
    or
    up{job="integrations/agent",agent_hostname="host01"}
    )[1d:]
  )
)
/ on () group_left
count_over_time(vector(1)[1d:])
```

## 方案 3：blackbox_exporter

你可以用 [blackbox_exporter](https://github.com/prometheus/blackbox_exporter) 做 ICMP 检查。这是回到拉取模型，某种意义上违背了使用 Grafana Agent 的初衷。在某些环境里，受网络防火墙限制可能根本做不到。用外部 agent 做黑盒监控，才是检查主机或服务是否存活的「正确方式」。

blackbox_exporter 配置：

```
modules:
  ping_check:
    prober: icmp
    timeout: 5s
    icmp:
      preferred_ip_protocol: "ip4"
```

Prometheus 配置：

```
scrape_configs:
  - job_name: 'blackbox'
    metrics_path: /probe
    params:
      module: [ping_check]
    static_configs:
      - targets:
        - host01@clusterA@prod
        - host02@clusterA@dev
        - host03@clusterB@dev
    relabel_configs:
      - source_labels: [__address__]
        regex: (.*)@.*@.*
        replacement: $1
        target_label: server_agent_hostname
      - source_labels: [__address__]
        regex: .*@(.*)@.*
        replacement: $1
        target_label: server_cluster
      - source_labels: [__address__]
        regex: .*@.*@(.*)
        replacement: $1
        target_label: server_environment
      - source_labels: [server_agent_hostname]
        target_label: __param_target
      - target_label: __address__
        replacement: 127.0.0.1:9115  # The blackbox exporter's real hostname:port.
```

这种「用 `@` 在抓取目标里塞多段信息、再用正则拆开」的做法，写在作者的个人博客上：[Supercharge your blackbox_exporter modules](https://alexandre.deverteuil.net/post/supercharge-blackbox-exporter/)。

然后我们在 Grafana Agent 的 remote_write 部分使用这段 relabel 配置：

```
remote_write:
  write_relabel_configs:
    - regex: "server_(.*)"
      replacement: "$1"
      action: labelmap
    - regex: "server_.*"
      action: labeldrop
```

> 💡 **译注**：`labelmap` + `labeldrop` 这两步是同一个套路的两半：先把 `server_agent_hostname` 复制成 `agent_hostname`（labelmap 按正则捕获组重命名），再把带 `server_` 前缀的原标签删掉（labeldrop），于是落地后的标签名与 Agent 自己上报的 `agent_hostname` 对齐——不这么做，两条来源的序列永远 join 不上。

## 方案 4：用服务发现注册 Agent

你可以用服务发现机制（比如 [etcd](https://prometheus.io/blog/2015/08/17/service-discovery-with-etcd/) 或 [consul](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#consul_sd_config)）把待抓取的 Agent 注册进来，然后做黑盒监控，或者让 Agent 之间互相抓取，组成全互联或部分互联的 mesh。

这可能需要安装额外软件，并不理想。我没实现过这个方案，所以直接看下一个。

## 方案 5：node_exporter 的 textfile collector

用 node_exporter 的 textfile collector，我们造一条 `custom_server_info` 指标，它的标签值包含所有我们想监控的实例。这个文件的用途，是给系统一份「预期在线节点」的数据库。我们把文件分发到所有节点上，这样信息不会成为单点故障。我们利用 Cortex 里的 Prometheus HA 去重特性来对序列去重。然后用 PromQL 逻辑，在 `up` 指标缺席时合成出一个 0 值。

建议指标名用 `custom_server_info`，以符合[命名最佳实践](https://prometheus.io/docs/practices/naming/)。

我们还会加上一些标签，用来覆盖 Agent 之后设置的外部标签。这条自定义指标应该带一个公共的自定义前缀，方便 relabel。

下面是一条带 `server_` 前缀标签的自定义指标示例（为清晰起见加了换行）：

```
custom_server_info{server_agent_hostname="host01",
                   server_cluster="...",
                   server_environment="...",
                   etc.,etc.,} 1
```

{{< figure src="/images/posts/grafana/546-best-practices-for-meta-monitoring-the-grafana-agent/02-textfile-upsynthesis.svg" caption="方案 5 的数据路径：清单文件被 node_exporter 读成一条普通指标，随 Agent 一起上报，落到 Cortex 去重后由 PromQL 负责「up 缺席就补 0」。" >}}

你可以在 Grafana Agent 配置的 `remote_write` 部分使用这段 `write_relabel_configs`：

```
remote_write:
  write_relabel_configs:
    - regex: "server_(.*)"
      replacement: "$1"
      action: labelmap
    - regex: "server_.*"
      action: labeldrop
```

通过 `labelmap` 动作，我们把 `server_` 之后的部分取出来，覆盖掉不带 `server_` 前缀的标签。

现在我们有多个 Grafana Agent 实例在发送同一条时间序列，只是 `instance` 标签值不同（见 Agent 配置参考里的 `replace_instance_label` 和 `use_hostname_label`）。

处理这种序列重复有两种办法：

1. 写查询时按 `(agent_hostname)` 聚合。这不理想，因为每次查询都得做这个分组。
2. 使用 Cortex 与 Grafana Cloud Metrics 内置的 Prometheus HA 去重机制。

Prometheus HA 对的去重机制在[另一篇博客](https://grafana.com/blog/2019/10/03/deduping-ha-prometheus-samples-in-cortex/)里介绍过，也记录在 [Grafana Cloud 文档](https://grafana.com/docs/grafana-cloud/metrics/prometheus/#sending-data-from-multiple-prometheus-instances)和 [Cortex 文档](https://cortexmetrics.io/docs/guides/ha-pair-handling/)里。

在 Grafana Cloud 中，Prometheus HA 去重默认开启。你只需要给样本加上 `cluster` 和 `__replica__` 标签。

加这两个标签的常见位置是 `external_labels` 段。但那样做的话，除了被选为 master 的那个 Agent，其它 Agent 发出的**所有**指标都会被丢弃。而我们只想对 `custom_server_info` 这一条指标去重。

把 `cluster` 和 `__replica__` 标签写进 textfile collector 读取的 `.prom` 文件里也不行：以双下划线（`__`）开头的标签名是[保留给内部使用的](https://prometheus.io/docs/concepts/data_model/#metric-names-and-labels)。你可以在 Prometheus 进程内用 relabel 配置设置它们，但在 exporter 里设不了。

更进一步，去重是按序列进行的，但一个写请求里只有第一个样本会被用来检查去重标签是否存在。如果第一个样本带了这些标签，去重代码就会启动，并假定整个请求里所有样本都带这些标签（原文此处写作 read request，按上下文应为 write request）。一个写请求里的所有样本必须要么都带去重标签，要么都不带。因为这个特性在设计时，并没有考虑「一部分指标去重、一部分不去重」的用法。

> 💡 **译注**：为什么一定要拆两个 `remote_write`，而不能用一条更聪明的 relabel 规则？因为去重开关是**按请求**判定的：Cortex 只看第一个样本有没有 `__replica__`，然后对整批生效。若把 `custom_server_info` 和其余指标混在同一批里，要么整批被当成 HA 副本去重（其余指标被误删），要么整批不去重（清单失去了多副本收敛的能力）。拆成两个目标、每个目标各自过滤，是唯一能保证「批次内标签一致」的写法。

绕开它的办法，是配置两个 `remote_write` 目标：一个除了 `custom_server_info` 之外全部丢弃，并加上 `cluster` 与 `__replica__` 标签；另一个发送其余所有指标，不带这两个标签。

```
integrations:
  agent:
    enabled: true
  node_exporter:
    enabled: true
    textfile_directory: /var/local/node_exporter
  prometheus_remote_write:
    - url: https://prometheus-us-central1.grafana.net/api/prom/push
      basic_auth:
        username: $INSTANCE_ID
        password: $API_TOKEN
      write_relabel_configs:
        - source_labels: [__name__]
          regex: "custom_server_info"
          action: drop
    - url: https://prometheus-us-central1.grafana.net/api/prom/push
      basic_auth:
        username: $INSTANCE_ID
        password: $API_TOKEN
      write_relabel_configs:
        - source_labels: [__name__]
          regex: "custom_server_info"
          action: keep
        - target_label: cluster
          replacement: global
        - source_labels: [agent_hostname]
          target_label: __replica__
        - regex: "server_(.*)"
          replacement: "$1"
          action: labelmap
        - regex: "server_.*"
          action: labeldrop
```

下面是可以用在 `custom_server_info` 上的查询。它们把 `up{job="integrations/agent"}` 与 `custom_server_info` 混在一起，在 `up` 缺席时返回值为 0 的向量。

**返回 0 或 1 的查询（即时判断上下线）：**

```
 custom_server_info * 0
unless on (agent_hostname)
  up{job="integrations/agent"}
or on (agent_hostname)
  custom_server_info
```

你可以在 [Grafana Cloud 的 Prometheus 规则](https://grafana.com/docs/grafana-cloud/alerts/alerts-rules/)里加上下面这条 [recording rule](https://prometheus.io/docs/practices/rules/)，简化告警与画图查询。它把上面表达式的结果存成名为 `agent:custom_server_info:up` 的新指标，之后就能在告警查询和 Grafana 面板里使用。

```
groups:
  - name: Grafana Agent metamonitoring
    rules:
    - record: agent:custom_server_info:up
      expr: |2
          custom_server_info * 0
        unless on (agent_hostname)
          up{job="integrations/agent"}
        or on (agent_hostname)
          custom_server_info
```

没有这样一条 recording rule 的话，下面这些 PromQL 表达式在各种场景里也很有用。

**带标签选择器、返回 0 或 1 的查询：**

```
  custom_server_info{agent_hostname=~"$host"} * 0
unless on (agent_hostname)
  up{job="integrations/agent"}
or on (agent_hostname)
  custom_server_info{agent_hostname=~"$host"}
```

由于 `or` 的布尔逻辑，如果你想查询一部分主机的可用性，需要在 `or` 两侧都加上过滤条件。

**主机宕机时返回向量（从而触发告警）的告警表达式：**

```
custom_server_info unless on (agent_hostname) up{job="integrations/agent"}
```

**计算一段时间内可用率百分比的查询：**

```
(
  count_over_time(
    (
      up{job="integrations/agent"}
      and on (agent_hostname)
      custom_server_info
    )[$__interval:]
  )
  or on (agent_hostname)
  0 * custom_server_info
)
/ on (agent_hostname)
count_over_time(custom_server_info[$__interval:])
```

我们必须把分子与 `0 * custom_server_info` 做 `or`，因为 `count_over_time()` 对在所选时间范围内一个数据点都没有的序列不会返回向量。

上面的表达式里用了 PromQL [子查询](https://prometheus.io/docs/prometheus/latest/querying/basics/#subquery)（`[1d:]` 这种语法）来指定采样间隔（默认为全局求值间隔），以防 `integrations/node_exporter` 和 `integrations/agent` 两个抓取任务的抓取间隔不同。

**带标签选择器的可用率查询：**

```
(
  count_over_time(
    (
      up{job="integrations/agent"}
      and on (agent_hostname)
      custom_server_info{agent_hostname=~"$host"}
    )[$__interval:]
  )
  or on (agent_hostname)
  0 * custom_server_info{agent_hostname=~"$host"}
)
/ on (agent_hostname)
count_over_time(custom_server_info[$__interval:])
```

同样，因为 `or` 的逻辑，过滤条件要加在两侧。

## 工程路线图

我向工程团队询问了 Grafana Agent 的未来：

> 长期目标，是把 Grafana Agent 默认且推荐的运行模式变成集群化，做法是在 scraping service 模式上做第二轮迭代。做到之后，你就能用 Agent 在集群里的状态来对 Agent 下线告警：如果它自己从集群注销，那是正常关机；否则如果它不健康，就应该产生告警。

Agent 集群化的第二轮迭代目前没有排期，但已经有一些投入在做。

## 结论

监控主机、设备或服务的存活状态，最好用黑盒监控或拉取模型。Grafana Agent 把 Prometheus 的拉取模型反转成了推送模型，却没有「预期目标」的数据库。监控上下线，需要中心化地知道哪些实体应该存在。一个丢在 textfile collector 目录里的静态文件，加上一些复杂的 Agent 配置和 PromQL 表达式，就能达到目的。没有这样一份清单文件时，用一条巧妙的查询「注意到」时间序列突然消失、并在固定时间后恢复正常，也能满足你的需求。

---

## 总结

- **先接受前提**：push 模型下没有「对端不可达」这个样本，`up == 0` 这类表达式在 Agent 挂掉时永远匹配不到任何东西。
- **按需要选档**：只要「挂了立刻知道」用方案 1；要精确、可枚举用方案 2 生成规则；要算 SLA 用方案 5 的清单 + 合成 0；网络允许就用方案 3 回到黑盒探测。
- **方案 5 的代价在配置而不在查询**：textfile 分发、两个 `remote_write`、`labelmap`/`labeldrop` 三件事都不能少，少一件就会丢标签或整批样本。
- **两个容易被忽略的硬限制**：`__` 开头的标签只能在 Prometheus 进程内设置，exporter 里写不进去；HA 去重按请求判定，同一个写请求内标签必须一致。
- **`unless` 系写法的边界**：只在区间长度内有效，且标签值一变就会误报——它不是「持续不可用」的检测手段。
- 一句话：监控 push 型 Agent，本质是先造出一份「应该存在什么」的清单，再把「不存在」翻译成告警引擎看得懂的数值。
