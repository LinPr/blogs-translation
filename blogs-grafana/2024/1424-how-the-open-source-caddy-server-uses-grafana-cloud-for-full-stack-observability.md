# 开源 Caddy 服务器如何用 Grafana Cloud 实现全栈可观测性

> 原文标题：How the open source Caddy server uses Grafana Cloud for full-stack observability
> 原文链接：https://grafana.com/blog/how-the-open-source-caddy-server-uses-grafana-cloud-for-full-stack-observability/
> 发布日期：2024-02-22

---


## 核心要点

- Caddy 是一个用 Go 编写的可扩展 web 服务器，以首个正式可用的 HTTP/2 服务器而闻名
- 2015 年 Caddy 发布时，用户可以在下载页通过一组自定义插件，构建独一无二的按需 Caddy 版本
- Caddy 开发团队称之为「buildworker」的东西，在 2020 年 Caddy v2 GA 后不久被重写
- 新版本运行得相当平稳，抱怨很少 —— 直到 2023 年初
- %3Aquality(90)%2F&w=3840&q=75)

## 导读

*Mohammed Al Sahaf 是三星电子沙特阿拉伯的技术产品经理。本职工作之外，他在 Caddy 团队中致力于解决第三个千年里 web 服务器面临的一系列问题。Mohammed 是 Kadeessh（前身 caddy-ssh）的作者，也是众多 Caddy 模块的维护者。不写代码时，他靠咖啡努力追赶生活与睡眠。你可以在* *[caffeinatedwonders.com](http://caffeinatedwonders.com)** 找到他那些与咖啡因有关的奇思妙想。*（全文分 3 个小节展开。）

---

作为 OSS 项目 [Caddy server](https://caddyserver.com/) 的维护者，我们深知端到端可观测性在加速根因分析、降低 MTTR 方面的价值。但与其把所有「无差别的重活」都花在运维一套可观测性栈上，我的团队希望把尽可能多的时间投入到核心使命：开发和优化我们的开源项目。

这就是我们最近迁移到 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt) 的最主要动因之一。

本文中，我会更细致地讲讲 Caddy 团队为什么选择 Grafana Cloud 作为可观测性方案，以及它未来将如何帮助我们推进 Caddy 项目。

> ### 为你的 OSS 项目获取免费 Grafana Cloud Pro 账号
>
> 全栈可观测性对任何 OSS 项目的进步与繁荣都至关重要。这就是为什么 Grafana Labs —— 一家把开源软件写在 DNA 里的公司 —— 为 Caddy 这类 OSS 项目的维护者提供免费的 Grafana Cloud Pro 账号。想获得你的 Cloud Pro 账号？可以通过 [community@grafana.com](mailto:community@grafana.com) 联系我们。

## 我们走向 Grafana Cloud 的路径

[Caddy](https://caddyserver.com/) 是一个用 Go 编写的可扩展 web 服务器，以首个正式可用的 HTTP/2 服务器而闻名。Caddy 的旗舰特性包括通过 [ACME 协议](https://caddyserver.com/features#automatic-https-acme)实现[自动获取与管理 HTTPS/TLS](https://caddyserver.com/features#automatic-https)，以及稳健的 [OCSP](https://caddyserver.com/#gold-standard) stapling。

2015 年 Caddy 发布时，用户可以在[下载页](https://caddyserver.com/download)通过一组自定义插件，构建独一无二的按需 Caddy 版本。随着 Caddy 需求增长，这个自定义构建器经受住了时间考验。Caddy 开发团队称之为「buildworker」的东西，在 2020 年 Caddy v2 GA 后不久被重写。重写的目的是适配新的模块结构与构建流程，底层使用 [xcaddy](https://github.com/caddyserver/xcaddy) —— 一个用于生成自定义 Caddy 构建的便捷库与工具。新版本运行得相当平稳，抱怨很少 —— 直到 2023 年初。

这时，我们开始听说下载请求无响应、下载页无法构建所请求的自定义 Caddy 版本。我们当时依赖云厂商的 dashboard 监控服务器健康，并在需要时手动翻 [journald](https://www.freedesktop.org/software/systemd/man/latest/systemd-journald.service.html) 来定位和排查问题。云厂商的 dashboard 提供了服务器资源利用率的高层视图，但无法深入洞察服务器上运行的应用。

缺少统一且易用的日志检查界面，也让这些事变得笨拙：离开键盘时排障、与团队成员分享有意思的日志行、跨服务边界追踪有问题的请求。更糟的是，这一切都是被动的：终端用户得先告诉我们，由于没有告警，我们无法主动行动或解决问题。意识到这些成长的烦恼，我们知道自己的基础设施需要一个更成熟的可观测性方案。

于是在 2023 年 3 月，我们联系了 Grafana Labs，得知他们有一个项目，为 OSS 项目维护者提供免费的 Grafana Cloud Pro 账号（这里要特别感谢 Dave Henderson —— Caddy 项目的同僚、Grafana Labs 的资深软件工程师，是他帮我们发现了这个项目）。这个 Grafana Cloud Pro 账号让几位 Caddy 项目维护者得以监控我们的基础设施，而在试用 [Linux Server 集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-linux-node/?pg=blog&plcmt=body-txt)提供的仪表盘之后，我们几乎立刻感受到了价值。

## 用 Grafana Cloud 更快做根因分析

上手 Grafana Cloud 时，我们按照集成引导步骤在所有服务器上安装并配置了 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=how-the-open-source-caddy-server-uses-grafana-cloud-for-full-stack-observability&plcmt=in-text)。由于知道 buildworker 是瓶颈，我们定制了一个仪表盘，从多个角度检查 buildworker 节点。`node_exporter` 对理解我们的工作负载如何影响它所在的实例至关重要。

%3Aquality(90)%2F&w=3840&q=75)

我们很快发现存在 [goroutine](https://go.dev/tour/concurrency/1) 泄漏，原因是一些包含较重模块的长时间构建。我们在一张时间序列图上观察到 goroutine 数量在长时间内持续增长，却从未回落到零线：

%3Aquality(90)%2F&w=3840&q=75)

长时间构建直到最近才成为问题，我们知道这可能是个症状。构建请求上设了超时，所以我们至少知道一个触发因素。处理这个症状可以确保卡住的作业不会无限运行或消耗资源。当我们修掉 buildworker 上的 goroutine 泄漏后，看到仍可能有尖峰，但曲线不再是一直向上抬升：

%3Aquality(90)%2F&w=3840&q=75)

尽管解决了 goroutine 泄漏，我们仍需找到并解决服务器性能问题的根因。问题依然存在：为什么那些构建很慢？编译依阶段不同会消耗 RAM、CPU 与 I/O。我们观察到无响应的报告从未与 RAM 过度使用相关联，但 CPU 利用率一直很高 —— 高到 SSH 登录都无法在合理时间内被接受。这是让我们发现「我们的进程是 CPU 密集型而非内存密集型」的关键认知。它给了我们新的行动计划：buildworker 服务器升级应当针对 CPU 做优化。

## Caddy 与 Grafana Cloud 的下一步

我们的计划成功了，但远未结束。SRE 是一个持续改进的过程。

展望未来，Grafana Cloud 中的可观测性工具将让我们能在问题出现时高效诊断与处置。日志聚合让我们能把不同应用与系统边界上的各种事件关联起来；持续监控让我们能在活动量骤降时告警，并看到骤降前后的事件；profiling 指出资源利用率欠佳之处；合成监控则提供外部视角，用周期性 PING 和/或 TRACEROUTE 把系统当作黑盒来观测。我们期待用 Grafana Cloud 推进我们的可观测性策略 —— 以及 Caddy OSS 项目。

下图把这次排障的推理链条画出来 —— 注意它是「先治症状、再找根因」两段式：

```
 现象：下载页偶发构建失败 / 无响应
   │
   ▼
 ① 有仪表盘之后才看得见的东西
    node_exporter → goroutine 数量长期单调上升，从不回零
   │
   ▼
 ② 先治症状（缓解，不是根因）
    给构建请求加超时 → 卡住的作业不会无限跑
    修 goroutine 泄漏 → 曲线不再持续抬升
   │
   ▼
 ③ 仍然慢，继续追根因
    RAM 报告一直正常 ──✗ 不是内存瓶颈
    CPU 长期高位，高到 SSH 都登不上 ──✓ 是 CPU 瓶颈
   │
   ▼
 ④ 行动计划：升级 buildworker，按 CPU 优化
```

关键转折点是第 ③ 步的排除法：如果一开始就按「内存不足」去扩容，钱花了问题还在。

> 💡 **译注**：goroutine 泄漏是 Go 程序的经典问题，特征是**数量单调不降**（而非「很高」）。正常程序里 goroutine 会随着请求结束被回收，曲线应当在高位波动并回落；如果基线持续抬升、永不归零，说明有 goroutine 卡在 channel、锁或网络 I/O 上永不退出。文中「长时间构建 + 较重模块」正是典型场景：构建超时逻辑如果没有正确取消子 goroutine，就会每次构建漏掉一批。另外要注意「先加超时再修泄漏」这个顺序 —— 加超时是止血（避免资源无限累积），修泄漏才是根因，而两者不冲突。

*想进一步了解如何为你的 OSS 项目获得 Grafana Cloud Pro 账号，请联系* *[community@grafana.com](mailto:community@grafana.com)**。*

---

## 总结

**关键结论**

- Caddy 是一个用 Go 编写的可扩展 web 服务器，以首个正式可用的 HTTP/2 服务器而闻名
- 2015 年 Caddy 发布时，用户可以在下载页通过一组自定义插件，构建独一无二的按需 Caddy 版本
- Caddy 开发团队称之为「buildworker」的东西，在 2020 年 Caddy v2 GA 后不久被重写

**行文脉络**

- 我们走向 Grafana Cloud 的路径
- 用 Grafana Cloud 更快做根因分析
- Caddy 与 Grafana Cloud 的下一步

*（本段由正文结构与核心要点自动整理。）*
