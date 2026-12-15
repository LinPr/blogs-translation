# 我们如何在 ClickHouse Managed Postgres 中横向扩展 PgBouncer

> 原文标题：How we scale PgBouncer in ClickHouse Managed Postgres
> 原文链接：https://clickhouse.com/blog/pgbouncer-clickhouse-managed-postgres
> 发布日期：2026-07-01
> 原文作者：Kaushik Iska

---

## 核心要点

- PgBouncer 是单线程的：一个进程只吃一个 CPU 核。在 16 vCPU 的机器上，一个核做完全部连接池工作，另外十五个核心闲置，连接池会远早于 Postgres 先撞到吞吐天花板。
- ClickHouse Managed Postgres 的解法是**跑一组 PgBouncer 进程**，数量按可用核数决定；每个进程用 `so_reuseport` 绑同一个端口，由内核在进程间做负载均衡，客户端始终只看到同一个端点。
- 代价是**查询取消会打错进程**：cancel 请求走新连接，`so_reuseport` 可能把它交给没有该会话的进程。peering 让进程彼此感知，把 cancel 转发给真正持有会话的那个。
- 同机型对比实测（16 vCPU `c7i.4xlarge`）：单进程峰值约 **87k 事务/秒**，256 客户端时反而跌到 **77k**；16 进程组一路涨到约 **336k**，约 **4 倍**。
- CPU 侧的证据同样直白：单进程在压测下被 `pidstat` 钉在约 **97%**（满一个核），整机利用率不到 **10%**；进程组铺开约 **8 个核**，整机约 **52%**。
- 连接上限也随进程组放大：`max_client_conn` 与 `max_db_connections` 都按进程数均分，整体不再超卖 Postgres；小连接数时单进程反而略快（8 客户端 8,910 vs 6,450 TPS），分水岭出现在真并发处。

## 导读

这是一篇纯工程笔记，问题定义得非常窄：PgBouncer 单线程，而机器有多核，怎么办。答案本身不新——`so_reuseport` 是 PgBouncer 官方文档就指出的路子——真正有价值的是它把两个连带问题讲清楚了：取消请求会落到错误进程（需要 peering 转发），连接预算必须按进程数切分（否则整组会超卖数据库）。文章后半段用同一机型、同一 Postgres、同一负载只改「一个进程 vs 十六个进程」这一个变量，把 TPS 和 CPU 两条曲线摆出来，还诚实地标出了小连接数下进程组反而更慢的那一段。读完你能判断自己的连接池是不是已经成了瓶颈。

---

PgBouncer 是单线程的。不管机器有多少核，一个进程只用一个 CPU 核。在 16 vCPU 的机器上，这意味着一个核承担全部连接池工作，另外十五个核闲坐着，而连接池会远早于 Postgres 用尽余量就开始压住吞吐。

在 ClickHouse Managed Postgres 里，我们跑一组 PgBouncer 进程，数量与可用核数成比例。

进程组里的每个进程都启用 `so_reuseport` 绑定同一个端口。内核把进来的连接在进程之间做负载均衡，所以客户端仍然连的是一个端点，根本不知道背后不止一个 PgBouncer。这正是 PgBouncer 官方文档给出的「如何用上多核」的路径：每个进程单线程，而 `so_reuseport` 就是把每个核都用起来的办法。

{{< figure src="/images/posts/clickhouse/blog-0744-pgbouncer-clickhouse-managed-postgres/01-flow.svg"
    caption="PgBouncer 进程组的连接路径：客户端只连一个 host:port，内核靠 so_reuseport 把新连接轮转到不同进程，进程之间通过 peering 转发错投的取消请求，连接预算则按进程数均分后才落到 Postgres。" >}}

![pgbouncer_jul2026_image5.png](https://clickhouse.com/uploads/pgbouncer_jul2026_image5_331a55a410.png)

## 代价：查询取消 {#the-catch-query-cancellation}

Postgres 的取消请求会走一条全新的连接，携带一个 cancel key，与正在执行查询的那条连接是分开的。开了 `so_reuseport` 之后，内核完全可以把这条新连接交给另一个进程，而不是持有该会话的那个进程。于是取消落在一个从没听说过这条查询的进程上，什么也不会发生。

peering 解决了这个问题。进程之间彼此感知，所以当取消落到错误的进程时，它会被转发给真正持有该会话的进程。这样即便任何一条请求都可能落在任何地方，取消在整个进程组范围内依然有效。

池化运行在事务模式（transaction mode）下，因此事务一提交，服务器连接就归还到池中。连接预算也在进程组之间切分：`max_client_conn` 和 `max_db_connections` 都除以进程数，于是整组永远不会超卖 Postgres。

## 在真实硬件上验证 {#seeing-it-on-real-hardware}

我们在完全相同的 AWS EC2 实例上跑了两种配置：连接池用一台 16 vCPU 的 `c7i.4xlarge`，Postgres 用另一台机器，第三台用 `pgbench` 以 select-only、事务池化模式加压。一台连接池机器跑单个 PgBouncer 进程，另一台跑 16 个进程的进程组。相同实例类型、相同 Postgres、相同负载，唯一变量就是一个进程还是十六个。

我们把客户端连接从 8 一路加到 256，测量吞吐量，以及每种连接池实际吃掉了这台 16 核机器的多少。

![](https://clickhouse.com/uploads/pgbouncer_jul2026_image3_b133a69db7.png)

单进程在约 87k 事务/秒处见顶，负载再加就**更差**，到 256 客户端时滑到 77k——所有东西都在争一个核。进程组则一路爬到约 336k 事务/秒，大约 4 倍，因为它有更多核可以爬。

![](https://clickhouse.com/uploads/pgbouncer_jul2026_image2_d80d2830d5.png)

单进程从没超过大约一个核的工作量：压测下 `pidstat` 显示 PgBouncer 进程钉在约 97% CPU，整整一个核，而整个 16 vCPU 机器的利用率不到 10%。进程组铺满整台机器，达到约 8 个核繁忙，而且在 Postgres 和压测机成为瓶颈时它仍有富余。

![](https://clickhouse.com/uploads/pgbouncer_jul2026_image1_b126444a8f.png)

把 256 客户端稳稳压在两台机器上：单进程那台全程 CPU 约 9%，进程组那台维持在约 52%。相同实例类型、相同 Postgres、相同负载。一种配置让机器闲着，另一种让它干活。

![](https://clickhouse.com/uploads/pgbouncer_jul2026_image4_5c07f1bf5e.png)

EC2 自己的 CloudWatch 指标从虚机外部说明了同一件事：压测期间单进程实例平均约 16% CPUUtilization，进程组约 60%。CloudWatch 读出来的数比机内高一点，但差距一样成立：一台你按 16 vCPU 付钱的机器上，单个 PgBouncer 几乎把它全部浪费了。

连接数上限同理。单个进程自己执行自己的 `max_client_conn`，一旦越线，新客户端就被拒之门外：

```bash
FATAL:  no more connections allowed (max_client_conn)
```

把预算切分到进程组，才能提高整体上限，同时让每个进程、以及 Postgres，都留在安全范围内。

| 客户端数 | 单进程 TPS | 单进程整机 CPU | 进程组 TPS | 进程组整机 CPU |
| ----: | ----: | ----: | ----: | ----: |
| 8 | 8,910 | 0.8% | 6,450 | 2.9% |
| 32 | 54,203 | 5.2% | 64,244 | 12.3% |
| 64 | 86,570 | 8.3% | 219,439 | 31.9% |
| 128 | 83,463 | 8.1% | 320,547 | 45.9% |
| 256 | 76,893 | 7.7% | 336,469 | 48.9% |

在只有几个连接的时候，单进程其实挺好，甚至还略快一点——因为没有东西要并行，而进程组的连接被摊得太薄。差距恰好在它该出现的地方打开：真实并发之下，一个核成了墙。

> 💡 **译注**：为什么这点吞吐差值得单独做一套进程组机制？因为 PgBouncer 的位置决定了它是全站必经之路——每个客户端连接、每条回池的服务器连接都要过它。它一旦被单核限住，Postgres 还有多少余量都没意义，故障表现会是「数据库看起来不忙，但应用连接一直排队」。这个坑的隐蔽之处在于：从 Postgres 侧看不出问题，从 CPU 总利用率（不到 10%）也看不出问题，只有在 `pidstat` 里看到那个进程被钉死在一个核上时才暴露。把连接池按核数铺开，等于把这条必经之路从单车道改成多车道。

## 结论 {#the-takeaway}

在连接池本身（而不是 Postgres）成为吞吐上限之前，单个 PgBouncer 是个不错的默认值。按核数规划一个进程组、用 `so_reuseport` 共享一个端口、再用 peering 把进程串起来，就能让连接池重新变回管道而不是瓶颈。

每一台 ClickHouse Managed Postgres 服务器默认都带这套配置。开一台 Postgres 就能看到它工作。

---

## 试用 Postgres managed by ClickHouse

ClickHouse + Postgres 已经成为可规模化应用的统一数据栈。随着 Managed Postgres 在 ClickHouse Cloud 中可用，这个数据栈已经是一个第一天就该做的决定。

[注册](https://clickhouse.com/cloud/postgres?loc=blog-cta-1162-try-postgres-managed-by-clickhouse-sign-up&utm_blogctaid=1162)

---

## 总结

- **PgBouncer 的瓶颈是单核而不是内存或网络**：压测下进程钉在约 97% CPU，而 16 vCPU 整机不到 10%，这是典型的「机器很闲但吞吐上不去」。
- **`so_reuseport` + 按核数铺进程是官方路径**：一个端点对外、内核负责分发，从 87k 涨到 336k 事务/秒，约 4 倍。
- **peering 不是可选项**：没有它，落在错误进程上的取消请求会被静默丢弃，表现为「Ctrl+C 没反应、查询还在跑」。上进程组必须同时配好 peering。
- **连接预算必须除以进程数**：`max_client_conn` 与 `max_db_connections` 若按单进程的值直接乘以进程数，整组就会超卖 Postgres；切分才是扩大总上限的正确做法。
- **小连接数场景别急着上进程组**：8 客户端时单进程 8,910 TPS 反而高于进程组的 6,450 TPS，因为连接被摊得太薄。分水岭在中高并发（64 客户端以上）。
- **这是默认配置而非需要自行调优的选项**：ClickHouse Managed Postgres 每台服务器都自带这套设置。
