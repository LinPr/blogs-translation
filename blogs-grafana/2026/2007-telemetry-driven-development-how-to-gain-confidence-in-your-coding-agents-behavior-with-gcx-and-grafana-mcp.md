# 遥测驱动的开发：用 gcx 与 Grafana MCP 对自己的 coding agent 行为建立信心

> 原文标题：Telemetry-driven development: How to gain confidence in your coding agents' behavior with gcx and Grafana MCP
> 原文链接：https://grafana.com/blog/telemetry-driven-development-how-to-gain-confidence-in-your-coding-agents-behavior-with-gcx-and-grafana-mcp/
> 发布日期：2026-07-28

---


## 核心要点

- 告诉 agent 把系统的内存占用降低 10%，它可以查询 profiling 数据、找到代码中的热点，并创建一个草稿 PR 说明它改了什么
- 然后你还得去理解 k6 创建测试脚本的语法，可能还要搞清如何在本地运行 k6
- 现在有了 AI，你可以让 agent 生成那些示例流量、写测试脚本，甚至替你在 Docker 容器里把 k6 跑起来
- 从那里，你可以用你的 k6 脚本与遥测设置来证明这个改动确实有效
- 这些已有的数据点可以成为你 agent 规格（spec）的一部分，与你的书面规格和测试标准互为补充

## 导读

告诉 agent 把系统的内存占用降低 10%，它可以查询 profiling 数据、找到代码中的热点，并创建一个草稿 PR 说明它改了什么；然后你还得去理解 k6 创建测试脚本的语法，可能还要搞清如何在本地运行 k6；现在有了 AI，你可以让 agent 生成那些示例流量、写测试脚本，甚至替你在 Docker 容器里把 k6 跑起来。全文分 2 个小节展开。

---

## 遥测驱动的开发

除非你的系统是全新的，否则它很可能已经在发出遥测，而且你已经有一些 dashboard 或 SLO 在监控它的健康度。这些已有的数据点可以成为你 agent 规格（spec）的一部分，与你的书面规格和测试标准互为补充。

> 如果你刚接触可观测性，或者不确定想在系统里要哪些 metrics 或遥测，又或者觉得添加它们的工作量难以承受，看看 gcx 内置的 `gcx-observability` skill——它会引导你和你的 agent 为代码库加埋点，并展示你还可以用哪些其它可观测性特性。用 `gcx agent skills get gcx-observability` 查看这个 skill。

为了说明这一点，我们继续用支付服务商的例子，其中已有一个展示 RED metrics 的 dashboard。你需要确保能发现新服务商带来的问题，于是你告诉 agent 把 dashboard 更新为按服务商汇总 metrics。借助 gcx 或 Grafana MCP server，你的 agent 可以读取并更新这些 dashboard。它还可以把更新后的 dashboard 规格写入源码控制，或直接推回 Grafana。它甚至能检查 dashboard 里用到的查询，并在代码库中找到需要更新遥测的位置。

为了在构建时最好地利用遥测，你的 agent 还需要不断迭代改动，直到观察到期望的行为。要看到那些 metrics 里的数据，它需要从你的本地构建导出遥测。这类搭建任务在 AI 加持下容易得多：agent 已被训练过众多开源可观测性产品，知道如何运行一个 OpenTelemetry Collector 并把这些数据发到你的 Grafana stack（参见我们 CTO Tom Wilkie 的文章 [为什么开源是 AI 的外挂](https://www.cio.com/article/4134023/why-open-source-is-the-cheat-code-for-ai.html)）。

如果你想要完全本地的环境，可以让你的 agent 使用 [grafana/otel-lgtm](https://grafana.com/docs/opentelemetry/docker-lgtm/?pg=telemetry-driven-development-how-to-gain-confidence-in-your-coding-agents-behavior-with-gcx-and-grafana-mcp&plcmt=in-text) Docker 镜像，获得开箱即用的 LGTM stack。你还可以配置 gcx 与这个本地 Grafana 实例交互。在我们的例子里，你可以用 `gcx resources pull` 从生产拉取 payments dashboard，再推入你的本地 Grafana 实例。Agent（在过程中阅读 gcx 文档的帮助下）也能帮你调整一些数据源设置，于是你就有了可用于验证的 dashboard 与 metrics。

结果就是，你从遥测中获得了一个完全自动化的反馈回路，coding agent 可以用它迭代改动，直到达到你期望的状态。

### 生成一些流量

接着，也许你需要模拟一些支付流量来观察它的行为。这又是那种过去耗时且困难的任务：没有 AI 时，你需要理解流量的形状，然后要么手写一些示例请求来覆盖你能想到的场景，要么用某个 fuzzer 给流量加点多样性。然后你还得去理解 [k6](https://grafana.com/docs/k6/latest/?pg=telemetry-driven-development-how-to-gain-confidence-in-your-coding-agents-behavior-with-gcx-and-grafana-mcp&plcmt=in-text) 创建测试脚本的语法，可能还要搞清如何在本地运行 k6。这至少是一天的工作量。

现在有了 AI，你可以让 agent 生成那些示例流量、写测试脚本，甚至替你在 Docker 容器里把 k6 跑起来。它能访问生产遥测，知道什么样的请求形状与速率对你最有用。然后你可以观察系统在负载下的表现。这让你更接近"证明系统在真实条件下能工作"。

> k6 自带一套 agent skill，你可以用 `k6 x agent init <target>` 安装（例如 `k6 x agent init claude-code`，或用 `--all` 覆盖所有受支持的工具）。像这个工作流的其余部分一样，这些 skill 也取材于你的遥测：它们能教会你的 agent 从真实流量中编写新测试、判断一次失败的运行是测试的问题还是被测系统的问题，并分析各次运行的趋势，在阈值成为生产问题之前提出修复或收紧阈值。

当你能看到本地构建跑起来，并且能看到它在某种真实负载下按你预期的方式行为和表现，你会更有信心。你可以更快地构建，同时仍然感觉在掌控之中。

## 改进回路

Agent 也能为你提出改进。告诉 agent 把系统的内存占用降低 10%，它可以查询 profiling 数据、找到代码中的热点，并创建一个草稿 PR 说明它改了什么。从那里，你可以用你的 k6 脚本与遥测设置来证明这个改动确实有效。

Grafana Labs 的 Tempo 团队已经在使用类似这样的模式：他们有一个定制的 agentic harness，会在一个承载显著负载的开发环境（通常是 bucket 里几 TB 数据）上迭代进行性能分析。

每次分析，它都会对 dev 环境执行一些查询以获得基线。然后它检查该部署的 profiles 寻找可优化的候选点。若找到候选，它就实现改动、部署，并重新运行同样的查询与基线对比。有了这些数据，团队就能决定是否要提交这个改动。

下图示意遥测驱动开发的闭环：

```
     ┌──────────────────── 反馈回路（agent 自动迭代）─────────────────────┐
     │                                                                   │
     ▼                                                                   │
  ┌──────────────┐   ┌───────────────┐   ┌──────────────┐   ┌─────────┐ │
  │ 改代码       │──▶│ 本地构建      │──▶│ 导出遥测     │──▶│ 看数据  │ │
  │              │   │              │   │ OTel Collector│  │ dashboard│ │
  └──────────────┘   └───────────────┘   │ 或 otel-lgtm │   │ metrics │ │
        ▲                                └──────────────┘   └────┬────┘ │
        │                                                         │     │
        │  未达期望状态 ←─────────────────────────────────────────┘     │
        │                                                               │
        └──────────── 达到期望状态，退出回路 ──────────────────────────┘

  两个类似的"改进回路"（结构与上面同构）
  ┌───────────────────────────────┐  ┌──────────────────────────────────┐
  │ 减少内存 10%                  │  │ Tempo 团队的 agentic harness     │
  │ 查 profiles → 找热点          │  │ 查 dev 环境 → 得基线             │
  │ → 草稿 PR → k6 + 遥测证明有效 │  │ → 查 profiles → 找候选           │
  │                               │  │ → 实现/部署 → 重跑同一查询对比   │
  └───────────────────────────────┘  └──────────────────────────────────┘

  gcx / Grafana MCP 在其中的角色
  ┌────────────────────────────────────────────────────────────────────┐
  │ 读写 dashboard（也可写入源码控制 or 推回 Grafana）                │
  │ 检查 dashboard 里的查询 → 定位代码中需更新遥测的位置              │
  │ gcx resources pull：从生产拉 dashboard → 推入本地 Grafana         │
  └────────────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇文章的核心思路叫 **telemetry-driven development（遥测驱动开发）**，关键洞见是：你不需要为 agent 新建一套验证体系，**已有的 dashboard 和 SLO 本身就是现成的规格**。这在实践中非常实用——大多数人卡在"怎么知道 agent 改对了"这一步，而答案往往就在你已经有的 RED dashboard 里：把新的支付服务商维度加进去，让指标按服务商拆分，agent 改完代码后本地跑一遍，指标能起来就说明通了。几个值得注意的落地细节：① **本地闭环的关键是"能导出遥测"**——`grafana/otel-lgtm` 这个镜像就是为此准备的，它是 OTel Collector + Loki + Grafana + Tempo + Mimir 的打包版本，一条 docker 命令就有完整的 LGTM stack，比逐个装组件省事得多。② `gcx resources pull` 这个用法很巧：把**生产**的 dashboard 拉到**本地** Grafana，于是本地验证用的视图和生产视图是同一份定义，不会出现"本地看着好、上线就不对"。③ 关于 k6，注意 `k6 x agent init <target>` 是安装 **agent skill**（教你的 coding agent 怎么写 k6 测试），不是安装 k6 本身；它们的价值在于"从真实流量中编写测试"和"判断失败是测试的问题还是被测系统的问题"——后者尤其重要，因为负载测试失败时，误判方向会浪费大量时间。④ Tempo 团队那个 harness 值得单独提一句：它的环境是**几 TB 数据的 dev bucket**，这说明 agentic 性能优化要能成立，前提是有一个**足够真实的数据集**——数据量太小，热点根本不会显现，profiles 也就不可信。

---

## 总结

**关键结论**

- 告诉 agent 把系统的内存占用降低 10%，它可以查询 profiling 数据、找到代码中的热点，并创建一个草稿 PR 说明它改了什么
- 然后你还得去理解 k6 创建测试脚本的语法，可能还要搞清如何在本地运行 k6
- 现在有了 AI，你可以让 agent 生成那些示例流量、写测试脚本，甚至替你在 Docker 容器里把 k6 跑起来

**行文脉络**

- 遥测驱动的开发
- 改进回路

*（本段由正文结构与核心要点自动整理。）*
