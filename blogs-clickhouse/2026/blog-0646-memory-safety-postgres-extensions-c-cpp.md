# 为 C/C++ 编写的 Postgres 扩展保障内存安全

> 原文标题：Memory safety for Postgres extensions in C/C++
> 原文链接：https://clickhouse.com/blog/memory-safety-postgres-extensions-c-cpp
> 发布日期：2026-09-30

---

## 核心要点

- Postgres 的内存模型建立在 **MemoryContext** 上，用 `palloc`/`pfree` 而不是 `malloc`/`free`；分配失败会通过 `setjmp`/`longjmp` 抛出 ERROR，跳过 C++ 的析构函数——这是**未定义行为**，不只是内存泄漏。
- 未捕获的 C++ 异常会让进程 `abort()`，即使发生在 background worker 里，也会迫使 postmaster 因担心共享内存被破坏而重启所有进程（cluster-wide crash recovery）。
- 四个扩展走了四条路：**pg_clickhouse** 彻底去掉 C++（用 `clickhouse-c` 重写）、**pg_re2** 把 C++ 限制在单个 `re2_wrapper.cpp`、**pg_chdb** 把 `libchdb` 挪进独立 helper 进程、**pg_stat_ch** 把 C++ 关进 background worker 并接管 `std::terminate`。
- **pg_stat_ch** 的做法是把未捕获异常路由到 `ereport(FATAL)` 而非 `abort()`；postmaster 若判定共享内存已干净分离，会把它当作非崩溃退出，按 `bgw_restart_time` 重启，而不是触发全集群崩溃恢复。
- 写这篇文章时发现了一个真实的悬垂引用问题（[PR #126](https://github.com/ClickHouse/pg_stat_ch/pull/126)）：dequeue 被中断会让 slot 指向已释放的错误文本，重试时可能二次释放。
- 长期方向是像 pg_chdb 那样把 C++ 依赖整体搬进 helper 可执行文件；[PR #129](https://github.com/ClickHouse/pg_stat_ch/pull/129) 是第一步，把 C++ 隔离在 `src/exporter`，由 `bgworker.c` 处理 C/C++ 边界。

## 导读

这是一篇少见的、把「C 与 C++ 混用」的失败机理讲到字节级的工程记录。结论很硬：在 Postgres 里，C++ 的危险不在于性能，而在于两套错误处理语义互相看不见——`palloc` 失败是一次跨栈帧的 `longjmp`，C++ 的 `catch` 接不住，析构函数也不会跑。文章给出四种隔离强度不同的解法，从「靠代码边界」到「靠进程边界」，并诚实地说明最后一种只是缓解而不是保证。读完你能为自己手上的扩展挑一个合适的边界。

---

我们在 ClickHouse 开发过几个 Postgres 扩展：

* [pg_clickhouse](https://clickhouse.com/blog/introducing-pg_clickhouse)（clickhouse fdw）
* [pg_re2](https://clickhouse.com/blog/introducing-pg_re2-regex-in-postgres)（把 re2——ClickHouse 使用的同一个正则引擎——集成进 Postgres）
* [pg_chdb](https://clickhouse.com/blog/introducing-chdb-postgres)（在 Postgres 的 COPY 里提供 ClickHouse 的对象存储能力）
* [pg_stat_ch](https://clickhouse.com/blog/pg_stat_ch-postgres-extension-stats-to-clickhouse)（上报 metrics 与 logs）

这些工作都涉及把 C++ 带进 Postgres 扩展。Postgres 是 C 写的。C 和 C++ 应该能好好相处吧？

并不能。Postgres 有一套围绕 [MemoryContext](https://www.cybertec-postgresql.com/en/memory-context-for-postgresql-memory-management/) 构建的内存分配模式。应当使用 `palloc`/`pfree` 而不是 `malloc`/`free`。这些函数会把分配与某个 MemoryContext 关联起来，而 MemoryContext 可以当作 [arena 分配器](https://en.wikipedia.org/wiki/Region-based_memory_management)使用：在事务结束、聚合结束之类的时间点，一次性释放全部内存。MemoryContext 还可以挂回调来充当析构函数。Postgres 通过抛错来处理内存分配失败，为此它有一整套 `PG_TRY`/`PG_CATCH`/`PG_FINALLY` 宏，构建在 [setjmp/longjmp](https://en.cppreference.com/c/program/setjmp) 之上。`PG_FINALLY` 是另一种构造类 [RAII](https://en.wikipedia.org/wiki/Resource_acquisition_is_initialization) 析构逻辑的手段。

而 C++ 代码通常用 `new`/`delete`，它会调用构造/析构函数，并在分配失败时抛出 [std::bad_alloc](https://en.cppreference.com/cpp/memory/new/bad_alloc)。这两套体系互不兼容：`setjmp`/`longjmp` 会跳过 C++ 的清理逻辑；跳过自动对象上非平凡析构函数的执行属于[未定义行为](https://eel.is/c++draft/csetjmp.syn)，而不只是泄漏。`PG_FINALLY` 和 MemoryContext 回调并不能让这种跳转变得安全。异常会绕开 `PG_CATCH`/`PG_FINALLY`。更糟的是，未捕获的异常会导致进程 abort，即便是在 background worker 里，也会让 Postgres 的 postmaster 进程因为担心共享内存已被破坏而不得不重启一切。

这几个扩展各自采取了不同的内存安全策略。

{{< figure src="/images/posts/clickhouse/blog-0646-memory-safety-postgres-extensions-c-cpp/01-flow.svg" caption="Postgres 的 ERROR 语义：palloc 失败时 ereport 用 longjmp 直接回跳到 PG_CATCH，中间栈帧上的 C++ 析构函数全部被跳过，因此 C++ 的 try/catch 无论怎么包都接不住。" >}}

## pg_clickhouse {#pg_clickhouse}

在 pg_clickhouse 里，我们彻底根除了 C++ 的使用。这包括用一个全新的 C 库 [clickhouse-c](https://github.com/ClickHouse/clickhouse-c) 替换 [clickhouse-cpp](https://github.com/clickhouse/clickhouse-cpp)，而我们最近又把它包进另一个库 [pg-clickhouse-c](https://github.com/ClickHouse/pg-clickhouse-c)，以便在保持 clickhouse-c 通用性的同时把 Postgres 相关逻辑集中起来。clickhouse-c 被设计成与传输层无关，在 Native 协议之外也支持 [Native](https://clickhouse.com/docs/reference/formats/Native) 格式，因此现在 HTTP 驱动通过在 HTTP 上使用 Native 格式，与二进制驱动共享了大量编解码逻辑。HTTP 侧我们使用 libcurl，它提供的接口足够底层，能很好地配合 Postgres 的环境。

例如，此前在 `binary.cpp` 里，`make_datum` 这样转换一个 ClickHouse String：

```cpp
auto s = std::string(col->AsStrict<ColumnString>()->At(row));
ret = PointerGetDatum(cstring_to_text_with_len(s.data(), s.size()));
```

`cstring_to_text_with_len` 会用 `palloc` 分配一个 Postgres text 值。如果该分配失败，Postgres 会抛出 ERROR 并跳转到它的错误处理器，从而绕过 `s` 的析构函数。外面套的 C++ try/catch 无法捕获这次跳转。

## pg_re2 {#pg_re2}

对于 pg_re2，C++ 被限制在 [re2_wrapper.cpp](https://github.com/ClickHouse/pg_re2/blob/main/src/re2_wrapper.cpp) 这一个文件里。所有 C++ 分配都发生在 C++ try/catch 内部，而且它不会回调 Postgres 的 C 代码。对这个封装来说，关注点分离已经足以在两套体系之间画出清晰的界线。

## pg_chdb {#pg_chdb}

pg_chdb 复用了 pg-clickhouse-c 来编解码 native block。它最初把 [libchdb](https://clickhouse.com/docs/chdb/) 加载到 background worker 里，后来把 libchdb 移进一个独立的 helper 可执行文件。隔离 libchdb 本身就是目的：它的 C++ 运行时、线程、内存分配和失败都发生在 Postgres backend 或受管 background worker 之外。backend 会 fork 并 exec 这个 helper，所以它仍是 postmaster 的后代进程，但 postmaster 不把它当 background worker 管理。这个 helper 只需要足够的信息来跑一条 ClickHouse 查询并交换 Native block，因此完全不需要 Postgres 头文件。于是 libchdb 崩溃只会让调用它的那次操作失败，而不会自己触发 Postgres 的集群崩溃恢复。

## pg_stat_ch {#pg_stat_ch}

pg_stat_ch 依赖 OpenTelemetry 库和 [Arrow 的 C++ 绑定](https://arrow.apache.org/docs/cpp/)，因为 [nanoarrow](https://arrow.apache.org/nanoarrow/latest/) 缺少很多 IPC 特性。C++ 代码被隔离在一个 Postgres background worker 里，我们再为它加上 C++ 异常处理和 PG 异常处理。terminate handler 会把未捕获异常 / `std::terminate` 通过 `ereport(FATAL)` 路由出去，而不是走默认的 `abort()` / SIGABRT。FATAL 通常会执行 Postgres 的进程退出清理并以状态 1 退出。如果共享内存分离也干净完成，postmaster 会把它接受为非崩溃退出；随后 worker 会按 `bgw_restart_time` 重启。相比之下，异常的 worker 终止可能触发全集群崩溃恢复并断开其他会话。

这是一种缓解措施，不是通用的崩溃隔离保证。FATAL 修复不了不一致的共享内存，清理失败仍会让 postmaster 把退出视为崩溃。此外，如果进程级 terminate handler 是被库的线程调用的，也需要仔细审视：它并不能让 Postgres 的错误处理与退出回调变得可被任意线程安全调用。

写这篇博客的过程中暴露了一个具体的所有权问题，已在 [PR #126](https://github.com/ClickHouse/pg_stat_ch/pull/126) 中修复：一次被中断的 dequeue 可能让某个 slot 指向已释放的错误文本或已释放的查询文本。恢复流程会在 tail 前进之前重试该 slot，从而可能对同一个引用二次释放。长期来看，像 pg_chdb 那样把 C++ 依赖搬进 helper 可执行文件会进一步加固 pg_stat_ch。[PR #129](https://github.com/ClickHouse/pg_stat_ch/pull/129) 是第一步：把 C++ 隔离在 `src/exporter` 里、不依赖 Postgres，并让 `bgworker.c` 处理 C/C++ 边界。

> 💡 **译注**：为什么「跳过析构函数」比泄漏严重得多？C++ 的自动对象（栈上的 `std::string`、`std::vector`）在离开作用域时必须由编译器插入的清理代码释放；`longjmp` 直接把栈指针拨回 `PG_CATCH` 的位置，这段清理代码从未执行。此时对象仍然「活着」但其底层内存从未释放，标准直接把它定义为未定义行为——它可能在别处被再次析构、可能保持一个已失效的指针、也可能让 RAII 持有的锁永远不释放。所以「用 `PG_FINALLY` 补一下清理」并不够：真正安全的做法是让 `palloc` 失败的那条路径上不存在需要运行的 C++ 析构函数，这也就是为什么要按上面的顺序从「作用域隔离」一路推到「进程隔离」。

---

## 总结

- **两套错误语义必须选一边**：Postgres 用 `longjmp` 跳栈，C++ 用异常展开栈，二者不能在同一条失败路径上共存。要么像 pg_clickhouse 那样彻底不用 C++，要么把 C++ 关进不会被 Postgres ERROR 穿过的边界。
- **隔离强度有光谱**：单个文件的封装（pg_re2）依赖「不回调 Postgres C 代码」这一约定；进程隔离（pg_chdb）则把崩溃也一并隔离。约定靠人守，进程边界靠内核守。
- **`ereport(FATAL)` 只是缓解**：它能避免 `abort()` 触发全集群恢复，但前提是共享内存分离干净；共享内存已损坏时 FATAL 无法修复，清理失败仍会被判为崩溃。
- **中断路径最容易被忽略**：dequeue 被中断后 slot 仍指向已释放文本，重试即二次释放——这类问题只有在写文档、逐条走查所有权时才暴露出来。
- **一句话**：在 Postgres 里引入 C++ 的成本不在编译，而在「谁负责在跳栈时释放什么」这个必须提前想清楚的问题。
