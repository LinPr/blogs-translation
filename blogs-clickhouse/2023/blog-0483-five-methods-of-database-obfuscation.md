# 数据库混淆的五种方法

> 原文标题：Five Methods For Database Obfuscation
> 原文链接：https://clickhouse.com/blog/five-methods-of-database-obfuscation
> 发布日期：2023-02-17
> 原文作者：Alexey Milovidov

---

## 核心要点

- 公开的性能测试必须能用公开数据复现，于是 ClickHouse 团队要造一份「结构与真实 Web 分析数据一致、但查不到任何真实用户痕迹」的合成数据集。
- 需要同时保住的四个属性：压缩率、列的基数（distinct 值个数）、多列之间的联合基数、以及可用于建模的概率分布形状。
- 作者试了五条路：显式概率模型（写十列就写不下去）、LSTM 生成（模型 1 GB、单 CPU 每秒约 100 行）、直接变异 LZ4 压缩字节、随机置换、马尔可夫模型。最后两条胜出并被合进一个工具。
- 最终产物是 **clickhouse-obfuscator**：输入任意格式的表 dump（CSV、TSV、JSONEachRow 等），用 `--structure` 声明列名与类型、`--seed` 指定密钥，输出**同样的行数**；随 `clickhouse-client` 一起安装，零依赖。
- 数值列走 **Feistel 网络**构造的伪随机置换（4 轮以上 + 密码学强的 F 函数即可近似强置换），因此 `COUNT(DISTINCT)` 与任意 `GROUP BY` 的结果在混淆前后完全相同；文本列走 **Order-N 马尔可夫模型**，用 8 字节滑动窗口的哈希取下一个字符，从而保住「同前缀的 URL 仍然同前缀」。
- 这样产出的数据已经公开，支撑 [ClickHouse 官方基准测试](https://benchmark.clickhouse.com/)：第三方可以拿它验证性能，也可以把自己的混淆数据交回来让 ClickHouse 针对其场景优化。

## 导读

这是一篇「工程复盘」，讲的是 ClickHouse 团队为了让性能测试可被外部复现，如何花了几年时间与「造一份像真数据的假数据」这件事搏斗。文章的价值不在结论，而在过程：为什么均匀分布的伪随机数毫无意义、为什么 HyperLogLog 和哈希表对哈希函数的要求完全不同、为什么「保住基数」本身就在泄漏信息。作者把五条候选路径连同各自的死法都写了出来，最后落到随机置换 + 马尔可夫模型两条技术上，并解释了 Feistel 网络为什么能让一个「输出乱码」的函数同时可逆。读完你能理解合成数据生成里那些绕不开的取舍，也能判断什么场景该用 `clickhouse-obfuscator`、什么场景别指望它做真正的脱敏。

---

## 很久很久以前……

ClickHouse 用户都知道，它最大的优势是高速处理分析查询。但这类说法必须靠可靠的性能测试来确认。这正是我们今天想聊的话题。

![benchmarks.png](https://clickhouse.com/uploads/benchmarks_24f1904cc9.png)

我们从 2013 年就开始跑测试，远早于 ClickHouse 开源。当时我们最关心的是 Web 分析产品的数据处理速度。这批数据我们从 2009 年 1 月就开始存了，后来才存进 ClickHouse。其中一部分从 2012 年起才写入数据库，另一部分是从 OLAPServer 和 Metrage（这套方案此前使用的数据结构）转换过来的。做测试时，我们从 10 亿次 pageview 的数据里随机抽了第一个子集。当时的 Web 分析平台还没有任何查询，所以我们自己设计了感兴趣的查询，把各种过滤、聚合、排序方式都用上了。

我们把 ClickHouse 的性能与 Vertica、MonetDB 这类同类系统做了对比。为避免偏见，测试由一位没有参与 ClickHouse 开发的员工执行；在所有结果拿到之前，代码里的特殊分支一律不做针对性优化。我们也是用同样的办法拿到了功能测试所需的数据集。

2016 年 ClickHouse 开源之后，开始有人质疑这些测试。

## 私有数据测试的缺陷

我们的性能测试：

- 无法被独立复现，因为它们用的是无法公开的私有数据。部分功能测试出于同样原因也不对外部用户开放。
- 需要继续演进。为了能定位系统各部分的性能变化，测试集必须大幅扩充。
- 不按 commit 或单个 pull request 运行。外部开发者无法检查自己的代码有没有引入性能回退。

要解决这些问题，可以索性扔掉旧测试，改用公开数据重写，比如[美国的航班数据](https://clickhouse.com/docs/en/getting-started/example-datasets/ontime/)和[纽约出租车行程](https://clickhouse.com/docs/en/getting-started/example-datasets/nyc-taxi)。或者直接用 TPC-H、TPC-DS 和 [Star Schema Benchmark](https://clickhouse.com/docs/en/getting-started/example-datasets/star-schema) 这类基准。缺点是这些数据与 Web 分析数据差得太远，而我们更希望保留原来的测试查询。

### 为什么必须用真实数据

性能只应该在来自生产环境的真实数据上测试。看几个例子。

### 例 1

假设你用均匀分布的伪随机数把数据库填满。这种情况下数据压缩根本不会生效，而数据压缩对分析型数据库是性命攸关的。选对压缩算法、并把它正确地集成进系统，这件事没有银弹，因为压缩本身就是「压缩/解压速度」与「潜在压缩效率」之间的折中。但压不动的系统注定是输家。如果你的测试用的是均匀分布的伪随机数，这个因素被直接忽略，结果就是失真的。

结论：测试数据必须有真实的压缩率。

### 例 2

假设我们关心这条 SQL 的执行速度：

```sql
SELECT RegionID, uniq(UserID) AS visitors
    FROM test.hits
GROUP BY RegionID
ORDER BY visitors DESC
LIMIT 10
```

这是 Web 分析产品里很典型的一条查询。哪些因素影响处理速度？

- `GROUP BY` 是怎么执行的。
- 计算 `uniq` 聚合函数用的是哪种数据结构。
- 一共有多少个不同的 RegionID，以及 `uniq` 函数的每个状态要占多少内存。

但还有一个重要因素：数据量在各地区之间分布不均。（它大概服从幂律。我把分布画在对数-对数图上，但不敢下定论。）如果是这样，取值少的那些 `uniq` 聚合状态必须只占很少的内存。当聚合键非常多时，每一个字节都要计较。怎么才能拿到同时具备这些性质的生成数据？显而易见的答案是用真实数据。

很多 DBMS 都用 HyperLogLog 数据结构来近似 `COUNT(DISTINCT)`，但都不太好用，因为这个结构的内存占用是固定的。ClickHouse 有一个函数会[组合三种不同的数据结构](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/uniqcombined)，按数据集大小切换。

> 💡 **译注**：为什么这里要强调「按大小切换」？固定内存的 HLL 在键少的时候浪费内存、在键多的时候精度不够；`uniqCombined` 在小规模下用数组/哈希表精确计数，中等规模切到 HyperLogLog，大规模再切到 uniqCombined 的自适应变体，于是「取值少的键几乎不占内存」这件事才成立。如果测试数据里每个键的取值数都差不多，这个优化根本不会被执行到，测出来的性能自然不是生产环境的性能。

结论：测试数据必须能充分表现真实数据的分布特性，也就是基数（每列的 distinct 值个数）和跨列基数（在若干列上联合统计出的不同取值个数）。

### 例 3

这次不测 ClickHouse DBMS 的性能，换点更简单的东西，比如哈希表。对哈希表来说，选对哈希函数至关重要。对 `std::unordered_map` 而言这没那么重要，因为它是基于链式（chaining）的哈希表，数组大小取的是质数。GCC 和 Clang 里的标准库实现，对数值类型默认用一个平凡的哈希函数。然而当我们追求极限速度时，`std::unordered_map` 并不是最好的选择。换成开放寻址（open-addressing）的哈希表，就不能随便拿个标准哈希函数用了，选对哈希函数成为决定性因素。

用随机数据做的哈希表性能测试很容易找到，但它们往往不考虑所用的哈希函数。很多哈希函数测试也只盯着计算速度和某些质量指标，却忽略了所用的数据结构。事实是，哈希表和 HyperLogLog 对哈希函数质量的要求并不相同。

![alexey_chat.png](https://clickhouse.com/uploads/alexey_chat_3f8db88301.png)

## 挑战

我们的目标是拿到一份用于性能测试的数据：结构与我们的 Web 分析数据一致、具备所有对基准测试有意义的性质，但数据里不能留下任何真实网站用户的痕迹。换句话说，数据必须被匿名化，同时仍然保留：

* 压缩率。
* 基数（distinct 值的个数）。
* 若干不同列之间的联合基数。
* 可用于数据建模的概率分布特性（例如我们相信各地区服从幂律分布，那么指数——也就是分布参数——在合成数据和真实数据上应该大致相同）。

怎么才能让数据有相近的压缩率？如果用 LZ4，二进制数据里的子串必须以大致相同的距离重复，且重复长度也要大致相同。对 ZSTD 来说，还要让每字节的熵也对得上。

最终目标是做一个公开可用的工具，任何人都能拿它把自己的数据集匿名化后发布。这样我们就能在别人的、与我们生产数据相似的数据上调试和测试性能。我们还希望生成出来的数据本身足够有趣。

不过这些要求定义得非常松散，我们也不打算为这个任务写一份正式的问题描述或规格说明。

## 可能的解法

我不想把这个问题说得多么重要。它从来没被排进计划，也没人真的打算去做。我只是盼着某天灵感突然降临，而我恰好心情不错，能把别的事全推后。

### 显式概率模型

- 我们想保住时间序列的连续性。这意味着对某些类型的数据，要建模的是相邻值之间的差值，而不是值本身。
- 要建模列的「联合基数」，就得显式反映列之间的依赖。比如每个 user ID 通常只对应很少几个 IP 地址，那么生成 IP 地址时，就得拿 user ID 的哈希值做种子，再加一点点别的伪随机数据。
- 我们不确定该怎么表达「同一个用户经常在相近时间访问域名相同的 URL」这种依赖。

这些都可以写进一个 C++「脚本」里，把分布和依赖硬编码进去。而马尔可夫模型是通过统计量、平滑和加噪组合得到的。我确实开始写这样一个脚本，但在为十列写完显式模型之后，无聊到无法忍受——而 Web 分析产品里的「hits」表早在 2012 年就有 100 多列了。

```c++
EventTime.day(std::discrete_distribution<>({
    0, 0, 13, 30, 0, 14, 42, 5, 6, 31, 17, 0, 0, 0, 0, 23, 10, ...})(random));
EventTime.hour(std::discrete_distribution<>({
    13, 7, 4, 3, 2, 3, 4, 6, 10, 16, 20, 23, 24, 23, 18, 19, 19, ...})(random));
EventTime.minute(std::uniform_int_distribution<UInt8>(0, 59)(random));
EventTime.second(std::uniform_int_distribution<UInt8>(0, 59)(random));

UInt64 UserID = hash(4, powerLaw(5000, 1.1));
UserID = UserID / 10000000000ULL * 10000000000ULL
    + static_cast<time_t>(EventTime) + UserID % 1000000;

random_with_seed.seed(powerLaw(5000, 1.1));
auto get_random_with_seed = [&]{ return random_with_seed(); };
```

优点：

- 概念上简单。

缺点：

- 工作量巨大。
- 方案只适用于一种类型的数据。

而我更想要一个通用解法，能用来混淆任意数据集。

无论如何，这个方案还能改进。与其手工挑选模型，不如实现一个模型目录、从中挑最优的（最佳拟合加某种正则化）。或者干脆对所有类型的字段都用马尔可夫模型，而不只是文本。数据之间的依赖也可以自动提取，这需要计算列与列之间的[相对熵](https://en.wikipedia.org/wiki/Kullback%E2%80%93Leibler_divergence)（相对信息量）。更简单的替代方案是计算每对列之间的相对基数（类似「固定 B 的一个取值时，A 平均有多少个不同取值」）。比如这样就能看出 `URLDomain` 完全依赖于 `URL`，反过来则不成立。

但我连这个想法也否掉了，因为要考虑的因素太多，写起来太费时间。

### 神经网络

前面说过，这个任务优先级不高——根本没人想着去解它。但运气来了：我们的同事 Ivan Puzirevsky 在高等经济学院任教，他问我有没有什么有意思的问题可以当他学生的论文题目。我把这个提出来时，他保证说这事有潜力。于是我把这个挑战交给了一个「路边捡来的」好小伙 Sharif（不过他为了接触数据还是签了 NDA）。

我把自己的想法全告诉了他，但强调解法不受任何限制，一个不错的选择是尝试我完全不懂的路子，比如用 LSTM 生成数据的文本 dump。在读到[《循环神经网络的惊人有效性》](http://karpathy.github.io/2015/05/21/rnn-effectiveness/)之后，我觉得这条路很有希望。

第一个难点是：我们要生成的是结构化数据，不只是文本。而循环神经网络能不能生成带所需结构的数据，这一点并不清楚。有两种解法。第一种是为结构生成和「填充物」生成分别建模型，神经网络只负责生成值。但这条路被搁置后就再没完成。第二种是干脆把 TSV dump 当文本生成。经验表明文本里会有一些行不符合结构，但这些行可以在加载数据时扔掉。

第二个难点是：循环神经网络生成的是数据序列，因此数据中的依赖必须按序列顺序出现。而在我们的数据里，列的顺序有可能与列之间的依赖方向相反。这个问题我们没有做任何处理。

随着夏天临近，我们有了第一个能生成数据的、可用的 Python 脚本。乍看之下数据质量还过得去：

![python_script.jpg](https://clickhouse.com/uploads/python_script_810d491dfb.jpg)

然而我们确实撞上了几个困难：

1. 模型大小约 1 GB。我们（先）试着为一个几 GB 大小的数据建模型。模型这么大本身让人担忧：能不能从模型里反推出它训练时用的真实数据？不太可能。但我对机器学习和神经网络了解不多，也没读过这位开发者的 Python 代码，那我又凭什么确定？当时已经发表了几篇关于「无损压缩神经网络」的文章，但我们没有实现。一方面这似乎不是什么严重问题，因为我们可以选择不公开模型、只公开生成的数据。另一方面，如果发生了过拟合，生成的数据里可能包含源数据的某些部分。

2. 在单 CPU 的机器上，数据生成速度大约是每秒 100 行。我们的目标是至少生成 10 亿行。算下来在论文答辩日之前根本跑不完。而增加硬件也没意义，因为目标就是做一个任何人都能用的数据生成工具。

Sharif 试着通过比较统计量来分析数据质量。其中一件事是统计源数据和生成数据中各个字符的出现频率。结果令人震惊：出现最频繁的字符是 Ð 和 Ñ。

不过不用替 Sharif 担心。他顺利通过了答辩，我们也就开开心心把这事忘掉了。

### 直接变异压缩后的数据

假设问题描述已经被压缩到只剩一点：我们要生成的数据，压缩率必须与源数据相同，解压速度也必须相同。怎么做到？直接去改压缩后的字节！这样数据变了、压缩后的大小不变，而且一切都很快。这个想法我想立刻试，尽管它解决的问题跟我们最初的问题已经不是一回事。但事情向来如此。

那么怎么编辑一个压缩后的文件？假定我们只关心 LZ4。LZ4 的压缩数据由若干 sequence 组成，每个 sequence 又是一串未压缩字节（literal）加一段 match 拷贝：

1. Literal（把接下来的 N 个字节原样拷出）。
2. 最小重复长度为 4 的 match（把文件中距离 M 处的 N 个字节重复一遍）。

源数据：

`Hello world Hello.`

压缩数据（任意示例）：

`literals 12 "Hello world " match 5 12.`

在压缩文件里，我们让 "match" 保持原样，只改 "literal" 里的字节值。结果是解压后得到一个文件：所有长度至少 4 字节的重复序列仍在相同距离上重复，但由另一组字节组成（基本上，改过的文件里没有哪一个字节来自源文件）。

但字节该怎么改？答案并不显然，因为除了列类型之外，数据还有自己的、隐式的内部结构，而我们希望保住它。例如文本数据常以 UTF-8 存储，我们希望生成的数据也是合法 UTF-8。我写了一个简单的启发式规则，需要满足几个条件：

- 空字节和 ASCII 控制字符原样保留。
- 部分标点符号原样保留。
- ASCII 映射到 ASCII；其余情况保留最高有效位（或者针对不同的 UTF-8 长度写一组显式的 `if` 分支）。在同一个字节类别内，新值均匀随机选取。
- `https://` 这样的片段原样保留，否则看起来有点傻。

这个做法唯一的隐患是：数据模型就是源数据本身，因此它不能被公开。模型只适合生成不超过源数据量的数据。相反，前面那些方案提供的模型可以生成任意大小的数据。

```
http://ljc.she/kdoqdqwpgafe/klwlpm&qw=962788775I0E7bs7OXeAyAx
http://ljc.she/kdoqdqwdffhant.am/wcpoyodjit/cbytjgeoocvdtclac
http://ljc.she/kdoqdqwpgafe/klwlpm&qw=962788775I0E7bs7OXe
http://ljc.she/kdoqdqwdffhant.am/wcpoyodjit/cbytjgeoocvdtclac
http://ljc.she/kdoqdqwdbknvj.s/hmqhpsavon.yf#aortxqdvjja
http://ljc.she/kdoqdqw-bknvj.s/hmqhpsavon.yf#aortxqdvjja
http://ljc.she/kdoqdqwpdtu-Unu-Rjanjna-bbcohu_qxht
http://ljc.she/kdoqdqw-bknvj.s/hmqhpsavon.yf#aortxqdvjja
http://ljc.she/kdoqdqwpdtu-Unu-Rjanjna-bbcohu_qxht
http://ljc.she/kdoqdqw-bknvj.s/hmqhpsavon.yf#aortxqdvjja
http://ljc.she/kdoqdqwpdtu-Unu-Rjanjna-bbcohu-702130
```

结果还不错，数据也挺有意思，但总有点不对劲。URL 保住了同样的结构，可其中一些太容易认出原来的词，比如 "avito"（俄罗斯一个流行的电商平台），于是我写了个启发式规则，把部分字节换了位置。

还有其他顾虑。比如敏感信息可能以二进制形式存在于 FixedString 列中，且可能由我决定保留的 ASCII 控制字符和标点组成。然而我并没有把数据类型考虑进去。

另一个问题是：如果某列以「长度、值」的格式存储数据（String 列就是这样），我该如何保证变异之后长度仍然正确？当我试着修这个问题时，兴趣立刻没了。

### 随机置换

遗憾的是问题并未解决。我们做了几次实验，情况反而越来越糟。剩下的选择只有无所事事地上网乱逛，因为魔法已经消失了。运气不错，我翻到一个页面，[讲解了](http://fabiensanglard.net/fizzlefade/index.php)游戏 Wolfenstein 3D 里主角死亡画面的渲染算法。

![wolfenstein.gif](https://clickhouse.com/uploads/wolfenstein_bb259bd741.gif)

这段动画做得非常好——屏幕被血一点点填满。文章解释说，这其实是一个伪随机置换。集合的随机置换，就是随机选取的一个双射（一一对应）变换。也就是说，一个映射，每个派生元素都恰好对应唯一一个原始元素（反之亦然）。换个说法，它是一种随机遍历数据集所有元素的方式。而图里展示的正是这个过程：每个像素以随机顺序被填充，且不重复。如果每一步只是随便挑一个随机像素，那要走到最后一个会花很久。

游戏里用了一个非常简单的伪随机置换算法，叫线性反馈移位寄存器（[LFSR](https://en.wikipedia.org/wiki/Linear-feedback_shift_register)）。与伪随机数生成器类似，随机置换（或者说它们的族）在被密钥参数化时可以是密码学强的。这正是我们数据变换所需要的。但细节更麻烦。例如，用预定密钥和初始化向量把 N 字节密码学强地加密成 N 字节，看起来就能用作 N 字节字符串集合上的伪随机置换。确实，这是一一变换，看起来也是随机的。但如果我们对所有数据都用同一个变换，结果可能容易被密码分析，因为同一个初始化向量和密钥值被反复使用。这类似于分组密码的[电子密码本（ECB）](https://en.wikipedia.org/wiki/Block_cipher_mode_of_operation#ECB)工作模式。

举个例：[murmurhash](https://github.com/ClickHouse/ClickHouse/blob/master/dbms/src/Common/HashTable/Hash.h#L18) 的收尾函数用了三次乘法和两次 xorshift。这个运算就是一个伪随机置换。不过我要指出，哈希函数不必是一一对应的（哪怕是从 N 位到 N 位的哈希）。

或者看 Jeff Preshing 网站上这个[数论的例子](https://preshing.com/20121224/how-to-generate-a-sequence-of-unique-random-integers/)，也很有意思。

怎么用伪随机置换解决我们的问题？可以用它变换所有数值字段，从而保住所有字段组合的基数和联合基数。换句话说，`COUNT(DISTINCT)` 的返回值与变换前相同，而且对任意 `GROUP BY` 都成立。

值得指出的是，保住所有基数，某种程度上与数据匿名化的目标相冲突。假设有人知道某站点会话的源数据里有一个用户访问过 10 个不同国家的站点，他想在变换后的数据里找出这个用户。变换后的数据同样显示该用户访问过 10 个不同国家的站点，于是搜索范围很容易被缩小。不过，即使他们查出了这个用户被变换成了什么，用处也不大；因为其他数据也都被变换了，他们没法弄清该用户访问了哪些站点，或者别的什么。但这些规则可以被链式利用。例如，假设有人知道我们数据里出现最频繁的网站是 Google，其次是 Yahoo。那么他们就能用排名反推，判断出哪些变换后的站点标识实际上对应 Yahoo 和 Google。这没什么好奇怪的，因为我们面对的是一个非正式的问题描述，我们只是在「数据匿名化（隐藏信息）」与「保留数据特性（暴露信息）」之间找平衡。想更可靠地处理数据匿名化问题，可以读这篇[文章](https://medium.com/georgian-impact-blog/a-brief-introduction-to-differential-privacy-eacf8722283b)。

除了保留原始的取值基数，我还想保留取值的数量级。意思是：如果源数据里的数都小于 10，那么变换后的数我想也是小数字。怎么做到？

例如，可以把可能的取值按大小分类，然后在每个类内单独做置换（保持大小类别不变）。最简单的做法是取最近的 2 的幂，也就是数字中最高有效位的位置（两者是一回事）。0 和 1 永远保持原样。2 和 3 有时保持原样（概率 1/2），有时互换（概率 1/2）。1024 到 2047 这个集合会被映射到 1024!（阶乘）种变体之一，以此类推。对有符号数，我们保留符号位。

至于是否真的需要一一对应的函数，也值得怀疑。我们大概只需要一个密码学强的哈希函数就行。变换不再是一一对应，但基数会接近。

不过，我们确实需要一个密码学强的随机置换：这样在定义了密钥、用密钥导出置换之后，不知道密钥的人很难从重排后的数据恢复原始数据。

问题在于：除了对神经网络和机器学习一无所知，我对密码学也相当无知。剩下的只有勇气。我继续在网上乱翻，在 [Hackers News](https://news.ycombinator.com/item?id=15122540) 上找到一条指向 Fabien Sanglard 页面讨论的链接，里面又链到 Redis 开发者 Salvatore Sanfilippo 的[一篇博文](http://antirez.com/news/113)，讲了一种获得随机置换的通用妙法，叫 [Feistel 网络](https://en.wikipedia.org/wiki/Feistel_cipher)。

Feistel 网络是迭代式的，由若干轮组成。每一轮都是一个了不起的变换，能让你从任意函数得到一个一一对应的函数。看看它怎么工作。

1. 把参数的比特分成两半：

```
 arg: xxxxyyyy
 arg_l: xxxx
 arg_r: yyyy
```

2. 右半部分取代左半部分。而在它原来的位置上，放入「左半部分初值」与「施加于右半部分初值的函数结果」的 XOR，像这样：

```
 res: yyyyzzzz
 res_l = yyyy = arg_r
 res_r = zzzz = arg_l ^ F(arg_r)
```

还有一个说法：如果 F 用密码学强的伪随机函数，并且至少做四轮 Feistel 变换，我们就能得到一个密码学强的伪随机置换。

这简直像奇迹：我们拿一个「根据数据产生随机垃圾」的函数，塞进 Feistel 网络，就得到一个「根据数据产生随机垃圾」、同时**可逆**的函数！

Feistel 网络是多种数据加密算法的核心。我们要做的事类似加密，只不过做得非常糟糕。原因有两个：

1. 我们独立且以相同方式加密每一个值，类似于电子密码本工作模式。
2. 我们保留了数量级（最近的 2 的幂）和符号的信息，这意味着有些值根本不变。

这样我们就能在保住所需性质的同时混淆数值字段。例如，用 LZ4 之后压缩率应该大致不变，因为源数据中的重复值会在变换后的数据里重复，且彼此距离相同。

> 💡 **译注**：为什么非要 Feistel？因为混淆必须是可逆的（同一份源数据用同一个 `--seed` 要能得到同一份结果，且解密只需密钥），但可逆函数很难做到「看起来随机」。Feistel 的巧处在于：单轮里只有一半被 XOR 覆盖，另一半原样搬运，所以无论 F 多烂，整轮一定是双射；轮数够多、F 够强，输出就像随机置换。作者强调「做得非常糟糕」是指 ECB 式逐值加密加保留数量级这两点——它们让置换不再密码学强，躲不过频率分析，这也是文档里专门警告「别拿它当脱敏」的原因。

### 马尔可夫模型

文本模型被用于数据压缩、联想输入、语音识别和随机字符串生成。文本模型是所有可能字符串上的一个概率分布。假设我们有一个想象中的分布，覆盖人类可能写出的所有书籍文本。要生成一个字符串，只需按这个分布取一个随机值，返回得到的字符串（一本人类可能写出的随机书）。但怎么才能知道所有可能字符串的概率分布？

第一，这需要的信息量太大。长度为 10 字节的字符串有 256^10 种，显式写一张每个字符串概率的表要占用巨量内存。第二，我们没有足够的统计量来准确估计这个分布。

所以文本模型用的是从粗略统计得到的概率分布。比如可以算出文本中每个字母出现的概率，然后按同样的概率逐个选取下一个字母来生成字符串。这种原始模型能用，但生成的字符串仍然非常不自然。

要稍微改进模型，可以利用「在某 N 个特定字母之后，该字母出现的条件概率」。N 是预设常数。假设 N = 5，我们计算字母 "e" 出现在 "compr" 之后的概率。这种文本模型叫 Order-N 马尔可夫模型。

```
P(cata | cat) = 0.8
P(catb | cat) = 0.05
P(catc | cat) = 0.1
...
```

看看马尔可夫模型在 [Hay Kranen 的网站](https://projects.haykranen.nl/markov/demo/)上是怎么工作的。与 LSTM 神经网络不同，这类模型的记忆只够处理长度固定为 N 的一小段上下文，所以生成的是滑稽的、无意义的文本。马尔可夫模型也被用在原始的垃圾邮件生成方法里，生成的文本很容易通过统计量（不符合模型）与真实文本区分开。它有一个优点：马尔可夫模型比神经网络快得多，而这正是我们需要的。

标题的示例（因为所用数据，我们的例子是土耳其语）：

> Hyunday Butter'dan anket shluha — Politika head manşetleri | STALKER BOXER Çiftede book — Yanudistkarışmanlı Mı Kanal | League el Digitalika Haberler Haberleri — Haberlerisi — Hotels with Centry'ler Neden babah.com

我们可以从源数据算出统计量、建立马尔可夫模型，再用它生成新数据。注意模型需要做平滑，以免泄漏源数据中罕见组合的信息，但这不成问题。我们用的是一组从 0 阶到 N 阶的模型组合：如果统计量不足以支撑 N 阶，就退回到 N−1 阶模型。

但我们仍然想保住数据的基数。也就是说，如果源数据里有 123456 个 unique 的 URL 值，结果也应该有大致相同数量的 unique 值。可以用一个确定性初始化的随机数生成器来实现。最简单的做法是用哈希函数，作用于原始值。也就是说，我们得到一个由原始值显式决定的伪随机结果。

另一个要求是：源数据里可能有很多 URL 前缀相同但并不相同。例如：`https://www.clickhouse.com/images/cats/?id=xxxxxx`。我们希望结果里也有 URL，前缀都相同，但换成另一个前缀。例如：http://ftp.google.kz/cgi-bin/index.phtml?item=xxxxxx。作为马尔可夫模型生成下一个字符时用的随机数生成器，我们取指定位置上一个 8 字节滑动窗口的哈希（而不是整个字符串的哈希）。

```
https://www.clickhouse.com/images/cats/?id=12345
                      ^^^^^^^^

distribution: [aaaa][b][cc][dddd][e][ff][ggggg][h]...
hash("images/c") % total_count:             ^
```

结果正好是我们需要的。下面是页面标题的例子：

```
PhotoFunia - Haber7 - Hava mükemment.net Oynamak içinde şaşıracak haber, Oyunu Oynanılmaz • apród.hu kínálatában - RT Arabic
PhotoFunia - Kinobar.Net - apród: Ingyenes | Posti
PhotoFunia - Peg Perfeo - Castika, Sıradışı Deniz Lokoning Your Code, sire Eminema.tv/
PhotoFunia - TUT.BY - Your Ayakkanın ve Son Dakika Spor,
PhotoFunia - big film izle, Del Meireles offilim, Samsung DealeXtreme Değerler NEWSru.com.tv, Smotri.com Mobile yapmak Okey
PhotoFunia 5 | Galaxy, gt, după ce anal bilgi yarak Ceza RE050A V-Stranç
PhotoFunia :: Miami olacaksınız yerel Haberler Oyun Young video
PhotoFunia Monstelli'nin En İyi kisa.com.tr –Star Thunder Ekranı
PhotoFunia Seks - Politika,Ekonomi,Spor GTA SANAYİ VE
PhotoFunia Taker-Rating Star TV Resmi Söylenen Yatağa każdy dzież wierzchnie
PhotoFunia TourIndex.Marketime oyunu Oyna Geldolları Mynet Spor,Magazin,Haberler yerel Haberleri ve Solvia, korkusuz Ev SahneTv
PhotoFunia todo in the Gratis Perky Parti'nin yapıyı bu fotogram
PhotoFunian Dünyasın takımız halles en kulları - TEZ
```

## 结果

试完四种方法后，我对这个问题已经厌倦到极点，是时候挑一个方案、做成能用的工具、然后公布答案了。我选了「随机置换 + 以密钥参数化的马尔可夫模型」这条路。它实现为 **clickhouse-obfuscator** 程序，用起来非常简单。输入是任意受支持格式的表 dump（比如 CSV 或 JSONEachRow），命令行参数指定表结构（列名与类型）和密钥（任意字符串，用完立刻忘掉也没关系）。输出是同样行数的混淆数据。

{{< figure src="/images/posts/clickhouse/blog-0483-five-methods-of-database-obfuscation/01-flow.svg" caption="clickhouse-obfuscator 的处理链路：dump 逐行进工具，按 `--structure` 声明的列类型分派——数值列走以 `--seed` 参数化的 Feistel 置换，文本列走 Order-N 马尔可夫模型加 8 字节滑动窗口哈希——输出行数不变，压缩率、基数与前后缀结构因此得以保留。" >}}

这个程序随 `clickhouse-client` 一起安装，没有依赖，几乎能在任何 Linux 发行版上运行。你可以把它用在任何数据库的 dump 上，不只是 ClickHouse。例如，你可以用 MySQL 或 PostgreSQL 数据库生成测试数据，或者造出与你生产库相似的开发库。

```bash
clickhouse-obfuscator \
    --seed "$(head -c16 /dev/urandom | base64)" \
    --input-format TSV --output-format TSV \
    --structure 'CounterID UInt32, URLDomain String, \
        URL String, SearchPhrase String, Title String' \
    < table.tsv > result.tsv
```

```bash
clickhouse-obfuscator --help
```

当然，事情并没有那么干净利落，因为这个程序变换后的数据几乎是完全可逆的。问题在于：不知道密钥的情况下能否完成反向变换。如果变换用的是密码学算法，这个操作会像暴力搜索一样困难。尽管变换用到了一些密码学原语，但用法并不正确，数据也容易受到某些分析方法的影响。为了避免踩坑，这些问题在程序的文档里有说明（用 `--help` 查看）。

最后，我们变换出了[功能和性能测试](https://clickhouse.com/docs/en/getting-started/example-datasets/metrica/)所需的数据集，并获得了数据安全团队的发布批准。

我们的开发者和社区成员在优化 ClickHouse 内部算法时，会用这份数据做真实的性能测试。第三方用户也可以把他们的混淆数据提供给我们，让我们为他们把 ClickHouse 做得更快。我们还在这份数据之上发布了独立的、面向硬件与云厂商的公开基准：[https://benchmark.clickhouse.com/](https://benchmark.clickhouse.com/)

## 总结

- **合成数据的难点是「像」而不是「随机」**：均匀分布的伪随机数会同时毁掉压缩率、基数分布和聚合函数的执行路径，测出来的性能与生产无关。作者给的三个例子（压缩、`uniq` 的内存占用、哈希函数质量）都是在说明同一件事。
- **五条路里只有两条走通**：显式概率模型人工成本过高（十列就写不下去，而 hits 表有 100 多列）、LSTM 生成既有 1 GB 模型的可逆性疑虑、又只有每秒约 100 行、直接变异 LZ4 字节则会破坏「长度、值」结构且模型不能公开。
- **随机置换负责数值列**：Feistel 网络让任意 F 函数变成双射，四轮以上即近似强置换；因为置换是双射，`COUNT(DISTINCT)` 和任意 `GROUP BY` 的结果在混淆前后完全一致。代价是它保留了数量级与符号，等于放弃了一部分匿名性。
- **马尔可夫模型负责文本列**：用哈希做确定性种子保证同一输入总得到同一输出（基数不丢），用 8 字节滑动窗口而不是整串哈希，保证「同前缀的 URL 仍然同前缀」。
- **它是混淆不是脱敏**：逐值独立加密（类似 ECB）加保留数量级，让变换躲不过频率分析与链式推断；官方文档里专门警告过这一点。真要处理合规敏感数据，得看差分隐私那一套。
- **产出的实际用途**：`clickhouse-obfuscator` 随 `clickhouse-client` 分发、零依赖，可以把任何数据库的 dump（MySQL、PostgreSQL 都行）变成结构与生产库相似的开发/测试库。
