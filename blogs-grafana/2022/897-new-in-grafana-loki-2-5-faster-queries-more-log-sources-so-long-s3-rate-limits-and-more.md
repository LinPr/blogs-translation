# Grafana Loki 2.5 新特性：更快的查询、更多日志来源、告别 S3 限流

> 原文标题：New in Grafana Loki 2.5: Faster queries, more log sources, so long S3 rate limits, and more!
> 原文链接：https://grafana.com/blog/new-in-grafana-loki-2-5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more/
> 发布日期：2022-04-12

---

## 核心要点

- Loki 2.5 在 v2.4 到 v2.5 之间合入了近 500 个 PR，主题是性能、运维简易性与更多采集方式。
- 新增 V12 存储 schema，用更多前缀来存放 chunk，绕开 S3 的「每前缀」限流；实测读请求可突破每秒 5,500 次的限制。
- Promtail 新增三条采集路径：直连 Docker Daemon API、直拉 Cloudflare logpull API、通过 UDP 直接接收 GELF。
- 正则表达式与二元运算都做了专门的性能优化，此前连「把查询结果除以 1000」都会明显变慢。
- 把 Tempo 里验证过的 hedged requests 引入 Loki，用于压制长尾延迟，默认关闭，需显式开启。
- 新增匿名使用统计上报，可通过 `analytics.reporting_enabled: false` 关闭；GEL 1.4 基于 Loki 2.5，继承全部特性。

## 导读

这是一篇版本发布说明，但它给出的信息量比一般 changelog 大得多：每条特性都附了实现 PR，且解释了「为什么以前慢」。文章结构很清楚——性能优化（正则、二元运算、hedged requests）、存储（V12 schema 与 S3 前缀限流）、采集（Promtail 的三条新路）、运维（SSD 模式的 Helm chart），最后是使用统计与升级指引。如果你正在用 Loki 2.4 或更早版本，最该关注的是 V12 schema：它是唯一需要主动规划才能吃到收益的改动，其余多数是升级即生效。

---

我很高兴向大家介绍最新的 [Grafana Loki](https://grafana.com/oss/loki/?pg=new-in-grafana-loki-2-5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more&plcmt=in-text) 版本——2.5！从 [v2.4](https://grafana.com/blog/2021/11/10/loki-2.4-is-easier-to-run-with-a-new-simplified-deployment-model/?pg=new-in-grafana-loki-2-5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more&plcmt=in-text) 到现在，[Loki](https://github.com/grafana/loki) 之间投入了巨量的工作，[近 500 个 PR](https://github.com/grafana/loki/compare/v2.4.0...v2.5.0)。这个版本的主题是：更好的性能、持续的运维简易性，以及更多把日志送进来的方式。

我们也发布了自托管、企业就绪版本 Loki 的新版本——[Grafana Enterprise Logs](https://grafana.com/products/enterprise/logs/?pg=blog&plcmt=body-txt)（GEL）。GEL 1.4 构建在 Loki 2.5 之上，这意味着它继承了下面要讲的全部特性、增强与 bug 修复。为简洁起见，全文我会统一说 Loki 2.5，但凡是 Loki 2.5 提到的内容同样适用于 GEL 1.4。

我通常对性能改进最兴奋，那就从性能开始。

## Grafana Loki 的性能改进

### 正则表达式

在排查一些正则表达式查询的高 CPU 占用后，[Bryan Boreham](https://github.com/bboreham) 深入研究了 Go 的正则表达式包，并带回了[若干优化](https://github.com/grafana/loki/pull/5315)来提升 Go regex 的性能。如果你想了解更多，Bryan 在 [FOSDEM 2022](https://fosdem.org/2022/schedule/event/go_finite_automata/) 上有一场非常精彩的深入讲解。

### 二元运算

有个问题困扰我们很久了：为什么 Loki 里的二元运算看起来这么慢？像把查询结果除以 1,000 这样简单的操作，都可能让返回结果明显变慢。我们一直没有优先排查这个问题，直到最近 [Owen Diehl](https://github.com/owen-d) 看了看，发现了[一系列问题与优化空间](https://github.com/grafana/loki/pull/5317)，从而显著提升了任何带二元运算的查询的性能。

### Hedged requests

这个功能最初引入 [Grafana Tempo](https://grafana.com/blog/2021/08/27/grafana-tempo-1.1-released-new-hedged-requests-reduce-latency-by-45/?pg=new-in-grafana-loki-2-5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more&plcmt=in-text)，用于削减查询的长尾延迟，现在我们把它也加到了 Grafana Loki 中。该功能目前默认关闭，你可以在配置中[启用 hedged requests](https://grafana.com/docs/loki/latest/configuration/?pg=new-in-grafana-loki-2-5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more&plcmt=in-text#hedging)。

> 💡 **译注**：hedged request 的思路是「同一份请求，发两份」。客户端先向一个副本发出请求，如果在设定的延迟阈值内没返回，就再向另一个副本发一份同样的请求，谁先回来用谁的结果。它并不减少总工作量（反而多花一点资源），换来的是把极少数慢副本造成的高分位延迟削掉——所以叫「对冲」而不是「重试」：重试是失败后才做，对冲是还没失败就先补一手。对 Loki 这种一个查询要扇出到多个 store-gateway/ingester 的场景，尾延迟往往由最慢的那个副本决定，这正是它有效的原因。

## S3 的新存储 schema

我们看到了也听到了不少关于限流和 S3 的问题。为了更好支撑针对 S3 对象存储的高吞吐查询，Grafana Loki 2.5 引入了[新的 V12 存储 schema](https://github.com/grafana/loki/pull/5054)。存储 schema 决定 Loki 如何把数据存进对象存储。简而言之，这处改动让 V12 使用更多的「前缀」来存放 chunk，从而在 S3 上获得更高性能，同时避开 S3 施加的每前缀限流。

在我们的测试中，我们得以把读请求推到超过每秒 5,500 次的限制之上。

关于[更换 schema](https://grafana.com/docs/loki/latest/operations/storage/schema/?pg=new-in-grafana-loki-2-5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more&plcmt=in-text) 的细节，请查阅文档。

## 在 Loki 中摄取更多日志

在 Grafana Loki 2.5 中，通过 Promtail agent 把日志送进 Loki 的方式多了几种：

### 直接从 Docker Daemon 做服务发现与 API 尾部读取

这可以有几种用法：你可以用 Promtail 的 file target 做服务发现，类似我们通常做 Kubernetes 日志尾部读取的方式——Docker daemon 能给出唯一的容器 ID，用它可以构造出磁盘日志文件的路径。

不过，也可以[配置一个全新的抓取目标](https://grafana.com/docs/loki/next/clients/promtail/configuration/?pg=new-in-grafana-loki-2-5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more&plcmt=in-text#docker_sd_config)，直接从 Docker Daemon 的 API 拉取日志。这样就完全不需要直接访问磁盘文件，也大大简化了在 Docker 中配置和运行 Promtail。

### 直接从 Cloudflare 拉取日志

Promtail 已扩展为可以直接通过 Cloudflare 的 [logpull API](https://developers.cloudflare.com/logs/logpull/) 拉取日志。请查阅[文档](https://grafana.com/docs/loki/next/clients/promtail/scraping/?pg=new-in-grafana-loki-2-5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more&plcmt=in-text#cloudflare)试用。

### 在 Promtail 中直接接收 Graylog Extended Log Format（GELF）

Promtail 现在可以开放一个端口，通过 UDP 直接接收 GELF 消息。这对已有此类基础设施的用户很有用，也适用于一些把 GELF 作为导出格式、但（暂时）还不原生支持 Loki 的第三方服务。

下图是这三条新采集路径与既有写入链路的连接关系：

![Docker Daemon、Cloudflare logpull、GELF over UDP 三条新路径都在 Promtail 侧收口，下游仍是同一套 distributor → ingester → 对象存储的写入路径。](/images/posts/grafana/897-new-in-grafana-loki-2-5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more/01-ingest-paths.svg)

## Simple Scalable Deployment（SSD）改进与新 Helm chart

在 Grafana Loki 2.4 中，我们引入了 [SSD 运行模式](https://grafana.com/docs/loki/latest/fundamentals/architecture/deployment-modes/?pg=new-in-grafana-loki-2-5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more&plcmt=in-text#simple-scalable-deployment-mode)，它介于单二进制 Loki 与完整的微服务部署之间。我们对 SSD 模式非常满意，它看起来确实是 Loki 运维的未来：无论云原生 Kubernetes 安装，还是直接跑在机器上（无需 Kubernetes），都能更容易地把 Loki 运行在更大的规模上。

对于在 Kubernetes 中并想尝试它的用户，SSD 模式有了新的 [Helm Chart](https://github.com/grafana/helm-charts/tree/main/charts/loki-simple-scalable)。对企业版用户，我们还新增了[用于以 SSD 模式部署 Grafana Enterprise Logs 的 Helm Chart](https://github.com/grafana/helm-charts/tree/main/charts/enterprise-logs-simple/)。

如果你想看在 Docker 中如何以 SSD 模式运行 Loki 与 GEL，请看 Trevor Whitney 的[这篇关于 Grafana Loki 与 Grafana Enterprise Logs 的博客](https://grafana.com/blog/2021/11/18/video-the-new-simple-scalable-deployment-for-grafana-loki-and-grafana-enterprise-logs/?pg=new-in-grafana-loki-2-5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more&plcmt=in-text)。

## 使用统计上报

Grafana Loki 2.5 包含了我们新增的代码，用于向 Grafana Labs 上报匿名使用统计。我们[创建了一个 issue 说明这项改动的意图](https://github.com/grafana/loki/issues/5062)，最终实现的内容[可以在源码中看到](https://github.com/grafana/loki/blob/v2.5.0/pkg/usagestats/stats.go#L75)。

使用统计有助于提供关于人们如何使用 Loki、Loki 团队应把功能与文档重点放在哪里的匿名信息。*不会收集任何隐私信息，所有上报完全匿名。*

如果可能的话，我们请求你保留使用统计功能开启，帮助我们更多地了解 Loki！我们也在研究如何把这些信息分享给社区，让每个人都能看着 Loki 成长。

如果你*不希望*参与使用统计上报，[可以在配置中关闭该功能](https://grafana.com/docs/loki/latest/configuration/?pg=new-in-grafana-loki-2-5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more&plcmt=in-text#analytics)：

```yaml
analytics:
  reporting_enabled: false
```

## 结语

感谢所有持续帮助项目成长的 Grafana Loki 用户与贡献者。我们的团队正在快速扩张以跟上需求，我们都对 Loki 的未来无比兴奋。事实上，我们已经有宏大的计划来进一步改进 Loki 的存储、用户体验与运维体验，以确保它继续稳居对象存储日志方案的顶端。

如果你在运行 Loki，请务必查看[发布说明](https://grafana.com/docs/loki/latest/release-notes/v2-5/?pg=new-in-grafana-loki-2-5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more&plcmt=in-text)与[升级指南](https://grafana.com/docs/loki/latest/upgrading/?pg=new-in-grafana-loki-2-5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more&plcmt=in-text#250)，了解今天就开始使用 Grafana Loki 2.5 的更多细节。

如果你在运行 Grafana Enterprise Logs，请务必查看 GEL 1.4 的[发布说明](https://grafana.com/docs/enterprise-logs/latest/release-notes/v1-4/?pg=blog&plcmt=body-txt)与[文档](https://grafana.com/docs/enterprise-logs/latest/?pg=blog&plcmt=body-txt)。GEL 1.4 基于 Loki 2.5，你可以享受上游 OSS 项目的全部出色改动。

想看 Grafana Loki 2.5 最新特性的完整演示，请参加我们在 4 月 20 日举办的「[Getting started with logging and Loki](https://grafana.com/go/webinar/getting-started-with-logging-and-grafana-loki/?pg=blog&plcmt=body-txt)」网络研讨会。今天就免费注册！

上手 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 最简单的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，它提供[免费与付费方案](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=blog&plcmt=body-txt)以适配各种使用场景。如果你还没在用 Grafana Cloud，[现在就可以免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=body-txt)。

---

## 总结

- **升级即得的部分**：正则与二元运算的优化、hedged requests（需手动开启）、使用统计上报（可关）。这些不需要改 schema，也不会动数据布局。
- **需要主动规划的部分**：V12 存储 schema。它靠增加 chunk 的路径前缀来分散 S3 的请求，从而绕开每前缀限流；但换 schema 意味着数据布局变更，应按官方 schema 文档规划的周期来切，而不是随手改配置。注意限流是按前缀计的，不是按桶——这是理解 V12 收益的前提。
- **采集侧的成本最低**：如果日志在 Docker 容器里、在 Cloudflare 边缘，或来自只会吐 GELF 的老系统，这三条新路径都能省掉一个中转组件，且不需要 Loki 侧做任何改动。
- **别把 SSD 当成「简化版微服务」**：它是单二进制与全微服务之间的第三种运行模式，在 Kubernetes 之外也能跑，这正是它被称为 Loki 运维未来的原因。
- **GEL 用户不必等**：GEL 1.4 直接基于 Loki 2.5，特性对齐，不需要分别评估两套版本。
