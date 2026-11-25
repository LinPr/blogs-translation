# go.opentelemetry.io 的计划内迁移

> 原文标题：Planned Migration for go.opentelemetry.io
> 原文链接：<https://opentelemetry.io/blog/2024/go-opentelemetry-io/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 计划于 2024 年 9 月 5 日约 11:00 AM ET 将 go.opentelemetry.io 服务迁移到新主机
- 此次迁移将更新 DNS 记录，指向新的托管项目
- 可能的影响：迁移期间可能出现短暂停机（不太可能）
- 无需用户操作：所有现有的 go.opentelemetry.io 导入路径将继续工作

## 导读

OpenTelemetry 计划于 2024 年 9 月 5 日约 11:00 AM ET 将 go.opentelemetry.io 服务迁移到新主机；此次迁移将更新 DNS 记录，指向新的托管项目；可能的影响：迁移期间可能出现短暂停机（不太可能）。全文分 5 个小节展开。

---

本文由 Tyler Yahn 和 Austin Parker 共同贡献。

## TL;DR

服务于 [go.opentelemetry.io][] 请求的应用将于 2024 年 9 月 5 日美国东部时间上午约 11:00 迁移到新主机。**你无需做任何改动**。我们发布此公告是因为迁移期间有可能（但不太可能）出现停机。

## 详情

OpenTelemetry 计划于 2024 年 9 月 5 日将服务于 `go.opentelemetry.io` 所有请求的应用迁移到新的托管项目。届时，`go.opentelemetry.io` 当前的 DNS 记录将被更新以指向新主机。

这应当是一次无缝切换，但期间存在停机的可能。OpenTelemetry 工程师将积极监控迁移过程，以将风险降至最低。

### 受影响资源

在出现问题（概率较低）时，此次计划变更的影响范围会涉及以下域名的 Go 包下载：

- `go.opentelemetry.io/auto`
- `go.opentelemetry.io/build-tools`
- `go.opentelemetry.io/collector-contrib`
- `go.opentelemetry.io/collector`
- `go.opentelemetry.io/contrib`
- `go.opentelemetry.io/otel`
- `go.opentelemetry.io/proto`

注意，这也包括以下任意制品的使用者：

- OpenTelemetry Go 语言库（含 Contrib）
- OpenTelemetry Go Auto-Instrumentation 库
- OpenTelemetry Collector 库（含 Contrib）
- OpenTelemetry Collector Builder

> 💡 **译注**：Auto-Instrumentation（自动插桩）指无需手动修改业务代码即可为应用注入遥测能力的机制；Go 的 auto instrumentation 通过 eBPF 等方式在运行时拦截函数调用。

## 你需要做什么

**你无需采取任何行动。** 所有使用 `go.opentelemetry.io`（及其子模块路径，例如 `go.opentelemetry.io/otel`）的 import 都将继续工作。我们没有计划改变这一点。

## 你可能会注意到什么

迁移期间 [go.opentelemetry.io][] 域名有可能出现停机。如果发生这种情况，你可能会看到 import `go.opentelemetry.io` 模块的项目编译失败。

这可能由多种因素导致，包括 DNS 传播延迟或配置错误。我们会有多位维护者在此期间同步值守，以最大程度减少停机时间。

如果你在迁移之后遇到任何问题，请在 [Slack #otel-go](https://cloud-native.slack.com/archives/C01NPAXACKT) 联系，或在 [opentelemetry-go-vanityurls](https://github.com/open-telemetry/opentelemetry-go-vanityurls) 仓库[创建 issue](https://github.com/open-telemetry/opentelemetry-go-vanityurls/issues/new)。

## 为什么要做这次变更？

这次迁移既有助于让服务于请求的应用现代化，也处理了一次所有权转移，确保我们能够以安全稳健的方式持续提供 OpenTelemetry Go 包。

更多详情，请见[提议此次变更的社区 GitHub issue](https://github.com/open-telemetry/community/issues/2260)。

[go.opentelemetry.io]: https://go.opentelemetry.io

---

## 总结

**关键结论**

- OpenTelemetry 计划于 2024 年 9 月 5 日约 11:00 AM ET 将 go.opentelemetry.io 服务迁移到新主机
- 此次迁移将更新 DNS 记录，指向新的托管项目
- 可能的影响：迁移期间可能出现短暂停机（不太可能）

**行文脉络**

- TL;DR
- 详情
- 你需要做什么
- 你可能会注意到什么
- 为什么要做这次变更？

*（本段由正文结构与核心要点自动整理。）*
