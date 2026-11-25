# Entity 传播规范（Entity Propagation）

> 原文: https://opentelemetry.io/docs/specs/otel/entities/entity-propagation/
> 状态: **Development**

---

## 概述

Entity 传播通过**环境变量**实现跨进程边界传递实体信息，允许父进程将实体上下文共享给子进程。

类似于 Trace Context 在分布式系统中的传播，Entity 传播解决的是"外部进程比内部进程更了解实体上下文"的问题。

**选择环境变量的原因**：子进程自动继承父进程的环境变量，在进程初始化期间即可获取，无需代码改动。

---

## 使用场景

| 场景 | 谁知道上下文 | 谁需要上下文 |
|------|------------|------------|
| 容器编排（K8s 启动容器）| Orchestrator（知道 Pod/Node 元数据）| 容器内的应用 SDK |
| CI/CD 流水线 | 构建工具（知道 Job/环境详情）| 被启动的构建步骤 |
| 批处理系统 | 调度器（知道任务上下文）| 任务进程 |
| 命令行工具 | 调用方脚本 | 被调用的 CLI 工具 |

---

## OTEL_ENTITIES 环境变量

### SDK 要求

具有环境变量访问权限的 SDK **MUST** 提供 `EnvEntityDetector`，读取 `OTEL_ENTITIES` 并将解析出的实体与 Resource 关联。

### 格式规范

每个实体的格式：

```
type{id_key1=id_value1,id_key2=id_value2}[desc_key1=desc_value1,desc_key2=desc_value2]@schema_url
```

| 部分 | 必填 | 说明 |
|------|------|------|
| `type` | ✅ | 实体类型（如 "service"、"host"、"k8s.pod"）|
| `{...}` | ✅ 至少一对 | 标识属性，逗号分隔的 key=value 对 |
| `[...]` | 可选 | 描述性属性，逗号分隔的 key=value 对 |
| `@schema_url` | 可选 | 实体的 Schema URL |

多个实体用**分号（`;`）**分隔。

### 语法定义（EBNF）

```
entities      := entity (";" entity)*
entity        := type id_attrs desc_attrs? schema_url? | ""
type          := [a-zA-Z][a-zA-Z0-9._-]*
id_attrs      := "{" key_value_list "}"
desc_attrs    := "[" key_value_list "]"
schema_url    := "@" url_string
key_value_list := key_value ("," key_value)*
key_value     := key "=" value
key           := [a-zA-Z][a-zA-Z0-9._-]*
value         := [^{}[\]@;,=]*
url_string    := [^;]*
```

---

## 示例大全

```bash
# 单个 service 实体（最常见）
OTEL_ENTITIES="service{service.name=my-app,service.instance.id=inst-1}[service.version=1.0.0]"

# 多个实体（分号分隔）+ schema URL
OTEL_ENTITIES="service{service.name=my-app,service.instance.id=inst-1}[service.version=1.0.0]@/schemas/1.21.0;host{host.id=host-123}[host.name=web-01]"

# K8s Pod 实体（编排器启动容器时注入）
OTEL_ENTITIES="k8s.pod{k8s.pod.uid=pod-abc123}[k8s.pod.name=my-pod,k8s.pod.label.app=my-app]"

# 容器 + 主机（多实体，只有标识属性）
OTEL_ENTITIES="container{container.id=cont-456};host{host.id=host-789}[host.name=docker-host]"

# 最小形式（仅必填字段）
OTEL_ENTITIES="service{service.name=minimal-app}"

# 允许空字符串（忽略前导、尾随、连续分号）
OTEL_ENTITIES=";service{service.name=app1};;host{host.id=host-123};"

# 属性值含保留字符（需百分比编码）
OTEL_ENTITIES="service{service.name=my%2Capp}[config=key%3Dvalue%5Bprod%5D]"
# 解析为：service.name="my,app"，config="key=value[prod]"
```

---

## 解析算法

```
1. 按 ";" 分割输入，得到实体定义列表
2. 对每个实体定义：
   a. 空定义 → 跳过（允许连续/前导/尾随分号）
   b. 提取 type（第一个 "{" 之前的所有内容）
   c. 从 "{...}" 块提取标识属性
   d. 从 "[...]" 块提取描述性属性（如有）
   e. 从 "@..." 部分提取 schema URL（如有）
3. 用 "," 分割键值对，用 "=" 分割键和值
4. 验证：非空 type + 至少一个标识属性
5. 创建实体对象，与 Resource 关联
```

---

## 字符编码规则

属性值中的保留字符 **MUST** 百分比编码（W3C Baggage 规范）：

| 字符 | 编码 |
|------|------|
| `{` | `%7B` |
| `}` | `%7D` |
| `[` | `%5B` |
| `]` | `%5D` |
| `@` | `%40` |
| `;` | `%3B` |
| `,` | `%2C` |
| `=` | `%3D` |

---

## 验证规则

| 规则 | 要求级别 |
|------|---------|
| entity type 非空，匹配 `[a-zA-Z][a-zA-Z0-9._-]*` | MUST |
| `{...}` 中至少一个标识属性 | MUST |
| 属性键非空，遵循 OTel 语义约定 | SHOULD |
| schema URL 若存在必须是合法 URI | MUST |
| entity type 遵循 OTel 命名约定（service/host/k8s.pod 等）| SHOULD |

---

## 错误处理规则

| 错误类型 | SDK 行为 |
|---------|---------|
| 语法无效 | SHOULD 记录警告，忽略格式错误部分，继续处理有效部分 |
| 缺少必填字段（type 或标识属性）| SHOULD 记录警告，跳过该实体 |
| 重复实体（相同 type + 相同 ID）| SHOULD 记录警告，使用最后一次出现的值 |
| schema URL 无效 | SHOULD 记录警告，忽略 URL，继续处理实体 |
| 相同 type 的标识属性冲突 | SHOULD 记录警告，只保留最后一个实体 |
| 相同 type 的描述属性冲突 | SHOULD 记录警告，使用最后一个实体的值；其他实体不记录该属性 |

### 错误处理示例

```bash
# 部分有效 → 处理有效部分
OTEL_ENTITIES="service{service.name=app1};invalid{syntax;service{service.name=app2}"
# 结果：处理 app1，跳过格式错误部分，处理 app2

# 缺少标识属性 → 跳过 service，处理 host
OTEL_ENTITIES="service{};host{host.id=123}"
# 结果：只有 host 实体

# 重复实体 → 使用最后一个
OTEL_ENTITIES="service{service.name=app1}[version=1.0];service{service.name=app1}[version=2.0]"
# 结果：version=2.0
```

---

## 实际部署示例：K8s 注入实体信息

K8s 可在 Pod spec 中通过 env 自动注入实体信息，使容器内的 OTel SDK 无需自行发现上下文：

```yaml
# Kubernetes Pod 配置
apiVersion: v1
kind: Pod
spec:
  containers:
    - name: payment-api
      image: payment-api:1.2.3
      env:
        - name: K8S_POD_UID
          valueFrom:
            fieldRef:
              fieldPath: metadata.uid
        - name: K8S_POD_NAME
          valueFrom:
            fieldRef:
              fieldPath: metadata.name
        - name: K8S_NODE_NAME
          valueFrom:
            fieldRef:
              fieldPath: spec.nodeName
        # 注入 OTEL_ENTITIES，SDK 启动时自动读取
        - name: OTEL_ENTITIES
          value: "k8s.pod{k8s.pod.uid=$(K8S_POD_UID)}[k8s.pod.name=$(K8S_POD_NAME)];k8s.node{k8s.node.name=$(K8S_NODE_NAME)}"
```

**效果**：容器内的 OTel SDK 启动时读取 `OTEL_ENTITIES`，自动知道自己运行在哪个 Pod 和 Node 上，并将此信息附加到所有产生的遥测数据中——无需任何代码改动。
