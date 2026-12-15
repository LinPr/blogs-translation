# 驯服 PostgreSQL GUC 的「extra」数据

> 原文标题：Taming PostgreSQL GUC “extra” Data
> 原文链接：https://clickhouse.com/blog/taming-postgres-guc-extra-data
> 发布日期：2026-08-17
> 原文作者：David Wheeler

---

## 核心要点

- `pg_clickhouse.session_settings` 是一个字符串型 GUC（`join_use_nulls 1, group_by_use_nulls 1, final 1`），v0.1.0 版本在**每条查询**上都重新解析这串 key/value，v0.1.1 改成在赋值时预解析一次。
- 关键约束来自 GUC API：`extra` 数据必须是**单块** `guc_malloc()` 出来的内存，因为 `guc.c` 交付后要负责释放它，而它并不知道结构里还挂着哪些指针。
- 作者试了四种写法：① `extra` 指向 `malloc` 出来的链表——guc.c 无法正确释放；② 在 check hook 里直接赋值——被 Tom Lane 明确否决；③ 两个 hook 各解析一次——内存管理太绕，且 assign hook 里不该分配；④ 单块内存 + 灵活数组成员——最终方案（合并为 [pg_clickhouse#94](https://github.com/ClickHouse/pg_clickhouse/issues/94)）。
- 最终 `kv_list` 只用两个字段：`int length` 和 `char data[]`（[flexible array member](https://en.wikipedia.org/wiki/Flexible_array_member)），键与值以空字符结尾依次追加在 `data[]` 中，配合 `kv_iter` 迭代器对外提供简单接口。
- 最终 check hook 只做「解析 + `guc_malloc` + 挂 `*extra`」，assign hook 只剩一行赋值 `ch_session_settings_list = (kv_list *) extra;`，因此**不可能失败**。
- 副产物：这套流程能正确支持 `RESET`，因为释放责任交给了 GUC API，而不是扩展自己。

## 导读

这是一篇纯粹的 PostgreSQL 扩展开发笔记，讲的是「怎么把一个字符串型 GUC 预解析成数据结构」这件听起来很小的事，为什么需要试四次。作者 David Wheeler 在写 [pg_clickhouse](https://pgxn.org/dist/pg_clickhouse/)（从 PostgreSQL 直接查询 ClickHouse 的 FDW）时，想省掉每条查询都重新解析 session settings 字符串的开销，结果一头撞进 GUC API 对 `extra` 数据的严格内存约定里。文章把每一次失败的写法都完整贴出来了——包括被 Tom Lane 三次在 Discord 上纠正的原话——所以它读起来更像一份「为什么这样写才对」的推导过程，而不是结论堆砌。如果你写过（或打算写）PostgreSQL 扩展并用到 GUC 钩子，这篇能帮你少走那三条弯路。

只想从 PostgreSQL 里查 ClickHouse、不想看这些 C 代码和内部细节？看[这篇教程](https://pgxn.org/dist/pg_clickhouse/doc/tutorial.html)。

## 挑战

我想把 [pg_clickhouse](https://pgxn.org/dist/pg_clickhouse/) 的 `pg_clickhouse.session_settings` GUC 里那串 key/value 从「每条查询都解析一次」优化成「赋值时预解析一次、存到另一个变量里」。这花了好几次尝试，因为 GUC API 对 extra 数据的内存分配有相当具体的要求，才能正常工作。我试了几轮才落到一个可用且正确的方案上。

`pg_clickhouse.session_settings` 的注册是这样：

```c
DefineCustomStringVariable(
    "pg_clickhouse.session_settings",
    "Sets the default ClickHouse session settings.",
    NULL,
    &ch_session_settings,
    "join_use_nulls 1, group_by_use_nulls 1, final 1",
    PGC_USERSET,
    0,
    chfdw_check_settings_guc,
    chfdw_settings_assign_hook,
    NULL
);
```

参数真多！下面是[公开声明](https://github.com/postgres/postgres/blob/bfe5c4b/src/include/utils/guc.h#L393-L402)：

```c
extern void DefineCustomStringVariable(
    const char *name,
    const char *short_desc,
    const char *long_desc,
    char **valueAddr,
    const char *bootValue,
    GucContext context,
    int flags,
    GucStringCheckHook check_hook,
    GucStringAssignHook assign_hook,
    GucShowHook show_hook
) pg_attribute_nonnull(1, 4);
```

简要说一下各项：

* **`name`**：GUC 的名字，也就是 `SET` 里用的名字。扩展的 GUC 应当以「前缀 + 点」开头，所以是 `pg_clickhouse.session_settings`。

* **`short_desc`**：GUC 的简短描述。

* **`long_desc`**：GUC 的详细描述。

* **`valueAddr`**：指向 GUC API 存放取值那个变量的指针。pg_clickhouse 的这个 GUC 用一个全局 `char *` 变量。

* **`bootValue`**：扩展加载时 GUC 的默认值。

* **`context`**：决定谁能设置这个 GUC、以及在什么时机能设置。我们想允许任何用户设置 `pg_clickhouse.session_settings`，但还有若干[其他选项](https://github.com/postgres/postgres/blob/bfe5c4bec75091d5c91813ff9c6994a169ceb8ef/src/include/utils/guc.h#L39-L80)。

* **`flags`**：一组 [GUC flag](https://github.com/postgres/postgres/blob/bfe5c4bec75091d5c91813ff9c6994a169ceb8ef/src/include/utils/guc.h#L210-L257) 位掩码，用来调整行为、决定格式化与解析方式。

* **`check_hook`**：一个回调，负责校验取值，并可选地把 `extra` 数据设置好传给 assign hook。我们的代码指向 `chfdw_check_settings_guc`，如果新值解析不出合法的 key/value 列表就报错。

* **`assign_hook`**：一个回调，负责把 GUC 取值赋给 `valueAddr` 之外的变量。它可以使用 check hook 设置好的 `extra` 数据。

* **`show_hook`**：一个回调，把 GUC 重新格式化用于显示。某些 GUC 用它来规范化取值，比如时区。

`check_hook` 与 `assign_hook` 这两个参数，正是我们需要的 extra 数据解析的入口。思路是：check hook 把 `extra` 指向一个数据结构，这个值再被传给 assign hook，由它赋值给变量。

## 第一次尝试 {#first-attempt}

第一次尝试，我建了一个指向 key/value 对列表的指针，想当然地以为可以在 check hook 里把 `extra` 指向它，然后在 assign hook 里赋值。大概这样：

```c
static bool
chfdw_check_settings_guc(char **newval, void **extra, GucSource source)
{
    if (*newval == NULL || *newval[0] == '\0')
        return true;

    kv_list * settings = parse_and_malloc_kv_list(*newval);
    if (!settings)
        return false;

    *extra = settings;
    return true;
}
```

注意 `parse_and_malloc_kv_list()` 用 `malloc()` 为列表本身、列表里每个元素、以及每个 key 和 value 分别分配内存。之所以用 `malloc()`，是因为我们打算把这个值存进一个全局变量，所以它绝不能被 GUC 的内存上下文回收掉。

然后在 assign hook 里：

```c
static void
chfdw_settings_assign_hook(const char *newval, void *extra)
{
    if (ch_session_settings_list)
        kv_list_free(ch_session_settings_list);
    ch_session_settings_list = (kv_list *) extra;
}
```

先释放已有的设置列表（如果已设置），再把 `extra` 里的新列表赋过去。

看起来很简单，对吧？可惜我怎么都跑不通赋值；我需要更深入地理解内存分配、指针、指针的指针这些东西。

## 第二次尝试

于是我在 check hook 里直接做赋值，把 assign hook 整个省掉。大概这样：

```c
static bool
chfdw_check_settings_guc(char **newval, void **extra, GucSource source)
{
    if (*newval == NULL || *newval[0] == '\0')
        return true;

    kv_list * pairs = parse_and_malloc_kv_list(*newval);
    if (!pairs)
        return false;

   if (ch_session_settings_list)
        kv_list_free(ch_session_settings_list);
    ch_session_settings_list = pairs;

    return true;
}
```

我在 Postgres Discord 上问了这个做法，Tom Lane 很客气地回复说：

> 你绝对不能在 check hook 里改动任何会话状态。这个钩子在别人只是「猜测」某个提案（比如一条 `ALTER DATABASE SET` 命令）是否可行时就会被调用；没有任何保证说我们接下来真的会应用这个设置。

我还发现 `RESET` 不会生效，因为 reset 根本不会调用 check hook。这个想法就此作废了。

## 第三次尝试

接着我改用「解析两次」来绕开这些问题。check hook 简化为：

```c
static bool
chfdw_check_settings_guc(char **newval, void **extra, GucSource source)
{
    if (*newval == NULL || *newval[0] == '\0')
        return true;

    kv_list * settings = parse_and_malloc_kv_list(*newval);
    if (!settings)
        return false
    kv_list_free(ch_session_settings_list);

    /* No errors, return true. */
    return true;
}
```

assign hook 则变成：

```c
static void
chfdw_settings_assign_hook(const char *newval, void *extra)
{
    if (ch_session_settings_list)
        kv_list_free(ch_session_settings_list);
    PG_TRY();
    {
        ch_session_settings_list = parse_and_malloc_kv_list(newval);
    }
    PG_CATCH();
    {
        ereport(LOG,
                (errcode(ERRCODE_FDW_ERROR),
                 errmsg("unexpected error parsing \"%s\"", newval)));
    }
    PG_END_TRY();
}
```

现在两个 hook 都会执行 `parse_and_malloc_kv_list()`。考虑到它替代的是「每条查询都解析一次设置」，这种双重解析看起来可以接受。这个方案成了 [pg_clickhouse#95](https://github.com/ClickHouse/pg_clickhouse/issues/95)。不过有人劝我不要采用它，理由是它的内存管理比后来的方案更复杂；还有一个原因是 Discord 上 Tom Lane 又一次随口说的一句：

> 我不建议在 assign hook 里做新的内存分配。它被要求是「不可能失败」的。

这让我觉得，虽然错误真的逃出 `PG_TRY()` 的概率很低，但这至少让这个方案不那么理想。

## 间奏：extra 的正确用法

回到我的[第一次尝试](#first-attempt)，`parse_and_malloc_kv_list()` 会为它构建的每一块结构分别 `malloc()`：`kv_list` 本身、指向 key/value 对列表的指针、每个 key/value 对，以及 key 和 value 字符串本身。这个模式在 [pg_clickhouse#95](https://github.com/ClickHouse/pg_clickhouse/issues/95) 的 [`kv_list.c`](https://github.com/ClickHouse/pg_clickhouse/pull/95/files#diff-e6e6afea9fa95db0fb2d8a3afe3b757c1a5c66e54c071f0bf315ad862473a512R20-R70) 里依然如此。但它让使用 `extra` 变得不可能——或者说至少超出了一个 C 语言初学者的能力范围。Tom 教我怎样才能正确使用 `extra`：

> 你应该用 `guc_malloc`，而且 extra 数据必须是**一整块** malloc 内存，不能是一个列表。
>
> GUC extra 数据的通用原则是：一旦你的 check_hook 把它交回去，释放它就是 guc.c 的责任——在不再需要的时候。之所以限制成单块，是因为 guc.c 不会知道这个数据结构里还有哪些其他组件。

这个做法能正确使用 `extra` 数据：check hook 里不做别的赋值，assign hook 里除了赋值什么都不做，从而消除了出错风险。我要做的只剩一件事：想清楚怎么用一次 `guc_malloc()` 分配出一整块包含 key/value 列表的内存。

{{< figure src="/images/posts/clickhouse/blog-0859-taming-postgres-guc-extra-data/01-flow.svg" caption="正确的职责划分：check hook 解析取值、用一次 guc_malloc 申请单块内存并把 *extra 指向它，之后内存归 guc.c 管；assign hook 只把 *extra 赋给变量，因此不可能失败。" >}}

## 第四次尝试

[pg_clickhouse#94](https://github.com/ClickHouse/pg_clickhouse/issues/94) 里的方案照着 PostgreSQL [datetime.c](https://github.com/postgres/postgres/blob/84d5efa7e3ebcf04694d312b0f14ceb35dcdfb8e/src/backend/utils/adt/datetime.c#L4986-L5071) 中 `ConvertTimeZoneAbbrevs()` 的例子做：先算出所有 key/value 对需要的总内存，再把这块内存作为单块申请下来。结构体定义：

```c
typedef struct kv_list
{
    int            length;
    char data[];
}            kv_list;
```

注意这里用了[flexible array member](https://en.wikipedia.org/wiki/Flexible_array_member) `data[]`。它充当指向键与值的指针——构造函数直接从它的地址开始，把键和值当作一连串以空字符结尾的字符串写进去。它其实根本不算一个真正的 C 结构体。内存是怎么分配的？构造函数先把所有键与值所需的内存加总起来，然后：

```c
kv_list * list = guc_malloc(ERROR, offsetof(kv_list, data) + summed_size);
```

它需要的是 `kv_list` 结构体到 `data` 字段为止的大小，再加上它为键和值字符串加总出来的总量。一旦 `kv_list` 分配好，代码会再遍历一遍 key/value 对，把它们一个接一个地追加到从 `data` 字段开始的位置。

现在，遍历这些对比较麻烦，所以最终的 [kv_list API](https://github.com/ClickHouse/pg_clickhouse/pull/94/files#diff-c9b377b9fa916c6c3a0afa9faf1f36ef5a6a89570aa508ee7c71ed3dbde18023) 还提供了一个迭代器结构来简化它：

```c
for (kv_iter iter = new_kv_iter(settings); !kv_iter_done(&iter); kv_iter_next(&iter))
{
    printf("%s => %s\n", iter.name, iter.value);
}
```

这让代码里需要处理这个设置的地方保持简单，也就是把它们设置到 [binary](https://github.com/ClickHouse/pg_clickhouse/blob/1ac05a319d94b41140ce7ce113646d308bdba997/src/binary.cpp#L179-L182) 查询和 [http](https://github.com/ClickHouse/pg_clickhouse/blob/1ac05a319d94b41140ce7ce113646d308bdba997/src/http.c#L179-L187) 查询之前的那两处。

万事俱备、内存是单块 `guc_malloc()` 出来的之后，[pg_clickhouse#94](https://github.com/ClickHouse/pg_clickhouse/issues/94) 终于把 check hook 与 assign hook 用对了：

```c
static bool
chfdw_check_settings_guc(char **newval, void **extra, GucSource source)
{
    if (*newval == NULL || *newval[0] == '\0')
        return true;

    kv_list * settings = parse_and_guc_malloc_kv_list(*newval);
    if (!settings)
        return false;

    *extra = settings;
    return true;
}
```

这和[第一次尝试](#first-attempt)几乎一模一样，除了 `parse_and_guc_malloc_kv_list()` 是用 `guc_malloc()` 把 `settings` 分配成单块内存，然后再赋给 `extra`。于是 assign hook 变得不可能出错：

```c
static void
chfdw_settings_assign_hook(const char *newval, void *extra)
{
	ch_session_settings_list = (kv_list *) extra;
}
```

它不再释放 `ch_session_settings_list` 的旧值；改由 GUC API 在恰当的时机清理。

> 💡 **译注**：为什么「必须是一整块内存」这条约束是死线，而不是风格建议？因为 `guc.c` 只知道 `extra` 这一个指针——它没有任何办法知道指针背后还有几个子分配。如果 check hook 交出去的是一棵 malloc 树，那么 guc.c 释放时要么泄漏整棵树（如果它只 free 顶层），要么踩到非法指针；这两种结果都比「多解析一次」糟得多，而且发生在 GUC 赋值这种极高频路径上。反过来，一旦数据被压成单块，「谁分配、谁释放」就变成一条可以机械执行的规则：check hook 用 `guc_malloc` 分配并交出所有权，guc.c 负责最终释放，扩展代码永远不 free。这也顺带解释了为什么最终版能支持 `RESET`——重置时不需要扩展做任何清理动作。

## 还有更多要学

这个方案我挺满意：它把设置值占用的内存降到最低，把内存管理留给 GUC API，为遍历设置提供了简单接口，并且正确使用了 check hook 与 assign hook。此外我还学到了大量关于这套 API 的知识，以及如何在 C 里让内存分配偏离严格的基于 `struct` 的模式。

不过我也在本地留了一份 [pg_clickhouse#95](https://github.com/ClickHouse/pg_clickhouse/issues/95)，等我对指针、指针的指针（以及指向指针的指针的指针？）理解更多之后再回头看。我觉得应该存在某种办法，让 `extra` 指向内存中的某个位置，使得 GUC API 只移除那个指针、而不移除它指向的内存。那样就能在 check hook 里用 `malloc()` 分配数据、在 assign hook 里完成赋值，check hook 里大概写成这样：

```c
    kv_list * settings = parse_and_malloc_kv_list(*newval);
    if (!settings)
        return false;

    /* Allocate just the memory needed to point to a kv_list. */
    extra = guc_malloc(ERROR, sizeof(kv_list *));
    extra = &settings;
    return true;
```

然后 assign hook 大概写成：

```c
	ch_session_settings_list = (kv_list *) *extra;
```

但正如我说的，我还没找到正确的咒语。倒不是说我会把这样一条方案合并进去——它同样会让 `RESET` 失效，因为 GUC 假定它确实持有完整的 extra 取值。但它对我来说是个挑战，创造了学习更多、更好的 C 技巧的机会。也许某天，还能学会怎样更有效地滥用它们。😈

## 总结

- **GUC 的 `extra` 是「所有权转移」而不是「传个指针」**：check hook 一旦把它交回去，释放责任就归 `guc.c`。因此它必须是 `guc_malloc()` 出来的**单块**内存——guc.c 没有办法知道结构里还挂着几个子分配。
- **check hook 不许改会话状态**：它会在「只是在推测某个提案是否可行」时被调用，并不保证随后一定应用；而且 `RESET` 根本不触发 check hook，所以在这里赋值会让重置失效。
- **assign hook 被要求「不可能失败」**：在里面解析字符串就要处理 OOM 与语法错误，而错误一旦逃出 `PG_TRY()` 就会留下半赋值状态。最终版 assign hook 只剩一行赋值，正是为了把这个风险彻底删掉。
- **用灵活数组成员把「列表」压成一块内存**：`int length` + `char data[]`，键与值以空字符结尾依次追加；再由 `kv_iter` 迭代器把这段裸内存包装成可读的接口，调用方不必关心布局。这套技巧直接抄自 PostgreSQL 自己的 `ConvertTimeZoneAbbrevs()`。
- **省下的开销值得吗？** 原文的动机是「每条查询都解析一次 key/value 字符串」。这在小设置列表上开销不大，但它位于每次查询的必经路径上；预解析把它从 O(查询数) 降成 O(赋值数)。
- 一句话概括：这段代码之所以要试四次，不是因为问题难，而是因为**内存所有权在 API 边界的另一侧**——先想清楚谁 free，写法就只有一种。
