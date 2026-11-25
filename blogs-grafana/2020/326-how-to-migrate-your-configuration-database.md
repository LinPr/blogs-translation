# 如何迁移 Grafana 的配置数据库

> 原文标题：How to migrate your configuration database
> 原文链接：https://grafana.com/blog/how-to-migrate-your-configuration-database/
> 发布日期：2020-01-14

---

## 核心要点

- Grafana 默认用 sqlite3 存配置（用户、dashboard、alert 等），也可换成 PostgreSQL 或 MySQL/MariaDB，但官方没有提供跨数据库类型的迁移工具。
- 迁移的核心思路是：让 Grafana 自己在目标库上建好完整表结构，再把源库每张表的数据以 `INSERT` 形式倒进去，总共 38 张表。
- 关键一步是 `pg_dump -a --inserts` 加上 6 条 `sed` 规则，把 PostgreSQL 方言的 dump 改写成 MySQL 能吃的形式。
- 那份 dump 必须在**同一个 Grafana 版本**下完成，否则表结构差异会让导入失败或数据错位。
- 用 `sed` 把每段 `-- Data for Name:` 注释替换成 `TRUNCATE <table>;`，保证导入前清掉 Grafana 首次启动时写入的默认行（如默认 org、admin 用户）。

## 导读

这篇解决的是一个不常见但很实际的问题：客户要把 Grafana 的配置数据从 PostgreSQL 搬到 MySQL，而官方没有现成工具。文章给出的做法并不精巧——用 `pg_dump` 导出数据、用 6 条 `sed` 规则做方言改写、再用 `mysql` 导入——但它把「为什么每条 `sed` 都必要」讲清楚了，这比脚本本身更有价值。读完你能拿到一条可复现的迁移路径，也能判断哪些改动在自己的数据上会出问题。

---

Grafana 默认使用 sqlite3 作为本地数据库来保存配置信息（例如用户、dashboard、alert 等）。但你知道[也可以为此使用其他数据库](/docs/grafana/latest/installation/configuration/?pg=how-to-migrate-your-configuration-database&plcmt=in-text#database)吗？

许多大型客户更倾向于使用 PostgreSQL 或 MySQL/MariaDB，我们最近就收到一家公司的请求，希望我们协助把他们的配置数据从 PostgreSQL 迁移到 MySQL。这不是常见需求，所以我们并没有现成的工具来做这件事。

如果你正处在同样的处境，下面这套方法应该能让它变得相当简单。Grafana 对数据库并没有过分复杂的要求——这也正是它能用 sqlite3 的原因——所以这基本上只是一个把 PostgreSQL 每张表里的记录搬到 MySQL/MariaDB 的问题。

为了让说明更简单，本演练做了一些假设：源库和目标库都没有用密码或其他安全机制保护；两者都与 Grafana 服务器跑在同一台机器上；所有命令都以 root 身份执行。

在生产环境中，这些假设大概率都不成立，所以你需要按实际情况调整命令。文中所有提到 MySQL 的地方同样适用于 MariaDB。

## 分步操作说明

首先，请确保更换数据库时不要同时更换 Grafana 的版本。我们要借助 Grafana 创建新的（空）数据库，然后把旧库的数据恢复到其中。

**1. 先停掉 Grafana，创建空的 MySQL 数据库。**

```
[root@al-g1 ~]# systemctl stop grafana-server
[root@al-g1 ~]# mysql
Welcome to the MariaDB monitor.  Commands end with ; or \g.
….
MariaDB [(none)]> create database grafana;
Query OK, 1 row affected (0.00 sec)

MariaDB [(none)]> ^D
[root@al-g1 ~]#
```

**2. 接着修改 `grafana.ini`，让它连接这个新数据库，然后重启 Grafana。** 确认 `grafana.ini` 的 `database` 段落里有连接该库所需的配置项。在这个简化示例中它应该是这样的：

```
[database]
type = mysql
host = localhost:3306
name = grafana
user = [mysql database username]
password = [mysql database password]
```

记得把任何指向 postgres 数据库的行注释掉。

**3. 现在启动 Grafana，确认能用 admin/admin 登录，然后再停掉它。**

```
[root@al-g1 ~]# systemctl start grafana-server
[root@al-g1 ~]# systemctl #check you can log into grafana.
[root@al-g1 ~]# systemctl stop grafana-server
```

> 💡 **译注**：第 3 步看似多余，其实是整套方案的前提。让 Grafana 先对新库跑一遍迁移，等于由程序自己生成与当前版本严格一致的表结构、索引和初始行；后面 `pg_dump -a`（只要数据、不要结构）导进去才有地方落。如果手动建表，字段类型和默认值几乎必然和 Grafana 的预期有偏差，之后启动时版本迁移脚本会直接失败。

**4. 接下来连接 PostgreSQL 数据库，列出要导出的表。**

```
[root@al-g1 ~]# sudo -u postgres psql -d grafana
could not change directory to "/root"
psql (9.2.24)
Type "help" for help.

grafana=# SELECT table_name FROM information_schema.tables WHERE table_type='BASE TABLE' AND table_schema='public';

 migration_log
 user
 temp_user
 star
 org
 org_user
 dashboard_tag
 dashboard
 dashboard_provisioning
 data_source
 api_key
 dashboard_snapshot
 quota
 plugin_setting
 session
 playlist
 playlist_item
 preferences
 alert_rule_tag
 alert
 alert_notification_state
 alert_notification
 annotation
 dashboard_version
 annotation_tag
 test_data
 team
 dashboard_acl
 team_member
 tag
 login_attempt
 cache_data
 user_auth
 server_lock
 user_auth_token
 data_source_acl
 team_group
 report
(38 rows)

grafana=# \q
```

**5. 把这些表名保存在你惯用的文本编辑器里。**

**6. 现在用 PostgreSQL 的备份命令导出这些表，并用 SED 对输出做一点后处理。** 下面是针对第一张表 Alert 的简单示例。这个过程需要对上面 38 张表逐一执行。（文章末尾有一次性跑完 38 张表的完整示例。）

```
[root@al-g1 ~]# pg_dump -U postgres -a --inserts  --disable-dollar-quoting  --no-tablespaces --no-security-labels -h localhost -w  -t alert grafana | sed -r -e '/^SET/d' -e '/^SELECT pg_catalog/d' -e 's/-- Data for Name: ([a-zA-Z0-9_]+).*/TRUNCATE \1;/' -e 's/"user"/user/g' -e 's/INSERT INTO public./INSERT INTO /' -e 's/\\\"/\\\\\"/g' |less
```

这六条 sed 命令值得展开说明，以防你的数据有特殊之处导致问题。

`'/^SET/d'` 和 `'/^SELECT pg_catalog/d'` 会删掉一些 SET 语句，以及一条 PostgreSQL 特有的 SELECT 语句。

`'s/-- Data for Name: ([a-zA-Z0-9_]+).*/TRUNCATE \1;/'` 把每批 INSERT 语句之前打印的那行表头注释改写成 `TRUNCATE [table-name]` 语句。这能确保新表里可能存在的任何数据（来自 Grafana 第一次针对它启动时写入的默认行）被清除。

`'s/"user"/user/g'` 去掉表名 "user" 两边的引号——PostgreSQL 要求加引号，MySQL 不需要。如果你的某条查询里恰好含有 "user" 这个字符串，这条规则可能会误伤，你可能需要把它加回去。

`'s/INSERT INTO public./INSERT INTO /'` 较新版本的 PostgreSQL 会在导出时给每张表名加上 schema 前缀，这条规则把它去掉。

`'s/\\\"/\\\\\"/g'` 确保任何被转义的引号都变成双重转义——这是为了让转义引号能穿过 MySQL 导入过程，最终原样落进 MySQL 所必需的。

> 💡 **译注**：`--inserts` 是这里最关键的一个开关。默认的 `pg_dump` 输出用 `COPY ... FROM stdin`，那是 PostgreSQL 专有的批量装载语法，MySQL 根本不认；`--inserts` 改成生成一条条标准 `INSERT`，跨库迁移才有可能。其余 sed 规则都在给这个「标准 SQL」擦掉残余方言：`SET`、`SELECT pg_catalog.*`、schema 前缀、双引号标识符。反过来说，只要你的数据里出现了 sed 规则会匹配到的字面量（比如某个 dashboard 标题里就有 `"user"`），这条流水线就会静默改坏数据——这也是它只适合一次性人工迁移、不适合做常规备份的原因。

**7. 接下来要把这些数据读进 MySQL。** 如果你在同一台机器上操作，可以直接在上面那条命令末尾接一个管道——`|mysql grafana`。但更可能的情况是你在另一台机器上，那么就把输出重定向到文件——`>grafana.psql`——再把文件拷到目标机器，用 `[root@al-g1 ~]# mysql grafana < grafana.psql` 导入。

下图是整条迁移链路的四个环节，以及每个环节的作用：

{{< figure src="/images/posts/grafana/326-how-to-migrate-your-configuration-database/01-migration-flow.svg" caption="迁移链路：先停 Grafana、建空库、改 grafana.ini 让它自建表结构，再用 pg_dump --inserts 导出并靠 sed 改写成 MySQL 方言，最后导入并重启验证。" >}}

## 一次性导出全部表的脚本

要针对所有表一次性执行同样的导出，可以运行下面这个脚本，但请务必核对这些表名是否正确。从写下这段内容到你读到它之间，情况可能已经变了。

```
[root@al-g1 ~]# pg_dump -U postgres -a --inserts  --disable-dollar-quoting  --no-tablespaces --no-security-labels -h localhost -w  -t alert -t alert_notification -t alert_notification_state -t alert_rule_tag -t annotation -t annotation_tag -t api_key -t cache_data -t dashboard -t dashboard_acl -t dashboard_provisioning -t dashboard_snapshot -t dashboard_tag -t dashboard_version -t data_source -t data_source_acl -t login_attempt -t migration_log -t org -t org_user -t playlist -t playlist_item -t plugin_setting -t preferences -t quota -t report -t server_lock -t session -t star -t tag -t team -t team_group -t team_member -t temp_user -t test_data -t user -t user_auth -t user_auth_token grafana | sed -r -e '/^SET/d' -e '/^SELECT pg_catalog/d' -e 's/-- Data for Name: ([a-zA-Z0-9_]+).*/TRUNCATE \1;/' -e 's/"user"/user/g' -e 's/INSERT INTO public./INSERT INTO /' -e 's/\\\"/\\\\\"/g'  > grafana.psql
```

在成功把数据导入 MySQL 之后，你可以重启 Grafana 服务器，确认所有配置都已成功导入。

希望这篇 how-to 文章对你有帮助。欢迎回访获取更多技巧、教程和解决方案——如果有任何问题或需求，也请告诉我们！

---

## 总结

- **顺序不能颠倒**：必须让 Grafana 先在目标库上建好结构（第 3 步），再导入数据；手动建表几乎一定会和当前版本的表定义对不上。
- **版本必须锁死**：迁移前后不升级 Grafana。表结构随版本变化，跨版本搬数据等于把 schema 迁移和数据库迁移两件事混在一起。
- **`--inserts` 不是可选项**：默认的 `COPY` 格式 MySQL 无法解析，整条流水线的基础就是这个开关。
- **sed 规则有误伤风险**：`s/"user"/user/g` 会改掉数据里任何一处字面量 `"user"`；此外 `export`/`dashboards` 之类的文本若含 `INSERT INTO public.` 前缀同样会被改写。迁移前先 diff 一份 dump，别直接导生产。
- **这是停机迁移**：全程 Grafana 处于停止状态，38 张表一次跑完通常只需几分钟，但要提前算好维护窗口。
- 一句话：这套方案的价值不在脚本，而在于讲清了「为什么 Grafana 可以在不同数据库之间搬」——因为它对数据库的要求足够简单。
