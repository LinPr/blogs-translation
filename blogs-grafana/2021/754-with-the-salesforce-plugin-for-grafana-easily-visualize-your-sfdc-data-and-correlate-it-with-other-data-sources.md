# 用 Grafana 的 Salesforce 插件，轻松可视化 SFDC 数据并与其他数据源关联

> 原文标题：With the Salesforce plugin for Grafana, easily visualize your SFDC data and correlate it with other data sources
> 原文链接：https://grafana.com/blog/with-the-salesforce-plugin-for-grafana-easily-visualize-your-sfdc-data-and-correlate-it-with-other-data-sources/
> 发布日期：2021-09-29

---

## 核心要点

- Salesforce 插件面向 Grafana Cloud 账号或 Grafana Enterprise 许可用户，可以把 SFDC 数据直接放进 Grafana 面板，与其他数据源同图展示。
- 插件提供三种取数方式：原生 SOQL、Query Builder（下拉框拼查询）、Reports（直接选已有报表）。
- 典型用法是把「收入」和「系统健康」画在同一条时间轴上：订单微服务的 `counter_status_201_orders` 与 Salesforce Opportunity 的 `Amount` / `CreatedDate` 叠加，一次故障造成的收入缺口就变得可见。
- 面板侧的关键操作是把数据源类型设为 `Mixed`，让同一个 panel 里同时挂 Salesforce 和 Prometheus 两条 query。
- annotation 可以手工在图上标注发布、故障、营销活动等外部事件，让「指标异常」和「业务事件」在时间上对齐。

## 导读

可观测性讲久了容易忘掉一个前提：我们观测系统，最终是为了「多赚钱」或「少花钱」。Salesforce 描述的是收入侧——销售管道、机会、成交；Prometheus 描述的是系统侧——错误率、吞吐、延迟。这篇文章讲的是怎么把这两侧放进同一张图：用 Salesforce 插件拉 Opportunity 数据，用 Prometheus 拉订单成功计数，在同一个面板里按时间对齐，于是一次宕机在图上就同时表现为「订单归零」和「收入下探」。文章也顺带把插件的三种查询方式（SOQL、Query Builder、Reports）和 annotation 的用法过了一遍。

---

> *本文已更新，以反映 Salesforce 数据源插件对 Grafana Cloud 用户可用性的变化。*

对 Salesforce 用户来说有个好消息：有了新的 [Salesforce 插件](https://grafana.com/grafana/plugins/grafana-salesforce-datasource/?pg=blog&plcmt=body-txt)（Grafana Cloud 账号用户或持有 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的用户可用），你可以在 Grafana 仪表盘里直接可视化你的 SFDC 数据。

而且 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 让你可以把 Salesforce 数据和各种其他数据并排展示。一个有意思的用例是把销售数据与系统指标和[日志](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)关联起来——只要你的公司用到了任何软件系统来帮助创造收入，这个用例就很有价值。

当我们思考系统观测时，无论系统多复杂，最终都是在试图最大化两个杠杆之一：增加收入，或降低成本。Salesforce 是描述收入管道的终极工具。有了 Grafana 的 Salesforce 插件，你可以把可观测性带到销售管道上。

## 为什么要把销售数据和系统指标或日志关联起来？

Salesforce 最为人熟知的身份是客户关系管理（CRM）工具；不过它也有预测、招聘、支持以及其他业务职能相关的功能。它一直是 100% 的 SaaS 方案，为客户管理生产实例和沙箱实例。

大多数公司用 Salesforce 跟踪销售机会。如果销售管道在某种程度上受以下因素影响……

- 软件发布
- 线上营销活动
- SaaS 服务

……那么这些系统的性能和可用性就会影响你的机会，以及你关单的能力。举例来说：

- 网站性能差会导致用户放弃购物车。
- 带新功能的新版本发布会带来大量销售关注。
- 一次故障让客户无法下单，损失的是真金白银。

这篇博文会带你走一遍在 Grafana 里配置 Salesforce 插件、并创建一个把销售数据与系统指标关联起来的面板的过程。

## 配置 Salesforce 数据源

要使用 Salesforce 数据源，你需要一个 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或者 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可。然后你需要：

- [安装插件](https://grafana.com/docs/grafana/latest/plugins/installation/?pg=blog&plcmt=body-txt)。
- 在 Salesforce 里为 OAuth 配置一个 connected app。
- 在 Grafana 里配置数据源。

> 💡 **译注**：这里之所以要「在 Salesforce 里建 connected app」而不能直接填用户名密码，是因为 Salesforce 的 API 访问走 OAuth 2.0：connected app 就是这个授权的载体，它决定了允许哪些回调地址、签发什么范围的 token、以及用哪个策略（比如 IP 限制、会话时长）来约束访问。好处是 Grafana 拿到的只是一个可撤销、可限权的 token，而不是长期有效的账号口令——插件被删掉或者权限要收回时，在 Salesforce 侧禁用这个 connected app 就够了，不用改密码。

## 查询 Salesforce 数据

Grafana 的 Salesforce 插件提供三种访问 Salesforce 数据的方式：

### 原生 SOQL

对熟悉 [Salesforce Object Query Language](https://developer.salesforce.com/docs/atlas.en-us.soql_sosl.meta/soql_sosl/sforce_api_calls_soql.htm)（SOQL）的人来说，可以直接在 Grafana 里写查询。要看到这个效果，可以打开 [Explore 面板](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt)，选择你已经创建好的 Salesforce 数据源：

（原文此处为 Explore 中选择 Salesforce 数据源的截图，抓取时丢失。）

### 查询构建器

SOQL 按钮旁边是 `Query Builder` 按钮。

（原文此处为 Query Builder 界面截图，抓取时丢失。）

查询的每个组成部分都提供了下拉框，列出该元素可用的选项。这意味着即使你不懂 SOQL，也仍然可以在 Grafana 里构建出有用的查询。

（原文此处为 Query Builder 下拉框截图，抓取时丢失。）

### 报表

最后，如果你已有现成的报表，只是想把它在 Grafana 里看一下，可以把查询类型选为 `Reports`。这时会显示一个可用报表的下拉列表。

（原文此处为 Reports 下拉列表截图，抓取时丢失。）

## 在 Grafana 中展示 Salesforce 数据

现在你已经把一切接好、查询也调好了，就可以把 Salesforce 数据和其他数据源的数据一起加到仪表盘和面板中。在面板里把数据源类型选为 `Mixed`，你就能加入来自多个数据源的数据。

在一个示例应用中，下单功能由一个叫 "orders" 的微服务提供。对这个微服务来说，该功能会为状态码 201（订单成功提交）生成 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 指标。每次订单提交成功，Salesforce 里就会新建一条标记为 "Won" 的 Opportunity。如果 orders 微服务挂了，销售记录就无法创建。在下面这个面板里，我们可以看到成功订单数和订单收入同时出现了骤降。故障解决之后，成功订单重新开始流过系统，最终订单也重新进入 Salesforce。

（原文此处为订单数与营收叠加的面板截图，抓取时丢失。）

要构建这个面板，我们会选择 `Mixed` 数据源：

（原文此处为数据源选择 Mixed 的截图，抓取时丢失。）

第一条查询用 Salesforce 数据源和 SOQL，从 Opportunity 对象取 `Amount` 和 `CreatedDate`。

第二条查询来自 Prometheus，也就是存放我们应用指标的地方。这条查询对订单成功的计数器 `counter_status_201_orders` 做 rate 计算，具体限定在 development 命名空间。

（原文此处为 Prometheus query 编辑界面截图，抓取时丢失。）

这样你在同一张图里就能看到：系统故障如何影响公司的收入。

下图概括了这种关联的构成：

![Mixed 数据源让 Salesforce 的 SOQL 查询与 Prometheus 的 PromQL 查询落在同一个 panel 里，两条 query 各自取数、共用同一条时间轴。](/images/posts/grafana/754-with-the-salesforce-plugin-for-grafana-easily-visualize-your-sfdc-data-and-correlate-it-with-other-data-sources/01-mixed-datasource.svg)

[Annotation](https://grafana.com/docs/grafana/latest/dashboards/annotations/?pg=blog&plcmt=body-txt) 能让这些信息更丰富。要给图表加一条 annotation，只需在想记录外部事件的时间点上点击图表，会弹出一个小框。点击 `Add annotation`：

（原文此处为点击图表弹出 annotation 输入的截图，抓取时丢失。）

然后你就可以输入描述和 labels：

（原文此处为填写 annotation 描述与 labels 的截图，抓取时丢失。）

## 现在就试试！

想了解更多，可以参考 [Salesforce 解决方案页面](https://grafana.com/solutions/salesforce/visualize/?pg=blog&plcmt=body-txt)，并点播观看我们的网络研讨会「[Unify your data with Grafana plugins: Splunk, MongoDB, Datadog, and more](https://grafana.com/go/webinar/unify-your-data-with-grafana-plugins-datadog-splunk-mongodb-emea/?pg=blog&plcmt=body-txt)」。

Grafana 的 Salesforce 插件现已面向 Grafana Cloud 账号用户或 Grafana Enterprise 许可用户开放。请[联系我们](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=Salesforce&pg=blog&plcmt=body-txt)开始使用！

*如果你还没在用 Grafana Cloud——上手可观测性最简单的方式——* *[现在就注册，免费试用 Grafana Cloud Pro 14 天](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=Salesforce)*，*享受不限量的 metrics、logs、traces 和用户、长期保留，以及一个 Enterprise 插件的使用权。*

---

## 总结

- **业务指标和技术指标必须在同一时间轴上才有意义。** 单独看「错误率飙升」只能说明系统出了问题；只有把同期的「订单数 / 营收」叠上去，才能把技术故障翻译成业务损失，这也是这道题里最有说服力的部分。
- **`Mixed` 数据源是这个用法的技术枢纽。** 它让一个 panel 挂多条来源不同的 query，Grafana 负责把它们对齐到同一时间范围；代价是不同后端的查询语言、时间精度和时区都可能不一致，需要自己留意。
- **插件的三种取数方式对应三种使用者。** 会 SOQL 的人直接写；不熟 SOQL 的用 Query Builder 下拉框拼；只关心已有报表的用 Reports。这是一种很务实的分层——同一份数据能力，按技能水平给三条入口。
- **注意可用性边界。** 插件需要 Grafana Cloud 账号或 Grafana Enterprise 许可，OSS 版不包含；另外 Salesforce 侧必须配置 OAuth connected app。
- **annotation 是低成本高回报的一步。** 它把「发布、故障、营销活动」这类外部事件钉在时间轴上，事后复盘时，图和事件能直接对上，不用再靠记忆去猜。
