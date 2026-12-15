# 给一个「可能还活着」的 Postgres 主库上栅栏

> 原文标题：Fencing a Postgres primary that might still be alive
> 原文链接：https://clickhouse.com/blog/fencing-a-postgres-primary-that-might-still-be-alive
> 发布日期：2026-11-04

---

## 核心要点

- 切换前必须先「栅栏」（fencing）掉旧主库，因为提升一个 standby 只是让它停止确认主库的提交，**并不能阻止旧主库继续接受写入**：单 standby 异步复制、双 standby 的 `ANY 1` quorum 提交、以及客户端自行 `SET synchronous_commit = local/off` 这三种情况都会让旧主库照常提交。
- 栅栏是时间敏感操作，控制平面**并行**发起多种机制，第一个成功就立刻推进切换，谁先成谁算数。
- 裸金属上栅栏是宿主机执行 `timeout 10 sudo ip link set vetho<vm> down`——按 veth(4) 的说法「一端 down，则整对链路 down」，客户端、复制、WAL 上传、SSH 全被切断。
- AWS 上栅栏是强拆用户网卡：每个 Postgres 实例配两块 NIC，管理网卡在 device index 0（不可热拔），用户网卡在 index 1，强制 detach 即可同时掐断新老连接。
- GCP 上栅栏是删除 Dynamic NIC（2025-10-30 GA）：实测最后一个业务报文在请求后 0.7–2.5 秒消失，而 API 自己在 5.0–7.0 秒后才标记完成。
- 设计是 **fail-open**：所有机制都失败时控制平面照样提升 standby，宁可用可用性换一致性——仓库里有一个测试把这个行为钉住了。

## 导读

这篇出自 ClickHouse Managed Postgres 团队在 PGConf.EU 2026 的演讲，回答的是一个容易被忽略的问题：把 standby 提升成新主库，为什么还不足以让旧主库闭嘴。作者逐个拆解了三种环境下栅栏旧主库的手段——裸金属切 veth、AWS 拆 ENI、GCP 删 Dynamic NIC，并解释了每种手段为什么必须在宿主机或云 API 那一层动手，而不是在 Postgres 里动手。文中给出了真实的控制平面日志和 GCP 的实测延迟数据，也坦白了一个不讨喜的设计取舍：所有栅栏都失败时，系统仍然会提升 standby。读完你能判断自己手上的托管 Postgres 在故障切换时是否真的做到了「旧主库不会再写入」，以及该检查哪些默认配置。

---

*本文基于我在 PGConf.EU 2026 的演讲 [「The Primary Is Down. Are You Sure?」](https://www.postgresql.eu/events/pgconfeu2026/schedule/session/8547-the-primary-is-down-are-you-sure/)。*

托管 Postgres 服务在提升一个新的 standby 之前，必须阻止任何可能的连接写入主库。这称为栅栏（fencing），对防止写入丢失或脑裂（split brain）至关重要。

![故障切换的七个步骤：检测、确认、挑一个 standby、栅栏旧主库、提升、DNS 切换，以及 WAL 归档补齐](https://clickhouse.com/uploads/postgres_fencing_nov2026_failover_sequence_4ce8f6cf5e.png)

## 既然已经在提升 standby 了，为什么还需要栅栏？ {#why_do_we_need_to_fence}

要回答这个问题，先得理解一次提升长什么样，以及把一个 standby 变成新主库要经过哪些步骤。请记住，旧主库可能并没有真的宕机。如果存在网络分区——客户端能连上主库，而我们连不上——那么客户端可以继续往旧主库里写入。

以下是这些步骤：

1. 我们执行 `SELECT pg_promote(true, 300)` 来提升 standby。此时这个 standby 停止确认来自主库的提交。

2. 我们刷新 DNS 记录，让新连接去新主库。

这些步骤没有一个能阻止旧主库接受写入，而这可能造成脑裂。DNS 这一环很清楚：在 TTL 过期之前，新客户端仍然可能连到旧主库，而已经连上的客户端就留在那里不动。那「standby 不再确认提交」又为什么不够？有三种情况它救不了场：

1. 如果只有一个 standby，它配置的是异步复制，主库根本不等它。即使有两个 standby，任何会话也能用 `SET synchronous_commit = local` 或 `off` 给自己关掉等待。

2. 如果有两个 standby，我们给它们配的是 quorum 提交（`ANY 1`）。提升其中一个之后，只要另一个 standby 还在 ACK 提交，旧主库照样会提交。

3. 即使两个 standby 完全断开，一个仍然连着旧主库的客户端还是可以发 `COMMIT`。正常情况下 Postgres 会等确认，但如果客户端取消了查询（在 psql 里按 Ctrl+C），或者旧主库崩溃后重启，所有会话都会在旧主库上看到这个提交——因为提交已经写进旧主库的 WAL（write-ahead log）了。这是 [Postgres 同步复制的已知行为](https://www.postgresql.org/docs/18/warm-standby.html#SYNCHRONOUS-REPLICATION)。

因此，我们要在提升 standby 之前，设法让旧主库停止接受任何写入。

> 💡 **译注**：第 3 条是最反直觉的一点——「同步复制」保证的是客户端提交时不丢，而不是「主库一旦被抛弃就不再前进」。`COMMIT` 的 WAL 记录已经本地落盘，confirmation 只是一个网络往返；客户端断开或主库重启后，恢复流程会把已经落盘的提交重放出来。所以栅栏不能靠数据库内部的复制协议来实现，必须从网络层把旧主库与外界切断：这也解释了后文为什么三种环境的栅栏手段全都在 guest 之外（宿主机或云 API）下手。

## 把栅栏期间的停机压到最小 {#minimizing_downtime_during_fencing}

栅栏是时间敏感操作，因为栅栏没完成就不能提升 standby。花在栅栏上的每一秒都直接拉长停机。为了把这段时间压到最小，我们并行尝试多种栅栏手段，第一个顺利完成的就立刻推进切换。

Ubicloud 的控制平面在三种环境下支持托管 PostgreSQL：裸金属、AWS 和 GCP。每种环境都支持通用的栅栏方法，再加上各自平台特有的手段。我们把这些方法组合起来，尽快把旧主库栅栏掉。

> ClickHouse Managed Postgres 跑在[开源的 Ubicloud 控制平面](https://github.com/ubicloud/ubicloud)上，这个控制平面由 [Ubicloud](https://www.ubicloud.com) 和 ClickHouse 共同开发。我们两边团队中有好几位从 Citus Data 和微软时期起就一起做托管 Postgres，我就是其中之一。

## 跨环境通用的栅栏机制 {#common_fencing_mechanisms_across_environments}

先假设控制平面能通过 SSH 访问底层 VM，但 Postgres 本身已经不健康了。这时手上有两件趁手的工具：`pg_stop` 和 `hba`。

`pg_stop` 就是通过 `pg_ctlcluster` 停掉集群，但它在重启这件事上有问题。默认情况下，postgresql-common 提供的 `start.conf` 里把自动启动写死了，而我们保留了这个设置——大多数时候我们希望 VM 重启后 Postgres 实例自动恢复。但这意味着，当我们停掉集群之后，如果 VM 因为任何原因重启，主库就又跑起来了。

`hba` 机制则是写一份新的 `pg_hba.conf` 然后 reload Postgres，所以它能扛住重启。但这些规则只对新连接尝试生效。Postgres [文档](https://www.postgresql.org/docs/18/auth-pg-hba-conf.html)在每种记录类型下都说是该记录「匹配连接尝试」。因此每个已经打开的会话都不会再走一遍 `pg_hba` 校验。这些连接里也包括 PgBouncer 那些长命的 server 连接。所以对已有连接，我们其实什么也没得到。

更进一步，这两种机制都依赖 SSH 可用，也就是控制平面必须能连到底层 VM。如果 VM 本身都不可达，控制平面就需要一个 guest 之外的手段。事情到这里就开始按底层 VM 提供商分叉了。

## 在裸金属上栅栏 {#fencing_on_bare_metal}

在裸金属上，控制平面同时管理着运行 Postgres VM 的那台宿主机。所以我们可以从宿主机上做栅栏。每台 VM 在宿主机上有自己的网络命名空间，两者通过一对 veth 相连。`vethi<vm>` 一端在命名空间内，`vetho<vm>` 一端留在宿主机上。宿主机会把 VM 的公网 IPv4 和 IPv6 地址路由到 `vetho<vm>`，承载复制的加密私有网络也走这一对。

所以栅栏基本上就是在宿主机上执行下面这条命令：

```bash
timeout 10 sudo ip link set vetho<vm> down
```

![裸金属上的栅栏：控制平面在宿主机上把 vetho 端置为 down，这一对 veth 通往 VM 网络命名空间的那一段就被切断了](https://clickhouse.com/uploads/postgres_fencing_nov2026_bare_metal_veth_b7a941c146.png)

[veth(4) 的 man page](https://man7.org/linux/man-pages/man4/veth.4.html)里写着：「当任意一端设备为 down 时，这一对的链路状态即为 down。」客户端、复制、往对象存储上传 WAL，以及控制平面自己 SSH 进 VM，全都走这一对，于是一起被切断。Postgres 在里面继续跑着，但命名空间之外没有任何东西能连到它，而控制平面仍然可以通过宿主机销毁这台 VM。

这个栅栏需要宿主机能响应。如果宿主机不可达，三种机制都会失败，因为 `pg_stop` 和 `hba` 也是通过这台宿主机才能碰到 guest。

## 在 AWS 上栅栏 {#fencing_on_aws}

在 AWS 上，控制平面没有宿主机的访问权，所以它在 guest 之外唯一能做的就是调 EC2 API。我们评估了通过这个 API 做栅栏的三种方式，但没有一种满足需求。

* `stop-instances --force` 很慢，因为它要等一次优雅关机。
  * 自 2025 年 7 月起，`StopInstances` 有一个 [skipOsShutdown](https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_StopInstances.html) 参数可以跳过 OS 关机。我们没用它，因为我们找到的方法实际上更快，而在故障切换的那一刻，时间绝对是不能浪费的东西。
* 安全组（Security group）很快，但有状态，已跟踪的连接仍然保持活跃。
* 网络 ACL（访问控制列表）更复杂，还会创建额外资源，需要额外清理。

最后我们采用的方案是拆掉[网络接口（NIC）](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/using-eni.html)。这能同时掐断已有连接和新连接的流量。问题在于每个 EC2 实例在 device index 0 上都有一个主网络接口，而实例运行期间无法拆掉主网络接口。不过，次网络接口即使在实例运行期间也是可以拆掉的。

于是我们在控制平面里设计成：AWS 上每台 Postgres 服务器都配第二块 NIC。管理网卡在 device index 0，承载控制平面的 SSH。用户网卡在 device index 1，持有公网地址，数据库的 DNS 记录也指向它，客户端和复制流量同样走它。这和 AWS 文档里[管理网络那个例子](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/scenarios-enis.html)正好相反——那个例子里是主接口承担公网流量。

![进入主库 VM 的两条路径：控制平面经管理网卡 SSH 进去，客户端、复制和 WAL 上传走用户网卡——栅栏切断的正是后者](https://clickhouse.com/uploads/postgres_fencing_nov2026_cloud_user_nic_f4c291f288.png)

做栅栏时，控制平面强制拆掉用户网卡：

```ruby
client.detach_network_interface(
  attachment_id: network_interface.attachment.attachment_id,
  force: true,
)
```

[API 参考](https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_DetachNetworkInterface.html)说：「仅在万不得已时（as a last resort）使用 Force 参数，把一个网络接口从故障实例上拆下来。」我们不会重用故障过的主库。控制平面里没有任何地方会再把用户网卡挂回去，它会一直处于拆下状态，直到旧 VM 被销毁，所以在我们的场景里用 force 是没问题的。

下面是一个这套栅栏机制在真实环境里奏效的例子。以下是 AWS 上一次故障切换的控制平面日志：

```shell
21:19:40 respirate.2 | {"ssh":{...,"cmd":"timeout 10 sudo pg_ctlcluster 18 main stop -m immediate","exit_code":2,...,"stdout":"Cluster is not running.\n",...}
21:19:40 respirate.1 | {"ssh":{...,"cmd":"timeout 10 sudo postgres/bin/lockout-hba 18","exit_code":1,...,"stderr":"... command failed: sudo pg_ctlcluster 18 main reload (CommandFail)...
21:19:42 respirate.1 | {"fenced_unresponsive_primary":{...,"mechanism":"detach_nic"},"message":"Fenced unresponsive primary",...}
21:19:42 respirate.2 | {"strand_hopped":{...,"from":"Postgres::PostgresServerNexus.wait_representative_lockout","to":"Postgres::PostgresServerNexus.prepare_taking_over"},...}
```

`pg_stop` 机制没找到运行中的集群，`hba` 也无法 reload，这在一次 SIGKILL 之后是意料之中的。于是 detach 成了唯一成功的机制，standby 随即进入提升流程。13 秒之后，控制平面通过管理网卡取回了旧主库的内核日志，最后一行是这样的：

```shell
2026-08-26T21:19:42,694874+00:00 pcieport 0000:26:00.1: pciehp: Slot(36): Button press: will power off in 5 sec
```

## 在 Google Cloud 上栅栏 {#fencing_on_google_cloud}

在 Google Cloud（GCP）上，控制平面同样没有宿主机的访问权，所以在 guest 之外它只能调 Compute Engine API。我们评估了多种方式，Compute Engine 那些显而易见的选择没有一个能当栅栏用：

| 方案 | 实际发生了什么 |
| :---- | :---- |
| 防火墙 deny 规则 | 「已有连接会持续，其相关流量不受影响。」（[文档](https://docs.cloud.google.com/firewall/docs/firewalls)） |
| 移除外部 IP | 内网地址上的复制照常进行；而在只有一块网卡的 VM 上，控制平面的 SSH 也走这个地址，于是两者一起丢失 |
| 停止或删除 VM | guest 会拿到「最多 120 秒」的关机时间（[文档](https://docs.cloud.google.com/compute/docs/instances/suspend-stop-reset-instances-overview)），且 Local SSD 上的数据会被丢弃。[skipGuestOsShutdown](https://docs.cloud.google.com/compute/docs/instances/decrease-shutdown-time) 可以跳过等待，但在我们的测试里，Google 是在调用后 16 到 19 秒才把 stop 标记为完成 |
| 加一块次网卡 | 普通的次网卡无法拆掉 |

所幸 Dynamic NIC 已于 2025 年 10 月 30 日在 GCP 上[正式可用](https://docs.cloud.google.com/vpc/docs/release-notes)。Dynamic NIC 是普通网卡上的一个 VLAN 子接口。[GCP 文档](https://docs.cloud.google.com/vpc/docs/multiple-interfaces-concepts)说：「新增或移除 Dynamic NIC 不需要重启或重建实例。」它同时说明 Dynamic NIC 与其父网卡共享带宽和队列。

在 GCP 上，nic0 是管理网卡，位于一个独立的 VPC（虚拟私有云网络）中，只允许控制平面 SSH 进入并拒绝所有出向流量。用户网卡是数据库私有子网里 VLAN 2 上的一个 Dynamic NIC，承载公网地址、复制和默认路由。栅栏就是一次 [deleteNetworkInterface](https://docs.cloud.google.com/compute/docs/reference/rest/v1/instances/deleteNetworkInterface) 调用，把用户网卡删掉。

文档只给出了新增 Dynamic NIC 的常见延迟，对删除之后流量何时停止只字未提，于是我们自己测了。在我们的试验里，任何用户流量路径上的最后一个数据包出现在请求发出后 0.7 到 2.5 秒，而 Google 在 5.0 到 7.0 秒后才把该操作标记为完成。

## 当所有选项都失败时 {#when_all_options_fail}

旧主库的状态机会为每种机制各起一个子任务，同时启动：

```ruby
label def lockout
  decr_lockout

  resource.lockout_mechanisms.each do |mechanism|
    bud Prog::Postgres::PostgresLockout, {"mechanism" => mechanism}
  end

  hop_wait_lockout_attempt
end
```

这段代码里，`bud` 启动一个子任务，`hop` 把状态机推进到下一步。每个[子任务](https://github.com/ubicloud/ubicloud/blob/50b3499cf78fb1a07a51d3eada89ecb8b32bdaa3/prog/postgres/postgres_lockout.rb)执行自己的机制，并在命令或 API 调用返回时上报 `lockout_succeeded`。SSH 报错、命令失败或超时、EC2 API 返回错误，都会让它上报 `lockout_failed`。当没有子任务剩下时，不管它们上报了什么，旧主库都算作已被栅栏。standby 每秒检查一次这个状态，然后执行提升。

所以当所有机制都失败时，控制平面仍然会提升。我们是故意这样设计的：设计是 fail-open，而且仓库里有一个测试把这个行为钉住了。更严格的设计会在没有任何栅栏成功时给人发告警，数据库则在有人处理之前处于无主状态。在这个取舍里，我们选了可用性。

{{< figure src="/images/posts/clickhouse/blog-0478-fencing-a-postgres-primary-that-might-still-be-alive/01-flow.svg" caption="lockout 阶段：控制平面为每种可用机制各起一个子任务并行执行，谁先成功谁算数——三种环境的差别只在被调用的那一层（宿主机 ssh、EC2 API、GCP Compute API），状态机代码是同一份。" >}}

> 💡 **译注**：fail-open 在这里的含义不是「忽略风险」，而是把风险控制在「可能脑裂」而不是「必然长时间不可用」。注意日志里那个细节：`detach_nic` 成功的那一刻，旧 VM 其实正在经历 ACPI 电源键断电（`will power off in 5 sec`），也就是说它本来就是垂死的——栅栏的收益在于把「不确定它死没死」变成「确定它碰不到网络」。反过来，如果你的业务不能容忍任何双写，就得把这里换成 fail-closed，并接受「没有栅栏成功就永远没有主库」的后果。

## 结论 {#conclusion}

故障切换的代码在 AWS、裸金属和 GCP 上都一样，栅栏则是每个环境都需要换一套机制的那一步。在 AWS 上，控制平面创建的每台 Postgres 服务器都有第二块网卡，栅栏就是强制拆掉用户网卡。在裸金属上，栅栏是宿主机上的一条 `ip link` 命令。在 GCP 上，栅栏是删除一个 Dynamic NIC。当所有机制都失败时，控制平面仍然会提升，因为设计是 fail-open。

这项工作里还有两件事在控制平面之外同样适用。第一，在使用 postgresql-common 的服务器上，检查 `start.conf` 写了什么，以及一个被停掉的主库在下次开机时会做什么。第二，靠移除网卡实现的栅栏，取决于云厂商能从运行中的 VM 上拆掉哪些网卡。在 AWS 上，是除 device index 0 那块之外的所有网卡；在 GCP 上，只有 Dynamic NIC，因为普通网卡在创建 VM 时就固定了。

---

## 今天就开始使用 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟内即可开始使用 ClickHouse Cloud，并获得 300 美元的免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-2874-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=2874)

---

## 总结

- **提升 standby 不等于旧主库停止写入**。异步复制、`ANY 1` quorum、客户端自己 `SET synchronous_commit = local/off`，以及「提交已落 WAL、客户端断开或重启后重放」这四条路径，都能让旧主库在失去 standby 之后继续接受提交。栅栏必须从网络层切断它，而不是指望复制协议。
- **栅栏手段的选择取决于控制平面的权限边界**。能碰宿主机就切 veth（一条 `ip link` 命令、立即生效、可逆）；只有云 API 就得动网卡（AWS 拆用户 ENI、GCP 删 Dynamic NIC）。`pg_stop` 和 `hba` 只能算补充：前者扛不住 VM 重启，后者对已建立的连接（含 PgBouncer 长连接）无效。
- **时间要并行抢，不要串行试**。多机制同时起子任务、先成功者胜出；AWS 那次实测里前两种机制都失败，detach NIC 在 2 秒内完成栅栏。GCP 侧要按实测而非文档估算——最后一个报文 0.7–2.5 秒消失，但 API 完成标记要 5–7 秒。
- **fail-open 是有意的取舍，需要业务侧确认**。所有栅栏都失败时仍会提升 standby，可能产生双写。不能接受双写的场景应改为 fail-closed（无栅栏成功就不提升），代价是无主时间不可控。
- **两个可以立刻自查的点**：使用 postgresql-common 的机器上确认 `start.conf` 是否为 auto start（否则被停掉的主库会在 VM 重启后自己回来）；确认云上「可热拆的网卡」是哪几块——AWS 是 index 0 以外，GCP 只有 Dynamic NIC。
