# 用 Rust 让 ClickHouse 的哈希快了一倍以上

> 原文标题：More Than 2x Faster Hashing in ClickHouse Using Rust
> 原文链接：https://clickhouse.com/blog/more-than-2x-faster-hashing-in-clickhouse-using-rust
> 发布日期：2022-10-25
> 原文作者：Denis Bolonin

---

## 核心要点

- ClickHouse 把 **BLAKE3**（Rust 写的加密哈希库）接进了 C++ 代码库，实测比 `SHA224` / `SHA256` **快 2 倍以上**，也略快于 `MD5`。
- 跨语言边界只走 C 兼容类型：Rust 侧写一个 **shim 函数**，入参出参都是 C 类型，C++ 侧只声明一个 `.h`，类型转换全收敛在 shim 里。
- shim 的转换开销可以忽略：Rust 哈希结果转 C 格式约占整条查询时间的 **1.15%**，C 指针转 Rust 字节数组几乎是零成本。
- 构建集成没有手写 CMake 胶水，改用 **Corrosion-rs**，每个 Rust 库只需 **3 行 CMake**。
- Rust 支持是**可选**的：没装 cargo 就正常按原方式构建，装了也不会引入新的动态库依赖，指标是「不使用就不付出代价」。
- 遗留问题：`aarch64-darwin` 因链接问题暂不支持；Memory Sanitizer 曾把 Rust 的内存操作误报，用 `__msan_unpoison` 修正。

## 导读

这是一篇工程笔记，回答的是一个很具体的问题：一个以 C++ 为主体的数据库，如何在不破坏构建、打包和 sanitizer 的前提下，把 Rust 生态里的高性能库拿进来用。作者挑了 BLAKE3 做验证对象，因为它既有明确的性能收益，又是纯计算型、边界清晰的小库。文章的价值不在「Rust 比 C++ 快」这种结论，而在它把跨语言集成的三个真问题——构建系统、ABI 边界、内存工具误报——各自怎么收场讲清楚了。读完你会知道什么样的库适合这样接、代价落在哪一层。

---

## 引言

目前 ClickHouse DBMS 的代码库由多种编程语言构成，但 DBMS 本身的主力语言是 C++。因此在集成其他编译型语言的库时，可选空间相当有限。Rust 就是其中之一。它的性能与 C、C++ 接近，而丰富的类型系统与所有权模型又保证了内存安全和线程安全。用 Rust 写成的有用库数量相当可观，所以我们考虑在 ClickHouse 里用起来。

## 把 Rust 集成进 ClickHouse

### 构建 Rust

Rust 有自带的包管理器 Cargo，用来下载依赖、编译 Rust、分发包。而 ClickHouse 这边用的是 CMake 加 Ninja 构建系统。这两套项目构建方式默认并不兼容，所以我们需要为 Rust 构建系统做某种集成。

我们的第一个做法是自己写一个 CMake 函数：它启动 Cargo，然后解析 Cargo 的输出。这个做法成功了，让我们得以把 Rust 库作为依赖来构建 ClickHouse，但它有个很大的缺点：**每接入一个新的 Rust 库，我们就要修改并重写这个函数的一部分**。

找了一圈之后，我们发现了专为把 Rust 库集成进 CMake 工程而设计的工具 **Corrosion-rs**。它让集成 Rust 项目容易得多——一个简单的 3 行 CMake 文件就够了。

### BLAKE3

我们决定拿 BLAKE3 作为示例 Rust 库来集成。BLAKE3 是一个高性能的安全加密哈希函数。

它被作为 submodule 加入，并接入了 ClickHouse 构建系统，但我们仍然无法在 C++ 代码里调用它的方法。要做到这点，得先解决 Rust 数据类型与 C++ 数据类型之间的兼容性。

解决办法很简单：我们在 Rust 里写一个 **shim 函数**。它以 C 数据类型的变量作为输入，在把数据转换成对应的 Rust 类型之后调用 BLAKE3 哈希，最后以 C 格式返回哈希结果。之所以用 C 做兼容层，是因为 Rust 的外部函数接口（Foreign Function Interface）只提供 C 兼容的类型。

由于它的入参和返回类型都等同于 C 类型，我们写了一个声明该函数的 `.h` 头文件，这样终于可以在 ClickHouse 代码里使用它了。

{{< figure src="/images/posts/clickhouse/blog-0666-more-than-2x-faster-hashing-in-clickhouse-using-rust/01-flow.svg" caption="Rust 库的接入方式：C++ 侧只看到一个 C 函数声明，真正的类型转换全部压在 shim 里，BLAKE3 本体完全不知道 ClickHouse 的存在。" >}}

## 性能如何？

我们在三种不同输入上测量了 BLAKE3 的性能。下图是 BLAKE3 与 ClickHouse 中相近哈希函数的对比：

![Diagram.png](https://clickhouse.com/uploads/Diagram_ad34f5cbd2.png)

可以看到，BLAKE3 比 SHA224 或 SHA256 **快 2 倍以上**，比 MD5 也略快。同时 BLAKE3 是安全的——不像 MD5 和 SHA-1；它还防长度扩展攻击——不像 SHA-2。

这些结果符合我们的预期，也与 BLAKE3 作者在 1KB 输入长度下公布的结果一致：

![BLAKE3 orig.png](https://clickhouse.com/uploads/BLAKE_3_orig_fc3b362a7a.png)

那 shim 方法呢？我们用它在 BLAKE3 调用前后转换 Rust 与 C 的数据类型，这些转换本身要花时间。为了测量转换带来的额外开销，我们用了 `perf top` 工具，并把数据画成了火焰图：

![perf_flame_w_eng.png](https://clickhouse.com/uploads/perf_flame_w_eng_9036f441f1.png)

可以看到，shim 函数里最耗时的部分是**把 Rust 的哈希数据转换成 C 格式**，约占整条查询时间的 **1.15%**。此外，开头把 C 的输入 char 指针转换成 Rust 字节数组类型几乎不花时间，因为指针转字符串本就设计成零成本，而转字节数组在 Rust 里是常数成本。

> 💡 **译注**：这里「1.15%」的分母是**整条查询**而不是哈希调用本身，所以它真正的含义是：即便每条查询都要哈希很多次，胶水层的总代价仍然小到可以不优化。换个角度看，如果当初图省事在边界上做深拷贝或逐元素转换，这个数字会立刻变成几十个百分点——跨语言集成的性能风险几乎全在边界设计上，而不在语言本身。

## 遇到的问题

在集成 BLAKE3 的过程中我们碰到了一些问题。第一个和 C++ 的 Memory Sanitizer 有关：它无法理解 Rust 里的内存操作，把这些操作标成了误报。解决办法是对输入数据调用 `__msan_unpoison` 这个 Memory Sanitizer 函数，并增加一个 shim 方法版本、在其中做更显式的字节数组转换。完成这些修复后误报消失了，Memory Sanitizer 也恢复正常工作。

另一个问题与多平台构建和链接有关。ClickHouse 支持的大多数平台用 Cargo 就能轻松配置好，但有些平台需要通过 CMake 做额外配置，或者需要特定的包／框架。目前只剩一个平台（`aarch64-darwin`）仍不受支持，原因是构建过程中的链接问题。

## 结论

Rust 语言库的集成能力已经实现，BLAKE3 哈希函数作为示例库被加入。这让我们可以：

1. 未来在 ClickHouse 中添加并使用其他 Rust 库。
2. 未来把 BLAKE3 与其他哈希函数一起使用，享受它的速度与安全特性。

## Alexey Milovidov 的评论

我们想作为实验在构建中加入对 Rust 的支持。Rust 有一个活跃的社区，也有很多优秀、高质量的库，可以在 ClickHouse 里用起来。同时，我们希望这次集成尽可能不打扰人。我们遵循「不使用就不付出代价」的原则：Rust 集成不应该挡你的路，也不应该到处宣扬它有多好。

对这次集成有如下要求：

- 它应该是**可选的**——构建代码时不应强制要求 Rust：如果没装 cargo，就应当照常构建，只是不带 Rust 库；
- **静态链接**（不引入新的动态库）；不应引入对 [glibc 新符号版本](https://github.com/ClickHouse/ClickHouse/tree/master/base/glibc-compatibility)的依赖；二进制应当能在很老的 Linux 系统上运行；[二进制应当是单体的](https://notes.volution.ro/v1/2022/01/notes/fbf3f06c/)；
- 支持与 C++ 代码一起**交叉编译**，因为我们一直对代码使用交叉编译（即使目标平台与宿主平台相同，也使用带自定义 [sysroot](https://github.com/ClickHouse/sysroot/) 的封闭式构建）；
- 支持带 **sanitizer 和 fuzzing** 的构建：它们主要与 C++ 代码相关，但二进制需要能链接 Rust 代码并在 sanitizer 下正常工作。

满足这些要求比我们想象的要难得多，但结果比我预期的要好。对 Rust 没有任何抱怨——没装的时候项目照常构建，装了的时候构建就是能用。

我们选了一个小库做概念验证。如果实验顺利，我们可以把使用范围扩展到更多库。同时我们也没有太高期望——如果热情不够，直接砍掉也可以。

Denis Bolonin 的工作让我印象深刻，是他让这一切成为可能！

## 总结

- **收益是明确的**：BLAKE3 比 `SHA224` / `SHA256` 快 2 倍以上，略快于 `MD5`，而且同时具备抗长度扩展攻击的性质——`MD5` 和 `SHA-1` 都不安全，`SHA-2` 在长度扩展这一点上有结构性弱点。
- **代价被压到了边界层**：跨语言调用只通过 C ABI，类型转换集中在单个 shim 函数里，实测占整条查询时间约 1.15%。集成新语言时，先把边界收窄成一小段可测量的代码，比事后优化有效得多。
- **构建系统才是主要工作量**：自己写 CMake 函数调 Cargo 的做法在第二个库上就会崩，改用 Corrosion-rs 后每个库只要 3 行。选对现成的构建胶水，比反复重写自己的胶水便宜。
- **「可选依赖」是一条硬约束**：Rust 支持必须能在没装 cargo 时静默退化，且不引入新的动态库、不抬高 glibc 版本下限。这决定了它只能做静态链接的旁路，不能成为构建的必经步骤。
- **工具链会误报**：Memory Sanitizer 不认识 Rust 的内存操作，需要显式 `__msan_unpoison` 并补一个更显式的转换版本。接新语言时，sanitizer 的假阳性要先于真 bug 处理。
- **落地范围仍然很小**：截至文中，仅 BLAKE3 一个库完成集成，`aarch64-darwin` 仍不可用。这还是一次可行性验证，不是「ClickHouse 开始用 Rust 重写」的信号。
