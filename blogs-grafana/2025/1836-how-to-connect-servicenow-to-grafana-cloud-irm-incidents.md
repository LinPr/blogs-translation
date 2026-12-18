# 如何把 ServiceNow 接入 Grafana Cloud IRM 的 incident

> 原文标题：How to connect ServiceNow to Grafana Cloud IRM incidents
> 原文链接：https://grafana.com/blog/how-to-connect-servicenow-to-grafana-cloud-irm-incidents/
> 发布日期：2025-09-15

---


## 核心要点

- IRM 的 outgoing webhook 现在支持 incident 事件，为自动化 alert group 与 incident 工作流提供了统一体验
- ServiceNow 因其为企业提供的健壮而复杂的工作流支持而广受认可
- 自定义 webhook 请求，支持任意 HTTP 方法
- 不过在 incident（事故）处理上，它并不总是提供最直观、最友好的体验
- 正因如此，我们更新了 Grafana Cloud IRM，给你一个统一管理 incident 的地方，同时确保你的 ServiceNow 实例保持同步

## 导读

公司要顺畅运转，往往依赖各种各样的服务，而这经常需要跨平台同步数据或共享信息。但你的工具是否足够灵活，能和外部系统对接？（全文分 4 个小节展开。）

---

ServiceNow 因其为企业提供的健壮而复杂的工作流支持而广受认可。不过在 incident（事故）处理上，它并不总是提供最直观、最友好的体验。正因如此，我们更新了 [Grafana Cloud IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt)，给你一个统一管理 incident 的地方，同时确保你的 ServiceNow 实例保持同步。

我们最近发布了一种基于 IRM incident 事件配置 webhook 的新方式，现在你可以对 URL、header 与数据做模板化，还可以把前一次响应中的数据组合进来，从而串联不同事件。

既然如此，为了展示这个能力怎么用，我们来做一个 IRM incident 与 ServiceNow incident 之间的**双向状态同步**。

![深色界面显示「Advanced webhook for incidents」，描述中说明可自定义设置与模板选项。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F621x129%2F3212d47aab%2Fadvanced-webhook-servicenow.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

## incident 的 webhook

IRM 的 outgoing webhook 现在支持 incident 事件，为自动化 alert group 与 incident 工作流提供了统一体验。你可以基于关键 incident 生命周期事件触发请求，例如 incident 被声明（declared）、被更新（updated）或被解决（resolved）时。

这里的「advanced」是什么意思？有了这次更新的功能，你可以：

- 自定义 webhook 请求，支持任意 HTTP 方法
- 使用模板化的 URL、header 与请求体
- 动态引用 incident 数据以及此前 webhook 的响应
- 直接从 incident 或 alert group 的时间线上查看 webhook 执行详情
- 用 Terraform 管理与 incident 相关的 webhook 配置

## 从 IRM 到 ServiceNow

第一步，先确保 ServiceNow 里配置了一个 `grafana-irm` 用户，做法与我们文档中为 alert group 配置 IRM ServiceNow 集成的[说明](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/configure/integrations/integration-reference/oncall/servicenow/?pg=how-to-connect-servicenow-to-grafana-cloud-irm-incidents&plcmt=in-text#servicenow-integration-for-irm-incidents)一致。

为了在 IRM incident 被声明时创建一个 ServiceNow incident、并在 incident 解决时把它设为关闭，我们要定义两个 IRM incident webhook。

**Incident declared**

- **Name：** Incident declared
- **Trigger type：** Incident Declared
- **HTTP method：** POST
- **Webhook URL：** `https://devXXXXXX.service-now.com/api/now/table/incident`
- **Username：** `grafana-irm`
- **Password：** `[grafana-irm-snow-password]`
- **Trigger template：**

```handlebars
{{ incident.createdByUser.name.lower() != "service account: snow" }}
```

- [x] Customize forwarded data
- **Data：**

```json
{
        "short_description": "{{ incident.title }}",
        "description": "This incident is created automatically by Grafana IRM:\n{{ incident.overviewURL }}",
        "state": "1",
        "u_irm_incident_id": "{{ incident_id }}",
        "caller_id": "grafana-irm"
}
```

注意上面这个 trigger template。它的作用是在「被声明的 incident 由下一步要配置的 `snow` service account 创建」时**不触发**这个 webhook。这一点很重要，否则在 ServiceNow 里创建的 incident 也会触发这个 webhook，而那种情况下我们并不想在那边再新建一个 incident。

我们还在 data payload 里设了一个特别字段——`u_irm_incident_id`（值为 `incident_id`），以便在 IRM incident 与 ServiceNow incident 之间保持关联（这在下一节也会很重要）。

**Incident resolved**

- **Name：** Incident resolved
- **Trigger type：** Incident Resolved
- **HTTP method：** PUT
- **Webhook URL：**

```handlebars
{%- for label in incident.labels -%}
{%- if label.key == "ServiceNow" -%}
https://devXXXXXX.service-now.com/api/now/table/incident/{{ label.label }}
{%- endif -%}
{%- endfor -%}
```

- **Username：** `grafana-irm`
- **Password：** `[grafana-irm-snow-password]`
- [x] Customize forwarded data
- **Data：**

```json
{
"close_code": "Resolved by caller",
"close_notes": "{{ incident.summary }}",
"state": "6"
}
```

这里很重要的一点是那个 URL 模板。它的值来自一个 incident label，这个 label 会包含 ServiceNow 的 incident ID，而这个值将由下面定义的 ServiceNow business rule 写入。

## 从 ServiceNow 到 IRM

在定义用于把更新推送到 IRM 的 ServiceNow business rule 之前，我们需要先准备几样东西：

- **在 Grafana Cloud 里**：创建一个带 Admin 角色的 service account（名字：`snow`，它必须与上一节 trigger template 过滤器里的名字一致），以及对应的 service account token。
- **在 IRM 里**：确认 `ServiceNow` 这个 label 在 **IRM settings** > **Incident** 中可用（label key 必须与上一节 URL 模板里引用的 label 一致；这一步可以用任意随机值先把 label 加上）。
- **在 ServiceNow 里**：在 incident 表中创建一个名为 `u_irm_incident_id` 的自定义字段，用于存储由 IRM webhook 发来的 IRM incident ID。

然后我们就可以创建 ServiceNow business rule 了。做法上，你可以按 IRM-ServiceNow 集成[文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/configure/integrations/integration-reference/oncall/servicenow/?pg=how-to-connect-servicenow-to-grafana-cloud-irm-incidents&plcmt=in-text#generate-business-rule-script)里的说明操作，但改用[这里找到的脚本](https://gist.github.com/matiasb/d3b2ebe39a0fdb3ec5354bda222d649d)（你需要把其中的 `AUTH_TOKEN` 换成你的 service account token，把 `API_BASE_URL` 换成你的 Grafana stack URL）。

这个脚本会向 [IRM Incident API](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/reference/incident-api/reference/?pg=how-to-connect-servicenow-to-grafana-cloud-irm-incidents&plcmt=in-text) 发送更新，在每次 ServiceNow incident 变化时创建、打 label 并更新 IRM incident，同时处理状态更新并在两个 incident 之间建立关联。

你可以在下面的 demo 中看到最终效果。

## 更进一步

这种灵活的、面向 incident 相关事件的 webhook 配置，为集成打开了大量可能性——比如在另一个 [ChatOps 服务](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/configure/integrations/integration-reference/oncall/?pg=blog&plcmt=body-txt)（例如 Mattermost、Discord 等）里播报 incident，在某个特定 label 被打上时触发外部工作流，或者在 incident 状态变化时让第三方服务保持同步。

想了解更多，请看 [Grafana Cloud IRM 文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/?pg=blog&plcmt=body-txt)，开始探索把 IRM 与你自己的服务集成、扩展 incident 响应工作流的所有方式。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意这个双向同步的整体拓扑，重点是**两套系统互相写入对方、必须靠「判据」防止回环**：

```
                        ┌──────────────────────────────┐
                        │      Grafana Cloud IRM       │
                        │                              │
   ①声明 incident        │  incident 生命周期            │
   ②解决 incident        │  declared / updated / resolved│
                        └───┬──────────────────────┬───┘
        outgoing webhook    │                      │  outgoing webhook
        ①Declared→POST       │                      │  ②Resolved→PUT
        Create SN incident   │                      │  按 ServiceNow label
                            ▼                      ▼     拼出 SN incident ID
              ┌─────────────────────┐   ┌─────────────────────┐
              │ SN: POST /incident  │   │ SN: PUT /incident/  │
              │ state=1 (New)       │   │        {label}      │
              │ u_irm_incident_id=  │   │ state=6 (Resolved)  │
              │   {{incident_id}}   │   └─────────────────────┘
              └──────────┬──────────┘
                         ▼
              ┌──────────────────────────────────────────────┐
              │            ServiceNow                        │
              │  incident 表                                  │
              │   ├─ u_irm_incident_id  ← 记下 IRM 侧 ID      │
              │   └─ 状态变化会触发 business rule              │
              │                                              │
              │  Business rule（脚本）                         │
              │   └─ 调 IRM Incident API：创建/打 label/更新   │
              └──────────┬───────────────────────────────────┘
                         │  ③ 回写：把 SN incident ID 打为
                         │     IRM 的 ServiceNow label
                         ▼
              ┌──────────────────────────────────────────────┐
              │  Grafana Cloud IRM（回到起点，形成闭环）        │
              └──────────────────────────────────────────────┘

 防回环关键：
   · ① 的 Trigger template 排除 snow service account 创建的事件
   · ③ 只更新 ID/label，不重新创建 incident
```

两边的写入必须**各自带一个"这是我自己造成的"判据**，否则一次变更会在两个系统之间无限反弹。

> 💡 **译注**：**先看明白"为什么需要双向同步"，才能理解这套配置为什么这么绕**。典型的组织分工是：**SRE/开发团队用 Grafana IRM 做值班、告警、事故响应**，而**IT 服务管理（ITSM）团队用 ServiceNow 做工单、变更管理、合规记录**。**这两个团队往往不是同一批人，用的是不同的工具，但处理的是同一个事故**。如果不同步，后果是**两边各自维护一份状态**：IRM 里已经 resolved 了，ServiceNow 里的工单还挂在"处理中"，于是**SLA 统计错、复盘时对不上时间线、审计时说不清到底多久修好的**。**所以双向同步的真正目的是"让两个系统的状态机保持一致"**，而这在实践上比"单向推送"难一个量级——因为**单向推送只需要在 A 变化时通知 B，双向同步要处理"A 变化 → 通知 B → B 因为这个通知而发生了变化 → 是否要通知回 A"的循环问题**。**本文的绝大部分复杂度（trigger template、label 传递、加自定义字段）都是为了解决这个循环问题**，理解这一点之后再读配置就不会觉得是"无谓的繁琐"。

> 💡 **译注**：**那个 trigger template 是全文最关键的一行代码，值得逐字拆解**。原文是：

```handlebars
{{ incident.createdByUser.name.lower() != "service account: snow" }}
```

> **它的作用是：只有当这条 IRM incident 的创建者不是 `snow` service account 时，才允许这个 webhook 执行**。**为什么需要这个判断**？想象一下没有它会怎样：**ServiceNow 里有人手动建了一个工单 → business rule 触发 → 调用 IRM API 创建一个 incident → 这个 incident 的创建者是 `snow` service account → "Incident Declared" webhook 触发 → 又去 ServiceNow 创建一个工单 → ……** **无限循环**。**这个问题的正式名字叫"回环"（echo / loop），是所有双向同步系统的头号杀手**。**解法有两种**：**一是像文中这样，在源头做"来源判据"**——检查"这条记录的创建者是谁"，如果是自己人就跳过；**二是在目标端做幂等（idempotency）**——如果发现目标系统里已经存在对应的记录，就更新而不是新建。**文中两者都用了**：**trigger template 是第一种（来源判据）**，**而 `u_irm_incident_id` 字段与 `ServiceNow` label 的组合是第二种的变体**——它们让两边都能找到对方已经存在的记录，而不是盲目新建。**注意那个 `.lower()` 和 `"service account: snow"` 的写法**：它在做**大小写归一化后做字符串比较**，这暗示 IRM 里 service account 创建者的显示名格式是固定的。**这类字符串比较很脆弱**——如果将来显示名格式变了（比如加了前缀、改成 email），这个判据就会静默失效，回环会突然出现。**实践建议**：把这类"魔法字符串"写成注释、加测试、或者改用更稳定的字段（比如创建者类型）。**这是所有"用字符串判断身份"的设计的通病**。

> 💡 **译注**：**第二个值得细看的设计是「用 label 传递 ServiceNow incident ID」，它揭示了一个跨系统集成的通用手法：把对端系统的 ID 存成本系统的元数据**。看这个链条：**IRM 创建 ServiceNow incident 时，在 payload 里带上 `u_irm_incident_id = {{incident_id}}`**（ServiceNow 侧记住 IRM 的 ID）；**ServiceNow 创建/更新 IRM incident 时，把 ServiceNow 的 ID 写进 IRM 的一个叫 `ServiceNow` 的 label**（IRM 侧记住 ServiceNow 的 ID）。**两边各自持有对方的 ID，就形成了一个双向可查的映射**。**为什么不用外部映射表**？因为这需要额外的存储与一致性维护；**而"存在对方系统自己的元数据里"几乎零成本**——ServiceNow 加一个自定义字段（`u_irm_incident_id`），IRM 加一个 label，双方都能在自己的历史记录中永远查到对应关系。**这个手法的代价是"两边都要能改对方的数据"**，所以文中需要 service account 与 token。**注意那个 URL 模板的写法很巧妙**：

```handlebars
{%- for label in incident.labels -%}
{%- if label.key == "ServiceNow" -%}
https://devXXXXXX.service-now.com/api/now/table/incident/{{ label.label }}
{%- endif -%}
{%- endfor -%}
```

> **它实际上是在"遍历所有 label、找到 key 为 `ServiceNow` 的那个、把它的 value 拿来做 URL 的一部分"**。**这等于把 label 当成了一个轻量的 KV 存储来用**。**但这里有个隐患值得提醒**：如果这条 incident 上**没有** `ServiceNow` label，这个模板会渲染出一个**空的 URL**，PUT 请求会失败。**这解释了为什么在准备步骤里专门提到「确认 ServiceNow 这个 label 在 IRM settings 里可用，可以先用任意随机值把 label 加上」**——**先让 label 存在（哪怕值是假的），再让 business rule 去填真实值**。**这是个务实的做法，但也意味着上线初期会有一段"label 值是假的"的窗口期**，如果此时有 incident resolved，那个 PUT 会打到一个错误的 URL 上。**实践上应该先跑通单向，再开双向**。

> 💡 **译注**：**"advanced webhook" 那五条能力清单里，最容易被低估的是最后一条「用 Terraform 管理 webhook 配置」，而它其实决定了这套方案能不能规模化**。想象一下：如果你有 **10 个集成**（ServiceNow、Jira、PagerDuty、Slack、Mattermost、内部工单系统……），每个集成有 **2 到 3 个 webhook**（declared / updated / resolved / 按 label 触发），那就是 **20 到 30 个 webhook 配置**。**如果这些全靠 UI 手工点，会发生什么**：你无法 review 变更（谁改了什么，没有 diff）、无法复制环境（staging 和 prod 的配置得手动对一遍）、无法回滚（改错了只能凭记忆改回去）、也**无法审计**——而 incident 响应链路恰恰是审计要求最高的部分之一。**这和第 1831 篇那套 Terraform + SSO 的权限模型是同一个道理：把配置变成代码，它才可 review、可复制、可回滚**。**顺带说一句，「可以从 incident 或 alert group 的时间线上查看 webhook 执行详情」这条也非常关键**，但它的价值方向不同——**它解决的是"调试"而非"管理"**。**任何 webhook 集成的第一大痛点都是"我明明配了、它就是不触发"**，而原因可能是 trigger template 判断为 false、URL 模板渲染出错、目标端返回 4xx、认证失败……**如果一个平台不能告诉你"这次到底发了没、发了什么、对方回了什么"，那排查这类问题就只能靠猜**。**所以这两条（Terraform 管理 + 执行详情可见）分别对应了"配置的正确性"和"行为的可观测性"，缺一个都不够**。

> 💡 **译注**：**最后「更进一步」那段列出的三个场景，其实是一种"平台化"思路的体现，值得从架构角度看一眼**。文中说的是：把 flexible webhook 用来「在另一个 ChatOps 服务里播报 incident」「在特定 label 被加上时触发外部工作流」「在 incident 状态变化时让第三方服务保持同步」。**注意这三件事有一个共同点：它们都不是 Grafana 自己去做，而是让别人去做**。**这就是"平台 vs 产品"的区别**：**产品**是"我们支持 ServiceNow、支持 Slack、支持 PagerDuty"——每一个都要 Grafana 写死代码、维护适配器；**平台**是"我们提供通用的、可模板化的事件出口，你想连什么都行"——**Grafana 只负责把事件和上下文（模板变量）暴露出来，具体怎么用由用户决定**。**这个转向的意义在于长尾**：**一家公司真正在用的工具组合是高度个性化的**——可能是自研的内部工单系统、可能是某个垂直行业的专用平台、可能是十年前留下的老系统。**没有任何厂商能给所有这些写适配器**，但**一个足够灵活的 webhook 能让用户自己接上**。**这也解释了为什么"模板化 URL/header/body + 可引用上一次响应"这三个能力要一起提供**：**只有模板化**，你只能做简单的通知（"有新 incident 了"）；**加上"可引用上一次响应"**，你才能做**多步编排**（"先用 A 接口拿到某个 token，再用它去调 B 接口"）。**后者是从"通知"升级到"集成"的关键一步**，也是这套机制能替代掉很多"写个小脚本轮询"的土办法的原因。

---

## 总结

**关键结论**

- IRM 的 outgoing webhook 现在支持 incident 事件，为自动化 alert group 与 incident 工作流提供了统一体验
- ServiceNow 因其为企业提供的健壮而复杂的工作流支持而广受认可
- 自定义 webhook 请求，支持任意 HTTP 方法

**行文脉络**

- incident 的 webhook
- 从 IRM 到 ServiceNow
- 从 ServiceNow 到 IRM
- 更进一步

*（本段由正文结构与核心要点自动整理。）*
