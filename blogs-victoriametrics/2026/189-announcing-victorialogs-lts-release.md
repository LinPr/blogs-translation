# VictoriaLogs 现在有了长期支持（LTS）版本

> 原文标题：VictoriaLogs Has Now a Long Term Support (LTS) Release
> 原文链接：https://victoriametrics.com/blog/announcing-victorialogs-lts-release/
> 发布日期：2026-10-13

---


## 核心要点

- 长期支持（Long Term Support，LTS）版本是稳定的发布线，在首次发布后 12 个月内持续接收 bug 修复与安全修复，但不引入新特性或破坏性变更
- 企业支持：我们的团队在整整 12 个月内支持 v1.52.x 线，并提供通往下一条 LTS 线的可预期路径
- 下图示意 LTS 的滚动发布节奏，以及并行支持的 6 个月重叠窗口
- 每 6 个月创建一条新的 LTS 线，所以我们任何时候都支持两条 LTS 线，企业版用户总有最多 6 个月时间从一条线迁到下一条
- 下一条 LTS 线计划在大约 6 个月后，届时会有两条线并行支持

## 导读

VictoriaLogs 如今在各处生产环境中运行，许多跑它的团队都对我们说了同样的话：所有人都想要新特性，但每隔几周就升级一次日志后端很难受。他们想要的是一种稳定与及时安全更新兼备、只有 LTS 版本才能满足的组合。（全文分 4 个小节展开。）

---

我们很高兴宣布 VictoriaLogs 的首个长期支持（LTS）版本：**v1.52.1**。这是一条新的 v1.52.x LTS 线的起点。

VictoriaLogs 沿用我们自 2022 年起在 VictoriaMetrics 上运行的同一套 LTS 模型：每个 LTS 自首次发布起，保证 12 个月的安全补丁回移支持。

## 什么是 LTS 版本？

[长期支持](https://docs.victoriametrics.com/victorialogs/lts-releases/)（Long Term Support，LTS）版本是稳定的发布线，在首次发布后 12 个月内持续接收 bug 修复与安全修复，但不引入新特性或破坏性变更。

如果你已经用过 VictoriaMetrics 的 LTS 版本，你会知道要期待什么。LTS 版本面向 [VictoriaLogs 企业版](https://docs.victoriametrics.com/victoriametrics/enterprise/)用户发布。每 6 个月创建一条新的 LTS 线，所以我们任何时候都支持两条 LTS 线，企业版用户总有最多 6 个月时间从一条线迁到下一条。

如果你用开源版，也不会被落下。VictoriaLogs 企业版构建在开源代码之上，LTS 版本里的每一项 bug 修复与安全修复也都包含在最新的社区版本中，目前是 v1.53.0。我们建议社区用户定期升级到[最新社区版本](https://github.com/VictoriaMetrics/VictoriaLogs/releases/tag/v1.53.0)以保持受保护状态。

## VictoriaLogs LTS v1.52.1

VictoriaLogs v1.52 是适合作为长寿命线的好基础。它把 Docker 镜像从 Alpine 换成了 distroless，以缩小攻击面。这是 VictoriaLogs 的第一条 LTS 线，所以目前它是唯一一条。下一条 LTS 线计划在大约 6 个月后，届时会有两条线并行支持。

下图示意 LTS 的滚动发布节奏，以及并行支持的 6 个月重叠窗口：

```
 时间轴 →

 2026-07-16        2027-01（预计）         2027-07（预计）
    │                   │                       │
    ▼                   ▼                       ▼
 ┌───────────────────────────────────┐
 │  v1.52.x LTS                      │ 12 个月支持窗口
 └───────────────────────────────────┘
                ┌───────────────────────────────────┐
                │  v1.5x.x LTS（下一条线）          │
                └───────────────────────────────────┘
                        └──── 最多 6 个月迁移重叠 ────┘

 社区线（无固定窗口，持续出新特性）
 ──▶ v1.53.0 ──▶ v1.54.x ──▶ v1.55.x ──▶ ……
        ▲
        └── LTS 的每一处修复都会进入最新社区版
```

### 升级说明

**注意：** 如果你在跑 v1.52.0，我们建议升级，因为该版本在写入时遇到重名 [stream field](https://docs.victoriametrics.com/victorialogs/keyconcepts/#stream-fields) 的日志可能 panic 或丢日志，而在查询由更早版本写入的这类日志时会 panic。

- Go 工具链更新：Go 构建器从 Go 1.26.5 升到 Go 1.26.8，吸收了 1.26.6、1.26.7 与 1.26.8 三个 patch 版本中的修复。
- 删除 API 加固：删除 API 的 `/delete/run_task` 端点现在只接受 POST 请求，这挡掉了一些基于 SSRF 的删除攻击。
- vlinsert 关停：优雅关停时，vlinsert 现在会把缓冲的日志发给 vlstorage 而不是丢弃。这受新的 `-insert.drainTimeout` 标志限制，默认 5s。
- 集群改道：改道的数据现在会均匀分摊到可用的 vlstorage 节点上。此前，列表中紧邻不可用节点的那些节点可能过载。
- 查询取消：当对应的 vlselect 查询被取消或超时时，跑在 vlstorage 上的查询现在也会取消。此前它们可能继续运行，白烧 CPU 与磁盘 I/O。
- 排序：当 `unpack_json` 之类 pipe 覆盖了 `_time` 时，`sort by (_time) limit N` 不再返回乱序日志。
- vlagent 采集修复：File Collector 在日志文件被删除时不再 panic，在无法读取相邻文件时也不再启动失败。不完整的最后一行会被丢弃并给出警告，而不是被拼到轮转后文件的第一行上。

[阅读完整 changelog](https://docs.victoriametrics.com/victorialogs/changelog/#v1521)

## 我们的承诺

对于 v1.52.x 线上的 VictoriaLogs 企业版用户，我们保证 12 个月的：

- 安全回移：每一项安全修复，包括 Go 工具链更新，都会回移到 v1.52.x 并作为新的 patch 版本发布。
- Bug 修复回移：重要的 bug 修复会进入 LTS 线，而不附带常规版本带来的新特性、新标志或行为变化。
- 企业支持：我们的团队在整整 12 个月内支持 v1.52.x 线，并提供通往下一条 LTS 线的可预期路径。

同时，我们会继续以平常节奏在社区版本中交付 VictoriaLogs 新特性。LTS 不会让开源版变慢。相反，它给了那些需要稳定性的团队一个在我们前进时仍然站得住的地方。

想让你的 VictoriaLogs 部署用上 LTS？[联系我们](https://victoriametrics.com/contact-us/)，或开始[免费企业版试用](https://victoriametrics.com/products/enterprise/)。

> 💡 **译注**：这里的「backport（回移）」指的是把在主干（最新版本）上修好的补丁，移植到更老的稳定分支上。它只搬迁修复、不搬迁新功能，这正是 LTS 能在 12 个月内保持行为稳定的前提。企业用户升级时需要注意的隐含约束是：LTS 只接收安全与重要 bug 修复，因此任何你依赖的新特性都不会反向出现在 LTS 线上——如果某次故障需要某个仅存在于新版本的修复，标准做法是升级到下一条 LTS 线而不是等待回移。

## 常见问题

**我该跑哪个版本？** 如果你是重视稳定性的 VictoriaLogs 企业版用户，跑最新的 v1.52.x LTS 版本，目前是 v1.52.1。如果你用开源版，或者想要最新的特性，跑最新的社区版本。

**v1.52.x 支持多久？** 从 v1.52.0 于 2026 年 7 月 16 日发布算起，至少 12 个月。

**LTS 版本会有新特性吗？** 不会。LTS 线只接收安全与 bug 修复。新特性在常规版本中交付，并在创建下一条线时进入 LTS。

**我用的是开源版，会漏掉安全修复吗？** 不会，只要你保持更新。LTS 版本里的每一项修复也都在最新社区版本中。安全补丁只对 LTS 线与最新社区版本做保证，所以要定期升级。

**下一条 LTS 线什么时候？** 新的 LTS 线每 6 个月发布一次。下一条发布之后，v1.52.x 与新线会并行支持，给你最多 6 个月迁移时间。

**哪里能了解更多？** 见 [LTS 文档](https://docs.victoriametrics.com/victorialogs/lts-releases/)、[联系我们](https://victoriametrics.com/contact-us/)，或者在我们的 [公开 Slack](https://inviter.co/victoriametrics) 里提问。

- [victorialogs](https://victoriametrics.com/blog/tags/victorialogs/)
- [lts](https://victoriametrics.com/blog/tags/lts/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [logs](https://victoriametrics.com/blog/tags/logs/)
- [roadmap](https://victoriametrics.com/blog/tags/roadmap/)

---

## 总结

**关键结论**

- 长期支持（Long Term Support，LTS）版本是稳定的发布线，在首次发布后 12 个月内持续接收 bug 修复与安全修复，但不引入新特性或破坏性变更
- 企业支持：我们的团队在整整 12 个月内支持 v1.52.x 线，并提供通往下一条 LTS 线的可预期路径
- 下图示意 LTS 的滚动发布节奏，以及并行支持的 6 个月重叠窗口

**行文脉络**

- 什么是 LTS 版本？
- VictoriaLogs LTS v1.52.1
- 我们的承诺
- 常见问题

*（本段由正文结构与核心要点自动整理。）*
