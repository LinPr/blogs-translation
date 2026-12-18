# KubeCon + CloudNativeCon 前瞻：Grafana Labs 团队成员聊 Prometheus、Cortex 与 OpenMetrics

> 原文标题：KubeCon + CloudNativeCon preview: Grafana Labs team members talk about Prometheus, Cortex, and OpenMetrics
> 原文链接：https://grafana.com/blog/kubecon-cloudnativecon-preview-grafana-labs-team-members-talk-about-prometheus-cortex-and-openmetrics/
> 发布日期：2020-08-15

---

## 核心要点

- KubeCon + CloudNativeCon EU 2020 于下周转为线上举办，Grafana Labs 有 5 场演讲，全部围绕 Prometheus、Cortex 与 OpenMetrics。
- Marco Pracucci 与 HashiCorp 的 Thor Hansen 讲基于 Thanos 和 Prometheus TSDB 的实验性 Cortex blocks storage，目标是在不牺牲扩展性与性能的前提下降低 Cortex 的运维成本。
- Ganesh Vernekar 的演讲直指 Prometheus OOM 的主因：head block 里时间序列太多，而 head block 在落盘成 block 之前必须常驻内存；改进方向是把 head block 的一部分更早持久化，同时降低内存占用与重启时间。
- Björn Rabenstein 认为直方图「简单、强大但限制得令人抓狂」，核心问题在于每个 bucket 的高成本，他将分享如何把高效的高分辨率直方图带给 Prometheus。
- Richard Hartmann 与 Brian Brazil 的 OpenMetrics 入门会回答三个 FAQ：是否需要重写现有埋点、迁移需要什么、你的监控系统是否会支持。
- Expo Hall 里的 Prometheus Booth 将有 Goutham Veeramachaneni、Richard Hartmann、Björn Rabenstein 值守。

## 导读

这篇是 2020 年 KubeCon + CloudNativeCon EU（线上）的参会指南，回答的是「Grafana Labs 的人在哪、讲什么、值不值得听」。五场演讲串起来其实是 2020 年年中 Prometheus 生态的三个真问题：Cortex 如何用 blocks storage 降低运维成本、Prometheus 为什么会被 head block 撑爆内存、直方图为什么在分辨率与成本之间难以两全。读完你能判断哪几场与自己手上的问题相关，也能顺带了解 OpenMetrics 落地时的常见疑问。

---

KubeCon + CloudNativeCon EU 下周就要以线上的形式举办了，Grafana Labs 的团队成员也会加入这场数以千计的云原生爱好者的线上聚会。现在加入还不算晚，你仍然可以[在这里注册](https://events.linuxfoundation.org/kubecon--cloudnativecon-europe/register/)。

以下是会议期间你可以找到 Grafana Labs 团队成员的地方：

## 演讲

### [扩展 Prometheus：我们如何把一些 Thanos 塞进 Cortex](https://sched.co/Zeuw)

**周二，8 月 18 日 @ 17:45 - 18:20 CEST** Grafana Labs 软件工程师、[Cortex](https://github.com/cortexproject/cortex) maintainer [Marco Pracucci](https://grafana.com/author/marco/?pg=kubecon-cloudnativecon-preview-grafana-labs-team-members-talk-about-prometheus-cortex-and-openmetrics&plcmt=in-text) 与 HashiCorp 的 Thor Hansen 联手，介绍新的实验性 [Cortex blocks storage](https://cortexmetrics.io/docs/blocks-storage/)，它基于 [Thanos](https://github.com/thanos-io/thanos) 和 [Prometheus](https://grafana.com/oss/prometheus/?pg=kubecon-cloudnativecon-preview-grafana-labs-team-members-talk-about-prometheus-cortex-and-openmetrics&plcmt=in-text) TSDB。目标：在不牺牲扩展性与性能的前提下降低 Cortex 的运维成本。两人还会分享大规模运行 Cortex 的经验教训。

### [Prometheus 深潜](https://sched.co/Zey2)

**周三，8 月 19 日 @ 13:45 - 14:20 CEST** Grafana Labs 软件工程师、Prometheus maintainer [Goutham Veeramachaneni](https://grafana.com/author/goutham/?pg=kubecon-cloudnativecon-preview-grafana-labs-team-members-talk-about-prometheus-cortex-and-openmetrics&plcmt=in-text) 将与 Red Hat 的 Bartlomiej Plotka 合作，介绍 Prometheus 的高级用例。参会者还有机会在结尾的 Q&A 环节向 Prometheus maintainer 提问。

### [让 Prometheus 少用内存、更快重启](https://sched.co/Zeih)

**周四，8 月 20 日 @ 13:00 - 13:35 CEST** Grafana Labs 软件工程师、Prometheus 存储引擎 maintainer [Ganesh Vernekar](https://grafana.com/author/ganesh/?pg=kubecon-cloudnativecon-preview-grafana-labs-team-members-talk-about-prometheus-cortex-and-openmetrics&plcmt=in-text) 将聊导致 Prometheus 服务器内存耗尽的最常见问题：head block 里的时间序列太多。head block 是内部 TSDB 中存放最新数据的那部分，在合并落盘成 block 之前必须一直留在内存里。他会讲讲正在进行的工作——把 head block 的一部分更早持久化，从而同时降低内存占用和重启时间。

### [关于 OpenMetrics 你需要知道什么](https://sched.co/ZevQ)

**周四，8 月 20 日 @ 13:45 - 14:20 CEST** Grafana Labs 社区总监 [Richard "RichiH" Hartmann](https://grafana.com/author/richih/?pg=kubecon-cloudnativecon-preview-grafana-labs-team-members-talk-about-prometheus-cortex-and-openmetrics&plcmt=in-text) 与 Robust Perception 的 Brian Brazil 将介绍用于标准化指标暴露的 [OpenMetrics](https://github.com/OpenObservability/OpenMetrics) 格式，它简化了开发者和运维监控系统的方式。他们会回答一些 FAQ：是否需要重写现有的埋点、迁移需要做什么、你的监控系统是否会支持它。

> 💡 **译注**：OpenMetrics 值得单独关注的原因不在格式本身，而在它是一种「契约分离」：文本暴露格式从 Prometheus 私有约定变成独立规范后，指标的生产方（应用、exporter）和消费方（Prometheus、Grafana Cloud、其他兼容实现）才不用绑死在同一份约定的同一版实现上。这也是为什么 Richard 要专门回答「是否需要重写埋点」——因为绝大多数 client library 输出的本来就是接近 OpenMetrics 的格式，迁移成本主要在边缘语义（如 exemplar、`_created` 系列、EOF 标记），而不是推倒重来。

### [为 Prometheus 提供更好的直方图](https://sched.co/ZekL)

**周四，8 月 20 日 @ 14:30 - 15:05 CEST** Grafana Labs 的 [Björn "Beorn" Rabenstein](https://grafana.com/author/beorn/?pg=kubecon-cloudnativecon-preview-grafana-labs-team-members-talk-about-prometheus-cortex-and-openmetrics&plcmt=in-text) 早在 2015 年 2 月就在 Prometheus 0.11.0 里加上了健壮的直方图功能。尽管它简单而强大，支撑了许多重要用例，Rabenstein 也觉得它限制得令人抓狂，主要原因是每个 bucket 的高昂成本。在这场演讲中，他会分享最近为把高效的高分辨率直方图带到 Prometheus 所做工作的最新发现。

## 在 Expo Hall

**Prometheus Booth** 位于 Expo Hall 的 Project Pavilion。Grafana Labs 的 Goutham Veeramachaneni、Richard Hartmann 和 Björn Rabenstein 会在场，聊 Prometheus 项目的新进展。

希望在会议期间安排会面的媒体和行业分析师，可以发邮件到 [grafana@offleashpr.com](mailto:grafana@offleashpr.com)。

期待在（线上的）KubeCon + CloudNativeCon EU 见到你！

---

## 总结

- **五场演讲覆盖三条主线**：Cortex blocks storage（降本）、Prometheus 内存与重启（head block）、直方图与 OpenMetrics（指标表达能力），其余是深潜与入门。
- **Cortex 演讲的定位是「降运维成本」**，不是「更强的性能」：blocks storage 用对象存储 + Thanos/Prometheus TSDB 的成熟组件替换自研 chunks 存储，收益在运维面而非查询面。
- **head block 是 Prometheus OOM 的结构性原因**：它必须在内存中完整存在才能被压缩成 block，所以「序列数 × 时间窗」直接决定内存下限，加内存只能推迟问题。
- **直方图的痛点在 per-bucket 成本**：经典 histogram 的分辨率由预先固定的 bucket 决定，想提高精度就得成倍加 bucket，指标体积和查询成本同步上涨——这正是后续原生直方图要解决的问题。
- **OpenMetrics 的迁移成本常被高估**：多数 client library 输出已接近该格式，真正要确认的是 exemplar、`_created` 等边缘语义与你所用监控系统的支持情况。
