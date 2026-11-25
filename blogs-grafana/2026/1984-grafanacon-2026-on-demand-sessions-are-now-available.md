# GrafanaCON 2026：点播会议现已上线

> 原文标题：GrafanaCON 2026: On-demand sessions are now available
> 原文链接：https://grafana.com/blog/grafanacon-2026-on-demand-sessions-are-now-available/
> 发布日期：2026-05-22

---


## 核心要点

- 还有那些数字：3500 万 Grafana 用户、超过 100 万家公司，以及在 Gartner Magic Quadrant 的愿景完整性维度上位列最右侧
- 主题演讲是 GrafanaCON 2026 的正式开场——也是对 Grafana 下一步走向最清晰的表述
- 如果你只看一场会议，从这里开始
- 下图示意这场开场主题演讲的叙事结构

## 导读

**讲者：**Raj Dutt，Grafana Labs CEO 与联合创始人；Torkel Ödegaard，CGO 与联合创始人，Grafana Labs；以及 David Kaltschmidt、Poyzan Taneli、Ted Young、Mat Ryer、Sven Großmann 与 Ward Bekker，Grafana Labs

---

主题演讲是 GrafanaCON 2026 的正式开场——也是对 Grafana 下一步走向最清晰的表述。Raj 与 Torkel 描绘了公司从"默认的 dashboard 工具"演进为"agentic 可观测性云"的历程，随后把话筒交给工程与产品负责人，逐一讲解重磅公告：Grafana 13 正式可用（动态 dashboard、基于 DORA / USE / RED 方法的 dashboard 模板、saved queries、可用于生产的 Git Sync 等）、Loki 4.0 的 Kafka 支撑架构（扫描数据量减少 20 倍、查询快 10 倍）、OpenTelemetry 1.0 的推进（包括单命令安装的 Linux 包），以及 Grafana Assistant 的大幅扩展——现在已面向 Grafana OSS 与 Grafana Enterprise 提供、新的 gcx CLI 进入公开预览、以及用于监控生产环境 agent 质量的 Grafana AI Observability。还有那些数字：3500 万 Grafana 用户、超过 100 万家公司，以及在 Gartner Magic Quadrant 的愿景完整性维度上位列最右侧。如果你只看一场会议，从这里开始。

### Grafana 13 深度解析

下图示意这场开场主题演讲的叙事结构：

```
   ┌──────────────────────────────────────────────────────────────┐
   │ 叙事主线：从"默认 dashboard 工具" → "agentic 可观测性云"     │
   └──────────────────────────┬───────────────────────────────────┘
                              ▼ 拆成四组公告
   ┌──────────────────┬──────────────────┬────────────────────────┐
   │ Grafana 13 GA    │ Loki 4.0         │ OpenTelemetry 1.0      │
   │ · 动态 dashboard │ · Kafka 支撑架构 │ · 单命令 Linux 包安装  │
   │ · DORA/USE/RED   │ · 扫描量 -20x    │                        │
   │   模板           │ · 查询快 10x     │                        │
   │ · saved queries  │                  │                        │
   │ · 生产级 Git Sync│                  │                        │
   └──────────────────┴────────┬─────────┴────────────────────────┘
                               │
   ┌───────────────────────────▼──────────────────────────────────┐
   │ Grafana Assistant 大扩展                                     │
   │ · 面向 OSS 与 Enterprise 开放                                │
   │ · gcx CLI 公开预览                                           │
   │ · AI Observability：监控生产环境 agent 质量                  │
   └──────────────────────────┬───────────────────────────────────┘
                              ▼
   ┌──────────────────────────────────────────────────────────────┐
   │ 规模数字：3500 万用户 / 100 万+ 公司 / Gartner MQ 愿景最右   │
   └──────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这段浓缩里信息密度最高的是两个技术数字，值得拆开看。**Loki 4.0 "扫描数据量减少 20 倍、查询快 10 倍"** 来自 Kafka 支撑的架构改造——传统 Loki 按 stream 组织、查询要扫大量对象存储索引，改成 Kafka 缓冲后能把"需要扫的范围"压下来，这类数量级的改善通常不是调优能做到的，而是改变了数据布局。**OpenTelemetry 1.0 "单命令 Linux 包安装"** 则指向另一个方向：可观测性落地的最大摩擦往往不是功能缺失，而是"装起来太麻烦"，一个 `apt install` 级别的安装体验能把接入率拉高一个量级。另外那个"agentic observability cloud"的自我定位也很值得注意——它把 Grafana 的位置从"你去看图的地方"改成"替你干活的平台"，这正好对应了本次发布里 gcx CLI、Assistant 扩到 OSS/Enterprise、以及 AI Observability（监控 agent 自身的质量）这三件事组合起来的意图：**先让 AI 能操作你的可观测性栈，再给 AI 自己也装上监控**。还有一个小细节：模板基于 DORA / USE / RED 三种方法论——这不是随便选的，DORA 面向交付效能、USE 面向资源、RED 面向服务请求，覆盖了工程团队最常用的三套指标体系。

---

## 总结

**关键结论**

- 还有那些数字：3500 万 Grafana 用户、超过 100 万家公司，以及在 Gartner Magic Quadrant 的愿景完整性维度上位列最右侧
- 主题演讲是 GrafanaCON 2026 的正式开场——也是对 Grafana 下一步走向最清晰的表述
- 如果你只看一场会议，从这里开始

*（本段由正文结构与核心要点自动整理。）*
