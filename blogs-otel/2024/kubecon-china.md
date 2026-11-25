# KubeCon China 2024 上的 OpenTelemetry 议题

> 原文标题：OpenTelemetry Talks at KubeCon China 2024
> 原文链接：<https://opentelemetry.io/blog/2024/kubecon-china/>
> 发布日期：文中未注明

---

## 核心要点

- 涵盖社区更新、技术深度分享、应用案例等主题
- 时间：2024 年 8 月 21-23 日
- 在这种环境下实现 OTel Java Agent 的自动插桩需要特殊的技术方案
- GraalVM 的 Native Image 功能可将 Java 应用编译为本机可执行文件，但会影响传统的字节码增强机制

## 导读

欢迎于 2024 年 8 月 21 日至 23 日在香港与 OpenTelemetry 社区成员相聚 [KubeCon + CloudNativeCon + Open Source Summit + AI_dev](https://events.linuxfoundation.org/kubecon-cloudnativecon-open-source-summit-ai-dev-china/)。（全文分 3 个小节展开。）

---

本文涵盖会场上的 OpenTelemetry 相关活动，并会在收到新活动通知时持续更新。会议开始前请定期回访查看。

## 维护者议题

- **[OpenTelemetry Community Update | OpenTelemetry社区更新](https://sched.co/1eYcJ)**<br>
  by Zihao Rao & Huxing Zhang & Wanqi Yang, Alibaba Cloud & Jared Tan, DaoCloud<br> 8 月 21 日（周三）15:35 - 16:10

## AI_dev 议题

- **[Adaptive Tracing Propagation with OpenTelemetry: Navigating Protocol Diversity in the Cloud | Project Lightning Talk](https://sched.co/1f4zX)**<br>
  8 月 21 日（周三）12:03 - 12:08
- **[Telemetry API and OpenTelemetry: the answer of Istio monitoring? | Project Lightning Talk](https://sched.co/1f4zz)**<br>
  8 月 21 日（周三）12:24 - 12:29

## KubeCon 议题

- **[The Journey of Next-Gen FinTech IDP at China Merchants Bank | 中国招商银行下一代金融科技IDP之旅](https://sched.co/1eYYg)**<br>
  by Jiahang Xu, China Merchants Bank<br> 8 月 22 日（周四）11:00 - 11:35
- **[Implement Auto Instrumentation Under GraalVM Static Compilation on OTel Java Agent | GraalVM 静态编译下 OTel Java Agent 的自动增强方案与实现](https://sched.co/1eYZA)**<br>
  by Zihao Rao & Ziyi Lin, Alibaba Cloud<br> 8 月 22 日（周四）13:50 - 14:25
- **[OpAMP: Scaling OpenTelemetry with Flexibility | OpAMP：灵活扩展OpenTelemetry](https://sched.co/1eYZt)**<br>
  by Husni Alhamdani, Censhare & Herbert Sianturi, Krom Bank<br> 8 月 22 日（周四）15:35 - 16:10

> 💡 **译注**：OpAMP（Open Agent Management Protocol）是一个厂商中立的协议，用于远程管理可观测性 Agent（如 OTel Collector），支持配置下发、Agent 状态上报与自动升级等能力，使大规模 Collector 集群的运维具备弹性扩展能力。

- **[OpenTelemetry Amplified: Full Observability with EBPF-Enabled Distributed Tracing | OpenTelemetry放大：使用eBPF启用的分布式跟踪实现全面的可观测性](https://sched.co/1eYZq)**<br>
  by Kai Liu, Alibaba Cloud & Wanqi Yang, Sun Yat-sen University<br> 8 月 22 日（周四）17:15 - 17:50

> 💡 **译注**：eBPF（extended Berkeley Packet Filter）是 Linux 内核中的可编程虚拟机，允许在不修改内核源码、不重启应用的前提下，在内核态执行沙箱程序。在可观测性领域，eBPF 被用于零插桩地采集系统调用、网络包、CPU profile 等遥测数据，实现低开销的分布式追踪与持续性能分析。

来聆听、学习并加入 OpenTelemetry 吧。香港见！

---

## 总结

**关键结论**

- 涵盖社区更新、技术深度分享、应用案例等主题
- 时间：2024 年 8 月 21-23 日
- 在这种环境下实现 OTel Java Agent 的自动插桩需要特殊的技术方案

**行文脉络**

- 维护者议题
- AI_dev 议题
- KubeCon 议题

*（本段由正文结构与核心要点自动整理。）*
