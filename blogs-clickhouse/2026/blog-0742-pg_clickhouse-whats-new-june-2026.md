# pg_clickhouse v0.3.2 新特性：Postgres 19、TLS、正则与内存

> 原文标题：What's New in pg_clickhouse v0.3.2: Postgres 19, TLS, Regex, and Memory
> 原文链接：https://clickhouse.com/blog/pg_clickhouse-whats-new-june-2026
> 发布日期：2026-06-23
> 原文作者：David Wheeler

---

## 核心要点

- [pg_clickhouse](https://clickhouse.com/docs/cloud/managed-postgres/extensions/pg_clickhouse) v0.3.2 是一次小版本更新：**不需要 reload、restart 或 `ALTER EXTENSION UPDATE`**，ClickHouse Cloud 上的所有实例已完成升级，下次连接即生效。
- 四项主要改进：支持 **PostgreSQL 19 Beta1**、新增 `secure` / `min_tls_version` 两个 `CREATE SERVER` 选项、修正正则 flag 的下推逻辑、修复两处内存膨胀问题。
- `secure` 支持 `on`（强制 TLS）、`off`（强制明文）、`auto`（按 host/port 启发式判断，默认）三态，直接解决「同一份配置连本地 PG 和云端 PG」的难题。
- 正则下推是这次唯一的行为变更：Postgres 的 `m` / `n` / `p` / `w` 四个 flag 需要**改写**成 ClickHouse 侧的 `m-s`、`-s`、`m` 才能保持语义，字符类 `[^xyz]` 的换行行为两边仍有差异。
- 内存问题之一出现在嵌套循环 join 中内侧 foreign scan 被反复重扫的常见执行计划上，症状是查询 foreign table 时内存持续膨胀——遇到就该升级。
- 另外新增 `compression` 选项（为查询结果与 `INSERT` 启用 native 协议压缩）、`regexp_match()` 在无捕获组时的下推，以及修复 `< 25` 版本 ClickHouse 上 `ANY('{}')` 报错。

## 导读

这是一篇发布说明，但信息密度比一般 changelog 高：作者不仅列出改了什么，还解释了为什么正则表达式下推需要做 flag 映射、为什么内存问题只在特定执行计划下出现。对已经在用 pg_clickhouse 的团队，值得关注的是「行为变更」那一节——正则 flag 的翻译表直接决定你的查询结果是否与在纯 Postgres 上一致。对还没上手的团队，v0.3.2 的信号是 pg_clickhouse 正在跟着 Postgres 19 的发版节奏走，目标是在正式版发布当天就提供支持。

---

上周我们发布了 [pg_clickhouse](https://clickhouse.com/docs/cloud/managed-postgres/extensions/pg_clickhouse) 的最新版本，它是从 [Postgres](https://www.postgresql.org/) 查询 [ClickHouse](https://clickhouse.com/clickhouse) 的接口。作为一次小版本更新，[v0.3.2](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.3.2) 不需要 reload、重启或 `ALTER EXTENSION UPDATE`，我们已经把 ClickHouse Cloud 上的所有实例都升级完毕。你下一次连接数据库时就会加载到最新版本。

尽管版本号只是小幅递增，这次发布在四个关键方向上显著改进了 pg_clickhouse：Postgres 19、TLS 连接、正则表达式下推，以及内存占用。

## Postgres 19

最重大的变化？对 [PostgreSQL 19 Beta1](https://www.postgresql.org/about/news/postgresql-19-beta-1-released-3313/) 的支持。新的 Postgres 版本需要对 pg_clickhouse 源码做相对小幅的修改，以便利用 tuple 与数组优化、移除旧的 typedef、补充新的头文件，并调整部分测试输出。做完这些，我们就能为今年秋季的 Postgres 正式发布做好准备，并在 Managed Postgres for ClickHouse 上**第一时间**提供支持。

## TLS 连接

[pg_clickhouse](https://clickhouse.com/docs/cloud/managed-postgres/extensions/pg_clickhouse) 从第一个版本起就支持 TLS 连接，但 [v0.3.2](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.3.2) 引入了两个新的 `CREATE SERVER` 选项：

*   `secure` 指定连接的安全要求：`on`（强制 TLS）、`off`（强制明文），或 `auto`（按 cloud host/port 启发式判断，为默认值）。感谢 [Andrey Borodin](https://x4mmm.medium.com) 提出的启发了这个设计的 [pull request](https://github.com/ClickHouse/pg_clickhouse/pull/227)。
*   `min_tls_version` 指定最低 TLS 协议版本：`TLSv1`、`TLSv1.1`、`TLSv1.2` 或 `TLSv1.3`。默认取 TLS 库自身的最小值。

## 正则表达式

对正则表达式 flag 行为差异的更深入排查，暴露出我们下推逻辑中的错误，现已修复。[Postgres 的 flag](https://www.postgresql.org/docs/current/functions-matching.html#POSIX-EMBEDDED-OPTIONS-TABLE) 现在按下表映射后下推到 ClickHouse：

| Flag | 下推为 | 说明                                                          |
| ---- | ----- | -------------------------------------------------------------- |
| `i`  | `i`   | 大小写不敏感匹配                                               |
| `m`  | `m-s` | `^` 与 `$` 除匹配文本开头/结尾外，还匹配行首/行尾               |
| `n`  | `m-s` | Postgres 中 `m` 的别名                                         |
| `p`  | `-s`  | 不让 `.` 和 `[^x]` 匹配 `\n`                                   |
| `s`  | `s`   | 让 `.` 和 `[^x]` 匹配 `\n`                                     |
| `t`  |       | 紧凑语法（tight syntax），忽略                                 |
| `w`  | `m`   | 反向的部分换行敏感匹配（inverse partial newline-sensitive）    |

> 💡 **译注**：为什么 flag 不能原样下推、非得做一次映射？因为 Postgres 用的 ARE（Advanced Regular Expressions）和 ClickHouse 用的 RE2 是两套引擎，同名 flag 的语义并不对齐。最典型的是 Postgres 的 `m`：它表达「`^`/`$` 除了匹配文本首尾还要匹配行首尾」，而 ClickHouse 的 `m` 只做行首尾匹配、`s` 才控制 `.` 是否跨行，所以 `m` 必须展开成 `m-s` 才能等价。`p` 更绕——它要求「`.` 不匹配换行但 `^`/`$` 仍按行匹配」，在 ClickHouse 里只能写成 `-s` 再配合 `m` 才能凑出来。这类语法的落差正是「跨引擎下推」最容易出错的地方，也是为什么这次发布把行为变更单独列了一节。

[文档](https://pgxn.org/dist/pg_clickhouse/doc/pg_clickhouse.html#Regular.Expressions)还指出 `m` 与 `p` 行为上的一处差异：Postgres 不允许否定字符类（`[^xyz]`）匹配换行，而 ClickHouse 的对应实现允许。使用字符类的正则表达式请务必仔细测试。

## 内存占用

一些客户查询暴露出若干内存占用问题。

其一是使用 HTTP 驱动搭配无缓冲（unbuffered）查询触发的。自 v0.1.10 起，这种配置既不是推荐做法也不是默认值，因此应该相当罕见。

另一个问题出现在 foreign scan 被反复重扫的时候，例如嵌套循环 join 中带参数的内侧 foreign scan——一个相当典型的执行计划。如果你在对 foreign table 做查询时发现内存膨胀，务必升级。

## 还有更多

其他值得提的改动：

*   为 `CREATE SERVER` 增加 `compression` 选项，可为查询结果与 `INSERT` 数据启用 ClickHouse native 协议压缩
*   增加映射：当 `regexp_match()` 的正则参数不含捕获组时下推
*   修复一个 bug：在 25 之前的 ClickHouse 版本中，`ANY()` 搭配空数组（`WHERE x = ANY('{}')`）会报错

从惯常位置下载：

*   [PGXN](https://pgxn.org/dist/pg_clickhouse/0.3.2/)
*   [GitHub](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.3.2)
*   [Docker](https://github.com/ClickHouse/pg_clickhouse/pkgs/container/pg_clickhouse)

## 立即开始使用 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能在 ClickHouse Cloud 上开始，并获得 300 美元免费额度。

[注册](https://clickhouse.com/cloud/postgres?loc=blog-cta-994-try-postgres-managed-by-clickhouse-get-access&utm_blogctaid=994)

---

## 总结

- **这次升级几乎没有操作成本**：小版本更新不需要 reload、重启或 `ALTER EXTENSION UPDATE`，ClickHouse Cloud 上的实例已经全部升级，`secure` / `min_tls_version` / `compression` 直接可用。
- **正则 flag 是唯一需要复核的行为变更**：`m`、`n`、`p`、`w` 的语义在 Postgres 与 ClickHouse 之间并不一一对应，下推时必须做映射；升级后请回归测试所有带字符类的正则查询。
- **字符类的换行行为仍存在已知差异**：Postgres 不让 `[^xyz]` 匹配换行，ClickHouse 会匹配。依赖该行为做解析的查询应显式改写，而不是指望下推等价。
- **内存修复的触发条件很具体**：HTTP 无缓冲查询（v0.1.10 起已非默认）与嵌套循环 join 中的内侧 foreign scan 重扫。后者是常见计划，出现内存膨胀就升级。
- **Postgres 19 的支持是提前量**：v0.3.2 已针对 Beta1 完成适配，目标是在秋季正式版发布当天就同步支持 Managed Postgres for ClickHouse。
