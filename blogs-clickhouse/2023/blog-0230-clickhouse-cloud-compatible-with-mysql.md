# ClickHouse Cloud 现已兼容 MySQL 协议

> 原文标题：ClickHouse Cloud now Compatible with the MySQL Protocol
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-compatible-with-mysql
> 发布日期：2023-10-05
> 原文作者：Ryadh Dahimene

---

## 核心要点

- ClickHouse Cloud 现已支持 MySQL 协议接口，服务启用后对外暴露 `3306` 端口，任何 MySQL 客户端或 BI 工具都能直接连上来。
- 这项能力的直接受益者是**没有原生 ClickHouse 连接器**的工具：Looker Studio、Tableau Online 已可用，Amazon QuickSight 的支持正在开发中。
- MySQL 接口采用 **opt-in**（显式开启）设计，默认不开放，用户需在服务的 connection string 页面手动启用，以缩小 Cloud 服务的默认网络暴露面。
- 连上之后的认证沿用服务默认用户密码；Looker Studio 侧需勾选 "Enable SSL" 并上传 Let's Encrypt 根证书 `isrgrootx1.pem`。
- 官方把它看成双向收益：既补齐 BI 工具生态，也让原本为 MySQL 编写的应用能以较低改造成本迁移到 ClickHouse Cloud 跑大规模分析。

## 导读

这篇短文回答的是一个很具体的问题：客户想用的 BI 工具（Looker Studio、Tableau 等）没有原生 ClickHouse 连接器，而它们又是闭源商业软件、没法靠社区贡献补一个，怎么办。ClickHouse 的答案是复用已有的 MySQL 协议接口——Cloud 上把 `3306` 端口开出来，客户端就把它当成一台 MySQL 来用。文章用 Looker Studio 走了一遍完整配置流程，并给出了后续平台支持的路线。读完你能判断自己的工具链能不能靠这条路接上 ClickHouse，以及需要额外准备什么（证书、端口、账号密码）。

---

ClickHouse 与第三方商业智能（BI）工具、数据可视化平台的兼容性，对于从已存储的数据中提炼洞察至关重要。Superset、Metabase、Grafana 这类工具可以原生连接 ClickHouse，帮助用户借助 ClickHouse 无与伦比的性能与通用性，快速做出有意义、响应迅速的仪表盘和报表。

但有一部分用户部署的工具尚未提供原生 ClickHouse 连接器。这类工具往往是商业闭源方案，也不容易让我们通过提交代码的方式补上原生集成。为满足这一需求，今天我们很高兴地宣布：兼容性可以借助 [ClickHouse 的 MySQL 接口](https://clickhouse.com/docs/en/interfaces/mysql)达成，而该能力现在已可在 ClickHouse Cloud 中使用。截至本文写作时，这一兼容性已支持用户在 ClickHouse 上使用 Looker Studio 和 Tableau Online，对 Amazon QuickSight 的支持正在积极开发中。

（原文此处嵌入了一段 YouTube 视频，可[点击观看](https://www.youtube.com/watch?v=Lb0_f3xAWqE&t=2200s)。）

## 一个具体例子：ClickHouse Cloud 搭配 Google Looker Studio

我们为 ClickHouse Cloud 里的 MySQL 接口设计了一套 opt-in 的体验，目的是默认限制 Cloud 服务的网络暴露面。现在你可以在连接串（connection string）页面切到 MySQL 标签页，决定是否为你的服务启用 MySQL 接口。

![在连接串页面启用 MySQL 协议](https://clickhouse.com/uploads/mysql_protocol_enable_918aa8a730.png)

启用之后，你的 ClickHouse 服务会暴露 `3306` 端口，并给出一条包含专属 MySQL 用户名的 MySQL 连接串。密码与服务默认用户的密码相同。

配置好这些，你就可以打开 [Looker Studio](https://lookerstudio.google.com/)，声明一个新的 MySQL 数据源，并填入刚才给出的凭据。

![在 Looker Studio 中新建 MySQL 数据源](https://clickhouse.com/uploads/looker_mysql_53e2568b78.png)

在 Looker Studio 的界面里，你需要勾选 "Enable SSL" 选项。ClickHouse Cloud 的 SSL 证书由 Let's Encrypt 签发，你可以从[这里](https://letsencrypt.org/certs/isrgrootx1.pem)下载该根证书，上传到 Looker Studio。

![在 Looker Studio 中勾选 Enable SSL 并上传根证书](https://clickhouse.com/uploads/enable_ssl_mysql_42acf992ac.png)

> 💡 **译注**：为什么要单独上传根证书？因为 MySQL 协议接口跑在 Cloud 服务的 TLS 链路上，服务端证书由公共 CA（Let's Encrypt）签发，而 Looker Studio 这类托管产品只会信任它自己内置的信任库——不认这个签发者，握手就会校验失败。所以需要把 ISRG Root X1 根证书显式交给它。这一步在任何"公共 CA 签发的 MySQL 服务 + 托管 BI 工具"的组合里都存在，并不是 ClickHouse 特有的坑；反过来说，如果你用的是原生 ClickHouse 连接器，通常走的是 HTTP/HTTPS 接口，证书校验的路径不一样，就不会碰到这个问题。

就这些！几步操作之后，你就拥有了一条 Looker Studio 与 ClickHouse Cloud 之间走 MySQL 接口的可用连接。另外，你也可以利用这个接口，加速把原本为 MySQL 编写的自研应用迁移到 ClickHouse Cloud，从而在大规模场景下获得更快的分析能力。

![在 Looker Studio 中用 ClickHouse 上的 Hacker News 数据做可视化](https://clickhouse.com/uploads/hackernews_looker_5ab1e4313d.png)

## 接下来是什么？

我们与 Google Looker Studio 和 Tableau Online 对这一特性做了大量测试，并通过修复[大量 issue](https://github.com/ClickHouse/ClickHouse/issues?q=is%3Aissue+%22MySQL%22+author%3Aslvrtrn+) 提升了 ClickHouse 中 MySQL 接口的整体兼容性（感谢 Serge Klochkov 和 Robert Schulze 的出色工作！）。关于 Serge 与团队所做工作及投入的详细描述，见[这篇文章](https://clickhouse.com/blog/mysql-support-in-clickhouse-the-journey)。我们会继续在不同平台上做评估与持续改进，优先级按用户反馈排列。目前我们已经在探索 Microsoft PowerBI 和 Amazon QuickSight。

一如既往，用户反馈对我们极具价值。如果你在某个具体工具或平台上遇到该功能的限制，或者希望我们支持另一个工具，欢迎随时联系我们（[联系表单](https://clickhouse.com/company/contact)、[新建 issue](https://github.com/ClickHouse/ClickHouse/issues/new/choose)）。

## 总结

- **这是一条"绕道兼容"路线**：不要求 BI 工具支持 ClickHouse 原生连接器，而是让 ClickHouse 假装成 MySQL，把 `3306` 端口暴露出去。对闭源工具来说，这是唯一低成本、不需要厂商配合的方案。
- **默认关闭是有意的**：MySQL 接口需要用户在连接串页面手动启用，因为每开一个对外协议端口就多一份攻击面，Cloud 的默认姿态是"少暴露"。
- **配置只有三步**：启用接口拿连接串 → 在 BI 工具里新建 MySQL 数据源 → 勾选 SSL 并上传 Let's Encrypt 根证书。密码沿用服务默认用户密码。
- **能力边界要清楚**：这不是完整的 MySQL 兼容层，只是让常见客户端和查询能跑通；官方仍在按用户反馈逐个平台修复 issue，PowerBI 与 QuickSight 尚未完成。
- 适合的场景是"读为主"的 BI 查询与既有 MySQL 应用迁移；如果工具已经提供原生 ClickHouse 连接器，仍然应该走原生接口，因为那是为 ClickHouse 的列式执行和类型系统量身定做的。
