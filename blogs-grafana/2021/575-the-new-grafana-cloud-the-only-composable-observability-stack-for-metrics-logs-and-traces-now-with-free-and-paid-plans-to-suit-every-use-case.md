# 全新的 Grafana Cloud：唯一可组合的 metrics、logs、traces 可观测性栈，现在免费与付费方案覆盖所有场景

> 原文标题：The new Grafana Cloud: the only composable observability stack for metrics, logs, and traces, now with free and paid plans to suit every use case
> 原文链接：https://grafana.com/blog/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/
> 发布日期：2021-01-13

---

## 核心要点

- Grafana Cloud 推出永久免费方案：10,000 series 指标、50GB 日志、500VUh k6 压测额度、指标与日志 14 天保留、最多 3 名团队成员。
- 付费方案 Pro 起价 $49/月，指标额度从每月 3,000 series 提到 15,000 series（5 倍），保留期从 3 个月延长到 13 个月。
- Pro 还包含 100GB 日志（1 个月保留）、报表与 PDF 导出、SAML/OAuth/LDAP 高级认证、数据源权限、团队协作与自定义域名。
- 计费按摄入量（ingestion）计算，因此额度可以随环境规模线性扩展，官方称多数用户每月能省下几百美元。
- 所有用户都能用到一键集成、统一的 Prometheus 风格告警、合成监控、Grafana Agent，以及 Tempo 的免费公测。
- 原 Grafana Cloud Enterprise 更名为 Grafana Cloud Advanced，同样享受 Pro 的全部升级。

## 导读

这篇是 Grafana Cloud 定价与方案的一次重构公告，回答的是「开源能不能既免费又省心」这个问题。过去的选择题是「免费但要自己搭」或者「省心但很贵」，这次的做法是两条腿都伸出去：一个永久免费的套餐把 Prometheus、Graphite、Loki、Tempo 都包进来，一个重新定价的 Pro 套餐把指标额度翻了 5 倍。读完你会知道两个套餐各自的确切额度、Pro 新增了哪些企业能力，以及 Grafana Labs 为什么认为自己运营这些开源项目比别的公司更划算。

---

开源用户常常被告知：要么自己下载下来慢慢折腾，要么去云端买一套托管方案。于是典型的选择就变成了「免费但得自己干」或者「贵但省心」。通过这次对 [Grafana Cloud](https://grafana.com/products/cloud/?pg=the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case&plcmt=in-text) 的调整，我们要让「既免费又省心」同时成立，给你一套真正的可组合可观测性方案。

首先，我们推出了全新的 Grafana Cloud 免费方案，监控需要的东西它都有：[Prometheus](https://grafana.com/oss/prometheus/?pg=the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case&plcmt=in-text) 和 [Graphite](https://grafana.com/oss/graphite/?pg=the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case&plcmt=in-text) 负责指标，[Loki](https://grafana.com/oss/loki/?pg=the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case&plcmt=in-text) 负责日志，[Tempo](https://grafana.com/oss/tempo/?pg=the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case&plcmt=in-text) 负责链路追踪，全部集成在 Grafana 里。在最近的一次 CNCF 调查中，[Prometheus 和 Grafana 是最终用户提及最多的两个可观测性工具](https://radar.cncf.io/2020-09-observability)。而在 Grafana Cloud 上，你得到的是由这些顶级开源项目的 maintainer 亲自运营的服务——他们对项目的深入理解，让我们能以任何其他公司都做不到的效率和规模来运行它们（[相关阅读](https://grafana.com/blog/2020/12/18/why-grafana-labs-delivers-the-best-prometheus-in-the-cloud/?pg=the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case&plcmt=in-text)）。

我们也升级了付费的 Grafana Cloud 方案，现在它包含一大堆新功能，指标量是原来的五倍。每月只要 $49，就能快速起步，拿到充足的指标、日志和用户额度。指标与日志按摄入量计费，所以你可以随着环境规模快速扩展。

易用、灵活、免费与透明定价并存，Grafana Cloud 提供的可观测性方案能适配每一种使用场景。

## 永久免费方案

新的 Grafana Cloud 免费方案是一个可组合的可观测性方案，指标与日志都集成在 Grafana 内，且完全由我们免费托管。我们专注于尽早把实时监控送到用户手上，同时把需要的配置压到最低。

该方案包含：

- 10,000 series 的 Prometheus 或 Graphite 指标
- 50GB 日志
- 500VUh 的 k6 压测额度
- 指标与日志 14 天保留
- 最多 3 名团队成员

## 全新的 Pro 付费方案

我们的付费方案迎来一次大改版。所有已订阅的 Cloud 客户，现在每月包含的**指标量都是原来的五倍**。

Pro 方案包含：

- 15,000 series 指标，13 个月保留（原来是 3,000）
- 100GB 日志，1 个月保留
- 报表与 PDF 导出
- 高级认证（SAML/OAuth/LDAP）
- 数据源权限
- 团队协作，含 dashboard insights 与团队在线状态
- 自定义域名

最棒的是，在新额度下，你们大多数人每月都能省下几百美元！Grafana Cloud Pro 将从本月起开始向现有用户推送。使用 Grafana Cloud Enterprise（现已更名为 Grafana Cloud Advanced）的客户，同样能享受与 Pro 方案完全相同的升级。

> 💡 **译注**：为什么「指标量」要用 series 而不是数据点来计量？一个 active series 就是一组唯一 label 组合对应的一条时间序列，它在 Prometheus / Cortex 里要常驻内存中的索引与 chunk 元数据，成本更像「按条数」而不是「按写入字节数」。所以 3,000 → 15,000 的意义不是能多存几倍数据，而是能多接几倍的服务与 label 维度——比如给每个 namespace、每个 HTTP 路由都打上标签，而不用为了省钱去砍标签或做预聚合。文章里同时说指标与日志按摄入量（ingestion）计费，两者不冲突：额度卡住的是你能同时拥有的活跃序列数（基数），账单则跟着实际写入量走。

## 所有用户都能用到的功能

这些新增与改进的功能，让 Grafana Cloud 成为一个易用、可组合的可观测性方案：

- **一键集成**：随着 Cloud 集成库不断扩充（比如 Go、MySQL、CockroachDB），用户可以拿到预配置的 dashboard，从一片空白到漂亮的 Grafana 面板和告警只需要点几下。
- **增强的告警**：在 Grafana 里直接统一管理强大的 Prometheus 风格告警规则，指标和日志都能用。
- **合成监控（Synthetic monitoring）**：从全球几十个位置探测应用和 API 端点，从用户视角观察系统与应用的性能，不需要埋任何指标。
- **[Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case&plcmt=in-text)**：这个用来把数据发往 Grafana Cloud 的轻量收集器，让安装变得更简单。
- **免费公测 [Tempo](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/?pg=the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case&plcmt=in-text)**：这是我们新的链路追踪方案。

## 选择适合你的方案

Grafana Cloud 的出身故事就是一个开源故事。和我们功能开发的路径一样，Grafana Cloud 最初也是从开源社区的痛点和需求里长出来的。当时我们想给用户一个快速把 Grafana 跑起来的方法。它是个因需要而生的产品，在当时也完全说得通，因为那时客户要的就是这个。

但随着技术演进，客户的应用和运维需求也变了。于是 Grafana Cloud 被做成了一套全栈可观测性方案，纳入更多开源技术：用 Cortex 支撑可扩展的 [Prometheus](https://grafana.com/oss/prometheus?pg=the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case&plcmt=in-text)，用 [Loki 做日志](https://grafana.com/oss/loki/?pg=the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case&plcmt=in-text)，用 [Tempo 做链路追踪](https://grafana.com/oss/tempo/?pg=the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case&plcmt=in-text)。考虑到我们的开源根脉，推出一个功能完整的免费方案是顺理成章的事。

新方案让 Grafana Cloud 比以往任何时候都更灵活。对所有现有用户，我希望 Grafana Cloud 能继续达到并超出你对「基于 Grafana 的监控方案」的期待。如果你还没在用 Grafana Cloud，[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，看看哪个方案适合你的场景。

---

## 总结

- **免费方案的门槛定得很具体**：10,000 series + 50GB 日志 + 14 天保留 + 3 个用户，足以覆盖个人项目和小团队的生产监控，而不是试用额度。
- **Pro 的升级主要在指标维度**：3,000 → 15,000 series、3 个月 → 13 个月保留，这两项决定了它能承载多少服务和多长的回溯窗口。
- **计费口径是摄入量而非主机数**：这意味着成本随实际写入量走，扩容时账单曲线和你接进来的服务量同步，而不是按节点拍脑袋。
- **企业能力下放了**：SAML/OAuth/LDAP、数据源权限、自定义域名这些原本属于 Enterprise 的能力，现在 Pro 就有；原 Enterprise 更名为 Advanced 后平滑继承。
- **生态才是护城河**：Prometheus、Graphite、Loki、Tempo 加 Grafana Agent，再加一键集成和合成监控，组合起来才叫「可组合」。
- 一句话：这次公告真正卖的不是额度，而是「不用再在免费和好用之间二选一」。
