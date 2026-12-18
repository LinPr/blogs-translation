# Beep boop：如何在现实世界中可视化 Grafana Cloud IRM 告警

> 原文标题：Beep boop: How to visualize Grafana Cloud IRM alerts in the real world
> 原文链接：https://grafana.com/blog/beep-boop-how-to-visualize-grafana-cloud-irm-alerts-in-the-real-world/
> 发布日期：2025-12-31

---


## 核心要点

- 继续往下读，你会得到所需的一切：用一块 ESP32 和 Grafana Cloud IRM，让一个机器人（因为机器人嘛）把你最重要的告警变成现实世界中的动静
- 你一定熟悉这种情形：你正在开会，告警开始响个不停，但镜头另一端没人知道你为什么非得突然退出通话
- 反过来想——如果在你的 Zoom 会议背景里有个机器人，在这些告警触发时开始闪烁呢？
- 你只需要指一指它，在聊天里打一句"我得先走了"，然后潇洒离开
- 现在你可能会问自己，"为什么？

## 导读

你一定熟悉这种情形：你正在开会，告警开始响个不停，但镜头另一端没人知道你为什么非得突然退出通话。（全文分 1 个小节展开。）

---

反过来想——如果在你的 Zoom 会议背景里有个机器人，在这些告警触发时开始闪烁呢？你只需要指一指它，在聊天里打一句"我得先走了"，然后潇洒离开。

现在你可能会问自己，*"为什么？"*——其实你真正该问的是，*"为什么不？！"*

继续往下读，你会得到所需的一切：用一块 ESP32 和 Grafana Cloud IRM，让一个机器人（因为机器人嘛）把你最重要的告警变成现实世界中的动静。

下图示意这条"云上告警 → 物理世界"的链路：

```
  ┌───────────────────┐   评估触发   ┌──────────────────┐
  │ Grafana Alerting  │─────────────▶│ IRM 告警 + 通知  │
  └───────────────────┘              └────────┬─────────┘
                                              │ webhook / 轮询 API
                                              ▼
                                     ┌──────────────────┐
                                     │ MQTT broker      │
                                     └────────┬─────────┘
                                              │ publish
                                              ▼
                                     ┌──────────────────┐
                                     │ ESP32 + LED      │
                                     │  （塞进玩具机器人）│
                                     └──────────────────┘
                                       灯亮 / 闪烁 = 有告警
```

关键是把"软件里的告警状态"翻译成一个你能用余光看到的物理信号。

## 准备好你的 IoT 告警装置

要造这个 IoT 告警，你需要：一个 API key、一个跑 MQTT broker 的地方、一块 ESP32、一个 SparkFun Qwiic LED，以及一个用来装设备的玩具机器人。

### 获取 API key

在你的 Grafana 仪表盘中，进入 **Administration** -> **Users and Access** -> **Service Accounts**，为你的监控进程[创建一个 API key](https://grafana.com/docs/grafana/latest/developer-resources/api-reference/http-api/serviceaccount/?pg=beep-boop-how-to-visualize-grafana-cloud-irm-alerts-in-the-real-world&plcmt=in-text#create-service-account)。你要授予该账号 "Alerting: Full read-only access" 权限。

> 💡 **译注**：这里用 service account token 而不是个人 API key，是正确的做法——service account 权限可精确限定在 "Alerting: Full read-only access"，即使 token 泄露，也只能读取告警，无法修改规则或访问其他数据。轮询告警状态这类只读用途应始终使用最小权限的 service account。

---

## 总结

**关键结论**

- 继续往下读，你会得到所需的一切：用一块 ESP32 和 Grafana Cloud IRM，让一个机器人（因为机器人嘛）把你最重要的告警变成现实世界中的动静
- 你一定熟悉这种情形：你正在开会，告警开始响个不停，但镜头另一端没人知道你为什么非得突然退出通话
- 反过来想——如果在你的 Zoom 会议背景里有个机器人，在这些告警触发时开始闪烁呢？

**行文脉络**

- 准备好你的 IoT 告警装置

*（本段由正文结构与核心要点自动整理。）*
