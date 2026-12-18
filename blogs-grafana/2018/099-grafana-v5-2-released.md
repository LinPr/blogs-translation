# Grafana v5.2 正式发布

> 原文标题：Grafana v5.2 Released
> 原文链接：https://grafana.com/blog/grafana-v5-2-released/
> 发布日期：2018-06-28

---

## 核心要点

- 5.2 只装了两个「社区喊了很久」的特性：**Elasticsearch 告警**和 **ARM 原生构建**，前者让日志搜索型数据源第一次进入告警体系。
- ARM 支持覆盖 ARMv7（x32）与 ARM64（x64）；同一套改进后的构建流水线还让 MacOS/Darwin 与 Windows 的 x64 二进制在 stable 与 nightly 中自动构建发布。
- Docker 镜像开始支持 Docker secrets，敏感配置可以用文件挂载注入，不必再写进环境变量或明文配置。
- 从 5.2 起，用默认管理密码登录会被强制弹出改密表单；Prometheus 数据源把查询起止时间对齐到 step 的整数倍，避免 `rate` 类表达式在刷新时曲线乱跳。
- InfluxDB 数据源支持 `mode` 函数（取字段值中出现次数最多的值），告警通知渠道新增 Discord。
- 破坏性行为变更只有一条：修改过的时间范围和模板变量**默认不再随 dashboard 保存**，要保存必须显式勾选。

## 导读

这是 Grafana v5.2 的官方发布公告，回答的是「5.1 磨完边之后，5.2 补了什么」这个问题。答案很集中：两个长期被请求的能力——Elasticsearch 告警与 ARM 原生包——再加上一圈安全与体验修正。这篇文章的价值不在于功能罗列，而在于它标出了两处容易被忽略的默认行为变更：时间范围和变量默认不再保存，以及默认密码登录会被拦下来改密。前者会让习惯「随手改个时间范围就存盘」的人误以为配置丢了，后者会影响自动化脚本用 admin 默认密码直连的场景。读完你能判断这次升级要不要改现有 dashboard 的存盘习惯，也能知道哪些平台的包从此是官方构建而不是社区维护的。

---

## v5.2 稳定版发布

刚刚过去的 5.1 版本重点是把 5.0 留下的粗糙边角磨平。Grafana 5.2 的主要亮点则是两个被反复请求、等了很久的特性：

- **Elasticsearch 告警**
- **Grafana 的 ARM 原生构建**

**立即下载 Grafana 5.2**

## 发布亮点

本次包含两个新的大特性：Elasticsearch 告警和 Grafana 的 ARM 原生构建。

另一个亮点是 Grafana 的 docker 容器现在支持 Docker secrets，这应当能让「向 Grafana 提供敏感配置数据」这件事更安全。

我们从了不起的社区收到了大量有用的改进建议、bug 报告和 Pull Request。谢谢大家！更多细节见[完整 changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

- [Elasticsearch 告警](#elasticsearch-告警)终于来了！
- [ARM 原生构建](#arm-原生构建)Grafana 原生构建覆盖了多得多的平台！
- [改进的 Docker 镜像](#改进的-docker-镜像)支持 docker secrets
- [安全](#安全)让你的 Grafana 实例更安全
- [Prometheus](#prometheus)对齐方面的增强
- [InfluxDB](#influxdb)现在支持 `mode` 函数
- [告警](#discord)新增 Discord 类型的告警通知渠道
- [Dashboard 与面板](#dashboard-与面板)保存与导入的改进

## Elasticsearch 告警

Grafana v5.2 附带更新后的 Elasticsearch 数据源，支持告警。Elasticsearch 的告警支持是社区呼声最高的特性之一，现在它终于来了。请试用并告诉我们你的想法。

> 💡 **译注**：Elasticsearch 告警之所以拖到 5.2 才做，难点不在「发通知」而在「判定条件怎么表达」。指标类数据源的告警本质是「对一个数值序列套阈值」，而 ES 的查询返回的是文档集合或聚合桶，Grafana 必须先把它规约成一个可判定的数值/序列（例如按时间分桶后的 doc_count），再走统一的告警评估器。这也解释了为什么同期的告警能力总是先出现在 Prometheus、Graphite 这类「天然返回时间序列」的数据源上。

## ARM 原生构建

Grafana v5.2 带来改进后、支持跨平台的构建流水线。这让 Grafana 可以为 ARMv7（x32）与 ARM64（x64）做原生构建。请试用并告诉我们你的想法。

我们盼 ARM 原生构建已经盼了很久。在了不起的社区帮助下，它终于可用了。我们要特别感谢 [fg2it](https://github.com/fg2it)：过去两年他一直在维护非官方的 Grafana ARM 构建，并为跨平台支持做了大量工作。

改进后的流水线还有一个很好的副产品：MacOS/Darwin（x64）与 Windows（x64）的二进制现在会在 stable 与 nightly 两种构建中自动产出并发布。

## 改进的 Docker 镜像

Grafana docker 镜像新增对 Docker secrets 的支持，让你可以通过文件向 Grafana 提供配置。更多信息见[使用 Docker 安装的文档](https://grafana.com/docs/installation/docker/?pg=grafana-v5-2-released&plcmt=in-text#reading-secrets-from-files-support-for-docker-secrets)。

> 💡 **译注**：Docker secrets 之所以比环境变量「更安全」，是因为它把密钥以文件形式挂进容器（通常是 `/run/secrets/<name>`），而环境变量会出现在 `docker inspect`、`/proc/1/environ` 以及各种编排系统的 UI 里，随手一个截图或工单附件就泄露了。代价是 Grafana 的配置项必须写成 `$__file{/run/secrets/xxx}` 这种读文件的语法——这份支持正是 5.2 才补上的。

## 安全

从 Grafana v5.2 开始，当你用默认密码以管理员账号登录时，会被展示一个修改密码的表单。我们希望这能鼓励用户遵循 Grafana 的最佳实践，改掉默认的管理员密码。

## Prometheus

[Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-v5-2-released&plcmt=in-text) 数据源现在会把发给 Prometheus 的查询起止时间对齐到 step 上，从而保证带 *rate* 类函数的 PromQL 表达式得到一致的结果，也就避免了刷新页面时曲线来回跳动。

## InfluxDB

InfluxDB 数据源现在支持 *mode* 函数，它返回一串字段值中出现次数最多的那个值。

## Discord

应广大用户要求，Grafana 现在支持 [Discord](https://discordapp.com/) 类型的告警通知渠道。

## Dashboard 与面板

### 修改过的时间范围与变量默认不再保存

从 Grafana v5.2 开始，修改过的时间范围或变量默认不再被保存。要保存修改后的时间范围或变量，你需要在保存 dashboard 时主动勾选对应选项（见截图）。我们希望这样能让 dashboard 里的时间与变量更容易保持一组「合理的默认值」，并在你确实想覆盖这些设置时更明确。

> 💡 **译注**：这是一条安静的行为变更，但影响面很大。以前 Grafana 把「当前时间范围/变量」当作 dashboard 状态的一部分直接写进 JSON，于是任何人调一下相对时间（比如从 `last 6h` 改成 `last 24h`）再保存，就会把别人的视图也改掉，而且因为时间范围被固化成了绝对区间，dashboard 过几天就「过期」了。改成默认不保存之后，dashboard 的 JSON 才真正回到「定义」而非「某次查看留下的快照」。

### 导入 dashboard 的改进

Grafana v5.2 支持在导入 dashboard 时指定一个已存在的文件夹，或新建一个文件夹——这是自 Grafana v5.0 引入 dashboard 文件夹与权限以来的一个久等特性。导入 dashboard 页面也做了一些整体改进，现在应当能更清楚地提示某次导入是否会覆盖已有的 dashboard。

本次发布还改进了「只在某些文件夹里拥有 editor 或 admin 权限」的用户的体验：对于在组织里拥有 editor 角色、或至少在一个文件夹里拥有编辑权限的用户，*Create Dashboard* 与 *Import Dashboard* 的链接现在会出现在侧边导航、dashboard 搜索以及 manage dashboards/folder 页面上。

## Changelog

完整的特性、变更与 bug 修复列表请看 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 总结

- 5.2 是典型的「补长尾需求」版本：特性只有两个，但都是社区反复投票的项，其余全是安全与默认行为的收紧。
- Elasticsearch 告警把「日志/文档型数据源」纳入了与 Prometheus 同一套告警评估链路，代价是必须先把文档集合规约成可判定的数值序列。
- ARM 原生构建的意义在运维侧：树莓派、ARM 服务器上的 Grafana 从此是官方产物，版本节奏与非 ARM 平台一致，不必再等第三方跟进。
- 真正会让升级「出意外」的不是新特性而是默认行为：时间范围与变量不再随 dashboard 保存、默认密码登录强制改密，这两条都会改变既有习惯，甚至打到用 admin 默认密码做自动化的脚本。
- Prometheus 的 step 对齐修的是「刷新就跳图」这个观感问题，根因是 PromQL 区间向量的求值窗口随起止时间浮点漂移；对齐后同样的时间窗得到同样的采样点。
