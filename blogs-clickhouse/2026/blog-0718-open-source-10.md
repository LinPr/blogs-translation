# ClickHouse 开源十周年

> 原文标题：Ten years of ClickHouse in open source
> 原文链接：https://clickhouse.com/blog/open-source-10
> 发布日期：2026-07-14
> 原文作者：Alexey Milovidov

---

## 核心要点

- ClickHouse 在 **2016 年 6 月 15 日**开源，十年之后成为最流行的开源分析型数据库，贡献者超过 **2000 人**。
- 开源被分成四个等级，ClickHouse 追求最高的 **Level 3**：公开贡献指南、任务追踪、代码评审、开发路线图、测试与 CI、发布周期、用户支持与文档全部开放。
- 代码不是为开源而写的：第一个 commit 出现在 **2009 年 5 月 29 日**（一次 libc 函数替换的性能优化），列式原型 OLAPServer 于 2008 年 12 月实现、2009 年 1 月上线，行式原型 Metrage 随后补上实时聚合。
- 真正的转折点是把「列式存储的聚合速度」和「MergeTree 的后台归并」合成一个系统——**2012 年 3 月 9 日** server 落地、3 月 25 日 client 落地，2014 年用 ZooKeeper 实现 ReplicatedMergeTree 之后开始承接面向用户的生产查询。
- 2014 年 ClickHouse 每天存储**数千亿**条记录并实时回答查询；到 2014 年底它只在一家公司内部使用，唯一的外部用户是 **CERN**，用于 LHCb 实验。
- 作者的方法论是「删代码比加代码更重要」：变长编码列、早期的 Variant、定长数组都因太慢或没必要而被移除，其中 Variant 直到 **2025 年**才以更好的形式回归。

## 导读

这是一篇由 ClickHouse 创始人 Alexey Milovidov 亲笔写的十周年回顾，而不是产品公告。它回答两个问题：一套数据库从零开始是怎么一步步长出来的，以及为什么最终决定开源。文章把「开源」拆成四个等级，说明自己为什么只认最高一级；然后把时间线拉回 2008 年，从 Web 分析系统里那两个手写数据结构讲起，一直到 2012 年的 server、2014 年的 ReplicatedMergeTree 和 2016 年 6 月 15 日的公开。读完能拿到的不只是一条时间线，还有一段关于「什么时候该自己造、什么时候该删掉自己造的东西」的判断记录。

---

> 原文此处嵌入了一个可交互的「矩阵墙」可视化（iframe）。

ClickHouse 于十年前的 [2016 年 6 月 15 日](https://news.ycombinator.com/item?id=11908254)开源。此后它成为最流行的开源分析型数据库，贡献者超过 2000 人。

## 在开放中构建

开源有[不同的等级](https://presentations.clickhouse.com/2021-github-planet/)。

**Level 0**：最低的等级只是把代码公开出来供人阅读，别的什么都没有。这类属于归档和博物馆式的发布，比如 [Doom](https://github.com/id-software/doom) 或 [MS-DOS](https://github.com/microsoft/ms-dos)。

**Level 1**：再上一个等级是软件通过公开仓库里的 commit 持续更新，但不一定接受外部贡献。这也算开源，[SQLite](https://sqlite.org/src/dir?ci=trunk) 和 [Ladybird](https://ladybird.org/posts/changing-how-we-develop-ladybird/) 是例子。

**Level 2**：接受贡献，但没有透明、开放的开发流程。大多数活跃的开源项目处在这一级。

**Level 3**：公开[贡献指南](https://github.com/ClickHouse/ClickHouse/blob/master/CONTRIBUTING.md)、任务追踪、代码评审系统、[开发路线图](https://github.com/ClickHouse/ClickHouse/issues/93288)、[测试与 CI 系统](https://aretestsgreenyet.com/)、[发布周期](https://presentations.clickhouse.com/)、用户支持和[文档](https://clickhouse.com/docs)。

**我始终瞄准最高那一级。**ClickHouse 应该成为这些方面的最佳范例：

[如何做出一个好数据库](https://presentations.clickhouse.com/2026-openhouse-sf/great/)——如果你想写一个新的数据库，ClickHouse 的源码和开发实践就是最好的教材。我写代码时始终假定所有人都会来读它：保持模块化、保持正交、把文档写清楚。当一段代码需要某个复杂概念时，我会在注释里从零开始解释，读者不必去翻教科书、维基百科或者问 AI。

一个学 C++ 开发的地方。很多人会去找代表软件工程前沿的仓库，今天 ClickHouse 就是最受欢迎的 C++ 开源仓库之一，每个人都能在这里学到有意思的部分（C++23），也能学到无聊的部分（构建系统、持续集成与测试、代码评审实践，以及 [AI](https://clickhouse.com/blog/agentic-coding)）。

一个做数据结构与性能优化实验的地方。你可以仅为实验开一个 pull request，不指望它被合入——它同样会按生产发布的标准被严格测试。你找到了新的[内存分配器](https://github.com/ClickHouse/ClickHouse/pull/11590)、新的[压缩库](https://github.com/ClickHouse/ClickHouse/pull/17847)、新的哈希表、新的数据格式，或者新的[排序算法](https://github.com/ClickHouse/ClickHouse/pull/16825)？拿到 ClickHouse 来，它会把你这个东西里里外外都暴露一遍。路线图里甚至专门有一个小节，收的是[实验性的](https://github.com/ClickHouse/ClickHouse/pull/100277)、[古怪的](https://github.com/ClickHouse/ClickHouse/pull/74691#issuecomment-4585785205)，乃至[荒诞的](https://github.com/ClickHouse/ClickHouse/pull/99496)东西。

**一个你能为自己的工作感到骄傲的地方。**ClickHouse 会在 [changelog](https://github.com/ClickHouse/ClickHouse/blob/master/CHANGELOG.md) 里为每位贡献者署名，甚至把名字写进数据库内部的 [system.contributors](https://play.clickhouse.com/play?user=play#U0VMRUNUICogRlJPTSBzeXN0ZW0uY29udHJpYnV0b3Jz) 表里！有无数这样的情形：贡献者发来一个功能的最初版本、并不完整，我们一起把它做完。即使代码必须整个重写，我们也会主动去做并承担这份责任，同时始终保留最初作者的署名，因为我们在意你的使用场景，也在意让这件事发生的那份初始意图。说得简单点：我们爱我们的贡献者。

## 开源之前

### 原型与最初的 commit

ClickHouse 的[第一个 commit](https://github.com/ClickHouse/ClickHouse/commit/2ac2a10ff82fb8dfd46070beb83f4866bfce3b20) 做于 2009 年 5 月 29 日，内容是一次性能优化（替换 libc 的 `localtime`、`mktime`、`gmtime`，它们慢得离谱，还总在 profiler 里出现，很烦人）。但那时 ClickHouse 还不存在。

ClickHouse 起源于我在做 Web 分析系统的数据处理时的实验。那套系统类似 Google Analytics，接收网站上报的页面浏览日志，用 MySQL 实现，数据处理用 C++，MySQL 撑不住的地方就用 C++ 写自定义数据结构。MySQL 里存的是给客户用的预聚合报表，自定义数据结构则用来算用户会话、用户历史这类东西。

我那时的体验是：数据量在涨，什么都跑不动，而新数据是实时进来的。如果我们不能在五分钟内处理完五分钟的日志，延迟就会开始堆积。我会在延迟堆积的同时去找任何有创意的解法，并且当天就部署上去。

我就是在这样找*任何*能用的方案——任何类型的数据库、任何库，都试。能用 TokuDB 吗？同事在用 LMDB，也许它能救我们？试试 Judy Arrays。午饭时有人跟我们提到 Hadoop，要不要上？我在走廊里听人简短地说过 LZO 和 QuickLZ——试试吧。如果把 [HyperLogLog](https://algo.inria.fr/flajolet/Publications/FlFuGaMe07.pdf) 存进 MySQL 的 BLOB，怎么求和？周末我要读那本[讲数据压缩的书](https://mattmahoney.net/dc/dce.html)，或者读[事件循环服务器](https://software.schmorp.de/pkg/libev.html)的文档……

在把数据管道稳定下来的同时，我也在想能给产品加什么新功能。如果记录链接上的点击，我们就能在每一页上画[热力图](https://clickhouse.com/uploads/thumbnail_orig_31b021124c.png)。如果记录每次点击在 DOM 里的位置，我们就能做[点击图](https://clickhouse.com/uploads/thumbnail_412_original_ec08c4c32b.png)。愚人节那天，我用 Flash 做了一个带红蓝立体色的 3D 点击图。更有意思的功能是让用户自己构造任意报表，而不是只能看一组预聚合好的结果。

为此我去研究了列式数据库。这些知识来自各种公司的邮件列表、dbms2.com 这样的网站，还有广告部门的同事。思路是：存不聚合但结构化的日志，在用户等待页面加载的这段时间里即时聚合。我试了几个 MySQL 的扩展：Infobright、InfiniDB，也试了几个独立的分析型数据库：Vertica、MonetDB、LucidDB。不知道为什么，没有一个能在每天 500 列、1000 亿条记录的加载量下工作。于是我试着写一个自定义数据结构的简单原型：每一天、每一个网站的所有列（只有整数，字符串用哈希代替）放在一个二进制文件里（需要十亿个文件，跑在 XFS 上），配轻量压缩，每天更新一次、有几个小时的延迟，查询通过一个 API 表达，可以指定分组列、聚合函数、过滤和排序（查询用 XML 写）。最难的部分是把 MySQL 里的历史数据「反聚合」灌进来，好让聚合后的结果与原报表一致——这部分由我的同事 **Evgenii Gatov** 解决了。

这个简单的原型（叫 OLAPServer，2008 年 12 月实现、2009 年 1 月部署）跑通了。我还做了一个入口，让人们可以分析全球互联网数据而不只是单个网站，效果像奇迹一样。举个例子：当时有一个统计部门用内部版 MapReduce 处理互联网日志，但公司里的分析师开始改用我的服务，因为它能即时返回结果。

![h12811516_metrika_constructor_ip.png](https://clickhouse.com/uploads/h12811516_metrika_constructor_ip_3395736180.png)

*报表生成器的第一个原型。前端和设计也是我做的。*

接着我决定替换 MySQL 里的聚合报表（当时它在 50 个分片上累积了大约 50 TB 数据）。很多自定义数据结构以 BLOB 形式存放，要聚合它们，程序必须先把数据从数据库读出来、跑自定义代码、再插回去。而且 MySQL 里的数据是未压缩的。更进一步的问题是读得慢：数据到达的顺序（按时间）和查询范围的顺序（按网站 ID）不一致。我当时在读 LevelDB 和 TokuDB 的资料，于是决定实现一个支持后台归并的增量聚合数据结构。这张表里的每条记录由一个自定义 C++ struct 定义，表示一个 [CRDT](https://en.wikipedia.org/wiki/Conflict-free_replicated_data_type)，带 `add`、`update`、`merge`、`serializeText`/`Binary` 和 `deserializeText`/`Binary` 方法。读取时，部分聚合的数据最终会被合并后返回给 API。这个数据结构可以用于任何聚合报表，比如按地区统计独立用户和访问量，或者每一页的点击图。

这个简单的原型（叫 Metrage）也跑通了。于是我们有了两个自定义数据结构——一个是列式的，用于不聚合的数据、每天更新、只有整数类型；另一个是行式的，实时更新、支持任意 CRDT。

很长时间里，这两个自定义数据结构解决了我们的问题。说实话，没有人要求更多。但我想——如果把列式方案（为聚合速度）和归并树（为实时更新和数据局部性）结合起来会怎样？再把它泛化，支持真正的查询语言和数据类型呢？[ClickHouse 就是这样开始的](https://play.clickhouse.com/play?user=play#U0VMRUNUICogUkVQTEFDRSAnaHR0cHM6Ly9naXRodWIuY29tL0NsaWNrSG91c2UvQ2xpY2tIb3VzZS9jb21taXQvJyB8fCBoYXNoIEFTIGhhc2gKRlJPTSBnaXRfY2xpY2tob3VzZS5jb21taXRzIFdIRVJFIHRpbWUgPj0gJzIwMDktMDUtMjggMTk6MTk6NTEnIE9SREVSIEJZIHRpbWUgTElNSVQgMTAwMA==)。

> 💡 **译注**：把这两个原型合起来这件事，看起来只是拼接，其实解决的是一个结构性矛盾。列式存储在「聚合大范围数据」上极快，但它的数据块一旦写成就不能改，所以只适合每天批量重写；而归并树能在数据按时间顺序持续到达时做后台增量排序，让「按另一个维度（网站 ID）做范围查询」也保持快速。两者合起来，才第一次让「数据按时间流入、按任意维度即时聚合」在同一张表上成立——这正是 ClickHouse 后来所有设计的出发点，也是 MergeTree 系列表引擎至今仍是核心的原因。

### ClickHouse 是怎么被造出来的？

ClickHouse 是一个罕见的例子：它不基于任何已有的数据库系统，完全从零实现。今天大多数数据库管理系统是建在 Postgres、Datafusion 乃至 ClickHouse 之上的。那么，从一无所有自举出一个 DBMS 要经过哪些步骤，这个问题还挺有意思。

[2009 年的最初那些 commit](https://play.clickhouse.com/play?user=play#U0VMRUNUICogUkVQTEFDRSAnaHR0cHM6Ly9naXRodWIuY29tL0NsaWNrSG91c2UvQ2xpY2tIb3VzZS9jb21taXQvJyB8fCBoYXNoIEFTIGhhc2gKRlJPTSBnaXRfY2xpY2tob3VzZS5jb21taXRzIFdIRVJFIHRpbWUgPj0gJzIwMDktMDUtMjggMTk6MTk6NTEnIE9SREVSIEJZIHRpbWUgTElNSVQgMTAwMA==)是同一个单体仓库里其他数据结构的优化相关改动。它们之所以可见，是因为开源时我小心地切分了仓库，同时保留了全部历史。

我真正开始实现一个新 DBMS（ClickHouse 这个名字是后来才有的）的[第一个 commit 在这里](https://github.com/ClickHouse/ClickHouse/commit/ea150ca6716fcf0de2c146b76b7045082765416b)——内容是内存中的列，你能看到现在已经很眼熟的 `IColumn` 和 `Field` 类。拿它跟今天的实现比一比 :) 你可能会觉得这跟 Apache Arrow（专注内存中的列表示）很像，为什么不用它——但那时 Apache Arrow 还不存在（其他列式格式如 RCFile、Trevni、ORC 和 Parquet 也不存在）。

然后聚合函数在[这个 commit](https://github.com/ClickHouse/ClickHouse/commit/2dbd493503cf8d50a8a5d3c08cf408d990527b1d)里出现。它至今仍是 ClickHouse 最重要的部分之一。

接着是表引擎。有意思的是，表引擎最初被[命名为 "primary key"](https://github.com/ClickHouse/ClickHouse/commit/5442c79092e13077d330b7a9cd75a9dbd0b02034)，但[只持续了几天](https://github.com/ClickHouse/ClickHouse/commit/eed5be39796c7da0ba0718e37c5960ff48de944b)。它让列能够读写磁盘。[第一个表引擎](https://github.com/ClickHouse/ClickHouse/commit/84592c521f3f9f33732e0dccaa66bfc2c2233fc4)类似 TinyLog，后者一直活到今天。

然后是[加入压缩](https://github.com/ClickHouse/ClickHouse/commit/8af888b6a93d6fcf5a5a08ddf94ac8e9ba520cd2)。最初用的是 [QuickLZ](https://web.archive.org/web/20081205030319/http://www.quicklz.com/)，但读完 [Yann Collet 的博客](https://fastcompression.blogspot.com/p/lz4.html)后，我把它换成了 [LZ4](https://github.com/ClickHouse/ClickHouse/commit/58110f5cde5f3ececf2b439ab8cc36748559012d)。

接着是[块流（block streams）](https://github.com/ClickHouse/ClickHouse/commit/148b08ff1ad4165c63c5ffca912cf3027c9dad93)——数据处理管道的组成部分，以流的形式生产、消费或变换成块的列。今天它们已被 [Processors](https://github.com/ClickHouse/ClickHouse/blob/b5fa90e290861e96f6f22beea35326c97fe736b0/src/Processors/IProcessor.h#L32) 取代。这一步打通了[格式化结果](https://github.com/ClickHouse/ClickHouse/commit/746b7fce5e938fff22a65d509b74364ca41340a8)和实现「在表上做查询」的路。同一个 commit 里还加了 `StorageSystemNumbers`——它本来是为了测试查询管道而引入的，今天仍以我们熟悉的 `system.numbers` 表存在。ClickHouse 里[第一个查询管道](https://github.com/ClickHouse/ClickHouse/commit/746b7fce5e938fff22a65d509b74364ca41340a8)做的事情是用 TSV 打印数字。

[这里](https://play.clickhouse.com/play?user=play#U0VMRUNUIHRpbWUsICdodHRwczovL2dpdGh1Yi5jb20vQ2xpY2tIb3VzZS9DbGlja0hvdXNlL2NvbW1pdC8nIHx8IGNvbW1pdF9oYXNoLCBleHRyYWN0KGxpbmUsICdjbGFzcyBTdG9yYWdlXHcrJykgQVMgc3RvcmFnZSwgcGF0aCwgZmlsZV9jaGFuZ2VfdHlwZQpGUk9NIGdpdF9jbGlja2hvdXNlLmxpbmVfY2hhbmdlcyBXSEVSRSB0aW1lID49ICcyMDA5LTA1LTI4IDE5OjE5OjUxJyBBTkQgbGluZSBMSUtFICclcHVibGljIElTdG9yYWdlJScgT1JERVIgQlkgdGltZSBMSU1JVCAxIEJZIHN0b3JhZ2UgTElNSVQgMTAwMA==)可以看到各个表引擎是按什么顺序引入的。

ClickHouse 代码库里的第一个关系算子是对 [LIMIT](https://github.com/ClickHouse/ClickHouse/commit/f25307c662e895acadedacafb20c82bf0454f44d#diff-72183efe31769d15d999b988b3c9038a1dce3e6c193d8d4c508d72bb7c5a8ffb) 的实现。

然后我尝试[加一个 SQL parser](https://github.com/ClickHouse/ClickHouse/commit/c788fd5bcc4a247bf07e841c4d21f4706bc721c4)。第一次尝试用 boost::spirit，失败了。过了一段时间，我写了一个[递归下降 parser](https://github.com/ClickHouse/ClickHouse/commit/8fc01e90d76500f35a41c699c1fcf2fb227b5ffc#diff-743448f0b435230d9e2441831ea64813424dd817793215a4d62430603b7456f8)。

有些早期想法被否决、后来又重新引入，这一点值得一说。最初我试过加一个变长编码数字的列，因为太慢被删掉了，直到很久之后我们才引入与列无关的[自定义压缩编解码器](https://clickhouse.com/docs/sql-reference/statements/create/table#column_compression_codec)。最初我还加过一个 `Variant` 列类型来装任意字段值，同样太慢，被我删掉了——更好的 [Variant 是在 2025 年加回来的](https://clickhouse.com/docs/sql-reference/data-types/variant)。我还做过一个定长数组类型，和变长数组并存，因为用不上而删掉；直到今天我们才[考虑把它加回来](https://github.com/ClickHouse/ClickHouse/issues/105705)。我相信删掉不必要的代码比增加新代码更重要，而今天删代码是我最喜欢做的事。你能在 ClickHouse 里找到很多标题为 "remove trash" 的 commit，以及[类似的](https://play.clickhouse.com/play?user=play#U0VMRUNUICogRlJPTSAiZ2l0X2NsaWNraG91c2UiLiJjb21taXRzIiBXSEVSRSBtYXRjaChtZXNzYWdlLCAndHJhc2h8Z2FyYmFnZXxzaGl0fGNyYXAnKSBPUkRFUiBCWSBsaW5lc19kZWxldGVkIC0gbGluZXNfYWRkZWQgREVTQyBMSU1JVCAxMDA=)。

[这里](https://play.clickhouse.com/play?user=play#U0VMRUNUICogRlJPTSAiZ2l0X2NsaWNraG91c2UiLiJjb21taXRzIiBXSEVSRSBhdXRob3IgPSAnQWxleGV5IE1pbG92aWRvdicgT1JERVIgQlkgbGluZXNfZGVsZXRlZCAtIGxpbmVzX2FkZGVkIERFU0MgTElNSVQgMTAw)可以看到在 ClickHouse 里测试的[第一张真实表结构](https://github.com/ClickHouse/ClickHouse/commit/abf4c945517006f119f1fdf1e6dd76e9598f78d0#diff-af436c56d04c855a5d91b381600f2887c716dc05752577c4afd57242522d6b24)——就是那张 `hits` 表，你今天还能在 [ClickBench](https://benchmark.clickhouse.com/) 里看到它。

在尝试读写这张表时发现 C++ 的 iostreams 很慢，所以[在这个 commit 里](https://github.com/ClickHouse/ClickHouse/commit/f6f252b8f2bc605f45b4d147dff564d9a9d9e87c#diff-556e240a7ccff5c9b38926aaf3327ca7066e66087d2143f9533289ad0519ee6b)你能看到 `WriteBuffer`、`ReadBuffer` 的引入，它们今天仍在使用。

SQL 里最初的函数[出现在这里](https://github.com/ClickHouse/ClickHouse/commit/54808431ec1a725819721ed833bb16e1f2e7b139#diff-745f3b65a695320def044d03917ae84ed90e4d72f1f5f27e9462b8da47387c8c)——算术运算符。它让第一个 [SELECT 查询解释器](https://github.com/ClickHouse/ClickHouse/commit/420e68e7c7866a5e2874c35479c0ecc45f925358#diff-a0252c7b24b6cab6fa9376b0af26107533534e079f8b1efb224fdcf2a61e224f)成为可能。那时 SELECT 查询解释器只能从测试程序里调用，但它让快速实现新的[聚合](https://github.com/ClickHouse/ClickHouse/commit/5c7ea6af1f45e6a10379c305a758d6d965228c51#diff-1987e4f438cd0f68180448b9bf34d35f2b9a0f59bc7ea9b41c7614b0b44e2d27)与普通函数、关系算子、数据格式和其他组件成为可能。

ClickHouse server 在 [2012 年 3 月 9 日](https://github.com/ClickHouse/ClickHouse/commit/d2c7aafe1436b6a4e26eb2ac29ffe4e401d52986)被引入，clickhouse-client 在 [3 月 25 日](https://github.com/ClickHouse/ClickHouse/commit/5a3649b1086c7468603347a9ba541823e32b962b#diff-d25929e577f94246434ba21301c0db68b0203927dfda5d03ffc9275fb29fa248)。再加上 `Log`、`TinyLog`、`Merge`、`Distributed` 和 `Memory` 这几个表引擎，已经足够把 ClickHouse 部署到生产。第一次部署的用途是存放持续到达的日志块以便后续处理，以及在原始日志之上做全局查询（这正是 `Merge` 和 `Distributed` 干的事）。可以说 ClickHouse 的第一个生产用途，是一个带 SQL 查询的持久化日志队列 😂

接着我加了 [MergeTree](https://github.com/ClickHouse/ClickHouse/commit/ec6f27168ef16c1dbf08311e8d55e729e23d5db7)——它让数据能在后台做增量排序，于是数据按时间到达的同时，按单个网站做范围查询依然很快，我们可以把它部署到生产，替掉早期两个原型 OLAPServer 和 Metrage。第一个版本里有几处对我们生产环境而言挺古怪的设计，比如夜里对数据 part 做更激进的归并。

2012 年我有机会招到团队里的第 2 号员工 **Michael Kolupaev**，很荣幸到今天仍与他共事。

我们的生产部署在多个区域数据中心，而基础设施团队每个月会故意关掉一个数据中心一小时（这叫 "drills"），让没有准备的服务真的经历一次宕机——目的是教会每个人去实现高可用的多数据中心服务。所以生产里的所有东西都必须在多个数据中心复制。最初我用简单的双写，并在某个数据中心恢复后回填。但我们想要 100% 一致性和自动修复，这就需要分布式共识。我有些同事是 Java 工程师，于是他们把我们带上了 ZooKeeper 这条船（别担心，我原谅他们了），Michael 用 ZooKeeper 作为元数据层实现了 [ReplicatedMergeTree](https://github.com/ClickHouse/ClickHouse/commit/750cb44f94426def52853ab4b2474d75a562dea9)。这让 ClickHouse 在 2014 年得以部署到生产、承接面向用户的查询。

## ClickHouse 是如何开源的？

2014 年 ClickHouse 已经在生产环境运行，每天存储数千亿条记录，并实时回答客户的查询。我也把它开放给了公司里的数据科学家，他们用它计算互联网上的趋势。我把 ClickHouse 的用法写成了一份简单的[文档](https://presentations.clickhouse.com/original_website/reference_en.html)。其他部门——广告、电商、基础设施、商业分析——也试了 ClickHouse，并把一些用例从别的系统迁过来，比如内部的 map-reduce（他们真的是用 Perl 在文本日志上写 job）、MySQL 和 Postgres。到 2014 年底，ClickHouse 已经被广泛使用，但只在一家公司内部（有一个例外：**CERN** 在一个合作项目里部署了它，用于 [LHCb 实验](https://en.wikipedia.org/wiki/Large_Hadron_Collider)）。

当我在技术会议上听演讲、[读博客](https://clickhouse.com/blog/tech-blogs)时，我注意到在其他公司，工程师常常在做类似 OLAPServer 或 Metrage 的事，因为现有数据库没有一个能在他们的用例上好好工作——这个故事我太熟悉了！于是我想：如果我能出去讲 ClickHouse 呢？2015 年我发表了一篇关于 ClickHouse 的文章（[译文](https://clickhouse.com/blog/evolution-of-data-structures-in-yandexmetrica)），它进一步证明了外界的兴趣。我的想法是：如果我把它开放给所有人，它就能填上这个空位；如果我不做，早晚会有别人做，而这个念头真的很可怕。

我准备了一份清单去说服公司管理层批准开源发布，列出了潜在收益与潜在风险。不知怎么的我说服了他们，于是我做了一份发布计划，设计师做了[第一个 logo](https://github.com/ClickHouse/clickhouse-presentations/blob/master/original_website/logo.svg)，我做了[第一个网站](https://presentations.clickhouse.com/original_website/)、准备了博客文章、和基础设施团队一起建了 Debian 仓库，然后在 2016 年 6 月 15 日向全世界开放。

我希望这个故事也能鼓励每一位工程师试着把自己的代码开源。最坏的情况是什么都不会发生，但有可能它会影响好几代人，就像 ClickHouse 那样！不要因为怕代码丢人而犹豫——我刚给你看了我十五年前写的代码，它看起来还挺好笑的。今天，ClickHouse 是最流行的分析型数据库，被全世界最大的那些公司使用。

---

## 总结

- **十年是一个关于「层级」的故事，而不是关于「发布」的故事。**ClickHouse 把开源定义成四个等级，并刻意选择难度最高的 Level 3：贡献指南、任务追踪、代码评审、路线图、CI 全部公开。这个选择决定了后面两千多名贡献者的参与方式。
- **它先是一个内部工具，然后才是一个开源项目。**2009 年的 commit 只是 libc 函数替换，2008 年 12 月的 OLAPServer 和随后的 Metrage 都是为解一个很具体的问题写的。开源发生在 2016 年，距离第一行代码已经七年——这段「先在自己生产里跑够」的时间是它敢开放的底气。
- **架构上的关键决定只有一步：把列式存储和归并树合起来。**列式给了聚合速度，MergeTree 给了「数据按时间到达、仍能按任意维度快速范围查询」的能力。今天的 MergeTree 家族、ReplicatedMergeTree、乃至物化视图，都可以看作这一步的延长线。
- **删代码是这套工程观里被低估的部分。**变长编码列、早期 Variant、定长数组都被删过；Variant 直到 2025 年才以更好的实现回归，定长数组到写这篇文章时还在被重新考虑。早期被删的东西不代表判断错了，只代表当时的实现不够好。
- 对读者的实际含义：如果你在评估要不要开源自己的项目，这篇文章的立场很明确——最坏的结果是什么都不发生，但前提是你愿意像维护生产系统一样维护它的开发流程，而不只是把代码推上去。只做到 Level 0 或 Level 1 的「开源」，基本不会带来它描述的这些回报。
