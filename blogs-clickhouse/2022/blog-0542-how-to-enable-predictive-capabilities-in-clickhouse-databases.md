# 如何在 ClickHouse 数据库中启用预测能力

> 原文标题：How to Enable Predictive Capabilities in ClickHouse Databases
> 原文链接：https://clickhouse.com/blog/how-to-enable-predictive-capabilities-in-clickhouse-databases
> 发布日期：2022-07-12

---

## 核心要点

- 这是一条**引子式短文**：ClickHouse 官方博客只保留了开头一段与一个「Read Further」外链，正文托管在 MindsDB 的博客上。
- 它给出的组合是 ClickHouse + MindsDB：前者是快速的列式 SQL 数据库，负责分析与实时分析；后者把它变成面向业务预测的机器学习平台。
- 文章承诺讲三件事：机器学习工作流里如何用物化视图清理与准备数据、MindsDB 的 **AI Tables** 概念如何在 ClickHouse 内用纯 SQL 建预测模型、以及如何把高基数多元时间序列分析与异常检测自动化。
- 面向的是**十亿行级**数据集，落点在「用 SQL 调模型」而不是另起一套 Python 训练栈。

## 导读

把机器学习塞进分析型数据库，常见的做法是把数据导出到 Python 环境训练再导回结果，链路上多出好几次搬运。这篇短文描述的思路相反：ClickHouse 负责大数据量的清洗与准备，MindsDB 以「AI Tables」的形式把模型暴露成一张可以用 `SELECT` 查询的表，预测直接写进 SQL。官方博客这一篇只是入口，正文在 MindsDB 站上。想读完整内容请走文末链接，这里不代为补全。

---

ClickHouse 是一个快速、开源的列式 SQL 数据库，非常适合数据分析与实时分析；配合 MindsDB，它可以被改造成面向业务预测的强大机器学习平台。

在本文中，我们将：

– 带你走一遍机器学习工作流，并说明如何更好地、更有效地利用 ClickHouse 的强大工具（例如物化视图）来完成数据清理与准备——尤其是面对数十亿行这种规模的大数据集；

– 探讨 MindsDB 的 AI Tables 概念，以及如何在 ClickHouse 中使用它们，从而通过简单的 SQL 语句自动构建预测模型并做出预测；

– 介绍 MindsDB 如何自动化真正复杂的机器学习任务，例如高基数多元时间序列分析，演示如何检测异常，并将这些预测可视化。

[继续阅读](https://mindsdb.com/blog/enabling-predictive-capabilities-in-clickhouse-database/?utm_medium=referral&utm_source=clickhouse&utm_campaign=clickhouse-ml-article-2021-12)

> **Note**
> 原文正文到此为止：ClickHouse 官方博客上的这一篇只保留了导语与要点清单，完整内容通过上方链接跳转到 MindsDB 的博客。本站不对该外链内容做转述或补写，避免引入原文没有的细节。

> 💡 **译注**：为什么官方博客会留一篇「只有导语」的短文？这是 2021–2022 年间 ClickHouse 与生态伙伴的常见做法——合作方在自己的站点发长文，ClickHouse 博客只留一段摘要加外链，用来给合作方的文章导流，也顺便在自家博客里留下这个主题的入口。所以读这类条目时不要以为是抓取失败：正文确实不在这个 URL 上，任何「补全」都属于编造。判断办法是看正文末尾是否只有一个指向外部域名的 Read further 链接——那就是导语式的原文，不是残缺页面。

## 总结

- 这篇文章本身是一条入口，真正有价值的是它给出的分工：ClickHouse 承担大数据量的数据准备与聚合，MindsDB 承担模型训练与推理。
- 技术路径的关键是「AI Tables」——把模型包装成表，预测因而变成一次 SQL 查询，不需要额外的服务调用层。
- 承诺覆盖的场景是**高基数多元时间序列**与异常检测，这两类正是列式数据库擅长存储、而传统 ML 栈在特征工程上最费劲的部分。
- 数据准备阶段要用物化视图做增量清洗，否则每次预测都重扫全量，成本会失控。
- 完整内容与具体 SQL 示例在 [MindsDB 原文](https://mindsdb.com/blog/enabling-predictive-capabilities-in-clickhouse-database/)，本文不做转述。
