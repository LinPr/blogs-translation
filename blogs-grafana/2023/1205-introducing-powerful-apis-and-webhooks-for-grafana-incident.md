# Grafana Incident 推出强大的 API 与 webhook

> 原文标题：Introducing powerful APIs and webhooks for Grafana Incident
> 原文链接：https://grafana.com/blog/introducing-powerful-apis-and-webhooks-for-grafana-incident/
> 发布日期：2023-06-06

---


## 核心要点

- 4. 复制这个唯一的 webhook URL，第 4 步会用到
- 4. 把第 2 步中 OnCall 提供的 URL 填入 Target URL
- 3. 从选项列表中选择 Formatted webhook
- 2. 给集成取个好名字，例如 Incident {labelname} - OnCall routes
- 4. 使用下面的模板脚本：若指定标签出现在列表中则输出 True

## 导读

Grafana Incident 是 Grafana 的[强大事件响应工具](https://grafana.com/products/cloud/incident/?pg=blog&plcmt=body-txt)，开箱即带一系列集成，包括 Zoom 与 Google Meet 空间、GitHub 与 JIRA issue，甚至还有用于事后复盘的 Google Doc 模板。（全文分 6 个小节展开。）

---

然而每个团队都有独特的需求与工作流，你可能需要集成一些尚未列入我们路线图的系统，甚至想接入自家内部工具。正因如此，我们很高兴地宣布推出一整套 API 选项，让你几乎能与任何系统集成，从而精细调整工作流，把更多事件响应与管理（IRM）流程自动化。

> 💡 **译注**：要理解这三个能力的分工，抓一个方向性就行——**API 是「我主动去改」**（用代码调 Grafana Incident，读写 incident、任务、时间线）；**Outgoing webhook 是「Grafana 往外喊」**（incident 里发生事件时，主动 POST 到你的系统，例如 ServiceNow）；**Incoming webhook 是「外面往 Grafana 喊」**（第三方系统检测到问题时，调一个 URL 在 Grafana Incident 里开单）。三者组合起来，就能把任意第三方工具嵌进一条完整的事件生命周期链路。

下图示意三者的数据流向：

```
                       ┌──────────────────────────────┐
                       │      Grafana Incident        │
                       │  incident / 任务 / 时间线    │
                       └──┬───────────┬───────────┬───┘
                          │           │           │
        ①JSON/HTTP RPC    │           │ ②Outgoing │ ③Incoming
          API（双向读写）  │           │  webhook  │  webhook
                          ▼           ▼           ▼
                    ┌─────────┐ ┌───────────┐ ┌───────────┐
                    │ 你的脚本│ │ ServiceNow│ │OnCall 告警│
                    │ 自定义  │ │ JIRA /    │ │ 监控系统  │
                    │ 集成    │ │ Slack …   │ │           │
                    └─────────┘ └───────────┘ └───────────┘
                     「你去改」   「Incident 往外通知」「外面来开单」
```

三个方向各有用途：主动编排、对外同步、内部触发。

## API 与 Webhook 概览

我们的 API 与 webhook 旨在让工程团队把它们无缝集成进自己的工作流。可能性或许无穷无尽，但看几个具体示例会更有帮助。

这次更新覆盖了我们经常被问到的几个热门用例，包括如何使用：

- **JSON/HTTP RPC API**，对 incident、活动时间线、任务等进行底层编程控制
- **Outgoing webhook**，在特定事件发生时触发第三方系统中的工作流
- **Incoming webhook**，让你把在第三方系统中检测到的事件声明为一个 incident

在本文余下部分，我们会逐一走一遍使用 API 与 webhook 的具体示例。你可以今天就把这些示例用到自己的工作流里，也可以把它们当作实现自己特定需求的灵感。

## 用例 1：用 API 向 incident 发布一条更新

JSON/HTTP RPC API 提供底层编程控制，如果你要构建自定义集成或自动化复杂工作流，这非常理想。例如，你可以用 API 创建 incident、添加任务、更新活动时间线。

下面探讨一个真实世界的 API 使用示例。（你也可以直接跳到[文档了解这个 API](https://grafana.com/docs/grafana-cloud/incident/api/?pg=blog&plcmt=body-txt)，或者浏览[参考材料](https://grafana.com/docs/grafana-cloud/incident/api/reference/?pg=blog&plcmt=body-txt)。）

要以编程方式向某个 incident 发布消息，你可以写代码向 API 发起 HTTP POST 请求。

例如，使用 `curl` 命令，你可以在脚本里写出这样的代码：

```bash
curl “https://your-stack.grafana.net/api/plugins/grafana-incident-app/resources/api/v1/ActivityService.AddActivity” \
  --request POST \
  --header 'Content-Type: application/json; charset=utf-8' \
  --header 'Authorization: Bearer REDACTED（原文公开示例值，已省略）...' \
  --data '{
"incidentID":"incident-123",
"activityKind":"userNote",
"body":"Some interesting insights from a third-party system"
  }'
```

我们逐项解释这个命令：

- **curl** 是命令本身。
- URL 是你这个实例的 API 端点，其中包含 `ActivityService.AddActivity` 服务与方法。
- **–request POST** 表示发起 POST 请求。
- **–header** 参数设置 Content-Type 与 Authorization 头——Bearer 值应当来自你要使用的那个服务账号。
- **–data** 参数设置 JSON 请求体，这里是一个 [AddActivityRequest 对象](https://grafana.com/docs/grafana-cloud/incident/api/reference/json/?pg=blog&plcmt=body-txt#addactivityrequest)，其中指定了 `activityKind` 为 `userNote`、一个 markdown 正文，以及要追加该笔记的 incident ID。

curl 命令让你能轻松地把这类自动化加进脚本，但你也可以根据代码的运行位置，选择使用某一[官方客户端库](https://grafana.com/docs/grafana-cloud/incident/api/client-libraries/?pg=blog&plcmt=body-txt)来与该 API 交互。

## 用例 2：在 ServiceNow 中触发工作流

Outgoing webhook 可以配置为在特定事件发生时触发。例如，当 Grafana Incident 中声明了一个 incident 时，你可以触发其他系统中的工作流。这让你能自动化重复性任务，精简事件响应管理流程。

很多团队都需要让多种技术栈保持同步。我们的工具能干净地嵌入你现有的流程。举例来说，我们可能希望：每当 Grafana Incident 中声明一个 incident，就在 ServiceNow 中创建一个 incident。（你也可以通过文档了解更多，先从[配置 Outgoing Webhook](https://grafana.com/docs/grafana-cloud/incident/integrations/configure-outgoing-webhooks/?pg=introducing-powerful-apis-and-webhooks-for-grafana-incident&plcmt=in-text)开始。）

> *注：你必须是 Grafana Cloud 中的管理员才能配置 Outgoing Webhook。*

#### 第 1 步：在 ServiceNow 中创建 Scripted REST API

在 ServiceNow 的导航中查找 Scripted REST APIs。

更多信息请参阅 ServiceNow 关于创建 [Scripted REST APIs](https://developer.servicenow.com/dev.do#!/learn/learning-plans/tokyo/servicenow_application_developer/app_store_learnv2_rest_tokyo_creating_scripted_rest_apis) 的文档。

#### 第 2 步：为 Grafana Incident 创建一个新服务

创建一个名为 “Grafana Incident” 的新 Scripted REST Service。这个服务将在 ServiceNow 内部处理 webhook。

#### 第 3 步：添加一个 /create 资源

添加一个名为 “Incident Webhook” 的新 Scripted REST Resource。这个资源将处理来自 Grafana Incident 的 webhook 请求。

#### 第 4 步：在 Grafana Incident 中配置 Outgoing Webhook

> *注：只有 Grafana Cloud 中的管理员才能完成此步骤。*

在 Grafana Incident 的 Web 界面中，进入 **Integrations** 并选择 **Outgoing Webhook**。点击 **Install Integration**，然后用 **+ Run when an event fires** 按钮把它接到「incident 被声明时」。

**Target URL** 应当是 ServiceNow 中 `/create` 资源的绝对 URL。

#### 第 5 步：用 Explore REST API 开发并测试

使用 Explore REST API 功能来开发和测试你的 handler。你可以从 [Outgoing Webhook Payload 参考文档](https://grafana.com/docs/grafana-cloud/incident/api/reference/json/?pg=blog&plcmt=body-txt#outgoingwebhookpayload)中获取一个示例 JSON 负载。

要测试集成，可以声明一个演练（drill）incident：点击 **+ Drill**，或在聊天工具里输入 “`/incident drill something went wrong`”。

一个 incident 会被声明（演练与普通 incident 完全相同，只是默认在视图与报告中隐藏），Outgoing Webhook 会触发。你会在 ServiceNow 中看到这个事件，工作流的其余部分也就随之启动了。

## 用例 3：给 incident 加标签时触发升级

incident 上的标签可以是任意字符串，有些团队使用分组值（冒号前的类型名，格式为 `group:value`，例如 `team:loki` 或 `team:mimir`）来标明受影响的组件或涉及的团队。

借助 Outgoing Webhook，我们可以在某个特定标签被加到 incident 上时触发事件。

#### 第 1 步：创建标签

如果你还没有想用的标签，先创建一个。

1. 进入 **Incident > Settings**。
2. 点击 **+ Add new label**。
3. 输入名称。（提示：用全大写让它更醒目，因为它被使用时将触发升级。）

#### 第 2 步：在 OnCall 中创建 Webhook 集成

为了让 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=blog&plcmt=body-txt) 接收 webhook，你必须先启用它并拿到一个唯一 URL。

1. 进入 **OnCall > Integrations**。
2. 点击 **+ New integration to receive alerts**。
3. 从选项列表中选择 **Formatted webhook**。
4. 复制这个**唯一的 webhook URL**，第 4 步会用到。

#### 第 3 步：在 OnCall 中配置路由

当 webhook 发送到那个唯一 URL 时，我们希望它触发一条升级链（escalation chain）。

1. 点击 **Open escalation settings**。
2. 给集成取个好名字，例如 `Incident {labelname} -> OnCall routes`。
3. 点击 **+ Add Route** 创建一条新路由。
4. 使用下面的模板脚本：若指定标签出现在列表中则输出 `True`。记得把 `labelname` 替换成实际的标签字符串：

   ```
   True
   ```
5. 配置升级链，通知到相应的人。

#### 第 4 步：在 Incident 中配置 Outgoing Webhook

为触发升级，Incident 需要向 OnCall 发送 Outgoing Webhook。

1. 进入 **Incident > Integrations**。
2. 选择 **Outgoing Webhook**。
3. 使用 **+ Run when an event fires** 按钮，让 webhook 在 incident 被创建以及发生变化时都触发。
4. 把第 2 步中 OnCall 提供的 URL 填入 **Target URL**。

#### 第 5 步：通过声明演练来测试

演练 incident 触发 webhook 的方式与真实 incident 相同，因此可以用它来测试集成。

1. 进入 **Incident**。
2. 点击 **+ Drill** 启动一个新的演练 incident。
3. 用一个清晰的标题，例如 “testing labelname OnCall integration”。
4. 把配置好的标签加到 incident 上。
5. 观察 OnCall 中的升级链被触发。

## 更多用例

工程团队还能解决一系列其他用例，无论是部署在内部基础设施上，还是使用云函数。本节介绍其中一小部分。

#### incident 被声明时自动添加任务

使用 Grafana Incident API，在 incident 被声明的那一刻就创建新的任务清单，并把任务分派给团队成员。这有助于确保团队每个人都清楚解决这个 incident 需要做什么，也能避免任务被漏掉。

通过在 incident 声明时自动创建任务清单，你可以：

- 确保团队每个人都清楚解决该 incident 需要做什么，从而避免任务被漏掉。
- 通过自动化任务创建流程提升效率、缩短响应时间。
- 为团队成员提供一个「需要做什么」的框架，改善协作与沟通。

#### 如果 incident 被加上 security 标签，就呼叫安全团队

使用 Grafana Incident API，在 security 标签被加到 incident 上时自动通知安全团队。这有助于确保相关人员尽快被通知到，并及时处理潜在的安全问题。

通过在带 security 标签的 incident 被声明时自动通知安全团队，你可以：

- 确保安全团队迅速得知需要他们关注的 incident，从而把安全事件的影响降到最低。
- 通过加快通知流程、免除人工沟通，缩短潜在安全风险的响应时间。
- 通过跟踪哪些 incident 需要安全团队关注、他们多快被通知到，获得对事件响应流程更好的可见性。

#### 特定 OnCall 告警触发时自动声明 incident

使用 Grafana Incident 的 Incoming Webhooks 集成，在 Grafana OnCall 中某个特定告警触发时自动声明一个 incident。以这种方式自动化 incident 声明流程，你可以缩短「值得开单」的告警的 MTTD（平均检测时间）与 MTTR（平均解决时间）。把「是否要声明 incident」的决策负担从值班工程师肩上卸下来，你的团队就能更快、更有效地响应事件。

## 让这些能力来解决你的独特问题

你的团队有自己的工作流和独特的工具组合，这会让采用新工具变得费力。Grafana Incident 的 API 与 webhook 让你完整掌握事件管理流程，能够集成合适的工具，把那些苦活进一步自动化掉。

你可以现在就前往 [Grafana Incident API 文档](https://grafana.com/docs/grafana-cloud/incident/api/?pg=introducing-powerful-apis-and-webhooks-for-grafana-incident&plcmt=in-text)开始使用。如果有任何疑问或需要帮助，请通过 [Grafana Incident 社区 GitHub 仓库](https://github.com/grafana/incident-community)联系我们。

*Grafana Cloud 是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 4. 复制这个唯一的 webhook URL，第 4 步会用到
- 4. 把第 2 步中 OnCall 提供的 URL 填入 Target URL
- 3. 从选项列表中选择 Formatted webhook

**行文脉络**

- API 与 Webhook 概览
- 用例 1：用 API 向 incident 发布一条更新
- 用例 2：在 ServiceNow 中触发工作流
- 用例 3：给 incident 加标签时触发升级
- 更多用例
- 让这些能力来解决你的独特问题

*（本段由正文结构与核心要点自动整理。）*
