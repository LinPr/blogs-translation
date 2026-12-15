# ClickHouse 的 Node.js 客户端

> 原文标题：Node.js client for ClickHouse
> 原文链接：https://clickhouse.com/blog/node-js-client-for-clickhouse
> 发布日期：2022-10-20
> 原文作者：Serge Klochkov, Mikhail Shustov

---

## 核心要点

- ClickHouse 发布**官方 Node.js 客户端** `@clickhouse/client`，与已有的 [Java](https://github.com/ClickHouse/clickhouse-jdbc)、[Python](https://github.com/ClickHouse/clickhouse-connect)、[Go](https://github.com/ClickHouse/clickhouse-go) 客户端并列为「ClickHouse 核心集成」。
- 客户端**完全用 TypeScript 编写**，带强类型，连 ClickHouse 服务端设置项都有类型定义；支持 Node.js **14.x / 16.x / 18.x** 运行时。
- 基于 **HTTP(S) 协议 + 长连接**，支持请求与响应的**压缩**，写入与查询两侧都用 Node.js **流式 API**。
- 支持 JSON、CSV、TabSeparated、CustomSeparated 四类格式家族，覆盖**绝大多数 ClickHouse 数据类型**，并提供参数化查询、请求取消、自定义 logger。
- 客户端是「**语言客户端架构与功能规范**」的首个试验田：先写规范，再用 Node.js 客户端验证，之后逐步推广到所有官方客户端。
- 首个版本已发布在 npm 的 `@clickhouse/client` 包上，持续测试同时跑 **ClickHouse Cloud** 与最新实际版本。

## 导读

这是一篇产品发布公告，但真正的信息量在第二节之后：ClickHouse 并没有只「再写一个客户端」，而是先起草了一份语言客户端的统一规范，拿 Node.js 客户端当第一个实现来验证它。了解这个背景有用——它解释了为什么这个客户端的 API 设计强调「一致性」而非「Node.js 特有的惯用法」，也解释了为什么后续所有官方客户端会越来越像。读完你能判断这个客户端是否契合你的技术栈，以及该到哪个仓库去看真实用例。

---

![clickhouse-node.png](https://clickhouse.com/uploads/clickhouse_node_578988e794.png)

## 引言

现代的数据驱动应用需要一种与持久化数据存储通信的方式。在网络层实现这套通信既耗时，又要求理解连接管理、数据格式化与数据编组等底层概念。语言客户端是一种标准做法，它提供语言特定的抽象，隐藏连接数据存储的技术复杂度。

ClickHouse 已经提供 [Java](https://github.com/ClickHouse/clickhouse-jdbc)、[Python](https://github.com/ClickHouse/clickhouse-connect) 和 [Go](https://github.com/ClickHouse/clickhouse-go) 的官方语言客户端。今天我们很高兴地推出一个官方、功能完整的开源 [Node.js 客户端](https://github.com/ClickHouse/clickhouse-js)，加入这个家族。这个客户端的目标是在 Node.js 生态里交付 ClickHouse 的极速性能与易用性。它加入了我们不断增长的 ClickHouse 核心[集成](https://clickhouse.com/docs/en/integrations/)清单（由 ClickHouse 维护和支持）。

## 客户端特性

* 完全用 TypeScript 编写，带强类型（包括所有 ClickHouse 服务端设置）
* 支持 Node.js 14.x、16.x、18.x 运行时
* 基于 HTTP(s) 协议与持久连接
* HTTP 请求与响应压缩
* 数据插入与查询都用 Node.js 流式 API
* 支持[多种数据输入输出格式](https://github.com/ClickHouse/clickhouse-js#supported-formats)——JSON、CSV、TabSeparated 和 CustomSeparated 格式家族
* 支持[大部分 ClickHouse 数据类型](https://github.com/ClickHouse/clickhouse-js#supported-clickhouse-data-types)
* 参数化查询
* 请求取消
* 自定义 logger 支持
* 针对 [ClickHouse Cloud](https://clickhouse.cloud/signUp) 与[最新实际版本](https://github.com/ClickHouse/clickhouse-js#compatibility)做了大量持续测试

最常见用例的代码示例都在[仓库的 examples 目录](https://github.com/ClickHouse/clickhouse-js/tree/main/examples)里。此外，我们建议浏览[集成测试目录](https://github.com/ClickHouse/clickhouse-js/tree/main/__tests__/integration)获取更多示例。

## 为什么我们自己写客户端

开源爱好者是构建繁荣生态的关键。我们把首要目标定为帮助社区培育 ClickHouse 周围的开放生态。由于语言客户端是 ClickHouse 生态不可或缺的一部分，我们决定把语言客户端的架构与功能沉淀成一份通用规范。它为任何在自己喜欢的编程语言里实现客户端的人提供建议，记录了期望的功能，并就常见问题给出解决指引。我们希望通过一份所有客户端都能遵循的标准规范，降低维护成本和开发者上手成本，从而带来更好的开发者体验。

几个月前，我们写出了语言客户端规范的第一版草稿，并认为 Node.js 客户端是验证文档中所述想法的好候选。你可以在[这份在线文档](https://docs.google.com/document/d/1924Dvy79KXIhfqKpi1EBVY3133pIdoMwgCQtZ-uhEKs/edit?usp=sharing)里看到规范草稿，欢迎在那里分享你的想法。我们计划通过与社区反复沟通反馈，逐步让规范贴合客户需求。欢迎提出任何想法：标准语言客户端应该提供什么功能、API 应该长什么样、需要什么工具来简化长期维护，等等。最终所有客户端都会以符合这份规范为目标。

> 💡 **译注**：为什么「先写规范再写实现」值得单独讲？多语言客户端的最大长期成本不是首次开发，而是 N 份代码各自演化导致的语义漂移——同一个 `insert` 在 Java 里批量攒批、在 Python 里逐行发，用户跨语言迁移就会踩坑。用一份规范约束住「连接管理、格式协商、错误映射、流式语义」这几件事，后续每个新客户端都能少走一遍设计弯路。Node.js 被选为试验田也不意外：它的流式 API 与 Promise 语义和其他语言差异最大，如果规范能覆盖它，推广到其他语言就更容易。

## 结语与征集贡献

我们刚刚发布了[客户端的最初几个版本](https://www.npmjs.com/package/@clickhouse/client)。我们很期待听到你在应用里如何使用它，以及关于功能、API 人体工学、性能和可能改进的反馈。

祝你玩得开心，我们在[仓库](https://github.com/ClickHouse/clickhouse-js)里见。

## 链接

* GitHub 仓库：[https://github.com/ClickHouse/clickhouse-js](https://github.com/ClickHouse/clickhouse-js)
* NPM registry：[https://www.npmjs.com/package/@clickhouse/client](https://www.npmjs.com/package/@clickhouse/client)

*如果你对最新技术充满热情、热爱开源，我们目前正在为[集成团队](https://clickhouse.com/company/careers)招聘，非常期待收到你的消息。*

## 总结

- **官方客户端走 HTTP 而非原生 TCP 协议**：好处是能穿透代理与防火墙、天然支持 TLS，代价是相比原生协议少了部分服务端推送类优化；对多数 Node.js 应用这是划算的取舍。
- **强类型（含服务端设置）是这个客户端最有价值的特性**：ClickHouse 的设置项极多且拼写容易错，有类型定义意味着写错设置名在编译期就会报错，而不是等到运行时报 `Unknown setting`。
- **流式 API 是处理大结果集的正确姿势**：`select` 与 `insert` 两侧都支持流，意味着不必把千万行结果整体读进内存；反过来说，如果你用非流式接口拉大结果集，内存会直接吃掉进程。
- **「规范先行」意味着客户端之间会更像**：迁移成本降低，但也意味着你不会看到过于 Node.js 特有的 API 风格——这是有意为之。
- **持续测试覆盖 ClickHouse Cloud 与最新版本**，说明兼容性是承诺的一部分；但版本区间仍在演进（当时是 14/16/18），落地前建议核对仓库的 compatibility 表。
- **公告类文章没有架构信息，这里不画图**：本文的重点是「发布了一个什么、为什么这么设计」，链路与组件关系在仓库文档里更清楚。
