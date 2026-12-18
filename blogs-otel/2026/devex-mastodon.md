# Mastodon 如何在生产环境运行 OpenTelemetry Collector

> 原文标题：How Mastodon Runs OpenTelemetry Collectors in Production
> 原文链接：https://opentelemetry.io/blog/2026/devex-mastodon/
> 发布日期：文中未注明

---

## 核心要点

- Mastodon 是一个去中心化开源社交平台，由约 20 人的非营利组织运营，可观测性基础设施由单人管理
- 两年运行期间未遇到单次 Collector 故障，资源消耗可忽略不计
- errors-policy：status_code = ERROR → 100% 保留
- randomized-policy：probabilistic 0.1% → 正常请求采样
- 结果：mastodon.social 每分钟 1000 万请求，采样后仅保留几十条 trace，成本可控且不丢失关键故障数据
- 唯一要求：发出的遥测严格遵守 OpenTelemetry 语义约定，确保跨后端兼容

## 导读

2025 年初，OpenTelemetry Developer Experience SIG [发布了首次社区调研的结果](https://opentelemetry.io/blog/2025/devex-survey/)。其中一个最鲜明的主题很清楚：团队希望看到更多关于 OpenTelemetry SDK 和 OpenTelemetry Collector 在生产环境中实际使用的真实案例。（全文分 7 个小节展开。）

---

为弥补这一缺口，SIG 开始直接向各行业的最终用户、不同架构和公司规模收集案例。本文开启一个专注于各组织真实故事的新系列，从一个规模虽小但挑战独特的案例开始。

首个故事的主角是 Mastodon——一个以极小团队在全球规模运行的非营利组织。

## Mastodon 一览

[Mastodon](https://joinmastodon.org) 是一个免费、开源、去中心化的社交媒体平台，由一个非营利组织运营。

去中心化在这里不是营销术语，而是核心架构原则。任何人都可以[运行自己的 Mastodon 服务器](https://docs.joinmastodon.org/user/run-your-own/)，这些独立运营的服务器通过开放协议互操作，构成所谓的 _Fediverse_——一个由独立社交平台组成的联邦网络，彼此通过 ActivityPub 等标准化协议通信。就像电子邮件一样，用户可以跨实例交流，无论实例由谁运营。

这一哲学不仅塑造了 Mastodon 的功能决策，也塑造了它的可观测性策略。

### 组织结构

整个 Mastodon 组织约有 20 人，而可观测性基础设施（包括 OpenTelemetry Collector）由一名工程师管理。

尽管团队规模小，Mastodon 运营着两个大型生产 Mastodon 实例：

- [mastodon.social](https://mastodon.social)

  运行在 Kubernetes 上，自动伸缩范围为 9 到 15 个节点（每个节点 16 核、64 GB 内存）。Web 前端在 5 到 20 个 Pod 之间伸缩，各类 Sidekiq worker 池在 10 到 40 个 Pod 之间伸缩。mastodon.social 平均任意时刻运行 70–80 个 Pod。该平台每天处理多达 **300,000 活跃用户**，每分钟约 1000 万请求。

- [mastodon.online](https://mastodon.online)

  运行在 Kubernetes 上，自动伸缩范围为 3 到 6 个节点（每个节点 8 核、32 GB 内存）。Web 前端在 3 到 10 个 Pod 之间伸缩，Sidekiq 池在 5 到 15 个 Pod 之间伸缩，平均总共 20–30 个 Pod。该实例规模较小但仍然相当可观。

在如此有限的运维带宽下，简洁性和可靠性是不容妥协的。

### OpenTelemetry 的采用：设计上的选择自由

由于 Mastodon 是开源的且设计为可由他人运行，团队希望一套能保留运维者自由的遥测方案。

OpenTelemetry 成为默认选择，因为它允许每个 Mastodon 服务器运维者自行决定如何——或是否——采集遥测数据。

通过简单的[环境变量配置](https://docs.joinmastodon.org/admin/config/#otel)，运维者可以选择：

- 直接把遥测数据发送到可观测性后端（仅使用 Ruby SDK 配置）
- 通过 OpenTelemetry Collector 路由遥测数据
- 完全禁用遥测

Mastodon 核心组织并不追踪外部实例如何处理可观测性。重要的是发出的遥测数据严格遵守 **[OpenTelemetry 语义约定](https://opentelemetry.io/docs/specs/semconv/)**，使其在任何地方都能使用。

> 💡 **译注**：SemConv（语义约定）是 OpenTelemetry 对属性命名与取值的标准化规范。Mastodon 坚持 SemConv，意味着其发出的数据可以被任何遵循标准的服务消费，从而避免厂商特定的数据模型，保持与更广泛 OTel 生态的兼容性。

这种方式避免了厂商特定的数据模型，确保与更广泛的 OpenTelemetry 生态兼容——而无需 Mastodon 自行维护约定。

## Collector 架构：每个命名空间一个，不多不少

Mastodon 的 Collector 架构刻意保持最小化。

每个 Kubernetes 命名空间部署一个 OpenTelemetry Collector，处理所有遥测信号：traces、metrics 和 logs。没有分开的 gateway 与 agent 层、没有复杂的路由层、也没有自定义部署工具。

![Mastodon Nodes 架构图](https://opentelemetry.io/blog/2026/devex-mastodon/mastodon-nodes.png)

考虑到其规模与流量，这种架构已绰绰有余。

访谈中，Mastodon 软件工程师 [Tim Campbell](https://github.com/timetinytim) 分享道，在他们运行 Collector 的约 2 年时间里，_从未遇到过任何问题_。

> “令我惊讶的是，非常令人愉快地惊讶，我居然没遇到过一个问题。因为我们使用了 Kubernetes operator 来管理它，就算真的出问题，它也会自动重启。至少就 Datadog 中实际的 traces 和 logs 而言，我没看到任何缺口。在内存和进程方面，它一直非常安稳地运行在我们设定的限制内。”

## 部署与生命周期管理

为将运维开销降到最低，Mastodon 依赖：

- 面向 Kubernetes 的 [OpenTelemetry Operator](https://opentelemetry.io/docs/platforms/kubernetes/operator/)
- Argo CD，用于基于 Git 的部署与晋升

每个 Collector 定义为一个 `OpenTelemetryCollector` 自定义资源。然后，Kubernetes 自动处理调谐、重启和生命周期管理。

> “基本上我们只需要为每个需要创建的 `OpenTelemetryCollector` 对象写一个 yaml 文件，Argo 就会自动部署/更新我们需要的内容。”

这种模式提供：

- 声明式配置
- 故障自动恢复
- 通过 Git 历史的清晰可审计性

值得注意的是，Mastodon 没有对 Collector Pod 设置严格的 CPU 或内存限制。实际上，资源消耗相对于平台其他部分来说可以忽略不计。

## 通过采样进行流量管理

Mastodon 不依赖资源限制，而是主要通过尾部采样（tail-based sampling）来控制可观测性开销。

> 💡 **译注**：Tail Sampling（尾部采样）是一种在 trace 完整收集到 Collector 后再根据策略决定是否保留的采样方式。与之相对的 Head Sampling（头部采样）在 SDK 端、trace 起点处就决定是否丢弃，无法根据 trace 后续状态（如是否出错、延迟高低）做决策。Mastodon 选择尾部采样保留所有错误 trace，同时大幅降低成功 trace 的量。

- 在 mastodon.social 上，成功 trace 以约 0.1% 的比例采样，尽管流量极高，最终每分钟仅几十条 trace。
- 在 mastodon.online 上，采样略宽松，但遵循相同原则。
- 所有错误 trace 一律采集，确保对故障的完整可见性。

这种方式让数据量可预测，同时保留高价值诊断数据。

## 配置：有主见，但极简

Mastodon 使用 OpenTelemetry Collector Contrib 发行版，主要出于便利——它包含了所需的一切，无需自定义构建。

配置聚焦于：

- 全部信号的 OTLP 接入
- Kubernetes 元数据富化
- 资源检测
- 尾部采样
- 面向后端兼容性的转换

下面给出完整的生产配置供参考（也可在 [otelbin][otelbin-mastodon] 上查看）：

```yaml
apiVersion: opentelemetry.io/v1beta1
kind: OpenTelemetryCollector
metadata:
  name: mastodon-social
  namespace: mastodon-social
spec:
  nodeSelector:
    joinmastodon.org/property: mastodon.social
  env:
    - name: DD_API_KEY
      valueFrom:
        secretKeyRef:
          name: datadog-secret
          key: api-key
    - name: DD_SITE
      valueFrom:
        secretKeyRef:
          name: datadog-secret
          key: site
  config:
    receivers:
      otlp:
        protocols:
          grpc:
            endpoint: 0.0.0.0:4317
          http:
            endpoint: 0.0.0.0:4318
            cors:
              allowed_origins:
                - 'http://*'
                - 'https://*'

    processors:
      batch: {}
      resource:
        attributes:
          - key: deployment.environment.name
            value: 'production'
            action: upsert
          - key: property
            value: 'mastodon.social'
            action: upsert
          - key: git.commit.sha
            from_attribute: vcs.repository.ref.revision
            action: insert
          - key: git.repository_url
            from_attribute: vcs.repository.url.full
            action: insert
      k8sattributes:
        auth_type: 'serviceAccount'
        passthrough: false
        extract:
          metadata:
            - k8s.namespace.name
            - k8s.pod.name
            - k8s.pod.start_time
            - k8s.pod.uid
            - k8s.deployment.name
            - k8s.node.name
          labels:
            - tag_name: app.label.component
              key: app.kubernetes.io/component
              from: pod
        pod_association:
          - sources:
              - from: resource_attribute
                name: k8s.pod.ip
          - sources:
              - from: resource_attribute
                name: k8s.pod.uid
          - sources:
              - from: connection
      resourcedetection:
        detectors: [system]
        system:
          resource_attributes:
            os.description:
              enabled: true
            host.arch:
              enabled: true
            host.cpu.vendor.id:
              enabled: true
            host.cpu.family:
              enabled: true
            host.cpu.model.id:
              enabled: true
            host.cpu.model.name:
              enabled: true
            host.cpu.stepping:
              enabled: true
            host.cpu.cache.l2.size:
              enabled: true
      transform:
        error_mode: ignore

        # Proper code function naming
        trace_statements:
          - context: span
            conditions:
              - attributes["code.namespace"] != nil
            statements:
              - set(attributes["resource.name"],
                Concat([attributes["code.namespace"],
                attributes["code.function"]], "#"))

          # Proper kubernetes hostname
          - context: resource
            conditions:
              - attributes["k8s.node.name"] != nil
            statements:
              - set (attributes["k8s.node.name"],
                Concat([attributes["k8s.node.name"], "k8s-1"], "-"))
        metric_statements:
          - context: resource
            conditions:
              - attributes["k8s.node.name"] != nil
            statements:
              - set (attributes["k8s.node.name"],
                Concat([attributes["k8s.node.name"], "k8s-1"], "-"))
        log_statements:
          - context: resource
            conditions:
              - attributes["k8s.node.name"] != nil
            statements:
              - set (attributes["k8s.node.name"],
                Concat([attributes["k8s.node.name"], "k8s-1"], "-"))
      attributes/sidekiq:
        include:
          match_type: strict
          attributes:
            - key: messaging.sidekiq.job_class
        actions:
          - key: resource.name
            from_attribute: messaging.sidekiq.job_class
            action: upsert
      tail_sampling:
        policies:
          [
            {
              name: errors-policy,
              type: status_code,
              status_code: { status_codes: [ERROR] },
            },
            {
              name: randomized-policy,
              type: probabilistic,
              probabilistic: { sampling_percentage: 0.1 },
            },
          ]

    connectors:
      datadog/connector:
        traces:
          compute_stats_by_span_kind: true

    exporters:
      datadog:
        api:
          site: ${DD_SITE}
          key: ${DD_API_KEY}
        traces:
          compute_stats_by_span_kind: true
          trace_buffer: 500

    service:
      pipelines:
        traces/all:
          receivers: [otlp]
          processors:
            [
              resource,
              k8sattributes,
              resourcedetection,
              transform,
              attributes/sidekiq,
              batch,
            ]
          exporters: [datadog/connector]
        traces/sample:
          receivers: [datadog/connector]
          processors: [tail_sampling, batch]
          exporters: [datadog]
        metrics:
          receivers: [datadog/connector, otlp]
          processors:
            [resource, k8sattributes, resourcedetection, transform, batch]
          exporters: [datadog]
        logs:
          receivers: [otlp]
          processors:
            [
              resource,
              k8sattributes,
              resourcedetection,
              transform,
              attributes/sidekiq,
              batch,
            ]
          exporters: [datadog]
```

> 💡 **译注**：上面配置中 `traces/all` 与 `traces/sample` 两条管道通过 `datadog/connector`（一种 connector 组件）串联：先在全量管道中富化 trace，再由 connector 转交给采样管道执行尾部采样，最后导出到 Datadog。这体现了 Collector 管道（pipeline）通过 connector 灵活组合的能力。

### 保持更新

Mastodon 通常在每次发布后一到两天内升级 OpenTelemetry Collector。

> “一切都有文档，所有破坏性变更都有详细说明，”Tim 说，并称赞了发布说明的清晰度。

虽然频繁的发布有时会带来破坏性变更，但团队将这视为项目健康、活跃发展的标志——只要你保持更新。

### 经验与痛点

这段旅程中最困难的部分就是上手。理解 Collector 各组件如何组合需要时间，尤其是对一个没有专职可观测性专家的团队来说。最近最大的复杂性来自 transform processor 的高级用法，特别是在为后端特定的命名需求调整 span 属性时。

```yaml
transform:
  error_mode: ignore

  # Proper code function naming
  trace_statements:
    - context: span
      conditions:
        - attributes["code.namespace"] != nil
      statements:
        - set(attributes["resource.name"], Concat([attributes["code.namespace"],
          attributes["code.function"]], "#"))
```

在上面这条 transform processor 规则中，他们配置了一个条件，将 `resource.name`（一个 Datadog 特有属性）设置为 `code.namespace#code.function` 的值。这样设置后，每当 span 到达后端时，就能映射到他们定义的名称。尽管有学习曲线，整体体验超出了预期。

> “你基本上可以做任何想做的事。它超出了我的预期。一切都运行得很好。”

这种可靠性和灵活性正是 Mastodon 持续在生产中使用 OpenTelemetry Collector 的原因。

## 给小团队的建议

基于 Mastodon 的经验，有几点值得注意：

- **保持架构简单**：一个 Collector 能走很远
- **依赖 Kubernetes operator** 来管理生命周期
- **使用采样** 来控制成本
- **坚持语义约定** 以避免长期锁定
- **频繁升级** 以减少破坏性变更带来的痛苦

## 下一步

Mastodon 的故事表明，即使是非常小的团队也能成功在生产环境中运行 OpenTelemetry Collector——并且是全球规模——而无需承担重大运维负担。

这只是该系列的第一篇。

在接下来的文章中，我们将探讨中型和大型组织如何部署和运行 OpenTelemetry Collector、如何跨服务管理插桩，以及它们的挑战与解决方案如何随规模变化。

如果你在生产中运行 OpenTelemetry 并希望分享经验，欢迎加入 CNCF [#otel-devex](https://cloud-native.slack.com/archives/C01S42U83B2) Slack 频道。我们很想听到你的故事——也想了解我们如何一起持续改进 OpenTelemetry 的开发者体验。

[otelbin-mastodon]:
  https://www.otelbin.io/?#config=receivers%3A*N__otlp%3A*N____protocols%3A*N______grpc%3A*N________endpoint%3A_0.0.0.0%3A4317*N______http%3A*N________endpoint%3A_0.0.0.0%3A4318*N________cors%3A*N__________allowed*_origins%3A*N____________-_*%22http%3A%2F%2F***%22*N____________-_*%22https%3A%2F%2F***%22*N*Nprocessors%3A*N__batch%3A_%7B%7D*N__resource%3A*N____attributes%3A*N______-_key%3A_deployment.environment.name*N________value%3A_*%22production*%22*N________action%3A_upsert*N______-_key%3A_property*N________value%3A_*%22mastodon.social*%22*N________action%3A_upsert*N______-_key%3A_git.commit.sha*N________from*_attribute%3A_vcs.repository.ref.revision*N________action%3A_insert*N______-_key%3A_git.repository*_url*N________from*_attribute%3A_vcs.repository.url.full*N________action%3A_insert*N__k8sattributes%3A*N____auth*_type%3A_*%22serviceAccount*%22*N____passthrough%3A_false*N____extract%3A*N______metadata%3A*N________-_k8s.namespace.name*N________-_k8s.pod.name*N________-_k8s.pod.start*_time*N________-_k8s.pod.uid*N________-_k8s.deployment.name*N________-_k8s.node.name*N______labels%3A*N________-_tag*_name%3A_app.label.component*N__________key%3A_app.kubernetes.io%2Fcomponent*N__________from%3A_pod*N____pod*_association%3A*N______-_sources%3A*N__________-_from%3A_resource*_attribute*N____________name%3A_k8s.pod.ip*N______-_sources%3A*N__________-_from%3A_resource*_attribute*N____________name%3A_k8s.pod.uid*N______-_sources%3A*N__________-_from%3A_connection*N__resourcedetection%3A*N____detectors%3A_%5Bsystem%5D*N____system%3A*N______resource*_attributes%3A*N________os.description%3A*N__________enabled%3A_true*N________host.arch%3A*N__________enabled%3A_true*N________host.cpu.vendor.id%3A*N__________enabled%3A_true*N________host.cpu.family%3A*N__________enabled%3A_true*N________host.cpu.model.id%3A*N__________enabled%3A_true*N________host.cpu.model.name%3A*N__________enabled%3A_true*N________host.cpu.stepping%3A*N__________enabled%3A_true*N________host.cpu.cache.l2.size%3A*N__________enabled%3A_true*N__transform%3A*N____error*_mode%3A_ignore*N*N____*H_Proper_code_function_naming*N____trace*_statements%3A*N______-_context%3A_span*N________conditions%3A*N__________-_attributes%5B%22code.namespace%22%5D_%21*E_nil*N________statements%3A*N__________-_set*Cattributes%5B%22resource.name%22%5D%2C*N____________Concat*C%5Battributes%5B%22code.namespace%22%5D%2C*N____________attributes%5B%22code.function%22%5D%5D%2C_%22*H%22*D*D*N*N______*H_Proper_kubernetes_hostname*N______-_context%3A_resource*N________conditions%3A*N__________-_attributes%5B%22k8s.node.name%22%5D_%21*E_nil*N________statements%3A*N__________-_set_*Cattributes%5B%22k8s.node.name%22%5D%2C*N____________Concat*C%5Battributes%5B%22k8s.node.name%22%5D%2C_%22k8s-1%22%5D%2C_%22-%22*D*D*N____metric*_statements%3A*N______-_context%3A_resource*N________conditions%3A*N__________-_attributes%5B%22k8s.node.name%22%5D_%21*E_nil*N________statements%3A*N__________-_set_*Cattributes%5B%22k8s.node.name%22%5D%2C*N____________Concat*C%5Battributes%5B%22k8s.node.name%22%5D%2C_%22k8s-1%22%5D%2C_%22-%22*D*D*N____log*_statements%3A*N______-_context%3A_resource*N________conditions%3A*N__________-_attributes%5B%22k8s.node.name%22%5D_%21*E_nil*N________statements%3A*N__________-_set_*Cattributes%5B%22k8s.node.name%22%5D%2C*N____________Concat*C%5Battributes%5B%22k8s.node.name%22%5D%2C_%22k8s-1%22%5D%2C_%22-%22*D*D*N__attributes%2Fsidekiq%3A*N____include%3A*N______match*_type%3A_strict*N______attributes%3A*N________-_key%3A_messaging.sidekiq.job*_class*N____actions%3A*N______-_key%3A_resource.name*N________from*_attribute%3A_messaging.sidekiq.job*_class*N________action%3A_upsert*N__tail*_sampling%3A*N____policies%3A*N______%5B*N________%7B*N__________name%3A_errors-policy%2C*N__________type%3A_status*_code%2C*N__________status*_code%3A_%7B_status*_codes%3A_%5BERROR%5D_%7D%2C*N________%7D%2C*N________%7B*N__________name%3A_randomized-policy%2C*N__________type%3A_probabilistic%2C*N__________probabilistic%3A_%7B_sampling*_percentage%3A_0.1_%7D%2C*N________%7D%2C*N______%5D*N*Nconnectors%3A*N__datadog%2Fconnector%3A*N____traces%3A*N______compute*_stats*_by*_span*_kind%3A_true*N*Nexporters%3A*N__datadog%3A*N____api%3A*N______site%3A_*S%7BDD*_SITE%7D*N______key%3A_*S%7BDD*_API*_KEY%7D*N____traces%3A*N______compute*_stats*_by*_span*_kind%3A_true*N______trace*_buffer%3A_500*N*Nservice%3A*N__pipelines%3A*N____traces%2Fall%3A*N______receivers%3A_%5Botlp%5D*N______processors%3A*N________%5B*N__________resource%2C*N__________k8sattributes%2C*N__________resourcedetection%2C*N__________transform%2C*N__________attributes%2Fsidekiq%2C*N__________batch%2C*N________%5D*N______exporters%3A_%5Bdatadog%2Fconnector%5D*N____traces%2Fsample%3A*N______receivers%3A_%5Bdatadog%2Fconnector%5D*N______processors%3A_%5Btail*_sampling%2C_batch%5D*N______exporters%3A_%5Bdatadog%5D*N____metrics%3A*N______receivers%3A_%5Bdatadog%2Fconnector%2C_otlp%5D*N______processors%3A*N________%5Bresource%2C_k8sattributes%2C_resourcedetection%2C_transform%2C_batch%5D*N______exporters%3A_%5Bdatadog%5D*N____logs%3A*N______receivers%3A_%5Botlp%5D*N______processors%3A*N________%5B*N__________resource%2C*N__________k8sattributes%2C*N__________resourcedetection%2C*N__________transform%2C*N__________attributes%2Fsidekiq%2C*N__________batch%2C*N________%5D*N______exporters%3A_%5Bdatadog%5D%7E

---

## 总结

**关键结论**

- Mastodon 是一个去中心化开源社交平台，由约 20 人的非营利组织运营，可观测性基础设施由单人管理
- 两年运行期间未遇到单次 Collector 故障，资源消耗可忽略不计
- errors-policy：status_code = ERROR → 100% 保留

**行文脉络**

- Mastodon 一览
- Collector 架构：每个命名空间一个，不多不少
- 部署与生命周期管理
- 通过采样进行流量管理
- 配置：有主见，但极简
- 给小团队的建议
- 下一步

*（本段由正文结构与核心要点自动整理。）*
