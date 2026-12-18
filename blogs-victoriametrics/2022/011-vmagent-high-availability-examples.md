# vmagent 高可用示例

> 原文标题：vmagent High-Availability Examples
> 原文链接：https://victoriametrics.com/blog/vmagent-high-availability-examples/
> 发布日期：2022-05-10

---


## 核心要点

- vmagent 同时支持推送（push）与拉取（scrape）指标，下面是两种模式下的高可用部署示例
- 多个数据源可以通过以下受支持的推送协议同时向两组配置完全相同的 vmagent 推送数据
- 出于高可用考虑，两组必须位于不同的可用区（AZ）
- 必须在 VictoriaMetrics 侧配置 deduplication，以移除经两组 vmagent 收到的重复 sample
- 如果单个 vmagent 实例临时不可用，其余 vmagent 会继续 scrape 指标，从而避免 VictoriaMetrics 中采集数据出现空洞

## 导读

vmagent 同时支持推送（push）与拉取（scrape）指标，下面是两种模式下的高可用部署示例。（全文分 3 个小节展开。）

---

## **Push 模式与高可用**

[](https://victoriametrics.com/blog/vmagent-ha-examples/vmagent-ha-1.webp)vmagent push 模型的高可用

多个数据源可以通过以下[受支持的推送协议](https://docs.victoriametrics.com/victoriametrics/vmagent/#features)同时向两组配置完全相同的 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 推送数据：

- InfluxDB line protocol
- DataDog "submit metrics" API
- Graphite plaintext protocol
- OpenTSDB http 与 telnet 协议
- 任意 CSV
- JSON line protocol
- Prometheus remote write 协议
- Prometheus metrics exposition 格式

出于高可用考虑，两组必须位于不同的可用区（AZ）。例如当某个 AZ 中的一组不可用时，采集到的数据会继续流向另一个 AZ 中的那一组。

vmagent 组前面的 load-balancer 起到以下作用：

- 水平可扩展性。如果组内现有的 vmagent 节点达到可扩展性上限，只需添加新的 vmagent 节点即可处理更大的数据量。
- 高可用。如果单个 vmagent 不可用，load-balancer 会继续通过其余可用的 vmagent 节点路由入向数据。

vmagent 节点把入向数据推送到 VictoriaMetrics（存储数据可用[单机版](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/)或[集群版](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/)）。

必须在 VictoriaMetrics 侧配置 deduplication，以移除经两组 vmagent 收到的重复 sample。参见[如何在单机版 VictoriaMetrics 中做数据去重](https://docs.victoriametrics.com/victoriametrics/#deduplication)与[如何在 VictoriaMetrics 集群版中做数据去重](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#deduplication)。

下图示意 push 模式的高可用拓扑：

```
   数据源（多协议推送）                可用区 A                  可用区 B
   ┌──────────────┐              ┌────────────────┐      ┌────────────────┐
   │ InfluxDB 协议│──────┐       │  ┌──────────┐  │      │  ┌──────────┐  │
   ├──────────────┤      │       │  │vmagent ×N│  │      │  │vmagent ×N│  │
   │ DataDog API  │──────┼──────▶│  └────┬─────┘  │      │  └────┬─────┘  │
   ├──────────────┤      │  LB   └───────┼────────┘      └───────┼────────┘
   │ Graphite     │──────┘               │                       │
   ├──────────────┤                      └───────────┬───────────┘
   │ OpenTSDB     │                                  ▼
   ├──────────────┤                     ┌────────────────────────────┐
   │ remote_write │                     │  VictoriaMetrics           │
   └──────────────┘                     │  （单机或集群）+ 去重      │
                                        └────────────────────────────┘
```

## **中小负载下的 Pull 模式与高可用**

[](https://victoriametrics.com/blog/vmagent-ha-examples/vmagent-ha-2.webp)中小负载下 vmagent pull 模型的高可用

两个配置完全相同的 vmagent 实例 scrape 同一批目标，并把采集到的指标发送给 VictoriaMetrics（存储数据可用[单机版](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/)或[集群版](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/)）。如果单个 vmagent 实例临时不可用，其余 vmagent 会继续 scrape 指标，从而避免 VictoriaMetrics 中采集数据出现空洞。

必须在 VictoriaMetrics 侧配置 deduplication，以移除经两个 vmagent 实例收到的重复 sample。参见[如何在单机版 VictoriaMetrics 中做数据去重](https://docs.victoriametrics.com/victoriametrics/#deduplication)与[如何在 VictoriaMetrics 集群版中做数据去重](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#deduplication)。

> 💡 **译注**：为什么必须去重？这里两个 vmagent scrape 的是同一批目标、同一时刻的数据，两份 sample 的 timestamp 与值完全相同。VictoriaMetrics 的 deduplication 会按 `-dedup.minScrapeInterval`（默认等于 `scrape_interval`）在相同的 time series 上只保留一条 sample，因此副本之间不会产生额外的存储与查询干扰。

下图示意 pull 模式下两个副本共同抓取同一批目标：

```
   ┌─────────────┐          ┌─────────────┐
    │  vmagent A  │          │  vmagent B  │     两个实例配置完全相同
    │  (副本 1)   │          │  (副本 2)   │     且 scrape 同一批目标
    └──────┬──────┘          └──────┬──────┘
           │                        │
           │  scrape 相同 targets   │
           ├───────────┬────────────┤
           │           │            │
      ┌────▼───┐  ┌────▼───┐  ┌────▼───┐
      │target 1│  │target 2│  │target N│
      └────────┘  └────────┘  └────────┘
           │                        │
           └───────────┬────────────┘
                       ▼
         ┌───────────────────────────┐
         │  VictoriaMetrics + 去重   │
         └───────────────────────────┘
```

## **高负载下的 Pull 模式与高可用**

[](https://victoriametrics.com/blog/vmagent-ha-examples/vmagent-ha-3.webp)高负载下 vmagent pull 模型的高可用

如果单个 vmagent 没有足够的资源 scrape 所需的目标，可以把 scrape 目标分散到一组 vmagent 实例上。这可以通过以下命令行 flag 实现：

- `-promscrape.cluster.membersCount` —— vmagent 实例组中的成员数量
- `-promscrape.cluster.memberNum` —— vmagent 实例在组中的唯一索引
- `-promscrape.cluster.replicationFactor` —— 集群中 scrape 每个已配置目标的 vmagent 实例数量

组内每个 vmagent 实例必须拥有完全相同的 `-promscrape.config` 文件与完全相同的命令行 flag，只有 `-promscrape.cluster.memberNum` flag 例外。每个 vmagent 实例的 `-promscrape.cluster.memberNum` 取值必须在 `[0 .. promscrape.cluster.membersCount-1]` 范围内且互不相同。

在这种配置下，每个 vmagent 实例 scrape 在 `-promscrape.config` 中定义的全部 scrape 目标（包括动态发现的目标）中的 `promscrape.cluster.replicationFactor / promscrape.cluster.membersCount` 部分。

如果 `-promscrape.cluster.replicationFactor` 被设为大于 1 的值，则必须在 VictoriaMetrics 侧配置 deduplication，以移除从 vmagent 副本收到的重复 sample。参见[如何在单机版 VictoriaMetrics 中做数据去重](https://docs.victoriametrics.com/victoriametrics/#deduplication)与[如何在 VictoriaMetrics 集群版中做数据去重](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#deduplication)。

下图示意分片与副本因子如何共同决定每个 vmagent 的抓取范围：

```
   membersCount = 4, replicationFactor = 2

   全部 scrape 目标（1/N 片 + 副本）

   ┌───────────────┬───────────────┬───────────────┬───────────────┐
   │   分片 0      │   分片 1      │   分片 2      │   分片 3      │
   └───────┬───────┴───────┬───────┴───────┬───────┴───────┬───────┘
           │               │               │               │
      ┌────▼────┐     ┌────▼────┐     ┌────▼────┐     ┌────▼────┐
      │memberNum│     │memberNum│     │memberNum│     │memberNum│
      │    0    │     │    1    │     │    2    │     │    3    │
      └────┬────┘     └────┬────┘     └────┬────┘     └────┬────┘
           │               │               │               │
           └──── 每个实例还会当作 ─────────┴───────────────┘
                 其他实例的副本（replicationFactor=2）

   每个实例实际 scrape 的目标数 = 全部目标 × 2 / 4 = 全部目标的 50%
```

试用一下，欢迎在下方评论区分享反馈或提出问题。我们很想知道你的使用体验！

---

## 总结

**关键结论**

- vmagent 同时支持推送（push）与拉取（scrape）指标，下面是两种模式下的高可用部署示例
- 多个数据源可以通过以下受支持的推送协议同时向两组配置完全相同的 vmagent 推送数据
- 出于高可用考虑，两组必须位于不同的可用区（AZ）

**行文脉络**

- **Push 模式与高可用**
- **中小负载下的 Pull 模式与高可用**
- **高负载下的 Pull 模式与高可用**

*（本段由正文结构与核心要点自动整理。）*
