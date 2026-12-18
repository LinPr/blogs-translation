# 如何集成 Grafana Alerting 与 Telegram

> 原文标题：How to integrate Grafana Alerting and Telegram
> 原文链接：https://grafana.com/blog/how-to-integrate-grafana-alerting-and-telegram/
> 发布日期：2023-12-29

---


## 核心要点

- 5. 按照提示操作（给你的 bot 起一个以 bot 或 \\\_bot\\ 结尾的名字） 6. 完成！
- 1. 在 Telegram 应用中，打开一个群或新建一个群 2. 搜索并把你的 bot 加入该群 3. 现在 bot 已加入群，我们通过发送一条以「/」开头的测试消息来与它交互
- %3Aquality(90)%2F&w=3840&q=75)
- 1. 现在我们可以获取 chat ID 了，但没法直接在 Telegram 应用里找到它
- 1. 展开侧边菜单，导航到 Alerting Contact points 2. 点击 + Add contact point 3. 给 contact point 起个名字

## 导读

Grafana Alerting 帮你几乎在问题发生的那一刻就识别出来 —— 而且你不需要不停查看系统才能获得所需洞察。相反，Grafana Alerting 会发送告警通知，无论你在哪儿都能触达你：无论是在 Slack 频道里，还是在 Telegram 这类消息应用中。（全文分 2 个小节展开。）

---

Telegram 是接收告警的一个可行选择，尤其当你想要个人通知而不是发给整个团队的通知时。本文我们将展示如何把 [Telegram](https://telegram.org/) 与 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt) 集成，让你在 Telegram 应用中接收告警通知。

## 起步：你的 Telegram bot API token 与 chat ID

要把 Grafana 与 Telegram 集成，你需要两项信息：Telegram 的 **bot API token** 与 **chat ID**（也就是你想要接收告警规则通知的那个 Telegram 聊天的 ID）。在本文后面，我们会用这些信息在 Grafana Alerting 中创建一个面向 Telegram 的 [contact point](https://grafana.com/docs/grafana/latest/alerting/fundamentals/contact-points/?pg=blog&plcmt=body-txt)。然后我们会把它关联到一个 Grafana Alerting 的[通知策略](https://grafana.com/docs/grafana/latest/alerting/fundamentals/notification-policies/notifications/?pg=blog&plcmt=body-txt)，由后者把告警路由到我们的 Telegram contact point。

### 设置你的 Telegram bot

要通过 HTTP 向 Telegram 发送任何消息，你需要创建一个 [Telegram bot](https://core.telegram.org/bots/api)。之后你可以把这个 bot 关联到你的聊天，并用它执行各种动作，例如接收来自 Grafana 的告警。

要设置你的 bot，按以下步骤操作：

1. 在你的设备上打开 Telegram 应用
2. 找到名为 **BotFather** 的 Telegram bot
3. 在聊天中输入 `/help` 查看所有可用命令
4. 要获取 Telegram bot API token，你首先需要创建自己的 bot。输入或点击 `/newbot`。
5. 按照提示操作（给你的 bot 起一个以 **bot** 或 \*\*\_bot\*\* 结尾的名字）
6. 完成！复制你的 HTTP API token。

### 获取 chat ID

现在我们已经有了 bot API token，接下来需要按下面的步骤把 bot 加入一个群聊。一旦 bot 在群里，你就能把告警通知路由到那个群。

1. 在 Telegram 应用中，打开一个群或新建一个群
2. 搜索并把你的 bot 加入该群
3. 现在 bot 已加入群，我们通过发送一条以「/」开头的测试消息来与它交互

%3Aquality(90)%2F&w=3840&q=75)

1. 现在我们可以获取 **chat ID** 了，但没法直接在 Telegram 应用里找到它。我们需要向 bot 发送一个 [HTTP 请求](https://core.telegram.org/bots/api#getupdates)。复制下面的 URL，并把 `{your_bot_api_token}` 替换为你的 bot API token。

   [https://api.telegram.org/bot{your\_bot\_api\_token}/getUpdates](https://api.telegram.org/bot%7Byour_bot_api_token%7D/getUpdates)
2. 把这个 URL 粘贴到浏览器中
3. 如果请求成功，你应该会看到 JSON 格式的响应，类似这样：

   … "chat": { "id": -4065678900, "title": "Tony and Hello world bot", "type": "group", …
4. 找到了！复制 `"chat"` 下面出现的 `"id"` 的值。

## 配置 Grafana Alerting

现在是时候在 Grafana Alerting 中为 Telegram 创建一个 contact point，然后把它关联到某个 Grafana Alerting 通知策略。

### 创建 contact point

在 Grafana 中，我们来添加面向 Telegram 的 contact point：

1. 展开侧边菜单，导航到 **Alerting** > **Contact points**
2. 点击 **+ Add contact point**
3. 给 contact point 起个名字。例如：`telegram`
4. 在 **Integration** 下选择 **Telegram**
5. 填入你的 Telegram 凭据：bot API token 与 chat ID
6. 点击 **Test**，检查集成是否工作。如果不工作，再核对一遍你是否正确复制粘贴了凭据。
7. 点击 **Save contact point**

%3Aquality(90)%2F&w=3840&q=75)

### 配置通知策略

既然我们已测试连接可用，接下来把这个 contact point 加到我们的通知策略里。

1. 在 Grafana 侧边栏中，导航到 **Notification policies**
2. 在 **Default policy** 下，点击**省略号图标（…）**
3. 点击 **Edit**
4. 把 **Default contact point** 改为 `telegram`

*注：如果你有多个 contact point，你会想新增一个通知策略而不是修改默认策略，这样才能把特定告警路由到 Telegram。详情见* *[此处](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-notification-policy/?pg=how-to-integrate-grafana-alerting-and-telegram&plcmt=in-text#add-new-nested-policy)**。*

就这些！按以上步骤操作后，你就能在 Telegram 中收到 Grafana 告警。

想进一步了解 Grafana Alerting，请查看我们的[技术文档](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)。

下图示意告警从评估到落到 Telegram 的完整链路：

```
  ┌─ Grafana Alerting ────────────────────────────────────────┐
  │  ① Alert rule 评估 ──▶ 触发 / 恢复                         │
  │                          │                                │
  │                          ▼                                │
  │  ② Notification policy（按 label 匹配、分组、节流）         │
  │                          │                                │
  │                          │  default policy → telegram      │
  │                          ▼                                │
  │  ③ Contact point: type = Telegram                          │
  │        ├─ bot API token  ──┐                               │
  │        └─ chat ID       ──┤                               │
  └────────────────────────────┼──────────────────────────────┘
                               │  HTTPS POST
                               ▼
  ┌─ Telegram Bot API ────────────────────────────────────────┐
  │  api.telegram.org/bot<token>/sendMessage                   │
  │                          │                                │
  │                          ▼                                │
  │              群聊 / 私聊（chat ID 指定）                    │
  └───────────────────────────────────────────────────────────┘
```

三步缺一不可：没有 alert rule 就没有事件，没有 notification policy 就找不到 contact point，没有正确的 token 与 chat ID 就发不出去。

> 💡 **译注**：Grafana Alerting 的三段式结构（Alert rule → Notification policy → Contact point）与 Prometheus Alertmanager 的 route/receiver 模型基本一致，但 Grafana 把「规则」也纳入了同一套 UI。文中提到的 `Test` 按钮实际会向 contact point 发送一条测试通知，因此它同时验证了 token 与 chat ID 两项 —— 如果 bot 没被加进目标群，chat ID 就是无效的，测试也会失败。另外注意群聊的 chat ID 是负数，这是 Telegram 区分私聊与群聊的约定。

*Grafana Alerting 可用于 Grafana OSS、Grafana Enterprise 或 Grafana Cloud。上手最省事的方式是使用 Grafana Cloud 慷慨的永久免费套餐。* *[现在就免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 5. 按照提示操作（给你的 bot 起一个以 bot 或 \\\_bot\\ 结尾的名字） 6. 完成！
- 1. 在 Telegram 应用中，打开一个群或新建一个群 2. 搜索并把你的 bot 加入该群 3. 现在 bot 已加入群，我们通过发送一条以「/」开头的测试消息来与它交互
- %3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- 起步：你的 Telegram bot API token 与 chat ID
- 配置 Grafana Alerting

*（本段由正文结构与核心要点自动整理。）*
