# chDB 加入 ClickHouse 家族

> 原文标题：chDB joins the ClickHouse family
> 原文链接：https://clickhouse.com/blog/chdb-joins-clickhouse-family
> 发布日期：2024-03-06

---

## 核心要点

- chDB 是一个由 ClickHouse 驱动的嵌入式 SQL OLAP 引擎，2024 年 3 月正式并入 ClickHouse 项目，其作者 Auxten 全职加入并继续主导开发。
- chDB 与 ClickHouse Local 使用**同一套存储格式**，两者的数据库目录可以直接互换打开。
- 对现有用户最直接的变化：Auxten 从业余时间投入转为全职，bug 修复与新功能迭代都会提速，chDB 也将接入 ClickHouse 的 CI 流水线、跟随其发布节奏。
- 官方待办清单前三项是：提升 Pandas DataFrame 与 Arrow Buffer 上的性能、跟上 ClickHouse 最新版本、适配更多编程语言与数据源。
- `pip install chdb pandas pyarrow` 即可上手，文中示例用一条 SQL 直查 Hugging Face 上 **5500 万行 / 55 个 Parquet 文件**的公开数据集。

## 导读

这篇是 chDB 并入 ClickHouse 的官方公告。它先回答「chDB 到底是什么、和 ClickHouse Local 什么关系」，再说明这次合并对现有用户意味着什么（开发节奏、CI、文档位置），最后给出官方的下一步计划和一个可直接跑的最小示例。读完你能判断自己该不该把 chDB 纳入技术选型，以及它在「本地分析 Parquet 文件」和「Python 生态里做数据处理」这两个场景里的位置。这不是一篇讲原理的文章，而是一份范围清晰的路线说明。

---

今天，我们很高兴地宣布 [chDB](https://doc.chdb.io/#/)——一个由 ClickHouse 驱动的嵌入式 SQL OLAP 引擎——现已正式成为 ClickHouse 的一部分。chDB 的创造者与主要贡献者 Auxten [已与我们联手](https://auxten.com/chdb-is-joining-clickhouse)，将专注于 chDB 的演进，并让它与 ClickHouse 生态结合得更紧密。

## 什么是 chDB，我们是怎么走到这一步的？

ClickHouse 最为人熟知的身份是采用客户端-服务器架构的可扩展分析数据库，但我们其实一直都有 ClickHouse Local——一个把 ClickHouse 装进去的 CLI 工具。

人们在 [2023 年初注意到了 ClickHouse Local](https://news.ycombinator.com/item?id=34265206)，并且很喜欢它。但我们也收到了反馈：他们希望能把 ClickHouse Local 与他们正在用的其它工具集成起来，无论用于数据管道还是数据分析。

差不多在同一时间，Auxten 开始做 chDB，目标是让 ClickHouse 能作为一个「开箱即用」的 Python 模块来使用。

你可以用 chDB 对本地或远程的数据做内存内分析，格式与数据源涵盖 ClickHouse 支持的全部范围。你也可以选择把数据持久化到本地的一个 ClickHouse 实例里；chDB 使用与 ClickHouse Local 相同的存储格式，这意味着两者的数据库可以互换。下图对比了 chDB 与其它 ClickHouse 变体的工作方式。

> 💡 **译注**：「存储格式相同」这件事比听起来重要。这意味着 `clickhouse-local` 建的目录，chDB 能直接 `Session("path")` 打开；反过来用 chDB 写的数据，也能用 `clickhouse-local --path` 接着查。之所以强调这点，是因为嵌入式数据库最常见的痛点就是数据被锁死在自己的进程里——你没法用别的工具去看它。共享 MergeTree 的磁盘布局把这个锁打开了。

![chDB Image 4 updated 2.png](https://clickhouse.com/uploads/ch_DB_Image_4_updated_2_6fd7ed2265.png)

chDB 让我们印象深刻，于是我们联系了 Auxten，告诉他我们很喜欢他的工作，并且想帮忙推广。这促成了 Alexey 在 [23.7 版本发布会](https://www.youtube.com/live/TI1kONfON18?si=OhCU6_R58iByNXVQ&t=1872)上提到 chDB，以及 2023 年 8 月随之而来的[介绍 chDB 的博客文章](https://clickhouse.com/blog/welcome-chdb-to-clickhouse)。几周后，Auxten 写了 [chDB —— 自行车上的火箭发动机](https://clickhouse.com/blog/chdb-embedded-clickhouse-rocket-engine-on-a-bicycle)，在其中梳理了 chDB 的设计取舍与实现细节。

在那之后的几个月里，[我们看到了对 chDB 更多的关注](https://clickpy.clickhouse.com/dashboard/chdb)，也与 Auxten 紧密协作，并逐渐看到了把合作推向下一阶段的机会。

## 这条消息对 chDB 用户意味着什么？

如果你是 chDB 的现有用户，这是个好消息。Auxten 现在会全职投入 chDB，而不是只用业余时间。这意味着我们能更快地修复 bug 和 issue，也能更快地增加新功能与集成。

chDB 很快会被接入 ClickHouse 的持续集成流水线，这将使 chDB 能够紧密跟随 ClickHouse 的发布节奏。

我们会把 chDB 的文档迁移到 ClickHouse 文档旁边一起维护，并在我们的入门指南中让 chDB 更显眼一些。

我们也会寻找让 chDB 更好地融入数据工程生态其余部分的方法，所以如果你对「该从哪里开始」有看法，请告诉我们！

## 接下来会发生什么？

我们的目标是提供一致的体验，无论你是在笔记本上分析 Parquet 文件、用 Python 生态里的其它工具搭建数据管道，还是构建一个实时数据仓库来为用户提供数据产品。

我们希望达到这样的程度：在 ClickHouse 的不同形态之间切换只需要极小的代价。

我们并不确切知道这会是什么样子，我们想请你一起把这件事想清楚。下面是我们待办清单里排在最前面的几项：

1. 更好的性能，特别是在 Pandas DataFrame 与 Arrow Buffer 上
2. 跟上 ClickHouse 的最新版本
3. 与更多编程语言和数据源做更好的集成

但也许你有更好的想法！我们很愿意在 [chDB 的 GitHub Discussions](https://github.com/orgs/chdb-io/discussions) 听到你的想法。

## 今天就开始用 chDB

与此同时，如果你还不熟悉 chDB，我们在这里放一个小例子让你先尝尝鲜。chDB [已发布在 PyPi](https://pypi.org/project/chdb/) 上，可以用 pip 包管理器安装。我们顺便把 Pandas 和 pyarrow 也装上，因为后面会用到：

```bash
pip install chdb pandas pyarrow
```

装好之后，我们可以打开 Python REPL、Jupyter notebook 或类似环境，导入下面这个模块：

```python
import chdb
```

接下来看看如何查询 Hugging Face 上的 [midjourney-messages](https://huggingface.co/datasets/vivym/midjourney-messages) 数据集，它包含 Mid Journey 生成式 AI 服务在 2023 年数月间生成的图片元数据。该数据集共有 5500 万行，分布在 55 个 Parquet 文件里。

下面这条查询返回图片数量，以及 size、width、height 的最小/最大值：

```python
chdb.query("""
FROM url('https://huggingface.co/datasets/vivym/midjourney-messages/resolve/main/data/0000{00..55}.parquet')
SELECT count(), COLUMNS(width, height, size) APPLY(max), COLUMNS(width, height, size) APPLY(min)
SETTINGS max_http_get_redirects=1
""", "Vertical")

Row 1:
──────
count():     55082563
max(width):  18928
max(height): 16128
max(size):   24498571
min(width):  32
min(height): 56
min(size):   312
```

如果我们想把那些 Parquet 文件里的数据持久化下来，也完全可以做到。

```python
from chdb import session as chs

sess = chs.Session("midjourney.chdb")
sess.query("CREATE DATABASE MidJourney")
sess.query("""
CREATE TABLE MidJourney.images
Engine = MergeTree
ORDER BY (size, height, width)
AS
SELECT *
FROM url('https://huggingface.co/datasets/vivym/midjourney-messages/resolve/main/data/0000{00..55}.parquet')
SETTINGS max_http_get_redirects=1, schema_inference_make_columns_nullable=0
""")
```

这一步大概需要 4 分钟，把数据拉下来并写入 ClickHouse。之后我们就可以重复上面那条查询：


```python
sess.query("""
FROM MidJourney.images
SELECT count(), COLUMNS(width, height, size) APPLY(max), COLUMNS(width, height, size) APPLY(min)
""", "Vertical")
```

希望这已经让你对 chDB 能做什么有了概念，更多例子请[查看](https://doc.chdb.io/#/)文档。我们很期待看到你用这种紧凑却强大的方式在本地项目里使用 ClickHouse 做出了什么！

想了解更多 chDB 的历史，以及创造者 Auxten 的视角，[请看他的文章](https://auxten.com/chdb-is-joining-clickhouse)。

## 总结

- **定位**：chDB 不是一个新数据库，而是「把 ClickHouse 塞进 Python 进程」的打包方式。它与 ClickHouse Local 共享存储格式，所以本地目录可以互相打开，不存在迁移问题。
- **本次合并的实质**：从「社区项目 + 赞助式合作」变成「官方子项目」。可观察的变化有三个——作者全职、接入 ClickHouse CI、文档并入主文档站。
- **对用户的实际影响**：短期看是 bug 修复提速和版本跟进更快；中期看是 Pandas/Arrow 路径的性能优化（这也正是后续 chDB v2 与 v4 的主攻方向）。
- **适用边界**：「笔记本上分析 Parquet」「Python 管道里做聚合」「需要比 Pandas 更快的多线程执行」是它的甜点区；需要多用户并发、持久服务端、权限管理的场景仍然应该用 ClickHouse Server 或 ClickHouse Cloud。
- **一句话**：这次公告没有承诺具体时间表，它给出的是一份优先级清单——性能、版本跟随、语言与数据源覆盖。
