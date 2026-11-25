# 实践指南（Guidance）

> 原文: https://opentelemetry.io/docs/guidance/

本指南提供了在生产环境中实施 OpenTelemetry 的架构指导和真实案例参考。

---

## 概述

在生产环境中部署 OpenTelemetry 需要协调跨团队和系统的决策。本指南提供两种类型的资源来帮助你构建生产就绪的遥测管道：

```
┌─────────────────────────────────────────────────────────────┐
│                    OpenTelemetry Guidance                    │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────────────┐      ┌──────────────────────┐   │
│  │     Blueprints       │      │    Reference          │   │
│  │    （蓝图）           │      │  Implementations      │   │
│  │                      │      │   （参考实现）         │   │
│  │  解决特定采用挑战    │      │  真实组织的实施案例   │   │
│  │  的最佳实践文档      │      │  展示完整架构设计     │   │
│  └──────────────────────┘      └──────────────────────┘   │
│           │                              │                  │
│           │                              │                  │
│           ▼                              ▼                  │
│  ┌─────────────────┐           ┌─────────────────┐        │
│  │ 非 K8s 环境     │           │ Adobe           │        │
│  │ K8s 工作负载    │           │ Mastodon        │        │
│  └─────────────────┘           │ Skyscanner      │        │
│                                 └─────────────────┘        │
└─────────────────────────────────────────────────────────────┘
```

---

## 文档类型对比

| 特性 | Blueprints（蓝图） | Reference Implementations（参考实现） |
|------|-------------------|-------------------------------------|
| **定义** | 解决特定环境下采用挑战的活文档 | 组织如何构建遥测管道的真实快照 |
| **性质** | 通用最佳实践 | 特定场景案例 |
| **更新频率** | 持续更新，随社区实践演进 | 记录特定时间点的实施状态 |
| **覆盖范围** | 聚焦特定问题域 | 展示完整的端到端方案 |
| **适用场景** | 需要架构决策指导 | 寻找相似场景的参考方案 |
| **内容重点** | 问题、解决方案、实施步骤 | 架构、技术选型、经验教训 |

---

## 蓝图（Blueprints）

蓝图是解决常见 OpenTelemetry 采用和实施挑战的活文档。每个蓝图专注于特定环境或问题域。

### 可用蓝图

| 蓝图 | 适用场景 | 核心问题 |
|------|---------|---------|
| [非 K8s 环境的基础设施和进程](./blueprints/non-k8s-environments.md) | VM、裸机、非编排容器 | 手动部署、碎片化插桩、孤立管道 |
| [K8s 工作负载的托管遥测平台](./blueprints/k8s-workloads.md) | Kubernetes、平台工程 | 配置不一致、Collector 蔓延、缺乏治理 |

### 如何选择蓝图

```
                开始
                 │
                 ▼
         你的环境是什么？
         ┌───────┴───────┐
         │               │
      Kubernetes      其他环境
         │               │
         ▼               ▼
    K8s 工作负载     非 K8s 环境
      蓝图             蓝图
         │               │
         │               ▼
         │        VM/裸机/容器
         │               │
         └───────┬───────┘
                 ▼
            查看参考实现
          找到相似案例
```

---

## 参考实现（Reference Implementations）

参考实现展示真实组织如何在生产环境中运行 OpenTelemetry Collectors。这些案例提供了实际的架构决策、权衡考量和运维经验。

### 可用案例

| 组织 | 规模 | 团队规模 | 架构特点 | 适合你的场景 |
|------|------|---------|---------|------------|
| [Adobe](./reference-implementations/adobe.md) | 大型企业 | 中心化团队 | 三层 Collector 管道 | 需要平台级解决方案，服务多样化的技术栈 |
| [Mastodon](./reference-implementations/mastodon.md) | 大规模实例 | 小团队（1人） | 单层简单架构 | 资源受限，需要低运维开销 |
| [Skyscanner](./reference-implementations/skyscanner.md) | 1000+ 微服务 | 6人平台团队 | 双层 Agent + Gateway | 多集群管理，需要统一标准 |

### 案例对比

```
规模/复杂度
    ▲
    │                    Skyscanner ●
    │                    (24 集群)
    │
    │         Adobe ●
    │       (多产品线)
    │
    │   Mastodon ●
    │  (单一服务)
    │
    └──────────────────────────────────▶ 团队规模
       小(1-2人)    中(6人)    大(团队群)
```

[查看详细对比](./reference-implementations/comparison.md)

---

## 使用建议

### 如果你正在...

**规划新的部署**
1. 根据环境选择对应的蓝图
2. 阅读蓝图中的架构决策指南
3. 查看相似规模的参考实现
4. 根据你的具体需求调整方案

**优化现有部署**
1. 识别当前面临的核心问题
2. 查找蓝图中对应的解决方案
3. 参考案例中的经验教训
4. 渐进式应用改进措施

**排查生产问题**
1. 查看参考实现中的"遇到的挑战"章节
2. 对比你的配置与案例的差异
3. 采用经过验证的解决方案

---

## 核心设计模式

### Collector 部署拓扑

```
┌─────────────────────┐
│   单层架构          │  简单，适合小规模
│   (Mastodon 模式)   │
├─────────────────────┤
│  Application        │
│       │             │
│       ▼             │
│   Collector ────────┼──▶ Backend
│                     │
└─────────────────────┘

┌─────────────────────┐
│   双层架构          │  中等规模，标准模式
│   (Skyscanner 模式) │
├─────────────────────┤
│  Application        │
│       │             │
│       ▼             │
│   Agent (DS) ───────┼─┐
│                     │ │
│                     │ ▼
│                     │ Gateway ───▶ Backend
│                     │
└─────────────────────┘

┌─────────────────────┐
│   三层架构          │  大规模，平台化
│   (Adobe 模式)      │
├─────────────────────┤
│  Application        │
│       │             │
│       ▼             │
│  Sidecar ───────────┼─┐
│       │             │ │
│       ▼             │ ▼
│  Deployment ────────┼─┤
│                     │ │
│                     │ ▼
│                     │ Managed Gateway ───▶ Backend
│                     │
└─────────────────────┘
```

### 关键决策维度

| 决策点 | 考虑因素 | 参考资源 |
|-------|---------|---------|
| **部署模式** | 规模、团队能力、控制需求 | Adobe (三层), Skyscanner (双层), Mastodon (单层) |
| **采样策略** | 成本、延迟、完整性要求 | K8s 蓝图 - 多层采样 |
| **配置管理** | 集中 vs 分散、变更频率 | Adobe (中心化), Skyscanner (GitOps) |
| **自动插桩** | 语言支持、定制需求 | Adobe (Operator), K8s 蓝图 |
| **可靠性设计** | SLA 要求、数据价值 | 非 K8s 蓝图 - 网关拓扑 |

---

## 贡献新内容

OpenTelemetry 社区欢迎新的蓝图和参考实现。如果你有：

- **新的蓝图想法**：针对特定环境或问题域的最佳实践
- **参考实现案例**：愿意分享你的生产架构和经验

请通过 [End User SIG 仓库](https://github.com/open-telemetry/sig-end-user) 提交提案。

---

## 快速导航

### 按环境查找

- **Kubernetes 环境** → [K8s 工作负载蓝图](./blueprints/k8s-workloads.md) + [Adobe](./reference-implementations/adobe.md) / [Skyscanner](./reference-implementations/skyscanner.md)
- **VM/裸机环境** → [非 K8s 环境蓝图](./blueprints/non-k8s-environments.md)
- **混合环境** → 结合两个蓝图

### 按团队规模查找

- **小团队 (1-2人)** → [Mastodon 案例](./reference-implementations/mastodon.md)
- **中等团队 (5-10人)** → [Skyscanner 案例](./reference-implementations/skyscanner.md)
- **大型组织** → [Adobe 案例](./reference-implementations/adobe.md)

### 按问题查找

- **配置管理复杂** → K8s 蓝图 + Skyscanner 案例（GitOps）
- **成本过高** → K8s 蓝图（采样策略）+ Mastodon 案例（尾部采样）
- **多集群管理** → Skyscanner 案例（24 集群经验）
- **供应商锁定担忧** → Adobe 案例（OTLP + 多后端）
- **手动部署负担** → 非 K8s 蓝图（OpAMP）

---

## 相关文档

- [Collector 部署指南](../collector/deploy.md)
- [Collector 扩缩容](../collector/scaling.md)
- [Collector 可靠性](../collector/resiliency.md)
- [采样概念](../concepts/sampling.md)
- [Kubernetes 平台集成](../platforms/kubernetes/README.md)
