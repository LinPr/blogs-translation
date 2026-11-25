# Entity 数据模型规范

> 原文: https://opentelemetry.io/docs/specs/otel/entities/data-model/
> 状态: **Development**

---

## 核心数据结构

每个 Entity 由三个逻辑字段组成：

| 字段 | 类型 | 必填 | 生命周期内可变 | 说明 |
|------|------|------|-------------|------|
| **Type** | string | ✅ 必需且非空 | ❌ 不可变 | 实体类型，如 `"service"`、`"host"`、`"k8s.pod"` |
| **ID** | map<string, attribute value> | ✅ 至少一条 | ❌ 不可变 | 标识属性，唯一确定这个实体是"哪一个" |
| **Description** | map<string, attribute value> | 可选，可为空 | ✅ 可变 | 描述性属性，描述实体的当前状态 |

### 直观理解

```
service.instance 实体示例：

Type:        "service.instance"           ← 这是什么类型
ID:          { service.name: "payment-api",      ← 唯一标识（永不变）
               service.namespace: "prod",
               service.instance.id: "abc123" }
Description: { service.version: "1.2.3" }  ← 可以随发布更新
```

---

## 身份规则

### 最小充分身份（Minimally Sufficient Identity）

ID 应仅包含唯一标识实体所需的**最小属性集**。

```
✅ process 实体的正确 ID：
   { process.pid: 4821, process.start_time: 1736928900 }
   → PID + 启动时间已经足够唯一标识一个进程

❌ 错误做法：额外加入 process.executable.name
   → 该属性是描述性的，不是标识性的，放到 Description 里
```

### 可重复身份（Repeatable Identity）

标识属性必须是多个观察者都能**重复获得相同值**的属性：

- 无论由 SDK 还是 Collector 报告，同一个进程应该得到相同的标识
- 如果某个观察者无法可靠获得某个标识属性，它 **MUST NOT** 发出该实体类型的遥测数据
- 应委托给能提供完整标识的观察者，或改用它能完全填充的不同实体类型

---

## 与 Resource 的关系

### 历史背景

以前每个信号（metric/log/trace）各自携带一个扁平的 Resource 属性 map。

**问题**：当一个信号来自多个相关基础设施层（cluster → node → pod → container）时，这些层的属性全部混在同一个 map 里，无法区分归属。

### Entity 的改进

```
以前（Resource 扁平模型）：
Resource = {
  service.name: "payment-api",
  k8s.pod.name: "payment-api-7f8b9",
  k8s.node.name: "worker-01",
  cloud.availability_zone: "us-east-1a"  ← 属于 Node？还是 Cluster？
}

现在（Entity 模型）：
Resource 中包含多个 Entity 引用：
  Entity(k8s.node):
    ID:   { k8s.node.uid: "node-uid" }
    Desc: { k8s.node.name: "worker-01",
            cloud.availability_zone: "us-east-1a" }  ← 归属明确

  Entity(k8s.pod):
    ID:   { k8s.pod.uid: "pod-uid" }
    Desc: { k8s.pod.name: "payment-api-7f8b9" }
```

### 属性引用模型（OTLP 1.x 兼容）

在 OTLP 中，Entity 不直接携带键值对——它们**引用** `resource.attributes` 中的键，以保持与 OTLP 1.x 的向后兼容性。这避免了重复和不一致。

### 共享属性的归属规则

当多个 Entity 引用同一描述属性键但值可能冲突时：

- 该属性 **MUST** 逻辑上仅属于其中**一个** Entity
- **MUST** 归属于拓扑上**最具体**（最接近信号关联实体）的那个 Entity

```
示例：k8s.cluster 和 k8s.node 都可能有 cloud.availability_zone

✅ 正确：只有 k8s.node 引用 cloud.availability_zone
         （Node 比 Cluster 更具体，更接近 Pod/Service）

❌ 错误：k8s.cluster 也引用 cloud.availability_zone
         （会导致冲突，不清楚以哪个为准）
```

---

## 实体合并规则

两个 Entity **仅在满足全部三个条件时**才可合并：

1. `type` 相同
2. ID 属性的键和值完全相同
3. `schema_url` 相同

```pseudocode
can_merge(current, new) {
  current.type == new.type &&
  current.schema_url == new.schema_url &&
  has_same_attributes(current.identity, new.identity)
}

merge(current, new) {
  if can_merge(current, new) {
    for attribute in new.description {
      current.description.insert(attribute)  // 新值覆盖旧值
    }
  }
}
```

> 如果 schema_url 不同，应先将 Entity 转换到同一 schema 版本再合并。

---

## 典型实体示例（非规范性）

| 实体 | Type | 标识属性（ID）| 描述属性示例 |
|------|------|------------|------------|
| 容器 | `container` | `container.id` | container.image.id/name, container.name, container.runtime, oci.manifest.digest |
| 主机 | `host` | `host.id` | host.arch, host.name, host.type, host.image.id/name/version |
| K8s Node | `k8s.node` | `k8s.node.uid` | k8s.node.name |
| K8s Pod | `k8s.pod` | `k8s.pod.uid` | k8s.pod.name, k8s.pod.label.{key}, k8s.pod.annotation.{key} |
| 服务实例 | `service.instance` | service.instance.id + service.name + service.namespace | service.version |
| 进程 | `process` | process.pid + process.start_time | process.executable.name, process.command_line |
| 逻辑服务 | `service` | service.name + service.namespace | — |
