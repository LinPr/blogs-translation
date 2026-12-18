# Grafana Loki 2.8 发布：TSDB 正式 GA、LogQL 增强，可扩展模式新增第三个目标

> 原文标题：Grafana Loki 2.8 release: TSDB GA, LogQL enhancements, and a third target for scalable mode
> 原文链接：https://grafana.com/blog/grafana-loki-2-8-release-tsdb-ga-logql-enhancements-and-a-third-target-for-scalable-mode/
> 发布日期：2023-04-07

---

## 核心要点

- TSDB 索引正式从 Experimental 毕业为 GA：Grafana 自家所有 Loki 环境都已运行 TSDB，官方建议所有用户跟进，可显著缩小对象存储占用并降低查询期资源消耗
- LogQL 新增 `sort` / `sort_desc` 排序函数与 `drop` 标签丢弃表达式，后者让日志查询也能像指标查询一样在管道里删标签
- 新增 7 组模板函数：`count`、`urlencode`/`urldecode`、`bytes`、`duration`、`unixEpochMillis`/`unixEpochNanos`、`toDateInZone`、`b64Enc`/`b64dec`
- 可扩展模式（simple scalable deployment）从 read / write 两个目标扩为 read / write / backend 三个目标，读路径可作为 Deployment 运行并更容易自动扩缩
- Helm chart 已同步三目标模式，且不破坏现有两目标部署；上述能力同时包含在基于 Loki 2.8 的 Grafana Enterprise Logs 1.7 中

## 导读

Loki 2.8 是一次以「易用性」为主线的版本：索引层把 2.7 引入的 TSDB 正式转正，查询层补齐了排序、删标签和一批字符串/时间转换函数，部署层则给可扩展模式加了第三个目标 backend，让读路径终于能当无状态 Deployment 来扩缩。文章不长，但每一条都对应真实运维痛点——索引占用的对象存储账单、日志查询里多余的标签、以及「读组件没法跟着流量水平扩容」。读完你能判断该不该在本季度把集群切到 TSDB，以及升级 Helm chart 时需要注意什么。

---

[Grafana Loki 2.8](https://github.com/grafana/loki/releases) 来了——它至少比 Loki 2.7 好上 0.1！

玩笑归玩笑，这个版本包含了一批用户会喜欢的改进。除了把 TSDB 索引从 Experimental 毕业为 General Availability，我们还加了不少好用的 LogQL 特性，并让 [Loki](https://github.com/grafana/loki) 的部署与管理体验轻松了许多。

本次发布同时也标志着 Grafana Enterprise Logs（GEL）1.7 的发布。请注意，这里讨论的所有特性都同时属于 Loki 2.8 和 GEL 1.7。为简洁起见，后文统一只提 Loki 2.8。

开始吧！

## 易用性更新：TSDB 与 LogQL

我们一直努力在每个版本里带来有助于易用性和性能的特性，Loki 2.8 也不例外。以下是几个亮点：

### TSDB 不再是实验特性

在 Loki 2.7 的发布中，我们着重介绍了新的 [TSDB 索引](https://grafana.com/blog/2022/12/01/grafana-loki-2.7-release/)以及它带来的性能收益。在 Loki 2.8 中，我们很高兴地宣布：`experimental` 标记被去掉了。

TSDB 索引直接受 [Prometheus TSDB 存储格式](https://prometheus.io/docs/prometheus/latest/storage/)启发，能大幅缩减对象存储占用，并帮助降低查询时的资源消耗。我们自己在所有 Loki 环境中都运行 TSDB 索引，也鼓励你这么做！如果你还没开始，请看看我们的 [TSDB 文档](https://grafana.com/docs/loki/latest/operations/storage/tsdb/)。

> 💡 **译注**：为什么换个索引格式能同时省存储又省查询开销？Loki 此前的默认索引是 boltdb-shipper：索引按天切成一个个 boltdb 文件放在对象存储里，查询时 querier 往往要把整个周期的索引文件拉下来查。TSDB 借用了 Prometheus 的索引布局，把符号表（symbols）、标签与 chunk 引用（label index）和按时间的 series 数据（postings）分开存，并在文件内建了索引；查询只需读时间范围内相关的那几个块，不必整份下载。这就是「存储更小 + 查询更轻」的由来，也是官方自己把所有 Loki 环境都切到 TSDB 的原因。

### LogQL 增强

Loki 2.8 给 [LogQL](https://grafana.com/docs/loki/latest/logql/)——Loki 那门受 PromQL 启发的查询语言——带来了几处值得注意的新增。例如，新的 `sort` 和 `sort_desc` 函数可以按元素的值对向量排序。另外，你现在可以在查询管道里用 `drop` 表达式丢弃标签。在此之前，要移除结果里的标签通常得借助聚合函数——而对日志查询来说这是做不到的。现在无论指标查询还是日志查询，都可以用 `drop` 移除结果中的标签。更多示例见我们的[日志查询文档](https://grafana.com/docs/loki/latest/logql/log_queries/#drop-labels-expression)。

我们还新增了一批模板函数：

- [count](https://grafana.com/docs/loki/latest/logql/template_functions/#count) 统计某次正则匹配出现的次数
- [urlencode/urldecode](https://grafana.com/docs/loki/latest/logql/template_functions/#urlencode) 对字符串做 URL 编码或解码
- [bytes](https://grafana.com/docs/loki/latest/logql/template_functions/#bytes) 把 `3kB` 这类人类可读的字节串转成 `3000`
- [duration](https://grafana.com/docs/loki/latest/logql/template_functions/#duration) 把人类可读的时间串转成秒数，例如 `5 m` 变成 `300`
- [unixEpochMillis/unixEpochNanos](https://grafana.com/docs/loki/latest/logql/template_functions/#unixepochmillis) 是现有 [unixEpoch](https://grafana.com/docs/loki/latest/logql/template_functions/#unixepoch) 的扩展，可以把日期值转成 unix 毫秒或纳秒
- [toDateInZone](https://grafana.com/docs/loki/latest/logql/template_functions/#todateinzone) 与 [toDate](https://grafana.com/docs/loki/latest/logql/template_functions/#todate) 类似，但允许你指定时区
- [b64Enc/b64dec](https://grafana.com/docs/loki/latest/logql/template_functions/#b64dec) 用于对字符串做 base64 编码或解码

最后，LogQL 也加入了 prettifier（格式化器），思路来自 PromQL prettifier，用于改善 LogQL 的可读性与执行流程的呈现。这个 prettifier 以 Loki API 端点的形式暴露，同时也集成在 LogCLI 里。（这项能力未来会直接内置到 Grafana 中！）

下面是 prettifier 的一个实际效果：

**格式化前**

```
quantile_over_time(0.99,{container="ingress-nginx",service="hosted-grafana"}| json| unwrap response_latency_seconds| __error__=""[1m]) by (cluster)
```

**格式化后**

```
quantile_over_time(
  0.99,
  {container="ingress-nginx", service="hosted-grafana"} | json
    | unwrap response_latency_seconds
    | __error__="" [1m]
) by (cluster)
```

## 可扩展模式新增第三个目标

Loki 团队已经把可扩展模式（也叫[简单可扩展部署](https://grafana.com/docs/loki/latest/fundamentals/architecture/deployment-modes/#simple-scalable-deployment-mode)）当作大多数场景下运行 Loki 的最佳方式。可扩展模式把一个灵活但略显复杂的部署收敛成两个组件，用户只需关心「read」和「write」。

这种简化大幅降低了部署难度，也在社区里被证明非常成功；但我们仍然想在不过度增加复杂度的前提下给用户更多弹性。因此 Loki 2.8 给可扩展部署模式增加了第三个组件：「backend」。这样读路径就可以作为 Deployment 运行，也更容易自动扩缩。这同时让 Loki 与姊妹项目 [Grafana Mimir](https://grafana.com/oss/mimir/) 团队的做法对齐——Mimir 的可扩展部署同样采用三目标模型。

![Loki 2.8 的三目标划分：原本只有 read / write 两个目标，新增的 backend 承接后台任务，read 于是可以直接作为 Deployment 运行并自动扩缩。](/images/posts/grafana/1155-grafana-loki-2-8-release-tsdb-ga-logql-enhancements-and-a-third-target-for-scalable-mode/01-three-targets.svg)

伴随这次改动，我们也更新了 Helm chart 来体现三目标模式，但做法上保证不会破坏仍在用 read/write 两目标模式部署的用户。正如我们[在 12 月宣布的](https://grafana.com/blog/2022/12/19/the-only-helm-chart-you-need-for-grafana-loki-is-here/)，Loki 已统一到单一 Helm chart，我们认为它最能反映用户群体的共同需求。这正是 Grafana Labs 希望与社区一起投入、把 Loki 变得更易运维的方向。请阅读我们的[迁移文档](https://grafana.com/docs/loki/latest/installation/helm/migrate-to-three-scalable-targets/)，了解如何从两目标切到三目标可扩展模式。

## 现在就试试 Loki 2.8

感谢所有持续帮助这个项目成长的 Grafana Loki 用户与贡献者。

如果你在运行 Loki，请务必看看[发布说明](https://grafana.com/docs/loki/latest/release-notes/v2-8/)和[升级指南](https://grafana.com/docs/loki/latest/upgrading/#250)，了解今天就开始用 Grafana Loki 2.8 的更多细节！

如果你在运行 Grafana Enterprise Logs，请务必看看 GEL 1.7 的[发布说明](https://grafana.com/docs/enterprise-logs/latest/release-notes/v1-7/)和[文档](https://grafana.com/docs/enterprise-logs/latest/)——它基于 Loki 2.8，因此你可以享受上游开源项目的全部这些出色改动！

*[Grafana Cloud](https://grafana.com/products/cloud/) 是上手指标、日志、trace 与仪表盘最轻松的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user)！*

---

## 总结

- **TSDB 是这次升级的真正主角**：它不只是「换了个索引格式」，而是把 Loki 的索引从「按天整块下载」变成「按时间范围读相关块」，存储与查询成本一起下降。官方自己在全量环境里跑，说明成熟度已经够用。
- **LogQL 的 `drop` 补上了一个长期缺口**：日志查询此前无法在管道里删标签（只能靠聚合），现在 `drop` 让日志与指标查询的行为对齐，配合 `sort` / `sort_desc` 与新增模板函数，日志在 Grafana 里可以直接当结构化数据加工。
- **三目标是「简化」与「弹性」的折中**：两目标模式好懂但读路径不好扩，微服务模式灵活但组件太多；backend 把后台任务从读写两侧剥离，read 于是变成无状态 Deployment，可以跟着流量水平扩缩。
- **迁移成本可控**：Helm chart 保持向后兼容，两目标部署升级 chart 不会被打断，需要时再按迁移文档切到三目标。
- 一句话：Loki 2.8 没有堆新功能，而是把 2.7 埋下的索引伏笔和部署体验一起收了尾——升级优先级对日志量大、对象存储账单高的团队尤其高。
