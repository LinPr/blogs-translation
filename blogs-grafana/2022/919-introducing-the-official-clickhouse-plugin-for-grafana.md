# 正式发布 Grafana 官方 ClickHouse 插件

> 原文标题：Introducing the official ClickHouse plugin for Grafana
> 原文链接：https://grafana.com/blog/introducing-the-official-clickhouse-plugin-for-grafana/
> 发布日期：2022-05-06

---

## 核心要点

- Grafana 官方 ClickHouse 插件（`grafana-clickhouse-datasource`）由 Grafana 与 ClickHouse 联合开发，用 TypeScript + Go 实现，代码开源在 GitHub。
- 与社区版插件最关键的区别是连接方式：官方插件走 ClickHouse **Native TCP 协议**，而不是 HTTP 接口。
- 后端复用了 Grafana 核心的 sqlds 库，前端从 Angular.js 迁到 React 并复用核心 React 组件，插件因此更轻、更好维护。
- 除手写 SQL 外还提供可视化 **Query Builder**，并支持 Grafana 宏，用于下钻等动态查询场景。
- 自带 Data Analysis、Cluster Analysis、Query Analysis 三套预置 dashboard，均带模板变量，可下钻到具体的库、表、查询。

## 导读

这篇短文宣告的是 Grafana 与 ClickHouse 的合作成果：一个由 Grafana 自己维护的一等公民数据源插件。它值得读的地方不在功能清单，而在于「官方版和社区版差在哪」——答案藏在两个工程决策里：把连接从 HTTP 换成 Native TCP，把前后端分别对齐到 sqlds 和 React。读完你应该能判断：如果你已经在用社区版 ClickHouse 插件，迁移过来能拿到什么；如果你只是偶尔查 ClickHouse，Query Builder 和预置 dashboard 能省掉多少手写 SQL。

---

*本文由 ClickHouse 开发者关系高级总监 Tyler Hannan 与 Grafana Labs 软件工程师 Andrew Hackmann 共同撰写。*

我们非常高兴地推出全新的 [Grafana 官方 ClickHouse 插件](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/?pg=introducing-the-official-clickhouse-plugin-for-grafana&plcmt=in-text)，它由 Grafana 与 ClickHouse 合作开发。Grafana 会继续投入这段合作并维护该插件，我们也期待为它加入更多功能，与 ClickHouse 一起成长。

但为什么是 Grafana + ClickHouse？

ClickHouse 以极高的查询处理速度和出色的数据存储效率著称；Grafana 则以「大帐篷」（big tent）式的可观测性思路著称——无论数据存在哪里，都能接进来，并快速搭出漂亮、有说服力的 dashboard。两者结合之后，你既可以程序化地与数据交互，也可以可视化地理解数据。

从技术上看，官方 ClickHouse 插件是一个托管在 GitHub 上的[开源项目](https://github.com/grafana/clickhouse-datasource)，用 TypeScript 和 Go 实现。它遵循 Grafana 的插件规范：后端使用 sqlds 库，前端使用 React 以及 Grafana 核心的 React 组件。这让插件保持轻量、易于维护。

> 💡 **译注**：sqlds 是 Grafana 后端的一个公共库，把「建立连接、转发查询、回传结果集」这套 SQL 数据源的通用逻辑抽了出来。插件作者只需实现少量方言相关的接口，而不用重新造一遍连接池和结果转换——这正是官方插件能把代码量压下来的原因，也让它能自动跟上 Grafana 后续对 SQL 数据源的改进。

## ClickHouse 插件是如何工作的？

这个插件为 Grafana 增加了 ClickHouse 数据源类型。如果你之前用 Grafana 查过其他 DBMS（通过 SQL），大概能猜到这类插件的工作方式；如果没有，接着往下看。

创建数据源很简单：填一个带凭据的 endpoint，按需调几项设置，点一下测试，就完事了。要注意的是，与社区插件不同，这个插件通过 Native TCP 协议工作。

> 💡 **译注**：ClickHouse 同时提供 HTTP 接口和 Native TCP 接口。Native 协议是二进制、带列式压缩的，省掉了 HTTP 文本协议那层解析开销，也能更完整地表达 ClickHouse 的类型系统。对「在 Grafana 里反复跑大查询」这个场景，这层差异会直接体现在面板加载速度上。

下图是查询从 Grafana 到 ClickHouse 的路径：

![官方 ClickHouse 插件的数据路径：React 前端负责编辑器与可视化，Go 后端经 sqlds 转发查询，最终通过 Native TCP 协议访问 ClickHouse。](/images/posts/grafana/919-introducing-the-official-clickhouse-plugin-for-grafana/01-query-path.svg)

然后就是最令人兴奋的部分：用 ClickHouse 数据源做可视化。最简单的场景下，你只需要一条返回表格数据的 ClickHouse SQL 查询，把它交给任意 Grafana 可视化组件，再配置好展示形式即可（注意大多数可视化对源数据有要求，尤其是数据类型）。如果想玩得更花，[插件支持 Grafana 宏](https://github.com/grafana/clickhouse-datasource#macros)，可以增加灵活性，支持下钻之类的动态行为。

如果你的 SQL 手艺有点生疏，或者只是想省点敲简单查询的时间，插件还提供了可视化的 **Query Builder** 模式。

创建好的面板可以自由编排进各种 dashboard，每个用户都能自定义。插件还附带若干预置 dashboard，目前包括 Data Analysis、Cluster Analysis 和 Query Analysis。这些 dashboard 应当能用于任何基于现代官方开源构建的 ClickHouse 实例或集群。每套预置 dashboard 都带模板变量，你可以用它们下钻到特定的数据库、表、查询等等。

这个一等公民版 ClickHouse 插件背后有一系列技术考量，包括让它更贴合 Grafana 核心的演进方向：改用 TCP 连接、加入 SQL 编辑器提示、把后端迁到 Grafana 核心的 sqlds 库、把前端从 Angular.js 迁到 React 以对齐 Grafana 核心的 React 组件。作为官方插件，它完全跟上了我们当前的设计模式，我们也非常希望听到你对它未来和我们路线图的反馈。

## 进一步了解 ClickHouse 插件

如果想试试这个插件，可以跟着[基于 COVID 数据集的 Grafana + ClickHouse 教程](https://clickhouse.com/learn/lessons/covidtutorial-grafana/)走一遍。也可以阅读我们的 [ClickHouse 插件文档](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/?pg=blog&plcmt=body-txt)，在你的（预）生产 Grafana 实例上装起来玩一玩。

你还可以观看点播网络研讨会 [「大规模实时 SQL 分析：用 ClickHouse 和 Grafana 讲一个开源 GitHub 活动的故事」](https://grafana.com/go/webinar/clickhouse-and-grafana/?pg=blog&plcmt=body-txt)，了解那些成功使用 Grafana ClickHouse 插件的开源项目。

如果你已经是 Grafana 用户但刚接触 ClickHouse，可以直接用公开的 [ClickHouse Playground](https://clickhouse.com/docs/en/getting-started/playground/) 跳过初始安装，更快上手。

如果你是 Grafana 新手，[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 和 dashboard 最省事的方式。你可以[注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)我们慷慨的永久免费套餐，并了解针对各种使用场景的付费方案。

当然，要感谢 ClickHouse 团队与我们一起打造这个新插件！关于后续开发，ClickHouse 插件走的是典型的开源流程：所有新特性和 issue 都会[在 GitHub 上](https://github.com/grafana/clickhouse-datasource/issues)发布与讨论，也经常出现在 [ClickHouse 新闻邮件](https://clickhouse.com/blog/)里。我们欢迎你参与讨论，也欢迎直接贡献代码！

---

## 总结

- **官方版 vs 社区版的实质差异是连接方式**：官方版走 Native TCP 而不是 HTTP，这不只是「换了个维护者」，也意味着插件与 ClickHouse 原生客户端的路径一致。
- **工程上它是一次「对齐核心」的重构**：后端收敛到 sqlds、前端从 Angular.js 迁到 React，插件因此能自动继承 Grafana 对 SQL 数据源与 UI 组件的后续改进。
- **上手门槛被两侧拉低了**：不想写 SQL 可以用 Query Builder，想省事可以装 Data Analysis / Cluster Analysis / Query Analysis 三套预置 dashboard，它们带模板变量可直接下钻。
- **适用范围有前提**：三套预置 dashboard 针对基于现代官方开源构建的 ClickHouse 实例或集群设计，更老的版本不在其承诺范围内。
- **插件是长期承诺而非一次性发布**：维护方是 Grafana，路线图与 issue 都在 GitHub 上公开，可以按开源节奏提需求和贡献代码。
