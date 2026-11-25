# 社区聚焦：BigQuery 插件

> 原文标题：Community Spotlight: BigQuery Plugin
> 原文链接：https://grafana.com/blog/community-spotlight-bigquery-plugin/
> 发布日期：2019-06-26

---

## 核心要点

- Grafana 社区系列「Community Spotlight」第一期，主角是 DoiT International 团队开发的 [BigQuery 数据源插件](https://github.com/doitintl/bigquery-grafana)。
- 插件动机来自 Grafana 社区的功能投票：对接 BigQuery 是呼声最高的需求之一，而 BigQuery 自带的 Google 可视化能力弱于 Grafana，有客户甚至在用 Google Sheets 画 BigQuery 的图。
- 作者 Aviv Laufer 是第一次写 TypeScript、第一次写 Grafana 插件，边读其他插件源码边逆向 Grafana 代码库，前后约六周（断续投入）完成。
- 上线后有「不止一小撮」客户在用，包括以色列的一些大公司；社区最集中的功能请求是告警（alerts）。
- DoiT 的取舍逻辑是「先找共性问题，再决定是否开源解决」，因此这大概率不是他们最后一个 Grafana 插件。

## 导读

这是一篇产品与作者侧写，不是教程，但它记录了一个社区插件从需求到落地的完整链路：需求来自 Grafana 的功能投票和客户的实际将就（用 Google Sheets 画图），实现靠逆向已有插件，落地靠 DoiT 客户先吃自己的狗粮。读完你能知道 2019 年 Grafana 插件开发的真实门槛在哪里——不是 TypeScript 或前端框架，而是缺乏一份讲清楚「怎么写插件」的文档；也能理解为什么「一个可视化工具打通多个数据源」对做云成本分析的公司是刚需。

---

Grafana 社区总能搞出些相当酷的东西，我们打算时不时挑一些来做聚焦。今天从 [DoiT International](https://www.doit-intl.com/labs/) 团队开发的 [BigQuery 数据源插件](https://github.com/doitintl/bigquery-grafana) 开始。

> 💡 **译注**：Grafana 插件分三类——datasource（把某种数据库接进来）、panel（新的可视化形式）、app（把多个 dashboard 与 datasource 打包成一套）。BigQuery 插件属于第一类：它要把 Grafana 的查询编辑器翻译成 BigQuery SQL、在服务端代持凭证、把返回的行转成 Grafana 能画的数据结构。这也是为什么它的难点不在前端画图，而在查询模型与鉴权。

DoiT 是 Google Cloud 和 AWS 的 reseller，帮企业从 on premise 上云，或者从一家云厂商迁到另一家。"我们主要帮公司做架构评审、帮他们解决问题，"DoiT 的 Principal Reliability Engineer [Aviv Laufer](https://github.com/avivl) 说。"当某个问题在好几个客户身上都出现时，我会试着用通用的方式解决它，并把它作为开源方案提供出去。"

BigQuery 插件就是这么来的——DoiT 的很多客户都在用 BigQuery。"我们在 Grafana 社区里挺活跃的，看到 Grafana 得票最高的功能之一就是对接 BigQuery 数据库的 connector，"他说。"BigQuery 自带 Google 的数据可视化，至少以我的经验，它不如 Grafana 好用。我们有些客户居然在用 Google Sheets 给 BigQuery 画图！而很多客户本来就在用 Grafana 做别的事情。我很喜欢「一个可视化工具打通多个数据源」这件事。"

于是 Laufer 决定动手，前后断续投入约六周，插件发布了。那是他第一次用 TypeScript 写代码，也是第一次给 Grafana 写插件。他说 Grafana 关于「如何写插件」的文档还有"改进空间"，所以他选择"逆向几个别的插件、翻 Grafana 的代码，搞清楚我能做什么、该怎么做。最后它跑起来了"。

*（原文此处配图：用 dashboard 可视化 BigQuery 里的 Google Cloud Billing 数据）*

插件发布之后，"不止一小撮" DoiT 客户——包括以色列的一些大公司——在用它，世界各地也有不少人在下载、在 GitHub 上开 issue、提功能需求。（一个常见请求：告警。）

"我们希望听到更多建议、更多功能需求，"Laufer 说。"我们想听社区的反馈。我们想把这个产品做得更好。"

而且这大概不会是 DoiT 团队最后一个 Grafana 插件。"如果有东西能同时让我们的客户和社区受益，我们大概率会做，"他说。"我们先找问题，再看能不能给出解法。我们手上还有很多别的方案，全都是开源的。"

## 总结

- 插件类项目的起点通常是「社区投票 + 客户正在将就的方案」，BigQuery 插件对应的就是将就方案 Google Sheets。
- 2019 年写 Grafana 插件的主要成本在文档缺失，而不是语言或框架；逆向现有插件是当时最有效的入门路径。
- 六周的断续投入足以做出一个可用的数据源插件，但「可用」与「完整」之间差着告警这类高频请求。
- 从 reseller 视角看，开源插件的价值是把自己的交付经验固化成可复用的通用件，而不是一次性客户定制。
- 插件生态的缺口往往由服务商而不是平台方补上——平台方提供 API 与投票入口，服务商提供实现。
