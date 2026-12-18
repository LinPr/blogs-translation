# ServiceNow 与 Grafana：如何通过 ServiceNow 的 scripted REST API 接收告警 payload

> 原文标题：ServiceNow and Grafana: How to receive Grafana alert payloads via ServiceNow's scripted REST API
> 原文链接：https://grafana.com/blog/servicenow-and-grafana-how-to-receive-alert-payloads-via-servicenow-s-scripted-rest-api/
> 发布日期：2025-12-16

---


## 核心要点

- 1. Grafana 告警触发：一条托管告警完成求值并触发
- 2. Webhook POST：告警 payload 被发送到 ServiceNow Scripted REST API endpoint
- 3. ServiceNow Scripted REST API 处理： 一段脚本从 payload 中提取 labels、时间戳和其他细节
- 5. 自动化：可自动触发 ServiceNow 工作流、工单创建或升级
- 1. 登录 ServiceNow

## 导读

当你把 [Grafana 托管的告警规则](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-grafana-managed-rule/)与 ServiceNow 集成时，你可以自动在 ServiceNow 的 events 表中捕获并处理告警——这是事故工作流、升级与工单创建的常见入口。（全文分 2 个小节展开。）

---

而如果你用 ServiceNow 的 scripted REST API 来接收 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt) 的 payload，你就可以解析 Grafana 的 JSON 告警 payload 并插入到 ServiceNow 表中。这种做法有助于弥合 Grafana 灵活告警 payload 与 ServiceNow 结构化数据表之间的差距。它确保所有告警细节都被保留，并让你能在 ServiceNow 强大的事故管理生态中触发下游自动化。

所以如果你是平台工程师、SRE 或解决方案工程师，需要把 Grafana 托管的告警 payload 直接摄入 ServiceNow，这份实用的分步指南能帮助你的团队解析复杂的告警 JSON、把字段映射到 ServiceNow 表，并用 scripted REST API 自动化事故工作流。

## 为什么用 ServiceNow 的 scripted REST API？

Grafana Alerting 的 payload 通常包含嵌套数组，且单次请求里可能有多个 instance。ServiceNow 默认的 REST endpoint 可能只尝试映射顶层字段，跳过更深的嵌套值。使用 scripted REST API 的好处是：

- 让你能**拆解**复杂 payload。
- 把 Grafana 的**自定义 label** 映射到正确的 ServiceNow 表字段。
- 在多 instance payload 中**为每个告警 instance 创建一条记录**。
- 规避 ServiceNow 默认 payload 解析的限制。

下图示意这套集成的工作流：

```
  ┌──────────────────┐
  │ Grafana 告警求值 │  规则触发
  └────────┬─────────┘
           │ Webhook POST（JSON payload）
           ▼
  ┌──────────────────────────────────┐
  │ ServiceNow Scripted REST API     │
  │  ① 解析 labels / 时间戳 / 值     │
  │  ② 遍历 payload 中的 instances   │
  └────────┬─────────────────────────┘
           │ 每个 instance 一条记录
           ▼
  ┌──────────────────────────────────┐
  │ ServiceNow 表（em_event / 自定义）│
  └────────┬─────────────────────────┘
           ▼
    工作流 / 工单 / 升级自动化
```

注意"一个 payload 多个 instance"是本方案与默认 REST 集成的根本差异所在。

### 流程说明

从高层看，按本指南操作后你会建立这样的工作流：

1. **Grafana 告警触发**：一条托管告警完成求值并触发。
2. **Webhook POST**：告警 payload 被发送到 ServiceNow Scripted REST API endpoint。
3. **ServiceNow Scripted REST API 处理：** 一段脚本从 payload 中提取 labels、时间戳和其他细节。
4. **记录创建：** 脚本向目标 ServiceNow 表（通常是 `em_event`，或像 `u_testgrafanasheet` 这样的自定义表）为每个告警 instance 插入一条记录。
5. **自动化**：可自动触发 ServiceNow 工作流、工单创建或升级。

**注：** 下面列出的步骤对 Grafana OSS 或 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 都适用。

## **步骤 1：准备 ServiceNow 表**

1. 登录 ServiceNow。

2. 通过全局搜索进入 **Tables**。

> 💡 **译注**：Grafana 告警 webhook 的 payload 结构是"外层一个告警组对象 + 内层 `alerts` 数组"，数组里每个元素对应一个具体 instance（不同 label 组合）。默认 REST endpoint 通常只映射外层字段，导致多个 instance 被压成一条记录或丢失；scripted REST API 允许你写 JavaScript 主动遍历 `alerts`，这才是"每个 instance 一条记录"能实现的原因。

---

## 总结

**关键结论**

- 1. Grafana 告警触发：一条托管告警完成求值并触发
- 2. Webhook POST：告警 payload 被发送到 ServiceNow Scripted REST API endpoint
- 3. ServiceNow Scripted REST API 处理： 一段脚本从 payload 中提取 labels、时间戳和其他细节

**行文脉络**

- 为什么用 ServiceNow 的 scripted REST API？
- **步骤 1：准备 ServiceNow 表**

*（本段由正文结构与核心要点自动整理。）*
