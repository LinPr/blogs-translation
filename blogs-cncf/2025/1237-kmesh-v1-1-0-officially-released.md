# Kmesh v1.1.0 正式发布

> 原文标题：Kmesh v1.1.0 Officially Released!
> 原文链接：https://www.cncf.io/blog/2025/07/03/kmesh-v1-1-0-officially-released/
> 发布日期：2025-07-03

---

## 核心要点

- Kmesh v1.1.0 发布，包含 14 位贡献者的 118 次提交；官网改用 React + Docusaurus 重建，新增中英双语与高级搜索。
- 新增长连接（long-lived TCP）的连续访问日志与指标，此前这些数据只在连接关闭时才更新一次。
- DNS 模块重构：刷新队列中的元素由「含 CDS 的结构」改为「domain」，DNS 与 kernel-native 模式解耦，双引擎模式也能使用。
- 内核侵入式修改大幅削减：Linux 5.10 上只剩 4 处改动，6.6 上只剩 1 处，目标是最终在原生 6.6+ 内核上运行 kernel-native 模式。
- 移除专用的 `kmesh_config_map` BPF map，改用全局变量管理 BPF 日志级别等运行时配置；同时验证了对 Istio 1.25 的兼容性。
- 修复两个长期问题：`kmeshctl install waypoint` 报错（#1287）与 TestKmeshRestart E2E 用例的偶发失败（#1192）。

## 导读

Kmesh 是「无 sidecar」的服务网格数据面：把流量治理下沉到内核 eBPF，绕过 iptables 与用户态代理，从而降低每跳延迟。v1.1.0 是一个偏「工程债清理」的版本——官网重做、DNS 解耦、BPF 配置简化、内核补丁削减，外加一条真正影响可观测性的新能力：长连接不再只能等到断开才有数据。其中最关键的信号是内核侵入式修改从「大量」压到 6.6 上只剩 1 处，这决定了 kernel-native 模式能否真正进入生产。

---

我们很高兴宣布 [Kmesh v1.1.0](https://github.com/kmesh-net/kmesh/releases/tag/v1.1.0) 发布——这是一个由全球社区贡献共同塑造的重要里程碑，其中来自 LFX 项目参与者的关键支持尤为突出，他们的投入对推动本次发布起到了决定性作用。

在 v1.0.0 的基础上，本次发布在 Kmesh 的架构、可观测性和生态集成方面带来了显著增强。Kmesh 官网经过全面重新设计，提供直观的界面与更顺畅的文档，为使用者和开发者同时赋能。在底层，我们重构了 DNS 模块，并新增了长连接的指标，让更多流量形态变得可观测。

在 Kernel-Native 模式下，我们减少了侵入式的内核修改。同时，我们用全局变量替代 BPF config map，以简化底层复杂度。对 Istio 1.25 的兼容性已通过严格验证，确保与最新 Istio 版本无缝互通。值得一提的是，长期存在的 TestKmeshRestart E2E 用例偶发失败问题，经过长期排查与对底层 BPF 程序的重构后已经解决，这是运行时可靠性上的一次跃升。

# 主要特性

### 官网全面改版

Kmesh 官网经历了彻底的重设计，提供直观的用户体验、改进的文档、重新组织的内容层级与更顺畅的导航。针对上一版收到的反馈，我们聚焦于用户体验可以提升的关键区域。原界面存在一些可用性问题，偶尔会导致导航困难。博客模块尤其需要关注，因为它的内容组织与视觉层级影响了内容的可发现性与可读性。从工程角度看，我们也发现了改进代码结构的机会——通过更好的组件组织与更系统的样式方案，因为既有实现在长期演进后已经变得难以维护。

为了解决这些问题，我们用 **React 与 Docusaurus** 重建了站点——这是一个现代、对开发者友好的文档框架。这让我们能够构建模块化组件，通过复用消除冗余代码。Docusaurus 内置了专为文档与博客设计的导航系统，还提供版本化文档能力。我们实现了英文与中文的双语文档支持，新增了高级搜索功能，并彻底重组了内容结构。结果是体验的大幅改善，让 Kmesh 站点对所有人都更易访问、更有价值。

### 长连接指标

在本次发布之前，Kmesh 在 TCP 连接建立与终止时提供访问日志，其中包含连接的详细信息，例如发送与接收字节数、丢包、rtt 与重传次数。Kmesh 也提供按 workload 与 service 维度的指标，例如发送与接收字节数、丢包数、最小 rtt、Pod 打开与关闭的连接总数。这些指标只在连接关闭之后才会更新。

在本次发布中，我们为长连接的 TCP 连接新增了持续的访问日志与指标。访问日志周期性上报，内容包括上报时间、连接建立时间、发送与接收字节数、丢包、rtt、重传次数与连接状态。对于长连接，发送与接收字节数、丢包、重传等指标同样改为周期性上报。

下图示意一条 TCP 连接从建立到关闭的观测节奏：

{{< figure src="/images/posts/cncf/1237-kmesh-v1-1-0-officially-released/02-long-connection.svg"
    caption="长连接的观测方式：建连时记录访问日志，连接保持期间周期性上报字节数、丢包、rtt、重传与状态，关闭时再做 workload / service 维度的汇总。" >}}

> 💡 **译注**：为什么长连接指标「只在关闭时更新」是个真问题？因为服务网格里最需要盯的恰恰是活着的连接——gRPC streaming、数据库连接池、消息队列订阅这类连接可以存活数小时甚至数天，如果指标只在断开时结算，那么一次正在恶化的丢包或 rtt 上升在控制台上完全看不见，等看到时业务已经超时。改成周期性上报的代价是指标基数（cardinality）随活跃连接数线性增长，所以这类指标必须配好聚合与采样策略，否则会反过来把 Prometheus 压垮。

### DNS 重构

原有的 DNS 处理流程中包含 CDS 刷新流程。结果就是 DNS 与 kernel-native 模式深度耦合，无法在双引擎模式下使用。

在 1.1 版本中，我们重构了 Kmesh 的 DNS 模块。原先在 DNS 的刷新队列中流转的是一个包含 cds 的结构，现在改成了 domain，因此 DNS 模块与 Kmesh 的运行模式解耦，只专注于主机名解析。

{{< figure src="/images/posts/cncf/1237-kmesh-v1-1-0-officially-released/01-dns-refactor.svg"
    caption="DNS 模块重构前后对比：队列元素从「含 CDS 的配置结构」变成「域名」，DNS 因此不再绑定 kernel-native 模式。" >}}

### BPF config map 优化

Kmesh 移除了专用的 `kmesh_config_map` BPF map，它此前用于存放 BPF 日志级别、监控开关等全局运行时配置。这些设置现在通过全局变量管理。利用全局变量简化了 BPF 配置管理，提升了运行时效率与可维护性。

### 优化 Kernel Native 模式，减少对内核的侵入式修改

Kernel-native 模式需要大量侵入式的内核重构才能实现基于 HTTP 的流量治理。其中一些修改可能对内核产生显著影响，使得 kernel-native 模式难以在真实生产环境中部署和使用。

为解决这个问题，我们在 kernel-native 模式下同步修改了内核以及相关的 ko 与 eBPF。本次发布中，我们优化了 kernel-native 模式以减少侵入式内核修改。在 Linux kernel 5.10 上，改动现在被限制在 4 处；在 kernel 6.6 上只剩 1 处——并且计划将其彻底移除。最后这一处会被尽可能地消除，目标是最终让 kernel-native 模式可以运行在原生 6.6 及以上版本上。

### 支持 Istio 1.25

Kmesh 已验证与 Istio 1.25 的兼容性，并在 CI 中加入了对应的 E2E 测试。Kmesh 社区在 CI 中维持对三个 Istio 版本的验证，因此 Istio 1.22 的 E2E 测试已从 CI 中移除。

# 关键缺陷修复

1. `kmeshctl install waypoint` 报错（<https://github.com/kmesh-net/kmesh/issues/1287>）

2. TestKmeshRestart 偶发失败（<https://github.com/kmesh-net/kmesh/issues/1192>）

致谢

Kmesh v1.1.0 包含来自 14 位贡献者的 118 次提交。我们向所有贡献者致以诚挚感谢：

|  |  |  |  |
| --- | --- | --- | --- |
| @hzxuzhonghu | @LiZhenCheng9527 | @YaoZengzeng | @silenceper |
| @weli-l | @sancppp | @Kuromesi | @yp969803 |
| @lec-bit | @ravjot07 | @jayesh9747 | @harish2773 |
| @Dhiren-Mhatre | @Murdock9803 |  |  |

Kmesh 以开放与厂商中立为核心构建。我们很自豪能为无 sidecar 服务网格健康、可扩展的未来做出贡献。Kmesh 目前正处于快速发展阶段，我们诚挚邀请有志之士加入我们！

参考链接

Kmesh Release v1.1.0（<https://github.com/kmesh-net/kmesh/releases/tag/v1.1.0>）

Kmesh GitHub（<https://github.com/kmesh-net/kmesh>）

Kmesh Website（<https://kmesh.net/>）

---

## 总结

- **本次发布的主线是「降低侵入性」**：内核补丁在 5.10 上从「大量」压到 4 处、6.6 上压到 1 处，BPF 配置从专用 map 改成全局变量，两件事都在减少与宿主内核的耦合面，这是 kernel-native 模式能进生产的前提。
- **DNS 重构解决的是复用问题**：把刷新队列元素从「含 CDS 的结构」换成 domain，DNS 不再绑死 kernel-native，双引擎模式也能用——这类「解耦换来形态自由」的改造，往往比新增特性更有长期价值。
- **长连接指标是本次唯一直接增强可观测性的特性**：把「关闭时结算」改成「周期性上报」，覆盖 gRPC streaming、连接池这类存活数小时的连接；但要同步评估指标基数增长。
- **Istio 兼容性策略是「保持验证最近三个版本」**：支持 1.25 的同时移除了 1.22 的 E2E，跟进 Istio 大版本是使用 Kmesh 的隐性运维成本。
- **升级前值得留意的两个修复**：`kmeshctl install waypoint` 报错与 TestKmeshRestart 偶发失败，都属于会干扰日常运维与 CI 的问题，值得优先验证。

一句话概括：v1.1.0 没有堆新功能，而是把「内核侵入」和「模块耦合」这两笔工程债还掉了一大截。
