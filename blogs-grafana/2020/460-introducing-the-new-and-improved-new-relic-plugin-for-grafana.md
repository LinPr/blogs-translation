# 认识全新升级的 Grafana New Relic 插件

> 原文标题：Introducing the new and improved New Relic plugin for Grafana
> 原文链接：https://grafana.com/blog/introducing-the-new-and-improved-new-relic-plugin-for-grafana/
> 发布日期：2020-07-23

---

## 核心要点

- New Relic 插件 2.0 最实质的改动是模板变量可以直接写 NRQL，取代了以前只能在查询框里输入 `applications/data` 这类关键字做子串匹配的做法。
- 数据源配置随之改变：不再使用 Insights API key，改用 Personal API key（配置里以 `NRAK-` 前缀出现）。
- 配合 Grafana 7.0 的 transformations，可以先在 New Relic 数据上做 math / reduce 聚合，再把结果送进可视化，因此也能给 graph panel 配告警规则。
- 告警阈值建议先用 reduce 算出过去一到两周的均值作为基线，而不是随手挑一个事务耗时数字。
- 插件对 Grafana Cloud 账户用户和持有 Grafana Enterprise 许可的用户开放。

## 导读

这篇是 New Relic 数据源插件 2.0 的功能说明，回答的是「升级之后我能多做什么」。结论有三条：模板变量从关键字匹配升级成写 NRQL，凭据从 Insights API key 换成 Personal API key，以及借助 Grafana 7.0 的 transformations 把 New Relic 数据拉进告警链路。读完你会知道 provisioning 文件该怎么改、告警阈值为什么应该先算基线，以及这个插件到底对哪类账号开放——它既不在 Grafana OSS 里，也不是免费插件。

---

> 本文已更新，以反映 New Relic 数据源插件在 Grafana Cloud 用户可用性方面的变化。

好久不见，Grafana Labs 的 Kelly 和 Regis（也就是 Solutions Engineering 团队的 Christine 和 Eldin）又回来汇报另一款 Grafana Enterprise 插件了：[New Relic](https://grafana.com/grafana/plugins/grafana-newrelic-datasource/?pg=blog&plcmt=body-txt)！

该插件的最新版本，是网络研讨会 [All about Grafana plugins: Visualizing disparate data sources in one place](https://grafana.com/go/grafana-plugins-overview-and-demo-webinar/?pg=blog&plcmt=body-txt) 里讲到的众多主题之一，可以按需点播观看。

## 功能全面升级

New Relic 之所以出名，是因为它提供的数据既有广度又有深度，能让人瞬间「啊哈」一下。现在，Grafana Cloud 账户用户或持有 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的用户，都可以把它添加为数据源，让数据继续留在原地，同时不牺牲你用 Grafana 做可视化与转换的能力。（还没有 Grafana Cloud 账户？[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=NewRelic)。）

### 更可操作的 dashboard

借助新版的插件更新，再加上 [Grafana 7.0](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=blog&plcmt=body-txt) 带来的几个很棒的功能（说的就是 [transformations](https://grafana.com/docs/grafana/latest/panels/transformations/?pg=blog&plcmt=body-txt)），你可以做出「可操作」的 dashboard：它不只能把 New Relic 的数据和来自其他数据源的 metrics、logs、traces 关联起来，还能在数据送进可视化之前，先做额外的 [math](https://grafana.com/docs/grafana/latest/panels/transformations/?pg=blog&plcmt=body-txt) 和 [aggregations](https://grafana.com/docs/grafana/latest/panels/transformations/?pg=blog&plcmt=body-txt) 运算。

### NRQL 里的模板变量

New Relic 插件 2.0 最令人兴奋的改动，大概要数可以用 [NRQL](https://docs.newrelic.com/docs/query-data/nrql-new-relic-query-language/getting-started/introduction-nrql)（New Relic Query Language）来创建[模板变量](https://grafana.com/docs/grafana/latest/variables/templates-and-variables/?pg=blog&plcmt=body-txt)了。在此之前，你只能在查询字段里输入类似下面的写法，以拿到应用或组件的列表：

`applications/data`

这样取回来的，是所有名字里含 `data` 这个词的应用。

现在，你可以在模板变量查询里直接写 NRQL，精确取到想要的值；如果还想进一步过滤，也可以加上带捕获组的正则。

> 💡 **译注**：`applications/data` 是插件自己定义的一套简易语法，只能对应用名做子串匹配——不能加条件、不能聚合、也不能跨实体类型，所以应用一多，下拉框里就是几百个长得差不多的名字。改用 NRQL 之后，变量列表本身变成一次真正的查询（例如用 `SELECT uniques(...)` 去事务数据里取实际出现过的应用名），列表会跟着真实流量收敛，而不是跟着「名字里有没有这个词」膨胀。

由于这项改进，我们也修改了在 Grafana 里配置 New Relic 数据源的方式：不再使用 Insights API key，而是改用 [Personal API key](https://docs.newrelic.com/docs/apis/get-started/intro-apis/types-new-relic-api-keys#personal-api-key)。

> 💡 **译注**：这里换 key 不是随手升级，而是查询接口换了。Insights API key 的权限范围限于 Insights 的事件查询接口，而 NRQL 查询走的是另一套用户级 API，必须用 scope 更大的 Personal API key。这也是为什么下面的 provisioning 示例里，`apiKey`（`NRAA-` 前缀）之外还多了一个 `personalApiKey`（`NRAK-` 前缀）——只填旧的那把 key，变量查询会直接失败。

如果你更习惯抛开 UI，用配置文件来 [provision](https://grafana.com/docs/grafana/latest/administration/provisioning/?pg=blog&plcmt=body-txt) New Relic 插件，写法如下：

```yaml
datasources:
  - name: NewRelic
    type: grafana-newrelic-datasource
    access: proxy
    editable: true
    enabled: true
    secureJsonData:
      accountId:
      apiKey: <NRAA-...>
      personalApiKey: <NRAK-...>
    version: 1
```

### 告警

除了在模板变量里用 NRQL，还有一派用户会认为[告警](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)才是 New Relic 插件最新最强的能力（请别逼我们公开站队！）。现在，你可以为 graph panel 设置告警规则，在满足特定阈值时把告警发送到指定的通知渠道。

要说明怎么用 transformations 对 New Relic 数据做告警，一个典型场景是：用 [reduce transformation](https://grafana.com/docs/grafana/latest/panels/transformations/?pg=blog&plcmt=body-txt) 来计算告警阈值（比如应用 web transaction time 的阈值）。与其随便挑一个事务耗时数值去触发告警，不如先求出过去一到两周事务耗时的均值，为某个应用「健康的事务耗时应该是多少」建立一个有数据依据的基线。

## 进一步了解 New Relic 插件

New Relic 插件对 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账户用户和持有 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的用户开放。想了解更多或开始使用，请查看我们的 [New Relic 解决方案页](https://grafana.com/solutions/new-relic/visualize/?pg=blog&plcmt=body-txt)，或者[联系团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=NewRelic&pg=blog&plcmt=body-txt)。

很高兴又和大家聊了一次，也欢迎在 [Twitter](https://twitter.com/grafana) 上找我们，别见外！

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——*[*现在注册，即可获得 Grafana Cloud Pro 的 14 天免费试用*](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=NewRelic)*，不限 metrics、logs、traces 和用户数，支持长期保留，并可访问一款 Enterprise 插件。*

## 总结

- **升级的核心是变量查询的自由度**：NRQL 让模板变量从「名字里带某个词的列表」变成「真实数据里出现过的值」，这是 2.0 唯一改变日常使用体验的地方。
- **换 key 是破坏性改动**：已有的数据源配置必须补上 Personal API key，否则模板变量查询失效；老的 Insights API key 只能继续服务旧路径。
- **transformations 是告警的前置条件**：reduce 这类 transformation 让「先算基线再定阈值」成为可能，但它只影响送进可视化的数据，原始查询结果并没有被改写。
- **适用边界**：需要 Grafana Cloud 账户或 Grafana Enterprise 许可，Grafana OSS 装不了；数据仍然留在 New Relic，Grafana 通过后端代理访问，不是本地存储。
- 一句话：这个版本把 New Relic 从「能画图的数据源」推到了「能参与告警和变量联动的一等公民」。
