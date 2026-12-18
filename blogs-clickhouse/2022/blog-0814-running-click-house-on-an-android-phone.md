# 在 Android 手机上运行 ClickHouse

> 原文标题：Running ClickHouse on an Android phone
> 原文链接：https://clickhouse.com/blog/running-click-house-on-an-android-phone
> 发布日期：2022-07-12

---

## 核心要点

- 把 CI 产出的 ARM64 二进制直接扔到手机上跑不通，第一道墙不是算法而是加载器：报错 `./clickhouse: file is not found`，`strace` 显示真正找不到的是二进制里写死的 `/lib64/ld-linux-x86-64.so.2`。
- Android 要求可执行文件支持动态重定位（`ET_DYN`），而 ClickHouse 默认不开 `-fPIC`，因为实测这一项会带来约 **1%** 的性能损失；改成 `-fPIC` 后才能加载。
- 改用 Android NDK（`arm64-v8a`、`ANDROID_PLATFORM=28`）后基本能编过，剩下的坑集中在 `glibc` 兼容层、`#if defined(__linux__)` 判断和 NDK r21 缺失的 `std::filesystem`。
- 首发二进制约 **1.1 GB**，在手机上 `strip -s` 后降到约 **400 MB**，才腾得出内存给 `gdb` 定位段错误。
- 段错误发生在 `unw_backtrace`：内置的类 `perf` 采样 profiler 默认开启，会向所有线程发信号抓调用栈；关掉它之后服务器就能正常跑。
- Pixel 3a 上跑 100M 行、约 12 GB 压缩的 Yandex.Metrica 数据集，平均只比 Dell XPS 15 工作笔记本慢 **5 倍**；需要落盘的查询慢到 **20 倍**，而且多数跑不完——可用内存只有约 3 GB，进程被 Android 杀掉。

## 导读

这是一篇「把 ClickHouse 移植到手机上」的实验记录，回答的问题很具体：跨平台构建到底难在哪一步。作者按时间顺序记录了三次碰壁——直接跑 CI 二进制、手工指定 linker、最后被 `ET_EXEC`/TLS 逼着换成 Android NDK——每次报错都对应一处真实的 ABI 差异。真正有意思的是结论：编译通过之后程序仍然段错误，根因是服务端默认开启的采样 profiler 依赖的栈回溯函数在 Android 上崩了。读完你能拿到一份可复现的 Android 交叉编译配方（NDK r21 + `arm64-v8a` + API 28），以及一个反常识的横评结论：四年前的中端手机跑 OLAP，平均只比同期的笔记本慢 5 倍。

---

## 第一次省事的尝试

我隐约记得 Android 用的就是 Linux 内核，而且已经能在 [Termux](https://termux.com/) 里用上熟悉的类 UNIX shell 和工具。ClickHouse 也早就支持 ARM 平台，甚至发布了 64 位 ARM 的二进制。这个二进制的依赖还不多——只需要一个挺老的 `glibc` 版本。那是不是把 CI 上的 ClickHouse 二进制下载到手机里直接跑就行了？

事实证明没这么简单。

* 试着运行后，第一眼看到的是一个荒唐的错误：`./clickhouse: file is not found`。可它明明就在那儿！`strace` 帮了忙：找不到的是 `/lib64/ld-linux-x86-64.so.2`，也就是 ClickHouse 二进制里指定的那个链接器（linker）。这里的链接器是一个系统程序，负责先把应用二进制及其依赖装进内存，再把控制权交给应用。Android 用的链接器在另一个路径上，所以才会报这个错。只要显式调用链接器就能绕过，比如 `/system/bin/linker64 $(readlink -f ./clickhouse)`。

* 紧接着又撞上第二个问题：链接器抱怨二进制类型不对，是 `ET_EXEC`。这是什么意思？Android 的二进制必须支持动态重定位（dynamic relocation），这样它才能被加载到任意地址——多半是为了 ASLR。ClickHouse 的二进制通常不使用位置无关代码（position-independent code），因为我们测过，这会带来大约 1% 的性能损失。把编译和链接参数调整一遍，尽量加上 `-fPIC`，再跟一些非常诡异的链接器报错搏斗一番，最终我们得到一个类型正确（`ET_DYN`）的可重定位二进制。

> 💡 **译注**：ClickHouse 默认不开 `-fPIC` 是个刻意的取舍——位置无关代码在访问全局数据时要多走一层 GOT/PLT 间接寻址，实测约 1% 的性能损失，而服务端对 1% 很敏感。Android 的立场正好相反：它强制所有可执行文件支持动态重定位，好让 ASLR 能把代码段加载到任意地址。于是同样这 1%，在手机上变成了必须付的成本，这也是「Linux 上编好的二进制不能直接拷到手机」的根本原因。

* 但接下来更糟。这次它抱怨 TLS 段偏移不对。翻了一些我几乎一句都看不懂的邮件列表归档之后，我得出结论：Android 对存放线程局部变量（thread-local variable）的可执行文件段使用了不同的内存布局，而 Android 工具链里的 `clang` 打了补丁来处理这件事。到这一步，我只能承认用不了熟悉的工具，很不情愿地转向 Android 工具链。

## 使用 Android 工具链

出乎意料，配起来相当简单。我们的构建系统用 CMake，本来就支持交叉编译——CI 里已有交叉编到 Mac、AArch64 Linux 和 FreeBSD 的配置。Android NDK 也和 CMake 有集成，还有一份[手册](https://developer.android.com/ndk/guides/cmake)讲怎么配。下载 Android NDK，往 `cmake` 调用里加几个参数：`DCMAKE_TOOLCHAIN_FILE=~/android-ndk-r21d/build/cmake/android.toolchain.cmake -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=28`，就完事了。它（几乎）能编过。这次又遇到什么障碍？

* 我们的 `glibc` 兼容层有一大堆编译错误。它借用了 `musl` 的代码，来提供老版本 `glibc` 缺失的那些函数，好让同一个二进制能跑在各种各样的发行版上。由于它重度依赖系统头文件，就撞上了 Linux 与 Android 之间的各种差异，比如 `pthread` 支持的范围很有限，或者只是 API 变体有细微不同。所幸我们是为某一个特定版本的 Android 构建的，所以干脆把这一层禁掉，直接从系统 `libc` 里取所有需要的函数。
* 一些第三方库和我们自己的 CMake 文件有各种毫无想象力的毛病。能禁的全禁掉，不能禁的全修掉。
* 我们有些代码用 `#if defined(__linux__)` 来判断是不是 Linux 平台。这并不总是奏效，因为 Android 也导出 `__linux__`，但某些 API 有差异。
* `std::filesystem` 在 NDK r21 里还没完整支持。支持是进 r22 的，而 r22 计划 2020 年第三季度发布，可我现在就想要……幸好我们自带 `libcxx` 和 `libcxxabi` 的分支以减少依赖，而且它们足够新，完整支持 C++20。启用之后一切正常。
* `std::map<int>` 之类的地方出现二十屏长的诡异报错，也是靠换成我们自己的 `libcxx` 解决的。

## 在设备上跑起来

![从 CI 二进制到手机可运行要过四道关，每道关对应一处 ABI 差异，过了前一关才会暴露下一关](/images/posts/clickhouse/blog-0814-running-click-house-on-an-android-phone/01-flow.svg)


终于，我们有了一个真能跑的二进制。把它拷到手机上，`chmod +x`，`./clickhouse server --config-path db/config.xml`，跑几条查询，通了！

![segfault.jpg](https://clickhouse.com/uploads/segfault_85391a0670.jpg)

能看到我最爱的这条消息，感觉真好。

Termux 里是个完整的开发环境，那就装上 `gdb` 挂上去，看看段错误发生在哪。运行 `gdb clickhouse --ex run '--config-path ....'`，等它启动一分钟，结果只看到 Android 因为内存不足把 Termux 杀了。难道 4 GB 内存都不够用？看看 `clickhouse` 二进制，它足有 1.1 GB 那么大。体积膨胀的主要原因是，我们的一部分计算代码针对特定数据类型做了重度特化（主要通过 C++ 模板），另外我们还静态编译并链接了大量第三方库。非必需的部分是调试符号，它有助于在错误信息里生成好看的栈回溯。我们可以在手机上直接 `strip -s ./clickhouse` 把它们去掉，之后体积就变得可控了，大约 400 MB。终于能跑 `gdb` 了，看到段错误发生在 `unw_backtrace` 里的某处：

```
Thread 60 "ConfigReloader" received signal SIGSEGV, Segmentation fault.
[Switching to LWP 21873]
0x000000556a73f740 in ?? ()

(gdb) whe 20
#0  0x000000556a73f740 in ?? ()
#1  0x000000556a744028 in ?? ()
#2  0x000000556a73e5a0 in ?? ()
#3  0x000000556a73d250 in unw_init_local ()
#4  0x000000556a73deb8 in unw_backtrace ()
#5  0x0000005562aabb54 in StackTrace::tryCapture() ()
#6  0x0000005562aabb10 in StackTrace::StackTrace() ()
#7  0x0000005562a8d73c in MemoryTracker::alloc(long) ()
#8  0x0000005562a8db38 in MemoryTracker::alloc(long) ()
#9  0x0000005562a8e8bc in CurrentMemoryTracker::alloc(long) ()
#10 0x0000005562a8b88c in operator new[](unsigned long) ()
#11 0x0000005569c35f08 in Poco::XML::NamePool::NamePool(unsigned long) ()
...
```

这个函数是干什么的，我们为什么需要它？在这个特定的栈回溯里，我们已经内存不足，正要为此抛出异常。调用 `unw_backtrace` 是为了给异常信息生成一份栈回溯。但还有另一个更有意思的调用场景。信不信由你，ClickHouse 内置了一个类似 `perf` 的采样 profiler，可以把 CPU 时间和真实时间上的栈回溯保存下来，也能记录内存分配。数据写进 `system.trace_log` 表，所以你只要把一条 SQL 查询的输出管道给 `flamegraph.pl`，就能为查询执行过程画出火焰图。这功能挺有意思，但和眼下相关的是：它会向服务器的所有线程发信号，在某个随机时刻打断它们并保存当前的栈回溯，用的正是我们已知会段错误的那个 `unw_backtrace`。我们预期 query profiler 会在生产环境里使用，所以它是默认开启的。把它关掉之后，我们就有了一台在 Android 上正常工作的 ClickHouse 服务器。

## 你的手机够用吗？

有一类已经写烂了的文章，用各种合成程度不一的数据集和查询来证明自己维护的那个 DBMS 比其他「不那么先进」的 DBMS 性能更强。我们已经不玩这个了，转而把热爱的 DBMS 当作硬件的基准测试工具。这个测试用的是 Yandex.Metrica 中一份 1 亿行的脱敏数据集，压缩后约 12 GB，外加一些能代表 Metrica 看板的查询。已经有一个[页面](https://clickhouse.com/benchmark/hardware/)收集了各种云主机、传统服务器甚至一些笔记本的众包结果，那手机比得怎么样？来看看。按照[手册](https://clickhouse.com/docs/en/operations/performance-test/)把需要的数据下载到手机上并运行基准测试，过程相当直接。一个问题是有些查询占用内存太多，服务器会被 Android 杀掉，所以我得写脚本绕过这一点。另外我不确定怎么在 Android 上清空文件系统缓存，所以「冷跑」的数据不准。结果看起来相当不错：

![compare.jpg](https://clickhouse.com/uploads/compare_6250c74c7c.jpg)

我的手机是 Google Pixel 3a，它平均只比我的 Dell XPS 15 工作笔记本慢 5 倍。那些数据装不进内存、必须落到磁盘（我是说闪存）上的查询明显更慢，最慢能到 20 倍，但多数情况是根本跑不完——服务器被杀了，因为可用内存只有大约 3 GB。总体上看，我觉得手机的成绩相当好。高端机型应该更快，性能可以赶上一些更小的笔记本。

## 结论

这次练习挺有意思。在手机上跑服务器是很好的演示方式，所以我们大概应该为 ClickHouse 发布一个 Termux 包。为此，得先调试并修掉 `unw_backtrace` 的段错误（我祈祷加上 `-fno-omit-frame-pointer` 之后它就消失了），还要处理一些目前只是被注释掉的怪问题。Android 构建所需的大部分改动已经合入 master 分支。

为 Android 构建最终证明是相对简单的——这些实验加上写文章一共花了我大约四天，而且这是我第一次做任何与 Android 相关的编程。NDK 用起来简单，我们的代码也足够跨平台，所以只做了很小的修改。如果我们不是日常就在构建 AArch64、而是硬依赖 SSE 4.2 之类的东西，那故事就完全不一样了。

但最重要的收获是：现在你不必再为挑新手机纠结了——直接拿 ClickHouse 给它跑个分。

_2020-07-16 [Alexander Kuzmenkov](https://github.com/akuzm)_

---

## 总结

- **先分清「编不过」和「跑不了」**：交叉编译过了 NDK 那一关还不算成功，Android 的加载器路径与 ABI 约束（`ET_DYN`、TLS 布局）是独立的第二道墙，两者要分别排查。
- **1% 的取舍会决定能不能跑**：ClickHouse 拒绝 `-fPIC` 是为了省 1% 的性能，代价就是二进制无法满足 Android 的动态重定位要求——这类决策在单一平台上完全合理，一旦跨平台就变成硬阻塞。
- **崩溃不一定在业务代码里**：这次段错误的元凶是默认开启的采样 profiler 所依赖的栈回溯（`unw_backtrace`），而不是查询执行路径。上线前对「默认开启的观测功能」在目标平台上单独验证一遍，成本很低。
- **二进制体积是会咬人的**：1.1 GB 的未裁剪二进制在只有 3–4 GB 可用内存的手机上直接让调试器无法工作，`strip -s` 到 400 MB 才可行。移动端调试前先裁剪，能省一轮困惑。
- **性能结论要看边界条件**：Pixel 3a 平均只慢 5 倍，但这个平均值掩盖了两件事——需要落盘的查询慢 20 倍，以及大量查询因 OOM 被杀而根本没纳入统计。引用「只慢 N 倍」时要把这两类失败单独说清。
- **这套方法可复用**：把 DBMS 当硬件基准，比用合成 benchmark 宣扬自家产品更诚实；作者的最终建议就是「买新手机别纠结，拿 ClickHouse 给它跑个分」。
