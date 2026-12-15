# 基于 ClickHouse 的栈迹相似度系统：分析我们 CI 里的崩溃栈迹

> 原文标题：Trace similarity systems on top of ClickHouse to analyze crash stack traces from our CI
> 原文链接：https://clickhouse.com/blog/trace-similarity-stack-traces
> 发布日期：2025-09-24
> 原文作者：Misha Shiryaev

---

## 核心要点

- ClickHouse 的 CI 在 AST Fuzzing、Stress 和 Functional 测试里会抓到大量崩溃日志，但报告高度重复，靠人眼分不清哪些是新 bug；系统把崩溃栈迹聚类后自动建/更新 GitHub issue。
- 架构上把「采集」与「分析」拆成两个 ClickHouse 集群：CI Logs 集群写 `crash_log_*` 分表，分析集群用 `REFRESH EVERY 30 MINUTE` 的 refreshable materialized view 通过 `remoteSecure` 拉最近 100 天数据。
- 清洗用两个 UDF：`cleanStackFrame` 剥掉帧地址、文件名与行号、ABI 后缀和 LLVM 相关字段，`cleanStackTrace` 逐帧应用并丢掉空帧与 `?`。
- 去重靠 `sipHash64(trace_full)` 和 `crash_issues` 表判定「已知/未知」；同时用出现在几个 PR、是否在 master（PR 号 0）上出现来过滤掉无意义的偶发栈迹。
- 相似度计算是 TraceSim 论文的实现，依赖 ClickHouse **25.4** 起提供的 `arraySimilarity`，权重用 IDF 经 `sigmoid(beta * (IDF - gamma))` 得到，阈值取 **0.68**。

## 导读

CI 里每天都会冒出几十份崩溃栈迹，它们大多只是同一个 bug 在不同编译配置下的变体——地址不同、行号不同、ABI 后缀不同。这篇文章讲 ClickHouse 团队如何用 ClickHouse 自己在这些噪声之上做聚类：先清洗成可比对的规范形式，再用哈希快速判定已知项，最后对剩下的做加权相似度匹配，命中已有关闭 issue 或完全新出现的才建 issue。最有参考价值的是三个工程细节：为什么清洗放在查询时做而不是落库时做、为什么 IDF 权重能压住「每个崩溃都有的公共帧」、以及并行度与阈值之间怎么取平衡。

---

## 问题

我们的 CI 系统很擅长抓 bug，有时会在 AST Fuzzing、Stress 和 Functional 测试中抓到崩溃日志。然而这些崩溃报告往往非常相似，很难判断哪些 bug 是真正新增的、哪些是已知的。

引用 [TraceSim: A Method for Calculating Stack Trace Similarity](https://arxiv.org/pdf/2009.12590) 一文的话：

> 许多当代软件产品都有自动崩溃报告子系统。但众所周知，同一个 bug 可能产生略有不同的报告。

这篇论文的方法论基于一个想法：相似的栈迹很可能由同一个 bug 引起。作者提出了一种计算栈迹相似度的方法，可用于把相似的崩溃栈迹归到一组。

分析并归组 ClickHouse Cloud 栈迹的系统，最早由我们的基础设施工程师 Michael Stetsyuk 搭建。它按栈迹给崩溃报告分组，并允许在 issue tracker 里跟踪它们。

与那套系统类似，我们想在 ClickHouse 之上构建一个栈迹相似度系统，用来分析 CI 里的崩溃栈迹。这套系统需要能够：

- 解析崩溃报告并提取栈帧。
- 计算栈迹之间的相似度。
- 把相似的新栈迹与已知栈迹归到一起。
- 在 GitHub 上创建并更新 issue 以跟踪 bug。

下面我会逐步详细描述每个环节，方便你为自己的需求搭一套类似的系统。

## 我们是怎么做的？

系统的高层架构如下：

![trace-blog-diagram.jpg](https://clickhouse.com/uploads/trace_blog_diagram_4819d96174.jpg)

### 第零步：收集崩溃报告，建好所有必需的表

我们需要从 CI 系统收集崩溃报告。幸运的是，这套系统已经运行了好几年。

简单说明：系统通过[物化视图](https://clickhouse.com/docs/materialized-view/incremental-materialized-view)把新行插入远端 ClickHouse 集群的表，目标表名由当前表结构加额外列计算得出。这让我们能在结构不同的表里保留历史数据，也能让不同 CI job 复用同一批表。管理这些表的脚本位于我们的 [ci](https://github.com/ClickHouse/ClickHouse/blob/b499c8df1f091cbba234bbf23ce8473a5834e8aa/ci/jobs/scripts/functional_tests/setup_log_cluster.sh#L74) 目录下。

我们需要的是 [system.crash_log](https://clickhouse.com/docs/operations/system-tables/crash-log) 表里的数据。CI Logs 集群上的表现在长这样：

```sql
SHOW TABLES LIKE 'crash_log_%';

    ┌─name───────────────────────────┐
 1. │ crash_log_12587237819650651296 │
 2. │ crash_log_12670418084883306529 │
 3. │ crash_log_1527066305010279420  │
 4. │ crash_log_15355897847728332522 │
 5. │ crash_log_15557244372725679386 │
 6. │ crash_log_18405985218782237968 │
 7. │ crash_log_2288102012038531617  │
 8. │ crash_log_3310266143589491008  │
 9. │ crash_log_6802555697904881735  │
10. │ crash_log_9016585404038675675  │
11. │ crash_log_9097266775814416937  │
12. │ crash_log_9243005856023138905  │
13. │ crash_log_9768092148702997133  │
14. │ crash_logs                     │
    └────────────────────────────────┘
```

```sql
SHOW CREATE TABLE crash_logs;

CREATE TABLE default.crash_logs
(
    `repo` String,
    `pull_request_number` UInt32,
    `commit_sha` String,
    `check_start_time` DateTime,
    `check_name` String,
    `instance_type` String,
    `instance_id` String,
    `hostname` LowCardinality(String),
    `event_date` Date,
    `event_time` DateTime,
    `timestamp_ns` UInt64,
    `signal` Int32,
    `thread_id` UInt64,
    `query_id` String,
    `trace` Array(UInt64),
    `trace_full` Array(String),
    `version` String,
    `revision` UInt32,
    `build_id` String
)
ENGINE = Merge('default', '^crash_log_')
```

<details><summary>这里是我们存储的数据示例</summary>

```sql
SELECT *
FROM crash_logs
WHERE event_date = today()
LIMIT 1

Row 1:
──────
repo:                ClickHouse/ClickHouse
pull_request_number: 85843
commit_sha:          41215391373ad2e277230939e887c834edeb16ce
check_start_time:    2025-08-19 10:07:50
check_name:          Stateless tests (arm_binary, parallel)
instance_type:       c8g.8xlarge
instance_id:         i-0b53d7dc362ab4cd8
hostname:            16ffef362c03
event_date:          2025-08-19
event_time:          2025-08-19 10:09:04
timestamp_ns:        1755598144624168055
signal:              6
thread_id:           6359
query_id:            5ce98be8-f4cb-4950-82a8-cc2720669cad
trace:               [280796479681009,280796479399548,280796479320368,188029769003464,188029769005984,188029769006680,188029679339096,188029679337384,188029679380404,188029836833040,188029837238400,188029837230992,188029837232044,188029915248680,188029915247868,188029915340828,188029915297288,188029915294080,188029915293160,…]
trace_full:          ['3. ? @ 0x000000000007f1f1','4. ? @ 0x000000000003a67c','5. ? @ 0x0000000000027130','6. ./ci/tmp/build/./src/Common/Exception.cpp:51: DB::abortOnFailedAssertion(String const&, void* const*, unsigned long, unsigned long) @ 0x000000000e33b1c8','7. ./ci/tmp/build/./src/Common/Exception.cpp:84: DB::handle_error_code(String const&, std::basic_string_view<char, std::char_traits<char>>, int, bool, std::vector<void*, std::allocator<void*>> const&) @ 0x000000000e33bba0','8. ./ci/tmp/build/./src/Common/Exception.cpp:135: DB::Exception::Exception(DB::Exception::MessageMasked&&, int, bool) @ 0x000000000e33be58','9. DB::Exception::Exception(String&&, int, String, bool) @ 0x0000000008db8658','10. DB::Exception::Exception(PreformattedMessage&&, int) @ 0x0000000008db7fa8','11. DB::Exception::Exception<>(int, FormatStringHelperImpl<>) @ 0x0000000008dc27b4','12. ./ci/tmp/build/./src/Storages/ObjectStorage/StorageObjectStorageConfiguration.cpp:212: DB::StorageObjectStorageConfiguration::addDeleteTransformers(std::shared_ptr<DB::RelativePathWithMetadata>, DB::QueryPipelineBuilder&, std::optional<DB::FormatSettings> const&, std::shared_ptr<DB::Context const>) const @ 0x00000000123eb110','13. ./ci/tmp/build/./src/Storages/ObjectStorage/StorageObjectStorageSource.cpp:555: DB::StorageObjectStorageSource::createReader(unsigned long, std::shared_ptr<DB::IObjectIterator> const&, std::shared_ptr<DB::StorageObjectStorageConfiguration> const&, std::shared_ptr<DB::IObjectStorage> const&, DB::ReadFromFormatInfo&, std::optional<DB::FormatSettings> const&, std::shared_ptr<DB::Context const> const&, DB::SchemaCache*, std::shared_ptr<Poco::Logger> const&, unsigned long, std::shared_ptr<DB::FormatParserSharedResources>, std::shared_ptr<DB::FormatFilterInfo>, bool) @ 0x000000001244e080','14.0. inlined from ./ci/tmp/build/./src/Storages/ObjectStorage/StorageObjectStorageSource.cpp:412: DB::StorageObjectStorageSource::createReader()','14. ./ci/tmp/build/./src/Storages/ObjectStorage/S... (line truncated to 2000 chars)
version:             ClickHouse 25.8.1.1
revision:            54501
build_id:            88351121A8340C83AB8A60BA97765ADC4B9B7786
```

</details>

很好，我们有了可分析的原始数据。

#### 拆分采集集群与分析集群，为分析建表

为了避免影响 CI 系统的性能，我们用另一个独立的 ClickHouse 集群来分析崩溃栈迹。下面这些表和物化视图负责把远端 CI Logs 集群的数据更新过来：

```sql
-- Create a table to store the raw stack traces with details about where and when they were appeared
CREATE TABLE default.stack_traces
(
    `repo` LowCardinality(String),
    `pull_request_number` UInt32,
    `commit_sha` String,
    `check_name` String,
    `check_start_time` DateTime('UTC'),
    `event_time` DateTime,
    `timestamp_ns` UInt64,
    `trace_full` Array(String),
    `Version` UInt32 DEFAULT now()
)
ENGINE = ReplacingMergeTree(Version)
PARTITION BY toYYYYMM(event_time)
ORDER BY (event_time, timestamp_ns, repo, check_start_time)
SETTINGS index_granularity = 8192;

-- create a refresheable materialized view to collect the data from the crash_logs table for the last 100 days
-- https://clickhouse.com/docs/materialized-view/refreshable-materialized-view
CREATE MATERIALIZED VIEW default._stack_traces_mv
REFRESH EVERY 30 MINUTE TO default.stack_traces
AS SELECT
    repo,
    pull_request_number,
    commit_sha,
    check_name,
    check_start_time,
    event_time,
    timestamp_ns,
    trace_full,
    now() AS Version
FROM remoteSecure('[HOST]', 'default', 'crash_logs', 'username', 'password')
WHERE event_date >= today() - INTERVAL 100 DAY;

-- Create a table to store the info about the GitHub issues created for the stack traces
CREATE TABLE default.crash_issues
(
    `created_at` DateTime,
    `updated_at` DateTime,
    `closed_at` DateTime,
    `repo` String,
    `number` UInt32,
    `state` Enum8('open' = 1, 'closed' = 2),
    `stack_traces_full` Array(Array(String)),
    `stack_traces_hash` Array(UInt64)
)
ENGINE = ReplacingMergeTree(updated_at)
PARTITION BY toYYYYMM(created_at)
ORDER BY (repo, number)
SETTINGS index_granularity = 8192;
```

从这时起，我们用的就是这个集群上的数据。数据每 30 分钟刷新一次，确保分析时能拿到最新的崩溃事件。

{{< figure src="/images/posts/clickhouse/blog-0877-trace-similarity-stack-traces/01-flow.svg" caption="崩溃栈迹从 CI Logs 集群经 refreshable materialized view 进入分析集群，清洗后按哈希分组，最后用 TraceSim 加权相似度比对已有关联 issue 的栈迹。" >}}

### 第一步：清洗崩溃栈迹

栈迹一旦落到独立集群，就需要清洗。栈迹里含有大量会影响相似度计算的噪声。噪声来源包括但不限于：

- 不同的编译器版本。
- 不同的构建配置（例如 debug 与 release）。
- 不同的环境（例如不同操作系统、不同硬件）。
- 栈迹里不同的文件名与行号。

为了清洗栈迹，我们定义了两个[用户定义函数](https://clickhouse.com/docs/sql-reference/functions/udf#sql-user-defined-functions)：

```sql
CREATE FUNCTION cleanStackFrame AS frame -> replaceRegexpOne(
  replaceRegexpAll(
    splitByString(
      -- second, strip the file name and line number, keep the function name
      ': ', splitByString(
        -- first, strip the frame address, keep the frame number, file name, line number, and function name
        ' @ ', frame, 2
      )[1], 2
    )[2],
    -- third, replace all ABI specific information with a placeholder
    '\\[abi:[^]]+\\]', '[$ABI]'),
  -- finally, delete all LLVM specific information
  '(\\s+[(])*[.]llvm[.].+', ''
);

CREATE FUNCTION cleanStackTrace AS trace -> arrayFilter(
  frame -> (
    -- second, keep only meaningful frames
    frame NOT IN ('', '?')), arrayMap(
      -- first, clean each frame of the stack trace
      fr -> cleanStackFrame(fr), trace
  )
);
```

这两个函数会在计算相似度时**在查询里实时**清洗栈迹。`cleanStackFrame` 逐帧去掉噪声，`cleanStackTrace` 则把它应用到整条栈迹。

也可以选择用这两个 UDF 在 `stack_traces` 表里预处理数据；但我们选择实时处理，以避免把预清洗后的栈迹存在库里。这给了我们更大的灵活性，可以随时修改清洗逻辑而无需重处理全部数据。在相似度计算阶段给栈帧算权重时，这种灵活性尤其方便。

> 💡 **译注**：为什么「查询时清洗」比「落库时清洗」更好？关键在于错误的可回溯性。清洗规则一旦落成物化列或预计算字段，它就固化成历史数据的一部分——你改完正则想重跑，得把 100 天、上亿条栈迹全部重算一遍，成本高到基本不会去做。而放在查询里，改 UDF 定义立刻对全部历史数据生效，代价只是一次函数替换。这里还有个隐含前提：`stack_traces` 只保留 100 天且按 `Version` 做 `ReplacingMergeTree`，数据量可控，实时清洗的开销可以接受。

### 第二步：归组相同栈迹，并从中挑出有意义的那些

栈迹清洗完就可以开始分析了。已处理过的栈迹在 `crash_issues` 表里，我们用它来找已存在的 issue。

```sql
WITH known_hashes AS
    (
        SELECT
            repo,
            -- Avoid default value of 'open' for state
            toString(state) AS state,
            updated_at,
            closed_at,
            arrayFlatten(groupArrayDistinct(stack_traces_hash)) AS known_hashes
        FROM default.crash_issues FINAL
        GROUP BY ALL
    )
SELECT
    repo,
    groupArrayDistinct((pull_request_number, commit_sha, check_name)) AS checks,
    cleanStackTrace(trace_full) AS trace_full,
    sipHash64(trace_full) AS trace_hash,
    length(groupArrayDistinct(pull_request_number) AS PRs) AS trace_count,
    has(PRs, 0) AS is_in_master
FROM default.stack_traces AS st
LEFT JOIN known_hashes AS kh ON (st.repo = kh.repo AND has(kh.known_hashes, trace_hash))
WHERE (st.event_time >= (now() - toIntervalDay(30)))
    AND (length(trace_full) > 5)
GROUP BY
    repo,
    trace_full
HAVING
    groupArrayDistinct(kh.state) = [''] -- new trace, no issues
    OR (groupArrayDistinct(kh.state) = ['closed'] AND max(st.check_start_time) > max(kh.closed_at)) -- new event after the issue is closed
ORDER BY max(st.event_time)
```

这条查询按清洗后的版本给栈迹分组，并计算栈迹哈希。哈希会拿去和 `crash_issues` 表比对，判断该栈迹是否已知。如果存在正在处理的 issue，或者栈迹的产生时间早于已有 issue 关闭的时间，就认为它是已知栈迹。

查询还会统计包含该栈迹的唯一 pull request 数量，并检查该栈迹是否出现在 master 分支（pull request 编号为 0）。如果一条栈迹出现在少于三个 pull request 中、且从未在 master/release 分支出现过，就认为它不重要。这类栈迹不会用来创建 issue，但如果它们与已知栈迹足够相似，可以被追加到已有 issue 里。

### 第三步：计算栈迹之间的相似度

现在我们有第二步产出的新栈迹列表。需要把它们逐一与关联到 GitHub issue 的已知栈迹做比较。

下面这条查询是 [TraceSim 论文](https://arxiv.org/pdf/2009.12590)相似度计算的实现。ClickHouse 从 [25.4](https://clickhouse.com/docs/whats-new/changelog#254) 版本起提供 `arraySimilarity` 函数，权重实时计算。`new_trace` 就是第二步产出的某条新栈迹。

```sql
WITH
    1.97 AS alpha,
    2.0 AS beta,
    3.7 AS gamma,
    0.68 AS threshold,
    stack_frame_weights AS (
        WITH
            (
                SELECT count()
                FROM default.stack_traces
                FINAL
            ) AS total
        SELECT
            arrayJoin(cleanStackTrace(trace_full)) AS frame,
            countDistinct(trace_full) AS count,
            log(total / count) AS IDF,
            sigmoid(beta * (IDF - gamma)) AS weight
        FROM default.stack_traces
        FINAL
        GROUP BY frame
    ),
    (SELECT groupArray(weight) AS w, groupArray(frame) AS f FROM stack_frame_weights) AS weights,
    (trace -> arrayMap((_frame, pos) -> (pow(pos, -alpha) * arrayFirst(w, f -> (f = _frame), weights.w, weights.f)), trace, arrayEnumerate(trace))) AS get_trace_weights,
    -- one of the new traces from step two
    ['DB::abortOnFailedAssertion(String const&, void* const*, unsigned long, unsigned long)','DB::handle_error_code(String const&, std::basic_string_view<char, std::char_traits<char>>, int, bool, std::vector<void*, std::allocator<void*>> const&)','DB::Exception::Exception(DB::Exception::MessageMasked&&, int, bool)','DB::Exception::Exception<String const&, String, String const&>(int, FormatStringHelperImpl<std::type_identity<String const&>::type, std::type_identity<String>::type, std::type_identity<String const&>::type>, String const&, String&&, String const&)','DB::paranoidCheckForCoveredPartsInZooKeeper(std::shared_ptr<zkutil::ZooKeeper> const&, String const&, StrongTypedef<unsigned int, DB::MergeTreeDataFormatVersionTag>, String const&, DB::StorageReplicatedMergeTree const&)','DB::StorageReplicatedMergeTree::executeDropRange(DB::ReplicatedMergeTreeLogEntry const&)','DB::StorageReplicatedMergeTree::executeLogEntry(DB::ReplicatedMergeTreeLogEntry&)','operator()','decltype(std::declval<DB::StorageReplicatedMergeTree::processQueueEntry(std::shared_ptr<DB::ReplicatedMergeTreeQueue::SelectedEntry>)::$_1&>()(std::declval<std::shared_ptr<DB::ReplicatedMergeTreeLogEntry>&>())) std::__invoke[$ABI]<DB::StorageReplicatedMergeTree::processQueueEntry(std::shared_ptr<DB::ReplicatedMergeTreeQueue::SelectedEntry>)::$_1&, std::shared_ptr<DB::ReplicatedMergeTreeLogEntry>&>(DB::StorageReplicatedMergeTree::processQueueEntry(std::shared_ptr<DB::ReplicatedMergeTreeQueue::SelectedEntry>)::$_1&, std::shared_ptr<DB::ReplicatedMergeTreeLogEntry>&)','bool std::__invoke_void_return_wrapper<bool, false>::__call[$ABI]<DB::StorageReplicatedMergeTree::processQueueEntry(std::shared_ptr<DB::ReplicatedMergeTreeQueue::SelectedEntry>)::$_1&, std::shared_ptr<DB::ReplicatedMergeTreeLogEntry>&>(DB::StorageReplicatedMergeTree::processQueueEntry(std::shared_ptr<DB::ReplicatedMergeTreeQueue::SelectedEntry>)::$_1&, std::shared_ptr<DB::ReplicatedMergeTreeLogEntry>&)','DB::ReplicatedMergeTreeQueue::processEntr... (line truncated to 2000 chars)
    get_trace_weights(new_trace) AS new_trace_weights
SELECT
    arraySimilarity(
        new_trace,
        arrayJoin(stack_traces_full) AS trace_full,
        new_trace_weights,
        get_trace_weights(trace_full)
    ) AS similarity,
    repo,
    number,
    created_at,
    closed_at,
    stack_traces_full,
    stack_traces_hash
FROM default.crash_issues FINAL
WHERE repo = 'ClickHouse/ClickHouse'
    AND state = 'open'
    AND threshold <= similarity
```

在我们的系统里，重要栈迹会按小时收集并处理，以便及时分析。如果一条新的重要栈迹找不到相似栈迹，就在 GitHub 仓库里新建一个 issue，并把该行加入 `crash_issues` 表。

每天我们会处理一次包括不重要栈迹在内的全部栈迹，看它们是否与已知的重要栈迹相似。如果某条栈迹的相似度高于阈值，就把它追加到已有 issue 里。

再加一点点 LLM，帮我们根据栈迹生成 issue 标题和可能的崩溃原因。

> 💡 **译注**：为什么要用 IDF 加权，而不是直接数命中了几帧？因为崩溃栈迹里有一批「每个崩溃都有」的公共帧——异常构造、错误处理入口、线程调度包装层。这些帧在任何两条栈迹里都重合，对区分度毫无贡献，却会把相似度哄抬到接近 1。IDF（`log(总栈迹数 / 包含该帧的栈迹数)`）正好压制这种普遍帧：越常见权重越低，越罕见的调用路径权重越高。`sigmoid(beta * (IDF - gamma))` 再把 IDF 压到 0–1 并让过低的值趋近于 0——`gamma = 3.7` 意味着只有出现在不到约 2.5% 栈迹里的帧才拿到可观权重。位置权重 `pow(pos, -alpha)` 则体现「越靠近栈顶（崩溃点）越重要」。

## 最后我们得到了什么

所有自动创建的 issue 都能在仓库里用 [crash-ci](https://github.com/ClickHouse/clickhouse/issues?q=state%3Aopen%20label%3Acrash-ci) 标签找到。一如既往，我们非常感谢你的帮助——如果你发现某个 issue 可以修，欢迎贡献代码！

---

## 总结

- **采集与分析必须分集群**：CI 写日志的链路不能被分析查询拖慢，所以用 refreshable materialized view + `remoteSecure` 单向拉取最近 100 天数据，分析集群可独立扩缩。
- **清洗逻辑放查询里**：`cleanStackFrame` / `cleanStackTrace` 两个 UDF 在查询时调用，改正则即时对历史数据生效，避免重处理全部存量。
- **哈希先做廉价去重**：`sipHash64` 只处理「完全相同」的栈迹，真正的相似匹配留给 `arraySimilarity`，两级过滤把昂贵的比对压到少数候选上。
- **重要性过滤靠 PR 与分支**：出现在少于 3 个 PR 且未进 master 的栈迹不建 issue，避免把偶发失败变成噪声 issue；但相似的话仍可追加到已有 issue。
- **阈值 0.68 与参数 alpha/beta/gamma 是经验值**：调低会误合并不同 bug，调高会漏掉同一 bug 的变体，需要按自家代码库的栈迹分布调。
- **闭环在 issue 生命周期上**：已关闭 issue 之后出现的新事件会被重新视为「新栈迹」，否则同一个 bug 回归时会被静默吞掉。
