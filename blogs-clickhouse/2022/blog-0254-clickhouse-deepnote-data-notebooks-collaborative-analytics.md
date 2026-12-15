# ClickHouse + Deepnote：数据笔记本与协作式分析

> 原文标题：ClickHouse + Deepnote: Data Notebooks & Collaborative Analytics
> 原文链接：https://clickhouse.com/blog/clickhouse-deepnote-data-notebooks-collaborative-analytics
> 发布日期：2022-07-11

---

## 核心要点

- ClickHouse 与 **Deepnote** 完成集成，用户可以直接安装 Deepnote 并连接 ClickHouse 查询，官方文档见 `docs/en/integrations/deepnote`。
- Deepnote 是**云端协作式数据笔记本**，兼容 Jupyter，面向团队共享数据洞察。
- 它**原生支持 SQL**：不需要 Python connector 就能在笔记本里直接查 ClickHouse，Python 与 SQL 之间可无缝切换。
- 笔记本内置 SQL 编辑器的能力：**格式化、自动补全、lint 检查**。
- 提供了一个连接 **ClickHouse Playground** 的模板项目，点击按钮即可试用，样例查询基于 GitHub Archive 数据集。

## 导读

这篇是一则集成发布公告：ClickHouse 官方支持在 Deepnote 里直接查询，不需要额外的 Python 连接器。文章解释了 Deepnote 是什么、为什么值得用（原生 SQL、云端协作、Jupyter 兼容），以及最快的上手路径——一个开箱即用的 Playground 模板项目。如果你正打算把探索式分析从本地 Jupyter 搬到可协作的云端笔记本，这篇给出了具体的入口链接和一个练手数据集。

---

今天我们很高兴地宣布这项集成的可用性：ClickHouse 用户可以快速、简单地安装并使用 Deepnote。

![deepnote-2.webp](https://clickhouse.com/uploads/deepnote_2_3a74fdc5db.webp)

如果你已经理解了它的意义，可以直接从[文档](https://clickhouse.com/docs/en/integrations/deepnote/)开始。

Deepnote 的朋友们也写了一篇出色而详尽的[博客文章](https://deepnote.com/blog/clickhouse-cl4zs29ikocet0blrv08ishlj)讨论这个话题。

## 什么是 Deepnote？

那么，它到底是什么？

[Deepnote](https://www.deepnote.com/) 是一个协作式数据笔记本，供团队发现并共享洞察。除了兼容 Jupyter，它运行在云端，提供一个集中的场所，让团队高效地协作开展数据科学项目。

Deepnote 对 SQL 提供一等公民级别的支持。这意味着你可以直接在笔记本里查询 ClickHouse 数据库。Python 与 SQL 之间的切换是无缝的，因为不需要 Python 连接器。在 Deepnote 中，笔记本里直接具备 SQL 编辑器的全套能力，包括格式化、自动补全与 lint 检查。

> 💡 **译注**：为什么「不需要 Python connector」是个卖点？传统做法是先用 `clickhouse-driver` 或 `clickhouse-connect` 在 Python 里建连接、拼 SQL、把结果转成 DataFrame，多一层胶水代码就多一处出错点，也无法让编辑器理解这段 SQL 的语义。Deepnote 把 SQL 单元格做成一等公民，编辑器自己持有连接和 schema 信息，才能提供补全与 lint——真正的差别不在省几行代码，而在于 SQL 从「字符串」变成了「可分析的代码」。

## 上手

如果你想体验从 Deepnote 数据笔记本查询 ClickHouse 的交互示例，点击下面的按钮，即可启动一个连接 ClickHouse Playground 的模板项目。

[![launch-in-deepnote.svg](https://clickhouse.com/uploads/launch_in_deepnote_b9ad65cb49.svg)](https://deepnote.com/launch?template=ClickHouse%20and%20Deepnotenk)

## 样例查询与一个小挑战

如果你手边没有现成的数据集，ClickHouse Playground 用起来很方便，可以配合 Deepnote 探索 ClickHouse。其中有多个数据集可用，不过值得给自己加点探索的挑战。

第一步，看看我们在 Playground 中持久化的 [GitHub Archive](https://ghe.clickhouse.tech/) 数据。

第二步，把你的 Deepnote 笔记本连接到 Playground 之后探索这些数据（样例查询可以在上面的链接里找到）。

最后，通过 [Twitter](https://twitter.com/clickhousedb)、[Telegram](https://telegram.me/clickhouse_en)、[Slack](https://join.slack.com/t/clickhousedb/shared_invite/zt-rxm3rdrk-lIUmhLC3V8WTaL0TGxsOmg) 或[联系我们](https://clickhouse.com/contact/)，让我们知道你做出了什么。

最佳作品将获得一件 ClickHouse T 恤！

## 小结

ClickHouse 是地球上最快的 OLAP 数据库。但数据只有在你从中提炼出洞察时，才具备说服力与价值。我们很高兴通过合作，提供一种全新的、令人兴奋的、可协作的方式来与你的数据交互。

---

## 总结

- **集成形态是「装一个笔记本 + 原生 SQL 连接」**，不是数据同步或 ETL：数据始终留在 ClickHouse 里，笔记本只负责查询与可视化。
- **对 Jupyter 用户几乎没有迁移成本**：Jupyter 兼容意味着已有的 Python 分析代码可以继续跑，SQL 单元格则是增量收益。
- **原文没有给出连接参数与权限配置细节**，这些在官方文档 `integrations/deepnote` 里；Playground 是只读的公开实例，生产环境需要自己配连接。
- **「最佳作品送 T 恤」说明这是一篇带社区互动的推广文**，技术信息量集中在「什么是 Deepnote」与「怎么上手」两节。
