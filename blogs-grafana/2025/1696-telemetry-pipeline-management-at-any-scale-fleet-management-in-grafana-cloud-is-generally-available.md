# 任意规模的遥测流水线管理：Grafana Cloud 中的 Fleet Management 正式可用

> 原文标题：Telemetry pipeline management at any scale: Fleet Management in Grafana Cloud is generally available
> 原文链接：https://grafana.com/blog/telemetry-pipeline-management-at-any-scale-fleet-management-in-grafana-cloud-is-generally-available/
> 发布日期：2025-03-13

---


## 核心要点

- 基于你们的反馈与大量真实场景测试，我们增加了用 Terraform 自动化部署、用 100 个预制可观测性流水线加速配置，以及更好地支持 Kubernetes 环境的能力
- 金丝雀部署。 先把新流水线部署到一小部分 collector（例如生产实例的 5%），观察行为，再通过修改匹配属性逐步扩大
- 第 2 步： 如果稳定，把匹配表达式改为 env=~dev|staging，把发布扩展到预发环境
- 第 3 步： 在有限的生产区域（prod-eu）引入该流水线，确保受控过渡
- Grafana 的 Terraform provider（3.19.0+ 版本）支持 Fleet Management，让你精简 collector 配置并确保跨环境配置一致性

## 导读

我们去年在 Grafana Cloud 中发布了 [Fleet Management](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/introduction/?pg=blog&plcmt=body-txt)，用来解决在跨部门、跨环境管理几十、几百甚至上千个遥测 collector 时伴随而来的痛点。今天我们很高兴宣布，Fleet Management 已正式可用，面向所有需要大规模管理遥测 collector 部署的 Grafana Cloud 用户。（全文分 3 个小节展开。）

---

在一个集中式界面里，你可以监控所有 collector 的健康状况、基于属性（例如环境或角色）分配配置流水线，并远程更新整个 fleet 的配置。实践上看，这意味着不必再逐台登录机器、也不必为每个环境维护庞大的配置文件——Fleet Management 把所有东西都收拢到一处。

**集中化管理 collector** 收益巨大。你得到一个统一的控制中心，可以安全、一致地推出改动，并获得对每个 collector 状态、指标与日志的完整可见性，让发现与解决问题快得多。同样重要的是，Fleet Management 让你按需开关遥测流水线，从而**优化数据采集与成本**。例如，你可以关掉一条高吞吐的 debug 日志流水线，只在排查问题时才启用它，用完后按需再关闭——全都通过 Fleet Management 完成。

在经历了一次成功的[公开预览](https://grafana.com/blog/2024/11/20/easily-control-observability-collectors-at-scale-with-fleet-management-in-grafana-cloud/?pg=telemetry-pipeline-management-at-any-scale-fleet-management-in-grafana-cloud-is-generally-available&plcmt=in-text)之后——超过 4,000 个 Grafana Cloud stack 在 23,000 多个 collector 上试用过——Tarbell Management Group 等组织已经看到了收益。

"把一切都在 Fleet Management 里管理，让配置 collector 变得毫不费力，"Tarbell Management Group 的 IT 系统工程师 Brian Gates 说。"无论是一台 POS 系统、一台用户 PC 还是一个 Kubernetes 服务，正确的配置都会自动应用到我们的基础设施上。"

Fleet Management 的正式版本带来了若干关键增强，进一步精简大规模可观测性。我们来看看这些更新如何让 Fleet Management 成为更好的可观测性流水线方案，以及组织如今在用它做哪些有创意的实践。

## 正式可用版的关键增强

Fleet Management 应对大规模可观测性的复杂性，即使你部署更多服务与 collector，也提供工具让监控保持有效且高效。它的 GA 版本包含了在去年[预览版](https://grafana.com/blog/2024/11/20/easily-control-observability-collectors-at-scale-with-fleet-management-in-grafana-cloud/?pg=telemetry-pipeline-management-at-any-scale-fleet-management-in-grafana-cloud-is-generally-available&plcmt=in-text)基础上的改进与新特性。基于你们的反馈与大量真实场景测试，我们增加了用 [Terraform](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/set-up/infrastructure-as-code/terraform/?pg=blog&plcmt=body-txt) 自动化部署、用 100 个[预制可观测性流水线](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/set-up/configuration-pipelines/integrations/?pg=blog&plcmt=body-txt)加速配置，以及更好地支持 [Kubernetes](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/set-up/onboard-collectors/kubernetes/?pg=blog&plcmt=body-txt) 环境的能力。以下是新内容的要点。

> 💡 **译注**：Fleet Management 的关键抽象是"配置流水线（configuration pipeline）+ 属性匹配"。collector 不再靠"我本地这份配置文件"决定行为，而是向云端注册、上报自身属性（如 `env=prod`、`team=db`），由云端按匹配规则下发对应流水线。这让"配置漂移"从根上消失——所有 collector 的配置只存在于一个地方。

### 面向 Fleet Management 资源的 Terraform provider

你现在可以把 Fleet Management 资源作为代码来管理。[Grafana 的 Terraform provider](https://grafana.com/docs/grafana-cloud/developer-resources/infrastructure-as-code/terraform/?pg=blog&plcmt=body-txt)（3.19.0+ 版本）支持 Fleet Management，让你精简 collector 配置并确保跨环境配置一致性。

用这些 Terraform 资源，你可以：

- **以代码定义并对 collector 与流水线配置做版本控制**，确保可重复性、减少配置漂移。
- **保持 collector 清单同步**，通过预注册 collector 并以编程方式更新属性。
- **消除手工、易出错的配置管理**，通过自动化流水线 provisioning 与远程配置。

> **注：** Terraform provider 管理的是 collector 配置与清单，而部署 Grafana Alloy 实例本身则另行处理。对 Kubernetes 环境，团队可以用通用的 [Helm Provider](https://github.com/hashicorp/terraform-provider-helm) 来部署 [Grafana Kubernetes Monitoring Helm chart](https://github.com/grafana/k8s-monitoring-helm/tree/main/charts/k8s-monitoring)，[详见此处](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/configuration/config-other-methods/helm-terraform-config/?pg=blog&plcmt=body-txt)，从而高效部署并管理 Alloy collector。

### 100 个预制可观测性流水线模板

你现在可以把 100 多个精选监控模板直接纳入你的 fleet 配置工作流。这些可定制的流水线针对"只采集必要遥测"做了优化，覆盖 Redis、Kafka PostgreSQL、Node.js、Jenkins、MongoDB、Docker 等流行技术。

一键选择某项技术，Fleet Management 就会自动填充一条流水线，包含目标发现、过滤后的指标，甚至包括面向你的遥测后端的导出配置与凭据。这应能极大缩短配置时间，因为对常见数据源无需再学习并重复造轮子——重活已经替你干了。

这意味着你可以在几分钟内为一项新服务启用端到端监控，并确信自己用的是 Grafana 对该用例推荐的最佳实践。这套可观测性流水线目录结合 Fleet Management 的远程配置，让你两全其美：既有预配置的监控内容，又有按需调整或扩展的灵活性，全部在中央 UI 中完成。

### 增强的 Kubernetes 支持

在 Kubernetes 上用 Fleet Management 设置并运行 collector 现在更简单、更健壮。凭借开箱即用的 Kubernetes 监控，你可以立刻观测并排查 collector 的健康与状态，无需额外配置。

用 [Kubernetes Monitoring Helm chart](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/set-up/onboard-collectors/kubernetes/?pg=blog&plcmt=body-txt#grafana-kubernetes-monitoring-helm-chart) 部署 collector 时，`collector.id` 会基于环境自动设置。在常见用例中，pod 重启后不再有大量非活跃 collector 在 UI 中堆积。

![](https://grafana.com/media/blog/2025/03/fleet-management-ga/fleet-management-ga-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

这通过阻止已失效或离线的 collector 滞留在 UI 中，让你的 fleet 清单保持整洁。这些增强合起来确保基于 Kubernetes 的部署更易管理：你能即时看到 collector 健康状态，也不必再手工清理临时实例。

> **注：** singleton 部署的 `collector.id` 包含一个每次重启都会变化的唯一 pod 名，因此在 Fleet Management 中会产生一个新的 collector 实例。旧 collector 会变为非活跃并留在清单中，直到你删除它们。用于清理非活跃 collector 的额外设置将在 GA 之后很快推出。

## 团队如何用 Fleet Management 变得更聪明

已有组织在用创新方式使用 Fleet Management 来优化可观测性、减少运维开销并改进数据采集策略。接下来我们看一些团队使用 Fleet Management 最有影响、最有创意的做法。

### 用按需数据采集优化成本

像 debug 日志、Trace 与持续 profiling 这类高冗长度遥测，如果持续采集会推高成本。于是，团队开始创建"按需配置流水线"：默认禁用，只在需要时激活。

一个运行大规模服务的团队希望只在诊断资源过度消耗时采集 profiling 数据。他们实现了一条禁用状态的 profiling 流水线：

1. 创建持续 profiling 流水线但设为禁用（`enabled=false`）。
2. 出现问题时，通过 API 启用该 profiling 流水线，动态应用到受影响的服务。
3. 排查结束后，停用该 profiling 流水线，减少不必要的数据采集成本。

类似地，处理高基数日志与 Trace 的团队也在用 Fleet Management，只在事故期间动态启用详细遥测流水线，确保在需要时采集到丰富的取证数据，同时仍把成本控制住。

### 用 API 触发数据采集来自动化事故响应

有些团队用 Fleet Management 的 API 把对事故的可观测性响应完全自动化：

- 预定义的"事故响应"流水线存放在 Fleet Management 中但保持停用。
- 事故发生时，一次 API 调用激活所需的遥测流水线，在受影响的服务上启用高精度日志、Trace 或 profile。
- 事故解决后，最后一次 API 调用禁用这些流水线，恢复正常数据采集设置。

这种事件驱动的方式确保团队只在需要时采集关键遥测，减少噪声、降低成本并提升事故响应工作流的效率。

### 多环境、多团队的一致性

一个拥有众多团队与环境的大型组织用 Fleet Management 在可观测性上保持一致性，同时照顾每个团队的需求。他们为各种用例定义全局流水线模板（使用预制流水线与自定义配置）——基础设施指标、应用日志、安全审计等等——然后用基于属性的分配来有选择地应用这些流水线。

例如，任何带有 `env: dev` 的 collector 可能得到一条轻量指标流水线且不开 Trace（以节约资源），而 `env: prod` 的 collector 则获得完整监控套件，包括指标、日志、Trace 与 profile 采集。同样地，不同团队的 collector 按团队或服务打上 tag，Fleet Management 自动应用相关流水线（数据库团队得到 MySQL 集成流水线，运维团队得到 node exporter 指标，等等）。

这种有创意的配置意味着：每个带着正确 tag 加入 Fleet Management 的新 collector 都会立刻为自己配置上符合其角色的正确流水线。平台团队只需更新一次流水线模板（比如调整某个指标阈值或新增一条日志过滤器），改动就会立刻传播到所有匹配的 collector。

通过这样使用 Fleet Management，该组织实现了企业级的可观测性标准，而无需强迫每个团队手工维护配置。这省下大量时间，也大幅提升可靠性，因为所有 collector 始终保持与集中定义的最佳实践同步。

### 以"可观测性即代码"实现全 fleet 一致性

很多团队已用 Terraform 把 Fleet Management 完全接入他们的 CI/CD 流水线。每当有新服务或新环境部署，他们的 Terraform 脚本就会自动预注册一个新 collector、应用标准属性，并分配正确的配置流水线。如果开发者起了一个新微服务，它会基于自身角色、环境与团队归属，自动继承所需的监控流水线。

- 受版本控制的配置流水线确保每个 collector 从第一天起就得到正确的遥测配置。
- 流水线更新经 Git 审阅并部署，降低风险并确保所有环境一致。
- 全 fleet 的批量配置更新可以即时应用，确保可观测性最佳实践在各服务间保持完好。

这种基础设施即代码的方法消除了手工配置漂移，让可观测性 provisioning 完全自动化、可审计、可重复。

### 用可复用配置流水线精简工作流

为了不同环境或团队手工创建同一条流水线的多个版本是低效的。相反，团队在复用标准流水线的同时，用环境变量与 collector 属性动态调整其配置。

例如，与其为不同目标创建多条 Prometheus scrape 流水线，你可以用单条流水线加上动态分配的 scrape 端点：

```
prometheus.scrape "example" {
  targets = [
    {"__address__" = sys.env("<TARGET_LOCATION>")}
  ]
  forward_to = [prometheus.remote_write.prod]
}
```

同样地，遥测 label（例如团队归属或环境）会基于 collector 属性自动应用，无需为每个团队单独建流水线：

```
discovery.relabel "example" {
  targets = prometheus.exporter.self.example.targets

  rule {
    target_label  = "owner"
    replacement   = sys.env("<TEAM_OWNER>")
  }

  rule {
    target_label  = "env"
    replacement   = sys.env("")
  }
}
```

这种做法减少配置重复，确保流水线在大型 fleet 中保持模块化、可适配、易维护。

### 用分阶段发布与受控部署降低风险

团队不是一次性把配置改动推到整个 fleet，而是用分阶段发布，在全面投产前安全引入并验证新流水线。

- **第 1 步：** 用匹配属性（例如 `env=~dev`）把新流水线部署到开发环境的 collector。
- **第 2 步：** 如果稳定，把匹配表达式改为 `env=~dev|staging`，把发布扩展到预发环境。
- **第 3 步：** 在有限的生产区域（`prod-eu`）引入该流水线，确保受控过渡。
- **第 4 步：** 验证通过后，在所有生产环境（`prod-us`）启用该流水线。

在流程的任何时刻，团队都可以通过 Fleet Management UI 或 API 立刻禁用流水线，确保出问题时能快速回滚。

这一策略显著降低部署风险，确保可观测性流水线在全面投产前得到逐步验证。

下图示意分阶段发布：

```
 第1步            第2步                第3步              第4步
 env=~dev ──▶ env=~dev|staging ──▶ + prod-eu ────────▶ 全 prod
   │                 │                  │                 │
   ▼                 ▼                  ▼                 ▼
 ┌──────┐        ┌──────────┐      ┌────────────┐   ┌────────────┐
 │ 开发 │        │ 开发+预发│      │ +欧洲生产  │   │ 全部生产   │
 └──────┘        └──────────┘      └────────────┘   └────────────┘
   每一步都可随时通过 UI/API 一键禁用该流水线（快速回滚）
```

### 可观测性配置的 A/B、金丝雀与蓝绿部署

Fleet Management 用户也在对配置采用受控的部署模式来测试与渐进发布：

- **A/B 测试。** 给不同 collector 集合分配 `test=GROUP-A` 与 `test=GROUP-B` 之类的属性，对两组应用不同流水线，在定稿配置前比较遥测结果。
- **金丝雀部署。** 先把新流水线部署到一小部分 collector（例如生产实例的 5%），观察行为，再通过修改匹配属性逐步扩大。
- **蓝绿部署。** 把环境标记为 `deploy=BLUE` 与 `deploy=GREEN`，在两者之间切换配置，以最小化更新期间的扰动。

通过基于属性的流水线匹配，这些策略降低风险，让团队能够渐进、安全且完全可控地推出新配置。

查看我们的文档，了解更多用 Fleet Management [优化可观测性配置的技巧](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/streamline-workflows/?pg=blog&plcmt=body-txt)。

## 今天就上手 Fleet Management

显然，Fleet Management 打开了控制力与灵活性的新层次。团队得以试验并定制自己的遥测采集方式——无论是把一切以代码自动化、按需调节数据量，还是统一跨异构系统的监控。

如果你的组织正面临可观测性规模化的挑战，现在正是探索 Fleet Management 的好时机。有了 Terraform provider、预制流水线与面向 Kubernetes 的更新，Grafana Cloud 的 Fleet Management 让保持可观测性栈一致、可管理且成本高效变得前所未有的容易，无论你规模增长到多大。

试一试，看看它如何简化你的 collector fleet 管理，让你能专注于从数据中获得洞察，而不是跟采集数据的工具较劲。Fleet Management 对所有 Grafana Cloud 管理员可用，位置在 UI 的 **Connections** > **Collector** 部分。

- **已经在用 Fleet Management？** 你的 GA 升级是自动的——今天就开始使用 Terraform Provider、预制流水线与 Kubernetes 支持。
- **刚接触 Fleet Management？** 只需几步即可上手：

  - 从[安装新的 Grafana Alloy](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/get-started/?pg=blog&plcmt=body-txt)开始
  - [把已有 collector 接入](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/set-up/onboard-collectors/?pg=blog&plcmt=body-txt)以便远程配置
- **刚接触 Grafana Cloud？**

  - 今天就注册一个[永久免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。
  - 按上面为新用户列出的步骤操作。

完整的实施细节与最佳实践，见我们的 [Fleet Management](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/?pg=blog&plcmt=body-txt) 文档。

---

## 总结

**关键结论**

- 基于你们的反馈与大量真实场景测试，我们增加了用 Terraform 自动化部署、用 100 个预制可观测性流水线加速配置，以及更好地支持 Kubernetes 环境的能力
- 金丝雀部署。 先把新流水线部署到一小部分 collector（例如生产实例的 5%），观察行为，再通过修改匹配属性逐步扩大
- 第 2 步： 如果稳定，把匹配表达式改为 env=~dev|staging，把发布扩展到预发环境

**行文脉络**

- 正式可用版的关键增强
- 团队如何用 Fleet Management 变得更聪明
- 今天就上手 Fleet Management

*（本段由正文结构与核心要点自动整理。）*
