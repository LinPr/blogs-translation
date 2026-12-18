# 如何在 Grafana Alerting 中声明式配置通知策略 —— 同时保持它可在 UI 中编辑

> 原文标题：How to provision a notification policy in Grafana Alerting — and keep it editable in the UI
> 原文链接：https://grafana.com/blog/how-to-provision-a-notification-policy-in-grafana-alerting-and-keep-it-editable-in-the-ui/
> 发布日期：2023-09-12

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 1. 调用下面的端点，GET 通知策略树
- /api/v1/provisioning/policies
- 1. 你会拿到 JSON 格式的根通知策略树
- 2. 对原始的策略树做你需要的修改

## 导读

把 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt) 的资源（例如[通知策略](https://grafana.com/docs/grafana/latest/alerting/fundamentals/notification-policies/notifications/?pg=blog&plcmt=body-txt)）以声明式方式 provision 出来，可以帮助你更快地部署资源、简化告警与通知流程。动手之前，先弄清 provision 通知策略的几种不同方式、它们各自如何工作、以及会带来哪些挑战，这一点很重要。（全文分 2 个小节展开。）

---

在 Grafana Alerting 中，通知策略使用[告警标签](https://grafana.com/docs/grafana/latest/alerting/fundamentals/annotation-label/how-to-use-labels/?pg=blog&plcmt=body-txt)来决定告警如何路由到不同的 contact point（接收方）。你可以有多条嵌套的通知策略 —— 也就是所谓树状结构 —— 每条告警先由默认策略评估，随后再由各个嵌套策略评估。默认通知策略也叫根通知策略。

要创建或更新通知策略，你可以在浏览器里打开 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 在 UI 上点，也可以借助[配置文件](https://grafana.com/docs/grafana/latest/alerting/set-up/provision-alerting-resources/file-provisioning/?pg=blog&plcmt=body-txt#provision%5B%E2%80%A6%5D-policies)或 [API](https://grafana.com/docs/grafana/latest/developers/http_api/alerting_provisioning/?pg=blog&plcmt=body-txt) 来 provision。

不过，当通知策略是通过 API 或配置文件 provision 时，它在 UI 中就变成不可编辑的了。此时，被 provision 的通知策略顶部会出现这样的提示：

%3Aquality(90)%2F&w=3840&q=75)

本文将走一遍通过 API 和通过配置文件两种方式 provision Grafana Alerting 通知策略的步骤。同时也会介绍一个变通做法：通过 API provision 通知策略，同时保持它能在 UI 中编辑，从而按需做出快速调整。（*注意：这个变通方案在配置文件 provision 的方式下不适用；只有 API provision 才能做到。*）

下图对比两条路径的最终状态：

```
   provision 方式                     UI 中是否可编辑
   ─────────────────────────────────────────────────────
   HTTP API + X-Disable-Provenance     ✅ 可编辑
   HTTP API（不带该 header）           ❌ 只读
   配置文件 (YAML / JSON)              ❌ 只读

   说明：provenance 记录资源由谁创建
        → file 表示由文件管理，UI 锁定
        → api  表示由 API 创建，可继续在 UI 改
```

关键差别在于 provenance（来源标记）：只要让 Grafana 不把它记为「由文件管理」，UI 就不会锁住这条策略。

## 通过 API provision

再说一次，当你希望把 provision 与 UI 编辑结合起来时，这种方式很方便。

### 通过 API 创建新策略

要通过 API 创建新策略，按下面的步骤操作：

1. 调用下面的端点，`GET` [通知策略树](https://grafana.com/docs/grafana/latest/developers/http_api/alerting_provisioning/?pg=blog&plcmt=body-txt/#notification-policies)：

`/api/v1/provisioning/policies`

1. 你会拿到 JSON 格式的根通知策略树。下面是一个示例响应：

   { “receiver”: “grafana-default”, “routes”: [ { “receiver”: “grafana-default”, “object\_matchers”: [ [ “Teams”, “=”, “True” ] ] }, { “receiver”: “go-alert”, “object\_matchers”: [ [ “GoAlert”, “=”, “True” ] ] } ], “provenance”: “file” }

2. 对原始的策略树做你需要的修改。
3. 在发送 `PUT` 请求（下面第 5 步）之前，先加上 `X-Disable-Provenance` 请求头。这个 header 告诉 Grafana：允许在 provision 之后仍然在 UI 中修改该策略。如果用于更新，只有该策略最初就是用这个 header provision 的，header 才会生效。这一步对保持策略在 UI 中可编辑尤为关键。
4. 最后，把新的 JSON [发送](https://grafana.com/docs/grafana/latest/developers/http_api/alerting_provisioning/?pg=blog&plcmt=body-txt/#notification-policies)到：

`/api/v1/provisioning/policies`

### 通过 API 更新已 provision 的策略

更新通知策略时，步骤与上面相同。在最后一步发送 `PUT` 请求之前，记得加上 `X-Disable-Provenance` header，这样资源才能在 UI 中保持可编辑。

## 通过配置文件 provision

这种方式要求你在 YAML 或 JSON 配置文件中包含**整棵**通知策略树。

### 创建 YAML 配置文件

创建配置文件时，确保通过匹配 `receiver` 引用整棵策略树（下例中的第 4 行）。YAML 配置文件示例见我们的[文档](https://grafana.com/docs/grafana/latest/alerting/set-up/provision-alerting-resources/file-provisioning/?pg=blog&plcmt=body-txt/#provision-alert-rules)。


```yaml
apiVersion: 1
policies:
  - orgId: 1
    receiver: grafana-default
    routes:
    - receiver: grafana-default
        object_matchers:
            - ['Teams', '=', 'True']
    - receiver: go-alert
        object_matchers:
            - ['GoAlert', '=', 'True']
```

如果要添加多条策略，把它们作为独立条目加在策略对象的 `routes` 下面。

如前所述，使用这种方式 provision 之后，通知策略在 UI 中将不可编辑。

### 创建 JSON 配置文件

你可以通过[这个 API](https://grafana.com/docs/grafana/latest/developers/http_api/alerting_provisioning/?pg=blog&plcmt=body-txt/#span-idroute-get-policy-treespan-get-the-notification-policy-tree-_routegetpolicytree_/) 获取通知策略树，从而创建 JSON 配置文件：


```
GET /api/v1/provisioning/policies
```

想进一步了解 Grafana Alerting，请查阅我们的[文档](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：Grafana 中的 provenance 用来记录一个告警资源是「由谁/什么方式创建的」——`api`、`file` 或空。被标记为 `file` 的资源被视为由外部配置系统托管，UI 会锁定编辑入口，避免两边互相覆盖。`X-Disable-Provenance` 的作用就是让 Grafana 不把这次写入标记为 file，从而保留 UI 的可编辑性。

*Grafana Alerting 在 [Grafana OSS](https://grafana.com/oss/?pg=blog&plcmt=body-txt)、[Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt) 和 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中均可使用。上手最省事的方式是 Grafana Cloud 慷慨的永久免费套餐。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 1. 调用下面的端点，GET 通知策略树
- /api/v1/provisioning/policies

**行文脉络**

- 通过 API provision
- 通过配置文件 provision

*（本段由正文结构与核心要点自动整理。）*
