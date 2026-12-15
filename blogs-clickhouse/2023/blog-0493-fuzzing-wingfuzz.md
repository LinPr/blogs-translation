# 与 WINGFUZZ 的模糊测试合作（第一部分）

> 原文标题：Fuzzing collaboration with WINGFUZZ - Part 1
> 原文链接：https://clickhouse.com/blog/fuzzing-wingfuzz
> 发布日期：2023-08-08
> 原文作者：San Tran

---

## 核心要点

- 这篇介绍与 [WINGFUZZ](https://en.shuimuyulin.com) 团队的合作：对方用两项技术改造自研引擎——**基于元数据的免文法变异**与**基于类型亲和性（type-affinity）的序列生成**，正好补上 ClickHouse 2021 年[AST fuzzer](https://clickhouse.com/blog/fuzzing-click-house) 的盲区。
- 免文法变异把 DBMS 状态归纳成**元数据图**，随机重排已有语句后做元数据引导的替换，修正重排带来的语义错误；对应论文是 ["Griffin: Grammar-Free DBMS Fuzzing"](http://wingtecher.com/themes/WingTecherResearch/assets/papers/ASE22-Griffin.pdf)（ASE 2022）。
- 序列生成按类型亲和性记录「有意义的 SQL 类型对」（如 `INSERT` 与 `SELECT`），配合覆盖率反馈，逐步拼出 `CREATE → INSERT → CREATE TRIGGER → INSERT → SELECT` 这类多类型长序列；对应论文是 ["Sequence-Oriented DBMS Fuzzing"](http://wingtecher.com/themes/WingTecherResearch/assets/papers/LEGO_ICDE2023.pdf)（ICDE 2023）。
- 团队最近一批报了 **8 个**独立问题，ClickHouse 核心工程团队在它们进入 GitHub issue 后立即处理；其中有的问题（如 [issue #52407](https://github.com/ClickHouse/ClickHouse/issues/52407)）**四个月前才被引入**——在 ClickHouse 这种开发速度下，fuzzing 对稳定性与安全性不可或缺。
- 下一步：安全团队正与 WINGFUZZ 团队、ClickHouse 工程团队一起，把 WINGFUZZ 引擎接入**日常测试**，这会在本系列下一篇展开。

## 导读

这篇是 ClickHouse 与外部安全团队 WINGFUZZ 合作的第一部分，性质偏「合作公告 + 技术拆解」。它回答的问题是：ClickHouse 自己已经有 AST fuzzer，为什么还要跟外部团队合作，对方的引擎又补上了哪些盲区。答案是 WINGFUZZ 走了一条不依赖 SQL 文法的路线——用元数据图保证重排后的语句在语义上仍然说得通，再用类型亲和性主动探索「不同类型语句组合」这个 ClickHouse 自有 fuzzer 探索不足的空间。读完你能看到两种 fuzzing 思路的分工：一个在既有语料周边做深挖，一个在语句类型的组合维度上做广探。

---

2021 年，[Alexander Kuzmenkov](https://clickhouse.com/blog/fuzzing-click-house) 分享过一些关于 ClickHouse 数据库 fuzzing 工作的情况，以及 ClickHouse 核心工程团队和众多贡献者如何持续改进测试覆盖。「测试是软件开发中的一个大问题：永远都不够。」Alexander 这样说。

Fuzzing 一直是 ClickHouse 的重要组成部分。就在 Alexander 那篇博客的同一年，我们的创始人 Alexey 也在 Siberia C++ 用户组讲了我们团队用来找 bug 的各种 fuzzing 方法（[视频](https://www.youtube.com/watch?v=tNqzCPe3g4E)、[幻灯片](https://presentations.clickhouse.com/cpp_siberia_2021/index.html)）。那场演讲涵盖了很多话题，从简单的 fuzzing 技巧，到使用 libfuzzer 和 AST Fuzzer 这类更复杂的方案。

除了上面这些工作，我们也在积极与其他安全团队、研究者和合作伙伴一起对 ClickHouse 数据库做 fuzzing。这篇博客我们来聊与 [WINGFUZZ 团队](https://en.shuimuyulin.com)近期的一次合作经历。通过这次合作以及该团队打造的创新 fuzzing 技术，我们在 ClickHouse 中发现了若干新问题和有趣的边角情况。

## WINGFUZZ 技术内幕

为了理解双方是如何协作的，让我们按 WINGFUZZ 团队自己的讲解，看看这套 fuzzing 引擎的内部。

WINGFUZZ 的数据库 fuzzing 引擎能生成**语义正确的 SQL 序列**，且覆盖类型远多于常规方案。它主要利用两项优化技术：**基于元数据的免文法变异**，以及**基于类型亲和性的序列生成**。

基本上，每个 DBMS 都有自己独特的特性和 SQL 方言，ClickHouse 也不例外。WINGFUZZ 不依赖文法，而是把数据库状态归纳成一张**元数据图（metadata graph）**——一种轻量数据结构，用于提高 fuzzing 中变异的正确性。

具体来说，它先在内置 SQL 测试用例执行时跟踪其元数据，再迭代地构建元数据图，用来描述元数据和语句之间的依赖关系。基于这些元数据图，它通过随机重排已有语句来生成带新序列的测试用例，并执行**元数据引导的替换**，修正重排之后出现的语义错误。

免文法 fuzzing 的技术细节可参见 ["Griffin: Grammar-Free DBMS Fuzzing" 研究论文](http://wingtecher.com/themes/WingTecherResearch/assets/papers/ASE22-Griffin.pdf)。

为了探索更大的输入空间，WINGFUZZ 能生成的 SQL 序列类型比别的 fuzzer 多得多。序列生成的关键思想是**类型亲和性（type-affinity）**，它刻画 SQL 类型对（例如 `INSERT` 与 `SELECT`）之间「有意义的共现关系」。

在每一次 fuzzing 迭代中，WINGFUZZ 先去探索由序列导向变异生成的 SQL 语句，并结合覆盖率反馈分析亲和性。序列导向的变异包括替换、插入和删除，如下图。如果变异后的种子覆盖了 DBMS 中新的代码区域，那么由类型变化导致的类型亲和性会被记录下来。

![sequence-oriented mutations](https://clickhouse.com/uploads/Clean_Shot_2023_08_08_at_09_51_39_1ed9428e77.png)

接下来，当记录到新的类型亲和性时，WINGFUZZ 会逐步生成包含这些类型对的新的 SQL 类型序列，并把它们实例化成真正可跑的 SQL 测试用例。下图展示了 WINGFUZZ 如何找到一条有意义的 SQL 序列，它由 `CREATE`、`INSERT`、`CREATE TRIGGER`、`INSERT` 和 `SELECT` 组成。

![WINGFUZZ finds a meaningful SQL sequence](https://clickhouse.com/uploads/Clean_Shot_2023_08_08_at_09_51_49_a024b6787d.png)

序列导向 fuzzing 的更多技术细节可参见 ["Sequence-Oriented DBMS Fuzzing" 研究论文](http://wingtecher.com/themes/WingTecherResearch/assets/papers/LEGO_ICDE2023.pdf)。

{{< figure src="/images/posts/clickhouse/blog-0493-fuzzing-wingfuzz/01-flow.svg" caption="WINGFUZZ 的两条循环互为供给：元数据图保证重排后的语句仍然语义合法，覆盖率反馈则把「有意义的类型对」沉淀下来，喂给下一轮的序列生成。" >}}

> 💡 **译注**：为什么「元数据图」这一步是必需的？随机重排 SQL 语句的顺序，绝大部分时候会立刻产生一堆语义错误——`INSERT` 跑到 `CREATE TABLE` 前面，`SELECT` 引用还没建出来的列。这类错误对 fuzzing 毫无价值：它们走的是数据库最外层、最成熟的报错路径，覆盖不到新代码。所以必须有一个廉价的结构告诉引擎「这条语句依赖了哪些表和列、创建了哪些新对象」，重排之后据此把引用重新指向仍然存在的对象。ClickHouse 自己的 AST fuzzer 之所以不需要这一步，是因为它不重排语句、只改单条语句内部的表达式——两者的取舍正好互补。

## 问题与修复

我们在[测试目录](https://github.com/ClickHouse/ClickHouse/tree/master/tests/queries/0_stateless)里有大量现成的测试查询，这让 WINGFUZZ 团队能很快适配他们独特的方法，并开始对 ClickHouse 做 fuzzing。

过去几个月里 WINGFUZZ 团队陆续报过一些 bug；最近他们做了一些调整，又报了一批 **8 个**独立发现。这些问题一进 GitHub issue，我们就由核心工程团队立即处理（见下图）。

![wingfuzz-3](https://clickhouse.com/uploads/Clean_Shot_2023_08_08_at_09_52_35_7438bd704a.png)

有意思的是，其中一些发现，比如[这一个](https://github.com/ClickHouse/ClickHouse/issues/52407)，**四个月前才被引入**。这说明以 ClickHouse 的开发速度，fuzzing 在我们持续前进、构建新功能的过程中，对保证产品的稳定性与安全性起着关键作用。

## 下一步是什么？

这篇博客的核心要点是：对每一种数据库技术来说，改进 fuzzing 技术都很重要。fuzzing 越多，覆盖越广，越好。在 ClickHouse，我们认识到这一点，并在扩展功能集的同时持续把更多 fuzzer 接入日常开发流程。这种主动做法确保每个版本的 ClickHouse 交付时都最大程度地聚焦于安全与可靠。

与以往的 fuzzing 工作一样，我们的团队并没有止步于这批最初的发现。我们的安全团队正与 WINGFUZZ 团队以及 ClickHouse 工程团队合作，把 WINGFUZZ 的 fuzzing 引擎集成进日常测试。这将在这个系列博客的下一部分中介绍。

最后，我想分享一句我们创始人 Alexey 对 WINGFUZZ 团队说的话。这句话对所有 fuzzer 爱好者都是一个公开挑战！

![wingfuzz-4](https://clickhouse.com/uploads/wingfuzz_4_304613778c.png)

---

## 总结

1. **两种 fuzzing 的分工是「深挖」与「广探」**：ClickHouse 的 AST fuzzer 在既有语料周边变异表达式，WINGFUZZ 则在语句类型的组合维度上重新排序与拼接，二者覆盖面互补。
2. **免文法的代价与解法**：不写语法规则省掉了前期投入，但必须用元数据图补上「语义合法性」这一环，否则绝大多数变异都浪费在最外层的报错路径上。
3. **类型亲和性是个可复用的思路**：把「哪两种语句类型放在一起能产生新的代码覆盖」沉淀成可检索的记录，等价于给 fuzzer 加了一张「组合地图」，比纯随机拼接高效得多。
4. **fuzzing 的收益与开发速度正相关**：本次有个问题四个月前才引入，说明功能迭代越快，回归窗口越短，持续 fuzzing 的边际价值越高。
5. **边界**：这类合作产出的是「发现问题的能力」，不是「已修复保证」；是否修复、多久修复仍取决于核心团队的排期。文中 8 个发现的具体影响面需看对应 issue。
