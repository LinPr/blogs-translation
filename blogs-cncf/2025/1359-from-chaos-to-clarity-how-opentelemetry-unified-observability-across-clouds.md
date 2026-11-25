# 从混乱到清晰：OpenTelemetry 如何统一跨云可观测性

> 原文标题：From chaos to clarity: How OpenTelemetry unified observability across clouds
> 原文链接：https://www.cncf.io/blog/2025/11/27/from-chaos-to-clarity-how-opentelemetry-unified-observability-across-clouds/
> 发布日期：2025-11-27

---

## 核心要点

- 一家组织的应用横跨 **AWS、Azure、GCP** 并保留部分自建机房，每个云各带一套原生可观测栈（CloudWatch / Azure Monitor / Stackdriver / Prometheus + ELK），排查**一个请求要开五个仪表板**。
- 痛点有四个：同类信号多套工具、端到端不可见、插桩方式不一致、换工具必须**重写插桩**——最后一点是最大的现代化阻碍。
- 转折点是把插桩与后端解耦：用 OTel SDK 统一采集，把数据全部送到 **OTel Collector**，由 Collector 决定路由，应用不再关心数据去哪里。
- 落地分三步：先给少数关键微服务加 OTel SDK，再集中部署 Collector（OTLP 接入 → 处理 → 导出），最后 traces 进 Jaeger、metrics 进 Prometheus、Grafana 做统一视图。
- 收益是可量化的五个方向：单一视图、跨云一致的数据、**MTTR 下降**、换后端不动应用代码、消除冗余工具带来的成本与厂商锁定。
- 四条经验：从小处开始、不要直连厂商 SDK、采用语义约定（Semantic Conventions）、尽早把开发者拉进来。

## 导读

多云带来的隐形账单不是带宽，而是可观测性碎片化：每个云都有自己的一套监控，同一个请求跨三个云就断成三截。这篇文章复盘了一个真实组织的迁移过程——从「五个仪表板调一个请求」到「App → OTel SDK → Collector → Jaeger/Prometheus/Grafana」的单一通路。它给出的不是产品选型建议，而是一条可复制的路径：先解耦插桩，再集中 Collector，最后统一查询层，并且强调了语义约定在这个过程中的作用。如果你正在多套 APM 之间来回切换，这篇文章的迁移顺序和踩坑经验值得先读。

---

现代应用很少再只待在一个地方。有一家组织的应用足迹分布在 **AWS、Azure 和 GCP** 上，还有些负载仍然跑在自建机房。这种多云策略给了他们韧性与灵活性，但也带来一项隐性成本：**可观测性碎片化（observability sprawl）**。

每家云厂商都带着自己的原生可观测栈。在 AWS 上他们用 **CloudWatch**；在 Azure 上用 **Azure Monitor**；在 GCP 上用 **Stackdriver**；在自建机房里则是 **Prometheus** 和 **ELK** 的混合。再加上几款第三方 APM 工具，工程师们突然要**为了调试一个请求而同时照看五个仪表板**。

这拖慢了他们的节奏。平均修复时间（MTTR）持续攀升，开发者花在拼接日志和 trace 上的时间比写代码还多。

转折点出现在这家组织采用 **OpenTelemetry（OTel）** 的时候——这是一个 CNCF 毕业项目，也是社区驱动的可观测性标准。起初只是个小实验，很快就成了他们可观测性策略的骨干，也与 CNCF 社区整体走向平台工程成熟、走向标准化遥测实践的趋势一致。

### 问题：可观测性工具碎片化

先拆解一下在有 OpenTelemetry 之前发生了什么：

- **同一用途有多套工具**
  - 指标：Prometheus（自建机房）+ CloudWatch（AWS）+ Azure Monitor（Azure）。
  - 日志：ELK（自建机房）+ Stackdriver（GCP）。
  - Trace：一款商业 APM 工具。
- **缺乏端到端可见性**：一个从 AWS Lambda 发起、经过 Azure 上托管的 API、最后打到 GCP 数据库的请求，无法被完整追踪。工程师只看到请求的碎片，看不到**全貌**。
- **插桩方式不一致**：每套工具都要求自己的 SDK 和 agent。这意味着额外的开发投入，以及遥测数据上的不一致。
- **厂商锁定**：换工具或整合数据需要**重写插桩**——这是现代化的巨大阻碍。

结果就是：可见性碎片化、故障时间更长、工程师挫败。这个模式与许多 CNCF 最终用户组织在 TAG Observability 讨论中分享的情况一致——复杂性在增长，却没有统一的遥测层。

> 💡 **译注**：厂商锁定之所以在这一场景下格外致命，是因为插桩代码是**嵌在业务代码里**的。换 APM 意味着改动每一个服务的初始化逻辑、重新回归测试、再分批上线，成本与「换一个后端地址」完全不是一个量级。OTel 之所以能破局，靠的是把「产生遥测」和「投递遥测」拆成两件事：SDK 只负责按语义约定产出 OTLP，至于这份数据最后进 Jaeger 还是 Datadog，由 Collector 的 exporter 决定，应用侧一行不用改。

下图是迁移前后的拓扑对比：

{{< figure src="/images/posts/cncf/1359-from-chaos-to-clarity-how-opentelemetry-unified-observability-across-clouds/01-before-after.svg"
    caption="迁移前每个云各自闭环、开发者要跨五个控制台；迁移后所有信号经过 OTLP 汇入 Collector，再由 Collector 分发到 Jaeger、Prometheus 与 Grafana。" >}}

### 转折点：为什么选 OpenTelemetry

这家组织需要一种方式把**插桩与后端工具解耦**。于是 **OpenTelemetry** 登场。

OpenTelemetry 是一套**采集 trace、metric 和 log 的开源标准**。作为 CNCF 生态的一部分（与 Prometheus、Fluent Bit、Jaeger 等项目并列），OTel 提供：

- **多语言 SDK**，覆盖主流语言（Java、Python、Go、Node.js、.NET 等）。
- 一个 **Collector**，接收遥测数据、处理它，并导出到任意后端。
- **语义约定（Semantic Conventions）**，用来在服务之间标准化遥测数据。

换句话说：**插桩一次，导出到任何地方**。

### 方案：落地 OpenTelemetry

迁移分三个阶段进行。

#### **1. 给应用插桩**

团队先从几个关键微服务入手，加入 **OTel SDK**。这些 SDK 以极小的代码改动自动采集 trace、metric 和 log。以 Python 为例：

（原文此处为截图）

这段代码展示了应用如何开始把 trace 发送到 **OTel Collector**。

#### **2. 部署 OTel Collector**

**OpenTelemetry Collector** 成为系统的心脏。应用不再把遥测数据直接发给各厂商的工具，而是全部发给 Collector。

Collector 负责：

- **接收遥测数据**（通过 OTLP 协议）。
- **处理**（补充元数据、采样、过滤）。
- **导出**（到 Prometheus、Jaeger、Grafana、Datadog 等）。

示例配置：

```
receivers:
  otlp:
    protocols:
      grpc:
      http:

exporters:
  prometheus:
    endpoint: "0.0.0.0:9464"
  jaeger:
    endpoint: "jaeger:14250"
    tls:
      insecure: true

service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [jaeger]
    metrics:
      receivers: [otlp]
      exporters: [prometheus]
```

（原文此处为截图）

现在，**应用不再关心数据去了哪里**。路由由 Collector 处理。

Collector 在链路中承担的角色可以拆成三段流水线：

{{< figure src="/images/posts/cncf/1359-from-chaos-to-clarity-how-opentelemetry-unified-observability-across-clouds/02-collector-pipeline.svg"
    caption="Collector 的三段式结构：receiver 用 OTLP 接收，pipeline 按信号类型分别处理，exporter 再按后端能力分发——traces 走 Jaeger，metrics 走 Prometheus。" >}}

#### **3. 统一可观测性**

trace 进入 **Jaeger**、metric 进入 **Prometheus** 之后，**Grafana** 里的仪表板成了唯一的观察窗口。

**之前（工具各自为政）：**

AWS → CloudWatch

Azure → Azure Monitor

GCP → Stackdriver

自建机房 → Prometheus + ELK

**之后（OTel 驱动）：**

应用 → OTel SDK → OTel Collector → [ Jaeger | Prometheus | Grafana ]

这就是那个「啊哈」时刻。工程师现在可以在一个视图里，跨 AWS、Azure 和 GCP **端到端**地追踪一个请求。

### 获得的收益

这家公司立刻看到了改善：

- **统一可观测性** → 不必再在多个仪表板之间来回跳。
- **数据一致** → 无论来自哪个云，遥测数据的形态都一样。
- **MTTR 更快** → 工程师可以跨服务追踪故障。
- **灵活** → 从 Jaeger 换到 Datadog、从 Prometheus 换到 CloudWatch 都很容易，不用碰应用代码。
- **成本优化** → 消除冗余工具与厂商锁定。

这些结果与社区在多云环境中关于开放标准价值的更广泛发现是一致的。

### 经验教训

1. **从小处开始**：先给一个服务插桩，再扩展。
2. **使用 OTel Collector**：不要直接把遥测数据发给厂商。
3. **采用语义约定**：一致的命名让分析更容易。
4. **尽早让开发者参与**：好的可观测性需要开发者的认同。

把可观测性当作平台工程策略的一部分，而不是一次性的工具选型决定。

### 结语

对这家公司而言，OpenTelemetry 被证明不只是一套新的可观测性框架——它成了把碎片化的多云生态粘合在一起的统一层。曾经的混乱——在多个仪表板之间穿梭、艰难地把日志和指标对应起来、请求跨云边界就丢失——被转化成了一套内聚的、与云无关的可观测性策略。

通过采用 OpenTelemetry：

- 开发者获得了一个统一的插桩标准，在 AWS、Azure、GCP 和自建系统上都能用。
- 运维团队解锁了真正的端到端追踪，无论请求是从 AWS Lambda 发起、经过 Azure API Gateway，还是最终落在 GCP Cloud SQL，都能被无缝跟随。
- 管理层看到了成本下降与厂商独立性，可以自由选择（或切换）Jaeger、Prometheus、Grafana 或 Datadog 这类后端，而不必重写代码。
- 整个组织缩短了平均修复时间（MTTR），实现更快的事件响应，对生产环境也更有信心。

最大的收获是什么？灵活性与面向未来。OpenTelemetry 让这家组织能够拥抱多云，而不被各云厂商的可观测性生态绑住。开发者可以专注于构建功能，而不是和遥测数据较劲；SRE/DevOps 团队终于有了系统的统一视图。

如果你的组织正被工具碎片化和跨云的可见性割裂所困扰，CNCF 可观测性生态——包括 OpenTelemetry——可以帮你重新拿回控制权。

作为全球数字服务领导者，Infosys 展示了如何借助 OpenTelemetry 在复杂的微服务环境中获得实时洞察、改善系统性能、增强排障能力。这种方式保障了现代云原生应用中的运维卓越、问题快速发现与无缝扩展。从小处开始，先用一个服务做实验，然后再逐步铺开。回报——一套简化、可扩展、厂商中立的可观测性栈——完全值得这些投入。

插桩一次。随处观测。掌握你自己的可观测性旅程。

---

## 总结

- **碎片化的代价被低估**：多套可观测栈的直接成本是许可费，间接成本是 MTTR 与工程师的注意力，后者往往更贵。
- **解耦点要选在「插桩 ↔ 后端」之间**：这是 OTel 最关键的设计，也是这篇文章里唯一真正改变局面的动作，其余都是执行细节。
- **Collector 是架构意义上的中心**：它让「数据去哪里」变成配置项而不是代码改动，也让采样、过滤、补元数据有了统一的落点。
- **语义约定决定了收益上限**：没有一致的属性命名，跨云的数据虽然「都在一个库里」，却仍然对不上。
- **迁移顺序不可颠倒**：先插桩一两个服务拿到信心，再上 Collector，最后才动查询层；一上来就统一所有服务，几乎必然半途而废。
- **一句话概括**：把遥测的产生与投递分开，多云就不再是五套监控，而是一条通路加多个出口。
