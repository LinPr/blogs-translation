# 优秀的技术博客：一份假期阅读清单

> 原文标题：Good technology blogs: a reading list for the holidays
> 原文链接：https://clickhouse.com/blog/tech-blogs
> 发布日期：2025-12-28

---

## 核心要点

- Alexey Milovidov 列出约 40 个他长期跟踪的技术博客，覆盖性能优化、数据结构与算法、数据库、编译器、操作系统、硬件与网络、图形学与 AI。
- 清单里多数作者的作品直接进入了 ClickHouse：simdjson（PR #5124）、Roaring bitmap（PR #4207）、Miniselect、LZ4（2012 年集成）、zstd（2015 年替换 quicklz）、re2、Jepsen、USearch 与 StringZilla。
- 一篇博客的价值常常体现为「一个基础构件」：解析 IP 地址、校验 UTF-8、数字转字符串、压缩整数序列——这些在每个程序里都跑，优化收益被放大到整个技术栈。
- 关于 re2 的判断经受了 15 年检验：把任意正则交给终端用户曾被预言会带来 DoS，实践结果是零事故；作者认为 re2 至今仍是不可替代的那一档。
- 清单同时也是讣告：Yann Collet 的个人博客已停更，Yury Lifshits、Eugene Kirpichev 的博客甚至已经消失，作者希望这些作者回来继续写技术文章。

## 导读

这是一份个人阅读清单，作者是 ClickHouse 的创始人 Alexey Milovidov，不是评测、不是排名。它的价值有两层：一是把「值得长期跟踪的低层工程写作」这个稀缺品类集中列了出来，二是几乎每一条都附了「这篇博客的成果如何被用进 ClickHouse」的具体线索，于是清单本身成了 ClickHouse 技术选择的一份侧面注脚。读完之后你可以按兴趣挑几个订阅，也能顺带理解一个数据库在压缩、字符串处理、正则、排序这些基础件上是怎么做取舍的。

---

我享受阅读关于性能优化、数据结构与算法、数据库开发、编译器、操作系统、编程语言、计算机科学与数学、硬件与网络、Web 开发、计算机图形学以及 AI 的博客。我把其中一些最喜欢的分享给你，帮你熬过假期。

## [Daniel Lemire](https://lemire.me/blog/)

Daniel 是许多高性能库与算法的作者。他的文章覆盖底层性能优化的细节，并且经常在那些每个程序都会用到的基础构件与计算内核里找到改进机会，比如解析 IP 地址、校验 UTF-8、压缩整数序列、把数字转换成字符串等等。他的库与算法也被 ClickHouse 采纳，例如 [simdjson](https://github.com/ClickHouse/ClickHouse/pull/5124) 和 [Roaring bitmap](https://github.com/ClickHouse/ClickHouse/pull/4207)。我们也向这些库回馈了大量 bug 修复。

## [Ash Vardanyan](https://ashvardanian.com/archives/)

Ash 是性能优化与硬件领域最活跃的布道者之一。他是 USearch（一个基于 HNSW 的向量搜索库）和 StringZilla（一组用于字符串处理的计算内核）的作者，两者都在 ClickHouse 中使用。

## [Wojciech Muła](http://0x80.pl/notesen.html)

高度优化的计算内核，带 SIMD 指令的和不带 SIMD 指令的都有。出于某种原因，这个博客没有用 HTTPS，但这并不减损它的价值。

## [Daniel Kutenin](https://danlark.org/)

Daniel 是性能优化、算法与编译器方面的专家。他同时也是 [ClickHouse 贡献者](https://github.com/ClickHouse/ClickHouse/pulls?q=is%3Apr+author%3Adanlark1+is%3Aclosed)，在项目中实现了许多字符串算法，比如把 Volnitsky 子串搜索改造为支持大小写不敏感、以及一次搜索多个字符串（在字符串数量较少时比 Aho-Corasick 更好），集成了 Hyperscan（现在的 Vectorscan）来做多模式与模糊搜索，还增加了字符串距离函数。最重要的是，他是 [Miniselect](https://github.com/danlark1/miniselect) 的作者，那是一个做部分排序的库，同样集成进了 ClickHouse。

## [Fangrui Song (MaskRay)](https://maskray.me/)

这是一个关于编译器、链接器和可执行文件格式的博客。这个博客里的信息量会让你为自己担心。

## [Yann Collet](https://fastcompression.blogspot.com/)

Yann 是 lz4 和 zstd 的作者，这两个是数据库最重要的库之一。我在 2012 年把 [LZ4 集成](https://github.com/ClickHouse/ClickHouse/commit/58110f5cde5f3ececf2b439ab8cc36748559012d)进了 ClickHouse，那感觉太棒了！我记得当时多么惊讶、多么期待他的 zhuff 算法开源，结果他做得更多——2015 年发布了 zstd，我立刻把它[集成进 ClickHouse](https://github.com/ClickHouse/ClickHouse/commit/7d11fc0931267ca4468c3379f358d7345a692664)，替换掉了 quicklz。我们甚至在 zstd 最早的 0.x 版本里找到过几个 bug :) 我花了很多时间去理解 LZ4 的运作机制，最后[对它做了一点点优化](https://clickhouse.com/blog/lz4-compression-in-clickhouse)。

Yann 现在在 Facebook 工作，他的个人博客已经停止更新。想看更多压缩方面的资料，可以去[数据压缩论坛](https://encode.su/)，以及读 Matt Mahoney 的 [Data Compression Explained](https://mattmahoney.net/dc/dce.html)。

> 💡 **译注**：这份清单反复出现同一个模式——某个库先在一篇博客里被讲清楚，然后被集成进 ClickHouse，再被回馈 bug 修复。之所以值得注意，是因为压缩算法这类基础件的选型成本极高：一旦数据在磁盘上按某种格式落盘，换算法就等于换存储格式。所以「2012 年选 LZ4、2015 年换成 zstd」这两次决策之间隔了三年，中间靠的是对 LZ4 机制的彻底理解——这也是作者强调他「花了大量时间研究 LZ4 内部」的原因：不理解到能改它的程度，就没有资格判断下一代算法值不值得迁移。

## [Dan Luu](https://danluu.com/)

Dan 有很多关于 [CPU](https://danluu.com/hardware-unforgiving/) 与[性能剖析](https://danluu.com/perf-tracing/)的优秀文章。

## [Brendan Gregg](https://www.brendangregg.com/blog/index.html)

如果你对性能剖析、系统内省、埋点与 tracing 感兴趣，读这个博客。

## [Russ Cox](https://research.swtch.com/)

Russ 是 re2 库的作者，他写算法以及其他主题。re2 对我们来说是一场革命——我还记得同事们如何试图说服我，说让终端用户提交带任意正则的查询最终会导致 DoS，但我知道不会有事，因为[我用了 re2](https://github.com/ClickHouse/ClickHouse/commit/ea816297c2ae16b50a20ebd684471a535b59e6b0)！实践证明了这一点——15 年里，没有任何一次事故让人对 re2 失去信任。有更快的库，比如 [vectorscan/hyperscan](https://github.com/ClickHouse/ClickHouse/pull/4816)，也有更通用的库，但 re2 至今未被击败。这篇关于[未初始化内存](https://research.swtch.com/sparse)的文章尤其有意思。

## [Bruce Dawson](https://randomascii.wordpress.com/)

Bruce 有很多关于[浮点数](https://randomascii.wordpress.com/category/floating-point/)的文章。

## [Probably Dance](https://probablydance.com/)

Malte Skarupke 的这个博客非常精彩。往下翻可以找到技术类文章。他[并没有写出最快的哈希表](https://probablydance.com/2017/02/26/i-wrote-the-fastest-hashtable/)。

## [Alisa Sireneva](https://purplesyringa.moe/blog/)

关于底层优化、算法与编译器的精彩博客。别担心，如果你想跳过那些关于 Rust 的文章，完全可以。

## [Kamila Szewczyk](https://iczelia.net/posts/)

关于数据压缩的好文章，比如[这篇](https://iczelia.net/posts/lz-ent-detection/)。

## [Salvatore Sanfilippo](https://antirez.com/)

来自 Redis 作者的博客。他写得不频繁，而且不只写 AI。我非常喜欢他的 smaz 压缩库和 linenoise（readline 的一个替代品）。他以第一人称视角写实验与观察，并且能够不受外界影响地重新思考一些想法与做法。值得一提的是，Redis 缺少多线程，没有磁盘上的数据结构，也没有实现分布式共识。此外，它的开发速度非常慢，作者对软件开发采取了非常保守的态度。这就是为什么有很多 Redis 克隆，但没有一个能企及它的影响力。

## [Mitchell Hashimoto](https://mitchellh.com/writing)

这个博客不是关于数据库的。读 Hashicorp 创始人的第一人称视角，以及用 Zig 开发终端模拟器的过程，非常享受。

## [Fabien Sanglard](https://fabiensanglard.net/)

这个博客也不是关于数据库的，但里面有很多好东西，比如那篇关于[伪随机排列](https://fabiensanglard.net/fizzlefade/index.php)的文章。

## [Ben E. C. Boyter](https://boyter.org/)

Ben 是 scc 的作者——一个统计代码行数的工具。我特别喜欢他那篇[分析 GitHub](https://boyter.org/posts/an-informal-survey-of-10-million-github-bitbucket-gitlab-projects/)的文章。

## [Nikita Lapkov](https://laplab.me/posts/)

Nikita 有很多关于数据库的好文章。他也是 ClickHouse 贡献者，在项目中[实现](https://github.com/ClickHouse/ClickHouse/pull/4247)了第一版 [always-on profiler](https://presentations.clickhouse.com/2019-yatalks-moscow/)。

## [Simon Willison](https://simonwillison.net/)

Simon 写 AI。即使你已经对这个话题感到反胃，也别急着跑，因为 Simon 写的是对新模型与新工具的第一手、动手实践的经验。文章简洁不装腔，读起来很舒服。

## [Andrej Karpathy](https://karpathy.github.io/)

这是一个关于 AI 的优秀博客，像[这篇](https://karpathy.github.io/2015/05/21/rnn-effectiveness/)文章你大概十年前就该读了。现在他活跃在 [YouTube](https://www.youtube.com/@AndrejKarpathy/videos) 上。

## [Jay Mody](https://jaykmody.com/)

这个 AI 博客真是太棒了！不过只有五篇文章。

## [Kyle Kingsbury](https://jepsen.io/blog)

他测试分布式数据库的一致性，几乎没有哪个数据库能通过他的测试。Kyle 是 Jepsen 框架的作者，该框架也被[用在了 ClickHouse 中](https://github.com/ClickHouse/ClickHouse/tree/master/tests/jepsen.clickhouse)，以及任何一个有自尊的分布式 DBMS 中。

## [Database Architects](https://databasearchitects.blogspot.com/)

来自 TUM 与 CWI 学术数据库开发者的博客。它覆盖的主题常常与 ClickHouse 的开发非常相似。

## [DBMS Musings by Daniel Abadi](https://dbmsmusings.blogspot.com/)

一个类似的数据库博客，主要讲列式。自 2019 年起未更新。

## [Marc Brooker](https://brooker.co.za/blog/)

一个关于数据库与分布式系统的博客。

## [Mark Callaghan](https://smalldatum.blogspot.com/)

最近的文章全是他如何编译某个版本的 MySQL 或 PostgreSQL 然后比较性能。非常无聊。我喜欢这个博客。

## [Raymond Chen](https://devblogs.microsoft.com/oldnewthing/)

很多来自 Windows 开发历史的有趣掌故。

## [Bartosz Ciechanowski](https://ciechanow.ski/archives/)

这个博客不是关于数据库也不是关于 AI 的，文章出现得非常少。这是我看过的最好的博客。

> 💡 **译注**：这份清单里两次出现「这个博客不是关于数据库的」这样的自我提醒，看起来是随手一句，其实点出了作者选博客的标准：他跟踪的是「把复杂机制讲清楚」这项能力本身，而不是某个垂直领域的消息。Bartosz Ciechanowski 之所以被评为「最好的博客」，正是因为他的交互式长文用可操作的插图重建了读者对物理机制的心智模型——这种表达能力与数据库内核开发所需的直觉是同一件事，只是换了题材。

## [Justine Tunney](https://justine.lol/)

她是 Cosmopolitan Libc 的作者，如果你对二进制格式、链接器与加载器、机器指令、操作系统和硬件感兴趣，这个博客很值得读。注意 ClickHouse 并没有使用 Cosmopolitan Libc，因为它对大型 C++ 应用来说仍然很难落地。我们有一个基于 Musl-libc 的构建，我也希望 LLVM libc 最终能适合 ClickHouse。

## [Alex Kladov](https://matklad.github.io/)

大量文章讨论底层代码与性能。有时关于 Rust 和 Zig，但你何必在意？

## [LLVM blog](https://blog.llvm.org/)

如果你对编译器感兴趣。

## [LWN](https://lwn.net/)

如果你对操作系统感兴趣。

## [v8](https://v8.dev/blog)

如果你对 Web 浏览器感兴趣。

## [Julia Evans](https://jvns.ca/)

一批关于「值得知道的事」的简短笔记。

## [Rachel](https://rachelbythebay.com/w/)

很多关于技术的小观察。

## [Charles Bloom](https://cbloomrants.blogspot.com/)

很多关于数据压缩的好文章。从这个博客里，我学到了[「cache table」](https://cbloomrants.blogspot.com/2010/11/11-19-10-hashes-and-cache-tables.html)这个术语，而 cache table 在 ClickHouse 中被广泛使用——用于缓存字典、用于数据压缩、也用于各种小缓存。

## [Peter Kankowski](https://www.strchr.com/)

底层性能优化技巧。出于某种原因它不再更新了，但有些老文章是金子。

## [Jeff Preshing](https://preshing.com/)

也不更新了，但有很多好文章，比如这篇讲[伪随机排列](https://preshing.com/20121224/how-to-generate-a-sequence-of-unique-random-integers/)的。

## [Marek](https://idea.popcount.org/)

距离上次更新已经很久了，但有很多好文章，比如关于 [bitslicing](https://idea.popcount.org/2013-01-30-bitsliced-siphash/) 的。

## 一些想法

在过一遍我最喜欢的博客时，我注意到其中一些已经遗憾地停止更新了。有些博客甚至消失了，比如 Yury Lifshits 关于字符串与最近邻算法的博客，或者 Eugene Kirpichev 关于函数式数据结构的博客——比如[增量正则表达式](http://jkff.info/articles/ire/)。有时有传言说作者还活着，还在 ~~darknet~~Facebook 上的某个地方继续写东西，但写的是心理治疗、哲学或者育儿。我真正想要的是他们继续写关于技术的精彩文章！

## 总结

- **这是一份「基础构件」清单，不是热点清单**。被推荐的博客大多在讨论解析、压缩、字符串匹配、排序、哈希这些每个程序都在跑的东西，收益随调用次数放大。
- **清单可以当作 ClickHouse 技术来源的索引来读**。simdjson、Roaring bitmap、Miniselect、LZ4、zstd、re2、Jepsen、USearch、StringZilla 都能在文中找到进入 ClickHouse 的具体 PR 或 commit。
- **选型的保守性是被反复强调的**。re2 用了 15 年未替换，LZ4 到 zstd 隔了三年——基础件的替换成本远高于引入成本，理解到能修改的程度才够格判断。
- **清单里已停更的博客占相当比例**。Yann Collet、Peter Kankowski、Jeff Preshing、Marek、DBMS Musings 都已停更，Yury Lifshits 与 Eugene Kirpichev 的博客则完全消失，文章以第一人称表达了惋惜。
- **不要期待这些博客给结论**。作者自己的口味偏好明确：讲机制、讲第一手实验、能自我推翻的写作，而非行业新闻或方法论口号。
