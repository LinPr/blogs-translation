# Executable UDF 在 ClickHouse Cloud 正式 GA

> 原文标题：Executable UDFs are now generally available on ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/executable-udfs-generally-available-on-clickhouse-cloud
> 发布日期：2026-10-05
> 原文作者：Francisco Neves, San Tran, Jia Xu, Zach Naimon, Ilya Andreev, Hanzi Jiang and Kevin Zhang

---

## 核心要点

- Executable UDF 在 ClickHouse Cloud 于 **AWS、GCP、Azure** 三云正式 GA，无需申请开通；相对 4 个月前的 beta 新增 **Native 运行时**（可上传预编译的 Rust/Go/C++/JavaScript 静态二进制）、**网络访问**全面开放、**Azure** 支持。
- 新增**每进程内存上限**与 **`deterministic` 标志**：后者让查询缓存能缓存调用了 UDF 的查询，二次执行从缓存返回 **0 ms**、UDF 调用次数为 **0**。
- Cloud API 提供 **12 个 UDF 端点**，Terraform provider **3.24.0+** 提供 `clickhouse_udf` / `clickhouse_udf_attachment` 两个资源并支持按服务锁版本。
- ClickHouse **26.6+** 增加 **8 个 `ProfileEvents`** 与 **2 个异步指标**，UDF 的墙钟时间、池等待、CPU、内存、管道字节数都能在 `system.query_log` 里看到。
- 同一份 tokenizer 用 Rust / Python / Go 三个实现横评：Rust **5.16 s**、Python **7.21 s**、Go **15.03 s**——Rust 比 Python 快 **1.4 倍**、比 Go 快 **2.9 倍**，且三者计数结果完全一致。
- 关键实践：用 `executable_pool` 而非 `executable`、加大 chunk 而减少调用次数、`send_chunk_header` + 按 chunk flush、出错必须显式失败、首个 UDF 附加会触发滚动重启。

## 导读

Executable UDF 从 beta 到 GA 的这四个月，改的几乎全是用户在 beta 期间提的那几件事：想上传编译好的代码而不只是 Python、想在 Azure 上用、想不用开工单就拿到网络访问、想看清 UDF 到底把集群怎么了。这篇 GA 公告用「算清 LLM 账单」这个真实场景串起所有新能力——用 Rust 写的 `count_tokens` 在写入路径上数 token，用 Python 加网络访问写的 `judge_response` 定期抽样给回答打分。它最有价值的部分其实是后半段：三种语言的横评数据、以及 beta 期间踩出来的七条硬经验，包括那个「每 128 行 flush 一次导致几乎每个查询的最后一块都挂死」的 bug。

> **TL;DR**
> Executable UDF 已在 ClickHouse Cloud 的 AWS、GCP、Azure 上 GA，带 Native 运行时（支持编译好的 Rust/Go/C++/JavaScript）、网络访问、内存上限、`deterministic` 标志、Cloud API 与 Terraform 支持，以及 26.6+ 里的按查询 UDF 指标。下面我们用它在 ClickHouse 内部数 LLM token、算钱、给回答打分。

*注：配套代码在[这儿](https://github.com/ClickHouse/llm-token-udf)。*

四个月前我们把 executable UDF 放到 ClickHouse Cloud 的公开 beta：用 Python 写一个函数、打成 zip 上传、像任何内置函数一样从 SQL 调用。beta 期间收到的反馈相当一致。大家想上传编译好的代码而不是 Python，想在 Azure 上用 UDF，想不用开工单就拿到网络访问，还想看清自己的 UDF 到底对集群做了什么。

今天，我们很高兴宣布 **executable UDF 已在 ClickHouse Cloud 的 AWS、GCP、Azure 上正式 GA**。自 beta 公告以来，我们新增了：

- Native 运行时——上传一个预编译、静态链接的二进制，而不是 Python 脚本。目前支持 Rust、Go、C++ 和 JavaScript（用 Bun 编译）。
- 网络访问——beta 文章里那个 private beta 特性，现在每个组织都能用。UDF 可以对外部端点发起出站调用。
- Azure——UDF 现在在三个云上都能跑。
- 每进程内存上限，以及一个 `deterministic` 标志，让查询缓存可以缓存调用了你 UDF 的查询。
- Cloud API 里的 12 个 UDF 端点，以及 Terraform provider（3.24.0+）里的 `clickhouse_udf` / `clickhouse_udf_attachment` 资源，支持按服务锁版本。
- ClickHouse 26.6+ 里的 8 个 `ProfileEvents` 计数器和 2 个异步指标，让一个查询的 UDF 成本（墙钟时间、池等待、CPU、内存、管道字节数）能和别的一切一起出现在 `system.query_log` 里。

UDF 不单独计费。它们跑在你服务的 pod 里，消耗与你查询相同的 CPU 和内存。

beta 那篇用 PyTorch autoencoder 给约 60 亿笔股票交易打了分。这次我们做了更贴近你们大多数人告诉我们的 UDF 用法——记账。具体说，是用你已经记进 ClickHouse 的 prompt，算清一笔 LLM 账单花在哪儿了。UDF、SQL 和 Terraform 的完整源码在 [github.com/ClickHouse/llm-token-udf](https://github.com/ClickHouse/llm-token-udf)。

## 为什么是 token？

如果你在 LLM 之上跑任何东西，你总会在某处记录这些调用：prompt、completion、模型、延迟，大概还有个 trace ID。这个「某处」越来越多地就是 ClickHouse——通过 ClickStack、Langfuse，或者一个遵循 GenAI 语义约定的 OpenTelemetry collector。

你并不稳定拥有的，是 token 数。大部分响应的 `usage` 会由厂商返回，但流式响应上不一定（有的返回、有的不返回、有的要开标志才返回），经过某些代理时会丢，自托管模型则根本没有。在下面这份合成数据集里，约 **30%** 的 span 完全不带 usage——如果你把响应流式推给用户，大致就是这个比例。而且当 `usage` 存在时，它只是个总数。它没法告诉你：你的客服机器人输入开销里有 **41%** 是三月以来就没变过的 system prompt；也没法告诉你你的检索层上周二开始返回的 chunk 数量翻了一倍。

数 token 本身只是一个库调用（Python 里的 `tiktoken`、Rust 里的 `tiktoken-rs`），所以问题不在数。问题在于库住在代码里，而 prompt 住在表里。你可以把 prompt 导出、在 notebook 里数完、再把计数加载回去——慢、陈旧、还多一条要照看的管道。你也可以用 `arrayFold` 在 20 万词表上实现 byte-pair encoding（拜托别）。或者，你可以把库放到数据旁边。

## 我们做了什么

两个 UDF 加一些 SQL：

- `count_tokens(model, text) -> UInt32`——跑在 Native 运行时上的一个 Rust 二进制。确定性的、CPU 密集型，由物化视图在写入时对每个 span 调用四次。
- `judge_response(prompt, completion) -> Tuple(score, verdict, reason)`——一个带网络访问的 Python UDF，请 Claude 给抽样的 completion 打分，输出通过 tool-use 约束。由一个可刷新物化视图每 10 分钟调用一次。

其余都是普通 ClickHouse：一个模型价格字典（通过 `url()` 从公开价目表拉取——因为抓一个 JSON 文件不是 UDF 该干的活）、两个物化视图、以及那些查询。

```text
┌───────────────────────────┐
│  llm_spans                │     ← prompts, completions, model, usage (often NULL)
└──────────────┬────────────┘
               │ INSERT
               ▼
┌───────────────────────────┐
│  llm_span_tokens_mv       │     ← fires on every INSERT
│  (calls count_tokens ×4)  │
└──────────────┬────────────┘
               │
               ▼
┌───────────────────────────┐     ┌──────────────────────────┐
│  llm_span_tokens          │ ⟵─┤  model_prices (dict)     │ ← url() + refreshable MV, daily
│  system / context / user /│     └──────────────────────────┘
│  completion token counts  │
└───────────────────────────┘
               ▲
               │ every 10 min, 2% sample
┌──────────────┴────────────┐
│  llm_evals_mv             │     ← refreshable MV, APPEND
│  (calls judge_response)   │        over the network
└───────────────────────────┘
```

## tokenizer，作为一个 Native UDF

Native 运行时（不要和 ClickHouse 的 `Native` **格式**混淆，那是任意 UDF 都可选的 I/O 格式之一）接受一个 zip，里面有两个目录 `amd64/` 和 `arm64/`，每个目录包含一个静态链接的、名为 `main` 的 Linux 可执行文件，以及你希望在运行时与它并排放置的任何数据文件。两个架构都必须提供，因为 ClickHouse Cloud 同时跑在两者之上。这个二进制不带参数运行，也不会为你安装任何东西，所以它需要的一切都必须编译进去。

`count_tokens` 是围绕 `tiktoken-rs` 的大约 100 行 Rust。其中大部分是线协议，和 Python UDF 说的是同一个协议，只不过用二进制表达：

```rust
// Deploy as: executable_pool, runtime = Native, format = RowBinary,
// send_chunk_header = true, deterministic = true.
// Arguments: (model String, text String) -> UInt32
fn main() {
    let mut tok = Tokenizers::load();           // reads models.json from the binary's directory
    let mut stdin = BufReader::with_capacity(1 << 20, io::stdin().lock());
    let mut stdout = BufWriter::with_capacity(1 << 20, io::stdout().lock());
    let (mut header, mut model, mut text) = (String::new(), Vec::new(), Vec::new());

    loop {
        // 1. chunk header: row count as decimal text + '\n' (send_chunk_header)
        header.clear();
        match stdin.read_line(&mut header) {
            Ok(0) => return,                    // pipe closed; pool process exits cleanly
            Ok(_) => {}
            Err(e) => die(&format!("reading chunk header: {e}")),
        }
        let rows: usize = header.trim().parse().unwrap_or_else(|_| die("bad chunk header"));

        // 2. N RowBinary rows: each String is a LEB128 length + raw bytes
        for i in 0..rows {
            read_string(&mut stdin, &mut model)
                .and_then(|_| read_string(&mut stdin, &mut text))
                .unwrap_or_else(|e| die(&format!("row {i}: {e}")));
            let n = tok.count(&String::from_utf8_lossy(&model), &String::from_utf8_lossy(&text));
            stdout.write_all(&n.to_le_bytes()).unwrap_or_else(|_| process::exit(1));
        }
        // 3. N UInt32 answers, flushed once per chunk
        stdout.flush().unwrap_or_else(|_| process::exit(1));
    }
}
```

我们用了 `RowBinary` 而不是 beta demo 里的 `TabSeparated` 格式。TSV 对 14 个数值特征没问题，但 prompt 里满是 tab、换行和反斜杠，两边的管道都要做转义；而 `RowBinary` 是二进制安全的，ClickHouse 在出口不必格式化文本、在入口也不必解析文本。在我们的测试里，把一个 UDF 从 `TabSeparatedRaw` 换成 `RowBinary` 本身就值大约 **20%**。

chunk header 是这个协议的另一半。打开 `send_chunk_header` 后，ClickHouse 会在每个 chunk 之前写出行数，进程就能精确读这么多行、处理完、flush 一次。不打开的话，一个会缓冲输出的 UDF 就没办法知道一个 block 什么时候结束。beta 期间我们调试过一个 UDF，它每 128 行 flush 一次，于是每当 block 大小不是 128 的倍数（也就是几乎每个查询的最后一块）它就会挂住，直到读超时触发。如果你的 UDF 不按行 flush，就把这个打开。

模型到编码的映射（`gpt-4o` → `o200k_base`、`gpt-4` → `cl100k_base` 等等）放在二进制旁边的 `models.json` 里，这样出了新模型我们改一个文本文件、上传新版本，而不用重编译。有个细节让我们多花了一轮 review：数据文件是部署在二进制旁边的，但进程并不在那个目录里启动（bundle 在 `/scripts` 下，工作目录是 `/`），所以二进制是按自身路径解析 `models.json` 而不是按工作目录，并且当文件不存在时它会报错退出，而不是悄悄继续。我们不认识的模型会回落到 `o200k_base`。这对非 OpenAI 的 tokenizer 是个近似，但对成本归因够用，而且只要厂商自己的 `usage` 存在就以它为准（下面还会讲）。

在一台笔记本上构建两个架构，就是两条带 musl target 的 `cargo` 命令：

```bash
cargo build --release --target x86_64-unknown-linux-musl
cargo build --release --target aarch64-unknown-linux-musl
# -> count_tokens.zip: amd64/main, amd64/models.json, arm64/main, arm64/models.json
```

每个二进制大约 **7MB**，zip 总共 **6.6MB**。

### 部署它

部署面还是 beta 时那个上传页面，只是多了几个字段：

| **字段** | **值** |
| --- | --- |
| Name | `count_tokens` |
| Type | `executable_pool` |
| Runtime type | `Native` |
| Format | `RowBinary` |
| Send chunk header | `true` |
| Deterministic | `true` |
| Memory limit | `512 MiB` |
| Pool size | `4` |
| Arguments | `model String`, `text String` |
| Return type | `UInt32` |

其中两项是 beta 之后新增的。「Deterministic」告诉 ClickHouse 这个函数对相同输入返回相同输出，这正是查询缓存在存储结果之前需要知道的。beta 期间每个 Cloud UDF 都被当作非确定性，所以对调用了 UDF 的查询设置 `use_query_cache = 1` 会失败并报 `QUERY_CACHE_USED_WITH_NONDETERMINISTIC_FUNCTIONS`。设上这个标志后，下面这个看板查询第二次执行会从缓存返回、耗时 **0 ms**、UDF 调用次数为 **0**：

```sql
SELECT feature, sum(count_tokens(model, system_prompt)) AS system_tokens
FROM llm_spans
WHERE toDate(ts) = '2026-10-01'    -- a literal on purpose: today() is itself non-deterministic
GROUP BY feature
SETTINGS use_query_cache = 1;
```

```text
┌─query_duration_ms─┬─QueryCacheHits─┬─QueryCacheMisses─┬─udf_invocations─┐
│               209 │              0 │                1 │              14 │   ← first run
│                 0 │              1 │                0 │               0 │   ← second run
└───────────────────┴────────────────┴──────────────────┴─────────────────┘
```

「Memory limit」限制每个沙箱进程可用的内存，默认是 **4 GiB**。这个上限作用在虚拟地址空间而非常驻内存上，这点很重要，因为某些运行时预留的地址空间远多于它实际触碰的。我们的 Rust 二进制每进程是 **43 MiB** 虚拟 / **39 MiB** 常驻，Python 版本是 **103 / 93 MiB**，Go 版本则预留了约 **1.2 GiB** 地址空间却只用了 **29 MiB**。换句话说，按运行时而不是按负载来定这个上限，并且给 Go 留足余量。

> 💡 **译注**：把限制加在虚拟地址空间上，是因为大多数运行时（尤其是 Go 和 JVM 系）在启动时就 mmap 一大块保留区，但真正提交的页远小于它。如果按 RSS 来卡，超限会表现为「地址还没用完就被杀」，排查时非常反直觉；按虚拟地址空间卡，则退化成「根本起不来」，一眼就能定位到是限额配错了。

### 接进写入路径

我们从物化视图里调用 `count_tokens`，这样 tokenizer 对每个 span 恰好运行一次，就在写入时：

```sql
CREATE MATERIALIZED VIEW llm_span_tokens_mv TO llm_span_tokens AS
SELECT
    ts, trace_id, span_id, service, feature, customer_id, model,
    count_tokens(model, system_prompt)     AS system_tokens,
    count_tokens(model, retrieved_context) AS context_tokens,
    count_tokens(model, user_prompt)       AS user_tokens,
    count_tokens(model, completion)        AS completion_tokens,
    provider_input_tokens,
    provider_output_tokens,
    sipHash64(system_prompt)               AS system_prompt_hash
FROM llm_spans;
```

每一次 `INSERT INTO llm_spans` 都触发这个视图，为每个 span 数四个组成部分，把结果落到 `llm_span_tokens`。之后每个查询都是对整数的聚合。

感受一下吞吐：**10 万**条合成 span（**351 MiB** 的 prompt 文本、**6900 万** token）在一个 4 vCPU、池大小为 4 的机器上走完这个视图用了 **5.2 秒**，也就是约 **1300 万 token/秒**、或者约 **1.9 万 span/秒**。

### 给它定价

把 token 数乘上每 token 单价就变成美元。LiteLLM 用 JSON 文件维护一份公开价目表，而抓文件是 `url()` 该干的活而不是 UDF 的，所以我们把抓取包进一个可刷新物化视图，每天重新拉一次并喂给一个字典：

```sql
CREATE MATERIALIZED VIEW model_prices_mv
REFRESH EVERY 1 DAY
TO model_prices
AS
SELECT
    kv.1                                                   AS model,
    JSONExtractString(kv.2, 'litellm_provider')            AS provider,
    JSONExtractFloat(kv.2, 'input_cost_per_token')         AS input_cost_per_token,
    JSONExtractFloat(kv.2, 'output_cost_per_token')        AS output_cost_per_token,
    JSONExtractFloat(kv.2, 'cache_read_input_token_cost')  AS cache_read_input_token_cost,
    now()                                                  AS updated_at
FROM
(
    SELECT arrayJoin(JSONExtractKeysAndValuesRaw(json)) AS kv
    FROM url('https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json',
             JSONAsString, 'json String')
)
WHERE JSONHas(kv.2, 'input_cost_per_token');
```

这给了我们 **3,683** 个有定价的模型，每天刷新一次，用 `dictGet` 查。成本查询在 `usage` 存在时用它、不存在时用我们自己数的值：

```sql
SELECT
    toDate(ts) AS day,
    feature,
    round(sum(coalesce(provider_input_tokens, system_tokens + context_tokens + user_tokens)
            * dictGet('model_prices_dict', 'input_cost_per_token', model)
          + coalesce(provider_output_tokens, completion_tokens)
            * dictGet('model_prices_dict', 'output_cost_per_token', model)), 2)  AS est_cost_usd,
    countIf(provider_input_tokens IS NULL)                         AS spans_filled_by_udf,
    count()                                                        AS spans
FROM llm_span_tokens
GROUP BY day, feature
ORDER BY day DESC, est_cost_usd DESC;
```

```text
┌────────day─┬─feature───────┬─est_cost_usd─┬─spans_filled_by_udf─┬─spans─┐
│ 2026-09-30 │ sql_assistant │         3.25 │                 558 │  1781 │
│ 2026-09-30 │ support_bot   │         3.24 │                 539 │  1759 │
│ 2026-09-30 │ docs_search   │         3.06 │                 535 │  1796 │
│ 2026-09-30 │ summarizer    │         2.93 │                 527 │  1818 │
└────────────┴───────────────┴──────────────┴─────────────────────┴───────┘
```

在厂商确实报告了 usage 的地方，我们可以拿自己的结果去核对。`provider_input_tokens` 与我们的三个组成部分计数之间的差额，就是 chat template 的额外开销（角色标记和消息框定），对给定模型这应该是稳定的十来个 token。如果它漂移了，要么厂商改了模板，要么我们对那个模型的 `models.json` 是错的——两种情况都只是一条 `quantile` 查询就能查出来。

### 这些组成部分告诉你什么

system prompt 是每次调用都会发送的静态文本，而厂商现在会对缓存的 prefix token 按标价的 **50–90%** 折扣计费（取决于厂商，就是上表中的 `cache_read_input_token_cost` 列）。所以「我的输入开销里有多少是 system prompt」这个问题，等价于「prompt caching 能帮我省多少」：

```sql
SELECT
    feature,
    sum(system_tokens)                                              AS sys_tokens,
    sum(system_tokens + context_tokens + user_tokens)               AS input_tokens,
    round(sys_tokens / input_tokens * 100, 1)                       AS system_pct,
    round(sum(system_tokens
              * (dictGet('model_prices_dict', 'input_cost_per_token', model)
                 - dictGet('model_prices_dict', 'cache_read_input_token_cost', model))), 2)
                                                                    AS usd_saved_if_cached
FROM llm_span_tokens
WHERE ts >= now() - INTERVAL 7 DAY
GROUP BY feature
ORDER BY usd_saved_if_cached DESC;
```

```text
┌─feature───────┬─sys_tokens─┬─input_tokens─┬─system_pct─┬─usd_saved_if_cached─┐
│ support_bot   │    3483276 │      8461730 │       41.2 │                4.04 │
│ sql_assistant │    3237735 │      8382894 │       38.6 │                3.78 │
│ docs_search   │    2213208 │      7287850 │       30.4 │                2.61 │
│ summarizer    │    1552014 │      6999309 │       22.2 │                1.81 │
└───────────────┴────────────┴──────────────┴────────────┴─────────────────────┘
```

美元数字很小是因为数据集很小（两周内 10 万条 span）；乘上你自己的量级再看。重点是：这个查询根本无法从 `usage` 总数写出来。它需要组成部分，而组成部分来自 tokenizer。

## 抽样打分，走网络

成本是记账的一半；completion 到底好不好是另一半，而通常的做法是让第二个模型给抽样打分。这就是从数据库内部对一个 LLM API 发起网络调用，也正是启用网络的 UDF 的用武之地。

`judge_response` 是一个约 120 行的 Python UDF，它把 prompt 与 completion 发给 Claude，带一个 tool-use schema：`verdict` 字段是 `pass`、`partial`、`fail` 的枚举，`score` 是 1 到 5 的整数。模型被要求必须调用这个工具，所以响应总是可解析、verdict 总是三个值之一：

```python
# abridged - full file in the repo
JUDGE_TOOL = {
    "name": "report_verdict",
    "description": "Grade how well the completion answers the prompt.",
    "input_schema": {
        "type": "object",
        "properties": {
            "score":   {"type": "integer", "minimum": 1, "maximum": 5},
            "verdict": {"type": "string", "enum": ["pass", "partial", "fail"]},
            "reason":  {"type": "string", "maxLength": 200},
        },
        "required": ["score", "verdict", "reason"],
    },
}

def main() -> None:
    for line in sys.stdin:                       # JSONEachRow in ...
        if not line.strip():
            continue
        row = json.loads(line)
        score, verdict, reason = judge(row["prompt"], row["completion"])
        sys.stdout.write(json.dumps({"result": [score, verdict, reason]}) + "\n")   # ... JSONEachRow out
        sys.stdout.flush()
```

这一个用 `JSONEachRow` 而不是 `RowBinary`，因为当每一行都是一次 HTTPS 往返时，吞吐已经不是重点，而 JSON 让 tuple 返回类型容易输出。每个池进程在生命周期内保持一个 `requests.Session`，按 `(prompt, completion)` 缓存结果，所以重复打分是免费的，并在 429/529 上带退避重试。它还会软失败——一次糟糕的 API 调用返回 `(0, 'error', reason)` 而不是杀掉查询——因为它是无人值守运行的。

关于 API key：UDF 目前还没有 secret 管理器（见下文），所以 key 以 `config.json` 的形式随 zip 一起发布，而不是出现在 SQL 里。沙箱本身没有任何云身份（没有 instance role、没有 metadata endpoint、没有继承的环境变量），所以 UDF 仅有的凭据就是你给它的那些。

| **字段** | **值** |
| --- | --- |
| Name | `judge_response` |
| Type | `executable_pool` |
| Runtime type | `python3.11` |
| Format | `JSONEachRow` |
| Network access | enabled |
| Deterministic | `false` |
| Max command exec time (s) | `30` |
| Pool size | `4` |
| Arguments | `prompt String`, `completion String` |
| Return type | `Tuple(UInt8, String, String)` |

评估循环本身就是一个可刷新物化视图。每 10 分钟，它对最近 10 分钟的 span 做一个确定性的 2% 抽样、打分、并追加结果：

```sql
CREATE MATERIALIZED VIEW llm_evals_mv
REFRESH EVERY 10 MINUTE
APPEND TO llm_evals
AS
WITH judge_response(
        concat(system_prompt, '\n\n', retrieved_context, '\n\nUser: ', user_prompt),
        completion
     ) AS j
SELECT
    ts, trace_id, span_id, feature, model,
    j.1   AS score,
    j.2   AS verdict,
    j.3   AS reason,
    now() AS judged_at
FROM llm_spans
WHERE ts >= now() - INTERVAL 10 MINUTE
  AND cityHash64(trace_id) % 100 < 2;
```

这幅图景里没有调度器、也没有评估服务，只有一个带刷新间隔的视图。你会为成本写的那个 `GROUP BY feature, model` 到这里同样适用，直接给出按 feature 和模型划分的失败率；而因为 `llm_evals` 与 `llm_span_tokens` 共享 `span_id`，「哪些昂贵的 prompt 同时也在失败」就只是一个 join。

## 运行它要花多少

beta 期间最大的缺口是可观测性。UDF 跑在独立进程里，所以 `system.query_log` 只显示查询自己的 CPU 和内存，对子进程一无所知；当一个客户问到底是他们的 UDF 慢还是查询慢时，我们双方都无法从系统表里给出答案。

ClickHouse 26.6 为 executable UDF 增加了 8 个 `ProfileEvents`，它们现在会出现在每个 Cloud 服务的 `system.query_log`、`system.events` 和 `system.metric_log` 里：

| **ProfileEvent** | **它度量什么** |
| --- | --- |
| `ExecutableUserDefinedFunctionInvocations` | UDF 调用次数（每个 chunk 一次） |
| `ExecutableUserDefinedFunctionElapsedMicroseconds` | 花在 UDF 调用上的墙钟时间 |
| `ExecutableUserDefinedFunctionPoolWaitMicroseconds` | 等待空闲池进程的时间 |
| `ExecutableUserDefinedFunctionUserTimeMicroseconds` | 子进程消耗的用户态 CPU |
| `ExecutableUserDefinedFunctionSystemTimeMicroseconds` | 子进程消耗的内核态 CPU |
| `ExecutableUserDefinedFunctionPeakMemoryByteSeconds` | 每进程峰值内存对墙钟时间的积分 |
| `ExecutableUserDefinedFunctionInputBytes` | 写入子进程 stdin 的字节数 |
| `ExecutableUserDefinedFunctionOutputBytes` | 从子进程 stdout 读出的字节数 |

另外两个异步指标 `ExecutableUserDefinedFunctionProcesses` 与 `ExecutableUserDefinedFunctionMemoryResidentBytes`，报告服务器当前存活多少个 UDF 进程、以及它们占多少常驻内存（按进程求和，所以是个上界）。

有了这些之后，「UDF 该用哪种语言写」就变成一条 `query_log` 查询。我们把 `count_tokens` 写了三遍——Native 运行时上的 Rust、用 `tiktoken` 的 Python、用纯 Go tokenizer 的 Go——并让每个实现跑一遍物化视图的负载（10 万条 span、每条 4 次计数、351 MiB 文本）：

```sql
SELECT
    extract(query, 'AS (\\w+)_tokens')                                            AS impl,
    query_duration_ms,
    ProfileEvents['ExecutableUserDefinedFunctionInvocations']                     AS invocations,
    round(ProfileEvents['ExecutableUserDefinedFunctionElapsedMicroseconds'] / 1e6, 2) AS udf_wall_s,
    round((ProfileEvents['ExecutableUserDefinedFunctionUserTimeMicroseconds']
         + ProfileEvents['ExecutableUserDefinedFunctionSystemTimeMicroseconds']) / 1e6, 2) AS udf_cpu_s,
    formatReadableSize(ProfileEvents['ExecutableUserDefinedFunctionInputBytes'])  AS udf_in
FROM system.query_log
WHERE type = 'QueryFinish' AND ProfileEvents['ExecutableUserDefinedFunctionInvocations'] > 0
ORDER BY event_time_microseconds;
```

```text
┌─impl─┬─query_duration_ms─┬─invocations─┬─udf_wall_s─┬─udf_cpu_s─┬─udf_in─────┐
│ rs   │              5161 │         144 │       7.05 │      6.94 │ 355.09 MiB │
│ py   │              7207 │         144 │      10.05 │      9.94 │ 355.09 MiB │
│ go   │             15028 │         144 │      20.97 │     26.14 │ 355.09 MiB │
└──────┴───────────────────┴─────────────┴────────────┴───────────┴────────────┘
```

Rust 在这里比 Python 快 **1.4 倍**、比 Go 快 **2.9 倍**，这不是我们事先预期的顺序。Python 接近是因为 `tiktoken` 的内核本身就是 Rust；那 1.4 倍差距来自解释器循环和管道处理。Go 慢是因为纯 Go 的 tokenizer 库慢，而 Native 运行时对一个慢库无能为力。简单说：运行时移除了解释器和依赖安装，让你能把自己已有的库直接发出去，但库本身仍然得够快。（对于底下没有原生内核的 CPU 密集型 Python，情况不一样：一个设计合作方客户测得把字符串匹配 UDF 从 Python 移到 Go 大约有 **25 倍**提升。）

顺便说一句，三种实现的计数结果完全一致，并且在 1,200 个抽查值上与 `tiktoken` 本身相符。

## Terraform

上面这一切都是在控制台里配的。任何要进生产的东西你大概都希望用代码管理，而 Terraform provider（3.24.0+）现在有两个资源可以做到：`clickhouse_udf` 在 zip 的哈希变化时发布新版本并等待构建完成，`clickhouse_udf_attachment` 把一个版本绑定到一个服务。

```hcl
resource "clickhouse_udf" "count_tokens" {
  function_name = "count_tokens"
  runtime       = "native"
  type          = "executable_pool"
  format        = "RowBinary"
  return_type   = "UInt32"
  arguments     = [{ name = "model", type = "String" }, { name = "text", type = "String" }]

  pool_size                  = 4
  send_chunk_header          = true
  max_command_execution_time = 10

  source_archive_path = "${path.module}/../udf/count_tokens_rs/count_tokens.zip"
  source_archive_hash = filebase64sha256("${path.module}/../udf/count_tokens_rs/count_tokens.zip")
}

# Dev follows every successful build.
resource "clickhouse_udf_attachment" "dev" {
  function_name = clickhouse_udf.count_tokens.function_name
  service_id    = var.dev_service_id
  version       = clickhouse_udf.count_tokens.version
}

# Prod stays where you pinned it.
resource "clickhouse_udf_attachment" "prod" {
  function_name = clickhouse_udf.count_tokens.function_name
  service_id    = var.prod_service_id
  version       = var.count_tokens_prod_version
}
```

这与控制台里版本的工作方式一致。版本是不可变的，一个新 zip 就是一个新版本，而版本是按服务附加的，所以你可以在 dev 上跑 v7 而 prod 停在 v6，并且能只回滚单个服务而不动其他服务。一个服务在同一时刻持有一个函数的一个版本。对 `executable_pool` 类型的 UDF，长生命周期的池进程会继续服务旧版本直到池被刷新，所以控制台在每个已附加服务旁边有一个「Reload UDF」动作，替你执行 `SYSTEM RELOAD FUNCTION`。两个较新的设置——`deterministic` 和内存上限——还不在 provider schema 里，所以目前只能在控制台或通过 API 设置。

同样的生命周期在 [Cloud API](https://clickhouse.com/docs/products/cloud/api-reference/udf/udf-create) 里也具备：创建上传 URL、推送 zip、创建函数或新版本、附加到服务。

## 我们在 beta 期间学到了什么

四个月的 beta 支持线程可以归结成一张很短的清单。

**用 `executable_pool`。** 用朴素的 `executable` 时，ClickHouse 会为每一个数据 block 启动一个全新的沙箱进程；用 `executable_pool` 时，一池长生命周期进程会在 block 和查询之间被复用，这更快，能让你的模型或词表常驻内存，并且在负载下撑得住，而按 block 起进程做不到这一点。我们至今没见过哪个 Cloud 负载适合用 `executable`。

**更少、更大的 chunk。** 每一次调用在管道两侧都有固定的启动成本。同一个 5000 行的查询，作为一个 chunk 用了 **165 ms**，在 `max_block_size = 1`（也就是 5000 次调用）时用了 **1544 ms**。如果某个单查询的 `ExecutableUserDefinedFunctionInvocations` 到了几十万，就把 `preferred_block_size_bytes` 调大（我们常用 `100000000`），然后再看这个计数器。

**池大小是按副本算的，而 `max_threads` 是天花板。** 一个查询最多同时用 `max_threads` 个池进程，所以在一个 16 线程的查询上配 64 的池，等于只有 16。从 4 开始，等到 `ExecutableUserDefinedFunctionPoolWaitMicroseconds` 说不够了再加，同时记住每个进程都持有它启动时加载内容的自己那份副本。

**按 chunk flush，而不是每 N 行 flush。** 打开 `send_chunk_header` 并精确读那么多行。上面讲过了，但它导致的 beta 支持线程比其他任何事都多。

**要大声失败。** 一个找不到随包文件、解析不了配置、或者收到它不理解的行的 UDF，应当往 stderr 写一行并以非零码退出。ClickHouse 会把 stderr 呈现在查询错误里，于是问题在第一次查询时就能看到，而不是三个看板之后在一个错的数字里发现。我们最早的 `count_tokens` 把缺失的 `models.json` 当作「没有规则」，把每个模型都按 `o200k_base` 分词；计数看起来完全合理，没人会注意到，直到某张 `gpt-4` 的账单对不上。

**知道什么时候 UDF 是错的工具。** 每一行都要穿过进程边界、经过管道、并且在路上被序列化，这个成本没法优化掉。对于琐碎的逐行处理，它会占主导——一个空操作 UDF 跑几十亿行，会比任何语言里的等价内置函数慢好几倍。UDF 只有在 SQL 表达不了的逻辑上（tokenizer、模型、解析器、API 调用）才划算，在 SQL 能表达的逻辑上不划算。

**一个服务上的第一个 UDF 会重启它。** 附加第一个 UDF 会给服务的 pod 加一个 helper 容器，意味着一次滚动重启；从第二个 UDF 起就不会了，而移除最后一个又会再重启一次。把第一次附加当作一次维护窗口来对待。

> 💡 **译注**：「每行都要过进程边界」是这个特性的成本下限，也是它容易被误用的原因。UDF 的收益必须来自「SQL 表达不了」这件事本身——一旦你能用内置函数写出等价逻辑，进程间序列化的固定开销就变成了纯亏。反过来说，当单个函数内部要做的事足够重（比如一次 tokenizer 调用要遍历几百个 BPE 合并规则），固定开销就被摊薄到可以忽略，这才是它该被使用的位置。

## 我们接下来做什么

- **Secrets**——第一号诉求：为 UDF 提供环境变量或 secret 引用，这样 API key 不必随 zip 发布。我们有一个把 UDF 输入与 named collection 关联、并做好访问隔离的设计，排在列表的下一位。
- **不重建也能改运行时配置**——池大小、超时、内存上限目前跟着版本走。我们正在把它们解耦，让 `clickhouse_udf_attachment` 能按服务覆盖它们而不发布新版本。
- **Native UDF 的网络访问**——目前 Native 运行时只做计算，出站网络仅支持 Python。
- **更多运行时**——WebAssembly UDF 在开源 ClickHouse 里作为实验特性存在，还没进 Cloud；我们在看这个方向，也在看按语言定制的运行时，作为更长期的形态。

## 自己试试

Executable UDF 今天已在每个 ClickHouse Cloud 组织的 AWS、GCP、Azure 上正式可用，无需开通任何东西。在控制台的组织菜单里打开「User-defined functions」，或者从[文档](https://clickhouse.com/docs/products/cloud/features/sql-console-features/user-defined-functions)、[Cloud API 参考](https://clickhouse.com/docs/products/cloud/api-reference/udf/udf-create)、[Terraform 资源](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs/resources/udf)开始。

完整项目在 [github.com/ClickHouse/llm-token-udf](https://github.com/ClickHouse/llm-token-udf)：

```text
llm-token-udf/
├── udf/
│   ├── count_tokens_rs/   # the Native UDF (Rust): source, build script, zip layout
│   ├── count_tokens/      # the same UDF in Go
│   ├── count_tokens_py/   # the same UDF in Python
│   └── judge_response/    # the network UDF (Python, Anthropic tool-use)
├── sql/                   # schema, MVs, prices, evals, and every query in this post
├── terraform/             # clickhouse_udf + dev/prod attachments
└── local/                 # XML config for running the same UDFs against open-source ClickHouse
```

如果你把一个 Python UDF 移植到 Native 运行时并测出了差距，或者做出了我们没想到的东西，告诉我们！

## 总结

- **GA 的核心变化是「可控」而不是「更多功能」**：Native 运行时让性能敏感的逻辑脱离解释器，`deterministic` 让查询缓存能生效，内存上限与 8 个 `ProfileEvents` 让成本可测量——这三件事合起来才让 UDF 能进生产。
- **选运行时看的是库，不是语言。** Rust 快在 `tiktoken-rs`，Python 接近是因为 `tiktoken` 的内核本身就是 Rust，Go 慢是因为纯 Go 的 tokenizer 慢；Native 运行时只负责把解释器和依赖安装拿掉，救不了一个慢库。
- **`executable_pool` 几乎总是正确选择。** 按 block 起进程会把固定启动成本乘上 block 数量，而且模型与词表无法常驻内存。
- **协议细节会咬人。** `RowBinary` 相对 `TabSeparatedRaw` 本身就值约 20%；不开 `send_chunk_header` 又按固定行数 flush，会在几乎每个查询的最后一块上挂到超时。
- **内存上限按运行时定，不按负载定。** 它作用在虚拟地址空间上，Go 会预留 1.2 GiB 而实际只用 29 MiB，按常驻内存来配会直接起不来。
- **知道边界。** 每行都要过进程边界和序列化，空操作 UDF 会比内置函数慢数倍；UDF 的价值只在 SQL 表达不了的逻辑上。另外，服务上的第一个 UDF 会触发滚动重启，要当维护窗口安排。
