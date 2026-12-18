# 在 Grafana IRM 中轻松呼叫参与者，加速事件响应

> 原文标题：Easily page participants to accelerate incident response in Grafana IRM
> 原文链接：https://grafana.com/blog/easily-page-participants-to-accelerate-incident-response-in-grafana-irm/
> 发布日期：2023-12-14

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 在「What is going on?」输入框中简短描述你为什么呼叫该团队/用户。这有助于给被呼叫的用户提供一些基本上下文
- 借助这项新能力，我们想简化 Grafana IRM 中连接工作流的流程，减少琐碎劳动，并让所有相关方对故障拥有恰当的可见性
- 登录你的 Grafana Cloud 实例。如果你还没有 Grafana Cloud 账户，可以注册一个永久免费账户
- 在 Alert Groups 页面点击 + Escalation 按钮。右侧应滑出一个抽屉，显示更多细节

## 导读

故障几乎从不孤立发生。当你收到关于潜在问题的告警时，很可能需要在不同工具与团队之间穿梭才能把事情解决。当然，这种情况下时机至关重要 —— 因此工具之间、团队之间的沟通越容易，你的处境就越好。（全文分 3 个小节展开。）

---

这正是 Grafana Incident Response & Management（[Grafana IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt)）中一项新能力的灵感来源 —— 它把 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=blog&plcmt=body-txt) 与 [Grafana Incident](https://grafana.com/products/cloud/incident/?pg=blog&plcmt=body-txt) 更紧密地连在了一起。借助这项新功能，你现在可以用两个服务中的任意一个直接通知其他用户或团队，从而更容易把他们拉进你的事件响应中。

我们来细看这项新能力、它如何惠及你的事件响应团队，以及今天如何开始使用它。

## 更无缝的 IRM 体验

对许多事件响应团队来说，拉入其他小组可能是个手工过程 —— 虽然必要，却会妨碍真正去解决问题。你不仅要查清需要哪个团队协助，还要搞清该团队里谁有空、以及他们最可能先看到哪个沟通渠道。如果你没有恰当的升级检查，或者团队之间过于孤立，你还可能面临不能及时收到回复的风险。

借助这项新能力，我们想简化 Grafana IRM 中连接工作流的流程，减少琐碎劳动，并让所有相关方对故障拥有恰当的可见性。把参与者加入故障的能力复用了 Grafana OnCall 中已有的功能 —— 每个用户都可以定义自己的个人通知策略，让别人知道该如何（Slack、邮件、手机等）以及何时通知该团队成员。

这些设置就位后，你现在可以进入 Grafana OnCall 或 Grafana Incident，快速选择个人或团队，让他们收到升级通知。你还可以附上故障的严重级别，并用最适合他们的方式通知他们。此外，如果他们没响应，就会触发升级链，让通知不至于掉进 IRM 的黑洞。

我们之前在 Grafana OnCall 中已有基于排班的功能可以用于同样目的，但这大幅简化了流程，让你需要时更容易引起他人注意。这对 Grafana Incident 是一项全新能力，也是我们改进用户在 Grafana IRM 中连接工作流方式之承诺的一部分。

## 如何工作

用这个新特性添加参与者很容易。只需按以下步骤操作：

- 登录你的 Grafana Cloud 实例。如果你还没有 Grafana Cloud 账户，可以[注册一个永久免费账户](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。

从这里开始，你可以通过 Grafana OnCall 或 Grafana Incident 添加参与者。下面我们展示两种方式，先从 Grafana OnCall 开始。

### 从 Grafana OnCall

- 在 Alert Groups 页面点击 **+ Escalation** 按钮。右侧应滑出一个抽屉，显示更多细节。

%3Aquality(90)%2F&w=3840&q=75)

- 在「What is going on?」输入框中简短描述你为什么呼叫该团队/用户。这有助于给被呼叫的用户提供一些基本上下文。
- 接下来，选择你想呼叫的团队/用户。在「Participants」区域点击 **+ Invite**。你*至少*要选择一个团队*或*一个用户。你只能选择一个团队，因为该团队的 [Direct Paging 集成](https://grafana.com/docs/oncall/latest/integrations/manual/?pg=blog&plcmt=body-txt#set-up-direct-paging-for-a-team)正是用来创建关联 Alert Group 的。（界面还会显示当前可用的 on-call 用户数量。）如果你不选团队，就会用一个通用的「No team」Direct Paging 集成来生成关联的 Alert Group。

  - 在「Teams」标签下你可以按团队名搜索
  - 在「Users」标签下你可以按用户名、邮箱，或用户所属团队名搜索。

%3Aquality(90)%2F&w=3840&q=75)

- 如果你选择了用户，可以指定想使用哪种个人通知策略。（注：如果所选用户没有配置个人通知策略，我们会给他们发一封包含 direct paging 信息的邮件。）

%3Aquality(90)%2F&w=3840&q=75)

- 点击 **Create**。你应当会被重定向到关联 Alert Group 的详情页。

%3Aquality(90)%2F&w=3840&q=75)

- 在这里你可以看到每个被呼叫用户的详情。此外，你可以在 Alert Group 里增加或移除参与者（只要该 Alert Group 尚未被解决）。

%3Aquality(90)%2F&w=3840&q=75)

- 另外，上述工作流也可以在 Slack 里完成。在 Slack 里用 `/escalate` 斜杠命令即可开始：

%3Aquality(90)%2F&w=3840&q=75)

更多信息请参考 [Grafana OnCall 文档](https://grafana.com/docs/oncall/latest/integrations/manual/?pg=blog&plcmt=body-txt)。

### 从 Grafana Incident

- 打开一个故障详情页。

%3Aquality(90)%2F&w=3840&q=75)

- 在 Participants 侧边栏点击 **+ Invite**，选择要呼叫的用户或团队。

%3Aquality(90)%2F&w=3840&q=75)

- 在 Confirm invitation 弹窗中点击 **Confirm** 发送通知，它会直接发到参与者偏好的沟通工具。

%3Aquality(90)%2F&w=3840&q=75)

- 当被呼叫的参与者打开故障页面时，他们会收到接受或拒绝邀请的提示。这会自动解决相关 alert group，并把该事件记录到故障时间线上。

%3Aquality(90)%2F&w=3840&q=75)

更多信息请阅读 Grafana Incident [文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/manage/add-participants/?pg=blog&plcmt=body-txt)。

## 今天就来添加参与者，让事件响应更顺畅

市场上能把 on-call 与事件响应能力打包在同一个产品里的方案并不多，所以我们很期待 Grafana IRM 用户开始把这项新能力落到工作流里。事件响应可能是压力极大的体验，所以我们一直在寻找让流程尽可能顺畅的方式。事实上，我们正持续推进 Grafana IRM 工具套件 —— Grafana Alerting、Grafana Incident、Grafana OnCall 与 Grafana SLO —— 之间的无缝体验，敬请期待未来几个月更多类似更新。

现在，如果你有任何问题，或想告诉我们你对这项新功能的看法，别犹豫，今天就可以联系你的 Grafana Cloud 客户代表。如果你还没有客户代表，今天就可以用永久免费账户开始！

下图示意「呼叫参与者」在两个产品之间的数据流：

```
  ┌─ Grafana OnCall ──────────────────────────────────────────┐
  │  Alert Groups → + Escalation                              │
  │     │                                                     │
  │     ├─ 填 "What is going on?"（给被呼叫方上下文）           │
  │     ├─ 选 1 个团队（决定用哪个 Direct Paging 集成）         │
  │     └─ 选 N 个用户（各自按其 personal notification policy）│
  │                    │                                      │
  │                    ▼                                      │
  │            创建 Alert Group ──┐                            │
  └───────────────────────────────┼───────────────────────────┘
                                  │
  ┌─ Grafana Incident ────────────┼───────────────────────────┐
  │  Incident → Participants → + Invite                      │
  │     │                         │                          │
  │     └─ Confirm invitation ────┤                          │
  │                               ▼                          │
  │                     被呼叫方收到通知                       │
  │                               │                          │
  │               ┌───────────────┴───────────────┐          │
  │               ▼                               ▼          │
  │           接受邀请                        拒绝/超时        │
  │               │                               │          │
  │               ▼                               ▼          │
  │      加入故障、进入时间线            触发升级链，继续找人    │
  └───────────────────────────────────────────────────────────┘
```

两条入口（OnCall 的 Escalation 与 Incident 的 Invite）最终都收敛到同一个通知与升级机制，区别只在于从哪个界面发起。

> 💡 **译注**：**Direct Paging** 是 Grafana OnCall 的一个特殊集成类型 —— 它不需要经过告警源，而是让人直接把某个或某些人「呼叫」进来，本质是把一次人工呼叫建模成一个 Alert Group，从而复用已有的通知、升级链与确认（acknowledge）机制。这也解释了为什么每条呼叫都要绑定一个团队：Alert Group 必须归属于某个租户上下文，而团队就是那个上下文的载体。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace、dashboard 等等最省事的方式。我们提供慷慨的永久免费套餐与适配各种场景的方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 在「What is going on?」输入框中简短描述你为什么呼叫该团队/用户。这有助于给被呼叫的用户提供一些基本上下文
- 借助这项新能力，我们想简化 Grafana IRM 中连接工作流的流程，减少琐碎劳动，并让所有相关方对故障拥有恰当的可见性

**行文脉络**

- 更无缝的 IRM 体验
- 如何工作
- 今天就来添加参与者，让事件响应更顺畅

*（本段由正文结构与核心要点自动整理。）*
