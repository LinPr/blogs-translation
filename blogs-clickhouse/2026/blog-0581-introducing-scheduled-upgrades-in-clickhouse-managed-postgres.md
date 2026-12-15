# 正式发布 ClickHouse Managed Postgres 的计划内升级

> 原文标题：Introducing Scheduled Upgrades in ClickHouse Managed Postgres
> 原文链接：https://clickhouse.com/blog/introducing-scheduled-upgrades-in-clickhouse-managed-postgres
> 发布日期：2026-09-03
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse Managed Postgres 现在支持设置**维护窗口**：平台升级只在你选定的时间段内落地，而不是下一个版本一就绪就立刻推。
- 时间窗口按 **UTC** 选择，时长 **2 小时**；Enterprise 套餐还能进一步限定到一周中的**具体哪几天**。
- 窗口只约束「平台自己发起的维护」：Postgres 小版本升级（bug 修复与安全补丁）、Managed Postgres 功能更新（原生 CDC、可观测性、扩展）、以及底层操作系统与系统组件的补丁。
- 有三类操作**不受窗口约束**：用户自己发起的变更立即生效；磁盘使用率超过 **90%** 时立即扩存储；只读副本没有自己的计划，跟随主库一起升级。
- Scale 与 Enterprise 组织**默认即可用**，无需 opt-in；Basic 套餐会显示该设置及所需套餐，方便升级前了解。
- 设置路径：Postgres 服务 → Settings → Configuration → Scheduled upgrades → Configure schedule。

## 导读

托管数据库总要打补丁，但在「所有人共用一个时间窗」的模式下，维护很可能撞上某些客户的重负载时段。这篇短文介绍 ClickHouse Managed Postgres 新增的维护窗口设置：你能把升级锁定在一天中负载最低的两个小时内，Enterprise 还能指定星期几。文章同时明确划出了窗口**不**覆盖的三种情况——自助变更、磁盘告急的紧急扩容、以及跟随主库的只读副本——这几条才是运维真正要记住的部分。如果你在管生产 Postgres 的变更节奏，这页内容五分钟能读完，能省下不少「为什么昨晚两点磁盘被扩了」的排查。

---

> ClickHouse Managed Postgres 现在允许你设置维护窗口，平台升级会落在你选择的时间窗口内，而不是下一个版本一就绪就随时落地。

托管数据库会被定期打补丁。这可能是带 bug 修复与安全补丁的 Postgres 小版本升级；可能是 Managed Postgres 的功能更新，比如原生 CDC、可观测性和扩展；也可能是底层操作系统与系统组件的补丁。这些工作总得在某个时点应用，而在此之前，这个时点对所有人是同一个。给所有人一个统一的时间窗行不通，因为它可能正好和某些客户的重负载时段重叠。理想情况下，你希望能选在预期负载最低的窗口。

[计划内升级（Scheduled upgrades）](https://clickhouse.com/docs/products/managed-postgres/upgrades)把这个决定交给你。你可以选一个 **UTC** 时区的两小时窗口，平台维护就安排在这个窗口内。在 Enterprise 套餐上你还能进一步收窄，指定维护最不打扰业务的星期几。

## 设置一次计划 {#setting_one_up}

打开你的 Postgres 服务，进入 Settings → Configuration。

![Managed Postgres 的 Settings → Configuration 页面](https://clickhouse.com/uploads/scheduled_upgrades_sep2026_image1_23c7fda70e.png)

在 Scheduled upgrades 下面点击 Configure schedule，选择一个时间段。可选地选中它适用的星期几，然后保存。

![配置维护窗口：选择时间段与（可选）星期几](https://clickhouse.com/uploads/scheduled_upgrades_sep2026_image2_highres_padded_fcdc1195ee.png)

服务设置页随后会用平实的语言展示这个计划，同一个按钮可以重新打开它进行修改。如果你想清掉这个窗口，选择“No maintenance window”，维护就回到「下一个版本一就绪就应用」的状态。

## 窗口覆盖什么 {#what_the_window_covers}

维护窗口管的是**平台维护**——由我们发起的升级和补丁。它有意不是一个通用的冻结开关，有三种情况落在窗口之外：

- 你自己发起的变更立即生效。调整服务规格、升级它的 Postgres 版本、或者重启它，都不会等到窗口打开才执行。
- 紧急容量处理。如果服务磁盘使用率超过 **90%**，存储会被直接扩容，不做等待。为了守住窗口而把磁盘写满并不值得。
- 只读副本不带有自己的计划。它们跟随所属的主库一起升级，这也是为什么这个设置不会出现在它们上面。

> 💡 **译注**：为什么维护窗口要刻意留出「容量例外」而不是做成绝对的免打扰？因为磁盘写满属于**不可恢复**故障——它会让数据库直接不可写，恢复代价远高于一次计划外的扩容抖动。同理，用户主动发起的变更是「已授权操作」，如果也被窗口拦住，就会变成「想救火还得等两小时」。设计窗口时的通用原则是：只拦**可推迟**的动作，对**时间敏感**和**安全性**相关的动作保留旁路，并把这些旁路明确写进文档，否则用户只能靠线上事故去发现它们。

## 可用性 {#availability}

| 套餐 | 两小时窗口 | 指定星期几 |
| :---- | :---- | :---- |
| Basic | — | — |
| Scale | 支持 | — |
| Enterprise | 支持 | 支持 |

[计划内升级](https://clickhouse.com/docs/products/managed-postgres/upgrades)现已对每个 Scale 与 Enterprise 组织开放，无需 opt-in。如果你在 Basic 套餐上，这个设置会显示出来，并标出它所需的套餐，这样你在升级之前就能看到会得到什么。

[计划内升级](https://clickhouse.com/docs/products/managed-postgres/upgrades)给你更多控制与可预测性，让日常的 Postgres 维护落在对你的负载最合适的时刻。

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-1768-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1768)

---

## 总结

- **窗口是「维护时段」而不是「变更冻结」**：它只约束平台发起的升级与补丁，你自己点的那一下立即执行。把这两者混淆，会得出「窗口内不能改配置」的错误判断。
- **UTC 两小时是硬约束**：选窗口时要先换算成团队所在时区，并避开业务高峰与批处理窗口；Enterprise 用「指定星期几」才能把粒度压到真正的低谷。
- **90% 磁盘这条兜底规则优先于窗口**：容量告急时不等待。换言之，窗口不是「无论如何都不动」的承诺，运维仍需自己盯容量趋势。
- **只读副本没有独立计划**：它跟着主库走，所以设置页面上看不到——排查「副本为什么在非窗口时间重启」时要想到这里。
- **Scale 与 Enterprise 默认启用，无需 opt-in**：也就是说升级节奏会立刻开始按你的窗口执行；上线前先确认窗口默认值是否合适。
- 一句话：它把「补丁什么时候来」从供应商的排期变成了你的运维决策。
