# 我们如何在 ClickHouse Managed Postgres 里配置 huge pages

> 原文标题：How we configure huge pages in ClickHouse Managed Postgres
> 原文链接：https://clickhouse.com/blog/huge-pages-clickhouse-managed-postgres
> 发布日期：2026-07-14
> 原文作者：Kaushik Iska

---

## 核心要点

- 操作系统以 4KB 为粒度分发内存，CPU 用 TLB 缓存「虚拟地址→物理地址」的翻译结果；huge page 把同样一块内存以 2MB 或 1GB 为单位管理，一个页表项最大能覆盖 **262,144 倍**的范围。
- Postgres 对页大小异常敏感：`shared_buffers` 是一整块共享内存，每个 backend 进程都要用自己的页表映射它。4KB 页下 100GB 缓存会让每个 backend 花掉约 200MB 页表，100 个连接就是 20GB 内存；换 2MB huge page 后只需几十 MB。
- ClickHouse Managed Postgres 的做法是三件事：**提前预留**（机器内存的 1/4，与 `shared_buffers` = 25% RAM 的规则对应）、**拒绝降级**（`huge_pages = 'on'` 而非默认的 `'try'`）、**按实测对齐**（用 `postgres -C shared_memory_size` 量出整段共享内存的真实大小）。
- 实测（`r7i.4xlarge`、16 vCPU、128GB、Postgres 16、`shared_buffers = 32GB`、15.6GB 表全量预热）：4KB 页下页表每连接增长 **31.1MB**，200 连接达到 **6.12GB**；2MB huge page 下 200 连接只花 **111MB**，约每连接 0.5MB。
- 吞吐也有提升但幅度小得多：100 客户端只读 pgbench 从 373,083 TPS 提升到 418,087 TPS，**约 12%**；真正的结构性变化在内存侧——页表从「随连接数线性增长」变成「基本持平」。
- 之所以要 `'on'` 而不是 `'try'`：默认值会在日志里什么都不写地静默退回到 4KB 页，上面所有收益无声消失；启动时直接失败是可诊断的，静默降级通常几个月后才被 profiler 发现。

## 导读

这篇文章回答一个很窄但很实际的问题：在托管服务里，huge pages 到底该怎么配才能长期生效，而不是只在刚装好的机器上生效。答案分三段——在内存碎片化之前预留页池、把 `huge_pages` 钉成 `'on'` 让坏配置在启动时就暴露、再用 Postgres 二进制自己报出的段大小把 `shared_buffers` 对齐到页池。文中有一台单机 EC2 的实测：把 15.6GB 的表全量预热，然后按 25/50/100/200 个连接采样内核的 `PageTables` 计数，对比 4KB 页与 2MB huge page。读完之后你不仅能判断自己的实例该不该开 huge page，还知道为什么「按 25% 内存预留」这种经验规则必须再经过一次实测修正。

---

什么是 huge page，它为什么对 Postgres 重要？操作系统以 4KB 页为单位分发内存，而 CPU 会维护一小份「虚拟地址→物理地址」翻译的缓存，也就是 TLB。huge page 就是把同一块内存用大得多的单位来管理——2MB 或 1GB——于是一个页表项最大能覆盖 262,144 倍的范围。

Postgres 对页大小的敏感程度不太寻常。它的缓存 `shared_buffers` 是一整块共享内存段，每个 backend 进程都要通过自己的页表去映射它。在 4KB 页下，100GB 缓存会让每个 backend 付出约 200MB 的页表项开销，于是 100 个连接光页表就烧掉 20GB 内存；用 2MB huge page 则只需几十 MB。而一个 TLB 只能装几千条翻译，4KB 页下这点容量只够覆盖缓存里几 MB，所以每个 2MB 页给一个 TLB 槽位带来 512 倍的触达范围，热点工作集留在 TLB 里，读操作不再卡在页表遍历上。

在 ClickHouse Managed Postgres 里，每个 server 的 buffer cache 都跑在 huge pages 上。要让它稳定成立需要三块拼图：提前预留页、没有页就拒绝运行、以及把 `shared_buffers` 调到让整段共享内存恰好落在预留池里。

![](https://clickhouse.com/uploads/hugepages_postgres_jul2026_image1_e990803005.png)

## 预留页 {#reserving_the_pages}

机器内存的四分之一被预留为 huge pages，与基础配置里 `shared_buffers` = 25% RAM 的规则对应。预留发生在 Postgres 启动之前，并且会先冲刷缓存、压实内存，好让内核还能找到连续的 2MB 块：

```bash
echo 'vm.nr_hugepages = <target>' > /etc/sysctl.d/10-hugepages.conf
sync
echo 3 > /proc/sys/vm/drop_caches
echo 1 > /proc/sys/vm/compact_memory
sysctl --system
```

随后用 `/proc/meminfo` 里的 `HugePages_Total` 核对分配结果，如果内核给不出足够的页，provisioning 直接失败。只有在内存未碎片化时才能可靠地预留 huge pages；在一台已经承受过负载的机器上，同样的请求会例行失败。

## 没有 huge pages 就不运行 {#refusing_to_run_without_them}

Postgres 被钉在 `huge_pages = 'on'`，所以它要么拿到页，要么拒绝启动。默认值 `'try'` 会在日志里什么都不写的情况下静默退回 4KB 页，上面描述的所有好处就此无声消失。启动时的拒绝是可诊断的；静默降级通常几个月后才被发现，而且往往是被 profiler 发现的。

还有一个运行期检查。postmaster 的 `/proc/<pid>/status` 记录了它的地址空间中有多少落在 hugetlb 页上；在下面这台演示机上它显示：

```bash
$ grep HugetlbPages /proc/<postmaster pid>/status
HugetlbPages:   700416 kB
```

在一台本该使用 huge pages 的服务器上看到 `HugetlbPages: 0`，意味着降级已经发生了。

## 按页大小调整 shared_buffers {#sizing_shared_buffers_to_the_page}

Postgres 的共享内存段比 `shared_buffers` 更大：它还带有 buffer descriptor、WAL buffer 和锁表。在下面这台演示机上，`shared_buffers = 32GB` 会产生 32.75GB 的段，约 750MB 的额外开销。如果 `shared_buffers` 单独就填满了预留池，整段就装不下，`'on'` 会拒绝启动。调整分两趟：先把 `shared_buffers` 指向整个页池，然后问二进制——注意不是启动服务器——整段实际要花多少：

```bash
postgres -D <datadir> -C shared_memory_size
```

把这个差值从 `shared_buffers` 里减回去，向下取整到整 8KB 块，然后写进配置：

```bash
# conf.d/002-hugepages.conf
huge_pages = 'on'
huge_page_size = 0        # use the system default, 2MB
shared_buffers = <measured fit>kB
```

这个额外开销是量出来的而不是假设出来的，因为它会随版本和设置变化；而且在较大的尺寸上测量，误差落在预留量的下方几页处，是偏安全的方向。预留池和其余内存随后分开记账：huge pages 不计入内核的 commit limit，所以内存 overcommit 是针对剩下的 75% RAM 来调的。

{{< figure src="/images/posts/clickhouse/blog-0552-huge-pages-clickhouse-managed-postgres/01-flow.svg" caption="让 huge pages 在托管环境稳定生效的三个动作：启动前预留并对账、用 'on' 把降级变成启动失败、再用二进制自报的段大小把 shared_buffers 对齐到页池。" >}}

## 在真实硬件上看效果 {#seeing_it_on_real_hardware}

我们把关于页表的说法放到一台 EC2 单机上验证：`r7i.4xlarge`（16 vCPU、128GB）、Postgres 16、`shared_buffers = 32GB`，以及一个 pgbench 数据集——其中 15.6GB 的 `accounts` 表用 `pg_prewarm` 全量装进缓存。接着每个测试连接对这张表做一次完整的顺序扫描，使它的 backend 触碰到每一个已缓存页并构建出完整的页表映射，然后保持连接不关。我们在 25、50、100、200 个连接时从 `/proc/meminfo` 采样内核的 `PageTables` 计数，4KB 页与 2MB huge page 各做一遍。同一台机器、同一份数据、同一种访问模式，唯一变量是页大小。

![](https://clickhouse.com/uploads/hugepages_postgres_jul2026_image2_d02cfccbc0.png)

4KB 页下，页表每连接增长 31.1MB，与算术吻合（15.6GB 被触碰的缓存 / 4KB 页 × 每项 8 字节 = 31.2MB），在 200 连接时达到 6.1GB——为 15.6GB 数据做记账，花掉了这么多内核内存。换成 2MB huge page，同样的 200 连接只花 111MB，约每连接 0.5MB。

| 连接数 | PageTables，4KB | PageTables，2MB huge pages |
| ----: | ----: | ----: |
| 0 | 48 MB | 5 MB |
| 25 | 789 MB | 18 MB |
| 50 | 1.53 GB | 31 MB |
| 100 | 3.06 GB | 58 MB |
| 200 | 6.12 GB | 111 MB |

`huge_pages = 'on'` 的行为同样可见。在没有预留页池的情况下，Postgres 拒绝启动并说明原因：

```bash
FATAL:  could not map anonymous shared memory: Cannot allocate memory
HINT:  This error usually means that PostgreSQL's request for a shared
memory segment exceeded available memory, swap space, or huge pages.
```

吞吐也会动，只是没有内存那么剧烈：100 个客户端的只读 pgbench 在 4KB 页上跑到 373,083 TPS，在 2MB huge page 上跑到 418,087 TPS——在其余条件完全相同的机器上相差 12%。真正的结构性变化在内存侧：页表要么随连接数线性增长，要么基本持平。

> 💡 **译注**：为什么这里一定要强调「按实测而不是按经验公式」？因为 `shared_buffers` 与整段共享内存之间的差值包含了 buffer descriptor、WAL buffer、锁表等多项，它随 Postgres 版本和 `max_connections` 之类设置变化，任何写死的百分比都会在某些版本上失效。而 `huge_pages = 'on'` 把这种失效变成启动即失败，所以「量出来」和「不许降级」必须配套使用——只做其中一件，问题要么静默发生，要么在升级时集中爆发。

## 结论 {#the_takeaway}

huge pages 把 `shared_buffers` 从「每个连接都要交一份页表税」变成一块平坦的、对地址翻译友好的缓存。在碎片化之前预留页池、用 `huge_pages = 'on'` 让坏配置在启动时就失败而不是静默劣化、再用 postgres 二进制自己报出的数字把段大小对齐到预留量——这三件事才是让这套配置在生产环境长期成立、而不只是在新机器上成立的原因。

---

## 总结

- **机制**：4KB 页下每个 backend 都要为整块 `shared_buffers` 建自己的页表，页表随连接数线性增长；2MB huge page 让同样的映射缩小 512 倍，同时提高 TLB 命中率。
- **量化收益**：实测 15.6GB 预热表、200 连接时，页表从 6.12GB 降到 111MB；吞吐提升约 12%，说明主要收益在内存与可预测性，而不是单看 TPS。
- **三个必做动作**：启动前预留页池（并核对 `HugePages_Total`）、钉住 `huge_pages = 'on'`、用 `postgres -C shared_memory_size` 量出整段大小再回填 `shared_buffers`。
- **别用 'try'**：静默退回 4KB 页不会留任何日志痕迹，`HugetlbPages: 0` 是唯一的事后证据，通常几个月后才被发现。
- **记账要分开**：huge pages 不计入内核 commit limit，overcommit 只针对剩下的 75% RAM 调，否则会把「页池已预留」和「还能分配多少」混成一笔账。
- **适用边界**：这套配置在 `shared_buffers` 占内存很大、连接数较高时收益最明显；小实例或连接数很低时，页表开销本来就不是瓶颈。

一句话概括：huge pages 不是一条调优开关，而是「提前预留 + 不许降级 + 按实测对齐」三件事组成的契约，缺一件就退化成只在干净机器上成立的偶然结果。
