# Grafana v6.2 发布

> 原文标题：Grafana v6.2 Released
> 原文链接：https://grafana.com/blog/grafana-v6-2-released/
> 发布日期：2019-05-23

---

## 核心要点

- 数据源密码与 basic auth 密码默认加密存放在 `secureJsonData` 中，不再明文落库。
- 为缓解 Clickjacking 风险，默认不再允许把 Grafana 嵌入其他页面；浏览器缓存对整页请求关闭，避免登出后敏感信息仍在本地缓存。
- Provisioning 工作流增强：支持环境变量、支持不重启 Grafana 重载配置，且不再允许删除通过 provisioning 生成的 dashboard。
- 新增核心 panel Bar Gauge，与 Gauge 共享几乎全部选项，提供 Basic / Gradient / Retro LED 三种显示模式；同时官方支持 Elasticsearch 7。
- 引入 panel 懒加载：视口外的 panel 不再发出数据查询，显著降低打开大 dashboard 时对数据源后端的压力。
- Panel 无标题时，可视化内容可以使用整个 panel 高度。

## 导读

这是 Grafana 6.2 的发布说明，回答「这一版值不值得升级、升上去要注意什么」。内容分两块：安全与运维侧的默认行为变化（密码加密、禁止嵌入、缓存策略、provisioning 增强），以及可视化与性能侧的改进（Bar Gauge、Elasticsearch 7、panel 懒加载、无标题 panel）。结论是这一版升级收益明显，但有两处默认值会改变现有部署的行为，必须先读 upgrade notes。读完你能判断自己环境里哪些地方会受影响，以及七月一号那个包仓库切换的截止时间。

---

## v6.2 稳定版发布！

又到了 Grafana 出新版本的时候。Grafana 6.2 包含了安全性改进、增强的 provisioning 工作流、全新的 Bar Gauge panel、对 Elasticsearch 7 的支持，以及 panel 懒加载等一堆东西。

## Grafana v6.2 里有什么新东西

- [安全性改进](#improved-security)——数据源密码现在默认加密。
- [增强的 provisioning 工作流](#provisioning)——支持环境变量，并且可以重载配置而无需重启 Grafana。
- [Bar Gauge Panel](#bar-gauge-panel)——一个令人兴奋的新 panel，进入 Grafana 核心。
- [无标题 panel](#panels-without-title)的改进。
- 对[视口外 panel 的懒加载](#lazy-loading-of-panels-out-of-view)。

*（按钮：立即下载 Grafana 6.2）*

看看 v6.2 部分新特性的[演示 dashboard](https://play.grafana.org/d/ZvPm55mWk/new-features-in-v6-2?orgId=1)。

### 安全性改进

数据源现在默认把密码与 basic auth 密码以加密形式存放在 `secureJsonData` 中。已存在的、密码未加密的数据源会继续正常工作。如何把现有数据源迁移到加密存储，请阅读[升级说明](https://grafana.com/docs/installation/upgrading/?pg=grafana-v6-2-released&plcmt=in-text#upgrading-to-v6-2)。

为缓解 [Clickjacking](https://www.owasp.org/index.php/Clickjacking) 风险，默认不再允许嵌入 Grafana。这会对你的部署产生什么影响，详见[升级说明](https://grafana.com/docs/installation/upgrading/?pg=grafana-v6-2-released&plcmt=in-text#upgrading-to-v6-2)。

为缓解用户登出后敏感信息仍被浏览器缓存的风险，现在对整页请求禁用了浏览器缓存。

> 💡 **译注**：这里的「加密」不是自带密钥的独立密码库，它依赖 `grafana.ini` 里的 `secret_key`（未显式配置时会由 Grafana 生成一个写到配置文件里）。也就是说，密钥和密文在同一个安装目录里——它能挡住的是「备份文件、日志、数据库快照泄露后直接读出明文密码」这类风险，挡不住拿到了整台机器的人。实践上要记住两点：一是 `secret_key` 一旦更换，此前用旧密钥加密的 `secureJsonData` 就解不开，表现为数据源报认证失败；二是多实例部署必须共享同一个 `secret_key`，否则同一个数据源在不同实例上解密结果不一致。

### Provisioning

- 支持环境变量：详见[使用环境变量](https://grafana.com/docs/administration/provisioning/?pg=grafana-v6-2-released&plcmt=in-text#using-environment-variables)。
- 重载 provisioning 配置：详见 [Admin HTTP API](https://grafana.com/docs/http_api/admin/?pg=grafana-v6-2-released&plcmt=in-text#reload-provisioning-configurations)。
- 不再允许删除通过 provisioning 生成的 dashboard。
- 尝试删除或保存一个通过 provisioning 生成的 dashboard 时，对话框里会显示该文件对应的相对路径。

### 官方支持 Elasticsearch 7

Grafana v6.2 自带对 Elasticsearch v7 的官方支持。详见[在 Grafana 中使用 Elasticsearch](https://grafana.com/docs/features/datasources/elasticsearch/?pg=grafana-v6-2-released&plcmt=in-text#elasticsearch-version)。

### Bar Gauge Panel

Grafana v6.2 带来一个令人兴奋的新 panel！这个名为 Bar Gauge 的新 panel 与现有的 Gauge panel 非常相似，几乎共享它所有的选项。主要区别是 Bar Gauge 对横向与纵向空间的利用都更好，无论横排还是竖排堆叠都更高效。Bar Gauge 还带来三种独特的显示模式：Basic、Gradient 和 Retro LED。想了解这个新 panel 的设计与功能，请读[这篇预览文章](https://grafana.com/blog/2019/04/11/sneak-preview-of-new-visualizations-coming-to-grafana/?pg=grafana-v6-2-released&plcmt=in-text)。

*（图：Retro LED 显示模式）*

*（图：Gradient 模式）*

看看 [Bar Gauge 演示 dashboard](https://play.grafana.org/d/vmie2cmWz/bar-gauge?orgId=1&refresh=10s)。

### 改进的表格数据支持

我们一直在改进新 React panel（Gauge 与 Bar Gauge）里的表格支持，这是持续进行中的工作，最终会落到我们正在做的新版 Graph、Singlestat 和 Table panel 上。但你现在已经能在 Gauge 与 Bar Gauge 里看到效果：不需要任何配置，你就能可视化任意数量的列，或者选择把每一行当作独立的 gauge 来可视化。

### 视口外 panel 的懒加载

这是多年来呼声最高的特性之一，现在终于来了！panel 懒加载意味着 Grafana 不会对视口之外的 panel 发起数据查询。当加载含有大量 panel 的 dashboard 时，这会大幅降低数据源后端的负载。

看看[这个演示 dashboard](https://play.grafana.org/d/ZvPm55mWk/new-features-in-v6-2?orgId=1)，试试新的懒加载特性。

### 无标题 Panel

有时你的 panel 并不需要标题，而那条 panel 头部仍然占着空间，让 singlestat 之类的 panel 看起来别扭、垂直居中也很糟。在 v6.2 里，如果没有 panel 标题，Grafana 会允许 panel 内容（可视化）使用整个 panel 的高度。

看看[这个演示 dashboard](https://play.grafana.org/d/ZvPm55mWk/new-features-in-v6-2?orgId=1)，感受一下无标题 panel 是什么效果。

### 次要特性与修复

这个版本包含大量小特性与修复：

- Explore：增加用户时区支持，支持对失败的数据源重连，并修复了一个在加载 Histogram 指标时会杀掉 [Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-v6-2-released&plcmt=in-text) 实例的问题。
- Alerting：支持配置 timeout 时长与重试次数。详见[配置](https://grafana.com/docs/installation/configuration/?pg=grafana-v6-2-released&plcmt=in-text#evaluation-timeout-seconds)。
- Azure Monitor：支持每个数据源配置多个 subscription。
- Elasticsearch：一个小 bug 修复，让百分位指标能在 table panel 里正确显示。
- InfluxDB：支持 POST HTTP 方法。
- CloudWatch：修复了 v6.1 里默认 alias 消失的重要问题。
- Search：查看 dashboard 时，搜索默认在 dashboard 所在 folder 的范围内生效。

### 移除旧的、已废弃的包仓库

五个月前，我们废弃了旧的软件包云仓库，[替换成](https://grafana.com/blog/2019/01/05/moving-to-packages.grafana.com/?pg=grafana-v6-2-released&plcmt=in-text)了我们自己的仓库。我们会在 7 月 1 日移除旧的已废弃仓库。请务必在那之前切换到新仓库。新仓库包含了我们所有旧版本，所以你不必为了切换包仓库而专门升级。

## Changelog

完整的新特性、变更与 bug 修复列表，请看 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 下载

前往[下载页面](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=v62&pg=grafana-v6-2-released&plcmt=in-text)获取下载链接与说明。

## 升级

请阅读重要的[升级说明](https://grafana.com/docs/installation/upgrading/?pg=grafana-v6-2-released&plcmt=in-text#upgrading-to-v6-2)。

## 致谢

非常感谢所有通过提交 PR、bug 报告和反馈来贡献的 Grafana 用户！

## 总结

- 这一版最该先看的是两处默认值变化：数据源密码默认加密、默认禁止嵌入（`allow_embedding`）。前者升级后旧明文密码仍可用，但要迁移；后者会让「把 panel 嵌进内部系统」的用法直接失效。
- `secureJsonData` 的加密依赖 `secret_key`：多实例要共享同一份密钥，换密钥会导致既有密码解不开。
- Panel 懒加载是这一版对大规模部署最实际的收益——视口外的 panel 不再查询，数据源压力随「同时可见的 panel 数」而不是「dashboard 里的 panel 总数」增长。
- Bar Gauge 是 Gauge 的补充而非替代：共享选项、三种显示模式，垂直/水平堆叠的空间效率更好。
- 运维侧两件带期限的事：7 月 1 日前切换到新包仓库（不强制升级版本），以及确认 provisioning 生成的 dashboard 不再被误删（现在会显式阻止）。
- Provisioning 支持环境变量与热重载，是把配置纳入代码化管理的关键一步，但也意味着「谁改了文件」比「谁点了 UI」更难追溯，需要配合版本控制。
