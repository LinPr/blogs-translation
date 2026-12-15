# ClickHouse 24.1 版本发布

> 原文标题：ClickHouse Release 24.1
> 原文链接：https://clickhouse.com/blog/clickhouse-release-24-01
> 发布日期：2024-02-12

---

## 核心要点

- 24.1 包含 **26 个新特性、22 项性能优化、47 个缺陷修复**，是 2024 年的第一版。
- 新增实验特性 **`Variant` 类型**：一个嵌套列的判别联合（discriminated union），例如 `Variant(Int8, Array(String))` 的每个值要么是 `Int8`、要么是 `Array(String)`；需要打开 `allow_experimental_variant_type` 与 `use_variant_as_common_type` 两个设置。
- **字符串相似度函数成组补齐**：在已有 `levenshteinDistance` 之外新增 `damerauLevenshteinDistance`、`jaroSimilarity`、`jaroWinklerSimilarity`，示例中 "example" 与 "exmalpe" 的距离从 3 降到 2。
- **FINAL 在 ReplacingMergeTree 上引入垂直化查询时合并**：先只合并排序键列并生成行级存活位图，再按位图逐列过滤，降低 CPU cache 抖动；示例查询从 0.011 秒降到 0.004 秒、内存从 1.10 MiB 降到 475 KiB。
- **视图支持 `SQL SECURITY` / `DEFINER`**：可以让低权限用户通过视图读取数据，而无需授予底层表的访问权。
- 集成方面的重点是 [ClickHouse Grafana 插件 v4 正式可用](https://clickhouse.com/blog/clickhouse-grafana-plugin-4-0)，改进集中在 observability 场景。

## 导读

这是 24.1 的月度发布说明，回答的是「这一版里哪几个变化会改变你写 SQL 的方式」。文章挑出五件事展开：`Variant` 类型如何消解「同一列里类型不一致」的尴尬、四个字符串距离函数怎么用域名抢注检测来演示、FINAL 为什么在 ReplacingMergeTree 上还有一层垂直优化的空间，以及视图权限模型的新解法。读完你能判断 `Variant` 什么时候该用、什么时候该退回 `JSON`/`Dynamic`，也能理解 FINAL 的垂直算法为什么能减少 cache 换出。

---

欢迎来到 2024 年的第一个版本！ClickHouse 24.1 包含 **26 个新特性** 🎁 **22 项性能优化** 🛷 **47 个缺陷修复** 🐛

和往常一样，本文只重点介绍一小部分新特性与改进，但这个版本还包括：生成 shingle、Punycode 相关函数、来自 Datadog 的分位数草图（quantile sketches）、写文件时的压缩控制、HTTP 输出与并行副本的提速，以及 Keeper 和 merge 的内存优化。

在集成方面，我们也很高兴地[宣布 ClickHouse Grafana 插件 v4 正式可用](https://clickhouse.com/blog/clickhouse-grafana-plugin-4-0)，其重要改进集中在把 ClickHouse 用于 observability 场景。

## 新贡献者

一如既往，我们特别欢迎 24.1 中所有的新贡献者！ClickHouse 的流行在很大程度上要归功于社区的努力。看着这个社区不断成长，总让人心怀敬意。

以下是新贡献者的名字：

> Aliaksei Khatskevich, Artem Alperin, Blacksmith, Blargian, Eyal Halpern Shalev, Jayme Bird, Lino Uruñuela, Maksim Alekseev, Mark Needham, Mathieu Rey, MochiXu, Nikolay Edigaryev, Roman Glinskikh, Shaun Struwig, Tim Liou, Waterkin, Zheng Miao, avinzhang, chenwei, edpyt, mochi, and sunny19930321.

提示：如果你好奇我们是怎么生成这份名单的……[点这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

如果你在这份名单里看到自己的名字，请联系我们……不过我们也会在 Twitter 等地方找到你。

[YouTube 视频：24.1 发布概览](https://www.youtube.com/watch?v=pBF9g0wGAGs)

你也可以[查看演示文稿](https://presentations.clickhouse.com/release_24.1/#)。

## Variant 类型

### 由 Pavel Kruglov 贡献

这个版本[引入了 `Variant` 类型](https://github.com/ClickHouse/ClickHouse/pull/58047)，不过它仍处于实验阶段，所以需要配置以下设置才能使用。

```sql
SET allow_experimental_variant_type=1,
   use_variant_as_common_type = 1;
```

`Variant` 类型是给 ClickHouse 增加[半结构化列](https://github.com/ClickHouse/ClickHouse/issues/54864)这一长期项目的一部分。该类型是嵌套列的一个判别联合。例如，`Variant(Int8, Array(String))` 的每个值要么是 `Int8`、要么是 `Array(String)`。

这个新类型在处理 map 时会派上用场。例如，设想我们想创建一个值类型各不相同的 map：

```sql
SELECT
    map('Hello', 1, 'World', 'Mark') AS x,
    toTypeName(x) AS type
FORMAT Vertical;
```

这在过去通常会抛异常：

```txt
Received exception:
Code: 386. DB::Exception: There is no supertype for types UInt8, String because some of them are String/FixedString and some of them are not: While processing map('Hello', 1, 'World', 'Mark') AS x, toTypeName(x) AS type. (NO_COMMON_TYPE)
```

而现在它会返回一个 `Variant` 类型：

```sql
Row 1:
──────
x:    {'Hello':1,'World':'Mark'}
type: Map(String, Variant(String, UInt8))
```

从 CSV 文件读取时也可以使用这个类型。例如，设想我们有下面这个类型混杂的文件：

```shell
$ cat foo.csv
value
1
"Mark"
2.3
```

处理该文件时，我们可以加一条 schema 推断提示，让它使用 `Variant` 类型：

```sql
SELECT *, * APPLY toTypeName
FROM file('foo.csv', CSVWithNames)
SETTINGS
  schema_inference_make_columns_nullable = 0,
  schema_inference_hints = 'value Variant(Int, Float32, String)'

┌─value─┬─toTypeName(value)───────────────┐
│ 1     │ Variant(Float32, Int32, String) │
│ Mark  │ Variant(Float32, Int32, String) │
│ 2.3   │ Variant(Float32, Int32, String) │
└───────┴─────────────────────────────────┘
```

目前它还不能用于字面量数组，所以下面这段会抛异常：

```sql
SELECT
    arrayJoin([1, true, 3.4, 'Mark']) AS value,
    toTypeName(value)


Received exception:
Code: 386. DB::Exception: There is no supertype for types UInt8, Bool, Float64, String because some of them are String/FixedString and some of them are not: While processing arrayJoin([1, true, 3.4, 'Mark']) AS value, toTypeName(value). (NO_COMMON_TYPE)
```

但你可以改用 `array` 函数，这样就会使用 `Variant` 类型：

```sql
select arrayJoin(array(1, true, 3.4, 'Mark')) AS value, toTypeName(value);


┌─value─┬─toTypeName(arrayJoin([1, true, 3.4, 'Mark']))─┐
│ 1     │ Variant(Bool, Float64, String, UInt8)         │
│ true  │ Variant(Bool, Float64, String, UInt8)         │
│ 3.4   │ Variant(Bool, Float64, String, UInt8)         │
│ Mark  │ Variant(Bool, Float64, String, UInt8)         │
└───────┴───────────────────────────────────────────────┘
```

我们还可以从 `Variant` 对象中按类型读取各个值：

```sql
SELECT
    arrayJoin([1, true, 3.4, 'Mark']) AS value,
    variantElement(value, 'Bool') AS bool,
    variantElement(value, 'UInt8') AS int,
    variantElement(value, 'Float64') AS float,
    variantElement(value, 'String') AS str;


┌─value─┬─bool─┬──int─┬─float─┬─str──┐
│ 1     │ ᴺᵁᴸᴸ │    1 │  ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │
│ true  │ true │ ᴺᵁᴸᴸ │  ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │
│ 3.4   │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │   3.4 │ ᴺᵁᴸᴸ │
│ Mark  │ ᴺᵁᴸᴸ │ ᴺᵁᴸᴸ │  ᴺᵁᴸᴸ │ Mark │
└───────┴──────┴──────┴───────┴──────┘
```

> 💡 **译注**：`Variant` 走的是「判别联合」而不是「最小公共类型」的路线。传统做法遇到 `1` 和 `'Mark'` 会试图找一个能同时容纳两者的超类型（比如 `String`），这既损失精度也损失列式压缩效果；`Variant` 则给每个值打一个类型标签，各类型的数据各自存在子列里，读取时用 `variantElement` 按类型取。代价是每次读写都要处理标签列，所以它适合「类型确实混杂、但混杂的种类有限」的场景——如果需要成百上千种路径，那应该看后续的 `Dynamic` 和 `JSON`，而不是 `Variant`。

## 字符串相似度函数

### 由 prashantr36 与 Robert Schulze 贡献

刚接触 ClickHouse、动手试过 `LIKE` 运算符和匹配运算符的用户，常常会被它的性能惊到。取决于被匹配的表达式，它要么被映射成正则表达式，要么用那个相对冷门但实现高效的 [Volnitsky 字符串搜索算法](https://clickhouse.com/codebrowser/ClickHouse/src/Common/Volnitsky.h.html)做子串搜索。ClickHouse 还会尽力利用主键和[跳数索引](https://clickhouse.com/docs/en/optimize/skipping-indexes)来加速 `LIKE` / 正则匹配。

字符串匹配有很多应用，从数据清洗到 observability 场景下的日志检索，但两个字符串之间的「模糊」关系很难用 `LIKE` 模式或正则表达出来。现实世界的数据集往往更「脏」，需要比子串搜索更灵活的匹配能力——比如要找出拼错的字符串，或者由[光学字符识别（OCR）](https://en.wikipedia.org/wiki/Optical_character_recognition)产生的错误。

为应对这些挑战，业界已有若干知名的字符串相似度算法，包括 [Levenshtein](https://en.wikipedia.org/wiki/Levenshtein_distance)、[Damerau Levenshtein](https://en.wikipedia.org/wiki/Damerau%E2%80%93Levenshtein_distance)、[Jaro 相似度](https://en.wikipedia.org/wiki/Jaro%E2%80%93Winkler_distance#Jaro_similarity)和 [Jaro Winkler](https://en.wikipedia.org/wiki/Jaro%E2%80%93Winkler_distance#Jaro%E2%80%93Winkler_similarity)。这些算法被广泛用于拼写检查、抄袭检测等应用，也更广泛地用于自然语言处理、计算语言学和生物信息学领域。

所有这些算法都在搜索串与一组目标 token 之间计算某种字符串相似度（[编辑距离](https://en.wikipedia.org/wiki/Edit_distance)）。这个度量试图通过「把一个字符串变换成另一个所需的最少操作次数」来量化两个字符串有多不相似。各算法的差别在于允许哪些操作来计算距离，有些算法在计数时还会对特定操作加权。

在 24.1 中，我们在已有的 [Levenshtein 距离](https://clickhouse.com/docs/en/sql-reference/functions/string-functions#editdistance)支持之上，新增了 [Damerau Levenshtein](https://en.wikipedia.org/wiki/Damerau%E2%80%93Levenshtein_distance)、[Jaro 相似度](https://en.wikipedia.org/wiki/Jaro%E2%80%93Winkler_distance#Jaro_similarity)和 [Jaro Winkler](https://en.wikipedia.org/wiki/Jaro%E2%80%93Winkler_distance#Jaro%E2%80%93Winkler_similarity)对应的函数。

实现这个概念最知名的算法（知名到常被当作编辑距离的同义词）就是 Levenshtein 距离。这个度量计算把某个词变成另一个词所需的最少单字符编辑操作数。编辑操作只有 3 种：

* **插入（Insertions）**：向字符串中加入一个字符。
* **删除（Deletions）**：从字符串中移除一个字符。
* **替换（Substitutions）**：把字符串中的一个字符换成另一个字符。

两个字符串之间的 Levenshtein 距离，就是把一个字符串变换成另一个所需这些操作的最少次数。Damerau-Levenshtein 在这个概念上增加了**换位（transpositions）**，即交换相邻的两个字符。

例如，考虑 "example" 与 "exmalpe" 在 Levenshtein 和 Damerau Levenshtein 下的差异。

用 Levenshtein 距离，我们需要 3 步操作：

![string_similarity_01.png](https://clickhouse.com/uploads/string_similarity_01_b9500423bb.png)

用 ClickHouse 确认：

```sql
SELECT levenshteinDistance('example', 'exmalpe') AS d
┌─d─┐
│ 3 │
└───┘
```

用 Damerau Levenshtein 距离则只需要 2 步，因为有换位操作：

![string_similarity_02.png](https://clickhouse.com/uploads/string_similarity_02_56d4a494ca.png)

用 ClickHouse 新增的 [damerauLevenshteinDistance](https://clickhouse.com/docs/en/sql-reference/functions/string-functions#dameraulevenshteindistance) 函数确认：

```sql
SELECT damerauLevenshteinDistance('example', 'exmalpe') AS d
┌─d─┐
│ 2 │
└───┘
```

[Jaro 相似度](https://en.wikipedia.org/wiki/Jaro%E2%80%93Winkler_distance#Jaro_similarity)与 [Jaro Winkler](https://en.wikipedia.org/wiki/Jaro%E2%80%93Winkler_distance#Jaro%E2%80%93Winkler_similarity)算法有对应的等价函数，提供了计算编辑距离度量的另一种思路：它们除了考虑在给定距离范围内共有字符的数量，也把换位考虑进去。

为了演示这个功能及其可能的应用，我们来看[域名抢注（typosquatting）](https://en.wikipedia.org/wiki/Typosquatting)问题，也叫 URL 劫持。这是域名抢注（cybersquatting，占用他人品牌或版权名下的站点）的一种形式，针对的是在浏览器里输错网址的互联网用户（例如把 `google.com` 输成 `gooogle.com`）。由于这类站点常常是恶意的，品牌方了解哪些劫持自家域名的站点最常被访问会很有帮助。

检测这类拼写错误是字符串相似度函数的经典应用。我们只需要从目标站点出发，找出编辑距离小于 N 的最热门域名。为此我们需要一份带排名的域名集合。[Tranco](https://tranco-list.eu/) 数据集正是为此而生，它提供了一份按热度排序的域名列表。

_带排名的域名列表在网络安全和互联网测量中有广泛应用，但传统上容易被操纵和影响。Tranco 的目标正是解决这个问题，并用可复现的方法提供最新的列表。_

我们可以用两条简单命令把完整列表（含子域名）连同每个站点的排名一起插入 ClickHouse：

```sql
CREATE TABLE domains
(
	`domain` String,
	`rank` Float64
)
ENGINE = MergeTree
ORDER BY domain

INSERT INTO domains SELECT
	c2 AS domain,
	1 / c1 AS rank
FROM url('https://tranco-list.eu/download/PNZLJ/full', CSV)

0 rows in set. Elapsed: 4.374 sec. Processed 7.02 million rows, 204.11 MB (1.60 million rows/s., 46.66 MB/s.)
Peak memory usage: 116.77 MiB.
```

注意我们按 [Tranco 的建议](https://tranco-list.eu/list/PNZLJ/1000000)使用 `1/rank`，即：

> _第一个域名得 1 分，第二个得 1/2 分，……，最后一个得 1/N 分，未排名的域名得 0 分。这种方法大致反映了齐普夫定律和网站热度分布中的「长尾效应」。_

前 10 个域名应该都很眼熟：

```sql
SELECT *
FROM domains
ORDER BY rank DESC
LIMIT 10

┌─domain─────────┬────────────────rank─┐
│ google.com 	 │            	     1 │
│ amazonaws.com  │             	   0.5 │
│ facebook.com   │  0.3333333333333333 │
│ a-msedge.net   │            	  0.25 │
│ microsoft.com  │             	   0.2 │
│ apple.com  	 │ 0.16666666666666666 │
│ googleapis.com │ 0.14285714285714285 │
│ youtube.com	 │           	 0.125 │
│ www.google.com │  0.1111111111111111 │
│ akamaiedge.net │             	   0.1 │
└────────────────┴─────────────────────┘

10 rows in set. Elapsed: 0.313 sec. Processed 7.02 million rows, 254.36 MB (22.44 million rows/s., 813.00 MB/s.)
Peak memory usage: 34.56 MiB.
```

我们可以用一个简单查询、以 `facebook.com` 为例，测试这些字符串距离函数在识别域名抢注上的效果：

```sql
SELECT
	domain,
	levenshteinDistance(domain, 'facebook.com') AS d1,
	damerauLevenshteinDistance(domain, 'facebook.com') AS d2,
	jaroSimilarity(domain, 'facebook.com') AS d3,
	jaroWinklerSimilarity(domain, 'facebook.com') AS d4,
	rank
FROM domains
ORDER BY d1 ASC
LIMIT 10

┌─domain────────┬─d1─┬─d2─┬─────────────────d3─┬─────────────────d4─┬────────────────────rank─┐
│ facebook.com  │  0 │  0 │         	    1  │                  1 │ 	   0.3333333333333333 │
│ facebook.cm   │  1 │  1 │ 0.9722222222222221 │ 0.9833333333333333 │   1.4258771318823703e-7 │
│ acebook.com   │  1 │  1 │ 0.9722222222222221 │ 0.9722222222222221 │ 0.000002449341494539193 │
│ faceboook.com │  1 │  1 │ 0.9188034188034188 │ 0.9512820512820512 │ 0.000002739643462799751 │
│ faacebook.com │  1 │  1 │ 0.9743589743589745 │ 0.9794871794871796 │    5.744693196042826e-7 │
│ faceboom.com  │  1 │  1 │ 0.8838383838383838 │ 0.9303030303030303 │   3.0411914171495823e-7 │
│ facebool.com  │  1 │  1 │ 0.9444444444444443 │ 0.9666666666666666 │    5.228971429945901e-7 │
│ facebooks.com │  1 │  1 │ 0.9743589743589745 │ 0.9846153846153847 │   2.7956239539124616e-7 │
│ facebook.co   │  1 │  1 │ 0.9722222222222221 │ 0.9833333333333333 │  0.00000286769597834316 │
│ facecbook.com │  1 │  1 │ 0.9049145299145299 │ 0.9429487179487179 │    5.685177604948379e-7 │
└───────────────┴────┴────┴────────────────────┴────────────────────┴─────────────────────────┘

10 rows in set. Elapsed: 0.304 sec. Processed 5.00 million rows, 181.51 MB (16.44 million rows/s., 597.38 MB/s.)
Peak memory usage: 38.87 MiB.
```

这些看起来像是真实的域名抢注尝试，不过我们不建议你去访问它们！

品牌方可能想针对其中最热门的几个采取行动，把站点下架，甚至设法取得对应 DNS 记录并加上跳转到正确站点的重定向。例如 [facebool.com](http://facebool.com) 已经这么做了。

要制定一个可靠的度量标准来圈定需要处理的目标列表，远超出这篇博客的范围。作为示例，我们找出所有 Damerau-Levenshtein 距离为 1 的域名，按真实热度排序，并排除[首个有效子域](https://clickhouse.com/docs/en/sql-reference/functions/url-functions#firstsignificantsubdomain)已经是 `facebook` 的情况：

```sql
SELECT domain, rank, damerauLevenshteinDistance(domain, 'facebook.com') AS d
FROM domains
WHERE (d <= 1) AND (firstSignificantSubdomain(domain) != 'facebook')
ORDER BY rank DESC
LIMIT 10

┌─domain────────┬─────────────────────rank─┬─d─┐
│ facebok.com   │  0.000005683820436744763 │ 1 │
│ facbook.com   │  0.000004044178607104004 │ 1 │
│ faceboook.com │  0.000002739643462799751 │ 1 │
│ acebook.com   │  0.000002449341494539193 │ 1 │
│ faceboo.com   │ 0.0000023974606097221825 │ 1 │
│ facebbook.com │  0.000001914476505544324 │ 1 │
│ facebbok.com  │ 0.0000014273133538010068 │ 1 │
│ faceook.com   │     7.014964321891459e-7 │ 1 │
│ faceboock.com │     6.283680527628087e-7 │ 1 │
│ faacebook.com │     5.744693196042826e-7 │ 1 │
└───────────────┴──────────────────────────┴───┘

10 rows in set. Elapsed: 0.318 sec. Processed 6.99 million rows, 197.65 MB (21.97 million rows/s., 621.62 MB/s.)
Peak memory usage: 12.77 MiB.
```

这看起来是一份合理的起点清单。欢迎用你自己的域名重复一遍，并告诉我们是否有用！

> 💡 **译注**：四种算法的取舍在于「把什么样的错误算作一次操作」。Levenshtein 只承认插入、删除、替换，所以 "exmalpe" 这种相邻字符对调要付 3 步；Damerau-Levenshtein 把交换相邻字符也算一步，于是降到 2 步——这与人工录入错误的实际分布更贴合。Jaro/Jaro Winkler 换了个思路：不给绝对步数，而是给 0 到 1 的相似度，因此在短字符串上更稳定（距离为 1 对 11 个字符的域名来说信息量很低，相似度能区分 "facebool" 和 "faacebook"）。实战里通常先用距离做粗筛（`d <= 1` 走索引或至少能压住候选集），再用相似度排序决定优先级。

## ReplacingMergeTree 下 FINAL 的垂直算法

### 由 Duc Canh Le 与 Joris Giovannangeli 贡献

上一个月的版本已经为带 [`FINAL`](https://clickhouse.com/docs/en/sql-reference/statements/select/from#final-modifier) 修饰符的 `SELECT` 查询[带来了](https://clickhouse.com/blog/clickhouse-release-23-12#optimizations-for-final)显著的优化。本月的版本则带来了一项额外的优化，针对 `FINAL` 与 ReplacingMergeTree 表引擎一起使用的情形。

回顾一下，`FINAL` 可以作为查询修饰符，用于以 ReplacingMergeTree、AggregatingMergeTree 和 CollapsingMergeTree 引擎创建的表，以便在查询时即时补上尚未完成的数据转换。自 ClickHouse 23.12 起，匹配查询 `WHERE` 子句的表数据会依据排序键值划分为不相交区间和相交区间。不相交区间是只存在于单个 part 中的数据区域，因此无需转换；相反，相交区间中的行（按排序键值看）可能存在于多个 part 中，需要特殊处理。所有不相交数据区间都并行处理，就像查询里没有 `FINAL` 修饰符一样。这样只剩相交区间，对其在查询时即时套用表引擎的合并逻辑。

再回顾一下，下图展示了这些数据区间在查询时如何被一条[查询管道](https://clickhouse.com/blog/clickhouse-release-23-12#optimizations-for-final)合并：

![final_01.png](https://clickhouse.com/uploads/final_01_27361751d7.png)

被选中数据区间的数据按物理顺序、以 [block](https://clickhouse.com/docs/en/development/architecture#block) 为粒度（一个 block 合并了某个数据区间中多行相邻数据）流式读取，并用 [k 路归并排序](https://en.wikipedia.org/wiki/K-way_merge_algorithm)算法合并。

[ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree) 表引擎在合并时只保留某一行最近插入的版本（依据其所属 part 的创建时间戳），较老的版本被丢弃。为了合并来自各个流式数据 block 的行，算法会按行遍历 block 的列，并把数据拷贝到新 block 中。要让 CPU 高效执行这段逻辑，block 需要驻留在 CPU 缓存里，比如 L1/L2/L3 缓存。一个 block 包含的列越多，block 被反复从 CPU 缓存中换出的概率就越高，从而导致[缓存抖动（cache thrashing）](https://en.wikipedia.org/wiki/Thrashing_(computer_science))。下一张图说明了这一点：

![final_02.png](https://clickhouse.com/uploads/final_02_fe27a5a464.png)

我们假设 CPU 缓存能同时容纳示例数据中的两个 block。当上述合并算法按顺序遍历三个被选中匹配数据区间的 block、逐行合并它们的数据时，运行时会被最坏情况拖累——每次迭代都可能发生一次缓存换出。这需要把数据从主存反复拷贝到 CPU 缓存，不必要内存访问导致整体性能下降。

ClickHouse 24.1 试图用一个对缓存更友好的、专门针对 ReplacingMergeTree 的查询时合并算法来避免这一点，它的工作方式类似[垂直](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#more-parts--more-background-part-merges)后台合并算法。下一张图勾勒了这个算法的做法：

![final_03.png](https://clickhouse.com/uploads/final_03_e4e011278b.png)

归并排序时不再为每一行拷贝所有列的值，而是把合并算法拆成两个阶段。**阶段 1**：算法只合并排序键列的数据。在上面的示例中，我们假设列 c₁ 是一个排序键列。此外，基于排序键列的合并结果，算法会为各数据区间生成一个临时的行级过滤位图，标明哪些行能在常规合并中存活。**阶段 2**：用这些位图对数据区间做相应过滤，把所有旧行从后续处理步骤中剔除。这个过滤逐列进行，且只针对非排序键列。注意阶段 1 和阶段 2 各自占用的 CPU 缓存空间都比此前的 23.12 合并算法更少，从而减少 CPU 缓存换出，降低内存延迟。

我们用一个具体例子演示用在 `FINAL` 上的新垂直查询时合并算法。和上一篇发布说明一样，我们对英国房产价格[示例数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)中的表做了[少量修改](https://gist.github.com/tom-clickhouse/26a97634a427a0e67c7bdfce4011f3d5)，并假设该表存的是当前在售房源的报价，而不是已售出的房产。我们使用 ReplacingMergeTree 表引擎，这样就可以通过插入一行排序键值相同的新行来更新在售房源的价格等属性：

```sql
CREATE OR REPLACE TABLE uk_property_offers
(
    id UInt32,
    price UInt32,
    date Date,
    postcode1 LowCardinality(String),
    postcode2 LowCardinality(String),
    type Enum8('terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4, 'other' = 0),
    is_new UInt8,
    duration Enum8('freehold' = 1, 'leasehold' = 2, 'unknown' = 0),
    addr1 String,
    addr2 String,
    street LowCardinality(String),
    locality LowCardinality(String),
    town LowCardinality(String),
    district LowCardinality(String),
    county LowCardinality(String)
)
ENGINE = ReplacingMergeTree(date)
ORDER BY (id);
```

接下来我们向表中[插入](https://gist.github.com/tom-clickhouse/56ec97a75ebe0af7b64262ae34420142)约 1500 万行。

我们在 ClickHouse 24.1 上、关闭新的垂直查询时合并算法，跑一个带 `FINAL` 修饰符的典型分析查询，选出均价最高的三个主要邮编：

```sql
SELECT
    postcode1,
    formatReadableQuantity(avg(price))
FROM uk_property_offers
GROUP BY postcode1
ORDER BY avg(price) DESC
LIMIT 3
SETTINGS enable_vertical_final = 0;

┌─postcode1─┬─formatReadableQuantity(avg(price))─┐
│ W1A       │ 163.58 million                     │
│ NG90      │ 68.59 million                      │
│ CF99      │ 47.00 million                      │
└───────────┴────────────────────────────────────┘

0 rows in set. Elapsed: 0.011 sec. Processed 9.29 thousand rows, 74.28 KB (822.68 thousand rows/s., 6.58 MB/s.)
Peak memory usage: 1.10 MiB.
```

我们跑同一个查询，但打开新的垂直查询时合并算法：

```sql
SELECT
    postcode1,
    formatReadableQuantity(avg(price))
FROM uk_property_offers
GROUP BY postcode1
ORDER BY avg(price) DESC
LIMIT 3
SETTINGS enable_vertical_final = 1;

┌─postcode1─┬─formatReadableQuantity(avg(price))─┐
│ W1A       │ 163.58 million                     │
│ NG90      │ 68.59 million                      │
│ CF99      │ 47.00 million                      │
└───────────┴────────────────────────────────────┘

0 rows in set. Elapsed: 0.004 sec. Processed 9.29 thousand rows, 111.42 KB (2.15 million rows/s., 25.81 MB/s.)
Peak memory usage: 475.21 KiB.
```

注意第二次查询跑得更快，而且消耗的内存更少。

> 💡 **译注**：这里的关键约束是 CPU 缓存容量而不是磁盘或内存带宽。行式合并需要同时遍历多个 block 的所有列——一个 block 越宽，能同时留在 L1/L2 里的 block 就越少，于是每处理一行都可能发生一次换出。「垂直」的做法是把工作按列拆开：先用排序键列（通常很窄）算出「哪些行该留下」，得到一张位图；然后拿位图逐列过滤，一次只碰一列。这样任一时刻的工作集都只跟单列宽度有关，而不是整行宽度，缓存换出次数自然下降。注意这个优化只在 ReplacingMergeTree 上启用，因为它需要「按排序键判存活」这种特定语义。

## 国际化域名的世界

最后，Alexey 用本版本新增的 punycode 函数探索了国际化域名那值得商榷的质量。我们把视频中的那一段剪出来供你观赏。

[YouTube 视频：国际化域名与 punycode](https://www.youtube.com/watch?v=l5XlQCQDiLI)

## 总结

- **`Variant` 是「判别联合」而非「公共超类型」**：它保留每个值的原始类型、按类型分列存储，代价是标签列的读写开销。适合类型混杂但种类有限的列，上千种动态路径的场景应等 `Dynamic` / `JSON`。目前仍是实验特性，且字面量数组用不上，得走 `array()` 函数。
- **字符串相似度按需求选**：要「操作步数」用 Levenshtein / Damerau-Levenshtein（后者把相邻换位算一步，更贴合录入错误），要「0–1 相似度」用 Jaro / Jaro Winkler（短串上更稳）。域名抢注检测这种任务，通常距离做粗筛、相似度做排序。
- **FINAL 的垂直算法解决的是缓存局部性**：把「只合并排序键列 + 生成存活位图」和「按位图逐列过滤」拆成两阶段，任一阶段的工作集都窄于整行。示例里 0.011 秒 → 0.004 秒、1.10 MiB → 475 KiB，但样本只有 9.29 千行，宽表、多列场景下差距会更明显。
- **视图可以用 `DEFINER` 做权限收敛**：低权限用户只被授予视图的 `SELECT`，读不到底层表；示例里 Bob 查 `employees` 成功、查 `payroll` 报 `ACCESS_DENIED`。这适用于「按列裁剪」的多租户场景，但要注意视图定义者的权限变化会直接影响所有使用者。
- 升级注意：`Variant` 需要 `allow_experimental_variant_type` 与 `use_variant_as_common_type` 两个开关同时打开，否则 `map` 混合类型仍会报 `NO_COMMON_TYPE`。
