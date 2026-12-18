# 模糊测试 ClickHouse

> 原文标题：Fuzzing ClickHouse
> 原文链接：https://clickhouse.com/blog/fuzzing-click-house
> 发布日期：2022-07-12
> 原文作者：Alexander Kuzmenkov

---

## 核心要点

- ClickHouse 当时已有 **7.3 万行** SQL 测试（`tests/queries/0_stateless`），代码覆盖率达 **76%**，但新 bug 与回归仍会漏进来。
- 做法不是从零造语法生成器，而是**拿回归测试里现成的 SQL 当种子**：解析成 AST，在执行前随机变异，再跑一遍——实现只有约 **700 行 C++**。
- 变异策略里最有效的是**坏数字**（Bad Numbers）：`0`、`1`、2 的幂及邻近值、整数边界、`NaN`。`NaN` 尤其毒，因为它会让数值分支「两边同时成立」。
- 该 fuzzer 已找出**超过 200 个 bug**（GitHub 上 `fuzz` 标签），其中不乏严重逻辑错误和内存错误。
- 真正让 fuzzing 高效的前提是代码里**大量的断言与 `LOGICAL_ERROR` 检查**：用户错误是正常的，内部错误必定是 bug。
- 现已开放给用户：`clickhouse-client --query-fuzzer-runs=100`，输入任意查询，客户端会用它跑一百个随机变异查询。**切勿在生产上试**。

## 导读

这是一篇讲「怎么给一个 SQL 数据库做自动化测试」的工程笔记，作者是 ClickHouse 核心开发者 Alexander Kuzmenkov。文章回答的问题是：当 7.3 万行手写 SQL 测试、76% 覆盖率仍然挡不住新 bug 时，还能往哪儿加测试。结论是走 fuzzing，但不是从 SQL 语法开始生成，而是把已有的回归测试当作语料，解析成 AST 后做结构感知的随机变异。读完你能理解为什么「AST 变异 + 断言 + 随机混排」这套组合在数据库这种语义复杂的软件上特别划算，也能拿到自己跑一遍的方法。

---

测试是软件开发中的一个大问题：永远都不够。对一个数据库管理系统来说尤其如此——它的任务是解释一门查询语言，而这门语言作用在系统以分布式方式管理着的持久状态上。这三项功能中的每一项，即便单独拿出来测都够难，把它们组合起来就更糟。作为 ClickHouse 的开发者，我们从经验中深知这一点。尽管我们已经在持续集成系统里例行执行了各种类型的大量自动化测试，新的 bug 和回归仍会悄悄溜进来。我们一直在寻找提高测试覆盖率的方法，本文介绍我们在这方面的近期进展——**基于 AST 的查询 fuzzer**。

## 如何测试一个 SQL DBMS

对 SQL DBMS 来说，一种自然的测试形式是：写一个描述测试用例的 SQL 脚本，把它的参考结果记录下来。测试时我们运行脚本，检查结果是否与参考结果一致。很多 SQL DBMS 都采用这种做法，它也是你为任何 ClickHouse 功能或修复所应写的默认测试类型。目前我们仅 SQL 测试就已有 [7.3 万行](https://github.com/ClickHouse/ClickHouse/tree/master/tests/queries/0_stateless)，达到 [76% 的代码覆盖率](https://clickhouse-test-reports.s3.yandex.net/0/47d684a5c35410201d4dd4f63f3287bf25cdabb7/coverage_report/test_output/index.html)。

这种由开发者写几个简化示例、说明功能能怎么用和不能怎么用的测试形式，有时被称为「基于示例的测试（example-based testing）」。可惜的是，bug 往往出现在各种边角情况和功能的交叉点上，而手写枚举所有这些情况并不现实。有一种技术可以自动化这个过程，叫做「基于属性的测试（property-based testing）」。它让你写出更一般化的测试，形式是「对所有满足这些规格的取值，对它们做某种操作的结果应当满足另一个规格」。例如，这样的测试可以检查：如果你把两个正数相加，结果应当比这两个数都大。但你并不指定具体是哪两个数，只指定这些属性。然后，属性测试系统会随机生成一些满足规格的具体数值示例，并检查结果是否也满足其规格。

据说属性测试非常高效，但要求开发者花些精力、具备专门技巧才能以特定方式写出测试。还有一种广为人知的测试技术，在某种意义上算是属性测试的一个特例，且不需要开发者投入太多时间，它叫做 fuzzing（模糊测试）。当你对程序做 fuzzing 时，你按照某种文法生成随机输入喂给它，而你检查的属性是「程序能正确终止」（没有段错误、断言失败或其他类型的程序错误）。最常见的情况是，fuzzing 的输入文法很简单——比如比特翻转和加法，或者一个字典。可能的输入空间极其巨大，为了在其中找到有趣的路径，fuzzing 软件会记录被测程序对某个特定输入所经过的代码路径，并聚焦于那些能导向此前未见过的代码路径的输入。它还会用一些技巧去寻找有趣的常量值，等等。总的来说，fuzzing 让你在开发者参与不多的情况下自动发现程序中大量有趣的边角情况。

用比特翻转来生成合法的 SQL 查询要花很长时间，所以有一些系统基于 SQL 文法生成查询，例如 [SQLSmith](https://github.com/anse1/sqlsmith)。它们被成功用于发现数据库中的 bug。把这类系统用于 ClickHouse 会很有意思，但它需要前期投入去支持 ClickHouse 的 SQL 文法和函数——后者可能与标准有所不同。而且这类系统不使用任何反馈，所以虽然它们比原始文法的系统好得多，仍可能很难找到有趣的示例。但我们已经拥有一个庞大的语料库，里面是人写的有趣 SQL 查询——就在我们的回归测试里。也许我们可以把它们当作 fuzzing 的基础？我们试了，结果发现这件事出奇地简单而高效。

## 基于 AST 的查询 fuzzer

拿回归测试里的某个 SQL 查询来看。解析之后，在执行前对得到的 AST（抽象语法树，即解析后查询的内部表示）做变异，很容易就能给查询引入随机改动。对字符串和数组，我们做随机修改，例如插入一个随机字符或把字符串重复一遍。对数字，有一些众所周知的「坏数字」，比如 `0`、`1`、2 的幂及其邻近值、整数边界、`NaN`。`NaN` 在找 bug 上被证明特别有效——因为在数值代码里你经常会有一些可选分支，而对一个 `NaN`，两个分支会同时成立（或同时不成立），于是导致很难缠的后果。

另一件有意思的事是更换函数的参数，或更换 `SELECT`、`ORDER BY` 等子句里的表达式列表。当然，所有有意思的参数都可以从其他测试查询里取。更换查询中用到的表也是同理。当 fuzzer 在 CI 里运行时，它会以随机顺序运行所有 SQL 测试里的查询，并把此前见过的查询片段混进去。这个过程最终可以覆盖我们功能的所有可能排列。

fuzzer 的核心实现相对较小，约 **700 行 C++** 代码。原型几天就做出来了，但自然地，打磨它并在 CI 里常规使用花了明显更长的时间。它非常多产，已经让我们找到**200 多个 bug**（见 GitHub 上的 [`fuzz` 标签](https://github.com/ClickHouse/ClickHouse/labels/fuzz)），其中有些是严重的逻辑错误甚至内存错误。刚起步时，用最简单的只读查询就能让服务器段错误或陷入死循环，例如 `SELECT arrayReverseFill(x -> (x < 10), [])` 或 `SELECT geoDistance(0., 0., -inf, 1.)`。当然，我忍不住用其中一些查询把我们的[公开 playground](https://gh-api.clickhouse.com/play?user=play#LS0gWW91IGNhbiBxdWVyeSB0aGUgR2l0SHViIGhpc3RvcnkgZGF0YSBoZXJlLiBTZWUgaHR0cHM6Ly9naC5jbGlja2hvdXNlLnRlY2gvZXhwbG9yZXIvIGZvciB0aGUgZGVzY3JpcHRpb24gYW5kIGV4YW1wbGUgcXVlcmllcy4Kc2VsZWN0ICdoZWxsbyB3b3JsZCc=)打挂了，然后欣慰地看到服务器很快正确重启。这些查询其实是手工精简过的，fuzzer 正常生成的东西往往几乎无法辨认，例如：

```sql
SELECT
    (val + 257,
      (((tuple(NULL), 10.000100135803223), tuple(-inf)), '-1', (NULL, '0.10', NULL), NULL),
      (val + 9223372036854775807) = (rval * 100),
      tuple(65535), tuple(NULL), NULL, NULL),
    *
FROM
(
    SELECT dummy AS val
    FROM system.one
) AS s1
ANY LEFT JOIN
(
    SELECT toLowCardinality(toNullable(dummy)) AS rval
    FROM system.one
) AS s2 ON (val + 100) = (rval * 7)
```

原则上，我们可以用与 fuzzing 相同的方式修改 AST，来实现自动化的测试用例精简。但有个麻烦：每个「成功失败」的查询之后服务器就死了（请原谅这个双关），所以我们还没实现它。

fuzzer 找到的错误并非都有意义，有些相当无聊无害，比如越界参数返回了错误的错误码。我们仍会尝试全部修掉，因为这样能确保在正常运行时 fuzzer 找不到任何错误。这与编译器警告和其他可选诊断通常采取的做法类似——最好把每一种情况都修掉或禁掉，这样你就能确信：一切正常时确实没有诊断信息，而一旦出现新问题也很容易注意到。

在修掉大部分固有错误之后，这个 fuzzer 就变得能有效发现**新功能**里的错误了。引入新功能的 pull request 通常会加一个 SQL 测试，而我们在 fuzzing 时会格外关注这些新测试，为它们生成更多排列组合。即便测试的覆盖不够充分，fuzzer 也有很大机会找到缺失的边角情况。所以当我们看到某个 pull request 在不同配置下的 fuzzer 运行全部失败时，几乎总意味着它引入了新 bug。在开发需要新文法的功能时，为它补上 fuzzing 支持也很有帮助。我在窗口函数开发的早期就这么做了，它帮我找到了好几个 bug。

让 fuzzing 对我们真正高效的一个主要因素，是代码里有大量断言和其他程序逻辑检查。对仅用于 debug 的检查，我们使用 `<cassert>` 里普通的 `assert` 宏。对 release 模式下也需要的检查，我们使用带特殊错误码 `LOGICAL_ERROR` 的异常，它代表内部程序错误。我们做了一些工作来确保这些错误与用户操作不当导致的错误区分开来。对随机生成的查询报告用户错误是正常的（例如它引用了不存在的列），但当我们看到内部程序错误时，就知道那肯定是 bug，和断言失败一样。当然，即便没有断言，操作系统也会提供一些内存错误检查（段错误）。给程序加运行时检查的另一条路是使用某种 sanitizer。我们已经把大部分测试跑在 clang 的 Address、Memory、UndefinedBehavior 和 Thread sanitizer 下。把它们与这个 fuzzer 结合使用也被证明非常高效。

想亲眼看看 fuzzer 怎么工作，你只需要普通的 ClickHouse 客户端。启动 `clickhouse-client --query-fuzzer-runs=100`，输入任意查询，然后欣赏客户端「发疯」——它会改为运行一百个随机查询。当前会话里的所有查询都会成为 fuzzing 表达式的来源，所以试着输入几个不同的查询，结果会更有意思。注意不要在生产环境这么做！做完这个实验，你很快会注意到 fuzzer 倾向于生成运行时间极长的查询。这就是为什么在 CI 的 fuzzer 运行里，我们必须用相应的[服务器设置](https://clickhouse.com/docs/en/operations/settings/query-complexity/#:~:text=In%20the%20default%20configuration%20file,query%20within%20a%20single%20server.)来限制查询执行时间、内存用量等。之后我们遇到过一个啼笑皆非的场面：fuzzer 摸清了怎么解除限制——它生成了一条 `SET max_execution_time = 0` 查询，然后生成一条永不结束的查询，把自己搞失败了。所幸我们用[设置约束（settings constraints）](https://clickhouse.com/docs/en/operations/settings/constraints-on-settings/)打败了它的聪明。

![基于 AST 的查询 fuzzer：回归测试里的 SQL 既当种子又当变异素材，变异后的查询在带断言与 sanitizer 的服务端执行，任何内部错误即判定为新 bug。](/images/posts/clickhouse/blog-0492-fuzzing-click-house/01-flow.svg)

> 💡 **译注**：为什么「AST 变异」能比「按文法生成」更快出成果？因为查询的**语义合法性**绝大部分由 AST 结构本身保证——你把 `ORDER BY` 列表里的一个表达式换掉，得到的仍是一条能解析、能执行的查询；而语法生成器要先教会程序 ClickHouse 专有的文法、函数签名和类型规则，才有资格产出第一条合法查询。省下这笔前期投入，代价是变异只会在「已有测试覆盖的功能组合」附近探索，所以这套方法的收益高度依赖回归测试语料的广度——7.3 万行 SQL 测试在这里不只是测试，还是 fuzzer 的燃料。

## 其他的 fuzzer

我们讨论的基于 AST 的 fuzzer 只是 ClickHouse 里众多种 fuzzer 中的一种。Alexey Milovidov 有一个[演讲](https://www.youtube.com/watch?v=GbmK84ZwSeI&t=4481s)（俄语，[幻灯片在这里](https://presentations.clickhouse.com/cpp_siberia_2021/)）系统介绍了我们用到的所有 fuzzer。另一个有意思的近期进展，是把 [SQLancer](https://github.com/sqlancer/sqlancer) 中实现的主轴查询合成（pivoted query synthesis）技术应用到 ClickHouse 上。作者们不久会做[一个相关演讲](https://heisenbug-piter.ru/2021/spb/talks/nr1cwknssdodjkqgzsbvh/)，敬请关注。

*2021-03-11 [Alexander Kuzmenkov](https://github.com/akuzm)*

---

## 总结

1. **Fuzzing 的价值在于覆盖「组合爆炸」**：手写测试只能覆盖开发者想到的用法，而 bug 藏在功能交叉点和边角值上；AST 变异自动生成这些组合。
2. **种子质量决定效果**：不自己造文法，直接吃回归测试里的真实 SQL，前期成本几乎为零，且天然贴合产品实际用法——700 行代码换 200 多个 bug 的回报率正来自此。
3. **`NaN` 与整数边界是性价比最高的变异**：会让 `if` 的两条分支同时成立，直接攻击数值代码的隐含假设；任何做数值计算的系统都该把它们列为固定变异项。
4. **断言是 fuzzing 的放大器**：没有 `assert` 和 `LOGICAL_ERROR` 的区分，fuzzer 只能靠段错误发现问题；有了它们，「内部错误」本身就成了可判定的失败信号，噪音和信号才分得开。
5. **必须限制执行资源**：fuzzer 会生成跑不完的查询，还会试图用 `SET max_execution_time = 0` 绕过限制。生产环境绝不要开 `--query-fuzzer-runs`，CI 里也应通过 settings constraints 锁死上限。
6. **边界**：它只在现有测试语料附近探索，覆盖不到全新文法；新功能新增了语法时，需要同步补 fuzzing 支持。
