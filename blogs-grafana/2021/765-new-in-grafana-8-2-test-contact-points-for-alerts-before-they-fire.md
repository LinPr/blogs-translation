# Grafana 8.2 新特性：在告警触发之前测试 contact point

> 原文标题：New in Grafana 8.2: Test contact points for alerts before they fire
> 原文链接：https://grafana.com/blog/new-in-grafana-8-2-test-contact-points-for-alerts-before-they-fire/
> 发布日期：2021-10-13

---

## 核心要点

- Grafana 8.2 新增 **contact point 测试**：在 contact points 页面上就能验证通知渠道是否可用，不必等告警真的触发。
- 点 **Test** 后 Grafana 生成一条名为 **TestAlert** 的告警，把通知发给该 contact point；与 8.1 及更早版本的关键差异是**无需先保存、也无需挂到 notification policy 上**。
- 测试也可走 API：`POST /api/alertmanager/grafana/config/api/v1/receivers/test`，返回 HTTP 200 和被测 receiver 的 name/UID 列表。
- 单个 receiver 的成败由 `status` 字段体现：成功为 `ok`，失败为 `failed` 并附带 `error` 消息。
- 所有 contact point **并行测试，最多 10 个同时跑**，默认超时 15 秒，最长可配到 30 秒。
- 功能在 Grafana 8.2 与 Grafana Cloud 中均可用，新建的 Grafana Cloud 实例直接就是最新版。

## 导读

告警配好之后最让人心里没底的一刻，不是它响的时候，而是它一直不响的时候——你不知道是真没出事，还是 Slack token 过期了、SMTP 没配、webhook 打到了 404。Grafana 8.2 的 contact point 测试就是冲着这个盲区来的：给每个通知渠道加一个按钮，当场发一条伪造告警出去，绿框还是红框直接告诉你内容。这篇文章讲清楚了两件事：UI 上怎么测，以及如果你要把它接进 CI 或者自动化流程，API 长什么样、返回体里该看哪些字段。

---

[Grafana 8.2 上周发布](https://grafana.com/blog/2021/10/07/grafana-8.2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more/?pg=new-in-grafana-8-2-test-contact-points-for-alerts-before-they-fire&plcmt=in-text)，我们很高兴宣布其中的一个新特性：contact point 测试。现在，Grafana 8 alerting 的用户可以直接在 contact points 页面上测试自己的 contact point。这个特性让配置 Grafana 8 alerting 更容易，也让你在告警触发之前就能确信 contact point 会按预期工作。

以下是要点：

## 什么是 contact point？

Contact point 包含零个或多个 contact point 类型（即 email、Slack、webhook 等）的配置，这些类型在告警触发时接收通知。一个 contact point 并不局限于一种 contact point 类型，它可以有多个 contact point 类型。

*（原文此处配有一张 contact point 配置界面截图。）*

## 如何在 Grafana 8.2 中测试 contact point

在为新旧 contact point 创建或更新 contact point 类型时，你会注意到 Grafana 8.2 在 **Duplicate** 和 **Delete** 按钮旁边新增了一个 **Test** 按钮。

*（原文此处配有一张 Test 按钮位置截图。）*

点击 **Test** 按钮后，Grafana 会创建一条名为 **TestAlert** 的告警，并把这条告警的通知发送到该 contact point 类型。这里重要的区别在于：与 Grafana 8.1 及更早版本不同，**contact point 不需要被保存，也不需要被分配到一个或多个 notification policy 上，就能被测试**。

下图是这条测试链路的四个阶段：

![contact point 测试链路：点 Test 后 Grafana 伪造一条 TestAlert，沿真实通知路径并发发往各 receiver 类型，再把每个 receiver 的成功/失败回填到界面。](/images/posts/grafana/765-new-in-grafana-8-2-test-contact-points-for-alerts-before-they-fire/01-test-flow.svg)

如果 contact point 类型配置有效、通知发送没有出错，界面会显示一个绿色的成功对话框，消息为 “Test alert sent.”

*（原文此处配有一张成功提示截图。）*

反之，如果 contact point 不包含有效配置，或者通知无法发送到该 contact point，界面会显示一个红色的错误对话框，消息为 “Failed to send test alert”，并附上错误消息。

*（原文此处配有一张失败提示截图。）*

## 用 Grafana API 测试 contact point

还有一个 API 端点可以用来测试 contact point：

`POST /api/alertmanager/grafana/config/api/v1/receivers/test`

该端点接受的 JSON 包含一个 receiver 列表，格式与我们向 `api/alertmanager/grafana/config/api/v1/alerts` 发 POST 请求时所期望的格式相同：

```
{
  "receivers": [{
    "name": "contact-point-1",
    "grafana_managed_receiver_configs": [{
      "name": "alertmanager",
      "type": "prometheus-alertmanager",
      "settings": {
        "url": "http://127.0.0.1:9093"
      }
    }, {
      "name": "email",
      "type": "email",
      "settings": {
        "addresses": "example@example.com"
      }
    }]
  }]
}
```

API 返回 HTTP 200 OK，响应体是被测试过的 receiver 列表（name 与 UID）。通知里会带上一个时间戳，用来区分连续的多次测试。

```
{
  "notified_at": "2021-01-01T00:00:00Z",
  "receivers": [{
    "name": "contact-point-1",
    "grafana_managed_receiver_configs": [{
      "name": "alertmanager",
      "uid": "uid1",
      "status": "ok"
    }, {
      "name": "email",
      "uid": "uid2",
      "status": "ok"
    }]
  }]
}
```

如果某个 receiver 成功发出了通知，它会带一个值为 “ok” 的 status 字段。如果某个 receiver 失败——无论是因为配置错误还是偶发错误——它会带一个值为 “failed” 的 status 字段，以及一个包含错误消息的 error 字段。

```
{
  "notified_at": "2021-01-01T00:00:00Z",
  "receivers": [{
    "name": "alertmanager",
    "grafana_managed_receiver_configs": [{
      "name": "alertmanager",
      "uid": "uid1",
      "status": "ok"
    }, {
      "name": "email",
      "uid": "uid2",
      "status": "failed",
      "error": "SMTP is not configured"
    }]
  }]
}
```

所有 contact point 都是并行测试的（最多 10 个同时进行），默认超时 15 秒，可配置，最长 30 秒。

> 💡 **译注**：为什么这个特性要强调「不需要保存」？因为 Grafana 8 的统一告警模型里，contact point（发到哪）和 notification policy（什么告警发到哪、要不要静默）是两套解耦的配置，而 8.1 的测试实现复用了「临时把这条配置写进 Alertmanager 再触发一次」的路径，于是必须先持久化并挂上策略才能跑通，草稿态根本测不了。8.2 改成直接调用 Alertmanager 的测试接口，把「配置是否有效」和「配置是否已生效」这两件事拆开了——这也是为什么接口路径里同时出现了 `alertmanager` 和 `grafana` 两段：它走的是 Grafana 内置 Alertmanager 的托管 receiver，而不是外部独立部署的 Alertmanager。

## 试试看！

contact point 测试在 Grafana 8.2 和 Grafana Cloud 中都可用。新建 Grafana Cloud 实例的用户可以使用最新版本的 Grafana 以及这个特性。关于 contact point 和 Grafana 8 alerting 的更多信息可以在[官方文档](https://grafana.com/docs/grafana/latest/alerting/unified-alerting/contact-points/?pg=new-in-grafana-8-2-test-contact-points-for-alerts-before-they-fire&plcmt=in-text)里找到。

*几分钟内你就能用上 Grafana —— 从 **[Grafana Cloud](https://grafana.com/products/cloud/?pg=new-in-grafana-8-2-test-contact-points-for-alerts-before-they-fire&plcmt=in-text)** 开始。我们有免费和付费的 Grafana Cloud 方案，覆盖各种用例——**[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)**。*

---

## 总结

- **测试的语义是「发一条真实通知」，而不是「做一次配置校验」**：Grafana 真的会沿着 email/Slack/webhook 的发送路径走一遍，所以它能抓出 SMTP 没配、token 过期、URL 打不通这类只有真正投递才会暴露的问题。
- **与 8.1 的关键差异在「免保存、免挂 policy」**：旧版本要测一个 contact point，得先落盘并挂到 notification policy 上；现在被测试的 receiver 可以直接是一个尚未保存的草稿，配置阶段就能反复试。
- **API 适合接进自动化**：请求体格式与 `config/api/v1/alerts` 一致，响应按 receiver 逐个给 `status`，失败的带 `error`。CI 里可以用它做 alerting 配置的冒烟测试。
- **要留意并发与超时的边界**：「最多 10 个并发、默认 15 秒、上限 30 秒」意味着 contact point 数量多、或某个 webhook 端点响应慢时，测试结果可能取决于排队顺序而不是配置本身。
- **别把测试当成端到端告警验证**：它只验证「通知能不能送达」，不验证「规则在什么条件下会触发」。真正的告警链路仍需要靠 rule 的表达式测试与静默/抑制策略来覆盖。
