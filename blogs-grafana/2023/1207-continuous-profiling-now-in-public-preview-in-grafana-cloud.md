# 持续剖析（Continuous profiling）现已在 Grafana Cloud 公开预览

> 原文标题：Continuous profiling now in public preview in Grafana Cloud
> 原文链接：https://grafana.com/blog/continuous-profiling-now-in-public-preview-in-grafana-cloud/
> 发布日期：2023-06-08

---


## 核心要点

- 在公开预览期间，免费与付费档位都包含 50GB 的 profiles、14 天保留期
- （OSS 版 Pyroscope 1.0 即将发布！
- 第 1 步：登录你的 Grafana Cloud 账号
- 第 2 步：在你的 stack 中找到 Pyroscope
- 第 3 步：按照客户端说明了解如何从你的应用发送 profiles

## 导读

今年三月我们宣布 [Pyroscope 加入 Grafana Labs](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/?pg=continuous-profiling-now-in-public-preview-in-grafana-cloud&plcmt=in-text) 时，曾表达过这样的兴奋：把 Pyroscope 与 Phlare 两个开源项目和团队合并，会加速我们把持续剖析（continuous profiling）加入 Grafana Cloud 的计划。（全文分 1 个小节展开。）

---

仅仅两个半月后，这一天就到来了！我们自豪地宣布，Grafana Cloud Profiles 现已面向所有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=continuous-profiling-now-in-public-preview-in-grafana-cloud&plcmt=in-text) 用户（付费与免费）公开预览。在公开预览期间，免费与付费档位都包含 50GB 的 profiles、14 天保留期。如果你还没有我们这个全托管可观测性栈的账号，可以[免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog-cloud-profiles-announcement&plcmt=in-text)。

> 💡 **译注**：**Profiling（剖析）** 是继 metrics、logs、traces 之后的第四类可观测性信号。三者的区别可以这样记：metrics 告诉你「CPU 用了 80%」，traces 告诉你「慢在这个请求的这段调用上」，而 profiles 告诉你「这 80% 的 CPU 具体花在函数 A 的第 37 行，以及这个函数的调用栈是哪几条」。之所以叫「持续（continuous）」，是因为它不像传统 profiler 那样只在排查时手动采一段时间，而是以极低开销（通常 ~1% CPU）在生产环境常驻采集。Grafana Pyroscope 就是把 Pyroscope 与 Phlare 两个项目合并后的产物。

下图示意 profiling 在信号体系中的定位与采集链路：

```
   你的应用（Go / Python / Java / Ruby / .NET / PHP / Node.js / Rust）
   ┌──────────────────────────────────────────────────────────┐
   │  ① SDK 内嵌（pyroscope-* SDK）                           │
   │  ② Grafana Agent + eBPF（无需改代码，按进程抓栈）        │
   └───────────────────────┬──────────────────────────────────┘
                           │ push 采样数据（调用栈 + 样本数）
                           ▼
   ┌──────────────────────────────────────────────────────────┐
   │  Grafana Cloud Profiles（Pyroscope 存储，水平可扩展）    │
   │  · 免费/付费档位均含 50GB，保留 14 天                    │
   └───────────────────────┬──────────────────────────────────┘
                           │
      ┌────────────────────┼─────────────────────┐
      ▼                    ▼                     ▼
 ┌──────────┐      ┌───────────────┐     ┌──────────────┐
 │ App 插件 │      │ Explore 视图  │     │ Dashboard    │
 │ 全局概览 │      │ 定向查询 +    │     │ 自定义面板   │
 │ + 下钻   │      │ 与日志/指标/  │     │ 长期趋势观测 │
 │          │      │ trace 关联    │     │              │
 └──────────┘      └───────────────┘     └──────────────┘
```

注意最后一层的三种视图不是三套存储，而是同一份 profile 数据的三种消费方式：概览定位、关联排障、长期趋势。

Grafana Cloud Profiles 标志着把 Pyroscope 与 Phlare 合并为 [Grafana Pyroscope](https://github.com/grafana/pyroscope) 的重要里程碑。过去两个月里，我们忙着研究如何合并两个架构不同的数据库，同时保留双方最优秀的组件——其中最值得一提的是，Pyroscope 现在已经是水平可扩展的，能承载任意规模的工作负载。

在客户端侧，我们更新并统一了 Pyroscope SDK，并为 Grafana Agent 增加了 profiling 支持，确保你能从大多数主流语言（Go、Python、Ruby、Java、eBPF、.NET、PHP、Node.js、Rust）采集 profiles。我们还积极参与 OpenTelemetry Profiling 工作组，等该规范完成后，将确保所有集成都原生支持新的 OTel profiling 信号。

最后，我们借助 Grafana 的核心基因——数据可视化——扩展了前端与 UI 的能力，提供多种方式来可视化与分析 profiling 数据。基于社区讨论中获得的、关于「如何查询、查看与分析 profiling 数据最有价值」的洞察，我们构建了以下可视化选项：

- **App 插件**：一个专门面向 profiling 的应用，提供系统级概览与下钻能力
- **Explore 视图**：用于做定向查询，并把 profiling 与其他信号（logs、metrics、traces）关联起来
- **Dashboard 视图**：用于在自定义仪表盘中展示 profiles，保持对应用行为的整体实时理解

我们很期待邀请你亲身感受 Grafana Cloud Profiles 带来的收益，更期待在试用之后听到你的成功案例、收集你的反馈与功能需求。你的意见会直接参与塑造 Grafana Cloud Profiles 与 Pyroscope 开源项目的未来，因为我们的首要目标是确保你的组织从 profiling 中获得最大价值。（OSS 版 Pyroscope 1.0 即将发布！）

在如今不断演进的技术格局中，我们见证了新信号在提升可观测性方面的变革性力量。我们致力于改进 profiling 体验，源于我们坚信：那些通过 profiling 视角来优化资源利用、理解性能的开发者和组织，不仅能提升内部效率，还会以过去不可能的方式构建起显著的竞争优势。

那么，让我们潜入 profiling 的精彩世界吧！如何开始请见下方链接。

## 如何在 Grafana Cloud 中开始使用持续剖析

第 1 步：登录你的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号。（如果你还没有，可以[免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog-cloud-profiles-announcement&plcmt=in-text)。）

第 2 步：在你的 stack 中找到 **Pyroscope**

第 3 步：按照客户端说明了解[如何从你的应用发送 profiles](https://grafana.com/docs/phlare/latest/configure-client/?pg=blog&plcmt=body-txt)

想了解更多，请查看我们的 [Grafana Cloud Profiles 文档](https://grafana.com/docs/grafana-cloud/data-configuration/profiles/?pg=blog&plcmt=body-txt)，或按需观看 GrafanaCON 2023 的议程[「用 Grafana Pyroscope 做持续剖析」](https://grafana.com/about/events/grafanacon/2023/session/continuous-profiling-with-grafana-pyroscope/?pg=blog&plcmt=body-txt)。

---

## 总结

**关键结论**

- 在公开预览期间，免费与付费档位都包含 50GB 的 profiles、14 天保留期
- （OSS 版 Pyroscope 1.0 即将发布！
- 第 1 步：登录你的 Grafana Cloud 账号

**行文脉络**

- 如何在 Grafana Cloud 中开始使用持续剖析

*（本段由正文结构与核心要点自动整理。）*
