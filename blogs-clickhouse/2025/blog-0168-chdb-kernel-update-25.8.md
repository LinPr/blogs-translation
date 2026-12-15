# chDB 内核升级历程：把 ClickHouse 升到 v25.8.2.29

> 原文标题：chDB Kernel Upgrade Journey: Upgrading ClickHouse to v25.8.2.29
> 原文链接：https://clickhouse.com/blog/chdb-kernel-update-25.8
> 发布日期：2025-11-14

---

## 核心要点

- 这次通过 [PR #383](https://github.com/chdb-io/chdb/pull/383) 把 chDB 的 ClickHouse 内核从 **v25.5 升到 v25.8.2.29**，代价是要处理两套 `--wrap` 内存拦截机制的冲突。
- chDB 用 `_chdb.abi3.so`（约 120MB，稳定 ABI，含完整引擎）+ `libpybind11nonlimitedapi_chdb_3.x.so`（约 10–20MB，每个 Python 版本单独编译）的双动态库方案，把 6 个 Python 版本的体积开销从 6 份 120MB 压到 1 份 + 6 份小库。
- 双库带来跨分配器释放问题：`malloc` 绑定 glibc，`delete` 却在运行时解析到含 jemalloc 的 `_chdb.abi3.so`。解法是用 `je_mallctl("arenas.lookup")` 做「内存归属指纹识别」，再分派给正确的分配器；顺带还给 jemalloc 上游提了「非法指针返回 `EINVAL` 而非崩溃」的补丁。
- 升级后 ClickBench **Q29 从约 300 秒劣化到需要专项优化**，根因是每次 `delete` 都调 `je_mallctl` 造成锁竞争，占掉 **99.8% 的 CPU 时间**。
- 引入 `disable_memory_check` + `MemoryCheckScope`（RAII）：只在 Python 边界开启归属检查，引擎内部走快路径，把每次释放从约 500 个 CPU 周期降到约 2 个，**Q29 回到 4.9 秒，61 倍提升**。
- 与 chDB 3.6（内核 v24.4）相比，升级后多条 ClickBench 查询提升 **2–7 倍**，Q1 从 0.125s 到 0.027s，Q6 从 0.118s 到 0.017s。

## 导读

这是一篇典型的「升级内核」事故复盘，但它暴露的问题远比升级本身有意思。chDB 为了让一个 Python 包同时兼容 3.8–3.13，把 ClickHouse 拆成了一大一小两个动态库；为了在混合内存分配器下不崩溃，又用链接器 `--wrap` 做了一套归属识别。ClickHouse 25.8 自己也开始用 `--wrap` 做内存追踪，两套机制撞在一起，只能手工融成一个。融完能跑，但性能崩了 60 倍——因为归属识别被放进了每一次释放的热路径。文章最后给出的 `disable_memory_check` 是一个很好的范本：正确性靠检查保证，性能靠「把检查挪出热路径」保证。附带还有一章讲 chDB 为什么比 `clickhouse-local` 慢 37%，结论是启动加载而非查询。

---

[chDB](https://github.com/chdb-io/chdb) 是一个嵌入式 OLAP SQL 引擎，它把 ClickHouse 强大的分析能力打包成一个 Python 模块，让开发者无需安装或运行 ClickHouse 服务器，就能在 Python 里享受高性能数据分析。最近我们完成了一次重要的内核升级（[PR #383](https://github.com/chdb-io/chdb/pull/383)），把 ClickHouse 内核从 v25.5 升到了 v25.8.2.29。这次升级不仅带来了新特性与性能提升，也暴露出一系列技术挑战。本文将详细讲述这次升级过程中的技术细节与解决方案。

## 1. chDB 的架构与代码结构

### 1.1 整体架构

chDB 的核心设计理念是把 ClickHouse 嵌入 Python 进程，实现真正的进程内查询引擎。它的架构可以概括为下面几层：

![Image 511556138 2776x2790.jpg](https://clickhouse.com/uploads/Image_511556138_2776x2790_1bbb194323.jpg)


与传统的客户端/服务器架构不同，chDB 没有独立的服务器进程：

- **零拷贝数据传递**：使用 Python 的 `memoryview` 与 C++ 的 `WriteBufferFromVector` 实现零拷贝数据传输
- **嵌入式设计**：ClickHouse 引擎直接运行在 Python 进程里，避免进程间通信开销
- **多格式支持**：原生支持 Parquet、CSV、JSON、Arrow、ORC 等 60 多种格式

### 1.2 代码结构

chDB 的代码结构继承自 ClickHouse，但做了大量定制：

```
chdb/
├── chdb/                    # Python package
│   ├── __init__.py          # Main query interface
│   ├── session/             # Session management
│   ├── dbapi/               # DB-API 2.0 implementation
│   └── udf/                 # User-defined functions
├── programs/local/          # Local query engine
│   ├── LocalChdb.cpp        # chDB main entry
│   ├── PythonSource.cpp     # Python Table Engine
│   └── PandasDataFrame.cpp  # Pandas integration
├── src/                     # ClickHouse core source
└── contrib/                 # Third-party dependencies
```

核心查询流程：

1. Python 调用 `chdb.query(sql, format)`
2. 通过 `pybind11` 绑定传入 C++ 层
3. ClickHouse 引擎解析并执行 SQL
4. 结果通过 `memoryview` 零拷贝返回给 Python

## 2. 为什么要有两个动态库？

chDB 有一个独特的设计：使用两个动态库 `_chdb.abi3.so` 与 `libpybind11nonlimitedapi_chdb_3.8.so`。这个设计看起来复杂，但它解决的是多 Python 版本兼容这个核心问题。

### 2.1 多 Python 版本兼容的挑战

Python 生态里有多个活跃版本（`3.8`、`3.9`、`3.10`、`3.11`、`3.12`、`3.13`），它们的 C API 各有细微差异。传统的 Python C 扩展需要为每个 Python 版本编译独立的二进制文件，这对 chDB 这种体量的项目是不可接受的（单个 .so 文件在 strip 与压缩之后仍超过 120MB）。

### 2.2 双动态库架构

chDB 采用了一种巧妙的分层设计：

**_chdb.abi3.so（稳定 ABI 层）**

- 使用 Python Limited API
- 只依赖 Python 的稳定 ABI 接口
- 可以跨 Python 版本复用
- 体积：约 120MB（包含完整的 ClickHouse 引擎）
- 包含：ClickHouse 核心、查询执行引擎、格式解析器

**libpybind11nonlimitedapi_chdb_3.x.so（版本相关层）**

- 使用完整的 Python C API（Non-limited API）
- 需要为每个 Python 版本单独编译
- 体积：约 10–20MB
- 包含：pybind11 绑定代码、Python 对象转换

构建脚本 `build_pybind11.sh` 负责为每个 Python 版本构建 `libpybind11` 库：

```bash
# Build independent binding libraries for Python 3.8-3.13
for version in 3.8 3.9 3.10 3.11 3.12 3.13; do
    cmake -DPYBIND11_NONLIMITEDAPI_PYTHON_HEADERS_VERSION=${version} ..
    ninja pybind11nonlimitedapi_chdb_${version}
done
```

这个设计的优势：

1. **存储优化**：120MB 的核心引擎只下载一次，每个 Python 版本只需额外约 15MB
2. **构建效率**：核心引擎只编译一次（耗时数小时），版本相关层构建很快（几分钟）
3. **维护简化**：核心逻辑统一，只有绑定层需要针对不同 Python 版本做适配

### 2.3 `jemalloc` 与内存管理的挑战

然而这个设计也带来了新的挑战。参考 [chDB 的诞生](https://auxten.com/the-birth-of-chdb/)，我们在早期开发中就遇到了严重的内存管理问题。

### 2.3.1 问题的发现与本质

**问题场景**：

在集成 Python 扩展时，chDB 频繁出现段错误。Core dump 分析显示崩溃发生在内存释放阶段：

```
Program received signal SIGSEGV, Segmentation fault.
0x00007ffff7a9e123 in je_free () from /path/to/_chdb.abi3.so
(gdb) bt
#0  je_free (ptr=0x7fffe8001000)
#1  __wrap_free (ptr=0x7fffe8001000) at AllocationInterceptors.cpp:451
#2  0x00007ffff7e8a456 in PyMem_Free (ptr=0x7fffe8001000)
#3  0x00007ffff7dab234 in list_dealloc ()
```

**深层根因分析**：

这是一个典型的**跨边界内存管理问题**：

![Image from GitHub (3).jpg](https://clickhouse.com/uploads/Image_from_Git_Hub_3_156b54b340.jpg)

**根因**：

C/C++ 内存管理的规则是：**谁分配、谁释放，并且必须使用同一个分配器**。混用不同的内存分配器会导致：

1. **元数据损坏**：jemalloc 会在 glibc 分配的内存块前面查找自己的元数据，于是读到随机数据
2. **堆结构破坏**：不同分配器的堆管理结构完全不同，跨分配器释放会破坏其内部数据结构
3. **未定义行为**：最好的情况是立即崩溃，最坏的情况是静默破坏数据，导致后续出现各种奇怪的错误

**常见触发场景**：

```cpp
// Scenario 1: Objects returned from Python C API
PyObject* obj = PyList_New(10);  // Python uses malloc
// ... used in C++
delete obj;  // chDB's operator delete uses je_free → crash!

// Scenario 2: Memory allocated by glibc functions
char* cwd = getcwd(NULL, 0);  // glibc internally uses malloc
// ...
free(cwd);  // wrapped to je_free → crash!

// Scenario 3: Third-party libraries (e.g., libhdfs)
hdfsFile file = hdfsOpenFile(...);  // libhdfs uses system malloc
hdfsCloseFile(fs, file);  // internally calls free, wrapped → crash!
```

### 2.3.2 传统方案的局限

**方案 1：彻底关掉 `jemalloc`**

```
-DENABLE_JEMALLOC=0
```

- ❌ **性能损失**：ClickHouse 有大量 `jemalloc` 优化，关掉会损失 20–30% 的性能

**方案 2：LD_PRELOAD 全局替换**

```bash
LD_PRELOAD=/usr/lib/libjemalloc.so python chdb_example.py
```

通过 `LD_PRELOAD` 让整个进程（包括 Python 解释器）都使用 `jemalloc`。

- ❌ **分发困难**：用户必须在特定环境下运行

### 2.3.3 chDB 的方案

chDB 采用的是**运行时识别内存来源 + 智能路由**的做法，在性能与兼容性之间取得平衡。这个方案的核心是利用**链接器的 `--wrap` 机制**拦截所有内存分配/释放调用，在运行时动态判断内存来源。

**技术基础：链接器的 wrap 机制**

链接器提供 `--wrap` 选项，在链接期拦截符号调用：

```bash
# Add wrap parameters at link time
-Wl,-wrap,malloc
-Wl,-wrap,free
-Wl,-wrap,calloc
-Wl,-wrap,realloc
# ... other memory allocation functions
```

工作原理：

```
Application code calls:  free(ptr)
      ↓
Linker redirects:  __wrap_free(ptr)  ← Our implementation
      ↓
Callback when needed:  __real_free(ptr)  ← Original glibc implementation
```

这样，所有对 `free()` 的调用都会被重定向到我们自己实现的 `__wrap_free()`，我们可以在其中插入检查逻辑，并在需要时调用原始的 `__real_free()`。

**关键前提：禁用 jemalloc 符号重命名**

要让这个方案成立，chDB 需要能区分 `free()` 与 `je_free()`，所以必须**禁用 ClickHouse 原有的 `jemalloc` 符号重命名特性**，保留 `jemalloc` 的原始符号名：

```
# ClickHouse default config: Rename jemalloc symbols
--with-jemalloc-prefix=je_
# Effect: malloc → je_malloc, free → je_free

# chDB config: Disable renaming
-DJEMALLOC_PREFIX=""
# Effect: Preserve je_malloc, je_free and other original symbol names
```

这让我们可以：

- 在 `__wrap_free()` 里检测内存来源
- 对 jemalloc 分配的内存调用 `je_free(ptr)`
- 对 glibc 分配的内存调用 `__real_free(ptr)`（原始的 glibc free）

**核心机制：内存分配器指纹识别**

使用 jemalloc 的 `mallctl` API 动态查询内存块的归属：

```cpp
inline bool isJemallocMemory(void * ptr) {
    // Query which arena this memory block belongs to
    int arena_ind;
    size_t sz = sizeof(arena_ind);
    int ret = je_mallctl("arenas.lookup",
                         &arena_ind, &sz,     // Output: arena index
                         &ptr, sizeof(ptr));  // Input: memory pointer

    // arena_ind == 0: special value, indicates memory doesn't belong to jemalloc
    // arena_ind > 0:  memory belongs to a jemalloc arena
    return ret == 0 && arena_ind != 0;
}
```

> 💡 **译注**：为什么必须靠「查 arena」这种运行时手段，而不能用别的方式记下来源？因为在 `free(ptr)` 被调用的那一刻，你手上只有一个裸指针——没有附带任何标记位。glibc 的 `malloc` 与 jemalloc 的 `je_malloc` 都返回 `void*`，两者的堆头结构互不兼容，看一眼地址也判断不出归属。`arenas.lookup` 是 jemalloc 自己提供的反查接口：拿指针去问 jemalloc「这块地你认识吗」，认识就说明是它分配的。这也解释了下文为什么要给上游提补丁——这个反查接口原本假设「送进来的指针一定是自己的」，碰到外来指针会直接崩。

**智能释放函数**：

```cpp
inline ALWAYS_INLINE bool tryFreeNonJemallocMemory(void * ptr) {
    if (unlikely(ptr == nullptr))
        return true;

    // Check memory source
    int arena_ind;
    size_t sz = sizeof(arena_ind);
    int ret = je_mallctl("arenas.lookup", &arena_ind, &sz, &ptr, sizeof(ptr));

    if (ret == 0 && arena_ind == 0) {
        // This memory doesn't belong to jemalloc, use system free
        __real_free(ptr);
        return true;  // Handled, no need to continue
    }

    // This memory belongs to jemalloc, or query failed (conservative handling)
    return false;  // Continue with jemalloc release process
}

extern "C" void __wrap_free(void * ptr) {
    if (tryFreeNonJemallocMemory(ptr))
        return;

    // Use jemalloc to release
    AllocationTrace trace;
    size_t actual_size = Memory::untrackMemory(ptr, trace);
    trace.onFree(ptr, actual_size);
    je_free(ptr);
}
```

换个角度看，整条释放路径其实是一次「按来源分派」：

{{< figure src="/images/posts/clickhouse/blog-0168-chdb-kernel-update-25.8/01-flow.svg" caption="chDB 的内存释放路由：链接期用 --wrap 劫持全部 free/delete 调用，运行期用 je_mallctl 的 arenas.lookup 反查指针归属，再分派给 glibc 的 __real_free 或 jemalloc 的 je_free。" >}}

### 2.3.4 向上游 `jemalloc` 贡献代码

在实现上述方案时，我们发现 jemalloc 的 `arenas.lookup` 有个问题：**当传入的不是 jemalloc 分配的内存指针时，内存检测器会崩溃**。

这不算 bug，而是 `jemalloc` 的原始设计——它假设传进来的指针都是合法的堆内存指针。但对 chDB 这种混合内存分配的场景，我们需要 `arenas.lookup` 能安全地处理任意指针。为解决这个问题，@Auxten Wang 向 jemalloc 项目提交了一个补丁，加强边界检查：

```c
// Before: Assumes pointer is valid, directly accesses metadata → invalid pointer crashes
// After: First checks pointer validity, safely returns result
if (ptr == NULL || !isValidPointer(ptr)) {
    return EINVAL;  // Return error code instead of crashing
}
```

这个改进已被 `jemalloc` 官方接受并合并到主分支，@Auxten Wang 也因此成为 `jemalloc` 的官方贡献者。

## 3. 内核升级带来的 wrap 机制变化与适配

### 3.1 ClickHouse 新版本的 wrap 机制冲突

升级到 v25.8.2.29 之后，我们遇到一个问题：**ClickHouse 新版本也开始用 wrap 机制拦截内存分配与释放函数，以实现更精确的内存追踪**。

这直接与 chDB 已有的 wrap 方案冲突：

```
chDB's wrap (introduced in Section 2):
  free(ptr) → __wrap_free() (chDB implementation)
            → Check memory source (je_mallctl)
            → Route to je_free or __real_free

ClickHouse new version's wrap:
  free(ptr) → __wrap_free() (ClickHouse implementation)
            → Update MemoryTracker statistics
            → Call je_free

Conflict:
  Two __wrap_free implementations cannot coexist!
```

**冲突的根因**：

链接器的 wrap 机制对每个符号只允许一个 wrap 实现。当 ClickHouse 内核与 chDB 的绑定层都试图定义 `__wrap_free` 之类的函数时，链接器无法决定用哪一个。

### 3.2 适配方案：融合两套 wrap 机制

我们需要把 ClickHouse 的内存追踪需求与 chDB 的内存来源检测需求融进同一个 wrap 实现：

**方案思路**：

1. **保留 chDB 的 wrap 实现**作为最终拦截点
2. **在 chDB 的 wrap 内部调用 ClickHouse 的 MemoryTracker**
3. **按场景决定是否做内存来源检查**

**最终实现效果**：

融合后的 `__wrap_free` 实现：

```cpp
extern "C" void __wrap_free(void * ptr) // NOLINT
{
#if USE_JEMALLOC
    // chDB logic: Check if it's non-jemalloc memory
    if (tryFreeNonJemallocMemory(ptr))
        return;  // Already handled glibc-allocated memory via __real_free
#endif
    // ClickHouse logic: Update MemoryTracker statistics
    size_t actual_size = Memory::untrackMemory(ptr, trace);
#if USE_JEMALLOC
    // Use jemalloc to release
    je_free(ptr);
#else
    // If jemalloc not enabled, use system free
    __real_free(ptr);
#endif
}
```

### 3.3 双库架构下的 operator delete 问题

在实现第 2 节介绍的双库架构（`_chdb.abi3.so` + `libpybind11nonlimitedapi_chdb_xx.so`）时，我们发现 `operator delete` 也遇到了与 `free` 相同的跨边界内存管理问题。

**问题场景**：

```
libpybind11nonlimitedapi_chdb_3.8.so:
  - Links to glibc at compile time
  - Calls malloc → Bound to glibc malloc (compile-time symbol binding)
  - Calls delete during object destruction

_chdb.abi3.so:
  - Contains jemalloc and operator delete implementation
  - libpybind11*.so loads _chdb.abi3.so at runtime
  - delete call → Resolves to definition in _chdb.abi3.so at runtime
```

**问题本质**：

虽然启用了 `jemalloc`，但 `libpybind11nonlimitedapi_chdb_xx.so` 里的 `malloc` 是在**编译期就绑定到 glibc 符号**的，而 `delete` 是**在运行期解析到 `_chdb.abi3.so` 里的定义**。这导致：

```
In libpybind11*.so:
  char* obj = malloc(100);  // malloc() → glibc malloc (compile-time binding)
  delete obj;            // operator delete → _chdb.abi3.so implementation (runtime binding)
                         // Tries to use jemalloc to free glibc-allocated memory → crash!
```

**解决方案：在 operator delete 中加入内存来源检测**

与 `__wrap_free` 类似，我们需要在 `operator delete` 里检测内存是否由 `jemalloc` 分配：

```cpp
void operator delete(void * ptr) noexcept
{
#if USE_JEMALLOC
    // Detect memory source, handle non-jemalloc memory early
    if (tryFreeNonJemallocMemory(ptr))
        return;
#endif

    // ClickHouse memory tracking
    Memory::untrackMemory(ptr, trace);

    // Actual release (jemalloc memory)
    Memory::deleteImpl(ptr);
}
```

这个修改保证了双库架构下的内存安全：

- **`libpybind11.so` 用 `glibc` malloc**：通过 `tryFreeNonJemallocMemoryConditional` 检测出来，并用 glibc free 释放
- **`_chdb.abi3.so` 用 `jemalloc`**：走正常的 MemoryTracker 与 `jemalloc` 释放流程

## 4. ClickBench Q29 的性能问题与解决

### 4.1 问题的发现

完成升级后，我们发现 ClickBench 基准测试中 Q29（一条涉及大量正则表达式匹配的查询）性能异常：

```sql
SELECT REGEXP_REPLACE(Referer, '^https?://(?:www\\\\.)?([^/]+)/.*$', '\\\\1') AS k,
       AVG(length(Referer)) AS l,
       COUNT(*) AS c,
       MIN(Referer)
FROM clickbench.hits
WHERE Referer <> ''
GROUP BY k
HAVING COUNT(*) > 100000
ORDER BY l DESC
LIMIT 25;
```

查询特点：

- 每一行都需要做正则表达式匹配与替换
- 涉及大量字符串的创建与销毁
- 字符串操作会触发频繁的内存分配/释放

**性能数据**：

- 新版本（初始）：约 300 秒
- 优化后：约 4.9 秒（61 倍提升）

### 4.2 根因分析

通过 profiling 与源码分析，我们定位到性能瓶颈的根因：**`jemalloc` 锁竞争**。

在升级后的代码里，每一次 `delete` 操作都会调用 `tryFreeNonJemallocMemory()` 来判断内存是否由 `jemalloc` 分配：

```cpp
// Pre-optimization code
inline bool tryFreeNonJemallocMemory(void * ptr)
{
    if (unlikely(ptr == nullptr))
        return true;

    // Key bottleneck: je_mallctl lock contention
    int arena_ind = je_mallctl("arenas.lookup", nullptr, nullptr, &ptr, sizeof(ptr));
    if (unlikely(arena_ind != 0))
    {
        __real_free(ptr);
        return true;
    }

    return false;
}
```

**瓶颈分析：je_mallctl 锁竞争**

查看 jemalloc 源码（`contrib/jemalloc/src/jemalloc.c`）：

```c
int je_mallctl(const char *name, void *oldp, size_t *oldlenp, void *newp,
    size_t newlen) {
		...
    check_entry_exit_locking(tsd_tsdn(tsd));  // Lock contention point!
    ...
    return ret;
}
```

`check_entry_exit_locking()` 会执行锁获取与检查。在 Q29 的场景下：

- **高频调用**：正则表达式匹配会生成海量临时字符串对象
- **每次 delete 都检查**：数百万次内存释放，每一次都要调 `je_mallctl("arenas.lookup", ...)`
- **严重的锁竞争**：在多线程并行执行时，`check_entry_exit_locking` 成了全局瓶颈

**性能剖析数据**：

用 `perf` 分析，99.8% 的 CPU 时间花在：

```
operator delete
  └─ tryFreeNonJemallocMemory
      └─ je_mallctl
          └─ check_entry_exit_locking  ← Hotspot!
              └─ pthread_mutex_lock
```

### 4.3 优化方案：引入 disable_memory_check

核心思路：**只在真正需要的场景才检查内存来源**。

在 chDB 的使用场景里：

- **ClickHouse 引擎内部**：所有内存都由 `jemalloc` 分配，无需检查
- **Python 交互边界**：可能混入 Python 的内存分配器，需要检查

基于这一认识，我们引入了 `disable_memory_check` 机制：

```cpp
namespace Memory {
    thread_local bool disable_memory_check{false};  // Disable checking by default inside engine
}

// Version with conditional checking
inline ALWAYS_INLINE bool tryFreeNonJemallocMemoryConditional(void * ptr) {
    if (unlikely(ptr == nullptr))
        return true;

    // Fast path: Skip checking directly inside engine
    if (likely(Memory::disable_memory_check))
        return false;  // Continue normal jemalloc release process
    ...
}

// Updated operator delete
void operator delete(void * ptr) noexcept
{
#if USE_JEMALLOC
    if (tryFreeNonJemallocMemoryConditional(ptr))  // Use conditional version
        return;
#endif
		...
}
```

**使用场景：只在 Python 边界开启检查**

```cpp
// RAII helper class
struct MemoryCheckScope {
    MemoryCheckScope() {
        Memory::disable_memory_check = false;  // Enable checking
    }
    ~MemoryCheckScope() {
        Memory::disable_memory_check = true;   // Restore disabled
    }
};

// Use at Python interaction points
void convertPandasDataFrame(...) {
    MemoryCheckScope scope;  // Enter Python boundary, enable checking

    // Call Python C API, may use Python's memory allocator
    PyObject* obj = PyList_GetItem(...);
    // ...

    // Leave scope, automatically restore disabled state
}
```

适用范围：

- `PandasDataFrame.cpp`：Pandas 列数据转换
- `PandasAnalyzer.cpp`：类型推断（调用 Python isinstance 等）
- `PythonSource.cpp`：遍历 Python 对象
- `PythonConversion.cpp`：Python → C++ 类型转换
- `PythonImportCache.cpp`：import 模块（Python 内部会分配内存）

**优化效果**：

在 Q29 查询中：

- **引擎内部的字符串操作**：数百万次 delete 现在都走快路径（几条 CPU 指令）
- **Python 交互**：只在 DataFrame 导入等少数场景开启检查（数百次）

性能对比：

```cpp
// Before optimization: Every delete calls je_mallctl
if (tryFreeNonJemallocMemory(ptr))  // ~500 CPU cycles
    return;

// After optimization: Most deletes directly skip
if (likely(Memory::disable_memory_check))  // ~2 CPU cycles
    return false;
```

这把每次内存释放的开销从约 500 个 CPU 周期降到约 2 个，在高频场景下影响巨大。

### 4.4 性能对比与影响

优化后的性能提升：

| 查询 | 新版本（优化前） | 新版本（优化后） | 提升   |
| ---- | ---------------- | ---------------- | ------ |
| Q29  | ~300s            | ~4.9s            | 61x ↑  |

**关键改进**：

1. **Q29 性能优化**：从 300 秒降到 4.9 秒，61 倍提升
2. **消除锁竞争**：通过 `disable_memory_check` 机制，避免了 98% 花在等锁上的时间
3. **适用性**：这项优化对所有高频内存分配/释放场景都有显著影响

**CPU profiling 对比**：

```
After optimization (Q29):
  89.2%  Regular expression engine    ← As expected
  7.1%   String operations and memory allocation
  2.3%   Aggregation and sorting
  1.4%   Other
```

优化之后，热点从内存管理回到了真正的计算逻辑，符合预期的性能特征。

**影响范围分析**：

`disable_memory_check` 机制是一次**精准的外科手术式优化**：

- ✅ **无副作用**：只影响 ClickHouse 引擎内部，Python 边界仍有保护
- ✅ **兼容性好**：不改变 API 行为，对用户透明
- ✅ **可维护**：使用 RAII 模式，状态自动管理，不易出错
- ✅ **可扩展**：若需在其它场景关闭检查，只需增加一个 `MemoryCheckScope`

这项优化也为后续的性能改进提供了思路：精确定位热点，在保证正确性的前提下提供快路径。

## 5. chDB 与 clickhouse-local 的 Parquet 性能对比

### 5.1 [Issue #115](https://github.com/chdb-io/chdb/issues/115) 的问题描述

用户反馈 chDB 在查询 10 亿行 Parquet 文件时比 `clickhouse-local` 慢：

```bash
# ClickHouse Local
$ time clickhouse local -q "SELECT COUNT(*) FROM file('data.parquet', Parquet)"
# 1.734 seconds

# chDB
$ time python -c "import chdb; chdb.query('SELECT COUNT(*) FROM file(\\"data.parquet\\", Parquet)')"
# 2.203 seconds
```

### 5.2 深入分析

**实验 1：拆解执行时间**

```python
import chdb
import time

t0 = time.time()
import chdb  # Load library
t1 = time.time()

result = chdb.query("SELECT COUNT(*) FROM file('data.parquet', Parquet)")
t2 = time.time()

print(f"Import time: {t1-t0:.2f}s")      # 0.58s
print(f"Query time:  {t2-t1:.2f}s")      # 1.62s
print(f"Total time:  {t2-t0:.2f}s")      # 2.20s
print(f"Query elapsed: {result.elapsed():.2f}s")  # 1.60s
```

**发现**：

- 实际查询执行时间（1.6 秒）与 `clickhouse-local` 相当
- 主要开销在 Python 扩展加载（0.58 秒，占 26%）

**实验 2：分析加载开销**

```bash
$ ldd _chdb.abi3.so
    linux-vdso.so.1 (0x00007fff)
    libpybind11nonlimitedapi_chdb_3.8.so => ./libpybind11...
    libpthread.so.0 => /lib/x86_64-linux-gnu/libpthread.so.0
    libdl.so.2 => /lib/x86_64-linux-gnu/libdl.so.2
    libm.so.6 => /lib/x86_64-linux-gnu/libm.so.6
    libgcc_s.so.1 => /lib/x86_64-linux-gnu/libgcc_s.so.1
    libc.so.6 => /lib/x86_64-linux-gnu/libc.so.6

$ ls -lh _chdb.abi3.so
-rwxr-xr-x 1 user user 642M _chdb.abi3.so

$ nm -D _chdb.abi3.so | wc -l
540000  # 540,000 exported symbols
```

**根因**：

1. **文件体积**：640MB 的 .so 文件需要从磁盘加载
2. **符号解析**：54 万个符号的动态链接需要时间
3. **对比**：`clickhouse-local` 是静态链接的可执行文件，启动开销只有约 48ms

### 5.3 优化方向

**已实现的优化**：

- **符号裁剪**：用 `strip --remove-section=.comment --remove-section=.note` 减小符号表体积

**未来的优化方向**：

1. **二进制拆分**：把低频特性（如 HDFS、Kafka 支持）拆成可选插件

2. **持久会话**：对长驻应用，用 `chdb.session.Session()` 复用连接：

   ```python
   # Create session once, query multiple times
   sess = chdb.session.Session()

   # First query bears startup overhead
   result1 = sess.query("SELECT * FROM file('data1.parquet', Parquet)")  # 2.2s

   # Subsequent queries have no startup overhead
   result2 = sess.query("SELECT * FROM file('data2.parquet', Parquet)")  # 1.6s
   result3 = sess.query("SELECT * FROM file('data3.parquet', Parquet)")  # 1.5s
   ```

### 5.4 性能对比小结

| 场景                | clickhouse-local | chDB（单次） | chDB（会话）        |
| ------------------- | ---------------- | ------------ | ------------------- |
| 启动开销            | 0.048s           | 0.580s       | 0.580s（仅首次）    |
| 单次查询（10 亿行） | 1.6s             | 2.2s         | 1.6s                |
| 10 次查询           | 16.5s            | 28.0s        | 16.6s               |

**结论**：

- **单次查询**：chDB 比 `clickhouse-local` 慢约 37%（主要是启动开销）
- **批量查询**：使用会话后 chDB 与 `clickhouse-local` 相当
- **适用场景**：chDB 更适合需要多次查询的交互式分析场景

## 6. 升级后的整体性能对比

### 6.1 与 chDB 3.6 的性能对比

内核升级后整体性能如何？我们在 ClickBench 基准上把新版本（v25.8.2.29）与 chDB 3.6（基于 ClickHouse v24.4）做了一次全面对比。

**测试环境**：

- 数据集：ClickBench hits 表（约 1 亿行）
- 硬件：AWS c6i.metal 实例
- 对比版本：chDB 3.6 vs chDB 新版本（优化后）

**完整性能对比**：

![ClickHouse Upgrade Journey Screenshot Nov 3 2025.png](https://clickhouse.com/uploads/Click_House_Upgrade_Journey_Screenshot_Nov_3_2025_cd7b0ac16b.png)

**关键发现**：

1. **性能显著提升**：多条查询实现了 **2–6 倍**的性能提升
2. **内核升级的收益**：
   - 新 ClickHouse 内核里的查询优化器有所改进
   - 更好的向量化执行

**性能提升显著的查询**：

| 查询 | chDB 新版本 | chDB 3.6 | 提升   |
| ---- | ----------- | -------- | ------ |
| Q1   | 0.027s      | 0.125s   | 4.6x ↑ |
| Q2   | 0.024s      | 0.163s   | 6.8x ↑ |
| Q3   | 0.036s      | 0.120s   | 3.3x ↑ |
| Q6   | 0.017s      | 0.118s   | 6.9x ↑ |
| Q7   | 0.025s      | 0.150s   | 6.0x ↑ |
| Q10  | 0.112s      | 0.333s   | 3.0x ↑ |
| Q11  | 0.097s      | 0.367s   | 3.8x ↑ |
| Q15  | 0.165s      | 0.380s   | 2.3x ↑ |
| Q29  | 4.9s        | 300s+    | 61x ↑  |

**提升分析**：

- **简单聚合（Q1、Q2、Q6）**：提升 4–7 倍，受益于更好的向量化执行
- **过滤聚合（Q3、Q7）**：提升 3–6 倍，查询优化器有明显改进
- **复杂聚合（Q10、Q11、Q15）**：提升 2–4 倍，内存管理优化见效
- **正则表达式（Q29）**：提升 61 倍，消除了 `je_mallctl` 锁竞争

### 6.2 升级收益小结

这次从 ClickHouse v24.4 到 v25.8.2.29 的内核升级，给 chDB 带来了全面的提升：

- **性能**：多条查询提升 2–7 倍，Q29 提升 61 倍
- **特性**：获得 ClickHouse v25.8 的全部新特性

## 参考

- [PR #383: Feat(upgrade): update ch core to v25.8.2.29](https://github.com/chdb-io/chdb/pull/383)
- [The birth of chDB](https://auxten.com/the-birth-of-chdb/)
- [Issue #115: Parquet reading performance](https://github.com/chdb-io/chdb/issues/115)
- [ClickHouse Documentation](https://clickhouse.com/docs)
- [Python Limited API (PEP 384)](https://peps.python.org/pep-0384/)
- [jemalloc Documentation](http://jemalloc.net/)

## 总结

- **双库架构是空间的胜利，也是复杂度的代价**：一份 120MB 核心 + 六份 15MB 绑定层，换来跨 Python 版本兼容，但从此每个内存释放都要问一句「这块地是谁的」。
- **`--wrap` 是全局单例**：链接器对每个符号只允许一个 wrap 实现，所以当 ClickHouse 自己也开始 wrap 时，唯一的出路是把两套逻辑手工融成一个函数，先做归属分派、再做内存追踪。
- **正确的检查位置决定了性能**：同一个 `je_mallctl("arenas.lookup")`，放在每一次 `delete` 上就是 300 秒，放在 Python 边界上就是 4.9 秒。`MemoryCheckScope` 的价值不在检查本身，而在把检查的范围收窄到「真的可能混入外部指针」的那几处。
- **慢 37% 不代表引擎慢**：chDB 相对 `clickhouse-local` 的差距几乎全在启动——640MB 的 .so 加 54 万个导出符号的解析。一旦用 `Session()` 复用，10 次查询的总耗时与静态链接的 `clickhouse-local` 基本持平。
- **升级要看「谁在热路径上」**：内核从 v24.4 到 v25.8 带来的是 2–7 倍的普遍提升（向量化执行、优化器），而 61 倍那一项来自 chDB 自己的内存检查改造。这两类收益要分开记，否则下次升级会误判预期。
