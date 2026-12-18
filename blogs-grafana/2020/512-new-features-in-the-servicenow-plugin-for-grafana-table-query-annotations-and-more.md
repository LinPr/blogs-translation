# ServiceNow 插件新功能：表查询、注释与告警

> 原文标题：New features in the ServiceNow plugin for Grafana: table query, annotations, and more!
> 原文链接：https://grafana.com/blog/new-features-in-the-servicenow-plugin-for-grafana-table-query-annotations-and-more/
> 发布日期：2020-10-02

---

## 核心要点

- 这一版把查询范围从 incident / change 两类记录扩展到**任意表**：`Problems` 这类表可以直接查，字段下拉与过滤器随所选表的结构变化。
- 切换所选表、或切换 `Query` 类型时，查询编辑器会被整体清空，避免上一张表的字段残留拼出一条无效查询。
- 新增注释（annotations）：incident、change 或任意其他表的记录都能作为注释叠加到面板时间轴上。
- 新增 Alert (Beta) 通知渠道：在数据源配置里填一个 Grafana 用户名与密码，Grafana 告警触发时即可在 ServiceNow 里建 incident。
- 这是 Enterprise 插件，需要 Grafana Cloud 账号或 Grafana Enterprise 许可；也支持用 YAML 配置文件 provision。

## 导读

这篇是 ServiceNow 数据源插件的功能更新公告，回答的是「装了这个插件究竟能查什么、能串起哪几件事」。结论是它从只能看 incident / change，变成了一张能查询任意 ServiceNow 表的通用数据源，同时补上了注释与告警两个闭环。读完你会知道表查询的字段下拉为什么跟着表结构走、注释怎么把变更记录叠到指标曲线上，以及为什么这一版的告警渠道入口在数据源配置页而不是告警页面里。

---

> *本文已更新，以反映 ServiceNow 数据源插件在 Grafana Cloud 用户侧可用性的变化。*

大家好！我是 Grafana Labs 解决方案工程团队的 Eldin Nikocevic。在之前的文章里，你可能读到过 [ObservabilityCON 2020](https://grafana.com/blog/2020/10/26/observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs/?pg=blog&plcmt=body-txt)，或者我们[发布 Grafana 7.2](https://grafana.com/blog/2020/09/23/grafana-v7.2-released-with-custom-date-formats-new-transforms-and-overrides/?pg=blog&plcmt=body-txt) 的消息。本周的文章里，我要介绍 Dave Frankel，由他来讲解我们更新后的 ServiceNow 插件。—— Eldin

在之前的一篇文章里，我们宣布了 [ServiceNow 数据源插件的发布](https://grafana.com/blog/2020/02/03/introducing-the-new-servicenow-plugin-for-grafana/?pg=blog&plcmt=body-txt)。第一个版本基于我们收到的反馈，聚焦在 incident 与 change management 上。

此后我们一直埋头重构这个插件，现在终于可以重新浮出水面，宣布一些重大更新。

## 查询表

第一件事，是现在可以查询任意表了！

这意味着什么？我们演示给你看：

有几处值得注意。最明显的一点是，我们可以轻松查询 ServiceNow 里的任意表，从你的 ServiceNow 实例中挖掘出更多洞察。这个例子里，我们是从 `Problems` 表收集记录。如你所料，与表相关的字段会出现在查询编辑器的下拉框里，供字段选择和过滤使用。此外，当所选表从 `Incidents` 换成 `Custom` 表时，查询编辑器被清空了。这一新行为同样适用于 `Query` 类型字段的变更。

> 💡 **译注**：清空查询编辑器不是偷懒，而是被 ServiceNow 的数据模型逼出来的。不同表的字段集合完全不同（`Incidents` 有 `number`、`state`，`Problems` 有自己的字段），插件后端是拿当前表的结构去填字段下拉的，旧查询里残留的字段名在新表上根本不存在，发出去只会换回一个 400。切换时直接清空，是把「静默失败」换成「重新选一次字段」——代价是一次点击，收益是不会拿到一条字段已失效的查询。

## 注释

接下来是注释（annotations）！你可以把 incident、change，或者来自任意其他表的数据，作为注释可视化到面板里。

> **注意** ServiceNow Incidents 表里的 URL 链接。小技巧：可以用下面这条 data link override，跳转到具体的 ServiceNow incident：`https://<instance>.service-now.com/incident.do?sysparm_query=number%3D${__data.fields[number]}`

> 💡 **译注**：注释的价值在于把「曲线为什么跳」和「当时发生了什么」放进同一条时间轴。指标只能告诉你 14:32 延迟上涨，注释才能告诉你 14:30 有人推了一次变更、14:31 开了一张 incident——这正是把 MTTR 从「翻工单系统找时间点」压缩到「看一眼面板」的那一步。而 data link override 让注释不只是标记，还能点开直达那条 incident，省掉按时间点去猜单号的过程。上面 URL 里的 `<instance>` 是原文省略的实例名占位，实际要填你自己的 ServiceNow 实例。

## 用 ServiceNow 做告警

最后，你现在可以把 ServiceNow 当作告警通知渠道来用了。

在 ServiceNow 数据源的配置里，只要在 Alert (Beta) 标题下填入一个 Grafana 用户名和密码即可。这会创建一个通知渠道，供告警配置使用，从而在 Grafana 告警触发时，无缝地在 ServiceNow 中创建 incident。

> 💡 **译注**：注意这里复用的是数据源里已经存好的 ServiceNow 凭据，所以入口被放在数据源配置页，而不是 Grafana 的 Notification channels 页面——这也是它标注 Beta 的原因：通道由插件动态注册，而不是 Grafana 内置的那几种。实际影响是，这个用户名/密码的权限直接决定了能创建哪类 incident（调用的是 ServiceNow 的 Table API），给一个只能读的集成账号是建不出单的。

![一个数据源、三条使用路径：面板查任意表，注释把记录叠到时间轴，告警通过插件动态注册的通知渠道在 ServiceNow 建 incident。](/images/posts/grafana/512-new-features-in-the-servicenow-plugin-for-grafana-table-query-annotations-and-more/01-datasource-consumers.svg)

## 了解更多

今天就把 ServiceNow 插件装上吧！

ServiceNow Enterprise 插件对拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号、或持有 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的用户开放。更多信息与上手方式，请见 [ServiceNow 解决方案页](https://grafana.com/solutions/servicenow/visualize/?pg=blog&plcmt=body-txt)，或[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=ServiceNow&pg=blog&plcmt=body-txt)。

如果你是那种「能不上 UI 就不上」的用户，下面是用配置文件 provision ServiceNow 插件的方式：

```
datasources:
  - name: servicenow
    type: grafana-servicenow-datasource
    access: proxy
    editable: true
    enabled: true
    url: https://<instance>.service-now.com
    basicAuth: true
    basicAuthUser: <grafana-user>
    jsonData:
      advancedOptions: true
      basicAuthUser: <grafana-user>
      fieldSearchType: quick
      internalFieldsFiltration: true
      tlsSkipVerify: true
    secureJsonData:
      basicAuthPassword: <grafana-password>
    version: 1
    isDefault: false
```

希望你喜欢今天的文章。请留意我们插件即将带来的一批新更新——你不会想错过的！

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——[现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=ServiceNow)，包含不限量的 metrics、logs、traces 与用户数，长期保留，以及一款 Enterprise 插件的使用权。*

## 总结

- **这一版的实质是「数据源泛化」**：从写死 incident / change 两类对象，变成按表结构动态生成查询界面，ServiceNow 里任何一张表都能进 Grafana 面板。
- **注释是这次最容易被低估的能力**：它把 ServiceNow 的变更与工单记录直接压到指标时间轴上，排障时不用在两个系统之间对时间。
- **告警渠道是「顺带」的闭环**：复用数据源凭据动态注册通知渠道，配置成本几乎为零，但凭据权限决定了能建什么单，别拿只读账号去试。
- **踩坑点集中在切换动作**：换表或换 `Query` 类型会清空编辑器，重新选一遍字段是预期行为，不是 bug。
- 一句话：ServiceNow 从「Grafana 能看的一个系统」变成了「Grafana 里能查、能标注、能回写的一个数据源」。
