# ClickHouse 的 Rust 之年

> 原文标题：A Year of Rust in ClickHouse
> 原文链接：https://clickhouse.com/blog/rust
> 发布日期：2026-07-30
> 原文作者：Alexey Milovidov

---

## 核心要点

- 目标不是用 Rust 重写 ClickHouse，而是让**新组件可以用 Rust 写**，并且和 C++ 一起被构建、链接、测试，全程不增加额外的复杂度。
- 第一个落地组件是 **BLAKE3** 哈希（[#33435](https://github.com/ClickHouse/ClickHouse/pull/33435)），通过 CMake 的 [corrosion](https://github.com/corrosion-rs/corrosion) 集成；后来发现 LLVM 已自带该实现，又换回了 C++。
- 陆续接入了 **skim**（终端历史补全）、**PRQL**（可切换方言，`SET dialect = 'prql'`）、**delta-kernel-rs**（Delta Lake），其中 delta-kernel-rs 是最复杂、也最有真实价值的一次集成。
- Rust 最大的问题不是安全，而是 **panic 语义**与 C++ 异常模型的不匹配：一个格式错误的 PRQL 查询就能让整个服务进程崩溃，而多租户服务端不允许这样。
- 工程代价集中在构建侧：供应链要可复现（vendoring 依赖）、MSan 需要 nightly 工具链并锁版本、交叉编译、静态链接 OpenSSL，以及 Rust 符号名可达 85 KB 甚至接近 1 MB。
- 结论是「Rust 进展很好」，但前提是把集成做深——出问题时必须能钻进 Rust 代码里改。

## 导读

这是 ClickHouse 创始人 Alexey Milovidov 对「把 Rust 引入 ClickHouse」这件事的一次完整复盘。它回答的不是「Rust 好不好」这种抽象问题，而是一个 C++ 数据库要引入 Rust 组件，究竟要付出哪些具体代价。文章按时间线讲了四个库的接入：BLAKE3、skim、PRQL、delta-kernel-rs，每一个都顺带暴露一类新问题。后半部分是问题清单——供应链、wrapper、panic、sanitizer、交叉编译、链接、符号体积、可组合性、构建缓存、依赖管理，每一条都对应真实的 PR 和 issue。读完能拿到的是：一个成熟 C++ 项目引入 Rust 时，真正的成本在哪里。

---

Rust 是写终端应用、fantasy console 和 web3 的绝佳语言。你在网上随便做个实验，只要在哪儿提一句「C++」，一分钟内就会有人跳出来给你科普 Rust 的存在。遗憾的是，ClickHouse 是用 C++ 写的，不是 Rust。要是我们能招来一支庞大的、有热情的 Rust 专业大军就好了……于是我决定，必须把 Rust 加进 ClickHouse。

目标不是用 Rust 重写 ClickHouse——那是浪费时间。我们用 C++ 写 ClickHouse，并把其中一些部分[从 C++ 重写成更好的 C++](https://github.com/ClickHouse/ClickHouse/pull/56556)。重写从来不是目的本身，虽然我也知道有些工程师会把代码[从 Rust 重写成 Rust](https://db.cs.cmu.edu/events/building-blocks-glaredb-sean-smith/)，只要他们喜欢把什么都用 Rust 重写一遍。我们应当允许用 Rust 来写新的系统组件。它必须集成进构建系统，这样 Rust 代码就能和 C++ 互操作，一起被构建、被测试，而不会带来额外麻烦。

## 第一步

第一步是找一个小组件来启动 Rust 集成。这个组件不能处在关键路径上，必须是我们随时能摘掉的，这样万一工程师们被 Rust 毒害得反胃，我们回滚掉、忘掉就好。同时它还得足够大，能真正测到构建系统的集成。为了不冒险损害我们宝贵的资深 C++ 开发者的心理健康，我把这个任务外包给了一位本科生。说实话，在本科生里找 Rust 专家，比在公司内部找容易得多。Rust 在 crypto 和 web3 领域很显眼，所以第一个用来试验的组件就是：把 **BLAKE3** 哈希函数集成进 ClickHouse。当时 BLAKE3 只有 Rust 实现，所以这个选择至少还算说得过去。

## BLAKE3

几个月后，多亏 **Denis Bolonin**，我们有了 [ClickHouse 里的第一段 Rust 代码](https://github.com/ClickHouse/ClickHouse/pull/33435)。Rust 通过 [「corrosion」](https://github.com/corrosion-rs/corrosion) 集成被加进 CMake 构建脚本；项目树里[新增了一个专门放 Rust 代码的目录](https://github.com/ClickHouse/ClickHouse/tree/master/rust)；我们还做出了为 Rust 库添加 C++ 包装的示例。这次贡献的更多细节可以看[这篇博客](https://clickhouse.com/blog/more-than-2x-faster-hashing-in-clickhouse-using-rust)。

![BLAKE3 vs other hash functions](https://clickhouse.com/uploads/Diagram_ad34f5cbd2_ae41aa9a30.png)

## skim

我们把它跑通了，于是闸门打开，把才华横溢的 Rust 开发者们放进了 ClickHouse 代码库！他们现在可以写点别的东西，而不是继续给老的终端应用做新版本了。我当时热切地翻着 pull request 列表，等着 Rust 爱好者们的第一个外部贡献……他们真的来了！[第一个来自外部的 Rust PR](https://github.com/ClickHouse/ClickHouse/pull/44239) 是改进我们的终端应用 clickhouse-client，给它加上交互式历史导航。注意：在此之前[已经通过调用子进程实现过了](https://github.com/ClickHouse/ClickHouse/pull/41730)，但因为有了 Rust 集成，现在这段代码是被构建并链接进 ClickHouse 二进制的。只不过那个 Rust 库[有个 bug，崩了](https://github.com/skim-rs/tuikit/pull/51)。

![output.gif](https://clickhouse.com/uploads/output_33afc7028f.gif)

在加入第二个 Rust 库 skim 之后，我们发现 BLAKE3 函数其实早就存在于我们同样在用的 LLVM C++ 代码库里。升级 LLVM 之后，直接用它里面的 BLAKE3 比用 Rust 库简单得多。而要证明 Rust 集成是工作的、且在 CI 里被支持，只需要留一个 Rust 库就够了。于是我们[把 BLAKE3 从 Rust 换回了 C++](https://github.com/ClickHouse/ClickHouse/pull/57994)，性能上没有任何可察觉的差异。

## PRQL

我们加进 ClickHouse 的第三个 Rust 库是 PRQL。它是一门查询语言，可以看作 SQL 的替代品，允许以管道式、可组合的形式表达查询。缺点是它的语法比 SQL 重得多，有点像 Clojure。它在网上很火——某人展示一下 PRQL，其他人心里想「多妙的想法啊，而且，还是 Rust」，然后去 GitHub 给这个项目点个星。顺便说一句，[大多数 Rust 项目在 GitHub 上的星就是这么来的](https://play.clickhouse.com/play?user=play#U0VMRUNUIGZ1bGxfbmFtZSwgc3RhcmdhemVyc19jb3VudCwgZGVzY3JpcHRpb24gRlJPTSBnaXRodWJfcmVwb3NfaGlzdG9yeSBXSEVSRSBsYW5ndWFnZSA9ICdSdXN0JyBPUkRFUiBCWSBzdGFyZ2F6ZXJzX2NvdW50IERFU0MgTElNSVQgMSBCWSBmdWxsX25hbWUgTElNSVQgMTAwMA==)。看起来没多少人真想用这门语言，但我们要的就是搭上这波热度。又一位学生把 [PRQL 在 ClickHouse 中的集成](https://github.com/ClickHouse/ClickHouse/pull/50050)选作毕业设计。

ClickHouse 方言下的一条 SQL 查询示例：

![SQL example](https://clickhouse.com/uploads/Screenshot_20250401_002936_8a37cc0fea.png)

同一条查询在 PRQL 中的写法：

![PRQL example](https://clickhouse.com/uploads/Screenshot_20250401_003002_c1b621ac20.png)

几个月后，多亏 **Alexander Nam**，我们[把 PRQL 支持合并](https://github.com/ClickHouse/ClickHouse/pull/50686)进了 ClickHouse 代码库。ClickHouse 支持可切换的方言。任何时候你都可以写 `SET dialect = 'prql'` 或 `'kusto'`，也可以设回 `'sql'` 在不同语言之间切换。你可以在用户 profile 里指定方言，也可以像其他任何设置一样在 HTTP API 的参数里指定，然后用选定的方言提交查询。不过替代方言也有一些缺点，比如除 SQL 之外的所有方言都缺少交互式语法高亮，与内置函数和扩展的集成也更差。

不管对它有用性的质疑如何，PRQL 让我们对 Rust 更有信心了。代码库里有了两个 Rust 库之后，我们开始意识到要摆脱 Rust 已经很难了，而且我们能够容忍它。

## Delta Kernel

这是我们添加的第一个不只是为了「用上 Rust」、而是出于实际需要的库。Delta Lake 是 Databricks 提出的开放数据湖格式。它模仿 ClickHouse 中 [MergeTree](https://clickhouse.com/docs/parts) 表的运作方式，但基于对象存储里的 Parquet 文件。数据湖和「Lakehouse」（一个新词，听起来和 ClickHouse 出奇地像，但并不是一回事）——正越来越多地成为大型组织管理数据的方式，因为数据格式独立于存储引擎本身就是一种优势。于是一个引擎（比如 Spark）可以按 Iceberg 或 Delta Lake 格式写入数据湖，另一个引擎（比如 ClickHouse）可以在数据湖之上跑查询，整个架构就被称为「data lakehouse」。

问题在于，Iceberg 和 Delta Lake 都没有好的 C++ 实现。你要么用 Java（对我们来说太丢人了），要么用 C++ 从头写。乍一看，用 C++ 写 Iceberg 和 Delta Lake 的实现并不太难，因为每种格式都由这些部分组成：一堆对象存储上的 Parquet 文件；一堆元数据文件，以及 JSON、Avro 这类格式的快照描述；还有一个 catalog，即用来查找表的 API。我们本来就已经有每种数据湖格式的 C++ 实现：Iceberg v1、v2、Delta Lake 和 Apache Hudi。但这些实现都很毛糙，大量边角情况不支持，而且写起来并不愉快（没有哪个 C++ 工程师会因为「读这个 JSON 文件并严格照着规范实现」这种任务而兴奋）。

这正是 Rust 日益流行最能发挥作用的地方。最近 Databricks 用 Rust 创建了 [Delta Lake 的官方库](https://github.com/delta-io/delta-kernel-rs)，我们用了它，替换掉原来的 C++ 代码。可以看 Databricks 软件工程师 Oussama Saoudi 在我们 release call 上的[分享](https://www.youtube.com/live/1XnA9_s5YOM?si=YIgOs84TiP9RmfvC&t=2115)。我们还顺带为所有人提升了这个库的质量：我们找到一个 bug 并[修掉了](https://github.com/delta-io/delta-kernel-rs/pull/656)，还[加了一个特性](https://github.com/delta-io/delta-kernel-rs/pull/659)。这是[把 Rust 集成进 ClickHouse 最复杂、也最真实的一次](https://github.com/ClickHouse/ClickHouse/pull/74884)。那就来看看我们不得不解决哪些问题……

{{< figure src="/images/posts/clickhouse/blog-0816-rust/01-flow.svg" caption="四个组件依次落地：每个都比前一个更深入构建系统，暴露出的问题类型也逐级上升——从「能不能编译链接」到「能不能在多租户服务里安全运行」。">}}

## 问题

## 供应链

最初集成 Rust 时，是在构建过程中运行 cargo，[从互联网下载库](https://github.com/ClickHouse/ClickHouse/issues/61741)。但我们的构建必须是封闭（hermetic）且[可复现](https://reproducible-builds.org/)的。它必须在没有网络访问的情况下也能工作，不应依赖第三方服务，否则就成了供应链问题。而且一切都应当从源码构建——仓库里不允许有二进制 blob。

这个问题的解决分了几步：先[提供一种禁用 Rust 的方式](https://github.com/ClickHouse/ClickHouse/pull/61938)，然后[把依赖塞进 docker 镜像](https://github.com/ClickHouse/ClickHouse/pull/52395)，最后[把全部依赖 vendoring 进来](https://github.com/ClickHouse/ClickHouse/pull/62297)，不过那[还不是最终方案](https://github.com/ClickHouse/ClickHouse/pull/77695)。

## 复杂的 wrapper

Rust 是一门内存安全的语言，但让贡献者们意外的是，第一次添加 Rust 代码往往就导致[段错误](https://github.com/ClickHouse/ClickHouse/pull/57876)。这是因为 Rust 与 C++ 的互操作需要写 wrapper，而写 wrapper 时必须格外小心，别把「谁拥有这块内存」「按什么顺序释放」这类事情搞乱。光是个 Rust 工程师还不够，得能把这些做对。所幸我们在 CI 系统里用 fuzzing，这类错误在合并之前就被发现了。

## Panic

![Okay, Panic](https://clickhouse.com/uploads/OK_panic_c1e0d20a65.gif)

*（出自《Airplane!》，Paramount Pictures，1980）*

Rust 最显眼的缺点之一是没有异常（不过也[可以想办法绕](https://github.com/iex-rs/lithium)）。它改用错误值，而且实现得相当不错（比 Go 或 C 好得多）。但它要求你在代码里为每一种可能的异常情况付出开销。你不只要为「用户传的 JSON 解析失败」或「socket 断开」付出，还要为操作系统层面的底层错误付出。在 C++ 里，异常会沿着调用栈向上传播，可以由服务端的查询处理线程报告出来。在 Rust 里，人们往往在不想承担错误处理开销时就用 `panic`，而 `panic` 会终止程序。这对批量应用来说没问题——它们本来也无法有意义地处理这些错误——但对有很多查询处理线程的多租户服务端来说就不行了。

我们 CI 里的 fuzzer 自动[发现了一个问题](https://github.com/ClickHouse/ClickHouse/issues/60511)：某些格式错误的 [PRQL 查询会导致 panic](https://github.com/PRQL/prql/issues/4280)，进而让服务崩溃。PRQL 的作者很快[修掉了这个错误](https://github.com/PRQL/prql/pull/4285)。这正是拥有 C++ 代码库的优势之一——你会习惯于在 CI 系统里握有如此大的威力，以至于它也能轻易找出任何 Rust 代码里的 bug，见 [1](https://presentations.clickhouse.com/2021-cpp-siberia/)、[2](https://clickhouse.com/blog/buzzhouse-bridging-the-database-fuzzing-gap-for-testing-clickhouse)、[3](https://clickhouse.com/blog/fuzzing-click-house)。

说实话，这跟在许多 C 库里遇到的问题并无不同——它们用 assert 去捕获「不可能发生」的错误，而我们的 CI 立刻证明这些错误非常可能发生。我们修 Rust 库的方式，和我们修 C 库的方式一样。此外，Rust 里的 panic 实际上通过[栈展开](https://github.com/ClickHouse/ClickHouse/pull/59447)表现得像异常，这也[被当作一种解决方案用上了](https://github.com/ClickHouse/ClickHouse/pull/60615)。

> 💡 **译注**：为什么 panic 在多租户服务里是致命的、而不是「一个小 bug」？因为 C++ 版的 ClickHouse 里，一条查询抛异常只会让那个查询线程带着错误码返回，服务进程继续跑，其他租户的查询不受影响；而 Rust 的默认 panic 策略是 `abort` 整个进程——一个用户提交了一条畸形查询，就把整台机器上所有租户的连接一起带走。所以接入 Rust 库时，除了修上游的 panic，真正的工程手段是把它转成可捕获的形式：要么在 FFI 边界上 `catch_unwind` 兜住，要么启用 `panic = "unwind"` 并像异常那样向上传播，让它最终被查询线程捕获。

## Sanitizer

用 C++ 写代码时，你总会用 sanitizer。重要的是四种都用上：Address Sanitizer（检查非法内存访问）、Memory Sanitizer（检查[未初始化内存的使用](https://heartbleed.com/)）、Thread Sanitizer（检查数据竞争）、UB Sanitizer（检查导致未定义行为的畸形代码），我们在 CI 里就是这么做的。而且做得极其彻底：所有类型的测试套件、每个 pull request、master 和 release 分支上的每个 commit 都会跑全部 sanitizer，还叠加了额外的加固、随机化、压力测试和 fuzzing。

你可能会说，[Rust 里不需要 sanitizer](https://github.com/ClickHouse/ClickHouse/issues/50525)，因为 Rust 安全得亮瞎眼。但问题在于——现在我们是一个 C++ 应用里掺了一滴 Rust，我们必须继续为整个应用使用 sanitizer。如果 C++ 分配了一块内存，然后我们调用一个 Rust 函数往里面填数据，接着 C++ 代码又从这块内存读取，会发生什么？如果我们用 MSan 构建，那么所有的内存写都必须被插桩，这样下次有人读这块内存时，MSan 才能知道它此前已被初始化。这意味着每一段代码——包括 Rust——都必须[带 MSan 插桩构建](https://github.com/ClickHouse/ClickHouse/pull/50541)（另一种选择是为来自 Rust 的数据手工调用 **`__msan_unpoison`**）。

Rust 支持 sanitizer 插桩，但 MSan 只在「nightly」（最前沿）的 Rust 工具链里可用，所以我们不得不费力气指定这个工具链版本，并[把它固定到特定版本](https://github.com/ClickHouse/ClickHouse/pull/51903)，好让它[不会随着时间失效](https://github.com/ClickHouse/ClickHouse/pull/51721)。

另外，出于某些原因我们还不得不对 Rust [禁用](https://github.com/ClickHouse/ClickHouse/pull/55378) Thread Sanitizer。

## 交叉编译

ClickHouse 采用交叉编译构建，意思是：我们可以用 x86_64 Linux 机器（「宿主平台」，即执行构建的地方）来为 AArch64 mac（「目标平台」）构建 ClickHouse，反过来也行。事实上，即使宿主平台与目标平台相同，比如在 x86_64 Linux 上为 x86_64 Linux 构建，我们依然使用交叉编译机制，以确保构建过程不依赖平台或环境，而是完全依赖我们仓库里的源代码。这让构建是封闭且可复现的，任何人都能验证。

ClickHouse 可移植性非常好。比如，IBM 的人想在 big-endian 的 s390x 系统上跑 ClickHouse，于是我们在 CI 里构建它。我的老朋友和五只猫住在车库里，他想在 FreeBSD 上跑 ClickHouse，于是我们也为 FreeBSD 构建（那几只猫很可爱）。

![Cats](https://clickhouse.com/uploads/IMG_20250320_102733_a2a8434abd.jpg)

事实证明这在 Rust 里没那么容易。嗯，也许在纯 Rust 里很容易，甚至比 C++ 更容易，但当你[把 Rust 和 C++ 一起用](https://github.com/ClickHouse/ClickHouse/pull/59309)时，就[不容易了](https://github.com/ClickHouse/ClickHouse/pull/76921)。

## 库链接

ClickHouse 的构建被限制为不能使用系统里的任何库——我们让构建独立于操作系统发行版，从而实现隔离。然而 delta-kernel-rs 依赖另一个叫「reqwest」的库，而它想链接系统里的 OpenSSL，而我们要求静态链接树内构建的 OpenSSL。我们[解决了这个问题](https://github.com/ClickHouse/ClickHouse/pull/74884/files#diff-c4ecba9a35ea888742e435fcf73d8011999e4f586d2c96d9106e1bef1d5e4049R70)。

## 符号体积

C++ 模板以拖慢编译、膨胀二进制体积、生成超长符号名而臭名昭著（符号名是二进制文件里某段代码或数据的名字，链接器用它把不同库绑在一起）。但 Rust 可以更糟。它同样有编译期代码生成，同样可能失控。加入 PRQL 之后，我被二进制体积的增长吓了一跳，发现来自 PRQL 的符号[接近 85 KB](https://github.com/PRQL/prql/issues/3768)（这还只是生成的函数名，不是代码！）。PRQL 的作者很快[修掉了这个问题](https://github.com/PRQL/prql/pull/3773)。另外我们[对全部 Rust 库关掉了 debug info](https://github.com/ClickHouse/ClickHouse/pull/59306)，因为 Rust 既然安全，谁还需要调试它呢？

![Large symbol names in Rust](https://clickhouse.com/uploads/symbols_b735321de4.png)

*一个来自 Rust 的符号名示例。它的长度约为这张图能容纳的 300 倍。*

我是用自己写的二进制可视化工具定位到那段问题代码的，这个工具在 ClickHouse 的 `/binary` handler 里可用。

![Binary Visualizer](https://clickhouse.com/uploads/413521001_a6a05c0d_078d_46ca_91b2_0a2e2ea048b1_597965a2bd.png)

*ClickHouse 二进制代码的可视化。试着在这里找出 Rust。*

**更新**：写这篇文章时我发现这个问题并没有修好，而且变得更糟了：现在有些来自 Rust 的符号已经[接近 1 兆字节](https://pastila.nl/?0000abbf/bae03f66ff43f46095c871704539ed44#rpdnTwh42L+Hf42S73NEGg==)。我得赶紧去修。

## 可组合性

这里有个问题：我们的 C++ 代码用一套约定来做「管理对外部存储的连接」或「统计已分配内存」这类事情，而 Rust 代码用的是另一套约定。我们为 S3 维护连接池，确保请求使用恰到好处的并行度、均匀分布在多个端点、并且存活时间恰到好处以允许合理的重平衡、避免慢启动，连接使用经过实践验证的指数退避。我们的代码里任何地方分配内存，都会在 query context 里记账，以控制内存用量。但你很难指望外部库具备这种可组合性去支持自定义内存分配器、自定义连接池等等。也许这在 Haskell 或 Julia 里很常见，但祝你好运能用上它们。Rust 库不可避免地会以稍微不同的方式做某件事，然后我们就得给它打补丁。而现在这意味着我们必须深深钻进 Rust 代码里。这趟旅程开始时，麻烦的量级并不明显。

## 构建分析与缓存

我们的构建基础设施支持分布式缓存和构建过程的分析。加入 Rust 意味着我们也必须[支持 Rust 构建的缓存](https://github.com/ClickHouse/ClickHouse/pull/52865)与剖析。实践中这意味着有一段相当长的时间里，我们在没有构建缓存的情况下工作，并为此多花了钱。

## 依赖管理

Rust 有一个高度模块化的生态，库的组合能力比 C++ 好得多。但代价是：Rust 库通常有大量扇出的依赖，很像 Node.js。这需要小心避免[依赖爆炸](https://github.com/ClickHouse/ClickHouse/pull/52316)，还要应付 dependabot 带来的烦扰。

## Rust 进展如何？

**Rust 进展很好！** 如果你的朋友很想用 Rust 写点什么，请邀请他们来 ClickHouse，我们保证热情欢迎。

## 总结

- **先选一个能随时摘掉的组件做试点。** BLAKE3 不在关键路径上，选中它的目的是验证「Rust 能不能和 C++ 一起被构建、链接、测试」，而不是为了哈希性能；证明之后它反而被换回了 C++，因为 LLVM 里已经有实现。
- **panic 是接入 Rust 库的头号风险。** 多租户服务端里一次 `abort` 会带走所有租户的查询，所以要么在 FFI 边界兜住 unwind，要么推动上游把 panic 改成返回错误值——ClickHouse 的做法是让 CI 的 fuzzer 去暴力发现它们。
- **构建侧的成本远大于写代码本身。** 供应链可复现、全依赖 vendoring、MSan 需要 nightly 并锁版本、交叉编译、静态链接、构建缓存与剖析，这些才是「一年」里真正花时间的地方，而且多数只在和 C++ 混编时才出现。
- **sanitizer 必须覆盖 Rust，不能因为「Rust 安全」就跳过。** 一块内存由 C++ 分配、Rust 填充、C++ 读取，MSan 要求两边都插桩，否则之前所有的内存检查都会失效。
- **可组合性是长期摩擦点。** 自定义分配器、连接池、内存记账这些 C++ 侧约定，外部 Rust 库通常不提供扩展点，出了问题只能改上游代码——这也是作者强调「必须能钻进 Rust 里改」的原因。
- **符号体积容易被忽视。** Rust 的编译期代码生成可以产出 85 KB 乃至接近 1 MB 的符号名，直接反映为二进制体积和链接时间；加库之前值得先量一下。
