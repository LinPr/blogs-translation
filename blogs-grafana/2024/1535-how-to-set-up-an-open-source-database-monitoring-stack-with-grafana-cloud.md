# 如何用 Grafana Cloud 搭建一套开源数据库监控栈

> 原文标题：How to set up an open source database monitoring stack with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-set-up-an-open-source-database-monitoring-stack-with-grafana-cloud/
> 发布日期：2024-07-23

---


## 核心要点

- Grafana Alloy 随后可以用该用户连接 Grafana Cloud，同时它提供一个可直接使用的配置块，你只需把它加到步骤 1 中已有的 Grafana Alloy 配置里
- 但通过把 Prometheus 与 Grafana Cloud 结合起来，你可以构建一个理想的替代方案，因为二者都极其灵活且免费
- 我建议沿用这个模式，因为基础指标已经提供了极好的开箱体验
- Grafana 的强大之处，很大程度上在于它背后的开源社区——这个社区提供了大量开箱即用的仪表盘、插件、exporter 与说明文档，让一百万件琐事都变得轻松
- 由于他们向金融服务业交付 SaaS 软件，每一笔交易都必须高速完成

## 导读

Grafana 的强大之处，很大程度上在于它背后的开源社区——这个社区提供了大量开箱即用的仪表盘、插件、exporter 与说明文档，让一百万件琐事都变得轻松。规模如此之大，意味着你需要的东西很可能已经存在于某处。（全文分 3 个小节展开。）

---

为说明这一点，我想分享一个示例：如何以这些工具为基础，构建一套全面的数据库监控方案。

这是一个热门用例，因为商业监控工具往往昂贵且不灵活。结果就是，组织限制了这些工具的访问范围，而本可有更多相关方从中受益。但通过把 Prometheus 与 [Grafana Cloud](https://grafana.com/products/cloud//?pg=blog&plcmt=body-txt) 结合起来，你可以构建一个理想的替代方案，因为二者都极其灵活且免费。

## 解决一个真实的数据库可观测性问题

最近，我有机会向一家组织展示如何把 Grafana 与 Prometheus 结合起来，以洞察其 Oracle 数据库的性能。主要相关方是一位高级副总裁，他需要监控公司最赚钱的软件产品的数据层。

由于他们向金融服务业交付 SaaS 软件，每一笔交易都必须高速完成。他们此前使用一个闭源工具来采集并可视化数据库的性能信息，尤其是关于性能与长耗时查询的信息。他们在 Oracle 旁边部署了一个专有 agent，并用一个前端不灵活的遗留工具来做可视化。由于成本约束与灵活性不足，他们需要迁离这套方案。作为 Grafana 与 Prometheus 的既有用户，他们正处于利用这些工具做 Oracle 数据库可观测性的绝佳位置。

我们从 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt) 与 Grafana Cloud 开始寻找方案。我们需要的东西既要足够灵活、能创建我们需要的视图，又要快速易上手。本文余下部分，我们会复现我为那位用户所做的配置，让你也能跟着搭建自己的开源数据库监控栈。

## 如何用 Alloy 与 Grafana 监控 Oracle

**Grafana Alloy** 是 OpenTelemetry（OTel）Collector 的一个开源、厂商中立的分发版。Alloy 独到地把社区中最优秀的 OSS 可观测信号组合在一起，并与 OTel Collector、Prometheus Agent 和 Promtail 完全兼容。此外，Alloy 内嵌了范围广泛的 Prometheus collector，其中就包括社区开源的 [OracleDB exporter](https://github.com/iamseth/oracledb_exporter)，这让上手更容易——我们只需部署一个二进制文件就能收集所有相关信号。

**Grafana Cloud** 是我们高性价比且灵活的 SaaS 方案，能带来快速的价值实现。Grafana Cloud 将同时充当我们的数据存储与可视化/告警方案。使用[永久免费额度](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)让我可以快速迭代，无需自己搭指标存储和 Grafana 前端可视化层。我只需按[快速开始说明](https://grafana.com/docs/alloy/latest/tutorials/get-started/)部署 Alloy，就能开始把 Oracle 指标发到云端。

### 开箱即用：第一次迭代

Grafana Cloud 让第一轮迭代跑起来变得轻而易举。我只需进入 **Home** > **Connections** > **Add new connection** > **OracleDB**，然后点击 **Configuration Details**，就能得到一套完整的简单说明，照着做几步即可。

1. **安装 Grafana Alloy。** 界面会引导你做几个交互式选择，并生成一条命令让你在目标系统上运行——在我的场景里是一台 CentOS 系统。
2. **做配置选择。** 这里会问你是否要采集扩展指标、是否要发送日志。由于我想弄清楚究竟能做到什么，我把两者都打开了。不过通常我建议你先只打开基础指标，必要时再逐步扩展。这个决定最终归结为成本。每个指标都有真实的金钱价值，只采集你会用到的指标很重要。
3. **准备我们的配置文件（以及准备好目标数据库）。** 在这个阶段，Grafana Cloud 会给出可以复制粘贴到 Oracle 中创建用户的命令。Grafana Alloy 随后可以用该用户连接 Grafana Cloud，同时它提供一个可直接使用的配置块，你只需把它加到步骤 1 中已有的 Grafana Alloy 配置里。
4. **重启 Grafana Alloy 并测试配置。** 最后一步就是重启 Grafana Alloy 并测试连接。

完成这些工作后，指标与日志就从我的 OracleDB 流入了 Grafana Cloud，我可以查看开箱即用的仪表盘。

如上图所示，该集成提供了许多有用的系统指标视图，例如打开的会话数、进程数、等待时间信息等等。

### 开箱之外：后续迭代

虽然第一次迭代就立刻展现了 Grafana 在短时间内交付价值的威力，也证明了它是一个够用的方案，但我们现在可以自由地在这个设计上迭代，把灵活性也一并交付。我建议沿用这个模式，因为基础指标已经提供了极好的开箱体验。必要时当然可以定义额外的查询与指标，但理解基础能力应当是你的首要任务。

第一次迭代的架构依赖内嵌的 OracleDB exporter 从 Oracle 数据库提取指标。然而内嵌 exporter 不允许包含自定义指标；它只导出一份固定的指标清单，详见 [OracleDB integration | Grafana Cloud documentation](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-oracledb//?pg=blog&plcmt=body-txt#metrics)。

要获得更详细的性能数据，我们需要使用上游的 OracleDB exporter，以获得定义自定义 Oracle 查询、从而产出自定义指标的灵活性。Grafana 对开放、可组合方案的坚持，让我可以轻松地关掉内嵌 OracleDB exporter，转而部署上游 exporter，并配置 Alloy 从其端点抓取指标。

要部署上游 exporter，访问 <https://github.com/iamseth/oracledb_exporter/> 拉取最新的发布版本。然后我们就可以把这个 exporter 与 Alloy 放在一起，并按 GitHub 仓库中的说明配置它。

采用这套更新后的架构，我们就能在一个简单的 yaml 文件中定义自己的自定义指标。例如，我们可以用一个块定义四个指标：

```yaml
    metrics:
    - context: "tablespace_capacity"
      labels: ["tablespace"]
      metricsdesc:
        used_value: "Gauge amount used"
        free_value: "Gauge amount free"
        total_value: "Gauge total amount"
        pfree_value: "Gauge percentage free"
      request: "SELECT fs.tablespace_name                tbspcname,
           ( df.totalspace - fs.freespace )              used_value,
           fs.freespace                                  free_value,
           df.totalspace                                 total_value,
           Round(100 * ( fs.freespace / df.totalspace )) pfree_value
        FROM   (SELECT tablespace_name,
                   Round(Sum(bytes) / 1048576) totalspace
            FROM   dba_data_files
            GROUP  BY tablespace_name) df,
           (SELECT tablespace_name,
                   Round(Sum(bytes) / 1048576) freespace
            FROM   dba_free_space
            GROUP  BY tablespace_name) fs
        WHERE  df.tablespace_name = fs.tablespace_name"
```

我们还可以这样定义另一个重要的必需指标：

```yaml
    - context: "cache_hit_ratio"
      metricsdesc:
        percentage: "Gauge metric with the cache hit ratio."
      request: "select
        Round((
        (Sum(Decode(a.name, 'consistent gets', a.value, 0))
          + Sum(Decode(a.name, 'db block gets', a.value, 0))
          - Sum(Decode(a.name, 'physical reads', a.value, 0))
        )/
        (Sum(Decode(a.name, 'consistent gets', a.value, 0))
          + Sum(Decode(a.name, 'db block gets', a.value, 0)))) *100,2) as percentage
        FROM v$sysstat a"
```

这套新架构给了我们所需的精确灵活性，得以交付客户要求的定制仪表盘。

## 从想法到方案，一路快速

把 Grafana Cloud 的速度与能力，同开源社区的广度与深度结合起来，用户就能快速为各种各样的平台交付可观测性。在这个例子里，我在几小时内就走完了从想法到方案的过程，交付了一个满足业务需求的强大方案。

我坚信 Grafana 与 Prometheus 结合起来可以交付所需的数据库监控能力。此外，Grafana Cloud 的免费额度让上手变得简单——我们已经把这一切都整理成了[直接内置在产品中](https://grafana.com/solutions/oracle-database/monitor//?pg=blog&plcmt=body-txt)的易用说明。如果你有任何问题，欢迎在 [Grafana Community Slack](https://slack.grafana.com/?pg=how-to-set-up-an-open-source-database-monitoring-stack-with-grafana-cloud&plcmt=in-text) 里问我。

下图示意两轮迭代的架构变化：

```
  第一轮：开箱即用（内嵌 exporter，固定指标集）
  ┌──────────┐   SQL    ┌──────────────────────────┐  remote_write  ┌─────────┐
  │  Oracle  │◀────────▶│ Grafana Alloy            │───────────────▶│ Grafana │
  │  数据库  │          │  内嵌 oracledb_exporter  │                │ Cloud   │
  └──────────┘          │  （指标清单固定，不可改）│                └─────────┘
                        └──────────────────────────┘

  第二轮：自定义指标（上游 exporter + 自定义查询）
  ┌──────────┐  自定义  ┌──────────────────────────┐    scrape      ┌─────────┐
  │  Oracle  │◀────────▶│ oracledb_exporter（上游）│◀───────────────│ Alloy   │
  │  数据库  │  SQL     │  ← custom-metrics.yaml   │                │         │
  └──────────┘          │     tablespace_capacity  │                └────┬────┘
                        │     cache_hit_ratio      │                     │
                        └──────────────────────────┘                     │
                                                                         ▼
                                                              ┌───────────────────┐
                                                              │ Grafana Cloud     │
                                                              │  存储 + 仪表盘    │
                                                              │  + 告警           │
                                                              └───────────────────┘
```

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

> 💡 **译注**：这篇文章给出的「先开箱、再定制」路径值得记住，核心原因是**指标是要花钱的**。Grafana Cloud 的 OracleDB 集成把 exporter 内嵌进 Alloy，省掉了单独部署与抓取配置，代价是指标清单写死——`oracledb_exporter` 的 `metrics` 配置块（`context` / `labels` / `metricsdesc` / `request`）才是它的真正能力边界：一个 `request` 里可以按 `metricsdesc` 的每一项拆出多条指标，而 `labels` 决定这些指标的维度。要加一个自定义指标，只需往 YAML 里加一个块，不用改 Alloy 的 pipeline。

---

## 总结

**关键结论**

- Grafana Alloy 随后可以用该用户连接 Grafana Cloud，同时它提供一个可直接使用的配置块，你只需把它加到步骤 1 中已有的 Grafana Alloy 配置里
- 但通过把 Prometheus 与 Grafana Cloud 结合起来，你可以构建一个理想的替代方案，因为二者都极其灵活且免费
- 我建议沿用这个模式，因为基础指标已经提供了极好的开箱体验

**行文脉络**

- 解决一个真实的数据库可观测性问题
- 如何用 Alloy 与 Grafana 监控 Oracle
- 从想法到方案，一路快速

*（本段由正文结构与核心要点自动整理。）*
