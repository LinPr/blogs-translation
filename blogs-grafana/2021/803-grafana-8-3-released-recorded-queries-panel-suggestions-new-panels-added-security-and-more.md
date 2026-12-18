# Grafana 8.3 发布：录制查询、面板建议、新面板与安全增强

> 原文标题：Grafana 8.3 released: Recorded queries, panel suggestions, new panels, added security, and more
> 原文链接：https://grafana.com/blog/grafana-8-3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more/
> 发布日期：2021-12-02

---

## 核心要点

- Grafana 8.3 新增 Candlestick（K 线）面板与可视化建议引擎，可视化建议根据面板查询自动推荐图表类型，Enterprise 与 OSS 均可用。
- Recorded queries（Enterprise）把「时间点」查询结果按固定周期（如每 5 秒或每天）写入 Prometheus 兼容后端，ServiceNow、Jira 这类只返回单值的插件也能画出趋势。
- Grafana Alerting 成为 Grafana OSS 的默认告警体验；8.3 新增 contact point 测试，并可接入外部 Prometheus 兼容 alert manager 统一查看。
- Geomap 面板支持多层数据（marker、histogram、geojson 同图叠加，层序可拖拽）；Candlestick 面板内置成交量支持，并可选 OHLC 模式。
- Enterprise 支持从 Amazon KMS、Azure Key Vault 或 Hashicorp Vault 取加密密钥，并改用信封加密（DEK + KEK）管理数据密钥。
- 其他：支持 Amazon CloudWatch Metrics Insights、resource caching 加速查询编辑器的资源类调用、以及不区分角色的合并用户定价。

## 导读

8.3 是 Grafana Labs 一次功能密度很高的版本发布，重点落在三处：让「非时序数据」也能进入时序世界（recorded queries）、让选图不再靠猜（面板建议）、以及把告警和安全密钥管理补齐到企业可用。对 OSS 用户来说，最直接的变化是 Grafana Alerting 成为默认告警界面；对 Enterprise 用户来说，则是 KMS 集成与信封加密把密钥从配置文件里挪了出去。读完可以判断哪些新能力值得立刻升级，哪些需要先改合同或插件配置。

---

Grafana 8.3 来了！

对 Grafana Labs 来说，这是一个令人兴奋的版本。本次发布包含新的 Candlestick 面板、全新的可视化建议引擎、对 AWS Metrics Insights 的支持，以及面向 Grafana Enterprise 用户的 recorded queries。

[获取 8.3](https://grafana.com/get/?utm_source=blog&utm_campaign=v83)

几分钟就能在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 上开始使用 Grafana。我们提供免费与付费的 Grafana Cloud 套餐，覆盖各种用例——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

下面详细看看 8.3 中的重要新功能。

## 录制查询（Enterprise）

Recorded queries 让你把某些非时序查询的结果导出到任何 Prometheus 兼容后端，例如 [Grafana Cloud Metrics](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 或 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=in-text)。这个新功能把「时间点」数据转换为时间序列，让既有数据能以全新的方式轻松可视化。

对于使用[数据源插件](https://grafana.com/grafana/plugins/?pg=blog&plcmt=in-text)的 Enterprise 客户，recorded queries 尤其有用。许多插件——比如 ServiceNow 和 Jira——在某一时刻只返回单个值，例如未关闭工单的数量，或每张工单的平均解决时长。

> 💡 **译注**：为什么要把「一个点」变成「一条序列」？因为 Grafana 的图表、告警和模板变量全都建立在时间序列之上，而 Prometheus 兼容后端只认带时间戳的 series。单值插件返回的是「此刻是多少」，没有历史就无法画趋势、也无法触发「连续 5 分钟高于阈值」这类告警。周期性地把单值查询结果写进时序库，等于给这些数据补上了时间维度；同时它也是昂贵查询的缓存层——把「扫几千条日志算错误率」这类操作放到后台定时执行，面板刷新时只读已落库的结果。

当你录制一个查询时，Grafana 会按周期执行它（比如每 5 秒或每天一次）并记录结果，方便你按时间绘制。这对开销很大的查询同样有用，例如从日志推导出的指标。

现在，不必为了计算错误率这类单个指标而反复遍历成千上万条日志：你可以在 Grafana 里后台运行该查询、把结果存下来，随后加载图表会快得多。

如何在 Grafana 中开启并使用它，请参阅文档中的 [Recorded Queries](https://grafana.com/docs/grafana/next/enterprise/recorded-queries/?src=youtube&mdm=osm&camp=m46bppE3alc&tech=target&pg=graf&plcmt=top-promo-banner)。

## 面板建议（Enterprise 与 OSS）

一开始就选对可视化方式并不容易。Grafana 现在会基于你的面板查询给出可视化建议，让你更快跳到适合这组数据的图表类型。可视化建议对探索替代视图和选项同样有用。

## 新的 Candlestick 面板（Enterprise 与 OSS）

Candlestick 面板是 Grafana 令人兴奋的新成员，它为金融数据带来了一个常用的可视化工具。该面板原生支持成交量，也能复用从 Time Series 面板继承来的能力，绘制任意附加的时间序列数据——例如简单移动平均线、布林带上轨与下轨等等。它还提供 OHLC（Open、High、Low、Close，开高低收）选项，使这个面板远不止是简单的 K 线图。

## Geomap 支持多数据图层（Enterprise 与 OSS）

我们为 Geomap 面板增加了多数据图层，使构建丰富的多图层地理可视化变得简单。更新后的 Geomap 面板可以在同一个面板里轻松创建 marker、histogram 和 geojson 三种图层。图层顺序可拖拽调整，标记图标可以从 Geomap 面板自带的大量图标中挑选。

## Grafana Alerting 正式落地（OSS）

Grafana Alerting 现在是 Grafana OSS 的默认告警体验。所有 8.3+ 的全新安装都会包含我们下一代的 [Grafana Alerting](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=grafana-8-3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more&plcmt=in-text) 界面与功能。v8.3 新增了 contact point 测试能力。我们还支持把外部的、Prometheus 兼容的 alert manager 接入 Grafana Alerting，确保你在一个视图里看到所有需要关注的关键告警。更多细节请参阅[告警文档](https://grafana.com/docs/grafana/latest/alerting/?pg=grafana-8-3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more&plcmt=in-text)。

## 支持 Amazon CloudWatch Metrics Insights（OSS 与 Enterprise）

Grafana 与 [Amazon Managed Grafana](https://grafana.com/blog/2020/12/15/announcing-amazon-managed-service-for-grafana/?pg=grafana-8-3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more&plcmt=in-text) 现在支持 [Amazon CloudWatch Metrics Insights](https://aws.amazon.com/about-aws/whats-new/2021/11/amazon-cloudwatch-metrics-insights-preview/)——一个快速、灵活、基于 SQL 的查询引擎，可让你实时在数百万条运维指标中识别趋势与模式。

你可以在 [AWS CloudWatch 插件](https://grafana.com/docs/grafana/latest/datasources/aws-cloudwatch/?pg=blog&plcmt=in-text) 中使用 Metrics Insights。使用这项新功能只需要选择 Metric Query 查询类型。Metric Query 类型有两种模式：Builder 模式与 Code editor 模式。

下面的示例展示了如何用新的 Metrics Insights 能力查看平均 CPU 利用率最高的前 5 个实例，按最大值降序排列。代码编辑器内置自动补全，在编写查询的全过程中都会给出建议。

## 从密钥管理服务获取加密密钥（Enterprise）

Grafana 的数据库里存放着敏感信息，例如用于查询数据源、发送告警通知以及执行 Grafana 内其他功能的凭据。这些敏感信息用密钥加密，而密钥通常存放在 Grafana 的配置文件中。

现在你可以从 Amazon KMS、Azure Key Vault 或 [Hashicorp Vault](https://grafana.com/blog/2021/11/02/introducing-new-integrations-to-make-it-easier-to-monitor-vault-with-grafana/?pg=grafana-8-3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more&plcmt=in-text) 获取加密密钥。这样你就能集中管理 Grafana 的加密密钥，降低泄漏风险。

为了支持这一能力，我们把 Grafana Enterprise 升级为使用信封加密（envelope encryption），它在加密过程中加入一层间接寻址，与 KMS 集成互补。

Grafana 不再用单一密钥加密所有敏感信息，而是用一组称为数据加密密钥（data encryption keys，DEK）的密钥来加密它们。这些 DEK 本身再由单一密钥加密密钥（key encryption key，KEK）加密。借助信封加密，你可以把 KEK 存放在 KMS 中，同时仍然用存放在 Grafana 数据库内的 DEK 快速加解密数据。

> 💡 **译注**：信封加密解决的是「密钥放在哪里」和「换密钥有多贵」这两个问题。如果所有密文都由同一把 KEK 直接加密，那么密钥一旦轮换，就必须把库里每一条密文解密再重新加密，既慢又容易中断；而且 KEK 必须常驻进程内存，暴露面很大。改成两层之后，轮换只需重加密那一小把 DEK（数据量极小），海量密文完全不动；KMS 只需在启动或轮换时被调用一次，不必参与每次读写。换句话说，KMS 保护的是「密钥的密钥」，DEK 保护的才是数据。

## 按用户统一计费，不再区分权限（Enterprise）

你是否厌倦了因为许可证只允许一定数量的 Viewer、Editor 或 Admin 而反复调整用户权限？我们也是。

我们在 Grafana Enterprise 中支持了合并用户定价（combined user pricing）：所有用户价格相同，并归入同一个许可桶。这是一个特定的许可选项，需要在合同中更新。

更多信息请参阅我们的[许可文档](https://grafana.com/docs/grafana/latest/enterprise/license/license-restrictions/?pg=blog&plcmt=in-text)。要切换到合并用户定价，请联系你的 Grafana Labs 客户团队。

## 用 resource caching 更快地编写仪表盘（Enterprise）

你的查询编辑器变快了。

[查询缓存（query caching）](https://grafana.com/docs/grafana/latest/enterprise/query-caching/?pg=blog&plcmt=in-text) 通过减少对数据源的重复查询来提升查询性能，有时还能降低成本。

resource caching 做的是同样的事，只不过对象是资源类调用，例如在 AppDynamics 编辑器中获取应用列表、从 Datadog 获取指标列表，或填充模板变量下拉框里的候选值。这让每个在 Grafana 中编写查询的人都获得更顺畅的体验。

## 获取更多信息

想快速了解更多新功能，请查看 [8.3 新特性](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v8-3/?pg=blog&plcmt=in-text) 页面。完整的新功能、变更与缺陷修复列表，请参阅文档与[发布说明](https://grafana.com/docs/grafana/next/release-notes/release-notes-8-3-0/?pg=blog&plcmt=in-text)。

欢迎加入我们的[社区论坛](https://community.grafana.com/?pg=grafana-8-3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more&plcmt=in-text)，讨论任何新功能、工作流，或如何把这些变化融入你的仪表盘、查询与可视化。

## 升级 Grafana

[今天就在云端下载或试用 Grafana 8.3](https://grafana.com/get/?utm_source=blog&utm_campaign=v83&pg=grafana-8-3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more&plcmt=in-text)。

关于升级 Grafana 安装的更多信息，请参阅[升级指南](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=blog&plcmt=in-text)。

## 感谢社区！

衷心感谢所有通过提交 PR、缺陷报告和反馈做出贡献的 Grafana 用户！

---

## 总结

- **升级前先确认落在哪套告警界面上**：8.3 起 Grafana Alerting 是 OSS 的默认告警体验，原文明确说「全新安装都会包含」；存量实例升级后要对照告警文档核对现有 dashboard alert 与 notification channel 的归宿，别假设升级后行为不变。
- **recorded queries 是「昂贵查询的物化视图」**，不是实时数据：结果取决于你设定的执行周期，短于周期的变更会被抹平；同时它只写 Prometheus 兼容后端，需要先有对应的 metrics 数据源。
- **信封加密只有在 KMS 可达时才有意义**：启动阶段取不到 KEK，Grafana 无法解密数据源凭据与告警通知配置，因此要把 KMS 的可用性和网络策略当成 Grafana 的核心依赖来对待。
- **面板建议与 resource caching 都依赖插件侧支持**：建议质量取决于查询返回的字段结构，resource caching 只覆盖被插件标记为资源调用的请求，别指望它对所有编辑器都提速。
- **合并用户定价是合同项，不是开关**：控制台里没有对应按钮，必须由客户团队改合同后才会出现在许可证里。
