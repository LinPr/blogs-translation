# 用更新版 MySQL 集成采集并可视化 MySQL 服务器日志

> 原文标题：Collect and visualize MySQL server logs with the updated MySQL integration for Grafana Cloud
> 原文链接：https://grafana.com/blog/collect-and-visualize-mysql-server-logs-with-the-updated-mysql-integration-for-grafana-cloud/
> 发布日期：2022-05-24

---

## 核心要点

- Grafana Cloud 的 MySQL 集成这次补上的是日志：新增一个预置的 MySQL logs 仪表盘，以及用 Grafana Agent 采集 MySQL 服务器日志的现成配置。
- 采集日志不需要新装组件，靠的是 Agent 里内嵌的 Promtail：多加一段 `logs.configs`，用 `__path__: /var/log/mysql/*.log` 指向日志文件，再用一条正则切出 `label`、`err_code`、`subsystem` 三个标签。
- 日志能和指标对齐的唯一关键，是两边共用同一组 `job` 和 `instance` 标签：日志侧在 `static_configs` 里直接写死 `job: integrations/mysql`、`instance: mysql-01`，指标侧则要用 `relabel_configs` 把 `job` 改成同名。
- 从 MySQL overview 仪表盘跳到日志仪表盘时，MySQL 实例与时间区间的上下文会自动保留，不用重新选一遍。
- 指标负责发现异常并把范围缩到某个时间和某个实例，日志负责回答「到底是什么原因」——两者是定位链路上的前后两段，不能互相替代。

## 导读

这是一次产品更新公告，但它同时给出了可用的配置：MySQL 集成原本只覆盖指标，现在把 MySQL 服务器日志也纳进来了，并配了一个可以直接用的日志仪表盘。文章真正值得记住的不是「多了个面板」，而是两条采集链路如何对齐——日志走 Agent 内嵌的 Promtail 进 Loki，指标走 `mysqld_exporter` 走 `remote_write` 进 Prometheus，中间唯一的粘合剂是 `job` 和 `instance` 这两个标签。照着这段 `config.yml` 抄一遍，你就能从「看到 QPS 掉了」直接下钻到「这几行日志说了什么」。

---

今天，我们很高兴地宣布 [MySQL 集成](https://grafana.com/solutions/mysql/monitor/?pg=blog&plcmt=body-txt) 迎来一次重要更新：新增了一个预置的 MySQL 日志仪表盘，以及用于查看和采集 MySQL 服务器日志的 Grafana Agent 配置。

该集成已经在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中可用。Grafana Cloud 是这样一个平台：它把指标、日志和 traces 与 Grafana 汇聚在一起，提供全栈可观测性。

## 为什么需要日志

在可观测性的[三大支柱](https://grafana.com/blog/2019/10/21/whats-next-for-observability/?pg=blog&plcmt=body-txt)里，[指标](https://grafana.com/docs/grafana-cloud/fundamentals/intro-to-metrics-and-visualizations/?pg=blog&plcmt=body-txt)是使用最广的一种：相比[日志](https://grafana.com/docs/grafana-cloud/logs/?pg=blog&plcmt=body-txt)和 [traces](https://grafana.com/docs/grafana-cloud/traces/?pg=blog&plcmt=body-txt)，指标更容易采集和存储，非常适合用来发现问题、一眼看清系统性能。但指标往往不足以让你理解故障的成因。

反过来，一旦你用指标把问题发生的时间和位置缩小到某个范围，日志就能告诉你关于根因的多得多的细节。

## 上手 MySQL 集成

[Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt) 是通用采集器，把各类遥测数据（包括指标、日志和 traces）发送到 Grafana Cloud 技术栈，有它一个就够了。

如果你已经在用内嵌的 Agent 集成采集 Prometheus 指标，你的 Agent 配置大概长这样：

```yaml
integrations:
    prometheus_remote_write:
        - url: https://<cloud-endpoint>/api/prom/push
    mysqld_exporter:
        enabled: true
        instance: mysql-01
        data_source_name: "root:put-password-here@(localhost:3306)/"
```

给 MySQL 加上日志，只是在 Agent 的 config.yml 里多加几行：

```yaml
metrics:
    wal_directory: /tmp/wal
logs:
    configs:
        - name: agent
          clients:
              - url: https://<cloud-logs-endpoint>/loki/api/v1/push
          positions:
              filename: /tmp/positions.yaml
          target_config:
              sync_period: 10s
          scrape_configs:
              - job_name: integrations/mysql
                static_configs:
                    - labels:
                          instance: mysql-01
                          job: integrations/mysql
                          __path__: /var/log/mysql/*.log
                pipeline_stages:
                    - regex:
                          expression: '(?P<timestamp>.+) (?P<thread>[\d]+) \[(?P<label>.+?)\]( \[(?P<err_code>.+?)\] \[(?P<subsystem>.+?)\])? (?P<msg>.+)'
                    - labels:
                          label:
                          err_code:
                          subsystem:
                    - drop:
                          expression: "^ *$"
                          drop_counter_reason: "drop empty lines"

integrations:
    prometheus_remote_write:
        - url: https://<cloud-endpoint>/api/prom/push
    mysqld_exporter:
        enabled: true
        instance: mysql-01
        data_source_name: "root:put-password-here@(localhost:3306)/"
        relabel_configs:
            - source_labels: [__address__]
              target_label: job
              replacement: "integrations/mysql"
```

上面这段额外配置，通过 Agent 内嵌的 [Promtail](https://grafana.com/docs/agent/latest/configuration/logs-config/?pg=blog&plcmt=body-txt) 定位并解析 MySQL 服务器日志。

最关键的配置点，是确保日志和指标两侧的 `job` 与 `instance` 标签彼此一致。这样才能从图表快速下钻到对应的日志，去看清到底发生了什么。

两条链路都从同一个 Agent 出发，但落到两个不同的后端：

![MySQL 集成的两条采集链路：日志由 Agent 内嵌的 Promtail 解析后写入 Loki，指标由 mysqld_exporter 抓取后 remote_write 到 Prometheus，两边靠同一组 job / instance 标签在 Grafana 里 join。](/images/posts/grafana/931-collect-and-visualize-mysql-server-logs-with-the-updated-mysql-integration-for-grafana-cloud/01-collection-path.svg)

两条链路写入的是两个不同的后端，但它们携带的 `job` 和 `instance` 值必须逐字相同，否则 Grafana 会把它们当成两台不同的实例，下钻链接就不会出现。

> 💡 **译注**：这里的「关联」并不是给每条日志打上 trace ID 这类强标识，而是靠标签做一次「软 join」——Grafana 在生成「查看日志」链接时，会把当前指标图表所用的 `job`、`instance` 以及时间范围拼进 Explore 查询。所以标签一旦不一致（哪怕只是 `job` 从 `integrations/mysql` 写成了 `mysql`），图表和日志就会各说各话。这也是为什么示例配置里要在指标侧用 `relabel_configs` 强行把 `job` 覆盖成日志侧那个值，而不是反过来指望日志去迁就 exporter 的默认标签。

关于 MySQL 集成的配置细节，可以查阅 [MySQL 集成文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-mysql/?pg=blog&plcmt=body-txt)。

如果想更全面地了解如何在 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 中关联指标、日志和 traces，我也推荐看 Andrej Ocenas 那场详细分享：[如何在 Grafana 中成功关联指标、日志与 traces](https://grafana.com/blog/2020/03/31/how-to-successfully-correlate-metrics-logs-and-traces-in-grafana/?pg=blog&plcmt=body-txt)。

## 用 MySQL 日志仪表盘开始监控

除了开箱即用的预置仪表盘、指标和告警，Grafana Cloud 的 MySQL 集成现在还打包了一个新的 MySQL 日志仪表盘。当你需要更深入地理解 MySQL 服务器上正在发生什么时，可以从 MySQL overview 仪表盘快速进入它：

有一点很重要：从一个仪表盘跳到另一个仪表盘时，MySQL 实例和时间区间的上下文会保持不变。

## 试试 MySQL 集成

带日志能力的增强版 MySQL 集成现已面向 Grafana Cloud 用户开放。如果你还没在用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，我们提供相当慷慨的永久免费额度，以及适配各种场景的套餐。[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！

这是开始观测指标、日志、traces 和仪表盘最省事的方式。

关于 Grafana Cloud 与 MySQL 的监控和告警的更多信息，可以查阅 [MySQL 集成文档](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-mysql/?pg=collect-and-visualize-mysql-server-logs-with-the-updated-mysql-integration-for-grafana-cloud&plcmt=in-text)、[MySQL 解决方案页面](https://grafana.com/solutions/mysql/monitor/?pg=collect-and-visualize-mysql-server-logs-with-the-updated-mysql-integration-for-grafana-cloud&plcmt=in-text)，或者加入 [Grafana Labs Community Slack](https://grafana.slack.com) 的 #integrations 频道。

## 总结

- **新增的是「日志」这一半，不是新采集器。** MySQL 集成原本只有指标，这次补上了日志采集配置和一个预置日志仪表盘，采集端仍然是同一个 Grafana Agent，日志由它内嵌的 Promtail 负责。
- **配置的核心是标签对齐。** 日志侧在 `static_configs` 里直接给定 `job: integrations/mysql` 和 `instance: mysql-01`；指标侧因为 `mysqld_exporter` 会自己生成 `job`，必须用 `relabel_configs` 把它覆盖成同名，两边才能 join 上。
- **切标签要克制。** 示例里的 `pipeline_stages` 只从日志行里提取 `label`、`err_code`、`subsystem`，并把纯空行丢掉；每多一个标签就是多一份索引与基数开销，MySQL 日志本身重复度很高，没有必要把整行都拆成标签。
- **适用边界。** 这套方案假设日志落在本机文件（`/var/log/mysql/*.log`），且是标准 MySQL error log 的行格式；如果你的 MySQL 跑在容器里、日志直接进了 stdout，或者用了自定义 `log_error_verbosity` 格式，正则就要跟着改。
- **它解决的是「下一步查什么」。** 指标告诉你「哪个实例、哪个时间段不对」，日志告诉你「那几行具体报了什么错」，真正的省时间处在这条下钻链路上，而不是面板本身。

一句话概括：这次更新把 MySQL 从「只能看曲线」变成「能顺着曲线翻到日志原文」，代价只是 Agent 配置里多十几行。
