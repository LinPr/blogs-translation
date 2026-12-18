# Grafana 9.3 新增的 Grafana CLI 用户身份冲突工具使用指南

> 原文标题：Guide to using the new Grafana CLI user identity conflict tool in Grafana 9.3
> 原文链接：https://grafana.com/blog/guide-to-using-the-new-grafana-cli-user-identity-conflict-tool-in-grafana-9-3/
> 发布日期：2022-12-13

---

## 核心要点

- Grafana 9.3 新增 `grafana-cli user-manager conflicts` 命令组，用「list → generate-file → 编辑 → validate-file → ingest-file」把大小写不一致造成的重复账号合并成一个。
- 冲突的定义很具体：两个及以上用户的 login 或 email **小写化之后相同**（如 `grafana_login` 与 `grafana_LOGIN`），同一用户的这类账号被称为一个「冲突块」（conflict block）。
- 只有 `ingest-file` 会改数据库且**不可逆**，它会连带删除被清掉用户的权限、认证 token、团队、偏好和 dashboard 访问权；其余三个命令可反复执行、不改状态。
- 生成文件是 git patch 风格的 `.diff`：每个冲突块必须恰好有一个 `+`（保留），可以有多个 `-`（删除）；工具**不推荐**保留谁，只按 id 升序排列，由人工判断。
- 冲突清理完之后，在配置里设置 `[users] case_insensitive_login = true`，让新注册和认证提供方返回的 login/email 不再产生大小写变体。
- 2024 年 10 月 22 日的补充说明：Grafana Labs 已开始移除 Grafana CLI，受支持版本到 Grafana 11.4 为止。

## 导读

Grafana 的 login 与 email 字段区分大小写，于是同一名用户很容易注册出 `grafana_login` 和 `grafana_LOGIN` 两个账号；再叠加 OAuth 等认证提供方返回的大小写变体，数据库里就会堆积权限被切分的「僵尸」账号。这篇官方文章先讲清冲突是怎么产生的、为什么普通唯一索引解决不了，再逐个拆解 Grafana 9.3 新增的四个 CLI 子命令，给出从列出冲突到导入处理结果的完整工作流。读完你能判断自己实例里有没有这类冲突、看懂生成出来的 `.diff` 文件、并在备份数据库之后安全地把重复账号合并掉。

---

> **注意**：（2024 年 10 月 22 日）两年之后，我们正在移除 Grafana CLI。建议管理员在受支持的版本上继续使用 CLI，最高到 Grafana 11.4。更多信息见公开的 [GitHub issue](https://github.com/grafana/grafana/pull/95135)。

在 Grafana Labs，我们一直在努力的一件事，是让 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 变得更一致。考虑到 Grafana 在全球的采用率不断提升，以及我们支持的用户数量和认证提供方数量，我们希望为 login 和 email 字段建立更好的默认行为。

本文介绍你在 [Grafana 9.3](https://grafana.com/blog/2022/11/29/grafana-9.3-release/?pg=blog&plcmt=body-txt) 中能看到的一项改进：Grafana CLI 新增一个命令，用来管理用户中「大小写不敏感匹配」的 login 或 email，并说明怎么使用它。

## 背景故事

用户注册 Grafana 账号时，可以用 email，也可以用 login。这两个字段都是**区分大小写**的，于是同一名用户可能被创建出两个甚至更多账号。此外，Grafana 允许用户配置认证提供方，而这个提供方返回的注册 email 可能把域名写成全大写，或者大小写混用。

多个账号会带来几个后果：用户权限被切分到不同账号上；注册流程让人困惑；数据库里留下从未使用的「僵尸」账号。而且，在多个认证提供方之间切换时，多账号还会引入额外问题。我们把用户唯一性上的这类不一致称为 **user identity conflict**（用户身份冲突）。

> 💡 **译注**：为什么不干脆给 `login` 列加一个大小写不敏感的唯一索引，让数据库直接拒绝重复？因为存量数据已经冲突了，加索引会失败；而合并账号意味着要决定「保留谁的权限、删掉谁的」，哪一步做错都无法回滚。所以 Grafana 选择把决策交给人工：工具只负责列出候选、生成可编辑的补丁文件，把「不可逆的写库」收敛成一条需要显式确认的 `ingest-file`。

*注意：使用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 时不会遇到用户身份冲突；你的 Grafana 实例如果搭配 [MySQL](https://grafana.com/grafana/plugins/mysql/?pg=guide-to-using-the-new-grafana-cli-user-identity-conflict-tool-in-grafana-9-3&plcmt=in-text) 运行，也不会遇到。*

当一个 login 或 email 小写化之后对应到两个及以上用户时，就发生了用户身份冲突。

举个例子：UserA 用 login `grafana_login` 注册了 Grafana，同一个人后来又用同一个 login、但其中若干字母大写的形式 `grafana_LOGIN` 注册了一次。

例如：

```
id: 1, Login: "grafana_login", Email: "user@grafana.com"
id: 2, Login: "grafana_LOGIN", Email: "user@grafana.com"
```

在上面这个例子里，同一个用户就有了两条账号记录。这会形成一个冲突块 `conflict: grafana_login@grafana.com`。冲突块由「被判定为同一身份的冲突用户」组成，块名是块内所有用户共同拥有的、小写化的 email 或 login。块内每一行会列出若干属性，帮助你判断该保留哪个用户。

于是我们决定开发一个工具，帮助解决这些不一致。

## Grafana CLI 的 user-manager 冲突工具

借助 Grafana CLI 的新命令，你可以管理用户中大小写不敏感匹配的 login 或 email。这个命令让你既能检查用户身份冲突，也能解决它们。

工具提供四种操作：列出冲突、生成冲突文件、校验冲突文件、导入处理完成的冲突文件。除 `ingest-file` 之外，所有命令都可以安全地反复执行，因为它们不会改变数据库中的任何状态。

```bash
# lists all the conflicting users
grafana-cli user-manager conflicts list

# creates a conflict patch file to edit
grafana-cli user-manager conflicts generate-file

# reads edited conflict patch file for validation
grafana-cli user-manager conflicts validate-file <filepath>

# ingests the conflict users file. Can be executed once per file and will change the state of the database.
grafana-cli user-manager conflicts ingest-file <filepath>
```

> 注意：`ingest-file` 命令不可逆。

## 使用 CLI 的基本工作流

下面简单说明每个命令的作用：

1. `grafana-cli user-manager conflicts list`
2. `grafana-cli user-manager conflicts generate-file`

   - 编辑生成出来的文件，在每个冲突块中要保留的用户前标 `+`，要删除的用户前标 `-`。
   - *注意：我们不会为冲突内的用户给出任何推荐。用户是按 id 排序的，所以你需要翻看生成文件，自行决定保留谁、删除谁。*
3. `grafana-cli user-manager conflicts validate-file <file-path>`

   - 如果你想更保险，就在导入之前先跑这一步。
   - 在执行 `ingest-file` 命令之前，请先备份数据库。
4. `grafana-cli user-manager conflicts ingest-file <file-path>`

   - *注意：该命令不可逆。它会删除用户的权限、认证 token、团队、偏好、dashboard 访问权等。*
5. `grafana-cli user-manager conflicts list`

   - 用它可以确认冲突已经被解决。

处理冲突其实只需要两个命令。第一个是 `generate-file`，它生成一个文件，你需要审阅其中要保留谁、删除谁。审阅完成后，第二个要执行的命令就是 `ingest-file <filepath>`，指向那份审阅过的文件。

这套流程可能需要执行不止一次，因为有些冲突之间存在多种互相作用的方式。全部做完之后，冲突应该就被解决了。你可以再用 `ls` 命令确认这些用户已经没有冲突。

为了更详细地说明如何处理冲突，下面我逐个拆解每条命令行。

## 命令详解

### 列出数据库中的冲突

下面是冲突命令输出示例，展示了 login 类型的用户冲突。列表按 id 编号升序显示冲突及其用户。

```bash
$ ./grafana-cli admin user-manager conflicts list

Showing conflicts

conflict: grafana_login
+ id: 11, email: grafana_login_2@grafana.com, login: GRAFANA_LOGIN, last_seen_at: 2012-11-02T14:10:15Z, auth_module: , conflict_email: , conflict_login: true
- id: 13, email: grafana_login@grafana.com, login: grafana_login, last_seen_at: 2012-11-02T14:10:15Z, auth_module: , conflict_email: , conflict_login: true
```

### generate-file

这个命令生成一个文件，用来在每个冲突块里选定要保留的用户。文件以 `.diff` 的形式呈现，很像 git 的提交补丁：每个冲突都有一条需要你做取舍的条目。文件可以反复生成，每次都会创建一个新文件名。

记得改动生成文件里的 `+` 或 `-` 标记，指明哪些用户保留、哪些用户删除。

*注意：生成文件按 id 升序排列用户，并把最上面那一条作为默认保留的用户。*

下面是冲突生成文件的示例，展示了 login 类型的用户冲突。

```bash
$ ./grafana-cli user-manager conflicts generate-file

generated file
/var/folders/tf/md89rf0x6l10l39lmd7r3rn00000gn/T/conflicting_user_3116317965.diff

once the file is edited and resolved conflicts, you can either validate or ingest the file

$ cat
/var/folders/tf/md89rf0x6l10l39lmd7r3rn00000gn/T/conflicting_user_3116317965.diff

# Conflicts File
# This file is generated by the grafana-cli command ./grafana-cli admin user-manager conflicts generate-file
#
# Commands:
# +, keep <user> = keep user
# -, delete <user> = delete user
#
# The fields conflict_email and conflict_login
# indicate that we see a conflict in email and/or login with another user.
# Both these fields can be true.
#
# There needs to be exactly one picked user per conflict block.
#
# The lines can be re-ordered.
#
# If you feel like you want to wait with a specific block,
# delete all lines regarding that conflict block.
#
conflict: grafana_login
+ id: 11, email: grafana_login_2@grafana.com, login: GRAFANA_LOGIN, last_seen_at: 2012-11-02T14:10:15Z, auth_module: , conflict_email: , conflict_login: true
- id: 13, email: grafana_login@grafana.com, login: grafana_login, last_seen_at: 2012-11-02T14:10:15Z, auth_module: , conflict_email: , conflict_login: true
```

### validate-file

改动文件之后，可以用这个命令校验文件。下面是校验成功时的输出示例：

```bash
$ ./grafana-cli admin user-manager conflicts validate-file conflicting_user_3116317965.diff

File validation complete.
File can be used with the `ingest-file`.
```

### ingest-file

这个命令接收一个参数，指向你编辑好的冲突文件。它会：

- 校验文件（与 `validate-file` 命令相同）
- 保留每个冲突块中标记为 `+` 的用户；每个冲突只能保留一个用户
- 删除每个冲突块中标记为 `-` 的用户；可以删除多个
- 展示即将发生的变更

执行之后，它还会把你保留的那些用户的 email 和 login 更新为小写。

**提醒：该命令不可逆。**

下面是 `ingest-file` 命令的示例输出，展示了将对用户做出的变更以及哪些用户会被删除。执行完成之后，你应该会看到 "conflicts resolved."。

```bash
$ ./grafana-cli admin user-manager conflicts ingest-file conflicting_user_3116317965.diff

Changes that will take place

Keep the following user.
conflict: grafana_login@grafana.com
+ id: 13, email: grafana_login_2@grafana.com, login: grafana_login

The following user(s) will be deleted.
- id: 11, email: grafana_login@grafana.com, login: GRAFANA_LOGIN

We encourage users to create a db backup before running this command.
Proceed with operation? [y|n]: y

conflicts resolved.
```

## 面向未来

实例里的冲突处理完之后，你可以在配置文件中加上下面这项设置，让 Grafana 实例今后不再产生新的冲突：

```ini
[users]
case_insensitive_login = true
```

## 延伸阅读

希望这个新工具对你有用，能帮你清掉未使用的账号，也省掉处理用户大小写 login 的麻烦。如果你想知道我们「为什么、怎么做」背后的技术理由，可以[看看 GitHub 上的原始 issue](https://github.com/grafana/grafana/issues/52345)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们提供长期免费的慷慨额度，以及适配各种场景的付费方案。[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **冲突来自字段语义，不是数据损坏**：login/email 区分大小写，而「同一个身份」在小写视角下唯一，两者不一致就产生重复账号。判断口径固定为「小写化后相同」。
- **工具把不可逆操作收窄到一步**：`list`、`generate-file`、`validate-file` 都是只读的，唯一写库的 `ingest-file` 需要人工确认 `y`，且执行前必须备份数据库。
- **保留谁不能自动化**：工具不提供推荐，只按 id 排序。要结合 `last_seen_at`、`auth_module`、`conflict_email` / `conflict_login` 判断哪个账号真正在用，删除意味着连带丢弃该账号的权限、token、团队、偏好与 dashboard 访问。
- **一个冲突块只能保留一个人**，但可以删除多个；想暂时跳过的块，把该块的所有行删掉即可。
- **清理完记得开启 `case_insensitive_login`**，否则新的注册和认证提供方仍会继续制造大小写变体，冲突会重新长出来。
- **注意工具的寿命**：Grafana CLI 已在 2024 年 10 月起被移除，这套命令只适用于 Grafana 11.4 及更早的支持版本，新版本应改用对应的 HTTP API 或配置手段。
