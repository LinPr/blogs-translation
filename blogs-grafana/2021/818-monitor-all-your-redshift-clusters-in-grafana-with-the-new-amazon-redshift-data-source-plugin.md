# 用全新的 Amazon Redshift 数据源插件在 Grafana 里监控所有 Redshift 集群

> 原文标题：Monitor all your Redshift clusters in Grafana with the new Amazon Redshift data source plugin
> 原文链接：https://grafana.com/blog/monitor-all-your-redshift-clusters-in-grafana-with-the-new-amazon-redshift-data-source-plugin/
> 发布日期：2021-12-21
> 原文作者：Andres Martinez（Grafana Labs 软件工程师）、Robbie Rolin（Amazon Managed Grafana 软件开发工程师）

---

## 核心要点

- Grafana Labs 与 AWS 团队合作发布 Amazon Redshift 数据源插件，Redshift 查询结果可以直接在 Grafana 里可视化。
- 插件自带一个精选 dashboard，安装并保存数据源后就能在 Dashboards 页签找到，用于观察集群的性能与健康度。
- 认证支持两种方式：Temporary Credentials 与 AWS Managed Secret；在 Amazon Managed Grafana 中还可以走 AWS 数据源配置自动创建服务托管角色权限。
- 查询编辑器提供 SQL 语法高亮与自动补全，Schema / Table / Column 下拉菜单通过 macro 自动把表名与列名注入查询。
- 除面板外还支持模板变量（用 Redshift 查询结果作为变量）与注解（用查询结果自动标注面板）。

## 导读

这是一篇插件发布说明，回答的是「已经用 Grafana 看指标和日志，数据仓库那一层要不要也接进来」。插件做的事很实在：把 Redshift 的 SQL 查询结果变成 Grafana 的数据帧，于是同一张 dashboard 上可以同时有集群指标和业务明细。文章按使用顺序组织——先讲数据源怎么配认证、保存后会得到什么默认 dashboard，再依次介绍带 macro 的查询编辑器、模板变量、注解这三项能力。读完你能判断这个插件能覆盖哪些 Redshift 观察场景，以及配置时最容易卡在哪一步。

---

我们与 AWS 团队合作，最近发布了全新的 Grafana Redshift 数据源插件。

[Amazon Redshift](https://aws.amazon.com/redshift/) 是最快、使用最广的云数据仓库。它使用 SQL，借助 AWS 设计的硬件与机器学习能力，跨数据仓库、运维数据库和数据湖分析结构化与半结构化数据。

现在，有了这个新插件，用户可以在 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 中可视化 Redshift 查询结果，充分利用 Grafana 提供的丰富可视化选项，并把它们与其他[来自多个数据源的数据](https://grafana.com/docs/grafana/latest/datasources/?pg=blog&plcmt=in-text)组合进同一张 Grafana dashboard。

## Redshift 插件功能

安装 Grafana 的 Redshift 数据源插件时，系统会提示你填写一些凭据以访问 Redshift 集群。这里你可以选择使用 [Temporary Credentials](https://docs.aws.amazon.com/redshift/latest/mgmt/generating-user-credentials.html)，也可以使用 [AWS Managed Secret](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html)。如果你用的是 [Amazon Managed Grafana](https://aws.amazon.com/grafana/)，还可以通过 [AWS 数据源配置](https://docs.aws.amazon.com/grafana/latest/userguide/Redshift-configure.html)自动创建服务托管的角色权限。

![Redshift 数据源的认证配置：Temporary Credentials 或 AWS Managed Secret](https://a-us.storyblok.com/f/1022730/b81988f476/aws-redshift-authentication.png)

保存配置后，你可以在 Dashboards 页签里找到一套预先配置好、用于监控 Redshift 集群的精选 dashboard。接下来我们就用这套 dashboard 演示插件的其余功能。

![在 Dashboards 页签中找到 Redshift 精选 dashboard](https://a-us.storyblok.com/f/1022730/22e524699d/aws-redshift-data-sources.png)

默认 dashboard 让你一眼看清 Redshift 集群的性能与健康度。

![默认 dashboard：Redshift 集群的性能与健康度概览](https://a-us.storyblok.com/f/1022730/e3991ba564/aws-redshift-default-dashboard.png)

### 带 macro 的查询编辑器

当我们从性能 dashboard 编辑某个面板时，会看到插件的查询编辑器带有 SQL 语法高亮与自动补全。Schema、Table 和 Column 下拉菜单让你可以浏览数据，并通过 macro 自动把它们注入查询。你可以在文档中查看所有[可用的 macro](https://grafana.com/grafana/plugins/grafana-redshift-datasource/?pg=blog&plcmt=in-text)。

> 💡 **译注**：这里的 macro 不是「宏替换」那种文本技巧，而是 Grafana 后端在拼 SQL 时做的标识符转义与作用域限定。为什么必须走它而不是手写表名？因为 Redshift 的表名、列名区分大小写且常含特殊字符，直接字符串拼接既容易出错，也会让同一份面板在不同 schema 下失效。用 macro 后，dashboard 换环境只需改变量，查询文本不用动——这也是后面「模板变量」能成立的前提。

你还可以调整数据帧（data frame）的格式化方式，这对时间序列这类面板形态尤其理想。

![面板编辑界面：查询编辑器的 Schema/Table/Column 菜单与数据帧格式选项](https://a-us.storyblok.com/f/1022730/3f2cdebd1c/aws-redshift-edit-panel.png)

### 模板变量

想让 dashboard 动态起来，[模板变量](https://grafana.com/docs/grafana/latest/variables/?pg=blog&plcmt=in-text)非常有用。模板变量有多种类型（比如文本值、数据源列表），但你也可以用 Redshift 写查询，把查询结果当作变量取值。

![用 Redshift 查询结果填充模板变量的下拉选项](https://a-us.storyblok.com/f/1022730/582064e770/aws-redshift-template-variables.png)

### 注解

你还可以根据 Redshift 查询的结果自动为面板添加注解。例如，我们可以基于数据库中的一些天气数据创建注解：

![用 Redshift 查询结果自动标注面板：以天气数据为例](https://a-us.storyblok.com/f/1022730/54c2bf81ad/aws-redshift-annotations.png)

### 进一步了解 Redshift 插件

你可以从项目的[插件页面](https://grafana.com/grafana/plugins/grafana-redshift-datasource/?pg=blog&plcmt=in-text)进一步了解 Grafana 的 Redshift 插件。想进一步了解如何使用 Redshift，可以访问 [Amazon 的概览文档](https://aws.amazon.com/redshift)。

## 总结

- **解决的是「同屏」问题**：Redshift 数据进了 Grafana 之后，集群指标与业务明细可以在同一张 dashboard 上并列，不必在两个系统之间来回切换。
- **开箱有默认视图**：插件附带精选 dashboard，数据源配好后即可查看集群性能与健康度，适合作为接入后的第一眼确认。
- **认证按环境选**：自建 Grafana 走 Temporary Credentials 或 AWS Managed Secret 都是常规做法；Amazon Managed Grafana 下应优先用 AWS 数据源配置，由服务托管创建角色权限，避免手工维护密钥。
- **三项能力各有用途**：macro 解决表名列名的注入与转义，模板变量解决多环境复用，注解把「某天发生了什么」标到时间轴上。
- **容易踩的坑**：注解与变量都是把 Redshift 查询结果映射成 Grafana 的语义，查询返回的列名与类型要对得上，否则会出现变量下拉为空或注解不显示这类静默失败；另外这类查询会真实打到集群，面板刷新频率过高会与业务查询争抢资源。
