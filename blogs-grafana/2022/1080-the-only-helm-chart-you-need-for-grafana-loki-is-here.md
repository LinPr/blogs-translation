# Grafana Loki 只需要这一个 Helm chart

> 原文标题：The only Helm chart you need for Grafana Loki is here
> 原文链接：https://grafana.com/blog/the-only-helm-chart-you-need-for-grafana-loki-is-here/
> 发布日期：2022-12-20

---

## 核心要点

- Grafana Labs 把原来并存的 **6 个 Loki Helm chart 收敛为 1 个**：新的 `grafana/loki`（Helm 3+）同时取代旧的 `grafana/loki`（仅单二进制）与 `grafana/loki-simple-scalable`，并支持单二进制与可扩展两种部署模式。
- 新 chart **默认开启 Loki Canary 与 Self-Monitoring**：自动带上 Grafana Agent 以及 `LogsInstance`、`PodLogs`、`ServiceMonitor`、`MetricsInstance` 资源，并预置官方自用的 `loki-mixin` 仪表盘。
- `helm test` 首次能跑端到端校验：需要你提供采集 Loki 指标的 Prometheus 或 Mimir 地址，测试会查询 Canary 是否在写日志、是否丢日志。
- 企业版（GEL）不再是 `grafana/loki-distributed` 的包装层，两者并排在同一 chart 里，消除了「先改分布式 chart、再等包装层升级」的滞后与 values 访问限制。
- 新的 tenant provisioner 允许在 `helm install` 时直接声明租户列表，省掉装完之后再跑脚本或手工建租户的步骤。
- 官方明确表态：这是 Grafana Labs 内部运行所有 Helm 部署 Loki 集群的**唯一 chart**，社区其他 chart 仍可存在，但官方投入会集中到这一个。

## 导读

Loki 的 Helm 生态长期是「一个用例一个 chart」的产物：单二进制一个、simple-scalable 一个、完整的分布式一个、企业版再包一层……灵活但让新人根本不知道该装哪个。这篇文章宣布并解释了这次收敛：新 chart 用同一份模板覆盖单机与集群两种模式，把 Canary、自监控、仪表盘、租户供给都做成默认能力。读完你会知道该装哪个 chart、从旧 chart 迁移要看哪几篇文档，以及为什么企业版用户是这次改动受益最大的一群人。

---

社区已经发话了：六个 Helm chart 不够用！我们同意！

不过说正经的，六个 chart 维护起来实在太多了。听起来可能反直觉，但这正是我们要发布一个新 chart 的原因。通过聚焦「Grafana Labs 的方式」用 Helm 跑 [Grafana Loki](https://grafana.com/oss/loki/)，我们相信这能帮我们和社区把 Helm 上的投入集中到一个 chart 里。

这个新 chart 以 `grafana/loki` 之名发布，要求 Helm 3 或更高版本。它取代了旧的 `grafana/loki` chart——那个只支持以单二进制模式运行 Loki；它同时也是 `grafana/loki-simple-scalable` 的后继者。新 chart 同时支持可扩展模式（以前叫「simple scalable」或 SSD）和单二进制部署模式。

往后，这将是我们在 Grafana Labs 运行任何 Helm 部署的 Loki 集群时唯一使用的 Helm chart。我们相信这个新 chart 有几处明显更优的特性，下面会展开说，但最大的好处是：用户会知道上手 Loki 的最佳方式是什么、该装哪个 chart，并且知道这个 chart 由 Grafana Labs 团队支持。

## 如何上手

为了快速跑起来，我们准备了一份[安装指南](https://grafana.com/docs/loki/next/installation/helm/install-scalable/)，以及下面针对开源版和企业版安装的视频。如果你要从现有 Helm chart 迁移，请参考这些迁移指南：[`grafana/loki`](https://grafana.com/docs/loki/next/installation/helm/upgrade-from-2.x/#upgrading-from-grafanaloki) 2.x 或更低版本、[`grafana/loki-simple-scalable`](https://grafana.com/docs/loki/next/installation/helm/upgrade-from-2.x/#upgrading-from-grafanaloki-simple-scalable) chart，或者我们的[分布式 chart](https://grafana.com/docs/loki/next/installation/helm/migrate-from-distributed/)（`grafana/loki-distributed` 和 `grafana/enterprise-logs`）。

## 监控 Loki 的新能力

这个 chart 带来了一些很棒的新特性。它默认就启用了 Loki Canary 和 Self-Monitoring。Self-Monitoring 会自动配置对 Loki 自身产出日志与指标的抓取，并且直接带上我们在 Grafana Labs 监控 Loki 所用的同一套仪表盘。开源版与企业版部署现在用同一个 Helm chart 部署，因此两种形态都能立刻享受到新特性。企业版用户还能用到内置的 provisioner，在安装时通过 Helm chart 完成租户供给。

### Loki Canary

Loki Canary 对我们在 Grafana Labs 的 Loki 运维至关重要。这个组件会写入日志并周期性回查，确保 Loki 在接收日志的过程中没有数据丢失。当 Loki 出问题时，Canary 往往是我们收到的第一个信号。得益于新 chart 一并提供的 Self-Monitoring 能力，这个组件默认就会被部署和配置好，用 Loki Canary 来监控 Loki 部署从未如此简单。

### Self-Monitoring

新 chart 最令人兴奋的，大概就是开箱即用的 Self-Monitoring 了。新 chart 自带一个 Grafana Agent，以及必要的 `LogsInstance`、`PodLogs` 和 `ServiceMonitor` 资源，自动把 Loki 配置成监控自己。默认情况下，Loki 被配置为把自己的日志（包括 Canary 的日志）发送给自己。这可以改成使用 Cloud Logs 实例，对生产部署来说那是更可取的做法。这个 Helm chart 还包含必要的 `ServiceMonitor` 和 `MetricsInstance` 定义，让 Loki 的指标能被 Prometheus Operator 部署自动抓取，或者通过手工提供的 Prometheus、[Mimir](https://grafana.com/oss/mimir/) 或 Cloud Metrics URL 抓取。

除了这些用于自动发现和抓取 Loki 指标与日志的资源，新 Helm chart 还自带仪表盘，用这些指标和日志提供生产级的 Loki 集群可观测性。这就是我们在 Grafana Labs 运行 Loki 所用的同一套仪表盘，也发布在 [`loki-mixin`](https://github.com/grafana/loki/tree/main/production/loki-mixin) 里。

### Helm test

得益于新 chart 预打包的 Self-Monitoring 能力，我们现在可以提供端到端的 Helm 测试。用 `helm test` 命令即可运行，但需要你指定正在采集 Loki 指标的 Prometheus 或 Mimir 实例地址。配置好之后，它会查询 Prometheus，确认 Loki Canary 在写日志、并且没有日志被丢弃，从而验证这套 Loki 部署是正常工作且配置正确的。

## 如何用 Helm 部署 Grafana Enterprise Logs

对用 Helm 部署 [Grafana Enterprise Logs](https://grafana.com/products/enterprise/logs/)（GEL）的人来说，这次也有不少好处。过去很多企业用户用 `grafana/enterprise-logs`，它其实是 `grafana/loki-distributed` 外面的一层包装。这带来几个问题。首先，变更和更新总是延迟，因为它们必须先落到 `grafana/loki-distributed`，再在 `grafana/enterprise-logs` 里更新版本号。其次，由于是两个独立 chart，分布式 chart 里的模板并不总能访问企业版包装层的 values，某些配置就更难开启。把开源版和企业版并排放进同一个 chart，这两个问题都解决了。

新 chart 还包含一个新的租户 provisioner。除了自动为 Canary 和 Self-Monitoring 供给租户外，它还能让 GEL 用户在 Helm 安装期间直接指定要供给的租户列表。这简化了安装流程，不再需要在 GEL 装好之后再跑一个脚本或手工流程去建租户。

## 为什么我们要新增一个 Helm chart

既然已经把新 chart 的好处都讲完了，我们退一步看看背景。Loki Helm chart 的历史早于我成为维护者的时候，但我尽量说清六个 chart 是怎么来的。

现有的 Helm chart 很大程度上是社区产物，社区成员因为不同的用例贡献了不同的 chart。例如，有人以单二进制方式运行 Loki，有人想要「Grafana + Loki」一整套的 chart 体验。从灵活性的角度看这很好，但让新用户很难判断该从哪个 chart 起步。

我们的新 chart 完全建立在社区此前那些 chart 的工作之上，没有社区的帮助它不可能存在。我们希望，通过创建一个托管在 Loki 仓库自身里的新 chart，新人能清楚地知道「官方建议」的、用 Helm 上手 Loki 的方式是什么。我们当然鼓励社区继续创建和维护适合自己用例的 chart，但随着精力集中到这个新 chart 上，我们计划在其他 chart 里扮演更少的角色。

## 给我们反馈

这么大的改造，我们预期会有小磕绊和一些我们没想到的用例，所以非常欢迎任何反馈。请把 issue 和 pull request 提到 [`grafana/loki` 仓库](https://github.com/grafana/loki/pulls)，也可以在 Grafana 社区 Slack 频道里告诉我们你的使用体验。

> 💡 **译注**：为什么「把两个 chart 合成一个」能解决企业版的 values 访问问题？Helm 的模板只能读到自己 chart 的 `.Values`，跨 chart 依赖时父 chart 的 values 得靠显式传递才能被看到，于是「包装层」里加一个开关常常要改两层模板。合成单一 chart 后，开源与企业的分支共用同一棵 values 树，模板可以直接读到所有字段——这也是 `grafana/enterprise-logs` 长期滞后的根因，而不是维护者不够勤快。

*[Grafana Cloud](https://grafana.com/products/cloud/) 是上手 metrics、logs、traces 和仪表盘最省事的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/)**！*

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user/)，包含不限量的 metrics、logs、traces 和用户、长期保留，以及一个 Enterprise 插件的使用权。*

---

## 总结

- **该装哪个 chart 的答案被统一了**：新的 `grafana/loki`（Helm 3+）同时覆盖单二进制与可扩展模式，旧的 `grafana/loki`（仅单机）和 `grafana/loki-simple-scalable` 都应迁移过来，迁移文档按来源 chart 分三篇。
- **自监控是默认行为，不是附加项**：Canary、Grafana Agent、`LogsInstance`/`PodLogs`/`ServiceMonitor`、`MetricsInstance` 和官方仪表盘都随 chart 落地，代价是集群里会多出这些 CR 与一个 Agent——生产环境建议把 Loki 自身日志改投 Cloud Logs 实例，而不是写回自己。
- **`helm test` 变成真正的验收手段**：它不再只检查 Pod 是否 Ready，而是查 Prometheus 里 Canary 的指标，验证「在写、且没丢」，前提是你得把指标采集地址配好。
- **企业版的最大收益是消除包装层**：GEL 与开源版同 chart 后，版本不再滞后一层，values 也不再受跨 chart 作用域限制；租户可以在安装时一次声明。
- **官方支持边界收窄**：这个 chart 由 Grafana Labs 维护，社区其他 chart 仍可用但官方投入减少——选型时把「谁维护」当作和「功能是否齐全」同等重要的指标。
