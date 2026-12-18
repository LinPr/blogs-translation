# 隆重推出 Grafana 的 Snowflake 企业版插件

> 原文标题：Introducing the Snowflake Enterprise plugin for Grafana
> 原文链接：https://grafana.com/blog/introducing-the-snowflake-enterprise-plugin-for-grafana/
> 发布日期：2020-10-24

---

## 核心要点

- Snowflake Enterprise 数据源插件支持**注解（annotations）与告警**，查询结果可格式化为 table 或 time series。
- 查询编辑器基于 Monaco，带 Smart SQL 自动补全；变量可以直接写进 SQL，多值变量用 `${queryType:regex}` 这种格式展开。
- 时间过滤靠 `$__timeFilter(start_time)` 宏生成，面板右上角的时间选择器因此能真正作用到 SQL 上。
- 插件对 Grafana Cloud 账号与持有 Grafana Enterprise 许可的用户开放；数据源权限（data source permissions）本身也是 Enterprise 功能。
- 插件自带可导入的示例 dashboard「Snowflake Billing & Usage」，查询 `ACCOUNT_USAGE` 库，要求查询者具备 `ACCOUNTADMIN` 角色。
- 官方给的权限建议是：为需要 `ACCOUNTADMIN` 的查询单独建一个数据源，而不是给通用数据源提权。

## 导读

这篇文章回答的是「Grafana 能不能直接把 Snowflake 当作一等数据源来查」。结论是可以：Snowflake 企业版插件把 Monaco SQL 编辑器、变量、`$__timeFilter()` 时间宏、注解和告警都接进了 Grafana 的查询模型，让你能把数据仓库里的业务数据与已有的日志、指标放在同一张图上对照。读完你能走通一个最小流程：装插件、配数据源、写带变量的 SQL、补一条注解查询，并知道 `ACCOUNT_USAGE` 这类库为什么要单独授权。

---

> 本文已更新，以反映 Snowflake 数据源插件在 Grafana Cloud 用户中可用性的变化。

发布新功能或增强总是件让人兴奋的事。美国东北部这边天越来越冷，我一边幻想着去暖和的地方旅行，一边想：那不如借这个机会聊聊 Snowflake 吧。

[Snowflake](https://www.snowflake.com/) 提供基于云的数据存储与分析服务，通常被称为「data warehouse-as-a-service」（数据仓库即服务）。它最大的好处是：你只为*实际用到*的计算和存储付费，所以它不是「又一个数据库」。

过去几年 Snowflake 变得非常流行，最终以一次[超大 IPO](https://www.barrons.com/articles/snowflake-ipo-shows-investors-hunger-for-a-rarity-true-growth-51600443193) 收尾——它让企业用户能用云上的硬件和软件，以可负担的成本存储和分析数据。很多公司用 Snowflake 存放应用数据和业务数据，比如交易笔数、活跃用户会话，甚至时间序列或指标数据。既然如此，你自然会想在 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 里把 Snowflake 的数据和其他数据源一起可视化，让日志与指标信息能放在同一个上下文里看……现在你可以了。

Grafana 的 [Snowflake Enterprise 数据源插件](https://grafana.com/grafana/plugins/grafana-snowflake-datasource/?pg=blog&plcmt=body-txt)配备了一个由 Monaco 驱动的、带类型提示的查询编辑器，并支持注解与告警——你可以把 Snowflake 里的事件叠加到其他图表上，也可以在 Snowflake 数据超出某个阈值时收到告警。和 [SQL Server 数据源插件](https://grafana.com/docs/grafana/latest/datasources/mssql/?pg=blog&plcmt=body-txt)一样，查询结果可以格式化成 table 或 time series。下面是这个插件部分功能的快速一览。

![Snowflake 数据源的查询路径：面板把变量取值与时间范围拼进 SQL，插件在 Grafana 后端执行查询，再把结果行格式化回 table / time series 供面板与告警使用。](/images/posts/grafana/529-introducing-the-snowflake-enterprise-plugin-for-grafana/01-query-path.svg)

## 开始使用

![在 Grafana 中新增 Snowflake 数据源：Account / Username / Password / Role 属于 Connection，Warehouse / Database / Schema 属于 Environment](https://a-us.storyblok.com/f/1022730/1cb003ff4e/snowflake2.png)

装好 [Snowflake 插件](https://grafana.com/grafana/plugins/grafana-snowflake-datasource/installation?pg=introducing-the-snowflake-enterprise-plugin-for-grafana&plcmt=in-text)之后，去 **Configuration > Data Sources > Add data source**，选择 Snowflake，把 Snowflake 配成一个数据源。

填好认证信息，数据源就可以查询了！

> 小提示：点 **Permissions** 标签页可以启用[数据源权限](https://grafana.com/docs/grafana/latest/enterprise/datasource_permissions/?pg=blog&plcmt=body-txt)，这是 Enterprise 功能，用来控制谁能查询这个数据源。

## 开始查询！

![Snowflake 查询编辑器：左侧写 SQL，底部选择 Format as（Time Series 或 Table），右侧选可视化](https://a-us.storyblok.com/f/1022730/92e191568a/snowflake3.png)

查询编辑器是一个 Smart SQL 自动补全编辑器，你可以把结果格式化成 time series 或 table。

*不错吧！*

我最喜欢变量——在查询里加上它就行：

```sql
select

from

WHERE  = '$variable'
```

> 💡 **译注**：为什么这段 SQL 看起来缺东西？这是原文自身的问题：示例里本该写列名、表名的地方只留下空白，很可能是尖括号形式的占位（`<column>` 之类）在网页渲染时被当成 HTML 标签吃掉了，文章原文里就只剩 `select` / `from` / `WHERE = '$variable'` 这个骨架。这段示例要说明的其实只有一点：**变量以 `'$variable'` 的形式直接嵌进 SQL 字符串**，Grafana 在发查询前把它替换成下拉框里选中的值。也正因为是字符串拼接，变量值来自受控的 dashboard 变量、而不是用户自由输入，才不至于变成注入面。

多值变量可以这样用在查询里：

```sql
WHERE $__timeFilter(start_time) AND query_type regexp '${queryType:regex}'
```

> 💡 **译注**：`$__timeFilter(start_time)` 是 Grafana 的时间宏，会被展开成类似 `start_time BETWEEN '2020-09-17T00:00:00Z' AND '2020-09-20T00:00:00Z'` 的条件。没有它，面板右上角的时间选择器对 SQL 完全无效，图表永远返回全量数据——这是自建 SQL 面板最容易踩的坑。后面的 `${queryType:regex}` 则是在告诉 Grafana：把多值变量的每个值转义后拼成 `(a|b|c)` 的正则形式，配合 Snowflake 的 `regexp` 使用。

变量在 Grafana 里长这样：

![变量定义界面：Query 里写 `SELECT DISTINCT query_type FROM account_usage.query_history`，勾选 Multi-value 与 Include All option，下方 Preview of values 会列出取到的值](https://a-us.storyblok.com/f/1022730/0e823e27a5/snowflake5.png)

## 告警与注解

现在你已经有了一些查询，那要不要再加点告警？

最后我想聊聊[注解](https://grafana.com/docs/grafana/latest/dashboards/annotations/?pg=blog&plcmt=body-txt)。注解提供了一种用富事件在图上标记时间点的方式。

![注解查询的效果：登录事件以 LOGIN 标记叠加在 Credits Used 曲线的时间轴上](https://a-us.storyblok.com/f/1022730/fc5565fdb2/snowflake7.png)

这个例子里，我用下面这条注解查询把成功登录和对应 IP 显示成注解：

```sql
SELECT
   EVENT_TIMESTAMP as time,
   EVENT_TYPE,
   CLIENT_IP
FROM ACCOUNT_USAGE.LOGIN_HISTORY
WHERE $__timeFilter(time) AND IS_SUCCESS='YES'
ORDER BY time ASC;
```

> 小提示：在数据源里，你可以直接导入我们在示例中用到的 dashboard，用它来上手查询、变量和注解。

![数据源页面的 Dashboards 标签页：可以一键导入 Snowflake Billing & Usage 示例 dashboard](https://a-us.storyblok.com/f/1022730/fe143c6f74/snowflake8.png)

这个 dashboard 展示了有用的计费与用量信息。它使用 `ACCOUNT_USAGE` 数据库，要求查询者拥有 `ACCOUNTADMIN` 角色。要安全地做到这一点，你可以新建一个 Grafana 数据源，让它使用一个具备 `ACCOUNTADMIN` 角色的用户，然后在上面那些变量里选中这个数据源。

![Snowflake Billing & Usage dashboard：查询执行时间、credits 用量、存储用量与对象计数](https://a-us.storyblok.com/f/1022730/9aadf0a9d3/snowflake1.png)

> 💡 **译注**：为什么官方反复强调「单独建一个数据源」而不是直接把 `ACCOUNTADMIN` 授给现有账号？因为 `ACCOUNT_USAGE` 里的计费与登录历史是账户级元数据，Snowflake 只允许 `ACCOUNTADMIN` 读；一旦把这个角色挂到大家日常用的那个数据源上，任何能编辑 dashboard 的人都能查全账户的账单和登录记录。拆成两个数据源之后，权限收紧到「只有这一个数据源、只有看账单这组 panel 的人需要它」，最小权限才落得下来。

## 了解更多

Snowflake 插件对拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号的用户、以及持有 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的用户开放。想了解更多或开始使用，请看 [Snowflake 解决方案页](https://grafana.com/solutions/snowflake/visualize/?pg=blog&plcmt=body-txt)，或者[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=Snowflake&pg=blog&plcmt=body-txt)。

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——* *[现在注册，免费试用 Grafana Cloud Pro 14 天](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=Snowflake)**，不限指标、日志、trace 与用户数，支持长期保留，并可访问一个 Enterprise 插件。*

---

## 总结

- **它把「数据仓库」接进了可观测性视图**：Snowflake 里的业务数据（交易量、会话数）能和日志、指标同屏对照，注解还能把两者在时间轴上对齐。
- **变量与时间宏是可用性的关键**：`$variable` / `${queryType:regex}` 负责把 dashboard 交互传进 SQL，`$__timeFilter()` 负责让时间选择器生效；缺了后者，面板只是个静态全量查询。
- **告警是一种新用法**：Snowflake 数据落在阈值之外时可以直接触发 Grafana 告警，不必先同步到 Prometheus 之类的时序库。
- **权限是这套方案的主要门槛**：`ACCOUNT_USAGE` 需要 `ACCOUNTADMIN`，正确做法是单独建数据源，配合 Enterprise 的数据源权限收口。
- 一句话：这个插件的价值不在「多一个 SQL 数据源」，而在让仓库里的业务指标进入你排障时看的那张图。
