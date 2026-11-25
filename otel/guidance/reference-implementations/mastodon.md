# Mastodon：小团队在生产中运行 OpenTelemetry Collector

> 原文: https://opentelemetry.io/docs/guidance/reference-implementations/mastodon/

> 作者: Juliano Costa (Datadog), Tristan Sloughter (社区), Johanna Öjeling (Grafana Labs), Damien Mathieu (Elastic), Tim Campbell (Mastodon) | 2026年3月18日

本参考实现描述了 [Mastodon](https://joinmastodon.org/)——一个由非营利组织运营的免费、开源、去中心化社交媒体平台——如何以极小的团队规模在生产中运行 OpenTelemetry Collector。

---

## 目录

- [Mastodon 概览](#mastodon-概览)
- [Collector 架构：每命名空间一个，不多不少](#collector-架构每命名空间一个不多不少)
- [部署和生命周期管理](#部署和生命周期管理)
- [通过采样管理流量](#通过采样管理流量)
- [配置：有主见但极简](#配置有主见但极简)
- [经验总结](#经验总结)

---

## Mastodon 概览

[Mastodon](https://joinmastodon.org) 是一个免费、开源、去中心化的社交媒体平台，由非营利组织运营。

去中心化在这里不是营销术语，而是核心架构原则。任何人都可以[运行自己的 Mastodon 服务器](https://docs.joinmastodon.org/user/run-your-own/)，这些独立运营的服务器使用开放协议互操作，作为 _Fediverse_ 的一部分——一个使用 ActivityPub 等标准化协议相互通信的独立社交平台的联邦网络。就像电子邮件一样，用户可以跨实例通信，无论谁运营它们。

这一理念不仅塑造了 Mastodon 的功能决策，也塑造了其可观测性方法。

### 组织结构

整个 Mastodon 组织由约 20 人组成，可观测性基础设施（包括 OpenTelemetry Collector）由**一名工程师**管理。

尽管团队规模小，Mastodon 运营两个大型生产 Mastodon 实例：

| 实例 | 节点规模 | Pod 规模 | 用户规模 | 流量 |
|------|---------|---------|---------|------|
| [mastodon.social](https://mastodon.social) | 9-15 节点（16核/64GB）自动扩缩 | Web: 5-20 Pod<br>Sidekiq: 10-40 Pod<br>平均 70-80 Pod | **30万日活用户** | ~1000万请求/分钟 |
| [mastodon.online](https://mastodon.online) | 3-6 节点（8核/32GB）自动扩缩 | Web: 3-10 Pod<br>Sidekiq: 5-15 Pod<br>平均 20-30 Pod | 较小但规模仍可观 | — |

```
Mastodon 规模概览：

┌─────────────────────────────────────────────────────┐
│  组织规模: ~20 人                                    │
│  可观测性团队: 1 人                                   │
├─────────────────────────────────────────────────────┤
│                                                      │
│  mastodon.social                                     │
│  ┌────────────────────────────────────────────┐     │
│  │ 9-15 节点 (16核/64GB)                      │     │
│  │ 70-80 Pod (平均)                           │     │
│  │ 30万 日活用户                              │     │
│  │ ~1000万 请求/分钟                          │     │
│  └────────────────────────────────────────────┘     │
│                                                      │
│  mastodon.online                                     │
│  ┌────────────────────────────────────────────┐     │
│  │ 3-6 节点 (8核/32GB)                        │     │
│  │ 20-30 Pod (平均)                           │     │
│  └────────────────────────────────────────────┘     │
│                                                      │
│  运营带宽如此有限，简单性和可靠性不可妥协            │
└─────────────────────────────────────────────────────┘
```

### OpenTelemetry 采用：设计上的选择自由

因为 Mastodon 是开源的且设计为可由他人运行，团队希望保留运营者自由的遥测解决方案。

OpenTelemetry 成为默认选择，因为它允许每个 Mastodon 服务器运营者决定如何——或是否——收集遥测。

使用简单的[环境变量配置](https://docs.joinmastodon.org/admin/config/#otel)，运营者可以选择：

```
运营者选择：

┌─────────────────────────────────────────────────────┐
│              Mastodon 服务器运营者                    │
│                     │                                │
│         ┌───────────┼───────────┐                  │
│         │           │           │                    │
│         ▼           ▼           ▼                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐            │
│  │ 直接发送 │ │ 通过     │ │ 完全     │            │
│  │ 到后端   │ │ Collector│ │ 禁用     │            │
│  │ (仅 Ruby │ │ 路由     │ │ 遥测     │            │
│  │  SDK)    │ │          │ │          │            │
│  └──────────┘ └──────────┘ └──────────┘            │
│                                                      │
│  核心原则：发出的遥测严格遵循 OpenTelemetry          │
│  语义约定，使其在任何地方都可用                      │
└─────────────────────────────────────────────────────┘
```

这种方法避免了供应商特定的数据模型，确保与更广泛的 OpenTelemetry 生态系统的兼容性——而无需 Mastodon 维护自己的约定。

---

## Collector 架构：每命名空间一个，不多不少

Mastodon 的 Collector 架构是刻意极简的。

**每个 Kubernetes 命名空间一个 OpenTelemetry Collector** 处理所有遥测信号：追踪、指标和日志。没有独立的 Gateway 和 Agent 层，没有复杂的路由层，没有自定义部署工具。

```
Mastodon Collector 架构：

┌─ mastodon.social 命名空间 ───────────────────────────┐
│                                                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐          │
│  │ Web Pod  │  │ Sidekiq  │  │ 其他 Pod │          │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘          │
│       │              │              │                │
│       └──────────────┼──────────────┘                │
│                      │ OTLP                          │
│                      ▼                               │
│         ┌──────────────────────┐                    │
│         │  🔀 OpenTelemetry    │                    │
│         │     Collector        │                    │
│         │  (每命名空间一个)    │                    │
│         │                     │                    │
│         │  - 追踪             │                    │
│         │  - 指标             │                    │
│         │  - 日志             │                    │
│         └──────────┬──────────┘                    │
│                    │                                 │
└────────────────────┼─────────────────────────────────┘
                     │
                     ▼
            ┌──────────────────┐
            │   Datadog 后端   │
            │  (追踪 + 日志)   │
            └──────────────────┘

✅ 无独立 Gateway/Agent 层
✅ 无复杂路由层
✅ 无自定义部署工具
✅ ~2年运行，从未遇到单个问题
```

鉴于规模和流量，这已被证明绰绰有余。

[Tim Campbell](https://github.com/timetinytim)，Mastodon 软件工程师，分享在他们运行 Collector 的约 2 年中，_从未遇到过单个问题_。

> "令我惊讶，非常愉快的惊讶，我没有遇到任何问题。因为我们使用 Kubernetes Operator，如果它确实有任何问题，它会自动重启。至少就追踪和日志进入 Datadog 而言，我没有看到任何间隙。内存和进程方面，它在我们设置的限制内保持非常满意。"

---

## 部署和生命周期管理

为将运营开销降至最低，Mastodon 依赖：

- [OpenTelemetry Operator](/docs/platforms/kubernetes/operator/) for Kubernetes
- Argo CD 用于基于 Git 的部署和提升

每个 Collector 定义为 `OpenTelemetryCollector` 自定义资源。Kubernetes 自动处理协调、重启和生命周期管理。

```
Mastodon 部署流程：

┌─────────────────────────────────────────────────────┐
│  开发者操作                                          │
│  ┌──────────────────────────────────────────────┐  │
│  │ 1. 创建 OpenTelemetryCollector YAML 文件     │  │
│  │ 2. 提交到 Git 仓库                           │  │
│  └──────────────────────────────────────────────┘  │
│                     │                                │
│                     ▼                                │
│  ┌──────────────────────────────────────────────┐  │
│  │ Argo CD 自动部署/更新                        │  │
│  └──────────────────────────────────────────────┘  │
│                     │                                │
│                     ▼                                │
│  ┌──────────────────────────────────────────────┐  │
│  │ Kubernetes 自动处理:                         │  │
│  │ - 声明式配置                                 │  │
│  │ - 故障自动恢复                               │  │
│  │ - 通过 Git 历史清晰审计                      │  │
│  └──────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

> "基本上我们只需要为我们需要创建的每个 `OpenTelemetryCollector` 对象创建一个 yaml 文件，Argo 会自动部署/更新我们需要的东西。"

值得注意的是，Mastodon **不对** Collector Pod 强制严格的 CPU 或内存限制。在实践中，资源消耗与平台其余部分相比保持可忽略。

---

## 通过采样管理流量

Mastodon 不依赖资源限制，而是主要通过**尾部采样**控制可观测性开销。

| 实例 | 成功追踪采样率 | 错误追踪 | 结果 |
|------|--------------|---------|------|
| mastodon.social | ~0.1% | 100% 保留 | 每分钟仅几十条追踪，尽管流量极高 |
| mastodon.online | 略宽松 | 100% 保留 | 遵循相同原则 |

```
尾部采样策略：

┌─────────────────────────────────────────────────────┐
│  所有进入的追踪                                      │
│  ┌────────────────────────────────────────────┐   │
│  │           ~1000万 请求/分钟                │   │
│  └──────────────────┬─────────────────────────┘   │
│                     │                               │
│          ┌──────────┴──────────┐                  │
│          │                     │                   │
│          ▼                     ▼                   │
│  ┌──────────────┐    ┌──────────────────┐         │
│  │ 错误追踪     │    │ 成功追踪         │         │
│  │ 100% 保留   │    │ ~0.1% 采样       │         │
│  └──────┬───────┘    └────────┬─────────┘         │
│         │                     │                   │
│         └──────────┬──────────┘                  │
│                    │                               │
│                    ▼                               │
│         ┌──────────────────┐                      │
│         │ 每分钟几十条追踪 │                      │
│         │ 可预测的数据量   │                      │
│         │ 保留高价值诊断   │                      │
│         └──────────────────┘                      │
└─────────────────────────────────────────────────────┘
```

这种方法保持数据量可预测，同时保留高价值诊断数据。

---

## 配置：有主见但极简

Mastodon 使用 OpenTelemetry Collector Contrib 发行版，主要是为了方便——它包含所需的一切，无需自定义构建。

### 配置重点

| 配置项 | 说明 |
|--------|------|
| **OTLP 摄入** | 所有信号通过 OTLP 接收 |
| **Kubernetes 元数据富化** | k8sattributes 处理器提取命名空间、Pod、部署等元数据 |
| **资源检测** | resourcedetection 处理器检测系统信息 |
| **尾部采样** | tail_sampling 处理器控制追踪量 |
| **后端兼容转换** | transform 处理器适配 span 属性 |

### 生产配置参考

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
        # 正确的代码函数命名
        trace_statements:
          - context: span
            conditions:
              - attributes["code.namespace"] != nil
            statements:
              - set(attributes["resource.name"],
                Concat([attributes["code.namespace"],
                attributes["code.function"]], "#"))
          # 正确的 Kubernetes 主机名
          - context: resource
            conditions:
              - attributes["k8s.node.name"] != nil
            statements:
              - set(attributes["k8s.node.name"],
                Concat([attributes["k8s.node.name"], "k8s-1"], "-"))
        metric_statements:
          - context: resource
            conditions:
              - attributes["k8s.node.name"] != nil
            statements:
              - set(attributes["k8s.node.name"],
                Concat([attributes["k8s.node.name"], "k8s-1"], "-"))
        log_statements:
          - context: resource
            conditions:
              - attributes["k8s.node.name"] != nil
            statements:
              - set(attributes["k8s.node.name"],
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

### 保持最新

Mastodon 通常在每个 Collector 发布后的**一两天内**升级。

> "一切都有文档，所有破坏性变更都有详细说明。" — Tim，赞扬发布说明的清晰度

虽然频繁发布有时引入破坏性变更，团队将此视为健康和活跃开发的标志——只要你保持更新。

### 经验和痛点

| 阶段 | 体验 |
|------|------|
| **入门** | 最具挑战性的部分。理解 Collector 组件如何组合需要时间，特别是对于没有专门可观测性专家的团队 |
| **transform 处理器** | 最近的复杂性来自 transform 处理器的高级使用，特别是为后端特定命名要求适配 span 属性 |

```yaml
# transform 处理器示例：为 Datadog 适配 span 属性
transform:
  error_mode: ignore
  trace_statements:
    - context: span
      conditions:
        - attributes["code.namespace"] != nil
      statements:
        # 将 code.namespace#code.function 设置为 Datadog 特定的 resource.name
        - set(attributes["resource.name"], Concat([attributes["code.namespace"],
          attributes["code.function"]], "#"))
```

> "你基本上可以做任何你想做的事。它超出了我的期望。一切运行得相当好。"

---

## 经验总结

### 给小团队的建议

| 建议 | 说明 |
|------|------|
| **保持架构简单** | 一个 Collector 可以走很长的路 |
| **依赖 Kubernetes Operator** | 用于生命周期管理，自动恢复 |
| **使用采样** | 控制成本，尾部采样保留高价值数据 |
| **坚持语义约定** | 避免长期供应商锁定 |
| **频繁升级** | 减少破坏性变更的痛苦 |

```
Mastodon 模式总结：

┌─────────────────────────────────────────────────────┐
│  关键设计决策                                       │
├─────────────────────────────────────────────────────┤
│                                                      │
│  1. 极简架构                                         │
│     每命名空间一个 Collector，处理所有信号           │
│     无 Gateway/Agent 分层                           │
│                                                      │
│  2. GitOps 部署                                      │
│     OpenTelemetry Operator + Argo CD                 │
│     声明式配置，自动恢复                             │
│                                                      │
│  3. 尾部采样控制成本                                 │
│     错误 100% 保留，成功 0.1% 采样                   │
│     数据量可预测                                     │
│                                                      │
│  4. 选择自由                                         │
│     运营者可选择直接发送/通过 Collector/禁用          │
│     严格遵循语义约定                                 │
│                                                      │
│  5. 频繁升级                                         │
│     每发布 1-2 天内升级                              │
│     减少破坏性变更累积                               │
│                                                      │
│  6. 不强制资源限制                                   │
│     实际消耗可忽略                                   │
│                                                      │
└─────────────────────────────────────────────────────┘
```

### 要点

Mastodon 的故事表明，即使是非常小的团队也可以在全球规模下成功在生产中运行 OpenTelemetry Collector——而无需显著的运营负担。

```
规模与团队对比：

规模/复杂度
    ▲
    │                    Skyscanner ●
    │                    (24 集群, 6人团队)
    │
    │         Adobe ●
    │       (多产品线, 中心化团队)
    │
    │   Mastodon ●  ← 1人管理全球规模
    │  (30万日活, 1000万请求/分钟)
    │
    └──────────────────────────────────▶ 团队规模
       小(1-2人)    中(6人)    大(团队群)

  关键启示：架构复杂度应匹配团队规模，而非流量规模
  Mastodon 证明：简单架构 + 采样 + Operator = 小团队运营大规模
```
