# 提升 Grafana Mimir 的查询性能：我们为什么从 store-gateway 中去掉了 mmap

> 原文标题：Improving query performance in Grafana Mimir: Why we dropped mmap from the store-gateway
> 原文链接：https://grafana.com/blog/improving-query-performance-in-grafana-mimir-why-we-dropped-mmap-from-the-store-gateway/
> 发布日期：2023-07-18

---


## 核心要点

- （block 是时间序列的存储单元；2 小时、6 小时或 24 小时窗口内的大量时间序列会被压缩在一起，存放在单个 block 中
- 3. 不再为每一个标签名新建字符串实例
- 更好的是，这个改动现在已在开源 Mimir 中可用，并从 v2.7 起默认启用，所以每个人都能享受到这项改进
- 1. 带缓冲的 I/O（Buffered I/O）
- 2. 为每个 index-header 池化文件句柄

## 导读

近几个月来，我们一直在改进 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 的性能——那是用于长期存储指标的开源、水平可扩展、高可用的多租户 TSDB。在之前的一篇博客中，Mimir 工程师 Dimitar Dimitrov 与 Marco Pracucci 介绍了 [store-gateway](https://grafana.com/blog/2023/07/06/breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors/?pg=blog&plcmt=body-txt)——Mimir 中一个专用服务，负责以优化的方式从对象存储取指标数据——他们详述了我们为把查询处理时的 OOM 错误降到最低所做的更新。（全文分 6 个小节展开。）

---

本文中，我想更深入地钻到 store-gateway 内部，聚焦 index-header（索引头）——它是我们保持查询性能的关键组件——以及我们近期修复的一个由 mmap 引起的性能与稳定性问题。这项优化基于我与 Nick Pillitteri 共同完成的工作，而它又建立在 Steve Simpson 早先的调查之上。

## 什么是 index-header？

index-header 是 Prometheus TSDB block 索引的一个子集，Mimir 用它来高效响应查询，而无需从对象存储下载整个 block。

Mimir 基于 [Prometheus](https://prometheus.io/)，因此沿用 Prometheus TSDB 格式来存储摄入的时间序列。Prometheus 被设计为在单节点、本地挂盘的环境下运行，而 Mimir 则利用 Amazon S3 或 Google Cloud Storage（GCS）这类对象存储，以远超单机所能承载的规模提供高性能。

考虑到对象存储在性能与成本上的不同特性，Mimir 在 Prometheus 存储格式的基础上做了增强，以在不把账单撑爆的前提下提供高性能。Mimir 与 Prometheus 不同的一个典型例子，就是为每个 block 使用 [index-header](https://grafana.com/docs/mimir/latest/references/architecture/binary-index-header/?pg=blog&plcmt=body-txt)。（block 是时间序列的存储单元；2 小时、6 小时或 24 小时窗口内的大量时间序列会被压缩在一起，存放在单个 block 中。）

index-header 只包含每个 TSDB block 索引的一部分——信息刚好够 store-gateway 判断某个 block 是否含有匹配查询的时间序列，以及如果含有，需要加载该 block 的哪些部分才能取到相关数据。这让 store-gateway 在响应查询时只需检索 block 的一个子集。block 可能有好几 GB 大，但大多数查询只需要 block 里几 KB 的数据。

（如果你对 Prometheus TSDB 想了解更多，我们同事 Ganesh Vernekar 写过[一个出色的系列](https://ganeshvernekar.com/blog/prometheus-tsdb-the-head-block/)，讲解它的内部机制以及它如何把数据存到磁盘上。）

> 💡 **译注**：**index-header 存在的理由，本质上是「跨广域网读索引太贵」**。把这件事拆开看会清楚很多：
>
> - 一个 Prometheus TSDB block 里除了数据（chunks）之外，还有一份完整的**倒排索引**——它记录每个标签名/值对应哪些序列、每个序列的标签集合、以及每个序列的 chunk 在文件中的位置。这份索引可能有几十上百 MB。
> - 在 Prometheus 里，索引就在本地磁盘，随机读的代价是微秒级；在 Mimir 里，索引在 S3 上，每次请求的代价是**几十毫秒加一次 API 调用费**。如果每次查询都要先下载整个索引再判断命中，网络和成本都无法接受。
> - index-header 的做法是：把索引里**判断「这个 block 有没有我要的序列」所需的最小信息**预先提取出来，存在 store-gateway 本地盘。它包含每个序列的标签集合，以及每个标签名/值到序列列表的映射（就是下文提到的 posting offset table）。
>
> 于是查询路径变成两段：先用本地的 index-header 做**候选筛选**（这一步不碰对象存储），确定命中了哪些序列、需要读 block 的哪些字节范围，然后才去对象存储做**少量精确读取**。这就是文中「block 有几 GB，查询只需几 KB」的来源。

## 什么是 mmap？

[mmap](https://en.wikipedia.org/wiki/Mmap) 是一个系统调用，它让应用能像访问普通内存一样访问一个文件。可以把它当作传统文件 I/O 的一个魔法替代品。

用传统文件 I/O 读文件时，应用为文件内容分配一些内存，然后指示操作系统把文件的一部分或全部读进那块内存。如果应用不想一次性把整个文件读进内存，它可以要求操作系统只加载文件的一部分，然后等应用读完第一部分后，再指示操作系统加载后面的部分。

相反，用 mmap 时，应用请求操作系统把文件映射进内存，操作系统返回一个内存地址，应用从这个地址就能读到文件。从应用的角度看，它此后就像读其他任何内存一样读那段内存。

在底层，操作系统负责管理文件内容在内存中的加载与卸载。每当应用尝试读取文件中当前尚未加载的一段，就会发生缺页（page fault），应用线程被暂停，操作系统把该文件所需的部分载入内存，然后恢复该线程的执行。操作系统还负责卸载近期未被读取的文件部分，让这部分内存可以作别的用途。

这种行为意味着，应用几乎可以把 mmap 后的文件当作缓存使用，由操作系统根据使用模式与其他启发式规则（比如系统内存压力）来决定每个文件有多少内容可以立即读取。而这也正是 Mimir 用 mmap 做的事：store-gateway 用 mmap 加载 index-header，然后让操作系统去管理它们。

## 油水不相溶：为什么 mmap 和 Go 走不到一起

作为 [Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=blog&plcmt=body-txt) 的一部分，我们运行着几十个 Mimir 集群。在这些集群中，我们看到有些实例上的 store-gateway 变慢、或对查询请求失去响应。这意味着我们的客户有时会遇到更慢的查询与错误——当他们依赖我们的技术栈去监控自己那些关键业务系统时，这可不是我们想要的。

还有几个其他症状似乎与这种延迟和错误率相对应。特别是，在这些问题出现前后，我们还看到 index-header 加载活动增加，以及实例健康检查超时。这些健康检查非常简单：Kubernetes 对 store-gateway 实例的 `/ready` 发起一个 HTTP GET 请求，store-gateway 返回 HTTP 200。store-gateway 一旦启动完成，响应应该是近乎瞬时的，然而它们却要花超过一秒。

换句话说，在整个 store-gateway 进程里，凡是 index-header 加载活动较多的时期，进程似乎都在卡住。

我们认为这源于用 mmap 加载 index-header，而 Steve Simpson 通过一个精巧的小测试证明了这一点——他用一个 [FUSE](https://en.wikipedia.org/wiki/Filesystem_in_Userspace) 文件系统来加载 index-header，人为给 I/O 操作引入延迟。

为什么用 mmap 会导致整个进程卡住？如果一个 goroutine 发起普通的文件 I/O 系统调用，Go 的调度器会暂停这个 goroutine，等待操作系统完成该系统调用，同时用底层那个操作系统线程去运行另一个 goroutine。系统调用完成后，Go 的调度器再恢复原来的 goroutine。

然而，当一个 goroutine 访问需要从磁盘加载的 mmap 内存时，会发生缺页，底层线程被阻塞，直到所需数据从磁盘加载完成。**在 Go 调度器看来，这个 goroutine 是「忙」的**，因此在操作系统加载数据期间，服务该 goroutine 的底层线程无法用来推进其他 goroutine。一个 Go 进程使用的线程数量是有限的，所以如果多个 goroutine 同时触发缺页，它们可能耗尽所有可用线程，让进程看起来完全停滞。

我发现下面这张图有助于理解 Go 中普通 I/O 与 mmap 的差异：

```
普通文件 I/O：阻塞点对调度器可见，线程可被复用
  Goroutine A ──read()──▶ 进入系统调用
                           │
        Go 调度器：A 已让出，M 空闲 ──▶ 交给 Goroutine B 继续跑
                           │
                           ▼
                   内核把数据拷到用户缓冲区
                           │
        Goroutine A 恢复执行 ◀── 调度器重新安排

mmap：阻塞点对调度器不可见，线程被悄悄占死
  Goroutine A ──读 mmap 地址──▶ 触发缺页
                                 │
        Go 调度器：A 看起来仍在运行（没有任何让出动作！）
                                 │
                                 ▼
              M（OS 线程）被内核阻塞等磁盘，无法服务别的 goroutine
                                 │
             若 N 个 goroutine 同时缺页 ──▶ 耗尽 M ──▶ 进程停滞

  根因：read() 是「显式阻塞点」，调度器知道可以让出；
        缺页是「隐式阻塞点」，调度器完全看不见。
```

## 解决方案：再见，mmap

那么，我们怎么解决这个问题？答案在概念上直截了当——把 mmap 的用法换成普通的文件 I/O 操作——但真正实现起来要复杂得多。

除了修改一些严重依赖 mmap 魔法行为的复杂代码，我们还需要经过多轮优化，才能达到与 mmap 相近的性能水平，因为我们已经不能再依赖操作系统把近期用过的 index-header 缓存在内存里了。

有三项优化影响特别大：

1. **带缓冲的 I/O（Buffered I/O）**。index-header 的每个字段都相当小，所以为每个字段单独发起读调用会慢得不可接受。用带缓冲的 I/O 意味着我们在内存里缓冲文件中更长的一段，从该缓冲区读取各个字段，用尽后再补充缓冲区，从而显著减少读调用的次数。
2. **为每个 index-header 池化文件句柄**。index-header 首次加载时，我们只把头部的一个子集载入内存，因为把每个 block 的完整头部都留在内存里会占用大量内存。之后有查询命中该 block 时，我们用这个预加载的子集定位头部中需要读取的相应区段，然后从磁盘读取它们。然而我们发现，看似简单的「打开文件用于读取」这个动作其实相当慢。为每个 index-header 引入一个文件句柄池之后，我们不再需要每次都执行昂贵的 open 操作，而只需在文件中 seek 到合适的位置，然后开始读取。
3. **不再为每一个标签名新建字符串实例**。index-header 的一部分——posting offset table（倒排偏移表）——包含 block 中每一对标签名与标签值，以及一个指向「拥有该名/值对的所有序列」列表的引用。这张表先按名字排序、再按值排序，所以同名但值不同的所有名/值对会紧挨着排在一起。在我们最初的实现里，我们只是逐个读取名字和值，为每一对实例化一个字符串。然而这意味着同一个名字可能被创建成几十个不同的字符串，增加了内存消耗。当我们修改 index-header 读取器，让它复用已有的名字字符串之后（得益于 Golang 编译器的[这项优化](https://github.com/golang/go/commit/69cd91a5981c49eaaa59b33196bdb5586c18d289)），我们看到内存占用显著下降，CPU 占用也因不必要的字符串带来的 GC 压力减少而下降。

> 💡 **译注**：第 3 点值得多解释一句，因为它是个很容易被忽略的 Go 性能陷阱。表中「同名」的项是**连续排列**的（先按名字排序），所以完全可以只比一次名字、然后让后面几十个值共享同一个字符串头，而不必每行都做一次从字节切片到字符串的转换。在 Go 里，`string(b)` 这类转换**会分配新内存并复制**，在热路径上循环执行几十万次，就变成了持续的分配与随之而来的 GC 开销。这正是文中说「减少 GC 压力」的含义——问题不只是那几十 MB 内存本身，而是 GC 为了回收它们要反复扫描。
>
> 另外第 1、2 点其实揭示了一个常被忽略的事实：**去掉 mmap 之后，原本由操作系统免费提供的两样东西需要自己实现**——页缓存（用应用层缓冲替代）和「快速打开已打开的文件」（用文件句柄池替代）。这也是从 mmap 迁移到普通 I/O 时最常见的两个坑。

## 影响：健康检查不再超时

我们已经在不使用 mmap 的情况下运行 store-gateway 将近六个月，配合[我们近期做的其他改进](https://grafana.com/blog/2023/07/06/breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors/?pg=blog&plcmt=body-txt)，它们的观感性能与稳定性都有了显著提升。

我前面提到我们看到的健康检查超时数量相当可观。部署这个改动之后，我们看到健康检查超时基本消失了。例如，我们为每个 Grafana Cloud Metrics 集群运行三个可用区的 store-gateway，下面这张图展示了某个集群在禁用 mmap 之前与之后，各个可用区的健康检查超时速率：

```
每个 Grafana Cloud Metrics 集群 = 3 个可用区的 store-gateway

        ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
        │   zone-a     │  │   zone-b     │  │   zone-c     │
        │ store-gateway│  │ store-gateway│  │ store-gateway│
        └──────┬───────┘  └──────┬───────┘  └──────┬───────┘
               │                 │                 │
               └─────────────────┴─────────────────┘
                                 │
        禁 mmap 之前：三条曲线都持续有超时尖峰（> 1s 才回 200）
        禁 mmap 之后：三条曲线基本归零

  为什么三个区一起看：如果只有某一个区超时，那要怀疑该区的
  节点/网络；三个区同时超时，才指向 store-gateway 自身的进程级问题。
```

更好的是，这个改动现在已在开源 Mimir 中可用，并从 v2.7 起默认启用，所以每个人都能享受到这项改进。如果你有兴趣看这些改动背后的代码，请查看[这个 GitHub issue](https://github.com/grafana/mimir/issues/3465)里链接的各个 PR。

## Grafana Mimir 的下一步

除了从 store-gateway 中移除 mmap 之外，我们还[优化了 store-gateway](https://grafana.com/blog/2023/07/06/breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors/?pg=blog&plcmt=body-txt)，通过从对象存储渐进读取数据、并经由流式传输更高效地发给 querier，消除了 OOM 错误。

在未来的文章中，我们会覆盖 Mimir 的其他改进，包括 querier 如何利用流式传输，以及 store-gateway 中引入的一项优化——以更低的 CPU 与内存占用找出匹配标签匹配器的序列。

想了解更多 Grafana Mimir，请查看我们的免费网络研讨会「[Grafana Mimir 入门：可扩展到 10 亿指标及以上的开源时序数据库](https://grafana.com/go/webinar/intro-to-grafana-mimir/?pg=blog&plcmt=body-txt)」以及 [Grafana Mimir 文档](https://grafana.com/docs/mimir/latest/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与仪表盘的最简单方式。我们近期为慷慨的永久免费额度新增了特性，包括三个用户可使用全部企业级插件。而且有适合各种使用场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- （block 是时间序列的存储单元；2 小时、6 小时或 24 小时窗口内的大量时间序列会被压缩在一起，存放在单个 block 中
- 3. 不再为每一个标签名新建字符串实例
- 更好的是，这个改动现在已在开源 Mimir 中可用，并从 v2.7 起默认启用，所以每个人都能享受到这项改进

**行文脉络**

- 什么是 index-header？
- 什么是 mmap？
- 油水不相溶：为什么 mmap 和 Go 走不到一起
- 解决方案：再见，mmap
- 影响：健康检查不再超时
- Grafana Mimir 的下一步

*（本段由正文结构与核心要点自动整理。）*
