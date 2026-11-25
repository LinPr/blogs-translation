# Grafana OnCall 短信与电话路由指南

> 原文标题：A guide to Grafana OnCall SMS and call routing
> 原文链接：https://grafana.com/blog/a-guide-to-grafana-oncall-sms-and-call-routing/
> 发布日期：2024-06-11

---


## 核心要点

- 1. 在 Grafana 中，导航到 Alerts & IRM - OnCall - Integrations
- 2. 点击 + New Integration
- 3. 选择 "Webhook (Generic)" 作为集成类型
- 4. 为集成填写名称与描述，并指定一个团队（可选）
- 5. 现在你会进入该集成的页面

## 导读

许多组织的事故响应配置，需要能通过拨打电话或向某个电话号码发送消息来呼叫值班人员。本指南中，你将学习如何用 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=blog&plcmt=body-txt) 配置这样一套系统。（全文分 4 个小节展开。）

---

从实用角度出发，我们会搭配 Twilio，同样的基本流程应该也适用于其他平台。我们先搭一个基础配置：用 Twilio 中的一个电话号码，向 Grafana OnCall 中的 webhook 集成发起呼叫与发送短信。然后，我们会增加一条 route 与一条 escalation chain，演示如何把来自短信与语音通话的不同告警分发到不同的 escalation chain。开始吧。

## 前置条件

要在你自己的系统中落地本指南的步骤，你需要能访问以下内容：

- **Grafana Cloud。** 如果你还没有，可以今天注册一个[永久免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
- **Grafana OnCall**，我们的值班管理系统。想了解更多，请查看 [Grafana OnCall 入门](https://grafana.com/docs/oncall/latest/set-up/get-started/?pg=blog&plcmt=body-txt)文档。
- 你还需要有一个具备管理员权限、并配置了通知设置的 Grafana OnCall 用户。
- **Twilio**。你可以[在这里](https://www.twilio.com/try-twilio)注册账号。

## 基础配置

首先，我们会在 Twilio 中配置一个电话号码，并在 Grafana OnCall 中配置一个集成，使我们能接收发往该号码的短信或电话所产生的告警。随后我们会逐步扩展这套配置。

下图示意整体数据流：

```
  手机 / 电话
      │  SMS 或语音通话
      ▼
  ┌─────────────────────┐
  │ Twilio 电话号码     │
  └──────────┬──────────┘
             │ 触发 Studio Flow
             ▼
  ┌─────────────────────────────┐
  │ Twilio Studio Flow          │
  │  • 采集短信正文 / 语音转文本│
  │  • HTTP POST → JSON payload │
  └──────────┬──────────────────┘
             │ webhook
             ▼
  ┌─────────────────────────────┐
  │ Grafana OnCall 集成         │
  │  routes（Jinja2 匹配）      │
  │    └─▶ escalation chain     │
  │          └─▶ Notify users   │
  └─────────────────────────────┘
```

### Grafana OnCall 配置

再次强调，请确保已创建具备管理员权限的 Grafana OnCall 用户账号，并为该用户配置了一些通知设置，以便过程中随时测试功能。如果需要先完成这些设置，请参阅 [Grafana OnCall 文档](https://grafana.com/docs/oncall/latest/?pg=a-guide-to-grafana-oncall-sms-and-call-routing&plcmt=in-text)。

#### 设置你的集成

Grafana OnCall 中的集成是一个接收告警的端点，它把告警连接到 route 与 escalation chain。这里我们会使用一个可以接受任意 payload 的通用 webhook 集成。之后，我们可以自定义 Grafana OnCall 中如何处理这个 payload。先来创建集成：

1. 在 Grafana 中，导航到 **Alerts & IRM** -> **OnCall** -> **Integrations**。
2. 点击 **+ New Integration**。
3. 选择 "Webhook (Generic)" 作为集成类型。
4. 为集成填写名称与描述，并指定一个团队（可选）。
5. 现在你会进入该集成的页面。记下其中的 URL，这就是我们将用来从 Twilio 向该集成发送告警的地址。

#### 设置 escalation chain

escalation chain 让我们可以定义一系列步骤，在收到告警后处理通知及其他动作。这里我们会创建用于测试的最简单 escalation chain：直接通知你本人。之后可以再定制，与 on-call schedule 或其他动作对接。创建 escalation chain：

1. 在 Grafana 中，导航到 **Alerts & IRM** -> **OnCall** -> **Escalation chains**。
2. 点击 **+ New Escalation chain**。
3. 为 escalation chain 命名，并点击 **Create Escalation Chain**。
4. 作为升级的第一步，选择 "Notify users" 并把你自己选为接收者。
5. 之后，你可以按需定制[escalation chain](https://grafana.com/docs/oncall/latest/configure/escalation-chains-and-routes/?pg=a-guide-to-grafana-oncall-sms-and-call-routing&plcmt=in-text)。

#### 连接 escalation chain 并测试

在开始配置 Twilio 之前，先把 escalation chain 接到集成上，并测试配置是否正常工作。

1. 回到我们之前创建的 webhook 集成。
2. 在 "Integrations" 列表中，点击你刚才创建的集成名称，进入集成详情。
3. 在 "Routes" 区域，展开 "Default" route 的部分。
4. 在 default route 的第三步，用下拉框选择你创建的 escalation chain。
5. 点击屏幕右上角的 **Send demo** 告警按钮。
6. 你应该会通过为你配置的通知方式收到一条通知。
7. 把你的 demo 告警 resolve 掉。

现在转到 Twilio，配置集成的另一端。

### Twilio 配置

我们会配置一个电话号码，以及若干 [Studio](https://www.twilio.com/docs/studio) flow——Twilio 在收到电话或短信时会触发这些 flow。这些 Studio flow 用来把信息作为告警发送到 Grafana OnCall。

#### 设置 Studio flow

我们会设置一个 Studio flow 来处理短信与电话。两者的目标都是采集告警信息，并以我们能使用的格式发送到 Grafana OnCall。

1. 在 "Develop" 标签页，导航到 **Studio** -> **Flows**。（如果看不到 "Studio"，选择 **Explore Products**，在 "Developer Tools" 区域下选 **Studio**。另外可以把它 pin 住，方便以后访问。）
2. 在 Studio -> Flows 页面点击 **Create new Flow**。
3. 输入 flow 名称并点击 **Next**。
4. 选择 "Import from JSON"，点击 **Next**。
5. 把下面的 JSON 粘贴到对话框中，并把第 54 行与第 156 行的 `<YOUR_INTEGRATION_URL>` 替换为我们在 Grafana OnCall 中创建的 webhook 集成 URL，然后点击 **Next**。
6. 导入后你应该看到类似这样的界面。

这个 flow 有两条路径。第一条接收短信，并把其内容转发到我们创建的 Grafana OnCall webhook 集成。消息内容会作为 message 字段传入，同时附带发送消息的电话号码。向 Grafana OnCall 发出请求后，无论成功还是失败，都会把结果回传给发送者。

语音通话路径类似——主叫方描述告警，该描述会被转成文本并发送到 Grafana OnCall 的集成。

1. 现在点击 **Publish**，让该 flow 可以被连接到电话号码。

#### 购买电话号码

在 Twilio 控制台中，我们需要配置一个电话号码，用来接收来电与短信，并转发到 Grafana OnCall。

1. 在 "Develop" 标签页导航到 **# Phone Numbers** -> **Manage** -> **Buy a number**。（如果看不到 "#Phone Numbers"，选择 **Explore Products**，在 "Super Network" 区域下选 **Phone Numbers**；同样可以 pin 住方便以后访问。）
2. 在 "Buy a Number" 页面，用你想要的国家代码搜索号码，选中一个并点击 **Buy**。
3. 视国家或地区而定，你可能需要填写一些额外信息（地址、联系人等）。
4. 购买完成后，号码会出现在 "Active Numbers" 中。

#### 配置电话号码

这里我们要把电话号码与刚才创建的 flow 关联起来。

1. 在 "Develop" 标签页导航到 **# Phone Numbers** -> **Manage** -> **Active Numbers**。
2. 从列表中选择已购买的号码。
3. 在 "Voice Configuration" 区域，用 "A call comes in" 下拉框选择 "Studio Flow"，并把 flow 设为我们创建的 flow。
4. 在 "Messaging Configuration" 区域，用 "A message comes in" 下拉框选择 "Studio Flow"，并把 flow 设为我们创建的 flow。
5. 点击 **Save configuration**。

### 测试与排查

首先我们用短信发送一条告警来测试配置。

1. 用你的手机向我们在 Twilio 购买的号码发送一条短信。
2. 你应该会收到一条回复："Alert sent successfully"。
3. 稍后你应该会通过为你的用户配置的方式收到 Grafana OnCall 发来的通知。

- 如果你没有收到 "Alert sent successfully" 消息，那你应该会收到一条带状态码的消息。请检查 flow 中配置的 URL 是否正确。
- 检查该号码的 "A message comes in" 是否配置正确。
- 在 **Studio** -> **Flows** 中，你可以在 flow 右侧菜单中查看 "Execution Logs to troubleshoot"。
- 如果你在 Grafana OnCall 中没有收到通知，检查 alert group 是否已创建。在 alert group 中可以查看 escalation log，了解发生了什么。

接下来测试通过拨打电话发送告警。

1. 用你的手机拨打我们在 Twilio 购买的号码。
2. 你应该会听到一段提示，让你描述告警并按 **#**。
3. 接着你应该会听到告警发送成功的提示。
4. 稍后你应该会通过为你的用户配置的方式收到 Grafana OnCall 发来的通知。

排查时，按上一节中相同的步骤进行。

#### 基础配置完成

现在我们有了一个基础配置，可以通过短信或语音通话把告警发送到 Grafana OnCall。接下来，我们在此基础上增加把告警路由到不同 escalation chain 的能力。

## 增加 route

本节中，我们会设置一组选项，以便选择想把告警发到哪条 route，并在 Grafana OnCall 中正确路由。为在 Grafana OnCall 中做到这点，我们会再建一条 route 与一条 escalation chain，并把二者都挂到该集成上。然后我们会扩展 Twilio 中的 Studio flow，把选项呈现给主叫方。这套配置可以很容易地扩展以支持更多 route。

### Grafana OnCall 配置

#### 增加另一条 escalation chain

1. 在 Grafana 中，导航到 **Alerts & IRM** -> **OnCall** -> **Escalation chains**。
2. 点击 **+ New Escalation chain**。
3. 为 escalation chain 命名，并点击 **Create Escalation Chain**。
4. 作为升级的第一步，选择 "Notify users" 并把你自己选为接收者。你可以选 "Important" 而不是 "Default"，以便与上一条区分开。
5. 之后你可以按需定制 [escalation chain](https://grafana.com/docs/oncall/latest/configure/escalation-chains-and-routes/?pg=blog&plcmt=body-txt)。

#### 增加一条 route

route 是集成的一部分。route 是按顺序匹配的规则，用 Jinja2 定义。第一条求值为 `true` 的规则就是该入库告警 payload 选中的 route。我们把之前创建的 escalation chain 保留为 default route，并新增一条 route 挂上我们新建的 escalation chain。

1. 回到我们创建的 webhook 集成。
2. 点击名称选择该集成。
3. 点击 **Add Route** 按钮。
4. 在 route 的第一步，点击 **Edit template** 按钮打开模板编辑器。
5. 输入 `{{ "abc" in payload.target.lower()}}` 作为模板并点击 Save。这个模板意味着：如果 Twilio 发来的告警 payload 含有 target 字段且值为 "abc"，就会选中这条 route。之后可以定制它，更好地表达你想如何路由告警的逻辑（团队、服务、区域等）。
6. 在 route 的第三步，从下拉框中选择上一步创建的 escalation chain。

现在我们就具备了让 Grafana OnCall 根据 Twilio payload 内容把告警发送到不同 escalation chain 的能力。

下图示意带 route 匹配的分发流程：

```
  Twilio Studio Flow
        │ POST {from, message, target}
        ▼
  ┌──────────────────────────────────┐
  │ Grafana OnCall 集成              │
  │                                  │
  │  Route 1: "abc" in target.lower()│──true──▶ Escalation chain A
  │      │ false                     │          (Important)
  │      ▼                           │
  │  Route 2: Default                │─────────▶ Escalation chain B
  │                                  │          (Default)
  └──────────────────────────────────┘

  规则按顺序求值，第一条为 true 的 route 生效
```

### Twilio 配置

#### 增加另一个 Studio flow

这里我们需要一个比「基础配置」一节中更复杂的 Studio flow。

1. 在 "Develop" 标签页，导航到 **Studio** -> **Flows**。（如果看不到 Studio，选择 **Explore Products**，在 "Developer Tools" 区域下选 **Studio**；同样可以 pin 住方便以后访问。）
2. 在 **Studio** -> **Flows** 页面点击 Create new Flow。
3. 输入 flow 名称并点击 **Next**。
4. 选择 "Import from JSON"，点击 **Next**。
5. 把下面的 JSON 粘贴到对话框中，并把第 54 行与第 156 行的 `<YOUR_INTEGRATION_URL>` 替换为我们在 Grafana OnCall 中创建的 webhook 集成 URL，然后点击 **Next**。

```json
{
	"description": "Added Routes SMS and Call escalation",
	"states": [
		{
			"name": "Trigger",
			"type": "trigger",
			"transitions": [
				{
					"next": "sms_select_target",
					"event": "incomingMessage"
				},
				{
					"next": "call_select_target",
					"event": "incomingCall"
				},
				{
					"event": "incomingConversationMessage"
				},
				{
					"event": "incomingRequest"
				},
				{
					"event": "incomingParent"
				}
			],
			"properties": {
				"offset": {
					"x": 80,
					"y": -200
				}
			}
		},
		{
			"name": "send_alert_from_sms",
			"type": "make-http-request",
			"transitions": [
				{
					"next": "send_alert_from_sms_success",
					"event": "success"
				},
				{
					"next": "send_alert_from_sms_fail",
					"event": "failed"
				}
			],
			"properties": {
				"offset": {
					"x": -370,
					"y": 500
				},
				"method": "POST",
				"content_type": "application/json;charset=utf-8",
				"body": "{\"from\":\"{{trigger.message.From}}\",\"message\":\"{{trigger.message.Body}}\",\"target\":\"{{widgets.sms_select_target.inbound.Body}}\"}",
				"url": "<YOUR_INTEGRATION_URL>"
			}
		},
		{
			"name": "send_alert_from_sms_success",
			"type": "send-message",
			"transitions": [
				{
					"event": "sent"
				},
				{
					"event": "failed"
				}
			],
			"properties": {
				"offset": {
					"x": -700,
					"y": 780
				},
				"service": "{{trigger.message.InstanceSid}}",
				"channel": "{{trigger.message.ChannelSid}}",
				"from": "{{flow.channel.address}}",
				"message_type": "custom",
				"to": "{{contact.channel.address}}",
				"body": "Alert sent successfully"
			}
		},
		{
			"name": "send_alert_from_sms_fail",
			"type": "send-message",
			"transitions": [
				{
					"event": "sent"
				},
				{
					"event": "failed"
				}
			],
			"properties": {
				"offset": {
					"x": -340,
					"y": 780
				},
				"service": "{{trigger.message.InstanceSid}}",
				"channel": "{{trigger.message.ChannelSid}}",
				"from": "{{flow.channel.address}}",
				"message_type": "custom",
				"to": "{{contact.channel.address}}",
				"body": "Failed to send alert: Status({{widgets.send_escalation.status_code}})"
			}
		},
		{
			"name": "describe_alert_from_call",
			"type": "gather-input-on-call",
			"transitions": [
				{
					"event": "keypress"
				},
				{
					"next": "send_alert_from_call",
					"event": "speech"
				},
				{
					"event": "timeout"
				}
			],
			"properties": {
				"speech_timeout": "auto",
				"offset": {
					"x": 350,
					"y": 310
				},
				"loop": 1,
				"finish_on_key": "#",
				"say": "Describe the alert to send. Press pound when finished.",
				"stop_gather": true,
				"gather_language": "en",
				"profanity_filter": "true",
				"timeout": 60
			}
		},
		{
			"name": "send_alert_from_call",
			"type": "make-http-request",
			"transitions": [
				{
					"next": "send_alert_from_call_success",
					"event": "success"
				},
				{
					"next": "send_alert_from_call_fail",
					"event": "failed"
				}
			],
			"properties": {
				"offset": {
					"x": 350,
					"y": 580
				},
				"method": "POST",
				"content_type": "application/json;charset=utf-8",
				"body": "{\"from\":\"{{trigger.call.From}}\", \"message\":\"{{widgets.describe_alert_from_call.SpeechResult}} \",\"target\":\"{{widgets.call_set_target.target}}\"}",
				"url": "<YOUR_INTEGRATION_URL>"
			}
		},
		{
			"name": "send_alert_from_call_success",
			"type": "say-play",
			"transitions": [
				{
					"event": "audioComplete"
				}
			],
			"properties": {
				"offset": {
					"x": 200,
					"y": 950
				},
				"loop": 1,
				"say": "Alert sent successfully"
			}
		},
		{
			"name": "send_alert_from_call_fail",
			"type": "say-play",
			"transitions": [
				{
					"event": "audioComplete"
				}
			],
			"properties": {
				"offset": {
					"x": 630,
					"y": 950
				},
				"loop": 1,
				"say": "Failed to send alert: Status   ({{widgets.send_alert_from_call.status_code}})"
			}
		},
		{
			"name": "sms_select_target",
			"type": "send-and-wait-for-reply",
			"transitions": [
				{
					"next": "sms_validate_target",
					"event": "incomingMessage"
				},
				{
					"next": "sms_select_target_timeout",
					"event": "timeout"
				},
				{
					"event": "deliveryFailure"
				}
			],
			"properties": {
				"offset": {
					"x": -330,
					"y": -50
				},
				"service": "{{trigger.message.InstanceSid}}",
				"channel": "{{trigger.message.ChannelSid}}",
				"from": "{{flow.channel.address}}",
				"message_type": "custom",
				"body": "Which target do you want to send the alert to?\nabc \ndefault",
				"timeout": "300"
			}
		},
		{
			"name": "sms_select_target_timeout",
			"type": "send-message",
			"transitions": [
				{
					"event": "sent"
				},
				{
					"event": "failed"
				}
			],
			"properties": {
				"offset": {
					"x": -80,
					"y": 210
				},
				"service": "{{trigger.message.InstanceSid}}",
				"channel": "{{trigger.message.ChannelSid}}",
				"from": "{{flow.channel.address}}",
				"message_type": "custom",
				"to": "{{contact.channel.address}}",
				"body": "Target select timed out, send the alert again to start over."
			}
		},
		{
			"name": "sms_validate_target",
			"type": "split-based-on",
			"transitions": [
				{
					"next": "sms_validate_target_fail",
					"event": "noMatch"
				},
				{
					"next": "send_alert_from_sms",
					"event": "match",
					"conditions": [
						{
							"friendly_name": "If value equal_to abc",
							"arguments": [
								"{{widgets.sms_select_target.inbound.Body}}"
							],
							"type": "matches_any_of",
							"value": "abc,default"
						}
					]
				}
			],
			"properties": {
				"input": "{{widgets.sms_select_target.inbound.Body}}",
				"offset": {
					"x": -590,
					"y": 210
				}
			}
		},
		{
			"name": "sms_validate_target_fail",
			"type": "send-message",
			"transitions": [
				{
					"event": "sent"
				},
				{
					"event": "failed"
				}
			],
			"properties": {
				"offset": {
					"x": -700,
					"y": 500
				},
				"service": "{{trigger.message.InstanceSid}}",
				"channel": "{{trigger.message.ChannelSid}}",
				"from": "{{flow.channel.address}}",
				"message_type": "custom",
				"to": "{{contact.channel.address}}",
				"body": "{{widgets.sms_select_target.inbound.Body}} is not a valid target."
			}
		},
		{
			"name": "call_select_target",
			"type": "gather-input-on-call",
			"transitions": [
				{
					"next": "call_select_validate",
					"event": "keypress"
				},
				{
					"event": "speech"
				},
				{
					"event": "timeout"
				}
			],
			"properties": {
				"number_of_digits": 1,
				"speech_timeout": "auto",
				"offset": {
					"x": 350,
					"y": 50
				},
				"loop": 1,
				"finish_on_key": "#",
				"say": "Which target do you want to send to? Press 1 for ABC. \nPress 2 for default.",
				"stop_gather": true,
				"gather_language": "en",
				"profanity_filter": "true",
				"timeout": 5
			}
		},
		{
			"name": "call_select_validate",
			"type": "split-based-on",
			"transitions": [
				{
					"next": "call_select_target",
					"event": "noMatch"
				},
				{
					"next": "call_set_target",
					"event": "match",
					"conditions": [
						{
							"friendly_name": "If value matches_any_of 1,2",
							"arguments": [
								"{{widgets.call_select_target.Digits}}"
							],
							"type": "matches_any_of",
							"value": "1,2"
						}
					]
				}
			],
			"properties": {
				"input": "{{widgets.call_select_target.Digits}}",
				"offset": {
					"x": 760,
					"y": 50
				}
			}
		},
		{
			"name": "call_set_target",
			"type": "set-variables",
			"transitions": [
				{
					"next": "describe_alert_from_call",
					"event": "next"
				}
			],
			"properties": {
				"variables": [
					{
						"value": "{% if widgets.call_select_target.Digits == \"1\" %}abc{% elsif widgets.call_select_target.Digits == \"2\" %}default{% endif %}",
						"key": "target"
					}
				],
				"offset": {
					"x": 760,
					"y": 300
				}
			}
		}
	],
	"initial_state": "Trigger",
	"flags": {
		"allow_concurrent_calls": true
	}
}
```

1. 导入后你应该看到类似这样的界面。

这里我们加入了若干步骤，提示用户决定把告警发到哪个 target，并加入校验步骤确保取值正确。

#### 重新配置电话号码

现在可以改变我们的电话号码使用哪个 flow 了。

1. 在 "Develop" 标签页导航到 **# Phone Numbers** -> **Manage** -> **Active Numbers**。
2. 从列表中选择已购买的号码。
3. 在 "Voice Configuration" 区域，用 "A call comes in" 下拉框选择 "Studio Flow"，并把 flow 设为我们新建的 flow。
4. 在 "Messaging Configuration" 区域，用 "A message comes in" 下拉框选择 "Studio Flow"，并把 flow 设为我们新建的 flow。
5. 点击 **Save configuration**。

### 测试与排查

测试与排查和前面一样的流程。走一遍短信与语音通话路径，验证你能收到 Grafana OnCall 发来的通知。

## 下一步

现在你已经把一切连通，可以进一步编辑与定制 Grafana OnCall 的 [route 与 escalation chain](https://grafana.com/docs/oncall/latest/configure/escalation-chains-and-routes/?pg=blog&plcmt=body-txt)。另外，利用 [Studio flow](https://www.twilio.com/docs/studio/user-guide) 的图形化编辑器，你可以修改短信与语音通话的处理方式。用这些工具，你可以让 Grafana OnCall 以符合团队结构的方式，把短信与语音通话作为告警来源向用户发送通知。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：这个方案的巧妙之处是把「路由逻辑」拆成两半：Twilio Studio Flow 只负责把结构化字段（`target`）塞进 payload，真正的路由决策留给 OnCall 的 Jinja2 route 规则。这样改路由不必碰 Twilio 的图形化 flow，改一次 OnCall 配置即可。另外注意 `{{ "abc" in payload.target.lower() }}` 里用了 `.lower()`——短信内容大小写不可控，先归一化再比较能避免漏匹配。

---

## 总结

**关键结论**

- 1. 在 Grafana 中，导航到 Alerts & IRM - OnCall - Integrations
- 2. 点击 + New Integration
- 3. 选择 "Webhook (Generic)" 作为集成类型

**行文脉络**

- 前置条件
- 基础配置
- 增加 route
- 下一步

*（本段由正文结构与核心要点自动整理。）*
