# 深入 Dynatrace Enterprise 插件新版：在 Grafana 里直接看 APM 指标

> 原文标题：Take a peek inside the latest version of the Dynatrace Enterprise plugin for Grafana
> 原文链接：https://grafana.com/blog/take-a-peek-inside-the-latest-version-of-the-dynatrace-enterprise-plugin-for-grafana/
> 发布日期：2020-09-04

---

## 核心要点

- Dynatrace 插件是 **Enterprise 级 data source**，需要 Grafana Cloud 账号或 Grafana Enterprise 许可才能安装。
- 数据源配置只有三个必填项：API 类型（`saas` 或 `managed`）、Environment ID、API token；Managed Cluster 还要填 Domain。
- 查询编辑器是纯可视化下拉菜单，支持 metric 自动补全、聚合（average / max）、按 metric 的 label 动态过滤，以及 alias 重命名。
- alias 分两类：静态 alias 以小写开头（如 `$name`），动态 alias 以大写开头（如 `$Host`），也可以直接硬编码一个固定名称。
- 插件支持 ad hoc filters，不必先建模板变量就能给 dashboard 添加 key/value 过滤；也能用 YAML 做 provisioning。

## 导读

这篇是 Grafana Labs 与 Dynatrace 合作插件的功能导览，回答的是「把 Dynatrace 的 APM 数据接进 Grafana 之后，日常操作长什么样」。结论是接入成本很低：填三项配置、导入一个 quick-start dashboard 就能出图，之后靠可视化查询编辑器加 alias 把原始 metric 名整理成业务看得懂的面板。读完你能拿到插件从配置、查询、过滤到 provisioning 的完整用法，以及 alias 命名规则这个容易踩的细节。

---

> *本文已更新，以反映 Dynatrace data source 插件对 Grafana Cloud 用户可用性的变化。*

大家好！过去几周我们把《Community》整季刷完了，于是我们（Eldin 和 Christine）决定把自己重新包装成另一对最爱的双人组合——Troy 和 Abed！只不过我们不唱「Troy and Abed in the Morning」，而是回来写写我们对 [Dynatrace Enterprise 插件](https://grafana.com/grafana/plugins/grafana-dynatrace-datasource?pg=blog&plcmt=body-txt)做的一些实用改进。

Dynatrace 是领先的 APM 方案，出名的地方在于能展示应用环境里发生的一切，以及这些事如何影响最终用户。把 Dynatrace 和 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 集成之后，你可以直接用 [Metrics API v2](https://www.dynatrace.com/support/help/dynatrace-api/environment-api/metric-v2/) 的数据和自定义指标，拼出易读、能直接给管理层看的 dashboard。

装好数据源之后——[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的用户都可用——选择 Dynatrace API Type（`SaaS`，或者 on-prem 的 Managed Cluster，后者还要填 Domain），再填上 Environment ID、API token 即可。

配好这些信息之后，你可以把数据源设置页切到 Dashboards 标签，导入一个 quick-start dashboard 作为起点：

导入完成后，Dynatrace 的数据立刻就会出现在 Grafana dashboard 里。

![Dynatrace 插件的数据通路：Grafana 后端持 token 调 Metrics API v2，插件把返回结果转成 DataFrame 交给面板渲染。](/images/posts/grafana/492-take-a-peek-inside-the-latest-version-of-the-dynatrace-enterprise-plugin-for-grafana/01-flow.svg)

可以把这个 dashboard 当作灵感来源，用 Grafana 的能力重新想象你的指标——比如 [transformations](https://grafana.com/docs/grafana/latest/panels/transform-data/about-transformation/?pg=blog&plcmt=body-txt)，以及各种内置面板类型，例如我们钟爱的 [stat panel](https://grafana.com/docs/grafana/latest/visualizations/stat-panel/?pg=blog&plcmt=body-txt) 和一直很受欢迎的 [gauge panel](https://grafana.com/docs/grafana/latest/visualizations/gauge-panel/?pg=blog&plcmt=body-txt)。

下面看看查询编辑器。Dynatrace 查询编辑器是一套可视化下拉菜单，写查询很省事。先选一个 Metric，输入时字段会自动补全成 metric 名；然后给查询套一个聚合，比如 average 或 max。插件会针对每个 metric 的 label 动态查出可选过滤器，所以你也可以再加过滤条件（例如 `Host = Centaur`）。此外还能给 metric 名设置 alias，让看板的人更容易理解——这个特性下一段细说。

要让人看懂 metric 名，就得起 alias。把鼠标悬停在 tooltip 上能看到可用的 alias 示例：

我们提供两类 alias：第一类是静态 alias，任何查询里都能用，以小写字母开头，例如 `$name`；第二类是动态 alias，会随查询里用到的 metric 变化，以大写字母开头，例如 `$Host`。上面的例子里有四个可用 alias，前三个是静态的，最后一个是动态的。

如果你愿意，也可以直接在 Alias 字段里手打一个固定名字，把 alias 硬编码下来。

Dynatrace 插件还支持 [ad hoc filters](https://grafana.com/docs/grafana/latest/variables/variable-types/add-ad-hoc-filters/?pg=blog&plcmt=body-txt)：不用创建变量、也不用在查询里引用变量，就能给 dashboard 加上 key/value 过滤。关于 Dynatrace 的 ad hoc filters（以及插件的其他全部特性），可以看[文档](https://grafana.com/grafana/plugins/grafana-dynatrace-datasource/?pg=blog&plcmt=body-txt)。

如果你是那种宁愿丢掉 UI 的用户，下面是用配置文件 [provision](https://grafana.com/docs/grafana/latest/administration/provisioning/?pg=blog&plcmt=body-txt) Dynatrace 插件的写法：

```
datasources:
  - name: Dynatrace
    type: grafana-dynatrace-datasource
    access: proxy
    editable: true
    enabled: true
    jsonData:
      apiType: saas or managed
      environmentId:
    secureJsonData:
      apiToken:
    version: 1
```

> 💡 **译注**：`access: proxy` 这一行是 Grafana 数据源的关键设计——它决定查询由 Grafana 后端代发，而不是浏览器直接打 Dynatrace API。走 proxy 有两个实际好处：API token 只存在服务端的 `secureJsonData` 里，永远不会下发到浏览器；同时 Grafana 服务器所在网络只要能访问 Dynatrace，用户坐在哪个网段都不影响出图。这也是为什么 token 要写在 `secureJsonData` 而非 `jsonData`——后者在 `GET /api/datasources` 里是明文可见的。

希望今天的文章对你有用。Dynatrace Enterprise 插件面向 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的用户开放。想了解更多、想上手试试，可以看 [Dynatrace 解决方案页](https://grafana.com/solutions/dynatrace/visualize/?pg=blog&plcmt=body-txt)，或者[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=Dynatrace&pg=blog&plcmt=body-txt)。

Troy 和 Abed，退场！

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——* *[现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=Dynatrace)**，不限指标、日志、trace 和用户数，长期保留，并可用一个 Enterprise 插件。*

---


## 总结

- **接入成本主要在配置，不在建模**：API 类型 + Environment ID + token 三项填完就能导入 quick-start dashboard，不需要先设计数据模型。
- **alias 的大小写是语法而非风格**：小写开头是静态 alias（`$name`），大写开头是动态 alias（`$Host`），写成 `$host` 会拿不到这个 metric 的动态值。
- **ad hoc filters 省掉变量这一层**：临时排查时不必为每个 label 建模板变量，直接在 dashboard 上叠 key/value 过滤即可。
- **token 走 `secureJsonData`、查询走 `access: proxy`**：这两条决定了凭证不会泄漏到浏览器，也让 Grafana 服务器成为唯一的出网口。
- 一句话：这个插件的价值不是「又一个数据源」，而是把 Dynatrace 的 APM 深度带进 Grafana 的统一看板层。
