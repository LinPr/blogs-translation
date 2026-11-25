# Prometheus Histogram 的无锁 observation

> 原文标题：Lock-free Observations for Prometheus Histograms
> 原文链接：https://grafana.com/blog/lock-free-observations-for-prometheus-histograms/
> 发布日期：2020-01-09

---

## 核心要点

- 更新一个 histogram 不是自增一个数，而是要同时改 bucket 计数、observation 总数、observation 总和三个数；Prometheus 拉取时撞上「改了两个还没改第三个」就会读到不一致结果。
- 2017 年这被报为 bug：[「histogram.Write creates invalid results when racing with observe」](https://github.com/prometheus/client_golang/issues/275)。
- CSP 与 mutex 都被排除（对单次自增来说太重），最终选 `sync/atomic`；但 atomic 无法一次改三个数。
- 解法是 double buffering：`histogramCounts` 存两份，用 `hotIdx` 标记哪份是热的，observe 只碰热的那份，读路径交换冷热并等待正在进行的 observation 结束。
- 第一版「等 count1 == count2」的 cool-down 有竞态，怎么改都修不干净；最终把「observation 计数」和「哪个是 hot」塞进同一个 uint64 的 63+1 位，一次 atomic 操作同时完成自增与读下标。
- 最后还有一个只在 32 位平台出现的 bug：slice 头是 3 个 32 位字段（奇数个），导致第二个 `histogramCounts` 没按 64 位对齐；改成存指针数组（堆分配天然 8 字节对齐）解决。

## 导读

这篇记录的是 Prometheus client_golang 里一场跨度两年多的并发正确性修复，回答的是「怎么在不加锁的前提下，让 histogram 的 observation 和 scrape 读到一个自洽的快照」。Björn Rabenstein 从 Go 的「不要通过共享内存来通信」这句谚语讲起，反其道选择了 atomic，然后一步步复盘了三次踩坑：分开自增三个数、用两个计数器做 cool-down，以及 32 位平台上的对齐陷阱。读完你会理解为什么「双缓冲 + 一个 uint64 塞两件事」是这类问题的通用解法，也会看到锁自由（lock-free）代码在生产环境里最容易踩的两个坑——重排序与对齐。

---

Go 有一条著名的谚语：不要通过共享内存来通信，而要通过通信来共享内存。

在 GopherCon UK 2019 上，Grafana Labs 工程师、[Prometheus](/oss/prometheus/?pg=lock-free-observations-for-prometheus-histograms&plcmt=in-text) maintainer Björn Rabenstein 告诉听众：轮到 Prometheus histogram 的 observation 时，这句话并不成立。

Rabenstein 的演讲算得上[他在 2015 年 GopherCon 演讲](https://youtu.be/1V7eJ0jN8-E)的「续集」。他说，任何不知道怎么以并发安全方式自增一个浮点数的人，应该先去看那场演讲，再来理解这场新的。他还推荐了 Arne Claus 的[《Concurrency Patterns in Go》](https://youtu.be/rDRa23k70CU)。

在深入细节之前，Rabenstein 简要聊了[通信顺序进程](https://en.wikipedia.org/wiki/Communicating_sequential_processes)（CSP）。尽管他认为用 CSP 绕开并发编程的某些问题很不错，但对「自增一个数字」这种简单的底层操作来说，「可能太高层了」。

在 Prometheus instrumentation 库里的若干这类操作上，他选择改用 atomic 包——但他说这么做「近乎异端」。（Go 官网甚至专门[警告](https://golang.org/pkg/sync/atomic/)要「格外小心」地使用这些函数。）不过他说自己的理由有两层：首先这是一个底层应用；更重要的是，「你只是需要以并发安全的方式非常频繁地自增某个东西，」他说，「而 atomic 包提供了极其简单的工具，利用 CPU 指令原子地自增一个数——通常是整数。如果你想对浮点数这么做，会稍微复杂一点。」

## 理解 histogram 与 atomic 包的难题

Prometheus 把 histogram 当作一种强大的指标类型；它本质上是一个分桶的计数器。他说，问题在于更新一个 histogram 并不等于自增一个数。更新 histogram 是通过一种叫 observation 的操作完成的。

「你观测到的通常是微服务实例服务请求的延迟——比如某个请求是 104 毫秒，」他说。于是你自增记录 100 到 200 毫秒延迟请求数的那个 bucket，但同时你还得自增所有 observation 的总数，以及 observation 的总和。

Prometheus 是拉取式监控系统，这会造成另一个问题：「Prometheus server 会四处走动，为被监控的二进制程序收集指标——比如你的微服务实例，」他说。「而这就是一场竞争——因为你要自增三个数。如果 Prometheus server 恰好在此时来 scrape，而你只自增完前两个、第三个还没改完，那就产生了数据竞争。」

你的代码里不会发生什么坏事，但你得到了不一致的结果，因此必须做点什么。「atomic 包没有办法原子地自增三个数，」他说，「可我们天真地在每个数上用了各自独立的 atomic 操作，想着没人会注意到这种不一致。但如果你的开源项目被广泛使用，一切迟早都会被人注意到。」（在这个例子里，那发生在 2017 年，有人报告了[「histogram.Write creates invalid results when racing with observe」](https://github.com/prometheus/client_golang/issues/275)。）

> 💡 **译注**：这里暴露的是观测系统的通病——「读取方看到的时间点」与「写入方的多步更新」之间没有事务边界。指标不像数据库，它不能给读操作加快照隔离（那会把 scrape 的成本摊到每次请求上），所以只能靠写侧构造出一个「某一瞬间整体上自洽」的结构让读者去读。这也是为什么下面的解法不是加锁，而是「准备两份、原子地切换指针」。

## 寻找解法

Rabenstein 排除了 Go 的 CSP 方案，因为对这么底层的操作来说它效率不够。他考虑过另一种并发模式：用 mutex——Java 程序员很熟悉，也叫锁——它给出的解法简单直接。但在高并发场景下非常慢，所以这个选项也被排除。

他想要的是无锁（lock-free）或无等待（wait-free）的东西（[Arne Claus 的演讲](https://youtu.be/rDRa23k70CU)解释过这些术语），于是他去研究《Go Memory Model》，它本质上允许编译器重排指令。文档本身就说，如果你必须通读全文才能理解程序的行为，「那你就太自作聪明了」。

Rabenstein 承认他真把全文读完了。

为什么？人们在到处跑 Prometheus 代码，比如德国铁路站台的显示屏，再比如监控风力发电机。「所以要阻止全球变暖，我真的必须让代码高效，」他说。「这就是我太自作聪明的借口。」

即使读完了，他仍不确定 atomic 操作是否保证某种顺序，于是又做了更多研究，最终确认：即使从另一个 goroutine 观察，atomic 操作的顺序也是被保证的。

## 代码

重要提示：即使这个方法叫 Write，这里讲的是读路径。一个人的读是另一个人的写……

Write 方法用了 mutex，尽管上面提到了性能担忧。这是因为该方法每次 scrape 只调用一次，大约每 15 秒一次。

而 observe 路径不应该用 mutex 加锁。

下面是新的 struct `histogramCounts`，把所有被计数的东西打包在一起：`buckets` 里是观测值，`count` 里是 observation 总数，`sumBits` 里是 observation 总和——后者是个 float，但要能对它做 atomic 操作，就得把它的位模式存进一个 `uint64`。

Rabenstein 在这里用了两次 `histogramCounts`。（这是罕见的用数组而非 slice 的场合。）他宣布两份计数中一份是热的（hot）、一份是冷的（cold）。所有 observation 都作用在热的那份上，冷的那份用于读路径。

`hotIdx` 用来标记两份计数中哪份是热的。「因为 atomic 操作只对整数有效，」他说，「我用 uint32 作为有 atomic 操作的最小类型。如果 `hotIdx` 是偶数，counts zero 就是热计数；如果是奇数，counts one 就是热计数。」

上面的 observe 方法就是写路径。Rabenstein 原子地读 `hotIdx` 找出哪份是热计数，然后原子地自增热计数里所有相应的数字。这全程无锁且并发安全。

{{< figure src="/images/posts/grafana/323-lock-free-observations-for-prometheus-histograms/01-hot-cold.svg" caption="双缓冲交换：observe 只碰 hot 那份，write 把 hotIdx 加一让冷热对调，然后等旧 hot 上的 observation 全部结束后再读。" >}}

这里复杂的部分是如何原子地自增一个 float。他说那段 `CompareAndSwap` 之类的东西看起来可能有点怪，但它能用。（他[2015 年的演讲](https://youtu.be/1V7eJ0jN8-E)有详细解释。）

回到 write 方法（如上所述，它其实是读路径）……

如果你始终只看冷的那份计数，什么都不会写进去，所以第一步要自增 hot index 一个单位，把冷热对调，让偶数变奇数、奇数变偶数。

现在原先热的计数变成冷的，等所有进行中的 observation 都结束后，就可以安全读取。原先冷的计数变成热的，将用于之后的 observation。

难点在于等对时间。（这个话题后面还会讲。）

Rabenstein 说 write 方法的第二部分看着复杂，其实没那么复杂。

他必须重置冷的计数，以便下一次交换能继续用；同时他还得把冷计数里的所有值累加到热计数上——当然，你还想接着计数。这些都可以用 atomic 操作完成。

搞定这些之后，他去看一种等待进行中 observation 结束的做法，这里叫「cool-down」。这正是内存模型的顺序保证发挥作用的地方：atomic 操作保证按你写进代码的顺序发生。

Rabenstein 用了和之前相同的代码，但他把 observation 总数存了两份：`count1` 和 `count2`。每个 observation 开始时自增 `count1`，结束时自增 `count2`。如果两者相等，说明没有进行中的 observation；如果不相等，说明还有。

write 方法里的 for 循环等待 `count1` 和 `count2` 变相等。如果不相等，重要的是要告诉调度器去做别的工作。否则在你只有一个核的情况下，这个 goroutine 永远不会让其他 goroutine 干活，for 循环会一直空转。

Rabenstein 写了个单元测试把这件事做了一百万次，结果发现代码在*大多数*情况下是对的——这还不够好。

他说这个 bug 很好地说明了逐步调试在这里完全没用，因为这是并发问题。

问题在哪？左右两部分随时可能互相打断。不幸路径的起点是：observe 方法执行到一半（`count1` 已经自增、`count2` 还没自增）时被打断。此时接下来发生的是：write 方法一直执行到原子地把 `count1` 读进 `c1` 变量。observe 方法还在操作的那份计数现在被判为冷的，而 write 方法预期要等 observe 方法结束。

从这时起，有两种可能的走向：

一种情形是，observe 方法剩余的代码先执行完毕，write 才继续。那么 write 方法剩下的部分看到的不是旧的 `count1` 值，而是新的 `count2` 值。后者已经自增、前者没有，于是 write 里的 `for` 循环将永远空转。

另一种走向更糟：这里 observe 方法只执行了下一行（自增 `count1`）。然后两个方法恰好并发执行，write 的 `for` 循环在 observe 终止前就进入了。`for` 循环会立即退出，因为旧的 `count1` 值等于当前的 `count2` 值。于是 write 方法开始读冷的计数，而 observe 方法还在改它——正是你想避免的事！

> 💡 **译注**：这两个失败模式值得记住，因为它们不是「概率极小的竞态」，而是设计缺陷：用两个独立变量表示「有没有人在写」这个二元状态，本质上是在用非原子的方式模拟一个原子的标志位。只要读的一方观察到的是「两个变量各自的最新值」而不是「同一时刻的一致快照」，判断就一定会出错。所以下一版把状态压进同一个字（word），让判断和自增变成同一次 atomic 操作——不是把窗口关小，而是把窗口彻底删掉。

## 更多尝试

关于下一次尝试，Rabenstein 指出：你没法原子地自增两个数，但你*可以*把两个数放进一个整数里。

「63 位应该够任何人用了，」他解释说。你可以用 uint64 最低的 63 位放 observation 计数，用最高位当 hot counts struct 的下标。

（注：他一开始用最低位做标记，但[在 GitHub 的一个 PR](https://github.com/prometheus/client_golang/pull/536) 里，@pascaldekloe 指出用最高位要简单得多。）

这里的 `countAndHotIdx` 是新的。把两样东西放进一个变量，然后就能对它做 atomic 操作。

这是修改后的 observe。你把这个 `countAndHotIdx` 自增一，既自增了 observation 计数（最低 63 位），又保持最高位不变；同时你读出 `countAndHotIdx` 的新值。把这个值右移 63 位，就知道哪份是热计数。

原先在 `count1` 里的东西现在在 `countAndHotIdx` 的最低 63 位里，而 `count2` 现在干脆又叫回 `count`。它在 observe 方法的最后一行自增。

这样一来，你就能在**一次** atomic 操作里读一个数（一个非常小的数，即表示热计数下标的那一位）并自增另一个数（剩下的 63 位）。

接下来，write 方法也要改。

首先你自增 `countAndHotIdx`，Rabenstein 解释说，不是简单加一，而是加 1 左移 63 位。这样自增的是 `countAndHotIdx` 的最高位。同时你再读出它的新值，其中最低 63 位就是你的计数。最高位告诉你交换之后哪份是热计数、哪份是冷计数。

然后你等待冷计数里的计数等于你从 `countAndHotIdx` 读到的计数。

这样行得通吗？

行得通！在他的单元测试里做了一百万次，能用；在实践中也能用。

除了不能用的时候。过了一阵，又有人提了个 issue……

## 找到 bug

这个 bug 只在 32 位平台上暴露。这和 atomic 包的一个已知问题有关。「即使是在 32 位平台上，你以原子方式操作的变量也必须 64 位对齐，」他解释说。

他以为自己已经做对了，因为他有意把所有会被原子操作的东西都放在 struct 开头。但不知怎么就是不生效。

他下一步是深入细节，搞清楚内存里到底是怎么布局的。

这里有 counts——`sumBits uint64` 和 `count uint64`——以及给 buckets 用的 slice。但一个 Go slice 内部长什么样？它由三样东西组成：指向底层数组的指针，以及两个整数——一个长度、一个容量。这些都是 64 位大小。「所以一切都对齐得很好，」他指出。

在 32 位平台上就是这样了。「不幸的是，这里指针是 32 位的，长度和容量的整数也是 32 位的，」他说。「一个 slice 里有三样东西，每个 32 位宽，而三是奇数。结果第二个 slice 就对齐歪了。」

## 问题解决

Rabenstein 怎么修的？他本可以插一个 padding 字段，但觉得不够健壮。

于是他做了一个很小的改动：「你只要把两个 `histogramCounts` 组成的数组变成两个指向 `histogramCounts` 的指针组成的数组，因为这样 `histogramCounts` 就分配在堆上，自动 64 位对齐了。」

他说性能会略降一点点，但更安全。

他的最终代码——带大量行内注释——贴在[这里](https://github.com/prometheus/client_golang/blob/master/prometheus/histogram.go)。

「再说一次，别太自作聪明，」他总结道。「没有特别理由，不要在家里尝试这个。」

---

## 总结

- **hot/cold 双缓冲是「不给读加锁」的通用套路**：写侧只改一份，读侧靠切换下标取得快照，代价是读必须等旧的那份静默——语义上相当于一次极短的「准 STW」。
- **用多个变量表达一个状态，必然有窗口**：`count1`/`count2` 的 cool-down 方案的两个失败模式都源于此；把状态和计数压进同一个 uint64（63+1 位）后，判断与自增变成一次 atomic 操作，窗口才真正消失。
- **atomic 不等于免费**：它只保证单次操作原子，顺序还得靠内存模型；用两个 atomic 拼一个复合操作时，正确性必须自己论证，不能靠「概率很低」。
- **32 位平台是暗坑**：64 位 atomic 操作要求 8 字节对齐，而 slice 头在 32 位下是 3 个 4 字节字段，会让后续字段错位；修法不是加 padding，而是把对象挪到堆上（存指针），让分配器保证对齐。
- **这段代码不该被复制**：作者本人两次劝退——它解决的问题（每请求自增三个数 + 15 秒一次读取）很特殊，普通场景用 mutex 更划算。
