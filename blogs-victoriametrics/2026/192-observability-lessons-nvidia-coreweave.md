# 从 NVIDIA 和 CoreWeave 身上学到的可观测性经验

> 原文标题：Observability Lessons NVIDIA and CoreWeave
> 原文链接：https://victoriametrics.com/blog/observability-lessons-nvidia-coreweave/
> 发布日期：2026-10-19

---


## 核心要点

- 许可：VictoriaMetrics 是 Apache 2.0，所以 NVIDIA 可以自由地把它打包进自己的技术栈并再分发
- 两家公司都是独立采用 VictoriaMetrics 的
- 但 NVIDIA 确实选择 了 VictoriaMetrics 作为默认的 metrics 后端
- 发布说明里没说 NVIDIA 为什么选 VictoriaMetrics，不过我能想到几个理由
- 简单：VictoriaMetrics 以单个二进制运行，没有外部依赖

## 导读

一个开源项目能遇到的最好的事，就是它走进了世界上一些最大的科技公司。2026 年 9 月，**这件事在一周内发生了两次**：VictoriaMetrics 现在被正式打包进 [NVIDIA Cloud Functions](https://docs.nvidia.com/nvcf/release-notes/2026/9/22) 的自托管版本（self-managed edition）里，而我还得知 [CoreWeave 正在使用 VictoriaMetrics](https://www.coreweave.com/blog/coreweave-mission-control-agent-brings-operational-intelligence-to-ai-workloads) 作为其全部基础设施客户的 metrics 后端。两家公司都是独立采用 VictoriaMetrics 的。事实上，[我们也是刚刚才知道这些集成](https://www.linkedin.com/feed/update/urn:li:activity:7514478605242933248/)。（全文分 3 个小节展开。）

---

就像 [OpenAI 选择我们的可观测性技术栈做内部开发](https://victoriametrics.com/blog/observability-lessons-from-openai/) 或 [Airbnb 用 vmagent 聚合每秒 1 亿个 sample](https://victoriametrics.com/blog/how-airbnb-built-a-high-volume-metrics-pipeline-with-opentelemetry-and-vmagent/) 那两次一样，看到大家如何使用我们的项目，我非常高兴。这是[开源本身就是最好的营销](https://victoriametrics.com/blog/open-source-is-good-marketing/)的一个完美例证。

两家公司使用 VictoriaMetrics 都不只是为了仪表盘：在 NVIDIA 它驱动一个 autoscaler，在 CoreWeave 它为一个 AI agent 提供数据。

## NVIDIA Cloud Functions 的自动扩缩容

[NVIDIA Cloud Functions（NVCF）](https://github.com/NVIDIA/nvcf) 是 NVIDIA 用来把 GPU 工作负载作为函数运行的平台。你把一个推理模型打包，NVCF 会把请求路由到能服务它的 GPU worker 上。NVIDIA 的自托管版本把同一套平台带到了你自己的 Kubernetes 集群里，而 NVCF Release 1.0.1 默认打包了一个[单机版 VictoriaMetrics chart](https://docs.victoriametrics.com/helm/victoria-metrics-single/) 作为 metrics 存储。

在这样的平台里，metrics 后端通常最终的归宿是某块 Grafana 仪表盘后面的数据源。但 NVCF 做的事完全不同：它把 VictoriaMetrics 的数据用于自动扩缩容。一个叫 Function Autoscaler 的组件读取调用指标和队列深度，为每个函数扩缩所需的 GPU 实例数。

下图示意 NVCF 中这个自动扩缩容闭环——注意 VictoriaMetrics 处在决策路径上，而不只是展示路径上：

```
   ┌──────────────┐   invoke    ┌─────────────────┐
   │  客户端请求   │────────────▶│  NVCF 路由 /     │
   └──────────────┘             │  GPU worker 池   │
                                └────────┬────────┘
                                         │ 调用指标 (invocations)
                                         │ + 队列深度 (queue depth)
                                         ▼
                                ┌─────────────────┐
                                │  OpenTelemetry  │
                                │  Collector      │
                                └────────┬────────┘
                                         │ 开放协议写入
                                         ▼
                                ┌─────────────────┐
                                │ VictoriaMetrics │◀──┐
                                │ (single-node)   │   │ 查询
                                └────────┬────────┘   │
                                         │            │
                                         ▼            │
                                ┌─────────────────┐   │
                                │ Function        │───┘
                                │ Autoscaler      │
                                └────────┬────────┘
                                         │ 调整 GPU 实例数
                                         ▼
                                  回到 GPU worker 池
```

有意思的是，NVIDIA 并没有强制用户使用 VictoriaMetrics。这套技术栈用 [OpenTelemetry](https://docs.victoriametrics.com/opentelemetry/) Collector 收集 metrics，并通过开放协议转发。但 NVIDIA *确实选择* 了 VictoriaMetrics 作为默认的 metrics 后端。发布说明里没说 NVIDIA 为什么选 VictoriaMetrics，不过我能想到几个理由：

- 简单：VictoriaMetrics 以单个二进制运行，没有外部依赖。
- 高效：[比 Prometheus 占用更少内存和磁盘](https://victoriametrics.com/blog/reducing-costs-p1/)的 metrics 存储，能在集群上留出更多空闲资源干正事。
- 可靠：metrics 必须可靠。如果后端挂了，扩缩容就停了。这让 VictoriaMetrics 成为 NVCF 里一个关键的活动部件。VictoriaMetrics 的设计目标就是在非正常关机后也不损坏数据，并且能在数秒内重启。
- 许可：VictoriaMetrics 是 Apache 2.0，所以 NVIDIA 可以自由地把它打包进自己的技术栈并再分发。

## CoreWeave 的结露难题

CoreWeave 售卖 AI 云，比如 GPU 集群、托管 Kubernetes 和存储。这家公司把 GPU 租给 AI 实验室用来训练和推理模型。CoreWeave 把基础设施遥测作为平台的一部分暴露给客户，而这家公司把自己的 VictoriaMetrics 部署[描述为世界上最大的部署之一](https://wf.coreweave.com/observability)。

仅这一条事实就够写一篇文章了，但 CoreWeave 的 [Mission Control Agent 公告](https://www.coreweave.com/blog/coreweave-mission-control-agent-brings-operational-intelligence-to-ai-workloads)里还有一个更好的故事：一个关于 AI、metrics 和湿空气物理学（psychrometrics）的故事。

### 湿空气图仪表盘

2026 年 9 月 24 日，CoreWeave Mission Control MCP 正式可用，客户可以接入 Claude 之类的 AI 工具，来做查询 metrics、访问 logs 或阅读文档之类的事。

下图示意如何用 MCP server 把 metrics 暴露给 AI agent：

```
  ┌──────────────┐   MCP 调用    ┌──────────────────┐
  │  AI 工具      │──────────────▶│ Mission Control  │
  │  (Claude 等)  │◀──────────────│ MCP server       │
  └──────────────┘   查询结果     └────────┬─────────┘
                                           │ MetricsQL / 查询
                                           ▼
                                  ┌──────────────────┐
                                  │  VictoriaMetrics │
                                  │  (基础设施遥测)   │
                                  └──────────────────┘

  人类提问题 → AI 通过 MCP 查真实数据 → 返回结论/代码/图表
```

Rick Donohue 是 CoreWeave 的一名设施工程师（facilities engineer），他用这条 MCP 连接去调查公司数据中心里的结露风险。任何比空气露点（dew point）更冷的表面上都会形成结露，比如 GPU 附近的冷却管道（我们都知道，水和电子设备不太合得来）。

Rick 懂物理，也知道 CoreWeave 本来就在收集温度和湿度读数。他需要的是一种能把这些读数挖出来的方式。Claude 查询了 VictoriaMetrics，找出了接近结露条件的读数，并生成了在仪表盘里创建[湿空气图（psychrometric chart）](https://en.wikipedia.org/wiki/Psychrometrics#Psychrometric_charts)的 JavaScript 代码。湿空气图描绘湿空气的热力学性质，这样 Rick 一眼就能看出哪些条件正在漂向结露。

下图示意湿空气图的读法——曲线是饱和线，越靠近它就越接近结露：

```
   含湿量 (g/kg 干空气)
        ▲
        │                        ╱ 饱和曲线 (RH = 100%)
        │                      ╱      ← 越过此线即结露
        │                    ╱
        │      · 当前读数   ╱
        │        ·        ╱
        │          ·    ╱      · 安全区
        │            ·╱
        └──────────────────────────────────────▶ 温度 (°C)

  仪表盘要做的事: 把每个测点的 (温度, 湿度) 画成点，
  看它离饱和曲线还有多远 —— 距离缩小就是在逼近结露。
```

> 💡 **译注**：psychrometrics（湿空气学）研究湿空气的热力学性质。露点温度是空气在水汽含量不变的前提下、冷却到开始凝结的温度；表面温度低于露点就会结露。工程上常用「干球温度 + 相对湿度 → 露点」的换算来设定机房送风温度的下限，避免在冷管道上凝水。

## 结语

我们构建了一个快速、开源、兼容 Prometheus 的 metrics 存储，并把它放在任何人都能用的地方。NVIDIA 选它作为其 GPU 平台的默认项，CoreWeave 用它作为自己的 metrics 后端。这说明开源能走得多远、扎得多深。

如果你在某个有意思的地方跑着 VictoriaMetrics，我们很想听听。[给仓库点个 star](https://github.com/victoriametrics/victoriametrics)，试试我们自己的 [MCP server](https://docs.victoriametrics.com/ai-tools/#mcp-servers)，或者在评论区、[我们的 Slack 频道](https://slack.victoriametrics.com/)讲讲你的故事。

- [ai](https://victoriametrics.com/blog/tags/ai/)
- [ai agents](https://victoriametrics.com/blog/tags/ai-agents/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [opentelemetry](https://victoriametrics.com/blog/tags/opentelemetry/)
- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)

---

## 总结

**关键结论**

- 许可：VictoriaMetrics 是 Apache 2.0，所以 NVIDIA 可以自由地把它打包进自己的技术栈并再分发
- 两家公司都是独立采用 VictoriaMetrics 的
- 但 NVIDIA 确实选择 了 VictoriaMetrics 作为默认的 metrics 后端

**行文脉络**

- NVIDIA Cloud Functions 的自动扩缩容
- CoreWeave 的结露难题
- 结语

*（本段由正文结构与核心要点自动整理。）*
