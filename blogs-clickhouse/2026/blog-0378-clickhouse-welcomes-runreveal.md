# ClickHouse 欢迎 RunReveal 加入

> 原文标题：ClickHouse welcomes RunReveal
> 原文链接：https://clickhouse.com/blog/clickhouse-welcomes-runreveal
> 发布日期：2026-09-16
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 已完成对 **RunReveal** 的收购，后者是构建在 ClickHouse 之上的安全数据平台。
- 安全数据的特点是高吞吐持续写入、保留期以年计、查询必须在分析师还在看屏幕时就返回，这类负载几乎比任何其他场景都更压榨数据库。
- 对已经在 ClickHouse 上做安全产品的公司，ClickHouse 声明自己仍是中立底座，此次收购带来的是更锐利的参考架构、更清晰的 schema 与保留期设计指导。
- 对安全团队，RunReveal 继续以 **bring-your-own-database** 模式提供，数据留在客户自己控制的 ClickHouse 集群里。
- 对 RunReveal 既有客户，这是一次加速而非中断，平台继续受支持，合同条款不变。
- 下一步重点是把 RunReveal 在 agentic investigation 上的经验（代理跨数据源狩猎、提出并调优检测规则、把调查推进到结论）反哺平台整体。

## 导读

这篇文章回答的是一个很直接的问题：ClickHouse 收购 RunReveal 之后，三类相关方分别会受到什么影响。结论是三方都不受损——做安全产品的公司拿到更强的底座支持，安全团队可以选择让数据留在自己的集群里，RunReveal 客户则继续按原合同使用平台。真正值得关注的不是交易本身，而是作者对「安全数据为什么难」的拆解：难点不在数据量，而在写入模式、保留期和查询时限三者的叠加。读完你能理解为什么越来越多安全厂商把反欺诈、实时检测、DLP 和威胁情报引擎建在 ClickHouse 上。

---

![ClickHouse + RunReveal](https://clickhouse.com/uploads/CH_Run_Reveal_Dark_b39772abfd.png)

安全是企业中最大、也是增长最快的数据负载，今天我们完成了对 [RunReveal](https://runreveal.com/) 的收购。他们在 ClickHouse 之上构建了一个安全数据平台，如今这份专业能力进入公司内部，让 ClickHouse 在这个领域对所有人都更好。

### 安全是一个数据问题

让安全数据变难的并不只是体量，还有负载的形状：云审计日志、身份事件、终端遥测、网络流量。安全数据对数据库的压榨几乎超过任何其他场景——持续的高吞吐写入、以年计的保留期，以及必须在分析师还盯着屏幕时就返回的查询。

底层数据库的能力和效率，决定了团队能负担得起保留多少数据，也决定了分析师多久能拿到答案。这也是为什么越来越多[网络安全公司](https://clickhouse.com/user-stories?vertical=7)把反欺诈、实时检测引擎、数据防泄漏和威胁情报引擎建在 ClickHouse 上。RunReveal [选择](https://clickhouse.com/blog/runreveal-is-building-the-ridiculously-fast-security-data-platform-on-clickhouse) ClickHouse 的原因也是一样的：存储效率、大规模下的查询速度，以及一个能同时覆盖安全信号与安全流程的灵活数据平台。

**致已经在 ClickHouse 上构建安全产品的公司**。我们仍然是一个中立的底座，只有构建在我们之上的安全产品公司成功了，我们才算成功。把安全领域的专业能力纳入内部，会让我们更好地支持你们：更锐利的参考架构、关于 schema 与保留期设计的更好指导，以及一条从你们的需求通向数据库路线图的更清晰的路径。

**致正在评估 ClickHouse 的安全团队**。RunReveal 仍然可用，采用 bring-your-own-database 模式，安全数据存放在你自己控制的 ClickHouse 集群中。如果你想看看两者结合后的体验，请联系你的客户团队或[联系我们](https://clickhouse.com/company/contact)。

**致 RunReveal 客户**。这是一次加速，而不是中断。平台继续受到支持，你们的合同条款保持不变。

### 接下来

随着 AI agent 开始在企业系统间执行操作，安全数据就成了「这些 agent 做过什么」的记录，也是防御机器速度威胁的基底。RunReveal 团队在 agentic investigation 上做的工作，包括让 agent 跨数据源狩猎、提出并调优检测规则、把一次调查推进到结论，是我们在 ClickHouse 上见过的最有意思的实践之一。过去分析师要花几小时的调查，需要变成几秒钟内完成。我们预期这些经验会影响我们如何在整个平台上支持 agentic analytics——既服务我们自己的产品，也服务那些在我们之上构建自己产品的公司。

订阅[我们的 newsletter](https://discover.clickhouse.com/newsletter.html)，获取关于平台的后续更新。

> 💡 **译注**：为什么强调「bring-your-own-database」和「中立底座」？因为安全数据（审计日志、身份事件）通常受合规约束，很多团队不能把原始日志交给第三方 SaaS。保留 BYO 模式意味着收购不会把 RunReveal 变成「只能把数据托管在 ClickHouse 云上」的产品，客户依然可以把数据放在自己运维的集群里，只把查询与检测逻辑交给平台。这也是 ClickHouse 能同时服务「自建安全平台的公司」和「直接采购安全产品的团队」的前提。

## 总结

- 收购对象 RunReveal 本身就是 ClickHouse 的用户，这类「把最懂某个负载的团队收进来」的路线，目标是反哺底座而不是替换底座。
- 安全数据的三个硬约束——持续高吞吐写入、多年保留、交互式查询延迟——决定了选型时存储效率与查询速度比功能清单更重要。
- 对生态的承诺是可验证的：中立底座、BYO 数据库、既有合同不变，三点都不涉及强制迁移。
- 后续方向是 agentic investigation：把「跨源狩猎、提出并调优检测、推进到结论」这类原本以小时计的工作压到秒级。
- 如果你在评估安全分析平台，这篇公告的信息量小于它引用的 RunReveal 用例文章，建议接着读那篇看具体架构。
