# 为 Intel 超高核心数处理器优化 ClickHouse

> 原文标题：Optimizing ClickHouse for Intel's ultra-high core count processors
> 原文链接：https://clickhouse.com/blog/optimizing-clickhouse-intel-high-core-count-cpu
> 发布日期：2025-09-06

---

## 核心要点

- Intel 上海的性能优化团队用三年时间，系统性地分析了 **全部 43 个 ClickBench 查询**在 2×240 vCPU Granite Rapids 等超高核心数平台上的表现，找到五类瓶颈并把优化全部合入 ClickHouse 主干。
- 单项优化常常让个别查询提速数倍，最高 **10 倍**；43 个查询的几何平均每次优化提升 **2%–10%**，其中 Q29 提速 11.5 倍、Q5 提升 264%。
- 第一类瓶颈是**锁竞争**：N 个线程抢同一把锁，等待周期按 N² 增长；查询条件缓存（query condition cache）改用双重检查加原子读后，`native_queued_spin_lock_slowpath` 的 CPU 占比从 **76% 降到 1%**，Q10/Q11 分别提升 85% 和 89%。
- 第二类瓶颈是**内存管理**：jemalloc 的 `lg_extent_max_active_fit` 默认 6（只复用不大于请求 64 倍的内存块），调到 8（256 倍）正好匹配 ClickHouse 双层哈希表的 256 个桶，Q35 提速 **96.1%**、常驻内存降 45.4%、缺页降 71%。
- 第三类瓶颈是**并行度**：哈希表合并前的「单层转双层」原来是串行步骤，改成并行后 Q5 提速 **264%**，24 个查询提升超过 5%，整体几何平均 +7.4%。
- 第四、五类是 **SIMD 算法优化**（字符串搜索同时比较前两个字符，Q20 提速 35%）和**伪共享**（ProfileEvents 计数器按 64 字节缓存行对齐，Q3 提升 27.4%，且核数越多收益越大）。

## 导读

这是一篇少见的、把「数据库为什么在几百核的机器上跑不满」讲清楚的长文。作者没有停在「加线程就更快」的直觉上，而是逐个定位那些**随核数增长而线性乃至超线性恶化**的串行段：一把锁、一次类型转换、一条缓存行。每一节都给出了 profiling 的证据、PR 链接、优化前后的代码对照和量化收益。读完你会记住三条可以迁移到任何并发系统的结论：锁竞争是 N² 的，串行段在 Amdahl 定律下极其致命，而伪共享会把一次计数器自增变成跨核同步灾难。文中还顺带说明了内存分配器参数与数据结构形态之间的隐式耦合——这一点在自建服务里同样值得警惕。

---

> 本文是来自 Intel 上海性能优化工程师 Jiebin Sun、Zhiguo Zhou、Wangyang Guo 和 Tianyou Li 的客座文章。

Intel 最新几代处理器把单台服务器的核心数推到了前所未有的水平——从 Granite Rapids 每路 128 个 P-core，到 Sierra Forest 每路 288 个 E-core，未来路线图的目标是每路 200 核以上。在多路系统上这些数字还要翻倍，这样的服务器可能有 400 核甚至更多。「更多核，而不是更快核」这一范式转变源于物理限制。自 2000 年代中期 Dennard 缩放终结以来，功耗密度问题让单线程性能越来越难以继续提升。

对 ClickHouse 这样的分析型数据库来说，超高的核心数既意味着巨大机会，也是复杂挑战。更多核理论上意味着更强的并行处理能力，但大多数数据库都难以充分利用这些硬件。锁竞争、缓存一致性、非一致内存访问（NUMA）、内存带宽和协调开销这些并行处理的瓶颈，随着核心数增加会显著恶化。

## 为超高核心数做优化

过去三年里，我把职业生涯的一部分投入到理解和优化 ClickHouse 在 Intel Xeon 超高核心数处理器上的扩展性。我的工作聚焦于使用各种 profiling 与分析工具——包括 perf、emon 和 Intel VTune——在超高核心数服务器上系统性地分析全部 43 个 ClickBench 查询，定位瓶颈，并据此优化 ClickHouse。

结果令人兴奋：单项优化通常能为个别查询带来数倍加速，某些情况下高达 10 倍。全部 43 个 ClickBench 查询的几何平均在每次优化后稳定提升 2% 到 10%。这些结果表明，ClickHouse 完全可以在超高核心数系统上扩展得很好。

## 核心扩展的挑战

除了单线程性能之外，要在超高核心数系统上优化性能，必须解决几个关键挑战。

1. **缓存一致性开销**：缓存行的来回传递会消耗 CPU 周期。
2. **锁竞争**：对于哪怕只占整体代码 1% 的串行段，Amdahl 定律都会变得非常残酷。
3. **内存带宽**：对数据密集型系统来说，有效利用内存带宽是一个持久挑战。恰当的内存复用、管理和缓存变得至关重要。
4. **线程协调**：同步线程的代价随线程数超线性增长。
5. **NUMA 效应**：多路系统上，访问本地内存与远程内存的延迟和带宽不同。

本文总结我们在超高核心数服务器上对 ClickHouse 所做的优化。它们全部已合入主干代码，如今正在为全球各地 ClickHouse 部署的查询加速。

**硬件环境**：我们的工作是在 Intel 最新几代平台上完成的，包括 2×80 vCPU 的 Ice Lake（ICX）、2×128 vCPU 的 Sapphire Rapids（SPR）、1×288 vCPU 的 Sierra Forest（SRF），以及 2×240 vCPU 的 Granite Rapids（GNR）。除不支持 SMT 的 SRF 之外都启用了 SMT（超线程），并采用高内存带宽配置。

**软件环境**：我们使用 perf、Intel VTune、pipeline 可视化以及其他自研的 profiling 基础设施。

## 五个优化方向

通过系统性地分析 ClickHouse 在超高核心数系统上的性能，我识别出五个有较大优化潜力的方向。每个方向针对扩展性的不同侧面，合起来构成一套释放超高核心数系统全部潜力的完整方法。

我的旅程从最基础的挑战开始：锁竞争。

## 瓶颈 1：锁竞争

根据排队论，如果 N 个线程竞争同一把锁，消耗的周期按平方增长（N²）。例如从 8 核到 80 核，锁等待时间会增加 (80/8)² = 100 倍。此外，互斥锁本身的缓存一致性流量随核心数线性增长，上下文切换的开销又会加剧问题。在这种环境下，每一把互斥锁都是潜在的扩展障碍，看似无害的同步模式就能让整个系统跪倒。

关键洞察是：解决锁竞争不只是拿掉锁，而是要从更根本的层面重新思考线程如何协调、如何共享状态。这需要一个多管齐下的方法：缩短临界区、用更细粒度的同步原语替代互斥锁，某些情况下干脆彻底消除共享状态。

### 优化 1.1：查询条件缓存（[PR #80247](https://github.com/ClickHouse/ClickHouse/pull/80247)）

在解决了 jemalloc 缺页问题（下面详述的一项优化）之后，一个新的热点出现在 `native_queued_spin_lock_slowpath`，它消耗了 76% 的 CPU 时间。在 2×240 vCPU 系统上，这个函数是从 `QueryConditionCache::write` 调用的。

**什么是查询条件缓存？**

[ClickHouse 的查询条件缓存](https://clickhouse.com/docs/operations/query-condition-cache)存储 WHERE 过滤条件的结果，让数据库能跳过无关数据。在每个 SELECT 查询里，多个线程会依据不同标准检查缓存条目是否需要更新：

- 过滤条件的哈希（作为缓存键）
- 读取的 mark 区间
- 当前读取的 part 是否有最后一个 mark

查询条件缓存是读多写少的，也就是读操作远多于写操作，但最初的实现对全部操作都用了独占锁。

**在读密集型负载中缩短临界路径**

这项优化说明了缩短持锁时间的重要性，尤其是在读密集型代码里的写锁。

单个查询内就有 240 个线程时，原来的代码制造了一场完美的风暴：

1. **不必要的写锁**：所有线程都获取独占锁，即使它们只是读取缓存条目。
2. **过长的临界区**：昂贵的缓存条目更新在独占锁内部执行。
3. **重复劳动**：多个线程可能对同一条缓存条目重复更新多次。

我们的优化使用[双重检查锁](https://en.wikipedia.org/wiki/Double-checked_locking)加原子操作来解决这些瓶颈：

1. 代码先用原子读检查（不加锁），或者在需要更新时用共享锁检查（快路径）。
2. 接着，在拿到独占锁之后立即再检查一次是否确实需要更新（慢路径）——期间可能有别的线程已经完成了同样的更新。

**实现**

基于 [PR #80247](https://github.com/ClickHouse/ClickHouse/pull/80247/files)，这项优化引入了一条快路径，在获取昂贵的写锁之前先检查是否真的需要更新。

```c
/// 原始代码
void updateCache(mark_ranges, has_final_mark)
{
    acquire_exclusive_lock(cache_mutex);  /// 240 个线程在这里排队！

    /// 总是更新 mark，即使已经处于期望状态
    for (const auto & range : mark_ranges)
        set_marks_to_false(range.begin, range.end);

    if (has_final_mark):
        set_final_mark_to_false();

    release_lock(cache_mutex);
}
```

```c
/// 优化后的代码
void updateCache(mark_ranges, has_final_mark)
{
    /// 快路径：用廉价的共享锁检查是否需要更新
    acquire_shared_lock(cache_mutex);  /// 多个线程可以同时读

    need_update = false;
    for (const auto & range : mark_ranges)
    {
        if (any_marks_are_true(range.begin, range.end))
        {
            need_update = true;
            break;
        }
    }

    if (has_final_mark && final_mark_is_true())
        need_update = true;

    release_shared_lock(cache_mutex);

    if (!need_update)
        return;  /// 提前返回 —— 不需要那把昂贵的锁！

    /// 慢路径：确实需要更新，获取独占锁
    acquire_exclusive_lock(cache_mutex);

    /// 双重检查：拿到锁后确认仍然需要更新
    need_update = false;
    for (const auto & range : mark_ranges)
    {
        if (any_marks_are_true(range.begin, range.end))
        {
            need_update = true;
            break;
        }
    }

    if (has_final_mark && final_mark_is_true())
        need_update = true;

    if (need_update)
    {
        // 仅在仍然需要时执行真正的更新
        for (const auto & range : mark_ranges)
            set_marks_to_false(range.begin, range.end);

        if (has_final_mark)
            set_final_mark_to_false();
    }

    release_lock(cache_mutex);
}
```

**性能影响**

优化后的代码带来了可观的性能改善：

- `native_queued_spin_lock_slowpath` 消耗的 CPU 周期从 76% 降到 1%
- ClickBench 查询 Q10 和 Q11 的 QPS 分别提升 85% 和 89%
- 全部 ClickBench 查询的几何平均提升 8.1%

> 💡 **译注**：为什么快路径里用共享锁读、而不是完全无锁？因为这里要检查的是「mark 是否还是 true」这类跨多个区间的复合条件，用一个原子的读无法一次性拿到一致的快照。共享锁允许多个读者并发进入，代价远低于独占锁，同时保证读到的是某个一致状态。真正昂贵的写只在确实需要时才发生——这正是「读多写少」结构应有的形状。还要注意慢路径里的「双重检查」不是为了性能，而是正确性：两个线程可能同时通过快路径检查，只有一个应该在拿到锁后真正执行更新。

### 优化 1.2：线程本地定时器 ID（[PR #48778](https://github.com/ClickHouse/ClickHouse/pull/48778)）

ClickHouse 的查询 profiler 会频繁创建和删除一个全局的 `timer_id` 变量，在查询 profiling 期间造成锁竞争。

**查询 profiler 的定时器用法**

ClickHouse 的查询 profiler 使用 POSIX 定时器按固定间隔采样线程栈来做性能分析。最初的实现：

- 在 profiling 期间频繁创建和删除 `timer_id`；
- 所有读写该定时器的操作都需要全局同步。

使用需要加锁保护的共享数据结构带来了显著开销。

**用线程本地存储消除全局状态**

这里我们通过线程本地存储消除了锁竞争，不再需要共享状态。现在每个线程都有自己的 `timer_id`。这避免了共享状态和线程同步开销。要更新定时器不再需要获取锁。

**技术方案**

```c
/// 原始代码
class QueryProfiler
{
    static global_mutex timer_management_lock

    void startProfiling()
    {
        timer_id = create_new_timer();  /// 昂贵的系统调用

        acquire_exclusive_lock(timer_management_lock);  /// 全局锁！
        update_shared_timer_state(timer_id);  /// 修改共享状态
        release_lock(timer_management_lock);
    }

    void stopProfiling()
    {
        acquire_exclusive_lock(timer_management_lock);
        cleanup_shared_timer_state(timer_id);
        release_lock(timer_management_lock);

        delete_timer(timer_id);
    }
}
```

```c
/// 优化后的代码
class QueryProfiler
{
    static thread_local timer_id per_thread_timer;
    static thread_local boolean timer_initialized;

    void startProfiling()
    {
        if (!timer_initialized)
        {
            per_thread_timer = create_new_timer();  /// 每个线程仅一次
            timer_initialized = true;
        }

        /// 复用已有定时器 —— 不加锁、不做系统调用！
        enable_timer(per_thread_timer);
    }

    void stopProfiling()
    {
        /// 只是禁用定时器 —— 不删除、不加锁！
        disable_timer(per_thread_timer);
    }
}
```

**性能影响**

新实现有以下优势：

- 把与定时器相关的锁竞争热点从 profiling 轨迹中彻底消除
- 通过复用减少了定时器创建/删除的系统调用
- 让超高核心数服务器上的 profiling 更具扩展性

线程本地存储可以通过去掉共享状态来消除锁竞争。如果每个线程维护自己的状态，全局同步就没有必要了。

## 瓶颈 2：内存管理

超高核心数系统上的内存优化与单线程内存管理差别很大。内存分配器本身会成为竞争点，内存带宽被更多核心分摊，而那些在小系统上工作良好的分配模式在规模上会引发连锁的性能问题。留意分配了多少内存、以及内存如何被使用，至关重要。

这一类优化涉及分配器的行为、降低内存带宽压力，有时还要彻底重新设计算法以消除内存密集的操作。

### 优化 2.1：jemalloc 内存复用优化（[PR #80245](https://github.com/ClickHouse/ClickHouse/pull/80245)）

这项优化的动机是我们在超高核心数系统上观察到的某些聚合查询的高缺页率和过高的常驻内存占用。

**理解 ClickHouse 中的两级哈希表**

ClickHouse 的聚合会根据数据类型、数据分布和数据规模使用不同的哈希表。大型聚合状态保存在临时哈希表中。

- **第一级**由 256 个静态桶组成，每个桶指向一个第二级哈希表。
- **第二级**哈希表彼此独立增长。

**两级哈希表的内存复用**

聚合查询结束时，该查询用过的所有哈希表都会被释放。特别是 256 个子哈希表被释放，其内存被合并成更大的空闲内存块。

遗憾的是，jemalloc（ClickHouse 的内存分配器）使这些合并后的内存块无法被将来更小的分配复用。原因是在默认配置下，只有比请求尺寸大不超过 64 倍的内存块才会被复用。这个问题在 jemalloc 里很隐蔽，但在超高核心数系统上极其关键。

根据 [jemalloc issue #2842](https://github.com/jemalloc/jemalloc/pull/2842)，我们注意到 jemalloc 对两级哈希表中常见的不规则尺寸分配，其内存复用存在一个根本性问题：

1. **extent 管理问题**：大块分配被释放时，jemalloc 无法高效追踪和复用这些内存 extent。
2. **size class 碎片化**：内存被困在与未来分配模式不匹配的 size class 中。
3. **元数据开销**：过多的元数据结构阻止了高效的内存合并。
4. **缺页放大**：新的分配触发缺页，而不是复用已提交的现存页。

我们定位到 jemalloc 的 `lg_extent_max_active_fit` 参数是根因——它对 ClickHouse 的分配模式来说过于严格。

我们把修复提交到了 [jemalloc PR #2842](https://github.com/jemalloc/jemalloc/pull/2842)，但 jemalloc 很长一段时间没有新的稳定版本。幸运的是，我们可以在编译期通过 jemalloc 的配置参数解决这个问题。

基于 ClickHouse [PR #80245](https://github.com/ClickHouse/ClickHouse/pull/80245)，修复的办法是调整 jemalloc 的配置参数：

```c
/// 原始 jemalloc 配置
JEMALLOC_CONFIG_MALLOC_CONF = "oversize_threshold:0,muzzy_decay_ms:0,dirty_decay_ms:5000"
/// lg_extent_max_active_fit 默认为 6，意味着可复用的内存 extent
/// 最大不超过请求分配尺寸的 64 倍
```

```c
/// 优化后的 jemalloc 配置
JEMALLOC_CONFIG_MALLOC_CONF = "oversize_threshold:0,muzzy_decay_ms:0,dirty_decay_ms:5000,lg_extent_max_active_fit:8"
/// lg_extent_max_active_fit 设为 8。
/// 这允许复用不超过请求分配尺寸 256 倍的 extent
/// （2^8 = 256 倍，默认是 2^6 = 64 倍）。
/// 256 倍这个上限正好匹配 ClickHouse 两级哈希表的结构（256 个桶）。
/// 这让合并后的哈希表内存块能被高效复用。
```

**性能影响**

优化带来的改善：

- ClickBench 查询 Q35 的性能提升 96.1%，
- 同一查询的内存占用（VmRSS，常驻内存）和缺页分别下降 45.4% 和 71%。

内存分配器的行为可能对超高核心数系统产生巨大影响。

### 优化 2.2：用 AST 查询改写降低内存（[PR #57853](https://github.com/ClickHouse/ClickHouse/pull/57853)）

ClickBench 查询 Q29 是内存密集型的，瓶颈在于 `sum(column + literal)` 这类冗余计算带来的过量内存访问。

**理解内存瓶颈**

ClickBench 查询 Q29 包含多个带字面量的 sum 表达式：

```sql
SELECT SUM(ResolutionWidth), SUM(ResolutionWidth + 1), SUM(ResolutionWidth + 2),
       SUM(ResolutionWidth + 3), SUM(ResolutionWidth + 4), SUM(ResolutionWidth + 5),
       SUM(ResolutionWidth + 6), SUM(ResolutionWidth + 7), SUM(ResolutionWidth + 8),
       SUM(ResolutionWidth + 9), SUM(ResolutionWidth + 10), SUM(ResolutionWidth + 11),
       SUM(ResolutionWidth + 12), SUM(ResolutionWidth + 13), SUM(ResolutionWidth + 14),
       SUM(ResolutionWidth + 15), SUM(ResolutionWidth + 16), SUM(ResolutionWidth + 17),
       SUM(ResolutionWidth + 18), SUM(ResolutionWidth + 19), SUM(ResolutionWidth + 20),
       -- ... 一直延续到 SUM(ResolutionWidth + 89)
FROM hits;
```

原来的查询执行方式：

1. **加载列**：从存储中把 “ResolutionWidth” 读一次，
2. **计算表达式**：90 次，产生 90 个临时列（每个表达式一个），
3. **求和**：在每个计算出的列上分别做 90 次聚合。

创建 90 个临时列并执行 90 次冗余聚合，显然会造成巨大的内存压力。

**面向内存效率的前端查询优化**

这项优化展示了更好的优化器规则如何通过消除冗余计算来降低内存压力。关键洞察是：许多分析查询里包含可以代数化简的模式。

这项优化识别出 `sum(column + literal)` 可以改写成 `sum(column) + count(column) * literal`。

**性能影响**

- 在 2×80 vCPU 系统上 ClickBench 查询 Q29 提速 11.5 倍。
- 全部 ClickBench 查询的几何平均整体提升 5.3%。

更聪明的查询计划可能比优化执行本身更有效。避免做工作，好过高效地做工作。

## 瓶颈 3：提高并行度

快速聚合是任何分析型数据库的核心承诺。从数据库的角度看，在多线程中并行聚合数据只是等式的一半。同样重要的是并行地合并局部结果。

ClickHouse 的聚合算子有两个阶段：第一阶段，每个线程并行处理自己那份数据，生成局部的、部分的结果。第二阶段，所有部分结果必须被合并。如果合并阶段没有恰当并行化，它就会成为瓶颈。更多线程反而会让问题更糟，因为要合并的部分结果变多了。

解决这个问题需要精心的算法设计、聪明的数据结构选择，以及对哈希表在不同负载模式下行为的深刻理解。目标是消除串行合并阶段，即使对最复杂的聚合查询也能实现线性扩展。

{{< figure src="/images/posts/clickhouse/blog-0725-optimizing-clickhouse-intel-high-core-count-cpu/01-flow.svg" caption="ClickHouse 聚合的两阶段：线程并行产生局部哈希表后必须合并，而合并前「单层转双层」的类型转换原为串行步骤，线程越多这一段占比越大。" >}}

### 优化 3.1：哈希表类型转换（[PR #50748](https://github.com/ClickHouse/ClickHouse/pull/50748)）

ClickBench 查询 Q5 在核心数从 80 增到 112 线程时出现严重的性能退化。我们的 pipeline 分析揭示出哈希表类型转换中存在串行处理。

**理解 ClickHouse 中的哈希表**

ClickHouse 为哈希聚合使用两种哈希表：

1. **单层哈希表**：一种扁平哈希表，适合（也就是更快用于）较小的数据集。
2. **双层哈希表**：一种带 256 个桶的层级哈希表。双层哈希表更适合大型数据集。

数据库根据处理数据的规模选择合适的哈希表类型：聚合过程中一旦单层哈希表达到某个阈值，就会自动转成双层哈希表。而合并不同类型哈希表的代码是串行的。

**串行瓶颈**

当合并来自不同线程的哈希表时：

- **单层哈希表**以两两配对的方式串行合并，例如 ht1 / ht2 → result，然后 result / ht3，以此类推。
- **双层哈希表**也是一个一个合并，但合并过程按桶并行化。

在单层/双层混合的情况下，单层哈希表必须先转成双层哈希表（这是一个串行过程）。完成之后，得到的双层哈希表才能并行合并。

对 Q5 来说，线程数从 80 增到 112 意味着每个线程处理的数据更少。80 线程时所有哈希表都是双层；112 线程时聚合最终落入混合场景：一些哈希表仍是单层，另一些变成了双层。这就造成了串行化——所有单层哈希表都必须先转成双层，并行合并才能开始。

要诊断这个问题，pipeline 可视化是关键工具。最明显的迹象是合并阶段的耗时随线程数增加而增加——这与应有的表现正好相反。

![核心数增加时的性能退化](https://clickhouse.com/uploads/intel_img_1_1481af3982.png)

*核心数增加时的性能退化*

![pipeline 可视化（max_threads=80），合并阶段尚属合理](https://clickhouse.com/uploads/intel_img_2_d019431938.png)

*Pipeline 可视化（max_threads=80）——合并阶段尚属合理*

![pipeline 可视化（max_threads=112），合并阶段耗时增至 3.2 倍](https://clickhouse.com/uploads/intel_img_3_b28b847281.png)

*Pipeline 可视化（max_threads=112）——合并阶段耗时增至 3.2 倍*

我们的优化把转换阶段并行化：不再逐个（串行地）把所有单层哈希表转成双层，而是并行转换。由于每个哈希表都能独立转换，这就消除了串行瓶颈。

```c
/// 原始代码
void mergeHashTable(left_table, right_table)
{
    if (left_table.is_single_level() && right_table.is_two_level())
        left_table.convert_to_two_level();  /// 串行转换阻塞了线程

    /// 现在合并
    merge_sets(left_table, right_table);
}
```

```c
/// 优化后的代码
void mergeHashTableParallel(all_tables)
{
    /// 阶段一：并行转换
    parallel_tasks = [];
    for (const auto & table : all_tables)
    {
        if (table.is_single_level())
        {
            /// 并行转换！
            task = create_parallel_task(table.convert_to_two_level());
            parallel_tasks.add(task);
        }
    }

    /// 等待所有转换完成
    wait_for_all_tasks(parallel_tasks);

    /// 阶段二：现在所有集合都是双层，可以高效合并了。
    for (const auto & pair : all_tables)
        merge_sets(pair.left_table, pair.right_table);
}
```

**性能影响**

性能提升不只体现在 Q5 上——这项优化让超高核心数系统上任何聚合密集的查询都能实现线性扩展。

![并行转换后的性能改善，Q5 提升 264%](https://clickhouse.com/uploads/intel_img_4_c4f403312b.png)

*并行转换后的性能改善——Q5 提升 264%*

- 在 2×112 vCPU 系统上 ClickBench 查询 Q5 提升 264%，
- 24 个查询提升超过 5%，
- 整体几何平均提升 7.4%

这项优化说明，扩展性不只是「让事情更并行」，而是要消除那些随并行度增长而变长的串行段。有时你需要在更深的层面重构算法，而不只是加线程。

### 优化 3.2：单层哈希表合并（[PR #52973](https://github.com/ClickHouse/ClickHouse/pull/52973)）

我们注意到，当所有哈希表都是单层时，性能同样不理想。

**把并行合并扩展到单层场景**

在 [PR #50748](https://github.com/ClickHouse/ClickHouse/pull/50748) 的基础上，这项优化认识到并行合并的收益并不限于混合哈希表。即使所有哈希表都是单层，只要总数据量足够大，并行合并也能提升性能。

挑战在于判断何时应该对单层哈希表并行合并：

- 数据集太小，并行化会带来额外开销。
- 数据集太大，并行化可能不够划算。

基于 [PR #52973](https://github.com/ClickHouse/ClickHouse/pull/52973/files) 的实现，这项优化为所有单层场景加上了并行合并：

```c
/// 之前：只对混合层级合并做并行化
void parallelizeMergePrepare(hash_tables)
{
    single_level_count = 0;

    for (const auto & hash_table : hash_tables)
        if hash_table.is_single_level():
            single_level_count++;

    /// 只有混合层级（部分单层、部分双层）时才转换
    if single_level_count > 0 and single_level_count < hash_tables.size():
        convert_to_two_level_parallel(hash_tables);
}
```

```c
/// 优化后的代码
void parallelizeMergePrepare(hash_tables):
{
    single_level_count = 0;
    all_single_hash_size = 0;

    for (const auto & hash_table : hash_tables)
        if (hash_table.is_single_level())
            single_level_count++

    /// 如果所有哈希表都是单层，计算总大小
    if (single_level_count == hash_tables.size())
        for (const auto & hash_table : hash_tables)
            all_single_hash_size += hash_table.size();

    /// 混合层级，或全部单层但平均尺寸超过阈值时转换
    if (single_level_count > 0 and single_level_count < hash_tables.size())
        ||
       (all_single_hash_size / hash_tables.size() > THRESHOLD)
        convert_to_two_level_parallel(hash_tables);
}
```

**性能影响**

- 单层合并场景的性能提升 235%
- 最优阈值通过系统性测试确定
- 小数据集上没有回退

### 优化 3.3：支持 key 的并行合并（[PR #68441](https://github.com/ClickHouse/ClickHouse/pull/68441)）

带大哈希表的 GROUP BY 操作原本是串行合并的。

**把并行化扩展到带 key 的聚合**

前两项优化（3.1 和 3.2）处理的是无 key 的合并——像 `COUNT(DISTINCT)` 这种简单哈希表操作。我们把同样的优化应用到带 key 的合并上：此时哈希表既含 key 也含需要合并的聚合值，也就是一般意义上的 `GROUP BY` 语义。

**性能影响**：

- ClickBench 查询 Q8 提升 10.3%，Q9 提升 7.6%
- 其他查询没有回退
- 合并阶段的 CPU 利用率改善

只要小心处理取消和错误处理，并行合并也能扩展到复杂的聚合场景。

## 瓶颈 4：算法优化

要发挥 SIMD 指令的全部潜力是出了名的困难。编译器对向量化很保守，而数据库负载的控制流往往很复杂，阻碍了自动向量化。

在数据库中有效使用 SIMD 指令，需要超越传统向量化的思维。除了「一次处理 N 个数据项而不是一个」之外，还可以利用并行 SIMD 比较实现聪明的剪枝策略，从而整体上做更少的工作。这个思路对字符串操作特别有用——这类操作在实践中频繁出现，而且计算昂贵。

### 优化 4.1：双字符 SIMD 字符串搜索（[PR #46289](https://github.com/ClickHouse/ClickHouse/pull/46289)）

字符串搜索（例如普通子串搜索或 LIKE 模式搜索）是许多查询的瓶颈，比如 ClickBench 查询 Q20。

**理解分析查询中的字符串搜索**

ClickBench 查询 20 在数百万条 URL 上评估一个 LIKE 模式，因此高速字符串搜索至关重要。

```sql
SELECT COUNT(*) FROM hits WHERE URL LIKE '%google%'
```

**用双字符过滤减少误报**

[PR #46289](https://github.com/ClickHouse/ClickHouse/pull/46289/files) 基于这样一个洞察：SIMD 指令可以以更聪明的方式使用，而不只是粗暴的并行化。原来的代码已经在用 SIMD 指令，但它只考虑搜索模式的第一个字符，导致大量昂贵的误报。我们重写代码，让它同时检查第二个字符。这极大地提高了选择性，而新增的 SIMD 操作量可以忽略不计。

```c
/// 原始代码
class StringSearcher
{
    first_needle_character = needle[0];
    first_needle_character_vec = broadcast_to_simd_vector(first_needle_character);

    void search()
    {
        for (position in haystack; step by 16 bytes)
        {
            haystack_chunk = load_16_bytes(haystack + position);
            first_matches = simd_compare_equal(haystack_chunk, first_needle_character_vec);
            match_mask = extract_match_positions(first_matches);

            for (const auto & match : match_mask)
                /// 误报率高 —— 大量昂贵的验证
                if (full_string_match(haystack + match_pos, needle))
                    return match_pos;
        }
    }
}
```

```c
// 优化后的代码
class StringSearcher
{
    first_needle_character = needle[0];
    second_needle_character = needle[1];  /// 第二个字符
    first_needle_character_vec = broadcast_to_simd_vector(first_needle_character);
    second_needle_character_vec = broadcast_to_simd_vector(second_needle_character);

    void search()
    {
        for (position : haystack, step by 16 bytes)
        {
            haystack_chunk1 = load_16_bytes(haystack + position);
            haystack_chunk2 = load_16_bytes(haystack + position + 1);

            /// 同时比较两个字符
            first_matches = simd_compare_equal(haystack_chunk1, first_needle_character_vec);
            second_matches = simd_compare_equal(haystack_chunk2, second_needle_character_vec);
            combined_matches = simd_and(first_matches, second_matches);

            match_mask = extract_match_positions(combined_matches);

            for (const auto & match : match_mask)
                // 误报大幅减少 —— 更少的昂贵验证
                if full_string_match(haystack + match_pos, needle):
                    return match_pos;
        }
    }
}
```

**性能影响**

双字符 SIMD 过滤显著提升了性能：

- ClickBench 查询 Q20 提速 35%
- 其他执行子串匹配的查询整体提升约 10%
- 全部查询的几何平均提升 4.1%

性能提升来自更少的误报、更好的缓存局部性和更高效的 branch prediction。

双字符 SIMD 过滤说明，有效的 SIMD 优化不只是「每条指令处理更多数据」，而是用 SIMD 的并行比较能力提升算法效率。这个双字符方法展示了少量额外的 SIMD 操作在某些情况下能带来巨大的性能收益。

## 瓶颈 5：伪共享

伪共享发生在多个线程访问同一条缓存行内的变量时。CPU 的缓存一致性协议以缓存行为粒度工作，意味着任何缓存行的修改——包括对两个不同变量的修改——都会被当作冲突，需要核间做昂贵的同步。在 2×240 vCPU 系统上，伪共享能把简单的计数器自增变成系统级的性能灾难。

消除伪共享需要理解 CPU 缓存一致性在硬件层面如何实现。只优化算法是不够的——要避免伪共享，还必须优化内存布局，确保频繁访问的数据结构不会因为缓存行冲突而意外互相干扰。这包括有策略的数据布局，以及对齐与 padding 的使用。

### 优化 5.1：Profile Event 计数器对齐（[PR #82697](https://github.com/ClickHouse/ClickHouse/pull/82697)）

在 2×240 vCPU 系统上，ClickBench 查询 Q3 有 36.6% 的 CPU 周期花在 `ProfileEvents::increment` 上。性能分析揭示出严重的缓存行争用。

**规模化下的 ProfileEvents 计数器**

Profile event 计数器指 ClickHouse 的内部事件系统——profile event 追踪所有内部操作，从细粒度的查询执行步骤到内存分配。在一次典型的分析查询中，这些计数器在所有线程上会被自增数百万次。原来的实现把多个计数器组织在同一段内存区域里，完全没有考虑缓存行边界。

这带来三个挑战：

1. **缓存行物理事实**：现代 Intel 处理器使用 64 字节的缓存行。一行中任何一个字节被修改，整行都必须在其他核的缓存中失效。
2. **伪共享放大**：240 个线程时，每次计数器更新都会触发跨数十个核的缓存行失效。本应独立的操作，通过缓存一致性协议被串行化了。
3. **指数级恶化**：随核心数增加，同时访问同一缓存行的概率呈指数增长，进一步放大了缓存失效的影响。

用 perf，我发现 `ProfileEvents::increment` 正在产生大量缓存一致性流量。确凿证据来自缓存行利用率报告：**八个不同的计数器被塞进了同一条缓存行**。我们还为 Linux 的 perf c2c 工具增加了新能力，并与社区合作，帮助开发者更容易地识别这类伪共享问题。

![perf 分析显示 36.6% 的周期花在 ProfileEvents::increment 上](https://clickhouse.com/uploads/intel_img_5_64dd7ef454.png)

*Perf 分析显示 36.6% 的周期花在 ProfileEvents::increment 上*

恰当的缓存行对齐确保每个计数器独占一条 64 字节缓存行。这把伪共享（坏）转变为真共享（可管理）。当一个线程更新自己的计数器时，只有一条缓存行会受影响。

基于我们在 [PR #82697](https://github.com/ClickHouse/ClickHouse/pull/82697/files) 中的实现，修复改善了 profile event 计数器的缓存行对齐：

```c
// 之前：计数器紧密排列，没有对齐
struct ProfileEvents:
    atomic_value counters[NUM_EVENTS]  // 一条缓存行里有多个计数器
    // 8 个计数器共用一条 64 字节缓存行

// 之后：按缓存行对齐的计数器
struct ProfileEvents:
    struct alignas(64) AlignedCounter:
        atomic_value value
        // 自动补 padding 到 64 字节

    AlignedCounter counters[NUM_EVENTS]  // 每个计数器独占缓存行
    // 现在每个计数器独占缓存行所有权
```

**性能影响**

这个优化模式适用于任何频繁更新的共享且紧凑的数据结构。教训是：在规模化时内存布局变得至关重要——在 8 核上跑得好好的代码，在 240 核上可能慢得难以忍受。

![优化后 ProfileEvents::increment 从 36.6% 降到 8.5%](https://clickhouse.com/uploads/intel_img_6_d32f81bea1.png)

*优化后：ProfileEvents::increment 从 36.6% 降到 8.5%*

作为优化的结果，ClickBench 查询 Q3 在超高核心数系统上提升 27.4%。由于缓存一致性开销是超线性增长的，这个性能收益会随核心数增加而变大。因此这项优化不只是修掉一个瓶颈——它改变了扩展性曲线。

![ClickBench Q3 提升 27.4%，核心数越高收益越大](https://clickhouse.com/uploads/intel_img_7_651eaa2f76.png)

*ClickBench Q3：提升 27.4%，核心数越高的系统收益越大*

## 构建可扩展的基础

本文覆盖了五个性能瓶颈的优化：

1. **锁竞争**——协调开销随核心数指数增长。
2. **内存优化**——每核可用的内存带宽随核心数增加而下降。
3. **提高并行度**——串行阶段会成为主导瓶颈。
4. **SIMD 优化**——超越粗暴向量化的聪明算法（如双字符过滤）能显著提升性能。
5. **伪共享**——伪共享源于缓存行大小这一粒度。

这里呈现的瓶颈与优化不只关乎 ClickHouse——它们代表了在超高核心数时代我们必须如何做数据库优化的根本转变。随着处理器继续向更高核心数演进，这些技术对任何需要扩展的系统都会变得必不可少。

我们的优化让 ClickHouse 能在核心数增加时实现接近线性的扩展。这使 ClickHouse 有能力在被 Intel 及其他硬件厂商推向数千核的未来世界中，继续作为分析型数据库蓬勃发展。

![Intel 优化团队合影](https://clickhouse.com/uploads/Team2_16ed51dacb.jpg)

---

## 参考与资源

- **源码**：所有优化都已在 ClickHouse 主干分支中可用
- **幻灯片**：[2025 上海 Meetup 演讲](https://github.com/ClickHouse/clickhouse-presentations/blob/master/2025-meetup-Shanghai-1/Talk%204%20-%20Intel%20-%20Shanghai%20Meetup_01Mar25.pdf)
- **Pull Request**：文中各处链接了单条 PR 以及详细的性能分析
- **Intel Intrinsics 指南**：[Intel® Intrinsics Guide](https://www.intel.com/content/www/us/en/docs/intrinsics-guide/index.html)

### 致谢

特别感谢 ClickHouse 社区严格的代码审查与性能验证。这些优化体现了 Intel 与 ClickHouse 团队之间的协作，共同释放现代超高核心数处理器的全部潜力。

---

*关于实现细节或性能复现的问题，请参阅文中各处链接的单个 PR 讨论。*

## 总结

- **瓶颈会换位置，优化要跟着走**：作者是在解决 jemalloc 缺页后才暴露出 `QueryConditionCache::write` 的锁竞争热点；性能工作不是一次清单，而是「修掉一个、下一个浮上来」的迭代。
- **锁竞争按 N² 恶化**，所以哪怕临界区看起来很短，在 240 线程下也会成为主导成本。双重检查 + 快路径的组合是读多写少结构的通用解法。
- **串行段是扩展性的真正上限**：哈希表类型转换那一段代码本身很便宜，但它串行，于是线程越多占比越大。把「每个元素可独立处理」的循环改成并行任务，收益往往远超微优化。
- **内存布局在规模化时变成一等公民**：8 个计数器挤在一条 64 字节缓存行里，8 核时无所谓，240 核时能吃掉 36.6% 的 CPU。`alignas(64)` 这种「一行改动」的威力被严重低估。
- **分配器参数与数据结构形态存在隐式耦合**：256 个桶的两级哈希表，恰好需要「可复用 256 倍大小」的 `lg_extent_max_active_fit`。换一套数据结构，这个参数就该重新评估。
- **避免工作优于高效地做工作**：Q29 的 11.5 倍提速来自把 `sum(col + literal)` 改写成 `sum(col) + count(col) * literal`，一次前端改写省掉了 90 个临时列。

所有数字来自 ClickBench 与 Intel 特定平台（ICX/SPR/SRF/GNR），迁移到自己负载前应先用同等核数的机器复测，不要直接套用百分比。这些优化的共同前提是「串行段占比随核数放大」——如果你的瓶颈在 I/O 或网络，加核只会让问题更明显。
