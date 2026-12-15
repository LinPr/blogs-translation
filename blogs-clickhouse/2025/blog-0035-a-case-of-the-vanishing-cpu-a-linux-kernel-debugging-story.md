# 消失的 CPU：一段 Linux 内核排查记

> 原文标题：The case of the vanishing CPU: A Linux kernel debugging story
> 原文链接：https://clickhouse.com/blog/a-case-of-the-vanishing-cpu-a-linux-kernel-debugging-story
> 发布日期：2025-03-05
> 原文作者：Sergei Trifonov

---

## 核心要点

- ClickHouse Cloud 在 **GCP** 上偶发 CPU 打满、pod 完全卡死，**AWS 与 Azure 从未出现**；单次事故只能靠手工重启恢复。
- 根因不是 ClickHouse 本身：`perf` 显示 **100%** 的采样落在内核态，`shrink_lruvec` 占 **64.28%**、`lru_note_cost` 占 **28.81%**，用户态代码几乎没拿到 CPU。
- 症状是 `ps aux` 与 `perf` 一起挂死——因为读取 `/proc/<pid>/cmdline` 需要拿目标进程的 `mmap_lock`，而回收路径在持有该锁的状态下长时间运行。
- bpftrace 抓到单次持锁最长 **230 秒**（564 秒墙钟时间，实际只跑了 3.7 秒 CPU）：期间扫描 **1,093,267 页（约 4.27 GB）**，最终只回收 **32 页**。
- 复现代码 4 CPU / 4 GB 容器、两阶段线程模型，**一分钟内 100% 复现**；COS 101/105/109 均中招，COS 113 不受影响。
- 修复分两步：更新内核已把 `mmap_lock` 的释放提前到回收之前；开启 **Multi-Gen LRU（MGLRU）** 让 COS 109 上的问题立刻消失——但随后又暴露出 `lru_lock` 自旋锁争用的第二个 bug。

## 导读

这是一篇内核层面的排查记录，价值不在结论本身，而在方法论：当「应用很慢」的所有常规解释都失效时，如何用 `perf`、bpftrace 和最小复现一步步把责任从应用挪到内核，再挪到某个具体的内核函数。故事里有两个反直觉的转折——`gdb` 拿到的用户态栈完全误导了方向，以及最终「修复」生效后紧接着冒出一个症状几乎相同、成因完全不同的新 bug。读完你能得到一套可复用的内核卡死排查路径：先确认 CPU 花在哪个态，再确认锁被谁持有、持有多久，最后用可控负载复现，而不是在没有复现的情况下猜。

---

## 谜题开始 {#the-mystery-begins}

它最初只是一个异常——[ClickHouse Cloud](https://clickhouse.com/cloud) 基础设施上偶发的抖动，工程师们一时解释不了。偶尔某个随机的 ClickHouse 实例会把 CPU 吃满、变得完全无响应，然后就一直僵在那个状态。我们的监控系统检测到性能退化，触发告警呼叫工程师；最坏的情况下，客户的实例直接宕掉。重启受影响的 pod 是唯一有效的办法，但这既没告诉我们原因，也没告诉我们下次什么时候会再犯。

确实有问题，但起初我们毫无头绪。更糟的是，这个问题是间歇性的。可能连着几天平安无事，然后又一次毫无预兆地出现。每次出现都在消耗宝贵的工程时间，我们的支持团队也在积极跟进，与客户沟通以收集更多上下文并同步进展。

观察得越多，规律越清晰。受影响的实例 CPU 使用率高得惊人，总是顶到配额然后被限流。内存消耗同样可疑，一直悬在 `cgroup` 上限下方一点，但 pod 又没有因为 OOM 被重启。

而最奇怪的一点出现在我们开始对比环境的时候：**每一起案例都发生在 Google Cloud Platform（GCP）上**，AWS 和 Azure 上一次都没有。

## 早期排查尝试 {#early-investigation-attempts}

在 ClickHouse Cloud 里，我们有一个简单工具可以抓取 pod 中 ClickHouse 服务器进程当前所有的栈回溯。它基于 `gdb`——Linux 上最常用的调试器。我们只要把 gdb attach 到进程上，从所有线程收集 backtrace，再 detach 就行。只要 ClickHouse 服务器卡住我们就会用它，它在排查死锁上价值极高。用这个工具，我们很快收集到一些加深调查的线索：活跃线程数量异常地多——超过一千个，全都在处理查询或者某些后台活动。许多线程看起来在等待进入临界区，但这又不是死锁——其他线程正持有相应的锁在干活。更诡异的是，许多栈回溯指向了意料之外的位置，比如 `libunwind`——那个负责在处理异常时构建栈回溯的库。

问题波及的是随机 pod，会让它们几乎丧失功能：慢到发往服务器的每一个查询都无限期挂起，而服务器又不会自己重启。这意味着每起事故都需要一次快速的手工重启才能恢复服务。然而每一次排查尝试都遇到阻力——受影响的 pod 迟钝到连 `perf`、`ps aux` 这样的基础调试工具都跑不动。尤其反常的是 `ps aux` 本身执行时也会挂住。起初我们以为这只是极端 CPU 负载的又一个后果，但当时并没有意识到，这后来会成为解开谜题的关键线索。

让事情更复杂的是，问题不可预测。今天出现在一个集群，明天出现在另一个，看不出任何规律。不同服务在不同时间受影响，因此无法与最近的部署或变更关联起来。再加上潜在嫌疑一大堆——CPU 飙高、内存占用高、线程过多、异常过多——很难分清哪些是症状，哪些是根因。

## 会不会是某个系统调用带来的意外后果 {#might-it-be-a-system-call-with-unexpected-consequences}

我们追过很多理论。最初收集的栈回溯里出现了大量栈展开（stack unwinding），暗示问题期间有大量异常在发生。很自然地，我们想优化这些操作也许有用。我们试着改进栈回溯的符号化过程——优化 ClickHouse 内部的符号缓存、降低缓存全局锁上的争用。**没用。**

另外我们还查了 [`mincore`](https://man7.org/linux/man-pages/man2/mincore.2.html) 系统调用，我们知道它有时会造成争用。为什么查它？因为在这次神秘 CPU 停顿第一次出现之前两个月，我们有过另一起服务退化事故。当时的排查很快定位到 `mincore` 系统调用是元凶，我们临时在全球范围内把 profiler 全关了。

ClickHouse 服务器内部有一个[查询 profiler](https://clickhouse.com/docs/en/operations/optimizing-performance/sampling-query-profiler)。它通过定期给查询的每个线程发信号来获取栈回溯。

> profiler 实际有两种：CPU 型和实时型。前者只给活跃线程发信号，这也是大多数 CPU profiler 的做法。后者会给所有线程（活跃的和不活跃的）发信号，因此也能暴露 [off-CPU](https://www.brendangregg.com/offcpuanalysis.html) 事件，例如在等 mutex 或阻塞在其他系统调用上。

当时 ClickHouse 链接的是一个定制版 `libunwind`，它用 `mincore` 系统调用来验证某个地址在进程地址空间内是否有效。这在某些边角场景下是必要的，能防止崩溃，但它有一个意外的副作用：`mincore` 系统调用需要 [`mmap_lock`](https://docs.kernel.org/mm/process_addrs.html)。

这是一个内核为每个进程维护的读写信号量，用于保护内存映射。在这个锁上争用的后果很严重，因为任何内存分配都可能触发 `mmap` 系统调用、修改映射，进而因为等待 `mmap_lock` 拖慢进程。当实时 profiler 开着而又有大量线程在跑时，就可能出现争用，导致内存分配变慢，整体性能随之退化。

这个问题后来被[修掉了](https://github.com/ClickHouse/ClickHouse/pull/60468)，现在我们的 `libunwind` 不再使用 `mincore`。禁用之后，我们以为事情结束了。但我们漏掉了一个关键细节：与 profiler 相关的性能退化只在 GCP 实例上被观察到，AWS 上没有。当时我们不知道原因，只当是 GCP 上新客户使用了不同的负载形态。既然 profiler 已经关掉，我们确信这不再是因素。然而几个月后，一个完全不同、但同样只发生在 GCP 上的问题出现了——这说明我们漏掉了某些重要的东西。

## 深入排查 mincore 系统调用 {#digging-deeper-into-mincore-syscalls}

之前那个 profiler 问题的根因是我查的，所以这次我也开始接手。我先检查了 `mincore` 系统调用——发生了多少次、有多慢。既然此前栈回溯显示出大量栈展开，怀疑这些系统调用有问题是很自然的。

下面是用 [`bpftrace`](https://github.com/bpftrace/bpftrace/blob/master/man/adoc/bpftrace.adoc) 测量任意系统调用耗时的做法。`bpftrace` 是一个能让你在内核里运行 eBPF 代码、追踪内核行为并从中获取洞察的工具。

```c
tracepoint:syscalls:sys_enter_mincore /pid==$1/ {
    @start[tid] = nsecs;
}

tracepoint:syscalls:sys_exit_mincore /pid==$1 && @start[tid]/ {
    @latency_us = hist((nsecs - @start[tid]) / 1000);
    delete(@start[tid]);
}
```

但运行 `bpftrace` 需要特权，在标准的 Kubernetes pod 里做不到。你得去 pod 所在的那个节点上跑。在节点上运行 `bpftrace` 最省事的方式如下（附一份健康状态的输出示例）：

```text

 # docker-bpf() { docker run -ti --rm --privileged -v /lib/modules:/lib/modules -v /sys/fs/bpf:/sys/fs/bpf -v /sys/kernel/debug:/sys/kernel/debug --pid=host quay.io/iovisor/bpftrace bpftrace "$@"; }

 # docker-bpf -e 'tracepoint:syscalls:sys_enter_mincore /pid==$1/ { @start[tid] = nsecs; } tracepoint:syscalls:sys_exit_mincore /pid==$1 && @start[tid]/ { @latency_us = hist((nsecs - @start[tid]) / 1000); delete(@start[tid]); }' $PID
Attaching 2 probes...
^C

@latency_us:
[0]                10402 |@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@|
[1]                 1452 |@@@@@@@                                             |
[2, 4)               113 |                                                    |
[4, 8)               220 |@                                                   |
[8, 16)              123 |                                                    |
[16, 32)              17 |                                                    |
[32, 64)               5 |                                                    |
```

注意节点上可能跑着很多不相关的 pod，所以你需要先找到目标进程的 PID。以下是我用来通过 Kubernetes pod 名定位 PID 的辅助函数：

```bash
pod-pids() {
    ps ax | grep "/usr/bin/clickhouse" | grep -v grep \
          | awk '{print $1}' \
          | while read pid; do
                echo $pid `nsenter -t ${pid} -u hostname`;
            done;
}
# Outputs the PID of POD whose name match given argument substring
ppgrep() { pod-pids | grep $1 | cut -f 1 -d ' '; }
```

然而与我最初的假设相反，`mincore` 系统调用看起来并非主要因素——它们根本没出现，这次一个 `mincore` 都没有。

## 为什么 perf 也没有响应 {#why-is-perf-unresponsive}

面对高 CPU 占用时，`perf` 是定位 CPU 时间花在哪里的最有效工具之一。与 `gdb` 拿到的栈回溯不同——后者只是某一瞬间的执行快照——`perf` 会持续对程序采样，从而构建出更完整的 CPU 使用画像。

我们试着用 `perf top` 收集更多数据。大多数时候它根本不工作——没有输出、没有报错，只有一个无响应的终端。这本身就很反常，但我们解释不了。后来在某次一开始看跟其他几次毫无差别的事故里，我们居然把 `perf` 跑起来了，看到的东西非常有意思。

```text
   PerfTop:    8062 irqs/sec  kernel:100.0%  exact:  0.0% lost: 0/0 drop: 0/0 [4000Hz cpu-clock]
-----------------------------------------------------------------------------------

    64.28%  [kernel]       [k] shrink_lruvec
    28.81%  [kernel]       [k] lru_note_cost
     2.91%  [kernel]       [k] shrink_node
     1.84%  [kernel]       [k] _raw_spin_unlock_irqrestore
     0.38%  [kernel]       [k] count_shadow_nodes
     0.33%  [kernel]       [k] shrink_page_list
     0.15%  [kernel]       [k] _find_next_bit
     0.15%  [kernel]       [k] __remove_mapping
```

CPU 根本不是被 ClickHouse 自己消耗掉的，所有算力都花在了内核里。有一个函数格外突出：`shrink_lruvec`。这个函数负责内存回收，但它占用了压倒性多的 CPU 周期。难道内核本身就是问题？

这里要注意 `gdb` 与 `perf` 的一个区别：当你用 `gdb`（或基于信号的内部 profiler）停下进程时，`backtrace` 里永远不会出现内核函数，只会出现用户态函数。也就是说，之前那些 `gdb` 栈回溯把我们带偏了——它们只显示了完整栈中的用户态那一部分。当 100% 的采样都落在内核而不是用户态代码上时，那些栈回溯就完全说不通了。

我们仍然不确定。这是原因还是副作用？是 ClickHouse 把系统推到了内存压力之下，还是内核自己在异常行事？更让不确定性加剧的是，我们只成功让 `perf` 工作过一次。也许那次事故在某个方面就是不一样的，也许我们碰巧撞上了关键因素却没意识到。在得出结论之前，还需要再确认一次。

## 给值班工程师写一份排查手册 {#providing-a-runbook-to-investigate-the-issue}

这个问题已经零星出现了五个月，在随机的 GCP 实例上来了又去，躲开了每一次理解它的努力。为了验证任何新假设，我们给值班工程师写好了一份笔记，说明问题再次出现时该执行哪些步骤，然后等上几天甚至一周，等它复现。

为了找到答案，我编了一份排查手册，把我们能用的所有诊断手段都列了进去——`dmesg`、基于 eBPF 的内核栈追踪、`pidstat`、`mpstat`、`perf`，甚至 `sar` 和 `iostat`——凡是可能带来新线索的都在里面。这个思路受 Brendan Gregg 那篇著名的 [60-Second Linux Performance Analysis](https://www.brendangregg.com/blog/2015-12-03/linux-perf-60s-video.html) 启发，因为任何退化的服务都需要快速评估。目标是在不进一步影响客户的前提下，尽快收集关键数据。没过多久问题就再次出现了，而这一次我们准备好了。

我们发现受影响的 pod 有 30 个 CPU 全被内核代码占满，而且完全是在处理缺页中断。但这些缺页发生的速率异常慢——10 秒内只有 90 次，尽管所有 CPU 都在满负荷运转。这不只是效率低，而是某处彻底坏掉了。

```text
# perf stat -p $PODPID -- sleep 10

 Performance counter stats for process id '864720':

         304675.80 msec task-clock                #   29.130 CPUs utilized
             97934      context-switches          #    0.321 K/sec
               175      cpu-migrations            #    0.001 K/sec
                90      page-faults               #    0.000 K/sec
```

借助 `perf`，我们抓到了最终揭示真相的关键内核栈：

```text
#0  shrink_lruvec
#1  shrink_node
#2  do_try_to_free_pages
#3  try_to_free_mem_cgroup_pages
#4  try_charge_memcg
#5  charge_memcg
#6  __mem_cgroup_charge
#7  __add_to_page_cache_locked
#8  add_to_page_cache_lru
#9  page_cache_ra_unbounded
#10 do_sync_mmap_readahead
#11 filemap_fault
#12 __do_fault
#13 handle_mm_fault
#14 do_user_addr_fault
#15 exc_page_fault
#16 asm_exc_page_fault
```

我们还成功做出了火焰图。这是倒置的火焰图，`#0` 帧在最下方。

![flamegraph_1.png](https://clickhouse.com/uploads/flamegraph_1_3846bc2a5c.png)

同时我们给值班工程师找到了一种简单的自查方式：用 `pidstat` 看 `%system` 的消耗。

```text
# nsenter -a -t $PODPID pidstat 1
14:35:24      UID       PID    %usr %system  %guest   %wait    %CPU   CPU  Command
14:35:25      101        66    0.00 3000.00    0.00    0.00 3000.00    39  clickhouse-serv
```

这让反应时间变短、值班压力变小，在继续深入分析的同时保证了即时处置。我们一度考虑给所有实例加一个 liveness probe，一旦检测到问题就自动重启受影响的 pod。但我们意识到，这种做法只是把问题连同未来所有导致无响应的隐患一起扫到地毯下面。于是我们决定专注于理解和修复根因。

## 用 bpftrace 深入内核 {#a-deeper-dive-into-the-kernel-using-bpftrace}

处理内核 bug 从来不简单，但工程师可以遵循一些常见的策略。

第一，用 `bpftrace` 或 `perf` 收集内核栈回溯，这对定位瓶颈至关重要。这一步我们已经做完了。基于 eBPF 的工具尤其强大，它们不仅能定位瓶颈，还能帮助理解内核在做什么、为什么这么做。这些工具几乎可以追踪内核里的任何组件——从系统调用、内存管理到进程调度和网络活动——从而弄清内核行为背后的确切原因。

第二，分析内核栈回溯时，去找内核里可能提供线索的 tracepoint。在我们的案例里，我们知道页回收吃掉了全部 CPU。要回收一个页，内核首先得用 `vmscan` 子系统扫描它。这个子系统有几个 tracepoint：

```text
# bpftrace -l 'tracepoint:vmscan:*'
tracepoint:vmscan:mm_vmscan_direct_reclaim_begin
tracepoint:vmscan:mm_vmscan_direct_reclaim_end
tracepoint:vmscan:mm_vmscan_lru_shrink_inactive
tracepoint:vmscan:mm_vmscan_lru_shrink_active
tracepoint:vmscan:mm_vmscan_writepage
tracepoint:vmscan:mm_vmscan_wakeup_kswapd
```

内核 tracepoint 带有参数，可以从 `bpftrace` 脚本里直接取用。例如下面这个脚本收集每一次回收过程的耗时，同时输出回收结果：回收了多少页、回收过程的输入参数是什么等等。

```c
tracepoint:vmscan:mm_vmscan_memcg_reclaim_begin /pid == $1/ {
    printf("%-8d %-8d %-8d %-16s mm_vmscan_memcg_reclaim_begin  order=%-10d gfp_flags=%-10ld\n",
        (nsecs - @epoch) / 1000000,
        pid,
        tid,
        comm,
        args.order,
        args.gfp_flags
    );
    @memcg_begin[tid] = nsecs
}

tracepoint:vmscan:mm_vmscan_memcg_reclaim_end /pid == $1/ {
    $elapsed = -1;
    if (@memcg_begin[tid] > 0) {
        $elapsed = nsecs - @memcg_begin[tid];
        @mm_vmscan_memcg_reclaim_ns = hist($elapsed);
        @memcg_begin[tid] = 0;
    }
    printf("%-8d %-8d %-8d %-16s mm_vmscan_memcg_reclaim_end    nr_reclaimed=%-10ld elapsed_ns=%-10ld\n",
        (nsecs - @epoch) / 1000000,
        pid,
        tid,
        comm,
        args.nr_reclaimed,
        $elapsed
    );
}
```

下面是我针对一个无响应的服务器进程运行这个脚本得到的结果。以其中一个线程为例（注意第一列是毫秒时间戳）：它把大部分时间花在一次回收过程里，几乎刚结束就又立刻进入下一次回收。还要注意回收的页数并不多，但每次都耗时 1–4 秒：

```text
346   874011 874761 Fetch mm_vmscan_memcg_reclaim_end    nr_reclaimed=28  elapsed_ns=4294967295
346   874011 874761 Fetch mm_vmscan_memcg_reclaim_begin  order=0          gfp_flags=17902666
3545  874011 874761 Fetch mm_vmscan_memcg_reclaim_end    nr_reclaimed=14  elapsed_ns=3199515681
3545  874011 874761 Fetch mm_vmscan_memcg_reclaim_begin  order=0          gfp_flags=17902666
7345  874011 874761 Fetch mm_vmscan_memcg_reclaim_end    nr_reclaimed=56  elapsed_ns=3799726515
7345  874011 874761 Fetch mm_vmscan_memcg_reclaim_begin  order=0          gfp_flags=17902666
10145 874011 874761 Fetch mm_vmscan_memcg_reclaim_end    nr_reclaimed=15  elapsed_ns=2800475796
10145 874011 874761 Fetch mm_vmscan_memcg_reclaim_begin  order=0          gfp_flags=17902666
13946 874011 874761 Fetch mm_vmscan_memcg_reclaim_end    nr_reclaimed=17  elapsed_ns=3799783134
13946 874011 874761 Fetch mm_vmscan_memcg_reclaim_begin  order=0          gfp_flags=17902666
14849 874011 874761 Fetch mm_vmscan_memcg_reclaim_end    nr_reclaimed=60  elapsed_ns=903085555
14849 874011 874761 Fetch mm_vmscan_memcg_reclaim_begin  order=0          gfp_flags=17902666
15645 874011 874761 Fetch mm_vmscan_memcg_reclaim_end    nr_reclaimed=45  elapsed_ns=795982877
15645 874011 874761 Fetch mm_vmscan_memcg_reclaim_begin  order=0          gfp_flags=17902666
17442 874011 874761 Fetch mm_vmscan_memcg_reclaim_end    nr_reclaimed=4   elapsed_ns=1796359224
17442 874011 874761 Fetch mm_vmscan_memcg_reclaim_begin  order=0          gfp_flags=17902666
19941 874011 874761 Fetch mm_vmscan_memcg_reclaim_end    nr_reclaimed=16  elapsed_ns=2499699344
19941 874011 874761 Fetch mm_vmscan_memcg_reclaim_begin  order=0          gfp_flags=17902666

@mm_vmscan_memcg_reclaim_ns:
[128K, 256K)          11 |@                                                   |
[256K, 512K)          28 |@@@                                                 |
[512K, 1M)            11 |@                                                   |
[1M, 2M)              36 |@@@@                                                |
[2M, 4M)              16 |@@                                                  |
[4M, 8M)               8 |@                                                   |
[8M, 16M)              6 |                                                    |
[16M, 32M)             4 |                                                    |
[32M, 64M)             1 |                                                    |
[64M, 128M)           36 |@@@@                                                |
[128M, 256M)          58 |@@@@@@@                                             |
[256M, 512M)         161 |@@@@@@@@@@@@@@@@@@@@                                |
[512M, 1G)           354 |@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@       |
[1G, 2G)             403 |@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@|
[2G, 4G)             300 |@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@              |
[4G, 8G)             139 |@@@@@@@@@@@@@@@@@                                   |
[8G, 16G)             29 |@@@                                                 |
```

我们向 Google Cloud Support 提了一个 case，报告说一些 pod 看起来内存耗尽却没有像预期那样被 OOM kill。他们的第一个请求是要一份 [sosreport](https://cloud.google.com/container-optimized-os/docs/how-to/sosreport)——一种收集系统日志、硬件信息与内核状态的诊断工具。我们采集并提供了好几份报告，期待能有更深入的洞察。然而分析数据之后，Google Cloud Support 回复说他们没看到任何异常，pod 只是内存耗尽然后被 OOM kill 了。

这个回复与我们观察到的情况不符。要证明问题不只是应用行为不当，我们需要提供更细致的分析。Google Cloud Support 随后要求我们给出一个可复现的测试用例，帮助他们更好地理解问题——这一步最终推动了调查前进。

## 为什么不能简单地升级内核 {#why-we-couldnt-simply-upgrade-the-kernel}

处理内核问题时的第一反应之一，是升级或降级到另一个版本看问题是否还在。但在我们的情况下，升级不是个简单的选项，原因在于 Google Kubernetes Engine（GKE）管理底层操作系统的方式。

GKE 节点跑在 Container-Optimized OS（COS）上，这是一个与 GKE 深度集成的专用 Linux 发行版。内核版本不是用户可以随意选择的；COS 由 Google 测试并验证，每个 GKE 版本都绑定一个特定的 COS 版本。这意味着在 GKE 上运行时，我们没法简单地用不同内核版本构建一个镜像——我们被限制在官方支持、并随特定 Kubernetes 版本捆绑的那些版本里。

最接近「选内核」的做法是选择一个 GKE 发布通道，再在该通道里挑一个版本。但即便如此也不允许任意选择内核。我们的集群跑在 GKE 1.27 上，对应 COS-105 和内核 5.15。最近的可升级选项是 GKE 1.28，对应 COS-109 和内核 6.1。虽然升级到这个版本也许可行，但它不是立刻就能用的修复——需要在一个有更新 Kubernetes 版本的新区域开集群并把工作负载迁过去，这不是件小事。

理论上运行完全自定义的内核镜像也是可能的，但那样就不再是 COS，在我们的环境里不可接受。

即便升级可行，也仍然不确定能否解决问题。我们假设内核 5.10 不受影响，因为我们在 AWS 上没观察到问题，但没人保证内核 6.1 就躲开了这个 bug。理想情况下支持团队能告诉我们新版本是否受影响，但在那个阶段他们还在调查，我们也无法确认何时（甚至是否）会有修复。

## 为这个问题构造可复现的测试用例 {#creating-a-reproducible-test-case-for-the-issue}

为了彻底理解并能可靠触发问题，我基于当时的认知试了多种方法：不同的压力模式、不同的内存访问行为、各种线程争用场景。在 ClickHouse Cloud 里我们关闭了 swap，并用 [mlock](https://man7.org/linux/man-pages/man2/mlock.2.html) 把二进制锁在内存中，防止它被换出、避免回收代价。虽然我们在大多数场景下都避免使用内存映射文件，但完全消除对 Linux 页缓存的依赖仍然很难。

进程所做的任何 I/O——哪怕只是读配置文件——都会让内核页缓存缓存一个页。在无数次复现失败之后，我开始折腾内存映射文件——这成了突破口！

虽然生产环境不用，但内存映射文件是制造「可回收的 file-backed 页」的简单办法。我写了一个[小的 C++ 程序](https://github.com/serxa/stress_memcg)，能在一分钟运行时间内 **100% 复现**该问题。这个程序跑在 4 CPU、4 GB 内存的 Docker 容器里，执行分两阶段：

1. 第一阶段（0–30 秒）：
    * 起 1,000 个线程，每个写 1,000 个文件（合计 4GB）。
    * 随后把这些文件内存映射，并持续按顺序遍历。
2. 第二阶段（30 秒之后）：
    * 再起 1,000 个线程，分配匿名内存。
    * 这些线程随机访问内存，触发缺页中断。

第二批线程开始运行后，我们观察到以下系统行为，与生产问题完全一致：

1. `ps aux` 在整个系统范围内挂死，说明进程信息查询被卡住。
2. `perf` 停止工作，无法对系统活动做 profile。
3. 进程不再推进，但吃掉了所有可用 CPU 资源。

既然代码能稳定触发问题，我就去检查停机期间到底发生了什么。运行 `strace ps aux` 发现它卡在读 `/proc/$PODPID/cmdline` 上。深入 `procfs` 的内核源码后我发现，该过程会尝试锁住目标进程的 `mmap_lock`，而这个锁被持有的时间异常长——在我的测试里从 10 秒到 2 小时不等。

这就解释了 `ps aux` 为什么会冻住：它需要获取 `mmap_lock`，但锁被无限期持有。由于 `perf` 同样需要获取运行中进程的信息，它也就一起挂住了——第二个症状由此得到解释。

为了弄明白 `mmap_lock` 为什么会被持有这么久，我写了几个 `bpftrace` 脚本检查内核活动。这些分析给出了关键洞察。

第一个确认了 `mmap_lock` 在某个单一线程里被持有了极长的时间：

```text
# docker-bpf -e '
   tracepoint:mmap_lock:mmap_lock_acquire_returned /pid == $1/ {
       @start[tid] = nsecs;
   }
   tracepoint:mmap_lock:mmap_lock_released /pid == $1 && @start[tid] > 0/ {
       $us = (nsecs - @start[tid])/1000;
       if ($us > 50000) { // Print if held longer than 50ms
           printf("mmap_lock hold duration in PID %d TID %d COMM %s: %d us\n", pid, tid, comm, $us);
       }
       @hold_us = hist($us); // Collect histogram of locking duration
       @hold_avg_us = avg($us); // Aggregate average hold time
   }
   END { clear(@start); }
' $PODPID

mmap_lock hold duration in PID 2395806 TID 2396744 COMM r_file: 101349 us
mmap_lock hold duration in PID 2395806 TID 2396804 COMM r_file: 97864 us
mmap_lock hold duration in PID 2395806 TID 2396852 COMM r_file: 97305 us
mmap_lock hold duration in PID 2395806 TID 2396906 COMM r_file: 195284 us
mmap_lock hold duration in PID 2395806 TID 2396943 COMM r_file: 97771 us
mmap_lock hold duration in PID 2395806 TID 2396976 COMM r_file: 81960 us
mmap_lock hold duration in PID 2395806 TID 2396885 COMM r_file: 100698 us
mmap_lock hold duration in PID 2395806 TID 2396979 COMM r_file: 76614 us
mmap_lock hold duration in PID 2395806 TID 2396980 COMM r_file: 87041 us
mmap_lock hold duration in PID 2395806 TID 2397036 COMM r_file: 1297950 us
mmap_lock hold duration in PID 2395806 TID 2397378 COMM r_file: 199357 us
mmap_lock hold duration in PID 2395806 TID 2397385 COMM r_file: 118996 us
mmap_lock hold duration in PID 2395806 TID 2397409 COMM r_file: 791663 us
mmap_lock hold duration in PID 2395806 TID 2397286 COMM r_file: 93871 us
mmap_lock hold duration in PID 2395806 TID 2397959 COMM r_memory: 401062 us
mmap_lock hold duration in PID 2395806 TID 2398050 COMM r_memory: 230818460 us <---- 230 seconds
mmap_lock hold duration in PID 2395806 TID 2397984 COMM r_memory: 5490031 us
mmap_lock hold duration in PID 2395806 TID 2398045 COMM r_memory: 81746 us
mmap_lock hold duration in PID 2395806 TID 2397972 COMM r_memory: 387430 us
mmap_lock hold duration in PID 2395806 TID 2398040 COMM r_memory: 75750 us
mmap_lock hold duration in PID 2395806 TID 2397975 COMM r_memory: 76566 us
mmap_lock hold duration in PID 2395806 TID 2398142 COMM r_memory: 71836 us
mmap_lock hold duration in PID 2395806 TID 2398056 COMM r_memory: 77675 us
...
^C

@hold_avg_us: 1190

@hold_us:
[0]                 6949 |@@@                                                 |
[1]                98632 |@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@|
[2, 4)             40750 |@@@@@@@@@@@@@@@@@@@@@                               |
[4, 8)             31606 |@@@@@@@@@@@@@@@@                                    |
[8, 16)            27092 |@@@@@@@@@@@@@@                                      |
[16, 32)            7208 |@@@                                                 |
[32, 64)            1305 |                                                    |
[64, 128)            244 |                                                    |
[128, 256)           123 |                                                    |
[256, 512)           303 |                                                    |
[512, 1K)            276 |                                                    |
[1K, 2K)             151 |                                                    |
[2K, 4K)              62 |                                                    |
[4K, 8K)              47 |                                                    |
[8K, 16K)             16 |                                                    |
[16K, 32K)             4 |                                                    |
[32K, 64K)             0 |                                                    |
[64K, 128K)           53 |                                                    |
[128K, 256K)           8 |                                                    |
[256K, 512K)          13 |                                                    |
[512K, 1M)             5 |                                                    |
[1M, 2M)               2 |                                                    |
[2M, 4M)               0 |                                                    |
[4M, 8M)               1 |                                                    |
[8M, 16M)              0 |                                                    |
[16M, 32M)             0 |                                                    |
[32M, 64M)             0 |                                                    |
[64M, 128M)            0 |                                                    |
[128M, 256M)           1 |                                 | <---- 230 seconds
```

第二个确认了锁是在缺页中断处理过程中被获取的：

```text
# docker-bpf -e '
   tracepoint:mmap_lock:mmap_lock_acquire_returned /pid == $1/ {
       @start[tid] = nsecs;
   }
   tracepoint:mmap_lock:mmap_lock_released /pid == $1 && @start[tid] > 0/ {
       $us = (nsecs - @start[tid])/1000;
       if ($us > 1000000) { // Save stack if lock was held longer than 1 second
           @[kstack] = count();
       }
   }
   END { clear(@start); }
' $PODPID

@[
   __mmap_lock_do_trace_released+113
   __mmap_lock_do_trace_released+113
   do_user_addr_fault+727
   exc_page_fault+120
   asm_exc_page_fault+34
]: 1
```

最后，第三个脚本调查了 `mmap_lock` 被持有期间的 CPU 活动。下面展示一个做这类调查时很好用的技巧——通过 `bpftrace` 做 CPU profile，但只在锁被持有期间采样：

```text
tracepoint:mmap_lock:mmap_lock_acquire_returned /pid == $1/ {
   @is_holding[tid] = 1;
}
tracepoint:mmap_lock:mmap_lock_released /pid == $1 && @is_holding[tid] == 1/ {
   @is_holding[tid] = 0
}
profile:hz:99 /pid == $1 && @is_holding[tid] == 1/ {
   @under_lock[kstack, comm] = count();
}
END { clear(@start); }
```

给定从 `bpftrace` 得到的栈回溯，有[简单办法](https://github.com/brendangregg/FlameGraph/blob/master/stackcollapse-bpftrace.pl)生成火焰图。在我们的案例里可以观察到，大部分时间确实花在用 `shrink_lruvec` 做回收上。这意味着对这个 cgroup 的回收，是在触到内存上限的那个特定进程的 `mmap_lock` 之下执行的。然而一个 cgroup 可能包含许多进程，被回收的页未必属于持锁的那个进程。除了处理缺页中断之外，持锁根本没有真正的理由。

![flame_graph_2.png](https://clickhouse.com/uploads/flame_graph_2_71729a27e9.png)

另一个关键发现解释了为什么只有在跑着上千个线程时才会出问题。持有 `mmap_lock` 的线程可能通过调用 `__cond_resched()` 让出 CPU。这个内核函数会在需要时让出 CPU，以避免长时间停顿、保证公平性。但在有一千个线程运行时，持锁线程只有在其他所有线程用完自己的 CPU 时间片（每个最多 4ms）或者阻塞之后，才会被分配到 CPU 时间。这让那段漫长的 `shrink_lruvec` 变得极其低效。任何合格的程序员都知道，持锁阻塞是灾难的配方！然而现实是，我们正在跟一个干着这种事的 Linux 5.15 内核较劲。

这次调查澄清了我们观察到的许多行为。GCP 上缓慢的 `mincore` 调用，原来是 `mmap_lock` 上过度争用的另一个症状。

但仍然有些谜团未解：

* 为什么在少数情况下 `mmap_lock` 会被持有异常长的时间（比如 2 小时）？
* 为什么 `shrink_lruvec` 偏偏在 GCP 上耗时异常长，而 AWS 上没有？

在不同环境里运行这个测试用例，让我们能验证哪些环境受此 bug 影响。AWS Elastic Kubernetes Service（EKS）使用自家的 Amazon Linux 2（内核 5.10）或 Amazon Linux 2023（内核 6.1），两个内核都没有该问题的迹象。我把代码分享给了 Google Support，他们验证了 Container-Optimized OS 在 COS 101（5.10）、105（5.15）和 109（6.1）版本上都存在该问题，但 COS 113（6.1）没有。在 Azure 上我们使用基于 5.15 的 Azure Linux，测试用例表明它应该能触发这个 bug，但我们在生产环境里从未见到。

> 可以看到，所有 Kubernetes 服务商用的都是各自分叉的 Linux，彼此不同，也不同于原版内核。这凸显了此类问题排查的复杂性：同一个内核版本在不同发行版上可能表现不同。虽然主流云厂商都开源了各自的分叉，但内核通常带着补丁，也可能用不寻常的配置构建。

## 理解 Linux 的页回收机制 {#understanding-page-reclaiming-in-linux}

要理解我们遇到的问题，先说明 Linux 在内存紧张时如何管理内存、如何回收页会很有帮助。Linux 里的页被组织成最近最少使用（[LRU](https://en.wikipedia.org/wiki/Cache_replacement_policies#LRU)）链表。有两类页需要各自独立的链表：匿名内存（比如堆和栈上的内存分配）与 file-backed 内存（页缓存、mmap 文件、二进制）。注意 ClickHouse Cloud 里 swap 是关闭的，因此匿名内存无法被回收。

每一类都有两条 LRU 链表：➀ active 与 ➁ inactive。用两条链表的目的是高效地追踪页的使用情况随时间的变化。Linux 内存管理与不写内核的开发者所预期的一个关键差别，在于它如何记录页被访问过。与应用程序级缓存「访问一项就立刻把它移到链表头」不同，Linux 内核并不会在每次内存访问时执行代码。相反，当页被读或写时，处理器会在 ➂ 页表项（[PTE](https://en.wikipedia.org/wiki/Page_table#Page_table_entry)）里置一个访问位（A bit）。注意这个过程由硬件完成——页被使用时硬件就置访问位。之后内核扫描内存时清掉这一位，以此判断页是否再次被访问。内核只能在内存扫描期间观察和重置这些位，从而判断某个页是否仍在使用。

![Blog_VanishingCPUDiagrams_202503_1_FNL.png](https://clickhouse.com/uploads/Blog_Vanishing_CPU_Diagrams_202503_1_FNL_6b74cf6ea9.png)

如果你有兴趣看看自己进程所属 `cgroup` 的当前状态，下面这条命令会打印所有相关文件的内容（只适用于 `cgroup` v1）：

```bash
(cd /sys/fs/cgroup/memory/$(cat /proc/$PODPID/cgroup | grep memory | cut -d : -f 3); tail -n 100 *)
```

描述 `cgroup` 内存控制器状态的文件很多，但下面这几个最值得看：

```bash
==> memory.failcnt <==
31 # the number of times cgroup hit the limit

==> memory.limit_in_bytes <==
4294967296 # the cgroup limit

==> memory.usage_in_bytes <==
4294967296 # current memory usage of the cgroup

==> memory.max_usage_in_bytes <==
4294967296 # maximum memory usage observed over cgroup lifetime
```

可以看到，当前用量正好等于上限。于是任何内存分配尝试都会触发回收。还有一个文件显示每个 LRU 链表的总字节数：

```bash
==> memory.stat <==
cache 4001792000
rss 128729088
mapped_file 4001792000
inactive_anon 128729088
active_anon 0
inactive_file 2411884544
active_file 1589776384
unevictable 0
```

问题发生时我观察到一件有意思的事：除了 `inactive_file` 和 `active_file`，其它值全都没变。看起来这个 `cgroup` 完全冻住了，除了回收什么都不做。

在 Linux 里，页回收由 **vmscan** 子系统负责，它会在需要时释放内存。vmscan 的操作分两大类：

* **异步回收（Asynchronous reclaim）**：由系统级内存压力触发，由 `kswapd` 内核线程处理。它在存在内存压力时主动回收内存，但设计上并不用于强制执行 `cgroup` 内存上限。注意 cgroup 没有异步回收。
* **同步回收（Synchronous reclaim）**：当某个 `cgroup` 超出其内存上限（memcg reclaim），或系统级内存压力非常高（direct reclaim）时触发。它在申请内存的进程上下文中执行，申请线程会一直停住，直到回收出足够的内存。

无论哪种回收，都会先发起扫描。首先，内核扫描 **inactive 链表**中的页。如果某个页的访问位被置位，它会被标记为 **referenced ➀** 并移到同一条 **inactive 链表**的头部，而不是立即晋升。在下一次扫描中，如果该页再次被访问，才会被移到 **active 链表 ➁**，表示它最近被用过、不应被回收。inactive 链表中未被访问的页会在 vmscan 期间被回收 ➃。如果扫描期间没有可回收的 inactive 页，vmscan 会去检查 active 页，并可以将它们降级 ➂——不论访问位是否置位。注意每当一个页被扫描，内核都会重置其访问位，无论该页处于什么状态。

{{< figure src="/images/posts/clickhouse/blog-0035-a-case-of-the-vanishing-cpu-a-linux-kernel-debugging-story/02-flow.svg" caption="两次扫描规则：页因缺页被带上访问位放进 inactive 链表，第一轮扫描只能把它标记为 referenced，只有第二轮仍未被访问才可能真正回收——所以每次回收都要把整条链表扫一遍。" >}}

![Blog_VanishingCPUDiagrams_202503_2_FNL (1).png](https://clickhouse.com/uploads/Blog_Vanishing_CPU_Diagrams_202503_2_FNL_1_bb5e12e5a5.png)

有一点很重要：除非一个页被至少扫描两次，否则它无法被回收——因为页是靠首次缺页（此时访问位已置位）进入 inactive 链表的。此外，除非 cgroup 触到内存上限，否则根本不会对它做扫描。而到了那一刻，所有页已经无从区分：它们都是 inactive 状态，且访问位全是置位的。

## livelock 是怎么发生的 {#the-livelock-explained}

为了看清复现程序里那几次超长停摆期间内核到底在干什么，我写了一个 [`bpftrace` 脚本](https://github.com/serxa/stress_memcg/blob/de6cb9e9cbaff258d503013bab522f7501b0cd29/env.sh.inc#L155-L452)，按每一次 `mmap_lock` 的获取-释放周期收集所有相关事件与指标。在 COS 109 的 GKE 节点上运行这个脚本，成功捕获了该问题。

```text
=== [READ] mmap_lock hold stats in TID 1891547 COMM r_memory ===
    number of context switches: 2569
         number of preemptions: 0
      reclaim_throttle() calls: 0 WRITEBACK, 0 ISOLATED, 0 NOPROGRESS, 0 CONGESTED
        __cond_resched() calls: 2255178
         shrink_lruvec() calls: 13
           shrink_list() calls: 34172
                      nr_taken: 0
                     nr_active: 0
                nr_deactivated: 0         ⓷
                 nr_referenced: 0
                    nr_scanned: 1093267   ⓵ + ⓶ + ⓷ + ⓸
                  nr_reclaimed: 32        ⓸
                      nr_dirty: 0
                  nr_writeback: 0
                  nr_congested: 0
                  nr_immediate: 0
                  nr_activate0: 0
                  nr_activate1: 564142    ⓶
                   nr_ref_keep: 529093    ⓵
                 nr_unmap_fail: 0
                       runtime: 3699226 us
                      duration: 563997395 us
```

从这个输出可以看出，该线程持有的是 `mmap_read_lock`。读锁乍看无害，但一旦有写者开始等它，问题就来了：此时所有新读者都会被阻塞，直到写者拿到锁——于是一个读者就能垄断 `mmap_lock`。一般来说，`mmap_lock` 在缺页中断期间以读模式获取，在 `mmap`、`munmap` 这类操作里以写模式获取。

这个锁被持有了 **564 秒墙钟时间**，而实际 CPU 执行时间只有 **3.7 秒**，说明该线程平均在与约 150 个其他线程竞争。这与「1000 个线程在 4 CPU 的容器里扫描 file-backed 内存」相符（平均分配的话每 CPU 250 个线程）。该线程从未被非自愿抢占；它是通过 `__cond_resched()` 主动让出 CPU 的，这有时会导致上下文切换，让其他线程得以运行。

在这一个从获取到释放的临界区里，内核扫描了 **1,093,267 个页（约 4.27 GB）**，试图为这个 `cgroup` 回收内存。然而只有 **32 个页 ⓸** 被成功回收，其余要么留在 inactive LRU 链表 **⓵**，要么被移到 active 链表 **⓶**。

我确认了内核确实在 inactive 与 active 链表之间搬页，这正是 Linux 内存管理的工作方式。进程触到上限之前从不做扫描；而一个页至少要扫两次才可能被回收，于是我们必须把所有页都扫一遍。一个页是被移到 active 还是被回收，取决于两次扫描之间它有没有被访问。

对比不同事件之后，证据非常清楚。第一次扫描中，有大量页留在 inactive LRU 链表 **⓵**；第二次扫描时，其中许多被晋升 **⓶**，说明它们在两次扫描之间被访问过。第一次与第二次扫描之间隔了 3 分钟，足够后台线程把几乎所有页至少访问一次，结果几乎所有页都被激活了。回收过程只有在找到可回收对象时才会停止；如果一直不成功就会触发 OOM，但在我们的案例里它成功了——回收了 32 个页。这也终于解释了为什么没有 OOM。

{{< figure src="/images/posts/clickhouse/blog-0035-a-case-of-the-vanishing-cpu-a-linux-kernel-debugging-story/01-loop.svg" caption="livelock 的成因：单次回收要扫完整条链表、却只回收几十个页，而整个回收过程都在持有 mmap_lock 的状态下进行，扫描期间的每一次放行都要等其它上千个线程用完时间片。" >}}

## 能怎么修 {#what-can-be-done-to-fix-the-issue}

现在我们明白了内核里发生了什么，而 Linux 这套机制显然不足以应对这种极端情况，内存管理能力需要改进甚至重做。事实上我们也知道这个内核 bug 在新内核上不会复现。为什么？

要弄清原因，最简单的办法是在健康内核上重复同样的实验并对比结果。走完同样的按获取-释放周期看统计的流程之后，我发现健康内核上有两处不同。

第一，回收过程不再持有 `mmap_lock` 了。这个明显错误的行为已被修掉：新内核会先释放 `mmap_lock` 再开始回收页。种种迹象表明 Amazon Linux 2 就带着这个修复，但在生产环境里无法直接验证，因为它基于内核 5.10——没有上面用到的 vmscan tracepoint。

第二，新内核用了另一套回收机制。内存管理上一个重大变化是引入了 [Multi-Gen LRU（MGLRU）](https://docs.kernel.org/mm/multigen_lru.html)，这是对基于 LRU 的页回收机制的彻底重设计。它随 Linux 6.1 引入，此后越来越多发行版默认启用。我决定试一试，启用这个特性——结果它成了 COS 109 的解药！

如果你的发行版编译时带了 `CONFIG_LRU_GEN`，启用它只需：

```text
echo y >/sys/kernel/mm/lru_gen/enabled
cat /sys/kernel/mm/lru_gen/enabled
0x0007
```

它立即生效，无需重启服务器。我们验证了它在 ClickHouse Cloud 上不引起任何性能退化，并在整个 GCP 机群上启用了它。一切顺利，问题一周没有再出现。我还给团队做了一次简短分享，讲清我的发现和这个修复。经过 8 个月调查，这个故事终于以一个简单易行的修复收尾了。

至少我当时是这么想的。直到同一个告警又响了！

## 最后一个问题 {#one-final-issue}

我很失望，但只能再分析一次。这次发现的情况完全不同——一个几乎产生相同行为的新 bug。CPU 被限流，只在跑内核代码；它又在回收内存，但这次回收逻辑本质不同：走的是 MGLRU。`perf`、`ps` 这类工具工作正常，没有任何挂死。后来我检查发现，`shrink_lruvec` 里对 `mmap_lock` 的调用非常少，绝大多数都不需要这个锁。

意识到面对的是全新情况，我只能从头开始。我先做 CPU profiling：

```text
55.47% [kernel] [k] _raw_spin_unlock_irq
12.05% [kernel] [k] _raw_spin_unlock_irqrestore
```

这说明是某种自旋锁吃掉了全部 CPU，而不是 `shrink_lruvec`。这很意外。进一步调查花了几周，因为问题完全随机出现，而我早先那个复现代码对这个特定案例毫无用处。

不过也不是全无进展。好消息是启用 MGLRU 之后该问题的告警频率大幅下降。又调查了几个案例之后，我找到了线索。

我再次抓到内核栈回溯，最常见的那个如下：

```text
#0  _raw_spin_unlock_irq
#1  evict_folios
#2  shrink_lruvec
#3  shrink_node
#4  do_try_to_free_pages
#5  try_to_free_mem_cgroup_pages
#6  try_charge_memcg
#7  charge_memcg
#8  __mem_cgroup_charge
#9  __filemap_add_folio
#10 filemap_add_folio
#11 page_cache_ra_unbounded
#12 do_sync_mmap_readahead
#13 filemap_fault
#14 __do_fault
#15 handle_mm_fault
#16 do_user_addr_fault
#17 exc_page_fault
#18 asm_exc_page_fault
```

重建倒置火焰图（`#0` 帧在最下方）后可以看到，有几条路径通向这个自旋锁，形态都很相似：

![flamegraph_3.png](https://clickhouse.com/uploads/flamegraph_3_18dfff4943.png)

火焰图里出现的是 `unlock` 而不是 `lock`，这点有点费解——等自旋锁时 CPU 本该花在 `lock` 上。总之，拿到栈回溯后我去看了内核代码。最简单的办法是用一个[在线内核源码浏览器](https://elixir.bootlin.com/linux)，它能让你方便地切换内核版本、查栈回溯里出现的符号。虽然它不索引 GCP 或 AWS 使用的内核代码，但仍然很好用。

我找到了元凶：一个叫 [lru_lock](https://elixir.bootlin.com/linux/v6.1.85/source/include/linux/mmzone.h#L511) 的自旋锁，负责保护 `struct lruvec`。内核会为每个 cgroup 和 node 创建这个结构，它包含 MGLRU 与旧式 active/inactive 链表机制都会用到的字段。MGLRU 特有的函数 `evict_folios` 会在页回收期间获取这个自旋锁。

folio 是一小组连续页，被放在一起管理以降低开销——名字也由此而来。内核允许并发扫描 LRU 链表中的页：首先，线程会[隔离出](https://elixir.bootlin.com/linux/v6.1.85/source/mm/vmscan.c#L5025)一份私有的待扫描页链表；扫描与回收完成后，应当保留的页会被送回原来的 LRU 链表。

在 `evict_folios` 函数里，有两处用到 `lru_lock`。我们观察到这个锁争用严重，因为它在被不断地加锁解锁——但为什么？

这其实不奇怪——回想一下我们有大量并发运行的线程，而每个线程都可能独立执行自己的内存回收过程。任何合格的程序员都知道，若想让 CPU 消耗保持正常，自旋锁只应用在低争用场景。我用 `top` 快速查了一下，发现 3 秒内至少有 138 个线程活跃；按火焰图，84% 的栈回溯都带 `evict_folios` 帧，所以很可能有一百多个线程在不断地对这个自旋锁做操作。

这次调查一周后，Google Support 建议我们启用 MGLRU，但指出它可能无法彻底解决问题。此外，COS 105 的页回收缓慢问题现在已经有了一个[公开 issue](https://issuetracker.google.com/363324206)。我把发现分享给他们，case 随之关闭。我看到修复内核方面没有任何动静，所以只剩两个选项：升级到更新的内核，或者加自动化来检测这类 livelock 并重启 pod。目前我们已经做了存活检测与重启系统。如果你用的是 cgroups v2，有一些[工具](https://facebookmicrosites.github.io/psi/docs/overview)能帮你做类似的事。

> 💡 **译注**：这篇的价值在于两个「失败教训」比结论更可复用。第一个是工具选错会把人带偏：`gdb` 只能看到用户态栈，当 100% 的 CPU 时间已经在内核里时，它给出的「大量栈展开、`libunwind` 相关」的图景完全是假象——这也解释了为什么第一次尝试优化符号缓存毫无效果。第二个是「修复生效」不等于「问题结束」：MGLRU 让第一个 bug 消失、告警变稀，于是第二个症状相似的 bug 被这条告警「藏」了起来，直到频率下降之后才重新显形。所以在排查内核问题时，先用 `perf` 确认 CPU 花在哪个态、再用 bpftrace 确认锁被谁持有多久，比反复猜应用侧更省时间。

## 结语 {#conclusion}

内核 bug 出了名地难处理。识别它们就是挑战——你惯用的工具可能失效，比如 `ps aux` 和 `perf` 挂死；也可能误导你，比如 `gdb` 的 backtrace 永远不含内核栈帧。修复内核 bug 更难，尤其是对我们这些不是内核开发者的人而言。我就不是内核开发者。但我们写的软件永远跑在操作系统之上，理解内核如何工作至关重要。

即便识别出了问题，把内核修复铺开又是另一道坎。在托管 Kubernetes 环境里，你往往被绑在一个无法独立升级的特定内核版本上。

内核 bug 会永远存在——毕竟内核也只是软件。我们能做的最好的事就是做好准备。这段经历教了我很多，不只是排查方法，还有 Linux 内核的内部运作。希望这个故事既有意思也有教益，能让你看清那些在未来遇到类似挑战时有用的工具、技巧和洞察。

如果你想在 GCP 上（或者 AWS、Azure）试试 ClickHouse Cloud，可以在这里开始 300 美元免费试用：[https://clickhouse.com/cloud](https://clickhouse.com/cloud)

## 总结

- **先确认 CPU 花在哪个态，再谈优化**：`perf top` 显示 100% 采样落在内核、`shrink_lruvec` 占 64.28%，这一条就把「应用代码慢」的所有假设排除了。`gdb` 栈回溯不会包含内核帧，用它在纯内核热点上排查必然误判。
- **`ps aux` 挂死是最有价值的线索，而不是干扰**：它卡在读 `/proc/<pid>/cmdline` 需要拿 `mmap_lock`。凡是系统级工具集体失灵，多半指向内核里某个被久持的全局锁，而不是负载太高。
- **持锁时长要看墙钟与 CPU 时间的比值**：564 秒墙钟对应 3.7 秒 CPU，说明这个线程大部分时间在等调度而不是在干活——这正是「持锁休眠」的指纹，也是它比普通慢路径危害大得多的原因。
- **两次扫描规则决定了极端场景下的不可行性**：页必须被扫两遍才可回收，而两次扫描间隔里后台线程会把几乎所有页重新标脏/标记为访问，于是单次回收要扫完整条链表、却只回收 32 个页。这个比例（109 万扫、32 回收）就是 livelock 的量化形态。
- **MGLRU 是缓解而非终结**：`/sys/kernel/mm/lru_gen/enabled` 一行启用、立即生效、无需重启，让第一个 bug 消失；但第二个 bug 换成了 `lru_lock` 自旋锁争用，症状几乎相同。在托管 K8s 上最终只能靠存活检测 + 自动重启兜底。
- **内核分叉让结论不可直接搬用**：同一个 6.1 内核，COS 109 有问题、COS 113 没问题、Amazon Linux 2023 没问题——排查时必须先在目标发行版上复现，不能凭版本号推断。

一句话概括：CPU「消失」是因为它全部花在内核持锁回收内存上，而解开这个谜题的关键不是更聪明的猜测，而是先用 `perf` 把 CPU 定位到内核、再用 bpftrace 把锁定位到 `mmap_lock`、最后用一分钟后可复现的压测把因果钉死。
