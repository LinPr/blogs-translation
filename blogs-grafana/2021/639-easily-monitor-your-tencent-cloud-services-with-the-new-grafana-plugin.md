# 用新的 Grafana 插件轻松监控腾讯云服务

> 原文标题：Easily monitor your Tencent Cloud services with the new Grafana plugin
> 原文链接：https://grafana.com/blog/easily-monitor-your-tencent-cloud-services-with-the-new-grafana-plugin/
> 发布日期：2021-04-15

---

## 核心要点

- Grafana 插件目录新增腾讯云团队开发的 Tencent Cloud Monitor App 插件，覆盖 CVM 云服务器、TencentDB 云数据库等一批腾讯云服务。
- 插件通过腾讯云监控 API（3.0）拉取指标，并自带开箱即用的 dashboard 模板，装完填凭证就能看板。
- 这是典型的 partner-developed 插件：由熟悉产品的团队开发，把「该关注哪些指标」这件事前置到模板里。
- 插件同时兼容开源版 Grafana 与 Grafana Enterprise，前者免费，后者在此之上附带 Splunk、New Relic、MongoDB、ServiceNow、Oracle、Snowflake 等商业数据源支持。
- 上手路径只有三步：装 Grafana、装插件、填凭证并勾选要拉取的服务。

## 导读

这是一篇插件上架公告，回答的是「在腾讯云上跑业务的人，怎么用 Grafana 把云监控数据接进来」。结论是这件事已经从「自己写 exporter 或脚本」变成了「装一个 app 插件 + 填凭证」：插件通过腾讯云监控 API 3.0 取指标，并附带现成的 dashboard 模板，因此不需要用户自己决定该采哪些指标。读完你会知道这个插件的技术取数方式、它依赖的权限模型，以及为什么 Grafana 官方认为第三方团队开发的插件往往比自己写得更贴合产品。

---

插件让 Grafana 用户更快拿到价值。点几下鼠标，你就能开始对接你和企业已经在用的各种数据存储——然后在同一个 Grafana dashboard 里把它们全部看到。

我非常喜欢合作伙伴开发的插件，原因有几个，其中最看重的是领域专业性。还有谁比把产品摸透的团队更适合开发它的插件呢？搞清楚到底该关注哪些数据是要花时间的——或者，你可以让专家来带你。

所以我很高兴地宣布，由腾讯云团队开发的 [Tencent Cloud Monitor App 插件](https://grafana.com/grafana/plugins/tencentcloud-monitor-app/?pg=easily-monitor-your-tencent-cloud-services-with-the-new-grafana-plugin&plcmt=in-text)进入了 Grafana 插件目录。

腾讯云是一家公有云服务商，把腾讯的基础设施建设能力与它庞大用户平台和生态的优势结合起来。各行各业的组织都在用腾讯云承载自己的基础设施需求。

## 腾讯云插件的好处

这个 app 插件让你可以监控一长串腾讯云服务的性能和负载特征，包括云服务器（CVM）和云数据库（TencentDB）。[受支持服务的完整列表在这里](https://github.com/TencentCloud/tencentcloud-monitor-grafana-app/blob/master/README.en-US.md#introduction)。

功能上，插件借助腾讯云监控 API（3.0）获取指标。此外，它自带 dashboard 模板，为这些服务的性能与负载监控提供开箱即用的体验，例如一个现成的云服务器（CVM）监控 dashboard，装好插件后直接可用。

## 如何开始

如果你是腾讯云用户，可以很容易地用 Grafana 开始监控你的环境。你只需要把 [Grafana 软件下载并安装](https://grafana.com/grafana/download?pg=get&plcmt=selfmanaged-box1-cta1)到任选的操作系统上（我们支持大多数平台），然后在 Grafana 跑起来之后装上 Tencent Cloud Monitor App 插件。接下来，配置只是输入凭证、并指明你想拉取哪些服务。

详细的安装步骤见[安装文档](https://grafana.com/grafana/plugins/tencentcloud-monitor-app/?tab=installation)。该插件同时兼容开源版 Grafana 和 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=easily-monitor-your-tencent-cloud-services-with-the-new-grafana-plugin&plcmt=in-text)——后者是 Grafana 的增强版本，包含企业级功能、技术支持，以及针对 Splunk、New Relic、MongoDB、ServiceNow、Oracle、Snowflake 等其他商业工具的数据源插件。

如果你有兴趣试试腾讯云，可以[在这里了解更多](https://intl.cloud.tencent.com/product)。

有了这个新插件，腾讯云用户可以利用 Grafana 监控能力的强大与易用，提升自己的腾讯云使用体验。试一下，然后告诉我们你的想法！

> 💡 **译注**：为什么「合作伙伴开发」在 Grafana 的插件生态里是件值得专门写一篇公告的事？因为数据源插件的真正门槛不在 Grafana 那一侧——写一个实现 `QueryData` 的后端并不难，难的是知道这个云厂商的监控 API 里哪些指标有维度爆炸风险、哪些指标按五分钟粒度聚合、哪些服务需要先开通监控才有数据。这些知识只在厂商手里。插件目录把这类插件收进来，等于把「每接一个云都要重新踩一遍的坑」变成一次性的公共资产；而对云厂商来说，进入 Grafana 目录也是一次低成本的分发。

---

## 总结

- **取数方式是拉模式**：插件走腾讯云监控 API 3.0，由 Grafana 侧发起查询，因此不需要在腾讯云内部署采集 agent，但查询频率和面板数量会直接影响 API 调用量与限流。
- **模板是这类 app 插件的核心价值**：指标选择、面板布局、告警阈值的默认值都封装在 dashboard 模板里，用户拿到的不是空面板而是「已经知道该看什么」的视图。
- **免费版与企业版的分界在数据源**：插件本身两种版本都能用，差别在 Enterprise 额外提供的商业数据源（Splunk、New Relic、Oracle 等），与这个腾讯云插件无关。
- **凭证应按最小权限发放**：接入时给的是腾讯云 API 密钥，按最小权限原则应只授予监控读取类权限的子账号密钥，而不是主账号密钥。
- 一句话：这篇公告的价值不在插件本身多复杂，而在于它把「接一朵中国云」的成本压到了三步之内。
