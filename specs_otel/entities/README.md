# Entities 规范概览

> 原文: https://opentelemetry.io/docs/specs/otel/entities/
> 状态: **Development**

---

## 什么是 Entity（实体）

Entity 代表"与产生的遥测数据相关联的关注对象"——即产生 traces/metrics/logs/profiles 的基础设施组件或软件单元。

**核心思想**：OTel 的三种信号（Traces/Metrics/Logs）都需要描述"谁产生了这些数据"。以前用扁平的 Resource 属性解决，Entity 规范提供了更结构化、更精确的建模方式。

---

## 两种实例化模型

| 模型 | 方式 | 说明 |
|------|------|------|
| **Pull-based（拉取式）** | 自我发现 | 实体通过检查运行时上下文、系统属性、元数据服务等自动发现自身信息 |
| **Push-based（推送式）** | 外部注入 | 由外部来源（通常是环境变量或配置）显式提供，跨进程边界传播 |

---

## 子规范列表

| 子规范 | 文件 | 核心内容 |
|--------|------|---------|
| [Data Model](./data-model.md) | data-model.md | Entity 的核心数据结构（Type/ID/Description/合并规则）|
| [Entity Events](./entity-events.md) | entity-events.md | 如何用结构化 Log Event 传递实体信息（state/delete）|
| [Entity Propagation](./entity-propagation.md) | entity-propagation.md | 通过 OTEL_ENTITIES 环境变量跨进程传播实体信息 |

---

## 与 Logs/Metrics/Traces 的关系

```
三种信号（共同问题："谁产生了这些数据？"）
  Traces   → 每个 Span 携带 Resource（含 Entity 属性）
  Metrics  → 每个 DataPoint 携带 Resource（含 Entity 属性）
  Logs     → 每条 LogRecord 携带 Resource（含 Entity 属性）
                    ↑
              Entity 规范定义了如何结构化描述这个"谁"

Entity Events（特殊用途）
  → 以 Logs 的形式传输（EventName = entity.state / entity.delete）
  → 但内容不是应用日志，而是基础设施拓扑和生命周期信息
```

**Entity 不是第四种信号**，而是为三种信号提供更精确的"产生者元数据"基础设施层。

---

## 典型实体类型速查

| 实体 | Type | 标识属性（ID，永不变）| 描述属性（Description，可变）|
|------|------|---------------------|--------------------------|
| 容器 | `container` | `container.id` | container.name, image, runtime |
| 主机 | `host` | `host.id` | host.name, host.arch, host.type |
| K8s Node | `k8s.node` | `k8s.node.uid` | k8s.node.name |
| K8s Pod | `k8s.pod` | `k8s.pod.uid` | k8s.pod.name, phase, labels |
| 服务实例 | `service.instance` | service.instance.id + service.name + service.namespace | service.version |
| 进程 | `process` | process.pid + process.start_time | executable.name, command_line |
| 逻辑服务 | `service` | service.name + service.namespace | — |
