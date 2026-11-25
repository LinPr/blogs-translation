# Grafana OnCall：用 webhook 连接 Discord、Mattermost 等更多服务

> 原文标题：Grafana OnCall: Connect to Discord, Mattermost, and more with webhooks
> 原文链接：https://grafana.com/blog/grafana-oncall-connect-to-discord-mattermost-and-more-with-webhooks/
> 发布日期：2024-05-21

---


## 核心要点

- Webhook URL: <http://localhost:8065/api/v4/posts
- Create a post，用于发布新的 alert group 通知
- 去年，Grafana OnCall 扩展了它的 webhook 支持，以支持更复杂的配置，在 alert group 事件发生时与其他服务交互时提供更大灵活性
- Creating a message，用于发布新的 alert group 通知
- 采用一个工具时，有一个重要考量：它能否与你现有的工作流与服务集成

## 导读

采用一个工具时，有一个重要考量：它能否与你现有的工作流与服务集成。每个场景都可能高度特殊，因此寻找提供公开 API 或可自定义 webhook 的工具就很重要。（全文分 4 个小节展开。）

---

去年，[Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=blog&plcmt=body-txt) 扩展了它的 [webhook 支持](https://grafana.com/docs/oncall/latest/configure/integrations/outgoing-webhooks/?pg=blog&plcmt=body-txt)，以支持更复杂的配置，在 alert group 事件发生时与其他服务交互时提供更大灵活性。

这些 webhook 是如何工作的？为了说明你如何改造 Grafana OnCall 并把它接入现有环境，我们来演示如何把 alert group 的通知与更新发送到其他消息平台，例如 [Mattermost](https://mattermost.com/) 与 [Discord](https://discord.com/)——它们目前还没有开箱即用的集成，但仍然可以插进你的工作流。

这里的目标是把 Grafana OnCall 的 webhook 连接到第三方 API，建立一个简单的**单向**同步（OnCall -> 外部服务），在不写任何代码的前提下让状态信息保持最新。我们会分别走一遍每个流行 ChatOps 应用的流程，以说明虽然连接方式可能不同，但在 Grafana OnCall 里的配置方式本质上是一样的。那我们来看看它怎么工作吧！

> **注：** 如果需要更完整的集成或双向同步，就需要额外逻辑和/或使用我们的 [OnCall API](https://grafana.com/docs/grafana-cloud/alerting-and-irm/oncall/oncall-api-reference/?pg=blog&plcmt=body-txt)。

## 如何把 Grafana OnCall 与 Mattermost 集成

Mattermost 是一个流行的、灵活的开源消息服务，支持多种集成，你可以自托管，也可以使用云服务。本次集成的计划是：创建一个 bot，把 alert group 详情发到 Mattermost 的某个频道，并让这些 alert group 的状态与信息保持最新。

首先，我们创建 [bot 账号](https://developers.mattermost.com/integrate/reference/bot-accounts/)以便用它的访问 token 访问 [Mattermost API](https://api.mattermost.com/)：

> **注：** 你可能需要给它设置 System Admin 角色，允许该 bot 更新消息。更多信息见[这个 Mattermost FAQ](https://developers.mattermost.com/integrate/reference/bot-accounts/#can-bot-accounts-edit-messages-through-the-restful-api)。

创建后你会得到一个 token，请把它随身记好。

接着，把这个 bot 用户加入你希望接收通知的频道，并从该频道的信息视图取得 channel ID。点击频道名下拉菜单，你会看到「View Info」选项。

到这里，你应该已经有了 token（可用来[认证](https://api.mattermost.com/#tag/authentication)）和 channel ID，可以以该 bot 的身份调用 Mattermost API，在指定频道里发消息。用下面这条 `curl` 命令测试我们之后要在 Grafana OnCall 里使用的流程：

```bash
$ curl -i -X POST -H 'Content-Type: application/json' -d '{"channel_id":"eorfq3i1zj89jg7pqpzpyp8rxh", "message":"This is a message from a bot", "props":{"attachments": [{"pretext": "Look some text","text": "This is text"}]}}' -H 'Authorization: Bearer qwd4k954qjyx3euumnbnqfa6wo' http://localhost:8065/api/v4/posts
```

它应返回类似如下的输出：

```text
HTTP/1.1 201 Created
Content-Type: application/json
Permissions-Policy:
Referrer-Policy: no-referrer
Vary: Accept-Encoding
X-Content-Type-Options: nosniff
X-Request-Id: mdubxdeqffffpxkcbu65fxaino
X-Version-Id: 7.9.0.7.9.0.7f5ade118b6f3cf753675a3fdfaa6d40.false
Date: Tue, 16 Apr 2024 17:11:46 GMT
Content-Length: 725

{"id":"kxi7owmor3y9proo5rkef64our","create_at":1713287506329,"update_at":1713287506329,"edit_at":0,"delete_at":0,"is_pinned":false,"user_id":"rks6to6tz7n19etm6oboe9s9zh","channel_id":"eorfq3i1zj89jg7pqpzpyp8rxh","root_id":"","original_id":"","message":"This is a message from a bot","type":"","props":{"attachments":[{"id":0,"fallback":"","color":"","pretext":"Look some text","author_name":"","author_link":"","author_icon":"","title":"","title_link":"","text":"This is text","fields":null,"image_url":"","thumb_url":"","footer":"","footer_icon":"","ts":null}],"from_bot":"true"},"hashtags":"","pending_post_id":"","reply_count":0,"last_reply_at":0,"participants":null,"metadata":{"embeds":[{"type":"message_attachment"}]}}
```

发出上面的请求后，你的 Mattermost 频道里应该会出现类似下图的消息，确认凭据与 channel ID 都没问题，可以正常使用 API。

回到我们用 webhook 创建 Grafana OnCall 集成方案的目标，我们这个用例关心以下 Mattermost API endpoint（仅作参考）：

- [Create a post](https://api.mattermost.com/#tag/posts/operation/CreatePost)，用于发布新的 alert group 通知
- [Update a post](https://api.mattermost.com/#tag/posts/operation/UpdatePost)，在 alert group 更新时更新此前已发送的通知

### 如何把 Grafana OnCall 连接到 Mattermost

在 Grafana OnCall 中，我们需要配置两个 webhook：一个在 alert group 创建时发布通知（使用「create a post」endpoint），另一个在 alert group 状态变化时更新那条通知（使用「update a post」endpoint）。

先来配置 `Alert Group Created` webhook。

下面是各字段需要填写的内容：

- **Name:** mattermost-new
- **Enabled:** True
- **Trigger type:** Alert group created
- **HTTP method:** POST
- **Webhook URL:** <http://localhost:8065/api/v4/posts>
- **Authorization header:** Bearer [your token]
- **Forward all:** False
- **Data:**

```json
{
  "channel_id": "eorfq3i1zj89jg7pqpzpyp8rxh",
  "message": ":large_orange_circle::large_green_circle::white_circle::red_circle: **{{ alert_group.title }}**\n*{{ alert_group.state }}*\n{{ alert_payload.message }}\n*{{ integration.name }}*\n\n**Acknowledged by: {{ user.username }}****Resolved by: {{ user.username }}****Silenced by: {{ user.username }} (until {{ event.until }})**\n\n[View in Grafana OnCall]({{ alert_group.permalinks.web }})"
}
```

要更新一条已发送的通知，你需要拿到原始消息的 ID。这个 ID 会包含在刚才创建的 webhook 被触发后的响应里。Grafana OnCall 的 webhook 会保留与某个 alert group 关联的历史响应记录，因此我们可以在更新用的 webhook 中[引用](https://grafana.com/docs/oncall/latest/configure/outgoing-webhooks/?pg=blog&plcmt=body-txt#using-response-data)这些信息。

然后，我们可以用模板表达式 `{{ responses.WHK9SLCGJBPZK5.id }}` 引用前一次响应的 `id` 字段——它来自 ID 为 `WHK9SLCGJBPZK5` 的 webhook（即 `mattermost-new`），且对应同一个触发状态变化的 alert group。（你可以在 webhook 列表 UI 中取得这个 ID，见下。）

下面就配置 `Alert Group Status Change` webhook。以下是配置该 webhook 需要填写的信息：

- **Name:** mattermost-update
- **Enabled:** True
- **Trigger type:** Alert group status change
- **HTTP method:** PUT
- **Webhook URL:**（*请换成你自己的 mattermost-new webhook ID*）<http://localhost:8065/api/v4/posts/>{{ responses.WHK9SLCGJBPZK5.id }}
- **Authorization header:** Bearer [your token]
- **Forward all:** False
- **Data:**（*请换成你自己的 mattermost-new webhook ID*）

```json
{
  "id": "{{ responses.WHK9SLCGJBPZK5.id }}",
  "message": ":large_orange_circle::large_green_circle::white_circle::red_circle: **{{ alert_group.title }}**\n*{{ alert_group.state }}*\n{{ alert_payload.message }}\n*{{ integration.name }}*\n\n**Acknowledged by: {{ user.username }}****Resolved by: {{ user.username }}****Silenced by: {{ user.username }} (until {{ event.until }})**\n\n[View in Grafana OnCall]({{ alert_group.permalinks.web }})"
}
```

就这样！如果你发送一条 [demo 告警](https://grafana.com/docs/oncall/latest/set-up/get-started/?pg=blog&plcmt=body-txt#send-a-demo-alert)，你应该会收到类似这样的通知；经过 acknowledge 之后，它会被更新为已确认状态。

> **注：** 由于我们没有设置任何用于过滤的[集成](https://grafana.com/docs/oncall/latest/configure/outgoing-webhooks/?pg=blog&plcmt=body-txt#integrations)，webhook 会对你 stack 中的每个 alert group 触发。

## 如何把 Grafana OnCall 与 Discord 集成

Discord 是一个即时消息与 VoIP 社交平台，支持语音通话、视频通话、文本消息以及媒体与文件。本次集成的计划同样是：创建一个 bot，把 alert group 详情发到某个频道，并让这些 alert group 的状态与信息保持最新。

在这个例子里，我们用 [Discord webhook](https://support.discord.com/hc/en-us/articles/228383668-Intro-to-Webhooks) 来实现通知：

通过一个 webhook URL 我们可以做[多种操作](https://discord.com/developers/docs/resources/webhook)。对我们来说关心的是：

- [Creating a message](https://discord.com/developers/docs/resources/webhook#execute-webhook)，用于发布新的 alert group 通知
- [Editing a message](https://discord.com/developers/docs/resources/webhook#edit-webhook-message)，在 alert group 更新时更新此前已发送的通知

注意：创建消息时需要设置 `?wait=true` 查询参数，才能拿到包含所创建消息信息的响应，而后面更新那条消息时正需要它。

### 如何把 Grafana OnCall 连接到 Discord

与 Mattermost 的做法类似，我们需要按照所对接 API 的规范创建 Grafana OnCall webhook。

以下是各字段需要填写的内容：

- **Name:** discord-new
- **Enabled:** True
- **Trigger type:** Alert group created
- **HTTP method:** POST
- **Webhook URL:** [your Discord webhook URL]?wait=true
- **Forward all:** False
- **Data:**

```json
{
  "content": ":orange_circle::green_circle::white_circle::red_circle: **{{ alert_group.title }}**\n*{{ alert_group.state }}*\n{{ alert_payload.message }}\n*{{ integration.name }}*\n\n**Acknowledged by: {{ user.username }}****Resolved by: {{ user.username }}****Silenced by: {{ user.username }} (until {{ event.until }})**\n\n[View in Grafana OnCall]({{ alert_group.permalinks.web }})"
}
```

对于更新用的 webhook，我们在 URL 路径里使用上一次 `discord-new` 响应中的消息 `id`：

- **Name:** discord-update
- **Enabled:** True
- **Trigger type:** Alert group status change
- **HTTP method:** PATCH
- **Webhook URL:**（*请换成你自己的 discord-new webhook ID*）[your Discord webhook URL]/messages/{{ responses.WH5PXWNJ7MT9Y5.id }}
- **Forward all:** False
- **Data:**

```json
{
  "content": ":orange_circle::green_circle::white_circle::red_circle: **{{ alert_group.title }}**\n*{{ alert_group.state }}*\n{{ alert_payload.message }}\n*{{ integration.name }}*\n\n**Acknowledged by: {{ user.username }}****Resolved by: {{ user.username }}****Silenced by: {{ user.username }} (until {{ event.until }})**\n\n[View in Grafana OnCall]({{ alert_group.permalinks.web }})"
}
```

我们触发一条 [demo 告警](https://grafana.com/docs/oncall/latest/set-up/get-started/?pg=grafana-oncall-connect-to-discord-mattermost-and-more-with-webhooks&plcmt=in-text#send-a-demo-alert)，看看通知长什么样；随后 acknowledge 时它会被更新。

下图示意这套「一个创建、一个更新」的单向同步链路：

```
   Grafana OnCall                          Mattermost / Discord
   ┌────────────────────┐                  ┌──────────────────────────┐
   │ Alert group 事件   │                  │                          │
   └─────────┬──────────┘                  │                          │
             │                             │                          │
   ┌─────────▼──────────┐  POST (create)   │  ┌────────────────────┐  │
   │ webhook: *-new     │─────────────────▶│  │ 频道中的通知消息   │  │
   │ trigger=created    │   返回 message id│  └─────────┬──────────┘  │
   └────────────────────┘                  │            │             │
             │                             │            │             │
             │ 记录响应 responses.<ID>.id  │            │             │
   ┌─────────▼──────────┐  PUT/PATCH(edit) │            │             │
   │ webhook: *-update  │─────────────────▶│  ┌─────────▼──────────┐  │
   │ trigger=status chg │  引用上一步 id   │  │ 同一条消息被更新   │  │
   └────────────────────┘                  │  └────────────────────┘  │
                                           └──────────────────────────┘

   关键：更新接口需要"原消息 id"，来自创建接口的响应
```

## 用代码方式配置 webhook

作为额外赠送，我写了几个脚本，用 Grafana OnCall API 创建/更新 OnCall webhook。（我们提过有 API 很有用吧？）这些脚本让反复迭代[通知模板](https://grafana.com/docs/oncall/latest/configure/jinja2-templating/?pg=grafana-oncall-connect-to-discord-mattermost-and-more-with-webhooks&plcmt=in-text)直到得到期望输出变得更简单。你也可以用 [Terraform](https://registry.terraform.io/providers/grafana/grafana/latest/docs/resources/oncall_outgoing_webhook) 做类似的配置。

- [Mattermost 脚本](https://gist.github.com/matiasb/69e8c41e4418ed30ab672b940cf9800b)
- [Discord 脚本](https://gist.github.com/matiasb/957e04bbe42ddee1f7a32e4b4d5d10f0)

## 更进一步

对 [Microsoft Teams](https://github.com/grafana/oncall/issues/2683) 或 [Google Chat](https://github.com/grafana/oncall/issues/298) 等其他 ChatOps 服务，采用类似的思路应该也是可行的。如果你试过，请告诉我们！

另一项值得探索的增强，是按 [OnCall 排班表](https://grafana.com/docs/oncall/latest/manage/on-call-schedules/?pg=grafana-oncall-connect-to-discord-mattermost-and-more-with-webhooks&plcmt=in-text)通知指定用户。这或许可以通过 [Escalation Step](https://grafana.com/docs/oncall/latest/configure/outgoing-webhooks/?pg=grafana-oncall-connect-to-discord-mattermost-and-more-with-webhooks&plcmt=in-text#escalation-step) webhook 结合 `users_to_notify` 字段的信息来实现。

此外，更完整的 Mattermost 与 Discord 集成也在我们的关注范围内，我们很乐意帮助任何愿意[贡献](https://github.com/grafana/oncall/issues/96)推进此事的人。欢迎在我们的 [Community Slack](https://grafana.slack.com/archives/C02LSUUSE2G) 联系我们。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：这里的关键设计是「以响应为状态」。webhook 本身是无状态的，但 OnCall 会把每次触发的外部响应（例如 Mattermost 返回的 post `id`、Discord 返回的消息 `id`）按 webhook ID 存档，供后续模板通过 `{{ responses.<WEBHOOK_ID>.<field> }}` 引用。于是「发消息 + 改消息」这两次独立调用就被串成了一条有状态的链路，而不需要你自己维护一张 ID 映射表。

---

## 总结

**关键结论**

- Webhook URL: <http://localhost:8065/api/v4/posts
- Create a post，用于发布新的 alert group 通知
- 去年，Grafana OnCall 扩展了它的 webhook 支持，以支持更复杂的配置，在 alert group 事件发生时与其他服务交互时提供更大灵活性

**行文脉络**

- 如何把 Grafana OnCall 与 Mattermost 集成
- 如何把 Grafana OnCall 与 Discord 集成
- 用代码方式配置 webhook
- 更进一步

*（本段由正文结构与核心要点自动整理。）*
