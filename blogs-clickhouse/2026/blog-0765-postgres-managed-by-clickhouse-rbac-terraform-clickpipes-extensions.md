# Postgres Managed by ClickHouse 新进展：RBAC、Terraform、ClickPipes、扩展等

> 原文标题：What's new in Postgres Managed by ClickHouse: RBAC, Terraform, ClickPipes, extensions, and more
> 原文链接：https://clickhouse.com/blog/postgres-managed-by-clickhouse-rbac-terraform-clickpipes-extensions
> 发布日期：2026-06-18
> 原文作者：Kaushik Iska

---

## 核心要点

- Postgres managed by ClickHouse 在 5 月进入公开 beta，此后一个夏天发出了一大批改动：**细粒度访问控制、重设计的控制台、Terraform provider、MCP 支持、Stripe 集成、用量计量**，以及栈底层的一串变化。
- 新增**服务级 RBAC**：`View`（只读，含只读 API）与 `Manage`（含配置变更、备份、恢复、PITR、读副本、复制配置）两级权限，不必再为了单个服务把人提成组织管理员。
- **Terraform provider** 进入 alpha，覆盖实例全生命周期（创建、调整规格、HA 变更、配置、密码轮换）以及流式读副本与时间点恢复，已有服务与 CA 证书可作为 data source。
- **pg_clickhouse 换了驱动**：从 clickhouse-cpp 迁到 header-only 的 **clickhouse-c**（这是它的首次公开使用），消除了 C++ 异常与 Postgres 错误处理的冲突，编译产物从 **4.9 MB 缩到 1.4 MB**（x86-64 Linux），且作为普通小版本升级安装，无需重启或 `ALTER EXTENSION UPDATE`。
- **用量计量与计费**在 6 月 15 日按 beta 价启动，Postgres 用量走与 ClickHouse Cloud 相同的计量管道，在 **Usage Breakdown** 页面与 compute、storage、backups、ClickPipes、data transfer 分项并列，可导出 CSV。
- 容量侧改为在 AWS 上做**动态容量预留**，按当前用量分配与调整 On-Demand Capacity Reservations 并跨可用区铺开，降低开通、扩容、VM 回收时拿不到大规格实例的概率。

## 导读

这是一篇典型的「上线一个季度后的功能盘点」，但它透露的信息比清单本身更有意思：管理面的补齐（RBAC、控制台、Terraform、Stripe、计费）说明这个服务正在从「能用」走向「能交给平台团队托管」，而底层扩展的改动（pg_clickhouse 换用 clickhouse-c、pg_stat_ch 同步迁移）说明 ClickHouse 正在把自己的 C 客户端做成整个 Postgres 扩展族的共同底座。文章末尾的容量预留一节则是一个不太常见但很实际的信号：AI 热潮下大规格实例已经是稀缺资源，供应商必须提前占坑。读完你能知道这个 beta 现在适合承载什么，以及哪些部分还在快速变动。

---

Postgres managed by ClickHouse 在 5 月进入[公开 beta](https://clickhouse.com/blog/postgres-managed-by-clickhouse-beta)。它是一个完全托管、由 NVMe 支撑并与 ClickHouse 原生集成的 Postgres 服务。自那以后，它度过了一个忙碌的夏天。我们交付了细粒度访问控制、重设计的控制台、Terraform provider、MCP 支持、Stripe 集成、用量计量，以及栈更深处的一系列改动。**这些改动背后的共同线索，是朝着「让 ClickHouse Cloud 成为 OLTP + OLAP 最佳数据平台」的深度推进**。下面把所有内容集中在一处。

## 重设计的控制台

现在打开任何一个 Postgres 服务，你会落在一个重设计过的首页，它把你最常查看的信息集中到同一个视图里。这里有一张服务信息卡，有已用存储、活跃连接、磁盘 IOPS 和恢复窗口的概览健康指标，并带有直达 Backups 与时间点恢复的深链接。再往下是一个 Resource usage 区块，用折线呈现你选定时间段内的 IOPS、CPU、磁盘和连接数；以及一个 [Query insights](https://clickhouse.com/blog/postgres-query-insights-clickhouse-cloud) 区块，拆解每秒查询数、查询延迟和操作数。

创建与管理体验的其余部分也得到了同样的处理：

- **重做的创建流程。** 自定义配置步骤被重建，界面更清爽、更少杂乱。
- **更聪明的 region 默认值。** 创建页会预选离你最近的 region，不必再自己去找。
- **缩容安全护栏。** 缩容时，放不下现有数据的规格会被禁用，因此你无法选到会丢数据的目标规格。
- **监控改进。** 现在可以跨指标搜索，配置某个指标也更顺滑。
- **读副本拓扑视图。** 一个新的可视化用可拖拽节点展示主实例与读副本，布局一眼就能看清。

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/02_ux_walkthrough_42a5c8c605.mp4" type="video/mp4" />
</video>

## 细粒度访问控制

Managed Postgres 现在支持细粒度的、按服务划分的访问控制。你不必再为了让同事能操作某一个 Postgres 服务就把他设成组织管理员，而且这套权限在 Cloud Console 与公开 REST API 上的生效方式一致。

有两个级别：

- **View。** 服务内部只读，加上通过公开 API 对该服务的只读访问。
- **Manage。** 完整的管理控制权，包括修改设置、备份、恢复与时间点恢复、读副本，以及复制配置。

有几个让它在实践中真正好用的细节：list 类端点会遵守这些权限，因此每个用户只会看到自己有 view 权限的服务。连接密码这类敏感字段对只有 view 权限的用户隐藏。而现有的组织管理员权限被保留，因此对于当前的管理员来说没有任何变化。

关于如何分配角色、API 权限的完整列表，以及常见团队配置的示例，见 [Managed Postgres RBAC 文档](https://clickhouse.com/docs/cloud/managed-postgres/rbac)。

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/03_rbac_walkthrough_A_1280p_crf28_cf0b21256b.mp4" type="video/mp4" />
</video>

## 基础设施即代码（Terraform）

[ClickHouse managed Postgres 的 Terraform provider](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs/resources/postgres_service) 现已在 alpha 阶段可用。你可以用代码管理一个 Postgres 实例，与其余 ClickHouse Cloud 基础设施放在同一份配置里。它覆盖实例的完整生命周期，包括创建、调整规格、HA 变更、配置与密码轮换，以及流式读副本与时间点恢复。已有服务及其 CA 证书可以作为 data source 使用。

```
resource "clickhouse_postgres_service" "example" {
 name           = "my-postgres"
 cloud_provider = "aws"
 region         = "us-east-1"
 size           = "m6gd.large"

 # High-availability mode ("none", "async", or "sync")
 ha_type = "async"

 tags = {
   environment = "production"
   team        = "data"
 }
}
```

[文档](https://clickhouse.com/docs/cloud/managed-postgres/terraform)里有完整的 schema 和更多示例。它处于 alpha 阶段，因此 provider 会带着 alpha 警告发布，更多能力还在路上。

## 通过 Stripe 开通

你现在可以通过 Stripe 开通 Postgres by ClickHouse 服务。[Stripe Connect](https://stripe.com/connect) 负责支付侧，包括入驻、打款与合规，于是平台与 marketplace 可以为自己的客户提供托管 Postgres，而不必自己造这套管道。用几条命令就能按 Stripe 商品目录里你预期的选项开通实例，例如自定义实例规格、Postgres 版本和 HA 设置。

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/06_stripe_walkthrough_A_1280p_crf28_ce8368acf3.mp4" type="video/mp4" />
</video>

## Postgres 到 Postgres 的迁移

作为 beta 的一部分，我们为 Postgres 服务发布了 Postgres 到 Postgres 的 [ClickPipes](https://clickhouse.com/docs/cloud/managed-postgres/migrations/clickpipes)。这个功能区别于市场上其他工具的地方，是把自动化 schema 迁移作为 pipe 本身的一部分。我们在托管化、自动化的迁移后步骤上也取得了进展，自动序列重置如今已经落进 PeerDB。

我们把细节连同演示写在了另一篇博客里：[ClickPipes Postgres to Postgres](https://clickhouse.com/blog/clickpipes-postgres-to-postgres)。

## 用量计量与计费

Postgres 服务的[计费](https://clickhouse.com/blog/postgres-managed-by-clickhouse-beta#pricing)已于 6 月 15 日按 beta 价格启动。所有 Postgres 服务的用量现在通过与 ClickHouse Cloud 相同的计量管道上报，并与你的其他服务一起显示在 **Usage Breakdown** 页面上。

你会看到按服务拆分的统一明细，横跨 compute、storage、backups、ClickPipes 和 data transfer，并带一张每日用量图，用于在任意时间段内发现趋势与尖峰。与 ClickHouse Cloud 服务一样，所有用量都按标价显示，你可以从图表顶部的标签页钻取到每个维度。

![image3.png](https://clickhouse.com/uploads/image3_befc217831.png)

用量也贯穿到计费体验的其他部分：

- **周期性账单。** Postgres 服务会在你的月度账单里作为行项出现，按用量维度拆分，于是财务团队看到的是 ClickHouse 与 Postgres 合在一张的整合账单。
- **账单 CSV 下载。** 完整的按服务、按天用量明细可以通过 Download CSV 导出，可直接喂进你自己的成本报表、分摊（chargeback）或 FinOps 工具。

想估算某个负载要花多少钱？[价格计算器](https://clickhouse.com/pricing?service=postgres#pricing-calculator)可以让你选一套配置并看到价格。

## 在需求到来之前预留容量

AI 热潮正在快速消耗云上算力，最大的那些实例类型越来越难拿到。即便在我们的规模上，即便与各云厂商有着良好的关系，以我们目前看到的需求水平，容量已经不再是可以视为理所当然的东西。

为了保持领先，托管 Postgres 现在在 AWS 上使用动态容量预留。系统根据当前用量分配并调整 AWS On-Demand Capacity Reservations，并让预留容量跨可用区铺开。当你开通新服务、调整现有服务规格，或故障转移到 standby 时，你需要的实例已经为你留好，包括那些最难拿到的大规格机型。

对你来说，这意味着不必再围绕可靠性做规划。容量是在需求到来之前预留的，而不是等到你需要的那一刻才去请求，这降低了新开通、扩容或例行 VM 回收期间出现容量短缺的概率，也让故障转移在最关键的时候落在正确的实例类型上。

这项能力正在我们的 AWS 各 region 逐步推行。

## 更快、更精简的扩展

这次发布也包含托管 Postgres 背后那些 Postgres 扩展的工作：

- **pg_clickhouse**，即[统一查询层](https://clickhouse.com/blog/introducing-pg_clickhouse)，让应用能横跨 Postgres 事务与 ClickHouse 分析。
- **pg_re2**，把基于 RE2 的正则表达式带到 Postgres，最近到达 v0.2.0。基准见 [re2bench](https://github.com/serprex/re2bench)。
- **pg_stat_ch**，一个把 Postgres 统计信息与查询活动导出到 ClickHouse 的扩展。控制台里你看到的 query insights 与监控就是由它供给的。

本周期最受关注的变化在 pg_clickhouse：它把二进制驱动从 clickhouse-cpp 迁移到新的 header-only [clickhouse-c](https://github.com/ClickHouse/clickhouse-c) 库，这是后者的首次公开使用（见 [C 集成文档](https://clickhouse.com/docs/integrations/c)）。这次切换消除了 C++ 异常与 Postgres 自身错误处理之间的冲突，因此扩展跑在稳定得多的代码路径上。它让扩展直接通过 Postgres 的 memory context 分配内存，而不是横跨两套内存模型；它也去掉了沉重的 vendored 依赖，从而缩短构建时间，并把编译后的扩展在 x86-64 Linux 上从 4.9 MB 缩到 1.4 MB。该版本还修正了 UInt16 值应转换为 int32 而非 int16 的问题，并且它以普通的小版本更新方式安装，不需要 reload、重启或 `ALTER EXTENSION UPDATE`。pg_stat_ch 也做了同样的迁移，于是两个扩展如今都跑在同一个精简客户端上。

## 收尾

所有这些都是在 beta 之后不到一个月内交付的。访问控制、重设计的控制台、Terraform、MCP、Stripe、迁移、计费、容量预留，以及底层的扩展，全都落在这个窗口里。这就是托管 Postgres 的夏季版本。大部分内容归结为一件事：在你的团队已经工作的地方去配合你的 Postgres——从按服务划分的权限和 Terraform，到 MCP、Stripe 和一张整合账单。有几块内容，尤其是 Terraform 和扩展，仍在快速演进，所以可以期待很快有更多更新。

### 开始使用

[注册 ClickHouse Cloud](https://console.clickhouse.cloud/signUp?intent=PG) 即可开通一个 NVMe 支撑的 Postgres 服务，配置到 ClickHouse 的原生 CDC，并用 [pg_clickhouse](https://clickhouse.com/blog/introducing-pg_clickhouse) 在两侧同时查询。每个新账户都包含 300 美元免费额度。想了解更多，请访问 [Postgres managed by ClickHouse 页面](https://clickhouse.com/cloud/postgres)，或直接进入[文档](https://clickhouse.com/docs/cloud/managed-postgres)。

---

## 今天就开始使用

准备好开通一个 NVMe 支撑的 Postgres 服务了吗？

[注册](https://console.clickhouse.cloud/signUp?intent=PG&loc=blog-cta-958-get-started-today-sign-up&utm_blogctaid=958)

---

> 💡 **译注**：为什么把驱动从 clickhouse-cpp 换成 clickhouse-c，值得在功能盘点里单独占一段？因为这不是性能优化，而是**消除一类必然发生的故障**。Postgres 扩展是跑在 Postgres 进程里的动态库，它对错误处理有自己的一套：`ereport`/`longjmp`。而 C++ 的异常栈展开与 `longjmp` 混用，会导致析构函数不被执行、内存上下文泄漏，甚至在跨语言边界上产生未定义行为——这类 bug 往往表现为「偶发的内存增长」或「在某条错误路径后崩溃」，极难定位。改成纯 C 的 header-only 客户端后，扩展只走一套错误路径、只用一套内存分配（Postgres 的 memory context），既堵住了这个坑，也顺带把 4.9 MB 的编译产物压到 1.4 MB，而且不需要用户执行 `ALTER EXTENSION UPDATE`——升级成本被压到了几乎为零，这在托管服务里很重要。

## 总结

- **这个夏季版本的主线是「管理面补齐」**：RBAC、控制台重设计、Terraform、Stripe、计费与用量导出，把服务从「能跑」推进到「平台团队敢托管」。
- **RBAC 只有两级但够用**：`View` 与 `Manage`，且 list 端点会按权限过滤、敏感字段（如连接密码）对只读用户隐藏，现有组织管理员不受影响。
- **Terraform 仍在 alpha**：已覆盖创建、规格、HA、密码轮换、流式读副本与 PITR，但带 alpha 警告、能力还在补，不适合作为唯一的管理路径。
- **pg_clickhouse 换驱动是本期最实的技术改动**：迁移到 header-only 的 clickhouse-c，消除 C++ 异常与 Postgres `longjmp` 错误处理的冲突，编译产物 4.9 MB → 1.4 MB，无需 reload 或 `ALTER EXTENSION UPDATE`。
- **计费从 6 月 15 日起按 beta 价生效**：与 ClickHouse Cloud 共用计量管道，Usage Breakdown 里按服务、按天拆分 compute/storage/backups/ClickPipes/data transfer，可导出 CSV 供 FinOps 使用。
- **容量预留是个值得注意的信号**：大规格实例在 AI 需求下已成稀缺资源，动态预留 Amazon On-Demand Capacity Reservations 并跨 AZ 铺开，直接影响开通与故障转移的成功率。
