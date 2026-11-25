# Entity Events 规范

> 原文: https://opentelemetry.io/docs/specs/otel/entities/entity-events/
> 状态: **Development**

---

## 概述

Entity Events 将实体信息作为**结构化 Log Event** 进行传输，使用 OTel Logs Data Model（LogRecord + 非空 EventName）。

这是在 Resource 中定义 Entity 的**补充方式**——Resource 适合描述"信号产生时的实体状态"，而 Entity Events 适合显式跟踪实体的生命周期变化。

---

## 何时使用 Entity Events

| 场景 | 说明 |
|------|------|
| **无关联遥测** | 实体没有信号，或实体数据比遥测本身更重要 |
| **复杂描述信息** | Resource 属性只支持简单字符串；Entity Events 的 Description 支持 map/array/嵌套结构（如 K8s ConfigMap 内容）|
| **实体关系** | Resource 无法编码关系，Entity Events 的 `entity.relationships` 字段可以 |
| **生命周期追踪** | 需要显式追踪创建、状态变更、删除，独立于遥测信号 |

---

## 事件类型

### 1. Entity State Event（`entity.state`）

表示实体创建、属性变更，或定期心跳（证明实体还存在）。

**EventName**: `entity.state`

#### 必需属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `entity.type` | string | 实体类型。生命周期内 MUST NOT 改变 |
| `entity.id` | map<string, string> | 标识属性。MUST NOT 改变，MUST 包含至少一条，键值均为字符串 |

#### 可选属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `entity.description` | map<string, AnyValue> | 描述性属性，**每次携带完整当前状态**（非增量）。缺失 = 空 map。值支持标量/数组/嵌套 map |
| `entity.relationships` | array of maps | 与其他实体的关系列表。缺失 = 空数组 |
| `entity.report.interval` | int64（秒）| 报告周期。0 = 不会有周期性事件；正数 = 间隔秒数；缺失 = 未知 |

**Timestamp**: `LogRecord.Timestamp` = 事件生成/发送的时间

#### 发出规则

- SHOULD 在描述性属性变更时发出
- SHOULD 按 `entity.report.interval` 定期发出（心跳）
- SHOULD 在实体删除时发出对应的 delete 事件

---

### 2. Entity Delete Event（`entity.delete`）

表示实体已消亡。

**EventName**: `entity.delete`

#### 必需属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `entity.type` | string | 被删除实体的类型 |
| `entity.id` | map<string, string> | 被删除实体的标识属性 |

#### 可选属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `entity.delete.reason` | string | 删除原因。示例："terminated"、"expired"、"evicted"、"user_requested"、"scaled_down" |

**Timestamp**: `LogRecord.Timestamp` = 实体被删除的时间

#### 传递保证

- **不**保证传递到接收方
- 接收方 MUST 通过超时机制处理"未收到 delete 事件"的情况
  - 基于 `entity.report.interval` 计算超时：超过 N 个间隔没收到 state 心跳 → 认为实体已消亡
- 接收方 MUST 处理乱序（delete 在最后一个 state 之前到达）
  - 仍然应用后续的 state 更新（每个 state 事件是完整当前状态）

---

## 实体关系（Entity Relationships）

关系嵌入在 Entity State Event 的 `entity.relationships` 数组中。

### 关系结构

每个关系条目（map）包含：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `relationship.type` | string | ✅ | 关系语义（如 "scheduled_on"、"contains"、"depends_on"、"part_of"、"runs_on"）|
| `entity.type` | string | ✅ | 目标实体类型 |
| `entity.id` | map<string, string> | ✅ | 目标实体的标识属性 |

**方向**：`source --[type]--> target`，source = 发出 state 事件的实体，target = 关系引用的实体

### 关系放置原则

关系应放在**生命周期较短**或**变化率较高**的实体上，以减少事件总量。

```
原理：关系每次变化都需要发一个新的 state 事件
      → 把关系放在频繁变动的实体上，稳定实体不需要频繁更新
```

| 推荐写法 | 避免写法 | 原因 |
|---------|---------|------|
| `k8s.pod → part_of → k8s.replicaset` | `k8s.replicaset → contains → k8s.pod` | Pod 频繁启停；RS 不应在每次 Pod 变化时更新 |
| `container → part_of → k8s.pod` | `k8s.pod → contains → container` | 容器可能独立重启 |
| `process → runs_on → host` | `host → hosts → process` | 进程频繁启停；主机长期稳定 |

### 关系生命周期

| 操作 | 做法 |
|------|------|
| 创建关系 | 发 state 事件，在 `entity.relationships` 中包含新关系 |
| 更新关系 | 发新 state 事件，携带更新后的完整关系数组 |
| 删除关系 | 发新 state 事件，从数组中移除该关系 |
| 实体删除 | 发 delete 事件，所有涉及该实体的关系隐式删除 |

---

## 完整示例

### K8s Pod State Event

```
LogRecord:
  Timestamp: 2026-01-12T10:30:00Z
  EventName: entity.state
  Resource:
    k8s.cluster.name: prod-cluster

  Attributes:
    entity.type: k8s.pod
    entity.id:
      k8s.pod.uid: abc-123-def-456    ← ID 唯一且不变

    entity.description:
      k8s.pod.name: nginx-deployment-66b6c
      k8s.pod.labels:
        app: nginx
        version: "1.21"
      k8s.pod.phase: Running           ← 描述可以变（Pending→Running→Succeeded）

    entity.report.interval: 60         ← 之后每60秒发一次心跳

    entity.relationships:
      - relationship.type: scheduled_on
        entity.type: k8s.node
        entity.id:
          k8s.node.uid: node-001       ← Pod 在哪个 Node 上
      - relationship.type: part_of
        entity.type: k8s.replicaset
        entity.id:
          k8s.replicaset.uid: rs-456   ← Pod 属于哪个 RS
```

### 三实体模式：service.instance → process → host

场景：payment-api 服务运行在 prod-host-01 节点上

**1. Collector（从 /proc 读取）发出 process 实体：**

```
LogRecord:
  EventName: entity.state
  Resource: { host.id: host-abc-123 }
  Attributes:
    entity.type: process
    entity.id:
      process.pid: 4821
      process.start_time: 1736928900
    entity.description:
      process.executable.name: payment-service
      process.command_line: /usr/bin/payment-service --port 8080
    entity.report.interval: 300
    # 注：process 不声明 runs_on → 它本身就是 host resource 的一部分
```

**2. OTel SDK（权威来源）发出 service.instance 实体：**

```
LogRecord:
  EventName: entity.state
  Resource: { host.id: host-abc-123 }
  Attributes:
    entity.type: service.instance
    entity.id:
      service.name: payment-service
      service.namespace: prod
      service.instance.id: payment-service-prod-abc123
    entity.description:
      service.version: "2.3.1"
    entity.report.interval: 300
    entity.relationships:
      - relationship.type: runs_on         ← 我运行在哪个 process 上
        entity.type: process
        entity.id:
          process.pid: 4821
          process.start_time: 1736928900
      - relationship.type: part_of         ← 我属于哪个逻辑 service
        entity.type: service
        entity.id:
          service.name: payment-service
          service.namespace: prod
```

**3. OTel SDK 发出逻辑 service 实体（无关系，稳定）：**

```
LogRecord:
  EventName: entity.state
  Attributes:
    entity.type: service
    entity.id:
      service.name: payment-service
      service.namespace: prod
    entity.report.interval: 300
    # 无 relationships，service 是长寿命稳定实体
```

### Entity Delete Event

```
LogRecord:
  EventName: entity.delete
  Attributes:
    entity.type: k8s.pod
    entity.id:
      k8s.pod.uid: abc-123-def-456
    entity.delete.reason: evicted      ← 被驱逐（如内存不足）
```
