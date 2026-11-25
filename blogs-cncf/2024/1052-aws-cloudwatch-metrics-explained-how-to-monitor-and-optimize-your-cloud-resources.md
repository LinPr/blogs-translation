# AWS CloudWatch 指标详解：如何监控并优化你的云资源

> 原文标题：AWS CloudWatch metrics explained: how to monitor and optimize your cloud resources?
> 原文链接：https://www.cncf.io/blog/2024/12/02/aws-cloudwatch-metrics-explained-how-to-monitor-and-optimize-your-cloud-resources/
> 发布日期：2024-12-02

---

## 核心要点

- CloudWatch 的默认指标粒度是 **5 分钟**，勾选 Detailed Monitoring 后变成 **1 分钟**；高分辨率自定义指标可以做到 **1 秒**——粒度决定了你能抓到多短的毛刺。
- 四类必看指标：EC2 的 `CPU Utilization` 与 `Disk Read Ops`、RDS 的 `Database Connections` 与 `Freeable Memory`、Lambda 的 `Invocations` 与 `Errors`、EKS 的 Pod 级 CPU/内存与 `Request Latencies`。
- 静态阈值（如 CPU > 80%）误报多，改用 **anomaly detection** 动态告警 + **composite alarm** 多条件组合，能显著压掉噪声。
- 告警只是起点：用 SNS 发通知，用 Auto Scaling、Lambda、Systems Manager automation 做自动响应，才算闭环。
- 成本优化最直接的一招是看趋势：如果某个 EC2 实例 CPU 长期不超过 **10%**，大概率是过度配置，可以换更小的实例类型。
- 非 AWS 环境的数据可以通过 OpenTelemetry 汇入 CloudWatch，把它当统一的监控中枢，而不是只盯着 AWS 自家资源。

## 导读

AWS 环境一旦摊开——实例、数据库、服务、团队都在涨——「每块是否都在正常工作」这个问题就会迅速变得难以回答。CloudWatch 正是 AWS 给出的答案：采集指标、日志与事件，用告警判断异常，再触发自动动作。这篇文章从 CloudWatch 的定位讲起，说明它为什么在 AWS 生态里比其他云厂商的监控方案更「顺手」，然后给出四类核心指标的清单，并用一个 EC2 实例的实操把「开详细监控 → 看指标 → 建告警 → 用 `stress` 压测验证」整条链路走一遍。后半部分列出 5 个第三方增强工具与 8 条最佳实践，适合当作 CloudWatch 的上手清单。

---

随着你的 [AWS](https://middleware.io/solutions/aws/) 环境不断扩张——无论是资源数量、服务数量，还是团队规模——管理这些要素都会越来越困难。多个实例、数据库与服务并发运行时，维持一个清晰的整体视图很快就会变得力不从心。

这种增长往往让人难以判断：每个组件是否都在以最佳状态运行、是否达到了预期性能。理想情况下，你希望有一个系统既能监控基础设施的每个部分，又能提供实时洞察，确保一切按预期平稳运行。

这正是 [AWS CloudWatch](https://middleware.io/blog/analyze-aws-cloudwatch-resources/) 的用武之地。CloudWatch 是你监控、分析并针对关键指标采取行动的核心工具，覆盖范围不只限于 AWS 环境内部，也包括跑在本地或其他云平台上的外部应用与服务。它能给出每个 AWS 服务运行状况的有价值洞察，帮你有效管理与调优资源。

本指南的目的是提供清晰、可操作的指导，说明如何用 CloudWatch 指标维护一个[被良好监控的 AWS 环境](https://middleware.io/blog/aws-monitoring/)。从配置告警到使用 CloudWatch 自定义看板这类高级功能，我们会把 CloudWatch 提供的一切都过一遍，让你的基础设施保持最佳状态。

## 理解 AWS CloudWatch

AWS CloudWatch 不止于基础监控——它是一个综合性服务，帮你深入洞察 AWS 基础设施。

CloudWatch 的核心优势之一是能从广泛的数据源采集数据，包括 AWS 服务与外部应用。无论你是在监控 EC2 实例的性能、追踪 RDS 里的[数据库](https://middleware.io/blog/top-ways-to-prevent-database-failures/)连接、跟踪 Lambda 调用，还是通过 [OpenTelemetry](https://middleware.io/blog/what-is-opentelemetry/) 从本地服务器和第三方服务收集指标，CloudWatch 都会把这些指标汇总起来，给你一个覆盖整个基础设施的集中视图。

除了采集[指标](https://middleware.io/blog/devops-metrics-you-should-be-monitoring/)，CloudWatch 还提供[告警](https://middleware.io/platform/alerts/)能力。你可以设置告警，在达到某些阈值时通知你，从而在潜在问题升级之前做出响应。

这些特性让你对 AWS 环境有更强的掌控与理解，提供排障所需的洞察，维持基础设施的健康运转。

> 💡 **译注**：这里说的「集中视图」有一个容易被忽略的前提——CloudWatch 的指标模型是「命名空间（namespace）+ 维度（dimension）+ 指标名」的三元组，而不是 Prometheus 那种带自由标签的时间序列。维度组合越多，收费的 custom metric 就越多，所以设计维度时要在「可下钻」和「账单」之间做取舍。

## CloudWatch 指标在 AWS 资源管理中的重要性

CloudWatch 指标之所以关键，是因为它们提供 AWS 与非 AWS 资源运行状况的实时数据。它们帮你监控基础设施的各个方面，给出资源使用情况与潜在问题区域的洞察。

例如，CloudWatch 提供的 EC2 实例 **CPU Utilization** 指标，可以指出服务器何时处于高负载。这可能意味着你需要扩容，或者重新分配流量以避免变慢。类似地，CloudWatch 追踪的 RDS **Freeable Memory** 指标，能帮你判断数据库实例是否需要调整规格，以更有效地承载工作负载。

CloudWatch 对[成本管理](https://middleware.io/blog/reduce-observability-costs/)同样有价值。通过观察使用模式，你可能会发现某些实例长期只跑在容量的一小部分上。例如，如果看到某个 EC2 实例的 CPU 使用率从未超过 10%，这很可能说明你过度配置了，可以换成更小的实例类型来省钱。

与其他云平台相比，AWS CloudWatch 的优势在于它与整个 AWS 生态无缝集成。举例来说，Google Cloud 用的是 [**Cloud Monitoring**](https://middleware.io/blog/cloud-monitoring-tools/)，Azure 有 **Azure Monitor**——两者都是有效的工具，但在与各自云平台特定服务的集成深度上，都不及 CloudWatch 与 AWS 的贴合程度。这种紧密集成意味着 CloudWatch 不只是「看」，还能基于它追踪的指标触发动作（比如 Auto Scaling），这让它成为管理 AWS 资源时更具整体性的选项。

## AWS CloudWatch 的工作方式

AWS CloudWatch 的运作方式是：从各类来源采集指标、[日志](https://middleware.io/blog/what-is-log-monitoring/)与事件，来源包括 EC2、RDS、Lambda 等 AWS 服务，也包括本地服务器、外部云服务，以及用 OpenTelemetry 插桩的应用。这些指标被收集并对外提供，让你可以监控性能，并基于整个基础设施上的特定阈值设置告警。

把 CloudWatch 想象成 AWS 基础设施的监控中枢。它从不同服务抓取数据，转化为可行动的洞察，你可以通过看板可视化这些洞察，或用它们触发自动化动作。

例如，你可以定制 CloudWatch Dashboards，展示对组织运营至关重要的指标，比如 EC2 实例的 CPU 使用率或负载均衡器的请求数。可以设置告警，在这些指标达到预设阈值时通知你。这些告警还能发起自动化响应，例如扩容某个 Auto Scaling 组或执行一个 Lambda 函数，确保基础设施能对变化的条件迅速反应，无需人工介入。

下图示意这条链路：

{{< figure src="/images/posts/cncf/1052-aws-cloudwatch-metrics-explained-how-to-monitor-and-optimize-your-cloud-resources/01-cloudwatch-flow.svg"
    caption="CloudWatch 的数据流向：各数据源的指标经 Agent 或 API 进入 CloudWatch，由告警规则评估是否越过阈值，再通过 SNS 通知或直接触发 Auto Scaling、Lambda 等自动化动作。" >}}

## AWS CloudWatch 中需要监控的核心指标

[监控环境](https://middleware.io/blog/proactive-monitoring/)时，无论跑在 AWS 上还是之外，都有几个关键指标能提供关于服务性能与健康状况的有价值洞察。这里提到的指标都很基础，但要始终记住：指标的重要性会随你的 AWS 架构与工作负载而变化。

- **EC2 指标**：监控 **CPU Utilization** 与 **Disk Read Ops**，评估实例处理工作负载的能力。持续偏高的 CPU 使用率可能说明需要扩容；Disk Read Ops 的尖刺则可能暴露数据访问上的瓶颈。
- **RDS 指标**：密切关注 **Database Connections** 与 **Freeable Memory**。这两个指标帮你了解数据库的运行状况，以及是否需要调整规格或优化，避免出现连接被限流之类的问题。
- **Lambda 指标**：跟踪 **Invocations** 与 **Errors**，衡量无服务器函数的执行效率。错误数突然上升，往往意味着代码或触发器出了问题。
- **EKS 指标**：EKS 常常是 AWS 账单的大头，因此监控 **每个 Pod 的 CPU 与内存使用率**、**集群节点容量**以及**请求延迟**至关重要。这些指标能确保 Kubernetes 集群高效运行，且工作负载在 Pod 之间分布均匀。

CloudWatch 允许你创建自定义看板来可视化这些指标，给出服务性能的清晰视图，让你能快速发现并处理问题。这种全面监控确保基础设施按预期运行，减少意外宕机或性能退化的概率。

## 实操：创建并使用 CloudWatch 告警

用 CloudWatch 监控一个 EC2 实例，能帮你跟踪服务器处理工作负载的状况，并快速发现与解决 CPU 过高、网络流量异常这类潜在问题。下面是完整的逐步操作说明。

### 启动 EC2 实例

- 先登录 **AWS Management Console**，进入 **EC2** 服务。
- 点击 **Launch Instance**，按流程完成设置：
  - **Choose an Amazon Machine Image (AMI)**：选择合适的 AMI，例如 Amazon Linux 2 或 Ubuntu。
  - **Instance Type**：选择匹配工作负载的实例类型，例如 t2.micro（符合免费额度条件）。
  - **Configure Instance Details**：
    - 向下滚动到 **Monitoring** 部分，勾选 **Detailed Monitoring**。这个选项让 CloudWatch 以 **1 分钟**的间隔采集数据，而不是默认的 **5 分钟**——对于捕捉资源使用上的突发尖刺来说，这是必需的。

EC2 实例跑起来之后，就可以用 CloudWatch 来监控它了。

### 从 AWS 控制台进入 CloudWatch

- 启动实例后，回到 **AWS Management Console**，从服务列表中打开 **CloudWatch**。这里是你跟踪 EC2 实例性能相关全部指标的主入口。

### 查看 EC2 实例的指标

- 在 CloudWatch 中进入 **Metrics** 部分，选择 **EC2**。
- 点击 **Per-Instance Metrics**，查看该实例的指标列表。
- 选中你的实例，就能看到 CPU 使用率、网络流量、磁盘活动等指标的实时数据。

### 理解要监控的关键指标

CloudWatch 为 EC2 实例提供了不少指标，这里只聚焦最重要的几个：

- **CPU Utilization**：该指标表示当前被使用的 CPU 容量百分比。例如，如果发现 CPU 使用率持续偏高（比如超过 80%），可能说明实例已经难以承载工作负载，你需要考虑升级实例类型，或优化应用以更高效地处理负载。
- **NetworkIn / NetworkOut**：这两个指标跟踪实例接收与发送的数据量。数值偏高可能意味着[流量增长](https://middleware.io/customers/hotplate/)，在高峰期属于正常；但如果是突然的尖刺，则可能是异常活动。监控这些指标能帮你判断应用是遇到了高流量，还是存在潜在问题，例如未授权的数据访问。
- **Disk Read Ops / Disk Write Ops**：这两个指标反映实例读盘与写盘的频次。Disk Read Ops 代表读操作，Disk Write Ops 代表写操作。数值偏高可能意味着应用大量与磁盘上的数据交互，如果管理不当会导致响应变慢。例如，如果实例上跑着数据库，这两个指标飙升可能说明读写查询量增加了。

### 设置告警来监控指标

在理解了这些指标之后，很重要的是设置告警，在指标越界时通知你：

1. **创建告警**：在 CloudWatch 控制台进入 **Alarms**，点击 **Create Alarm**。
2. **选择指标**：选择你要监控的指标（例如 **CPU Utilization**）。
3. **设置阈值**：定义告警应在何时触发。例如，设置成 CPU 使用率超过 80% 时激活。这个阈值可以按你的具体需求调整。
4. **配置通知**：
   - 使用 **Amazon Simple Notification Service (SNS)** 发送告警。SNS 是一个消息服务，可以把通知投递到邮件、短信或 Lambda 函数等多个端点。
   - 创建一个 SNS 主题（例如 "EC2-High-CPU-Alert"），用你的邮箱地址订阅它，以便接收通知。

### 测试并验证你的 CloudWatch 告警

为了确认告警能正常工作，你可以在 EC2 实例上模拟负载：

1. **安装 `stress` 工具**：
   - 如果用的是 Amazon Linux 2 实例，执行：
     ***sudo yum install stress -y***
   - 如果是 Ubuntu，执行：
     ***sudo apt-get update && sudo apt-get install stress -y***
2. **跑一轮测试负载**：
   - 执行下面的命令，产生 5 分钟的 CPU 负载：
     ***stress --cpu 4 --timeout 300***
   - 这条命令会把 CPU 使用率推高，让你可以检查 CloudWatch 中的告警是否正确触发。

> 💡 **译注**：`--timeout 300` 这种「自己会结束」的压测方式很重要——手动 Ctrl-C 很容易忘，留下一个持续打满 CPU 的进程既污染指标又浪费钱。同理，在生产账号里做这类实验，建议用独立的测试实例或临时资源，避免压测数据混进真实告警的历史基线，让 anomaly detection 学歪。

## 为什么这种监控很重要

监控 EC2 实例不只是「看指标」，而是理解基础设施的行为方式。这个过程给出实例性能与稳定性的有价值洞察。例如，如果实例持续显示高 CPU 使用率，可能说明它已经难以承载工作负载；类似地，磁盘活动的突然增加可能意味着应用产生的数据超出预期，进而可能导致存储空间耗尽。

通过持续监控这些指标，你就能及时采取行动——无论是扩容以满足需求、调优应用以提升效率，还是排查流量或资源使用上的异常尖刺。这种主动的方式确保你的 AWS 环境保持可靠，并能对变化的条件做出反应。

## 监控 AWS CloudWatch 的 5 个顶级第三方工具

AWS CloudWatch 自带相当扎实的监控能力，但一些第三方工具能通过高级分析、更直观的看板或额外集成来增强体验。以下是 5 个可以扩展 CloudWatch 能力的工具，重点看它们的独特之处。

### Middleware

[Middleware](https://middleware.io/) 是一个全栈云[可观测性](https://middleware.io/blog/observability/)平台，与 AWS CloudWatch 集成，提供预置看板。它让指标对团队更易获取、更可行动，从而简化云管理。Middleware 以配置简单、与 CloudWatch 集成顺畅著称，能帮你更深入地了解 AWS 基础设施的性能。

**关键特性：**

- 面向 AWS 环境设计的开箱即用看板，无需大量配置就能可视化数据。
- 与 CloudWatch 的集成快速简单，可得到 AWS 环境的完整概览。

### Datadog

[Datadog](https://middleware.io/blog/datadog-pricing/) 是一个多用途监控工具，通过扩展 CloudWatch 的监控能力，提升对 AWS 基础设施的可见性。它允许你把 CloudWatch 指标与其他服务的日志、链路、事件组合起来，形成 AWS 生态的完整视图。

**关键特性：**

- 与 CloudWatch 无缝集成，并可按需自定义告警。
- 由 AI 驱动的异常检测，识别数据中的异常模式，提前发现潜在问题。

Datadog 擅长跨服务关联数据，所以它不只是 CloudWatch 原生特性之上的一层 UI 增强。

### New Relic

[New Relic](https://middleware.io/comparison/newrelic-alternative/) 提供一个可观测性平台，把 AWS CloudWatch 指标与应用性能数据汇总在一起，更清晰地呈现服务之间如何交互。它在监控复杂的分布式环境时尤其实用。

**关键特性：**

- 全栈监控，把 CloudWatch 指标与详细的应用洞察结合起来。
- 分布式追踪，用于定位应用与服务中性能较慢的部分。

New Relic 给出的是综合视图，帮你理解 AWS 资源与应用如何协同，让排障与优化更容易。

### Prometheus 搭配 Grafana

[Prometheus](https://middleware.io/blog/what-is-prometheus/) 搭配 [Grafana](https://middleware.io/blog/grafana-alternatives/)，是监控 AWS CloudWatch 指标的一套强大开源方案。它在变化频繁的云环境（如 Kubernetes 集群）中格外有效，并且允许你完全自定义数据的可视化与告警方式。

**关键特性：**

- 用 Grafana 做完全可定制的看板，针对你的 AWS 指标量身设计可视化。
- 能适应 EKS 这类动态云环境——工作负载与资源需求经常变化。

这套组合适合偏好开源工具、并且希望对监控配置拥有完整控制权的团队。

### Zabbix

Zabbix 是另一个开源监控工具，与 AWS CloudWatch 集成良好，提供高级告警与自定义看板。它能自动发现 AWS 服务与资源，让你无需手工配置就能监控环境。

**关键特性：**

- 可定制看板与详细报表，用于分析 CloudWatch 指标。
- 自动发现 AWS 实例与服务，省下配置时间。

相比 CloudWatch 内置告警，Zabbix 提供更高级的告警能力，适合想要更贴合自身需求的监控方案的组织。

这些[第三方工具](https://middleware.io/blog/observability/tools/)为你的 AWS CloudWatch 配置带来显著价值：更细致的洞察、预测性分析、更强的可视化。无论你想要一个易用的方案，还是偏好 Prometheus + Grafana 这样的开源组合，这些工具都能帮你更深入地理解 AWS 环境。

## 使用 AWS CloudWatch 指标的最佳实践

要真正发挥 CloudWatch 的作用、确保监控有效，可以考虑下面这些进阶做法。

### 用合适的阈值与异常检测来设置告警

- **使用动态告警**：与其设置静态阈值（如 CPU > 80%），不如用**异常检测**创建能适应工作负载正常模式的告警。这有助于减少误报，更准确地捕捉异常行为。
- **创建多条件告警**：设置复合告警（composite alarm），只在多个条件同时满足时触发，例如 CPU 使用率高**且**可用内存低。这能避免不必要的告警，确保你只被告知真正重要的问题。

### 监控业务关键数据的自定义指标

- **采集自定义指标**：利用 CloudWatch 采集与你具体应用或业务逻辑相关的自定义指标，例如交易延迟、用户登录次数、支付失败数。这确保你监控的不只是基础系统指标。
- **搭建自定义看板**：创建把 AWS 服务指标与自定义指标混在一起的看板，给出应用健康状况的完整画面。

### 对关键资源开启详细监控

- **超越基础监控**：对生产环境的 EC2 实例、RDS 数据库这类关键资源开启详细监控（1 分钟间隔）。这提供更细的可见性，帮你快速识别短时性能问题。
- **使用高分辨率指标**：对高度动态或高流量的资源，使用高分辨率指标（1 秒粒度），以便捕捉性能上哪怕极小的波动。

### 落实日志监控与分析

- **善用 CloudWatch Logs Insights**：定期用 CloudWatch Logs Insights 对日志数据跑类 SQL 查询。这有助于发现模式、排查问题，并在不把日志搬到其他服务的前提下获得洞察。
- **集中化日志管理**：把多个来源的日志（EC2 实例、Lambda 函数、本地服务器）收集到同一个 CloudWatch Logs 日志组。这提供统一视图，让整个应用栈的监控与调试更容易。

### 把 CloudWatch 与自动化工具结合起来

- **使用 AWS Systems Manager automation documents**：在 Systems Manager 中创建自动化文档，让 CloudWatch 能响应告警去触发它们，例如重启服务、清理缓存或自动扩容。
- **用 AWS Lambda 自动化响应**：设置 Lambda 函数来响应 CloudWatch 告警，处理归档日志（存储将满时）、清理磁盘空间或执行自动化恢复这类例行任务。
- **集成 OpenTelemetry 以监控非 AWS 环境**：用 OpenTelemetry 从非 AWS 的应用与基础设施采集指标、日志与链路，再把这些数据发送到 CloudWatch。这种集成帮你获得整个环境的统一视图，让 CloudWatch 作为集中监控方案更加有效。

### 对 CloudWatch 访问使用资源级权限

- **实施细粒度访问控制**：配置 IAM 策略，只授予每个团队或服务所需的具体资源与指标的 CloudWatch 访问权限。这有助于维持安全，防止对敏感指标的未授权访问。
- **按角色切分看板**：为不同团队（如 DevOps、安全、开发）创建各自角色的看板，让他们只看到与职责相关的指标。

### 启用 CloudWatch Contributor Insights

- **识别使用模式**：启用 CloudWatch Contributor Insights，分析环境中性能瓶颈、高流量或错误的 Top 贡献者。这个工具帮你定位是哪些资源或客户端驱动了最多的活动，从而把排障精力聚焦到正确的地方。

### 定期审查并清理 CloudWatch 告警与看板

- **避免告警疲劳**：定期审查与调整告警，确保它们仍然相关，并减少不必要的通知。删除那些对应资源已不再使用的告警。
- **归档与轮转日志**：实施日志保留策略，自动归档或删除旧日志，以控制成本，并让 CloudWatch Logs 保持可管理。

把这些最佳实践落实下去，你就能更深入地理解 AWS 环境、把例行响应自动化，并对基础设施健康保持更紧的掌控。这种方式让你的监控策略既有效，又贴合应用与业务的需求。

## 结论

AWS CloudWatch 指标是管理与优化 AWS 与非 AWS 资源的关键工具。它们提供基础设施性能的实时可见性，让你能在问题出现之前采取行动。

展望未来，把 CloudWatch 与 SageMaker 这类机器学习服务集成，有助于预测异常并自动优化资源使用；利用 AWS Lambda 对 CloudWatch 告警做自动响应，则能进一步简化运维。

---

## 总结

- **先确定粒度，再谈指标**：默认 5 分钟粒度会漏掉短毛刺；对生产关键资源开 Detailed Monitoring（1 分钟），必要时用 1 秒的高分辨率自定义指标。
- **指标按资源类型分组看**：EC2 看 CPU 与磁盘 ops，RDS 看连接数与可用内存，Lambda 看调用与错误，EKS 看 Pod 级利用率与请求延迟——每类指标对应一种具体的故障模式。
- **告警设计要防噪声**：静态阈值 → anomaly detection，单条件 → composite alarm。告警疲劳是监控体系最常见的死因，比指标缺失更致命。
- **告警必须接行动**：SNS 只解决「知道」，Auto Scaling、Lambda、Systems Manager automation 才解决「处理」。否则告警只是一堆需要人肉处理的工单。
- **CloudWatch 不是 AWS 专属**：通过 OpenTelemetry 把外部与本地环境的数据接进来，才能真正做到「一个中枢看全部」，而不是在多个控制台之间来回切。
- 一句话：用对粒度、看清四类核心指标、把告警接到自动化上，CloudWatch 才能从「仪表盘」变成「控制系统」。
