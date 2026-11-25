# Vitess 9 发布

> 原文标题：Announcing Vitess 9
> 原文链接：https://www.cncf.io/blog/2021/01/26/announcing-vitess-9/
> 发布日期：2021-01-26
> 原文作者：Alkin Tezuysal

---

## 核心要点

- Vitess 9 正式发布；因为 8.x 阶段没有出现重大问题、也就没发过补丁版本，本轮的精力被整体转移到**兼容性**与**常见框架的采用**上。
- 兼容性目标是「MySQL 能接受的查询，Vitess 都要接受」，本轮重点覆盖 `SET` 与 `information_schema` 查询，并重构了 query serving 模块的若干部分。
- 值得注意的是 reserved connections 仍**默认关闭**，官方建议先在测试环境验证所有查询与框架再上生产。
- VReplication 增强了日志与指标以便调试卡住/失败的工作流，JSON 列支持被重写后达到功能完整，并引入实验性的 v2 版本工作流 CLI。
- Online Schema Changes 改动最大：语法改为标准 `ALTER TABLE`，用 `@@ddl_strategy` 会话变量或 `-ddl_strategy` 参数选择 `direct` / `gh-ost` / `pt-osc`。
- 安全相关的细节：Online DDL 的 `DROP` 会被改写为 `RENAME` 送进 lifecycle 机制，表先搁置一段时间再缓慢清理，避免一次 drop 把数据库锁死。

## 导读

这是一篇版本发布公告，信息密度集中在三处：兼容性、迁移（VReplication）、以及 Online Schema Changes 的语法重构。它回答的问题是「9.0 相比 8.x 到底变了什么」——答案不是新功能列表，而是把稳定性红利换成了兼容性覆盖与在线 DDL 的可用性。对已经在跑 Vitess 的团队，最需要留意的是 DDL 语法与策略变量的变更，以及 reserved connections 依旧不能默认开。读完之后，你能判断升级前该在测试环境重点验证哪几类查询。

---

我代表 Vitess 维护者，很高兴宣布 [Vitess 9](https://github.com/vitessio/vitess/releases/tag/v9.0.0) 正式可用。

## **主要主题**

在这个版本里，Version 8 成功发布之后，我们把重点放在让 Vitess 更稳定上。期间没有报告重大问题，因此 Version 8 也没有发布补丁。这让我们得以把兼容性、以及常见框架的采用作为优先级往前推。所有改进都汇总在 Release Notes 里。请仔细阅读，并通过 [GitHub](https://github.com/vitessio/vitess/issues) 报告问题。我们想特别强调本次发布的以下几个主题：

### **兼容性（MySQL、框架）**

我们在持续做的一件事，是确保 MySQL 接受的查询 Vitess 都能接受。本次发布里我们持续关注 `SET` 与 `information_schema` 查询，以及其他常见与复杂的查询。query serving 模块的几个部分被重构，以便后续继续增强兼容性。

请注意，reserved connections 仍未默认开启，你应该计划先在测试环境验证，确认你所有的查询与框架都被支持，再在生产里启用。

> 💡 **译注**：为什么 reserved connections 这种「更贴近 MySQL 行为」的能力反而默认关闭？因为 Vitess 是分片代理，一条连接背后可能对应多个底层 MySQL 连接。reserved connection 意味着把一条客户端连接**钉死**在某一个 tablet 的连接上，以便承载会话级状态（临时表、`GET_LOCK`、用户变量等）。这会牺牲连接复用与负载均衡的灵活性，并且在故障切换时需要重建整个会话。所以它是「兼容性换弹性」的开关，必须由使用方按自己的查询形态来决定是否打开，而不是默认全开。

### **迁移**

VReplication 增加了更完善的日志与指标，用于帮助调试停滞与失败的 VReplication 工作流，也提升了对其他运维与性能问题的可见性。

VReplication 对 JSON 列的支持此前并不完整，经过重构现在功能上已完整。

引入新版本（v2）的 VReplication 工作流 CLI 命令。这些命令基于用户体验与反馈做了功能与交互改进。它们被标记为实验性（但功能完整），我们欢迎关于进一步改进的反馈与建议。

### **创新**

我们在简化[在线表结构变更（Online Schema Changes）](https://vitess.io/docs/user-guides/schema-changes/)上做了大量推进。

- **语法变更**：online DDL 的语法已变更并定稿。我们引入 **@@ddl_strategy** 会话变量，或 **-ddl_strategy** 命令行参数，用来决定迁移是以普通方式（**direct**）执行，还是在线执行（**gh-ost** 或 **pt-osc**）。此外，迁移现在使用标准的 **ALTER TABLE** 语法。
- **更好的审计**：一次迁移现在会关联一个*上下文（context）*，以及发起它的 *vttablet* 的身份。
- **更好的管理**：可以按 context 列出迁移，也可以取消所有待处理的迁移。对于因 failover 而失败的迁移，Vitess 会自动重试。
- **更多语句**：online DDL 现在也支持 **CREATE** 与 **DROP** 语句。这让我们能把同一 context 下的迁移归组管理。
- **安全、惰性、受管理的 DROP**：online DDL 的 **DROP** 语句会被转换成 **RENAME** 语句，从而把表送进 lifecycle 机制：表被搁置保管一段时间，然后缓慢、安全地清理并删除，不会让数据库被锁死。多表 **DROP** 语句会被展开成多个独立的单表操作。

和往常一样，在生产使用任何新特性之前，请先在测试环境验证。

### **文档**

为 Vitess 新采用者编写了两份新的用户指南：

- VSchema 与 Query Serving：[https://deploy-preview-664–vitess.netlify.app/docs/user-guides/vschema-guide/](https://deploy-preview-664--vitess.netlify.app/docs/user-guides/vschema-guide/)
- 在生产中运行 Vitess：[https://deploy-preview-664–vitess.netlify.app/docs/user-guides/configuration-basic/](https://deploy-preview-664--vitess.netlify.app/docs/user-guides/configuration-basic/)

本次发布还有一份简短的不兼容变更清单。我们建议你花点时间读一下 release notes，看看其中是否有会影响你的项。

请下载 [Vitess 9](https://github.com/vitessio/vitess/releases/tag/v9.0.0) 试用！

## 总结

- 9.0 的定位是「把 8.x 的稳定红利换成兼容性与可用性」，所以没有大量新特性，重点在 query serving 与 online DDL 的重构。
- 升级前必须过一遍的三件事：`SET` / `information_schema` 类查询的行为、online DDL 的新语法（`@@ddl_strategy` 或 `-ddl_strategy`）、以及不兼容变更清单。
- reserved connections 仍非默认，这条不是小事——如果你的应用依赖会话级状态，必须先做测试环境验证再开。
- `DROP` 改写为 `RENAME` 再走 lifecycle 是最值得记住的运维细节：它把「删表」这个高风险动作变成了「先搁置、再清理」，代价是磁盘上会短期留存待清理的表。
- v2 版工作流 CLI 明确标为实验性，适合尝鲜与提反馈，不适合直接放进无人值守的生产流水线。
