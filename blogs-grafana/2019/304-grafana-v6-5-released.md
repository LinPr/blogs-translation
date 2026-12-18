# Grafana v6.5 发布

> 原文标题：Grafana v6.5 Released
> 原文链接：https://grafana.com/blog/grafana-v6-5-released/
> 发布日期：2019-11-26

---

## 核心要点

- v6.5 的稳定版把 CloudWatch 数据源整体重写：所有 GetMetricStatistics 调用改为 GetMetricData，支持 metric math 与自动生成的 search expression。
- Docker 镜像在 v6.4 换成 Alpine 后引发大量兼容问题，v6.5 起同时提供 `grafana/grafana:<version>-ubuntu` 镜像，ARM 镜像的构建问题也在本版修复。
- 模板变量新增 `__searchFilter`，把变量下拉框的过滤从浏览器端推到数据源端，解决上千个取值时下拉卡死的问题（先支持 Graphite / MySQL / Postgres）。
- Explore 侧补上三处体验：图的 hover tooltip 与序列取值、日志行的可展开详情区、分屏视图的时间选择器联动。
- Loki 数据源的 derived fields 允许用正则从日志行抽出字段并生成链接，例如把 `traceId=...` 变成跳转到追踪系统的入口。
- 运维侧新增 `allowUiUpdates`（允许在 UI 保存 provisioning 的 dashboard）、`enable_login_token`（auth proxy 与登录态混用）、Generic OAuth 的 `role_attribute_path`（JMESPath 角色映射）。

## 导读

这是一份 Grafana 6.5 的发布说明，逐条列出该版本对 CloudWatch、Explore、Templating、Azure Monitor、Graphite、Docker、Provisioning、Auth Proxy、OAuth 等模块的改动。它的价值不在「有什么新功能」，而在几处会直接影响升级决策的破坏性变化：Alpine 镜像成为默认、CloudWatch 调用改为计费的 GetMetricData、provisioned dashboard 的保存语义被改写。读完之后你应该能判断这次升级需要重点回归哪些面板和哪条认证链路。

---

Grafana 6.5 稳定版包含对 CloudWatch、Explore、Templating、Azure Monitor、Graphite、Docker、Provisioning、Auth Proxy、OAuth 以及更多模块的改进。

立即下载

## 亮点

- [**Docker：**](#ubuntu-based-docker-images) [基于 Ubuntu 的镜像及更多改动](#ubuntu-based-docker-images)
- [**CloudWatch：**](#cloudwatch-data-source-improvements) [大幅重写与大量增强](#cloudwatch-data-source-improvements)
- [**Templating：**](#dynamic-typeahead-support-in-query-variables) [用 $\_\_searchFilter 实现动态 typeahead 查询](#dynamic-typeahead-support-in-query-variables)
- [**Graphite：**](#graphite-support-for-additional-metrictank-functionality) [支持更多 Metrictank 功能](#graphite-support-for-additional-metrictank-functionality)
- [**Explore：**](#explore-logs-log-row-details) [新增日志行详情视图](#explore-logs-log-row-details)
- [**Explore：**](#loki-explore-derived-fields) [用 derived fields 把日志片段变成链接](#loki-explore-derived-fields)
- [**Explore：**](#time-sync-of-split-views-in-explore) [分屏视图时间同步](#time-sync-of-split-views-in-explore)
- [**Explore**](#explore-metrics-graph-hover-tooltip)[：图上 hover/tooltip 支持](#explore-metrics-graph-hover-tooltip)
- [**Azure Monitor**](#alerting-support-for-azure-application-insights)[：为 Azure Application Insights 增加告警支持](#alerting-support-for-azure-application-insights)
- [**Provisioning**](#allow-saving-of-provisioned-dashboards-from-ui)[：允许从 UI 保存 provisioning 的 dashboard](#allow-saving-of-provisioned-dashboards-from-ui)
- [**Auth Proxy：**](#mix-auth-proxy-with-grafana-login-token-and-session-cookie) [auth proxy 与 Grafana 登录 token、session cookie 混用](#mix-auth-proxy-with-grafana-login-token-and-session-cookie)
- [**OAuth：**](#generic-oauth-role-mapping) [Generic OAuth 现在支持角色映射](#generic-oauth-role-mapping)
- [**Image Rendering：**](#image-renderer-plugin) [Grafana 6.4 之后的快速更新](#image-renderer-plugin)

### 基于 Ubuntu 的 Docker 镜像

在 Grafana [v6.4](https://grafana.com/docs/guides/whats-new-in-v6-4/?pg=grafana-v6-5-released&plcmt=in-text#alpine-based-docker-image) 中，我们把 Grafana 的 Docker 镜像从 Ubuntu 换成了 Alpine。这个改动带来了更安全、更轻量的 Docker 镜像。

这次改动既收到了负面反馈，也收到了正面反馈，还有一些 bug 报告。我们了解到，切换到基于 Alpine 的 Docker 镜像对很多用户来说是一个破坏性很大的变更。我们本应在博客文章、release notes、changelog 和 [Docker Hub 的 readme](https://hub.docker.com/r/grafana/grafana) 中更明确地强调这一点。

我们还弄坏了 ARM 的 Docker 镜像，不过这个问题在 Grafana v6.5 中已经修复。

Grafana 的 Docker 镜像默认应该尽可能安全，这也是基于 Alpine 的 Docker 镜像会继续作为 Grafana 默认镜像的原因（`grafana/grafana:<version>`）。话虽如此，给用户提供选择是件好事，因此从 Grafana v6.5 开始，也提供基于 Ubuntu 的 Docker 镜像（`grafana/grafana:<version>-ubuntu`）。

了解更多关于[使用 Docker 安装](https://grafana.com/docs/installation/docker/?pg=grafana-v6-5-released&plcmt=in-text)的信息。

> 💡 **译注**：基础镜像从 Ubuntu 换成 Alpine，影响的不只是体积。Alpine 用 musl libc，不预装 bash、glibc 兼容层和常见的 CA/字体包，所以依赖 shell 脚本的 entrypoint、自己装插件的镜像、以及调用渲染器的场景都可能突然失败。v6.5 保留 Alpine 为默认、另发 `-ubuntu` 标签，本质上是把「安全默认」和「兼容性可选」拆成两个 tag，让升级方自己选边。

### CloudWatch 数据源改进

本次发布对 CloudWatch 数据源做了若干功能改进和新增。这部分工作是与 Amazon CloudWatch 团队合作完成的。

#### GetMetricData API

对于 Grafana 6.5 及以上版本，所有发往 GetMetricStatistics 的 API 请求都已替换为对 GetMetricData 的调用，遵循 Amazon 关于[使用 GetMetricData API 的最佳实践](https://aws.amazon.com/premiumsupport/knowledge-center/cloudwatch-getmetricdata-api)。在大规模场景下，GetMetricData 能更快地取回数据。这一改动为 CloudWatch metric math 提供了更好的支持，并使自动 search expression 成为可能。

GetMetricStatistics 曾符合 CloudWatch API 的免费额度，而 GetMetricData 调用则不符合。更多信息请参考 [CloudWatch 定价页](https://aws.amazon.com/cloudwatch/pricing/)。

#### 用 dimension 通配符实现动态查询

在 Grafana 6.5 及以上版本中，可以对一个或多个 dimension 的值使用星号（\*）通配符，从而监控一份动态变化的指标列表。

> 💡 **译注**：这里说的「自动生成 search expression」是 CloudWatch 侧的机制：Grafana 把用户的维度条件翻译成一段 SEARCH 表达式交给 GetMetricData，由 CloudWatch 在服务端展开匹配的指标，而不是客户端先列出所有 InstanceId 再拼 m= 列表。所以自动扩缩容新建的实例能自动出现在图上，不需要 Grafana 跟踪新 ID。

示例查询的是命名空间 `AWS/EC2` 下所有指标名为 `CPUUtilization`、且 `InstanceId` 维度取*任意*值的指标。这有助于监控 AWS 资源（例如 EC2 实例或容器）的指标。举例来说，当自动扩缩容事件创建了新实例时，它们会自动出现在图上，你无需跟踪新的实例 ID。你可以点击 `Show Query Preview` 查看为支持通配符而自动构建的 search expression。想进一步了解 search expression，请访问 [CloudWatch 文档](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/search-expression-syntax.html)。

默认情况下，search expression 的定义方式要求被查询的指标必须精确匹配已定义的 dimension 名称。这意味着在上面的例子里，它只会返回恰好带一个名为「InstanceId」的 dimension 的指标。

你可以取消勾选 `Match Exact`，以纳入定义了其他 dimension 的指标。关闭 `Match Exact` 后，即使你不使用通配符，也会创建 search expression。我们只是搜索至少匹配命名空间、指标名以及所有已定义 dimension 的任意指标。

#### 从 Grafana panel 深度链接到 CloudWatch 控制台

左键点击 panel 中的一条时间序列，会显示一个上下文菜单，其中包含指向 `View in CloudWatch console` 的链接。点击该链接会打开 CloudWatch 控制台，并显示该查询对应的所有指标。如果你当前未登录 CloudWatch 控制台，链接会打开登录页。该链接对任意账号都有效，但只有当你登录的账号与 Grafana 中所选数据源对应的账号一致时，它才会显示正确的指标。

该功能不适用于基于数学表达式的指标。

#### 发生限流时给出更好的反馈

如果达到了 [GetMetricData API 的限制](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/cloudwatch_limits.html)——无论是每秒事务数限制还是每秒数据点限制——CloudWatch API 都会返回一个限流错误。限流上限是按账号和区域定义的，因此提示弹窗会指出是哪个数据源在哪个区域被限流。弹窗中提供了为受影响区域申请提高配额的链接，但你需要登录正确的账号。例如对于 us-east-1，可以在[这里](https://console.aws.amazon.com/servicequotas/home?region=us-east-1#!/services/monitoring/quotas/L-5E141212)申请提高配额。

#### 多值模板变量现在使用 search expressions

当基于多值模板变量定义 dimension 值时，我们现在使用 search expressions 来查询匹配的指标。这使得一次查询中可以使用多个模板变量，也让你能对关闭了 `Match Exact` 选项的查询使用模板变量。

目前 search expressions 限制为 1024 个字符，因此如果你的取值列表很长，查询可能会失败。如果你想查询某个 dimension 名称下取任意值的所有指标，我们建议使用星号（\*）通配符而不是 `All` 选项。

多值模板变量的使用仅支持 dimension 值。不支持对 `Region`、`Namespace` 或 `Metric Name` 使用多值模板变量。

#### 精选 Dashboard

更新后的 CloudWatch 数据源自带为五个最流行的 AWS 服务预配置的 dashboard：

- Amazon Elastic Compute Cloud `Amazon EC2`
- Amazon Elastic Block Store `Amazon EBS`
- AWS Lambda `AWS Lambda`
- Amazon CloudWatch Logs `Amazon CloudWatch Logs`
- Amazon Relational Database Service `Amazon RDS`

要导入这些预配置的 dashboard，请进入 CloudWatch 数据源的配置页并点击 `Dashboards` 标签页。对你想要使用的 dashboard 点击 `Import`。要自定义该 dashboard，我们建议你换一个名字保存，否则当 dashboard 发布新版本时它会被覆盖。

### 查询变量中的动态 typeahead 支持

如果你的查询变量包含数千个取值，在下拉框中搜索某个具体值可能会相当慢。原因是所有搜索过滤都发生在浏览器里。

在模板变量的查询字段中使用 `__searchFilter`，就可以根据用户在变量下拉输入框中键入的内容过滤查询结果。当用户还没有输入任何内容时，`__searchFilter` 的默认值取决于数据源和格式化选项，为 `*`、`.*` 或 `%`。

下面的例子展示了如何把 `__searchFilter` 用作查询字段的一部分，以便在用户于下拉选择框中输入时搜索 `server`。

查询：

```
apps.$app.servers.$__searchFilter
```

TagValues：

```
tag_values(server, server=~${__searchFilter:regex})
```

该功能目前仅被 [Graphite](https://grafana.com/docs/features/datasources/graphite/?pg=grafana-v6-5-released&plcmt=in-text#using-searchfilter-to-filter-results-in-query-variable)、[MySQL](https://grafana.com/docs/features/datasources/mysql/?pg=grafana-v6-5-released&plcmt=in-text#using-searchfilter-to-filter-results-in-query-variable) 和 [Postgres](https://grafana.com/docs/features/datasources/postgres/?pg=grafana-v6-5-released&plcmt=in-text#using-searchfilter-to-filter-results-in-query-variable) 数据源支持。

> 💡 **译注**：`__searchFilter` 是「把过滤下推」的典型做法：变量值不再一次性全量拉到前端再由浏览器筛选，而是把用户输入回填进查询模板、让数据源只返回匹配的那部分。代价是每敲一次键就可能触发一次查询，所以数据源自身得有足够快的元数据查询（Graphite 的 tag_values、MySQL/Postgres 的 `information_schema` 检索）才划算。

### Graphite：支持更多 Metrictank 功能

Graphite 数据源现在有了一个选项，可以在把 Metrictank 用作 Graphite 数据存储时启用额外功能。

在 Graphite 的数据源配置中，可以把类型改为 Metrictank。Metrictank 会在响应中额外返回两类元数据：

- **性能信息：** 查询索引、获取数据、运行处理函数所花的时间，获取的 series 与数据点数量，缓存命中/未命中等。这对优化查询或调整 chunk cache 很有用。
- **返回 series 的血缘信息：** 数据取自哪个 archive（raw 还是 rollup）、是否应用了运行时合并（runtime consolidation，以及用的是哪个处理函数）等。对于想弄清自己的数据是如何生成的、以及为什么看起来和预期不符的人来说，这些信息非常有用。

要查看 Metrictank 返回的元数据响应，你可以用 panel 查询标签页里的 Query Inspector 检查响应。Grafana 6.5 包含一个新的 alpha/preview 阶段的 `Panel Inspector`，在这里你也可以看到 Metrictank 的元数据响应。你可以在 Grafana 配置文件中启用一个 feature flag 来试用它：

```
[feature_toggles]
enable = inspect
```

在 Grafana 6.6 中，这会有更友好的展示方式。将来，当 Graphite 数据源选项被设为 `Metrictank` 类型时，会有更多 Metrictank 功能可用。

### Explore/Metrics：图的 hover/tooltip

我们终于把序列 hover 做出来了，它会在你鼠标悬停时显示对应时间序列的取值。这是自 Explore 发布以来一直被要求的功能。图组件被从零重写，使它更易于组合，为将来与图数据的交互打基础。

### Explore/Logs：日志行详情

我们把日志行标签/字段以及解析出的字段的展示方式大幅简化了：把它们放进每一行里一个可展开的区域。

此前，标签一直被挤在自己的列里，导致很长的标签值难以阅读或交互。同样，解析出的字段（适用于 logfmt 和 JSON 结构化日志）对鼠标操作来说也太局促。为了解决这个问题，我们把两者都放进每行下方一个折叠的区域，以获得更健壮的交互。我们还增加了过滤掉标签的能力，即点击时把标签变成否定过滤（在肯定过滤之外新增）。

### Loki/Explore：derived fields

Derived fields 允许把日志消息的任意部分变成链接。借助图上 data links 的概念，我们扩展了 Explore 中的日志结果查看器，可以基于待匹配的模式，把某些解析出的字段变成链接。

这让你可以把日志行中出现的例如 `traceId=624f706351956b81` 变成一个指向你的分布式追踪系统的链接，以查看那条 trace。待匹配模式的配置可以在数据源设置里找到。

本次发布先从 Loki 开始支持，但我们很快就会把这个概念带到其他数据源。

### Explore 分屏视图的时间同步

在 Explore 的分屏视图中，你现在可以把两个时间选择器关联起来，改动其中一个，另一个也会随之改变。这有助于让分屏查询的开始和结束时间保持同步，并确保两个分屏面板看的是同一个时间区间。

### 为 Azure Application Insights 增加告警支持

[Azure Monitor](https://grafana.com/docs/features/datasources/azuremonitor/?pg=grafana-v6-5-released&plcmt=in-text) 数据源支持 Azure 云中的多个服务。在 Grafana v6.5 之前，只有 Azure Monitor 服务支持 [Grafana 告警](https://grafana.com/docs/alerting/rules?pg=grafana-v6-5-released&plcmt=in-text)。在 Grafana 6.5 中，为 [Application Insights 服务](https://grafana.com/docs/features/datasources/azuremonitor/?pg=grafana-v6-5-released&plcmt=in-text#querying-the-application-insights-service)实现了告警支持。

### 允许从 UI 保存 provisioning 的 dashboard

从历史上看，在 Grafana UI 中对 provisioning 的 dashboard 做修改是可行的。但如果不做手工干预，就无法保存这些修改。在 Grafana 6.5 中，我们引入了一个名为 `allowUiUpdates` 的新 dashboard provisioning 设置。如果 `allowUiUpdates` 设为 `true`，并且你对 provisioning 的 dashboard 做了修改，你就可以保存该 dashboard，改动会被持久化到 Grafana 数据库中。

在 [Provisioning Grafana](https://grafana.com/docs/administration/provisioning/?pg=grafana-v6-5-released&plcmt=in-text#making-changes-to-a-provisioned-dashboard) 中了解更多关于这个新功能的信息。

> 💡 **译注**：`allowUiUpdates` 打开之后，UI 里的改动会写进 Grafana 数据库，而 provisioning 文件仍然是被周期性重新读取的源。于是就有了两个真相源：重启或重载 provisioning 时，文件里的版本会覆盖数据库里的改动。所以这个开关适合「临时调参、之后回写到文件」的过渡流程，不适合把 UI 当成唯一编辑入口。

### auth proxy 与 Grafana 登录 token、session cookie 混用

把新设置 `enable_login_token` 设为 true 后，Grafana 会在 auth proxy 请求头校验成功之后，为用户分配一个登录 token 和 cookie。你只需要配置 auth proxy 为 /login 路由提供请求头。经由其他路由的请求将使用 cookie 进行认证。

在 [Auth Proxy Authentication](https://grafana.com/docs/auth/auth-proxy/?pg=grafana-v6-5-released&plcmt=in-text#login-token-and-session-cookie) 中了解更多关于这个新功能的信息。

### Generic OAuth 角色映射

Grafana 6.5 让配置 Generic OAuth 成为可能：把 OAuth provider 的某个特定响应映射到某个 Grafana 组织角色，与现有的 [LDAP Group Mappings](https://grafana.com/docs/auth/ldap/?pg=grafana-v6-5-released&plcmt=in-text#group-mappings) 功能类似。新设置名为 `role_attribute_path`，需要一个 [JMESPath](http://jmespath.org/) 表达式。

在 [Generic OAuth Authentication](https://grafana.com/docs/auth/generic-oauth/?pg=grafana-v6-5-released&plcmt=in-text) 中了解更多关于这个新功能的信息，并务必看看 [JMESPath 示例](https://grafana.com/docs/auth/generic-oauth/?pg=grafana-v6-5-released&plcmt=in-text#jmespath-examples)。

### Image renderer 插件

自从我们在 Grafana [6.4](https://grafana.com/docs/guides/whats-new-in-v6-4/?pg=grafana-v6-5-released&plcmt=in-text#phantomjs-deprecation) 中宣布弃用 PhantomJS 并推出新的 [Image Renderer 插件](https://grafana.com/grafana/plugins/grafana-image-renderer?pg=grafana-v6-5-released&plcmt=in-text)以来，我们收到了 bug 报告和宝贵的反馈。

在 Grafana 6.5 中，我们更新了文档，让人更容易理解如何安装以及如何排查可能出现的问题。了解更多关于[图片渲染](https://grafana.com/docs/administration/image_rendering/?pg=grafana-v6-5-released&plcmt=in-text)的信息。

请试用 [Image Renderer 插件](https://grafana.com/grafana/plugins/grafana-image-renderer?pg=grafana-v6-5-released&plcmt=in-text)，并告诉我们你的想法。

## 升级

参见[升级说明](https://grafana.com/docs/installation/upgrading/?pg=grafana-v6-5-released&plcmt=in-text#upgrading-to-v6-5)。

## 变更日志

查看 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md) 获取新功能、变更与 bug 修复的完整列表。

## 下载

前往[下载页](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=v65&pg=grafana-v6-5-released&plcmt=in-text)获取下载链接和说明。

## 致谢

衷心感谢所有通过提交 PR、bug 报告和反馈来贡献的 Grafana 用户！

## 总结

- 升级前先确认基础镜像：Alpine 仍是默认，依赖 glibc、bash 或自建渲染镜像的环境应切到 `-ubuntu` 标签，而不是在 Alpine 上打补丁。
- CloudWatch 的调用从免费的 GetMetricStatistics 换成计费的 GetMetricData，大账号的 API 成本会变化；同时 search expression 有 1024 字符上限，多值变量列表过长会直接失败。
- `__searchFilter` 的收益取决于数据源，只在 Graphite / MySQL / Postgres 上可用，别指望它能加速 Prometheus 变量。
- provisioning 与 UI 编辑是双真相源：`allowUiUpdates` 方便过渡，但文件重载会覆盖数据库里的改动。
- 认证侧两处改动（`enable_login_token`、`role_attribute_path`）都只影响新登录流程，已签发的 session 不会被追溯改写。
