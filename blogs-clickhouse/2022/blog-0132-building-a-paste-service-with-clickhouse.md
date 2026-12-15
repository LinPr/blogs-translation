# 用 ClickHouse 构建一个 Paste 服务

> 原文标题：Building a Paste Service With ClickHouse
> 原文链接：https://clickhouse.com/blog/building-a-paste-service-with-clickhouse
> 发布日期：2022-07-12
> 原文作者：Alexey Milovidov

---

## 核心要点

- 作者用 **2 台 AWS 节点**（法兰克福 + 俄亥俄）搭起过去被明确列为反模式的架构：ClickHouse 直接暴露在公网上、跨大西洋复制、**2 节点**跑 ClickHouse Keeper、使用实验性的 Replicated 数据库引擎。
- 每个按键都写一行：前端不加「发布」按钮，`input` 事件触发即 INSERT，单表 `paste.data` 同时承担存储与查询，无需任何应用层后端。
- 表结构用上 **EPHEMERAL / MATERIALIZED 列 + 4 条 CONSTRAINT**：客户端传 hex 字符串，服务端就地转 `UInt128` 存储，并用 `sipHash128` 自校验、用 `entropy()` 与 `uniqUpTo(1)` 粗筛垃圾内容。
- 主键 `(fingerprint, hash)` 中 `fingerprint` 是 32 位**局部敏感哈希**（MinHash over 3-gram shingles），让相似版本在磁盘上相邻，压缩后「每次按键的全文副本」几乎不占空间。
- 单个 `paste` 用户靠 `SETTINGS`（`limit=1`、`max_result_rows=1`、`force_primary_key=1`、`add_http_cors_header=1`）+ 按 IP 的 `QUOTA` 把开放端点约束成只能「按哈希查一条」。
- 毫秒级延迟的关键不在存储引擎而在**客户端竞态处理**：`request_num` 单调递增，只有最新一次请求才允许改写地址栏 URL。

## 导读

这是一次刻意为之的「反模式实验」：作者把能想到的 ClickHouse 禁忌用法全塞进一个真实可用的服务 pastila.nl，用来观察它到底会怎么坏。文中给出的不是一个可照抄的生产架构，而是一份**边界探测记录**——哪些地方 ClickHouse 比预期更抗造，哪些地方（两节点 RAFT、`wait_for_async_insert = 0`）确实会出事。读完你能看清内容寻址存储、局部敏感哈希列排序、EPHEMERAL/MATERIALIZED 列这三样东西在同一个 schema 里怎么配合，也能明白为什么这套东西「能跑」却不该照抄。

---

我喜欢在非常规场景里测试 ClickHouse。每当有人（包括我自己）说 ClickHouse 不适合做某件事，我就会立刻拿那件事去试一遍，看看它的实际表现。有时候这会带来不同寻常、而且非常有意思的结果。

这个周末，我决定把大部分公认的反模式收集起来，在它们之上盖一个服务。在我们的工程团队里，经常需要分享服务器日志、代码片段、查询语句和其他文本。市面上有数不清的 "paste" 分享服务，比如 [pastebin.com](https://pastebin.com/)、[gist.github.com](https://gist.github.com/) 和 [markify.dev](https://markify.dev/)，但我想要点不一样的东西。

首先，我希望它看起来就像一个纯文本文件，没有任何装饰——完全不带样式。其次，我想少点几次——我不想按「发布」按钮，也不想为了拿到 "raw" 版本再额外点一次。而最重要的是，我希望所有数据都存在 ClickHouse 里。

## TLDR

[pastila.nl](https://pastila.nl/) —— 就是这个服务。

## 基本想法

我们来做一个只有一页、带一个巨大 "text-area" 的网站。把「发布」按钮去掉——text-area 的每一次变更都会自动保存数据。同时页面 URL 也要跟着变，并包含数据的哈希值。用户唯一剩下的动作就是复制 URL——之后凭这个 URL 就能把数据取回来。

这个服务的后端我们直接用 ClickHouse，并且**直连公网**。HTML 页面里的 JavaScript 代码会直接对这个 ClickHouse 实例执行 INSERT 和 SELECT 查询。

数据应当按哈希做内容寻址。我们会算两个哈希：128 位的 [SipHash](https://clickhouse.com/docs/en/sql-reference/functions/hash-functions/#hash_functions-siphash128) 和一个 32 位的[局部敏感哈希](https://en.wikipedia.org/wiki/Locality-sensitive_hashing)（fingerprint）。SipHash 对不同数据给出不同结果，而 fingerprint 是一个在数据小幅变化时不会变的数字。

每当数据被编辑，我们还会记录前一次的哈希，这样就能（在某种程度上）沿编辑历史来回跳转。

{{< figure src="/images/posts/clickhouse/blog-0132-building-a-paste-service-with-clickhouse/01-flow.svg" caption="一次按键的完整写入链路：前端算完两个哈希就把 hex 字符串直接 INSERT 进 ClickHouse，EPHEMERAL 列在服务端把 hex 还原成 UInt128，最终按 (fingerprint, hash) 排序落盘——整条链路上没有应用层后端。" >}}

## 服务器搭建

数据存在 ClickHouse 的单独一张表里。我在 AWS 上建了两台 ClickHouse 服务器做复制——一台在欧洲（法兰克福），一台在美国（俄亥俄）。之所以采用地理分布的部署，是为了降低 SELECT 查询的延迟。接着我在 AWS Route53 里配了 geo DNS，把流量导向最近的那台服务器。证书用 [Let's Encrypt](https://letsencrypt.org/) 签发，并让 ClickHouse 监听 443 端口。

我还启用了内嵌的 [ClickHouse Keeper](https://clickhouse.com/docs/en/operations/clickhouse-keeper/) 来做复制，这样就不需要额外部署一个 ZooKeeper 组件。不用装别的东西、只装 ClickHouse 的感觉很好——它打包成单个二进制，用 `curl https://clickhouse.com/ | sh` 就能装到任何地方。

[ClickHouse Keeper](https://clickhouse.com/docs/en/operations/clickhouse-keeper/) 比 ZooKeeper 更快也更可靠，但问题在于我只有两台服务器。要让分布式共识正常工作，最少需要三台。事实上你确实可以在两台服务器上装它，但比起单机几乎没有任何好处——只要这两台里有一台下线，写入就不可用。不过要是其中一台彻底挂掉，数据依然是安全的，因为有复制。所以，我连这个反模式也一并接受了：让 ClickHouse Keeper 横跨大西洋两岸的两个节点运行，就为了观察体验能有多糟糕。

## 表结构

我创建了一个 Replicated 数据库：

```
CREATE DATABASE paste ENGINE = Replicated('/clickhouse/databases/paste/', '{shard}', '{replica}');
```

这是一个仍在开发中的[实验性数据库引擎](https://clickhouse.com/docs/en/engines/database-engines/replicated/)。它能跨集群复制表上的所有变更（DDL 查询）。

然后我建了表：

```
CREATE TABLE paste.data
(
    fingerprint UInt32 DEFAULT reinterpretAsUInt32(unhex(fingerprint_hex)),
    hash UInt128 DEFAULT reinterpretAsUInt128(unhex(hash_hex)),
    prev_fingerprint UInt32 DEFAULT reinterpretAsUInt32(unhex(prev_fingerprint_hex)),
    prev_hash UInt128 DEFAULT reinterpretAsUInt128(unhex(prev_hash_hex)),
    content String,

    size UInt32 MATERIALIZED length(content),
    time DateTime64 MATERIALIZED now64(),
    query_id String MATERIALIZED queryID(),

    fingerprint_hex String EPHEMERAL '',
    hash_hex String EPHEMERAL '',
    prev_fingerprint_hex String EPHEMERAL '',
    prev_hash_hex String EPHEMERAL '',

    CONSTRAINT length CHECK length(content) < 10 * 1024 * 1024,
    CONSTRAINT hash_is_correct CHECK sipHash128(content) = reinterpretAsFixedString(hash),
    CONSTRAINT not_uniform_random CHECK length(content) < 10000 OR arrayReduce('entropy', extractAll(content, '.')) < 7,
    CONSTRAINT not_constant CHECK length(content) < 10000 OR arrayReduce('uniqUpTo(1)', extractAll(content, '.')) > 1,

    PRIMARY KEY (fingerprint, hash)
)
ENGINE = ReplicatedMergeTree;
```

这里面有不少机关……我们逐段细看。

```
hash UInt128 DEFAULT reinterpretAsUInt128(unhex(hash_hex)),
fingerprint_hex String EPHEMERAL '',
```

我们以 `UInt128` 数字的形式存 128 位哈希——这很自然。但 JavaScript 代码会以 hex 形式把哈希传给我们，形如 `'001122334455667788aabbccddeeff'`（16 字节、32 个半字节）。我们希望允许 INSERT 查询里用哈希的 hex 表示，但在插入过程中把它转成 `UInt128`。这就是我们用上 ClickHouse 最新特性之一 —— [EPHEMERAL](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#ephemeral) 列的原因。这类列可以在 INSERT 时被引用和使用，但它们不存进表里，只在 INSERT 期间用来计算其他列的值。还有别的办法做这种转换，比如 [INSERT SELECT … FROM input(…)](https://clickhouse.com/docs/en/sql-reference/table-functions/input/) 和 [INSERT SELECT … FROM format(…)](https://github.com/ClickHouse/ClickHouse/pull/34125)。

```
prev_fingerprint UInt32 DEFAULT reinterpretAsUInt32(unhex(prev_fingerprint_hex)),
prev_hash UInt128 DEFAULT reinterpretAsUInt128(unhex(prev_hash_hex)),
```

前一次的哈希用来在内容被编辑时指向前一个版本。

```
content String,
```

数据存在 `String` 字段里。注意 `String` 类型可以存任意长度的任意字节，就像 BLOB 一样。

```
size UInt32 MATERIALIZED length(content),
time DateTime64 MATERIALIZED now64(),
query_id String MATERIALIZED queryID(),
```

这里我们用了 [MATERIALIZED](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#materialized) 列。这类列总是在 INSERT 时由给定的表达式算出，用户无法往里面插不同的数据。`query_id` 字段可以用来关联 [system.query_log](https://clickhouse.com/docs/en/operations/system-tables/query_log/) 表。

```
CONSTRAINT length CHECK length(content) < 10 * 1024 * 1024,
```

这里我们在 INSERT 时限制数据大小。10 MB 相当慷慨了，需要粘贴一个 Java 应用的堆栈跟踪时应该够用。

```
CONSTRAINT hash_is_correct CHECK sipHash128(content) = reinterpretAsFixedString(hash),
```

出于保险，我们校验客户端算出的哈希确实是这份数据的哈希。否则别人可以直接连上 ClickHouse 发任意垃圾数据。事实上他们仍然可以这么做，但这条约束会限制我们收到的垃圾的种类。

```
CONSTRAINT not_uniform_random CHECK length(content) < 10000 OR arrayReduce('entropy', extractAll(content, '.')) < 7,
```

这里我试着即兴做了一个很原始的反欺诈保护。如果内容超过 10K，我们就把内容按字节拆成数组：`extractAll(content, '.')`，再用 `entropy` 聚合函数聚合这个数组：`arrayReduce('entropy', extractAll(content, '.'))`——它会给出每字节的信息量。如果这个值接近 8 比特，就可以认为它看起来像随机垃圾，从而拒绝它。

在我把这套简陋的反欺诈机制告诉你之后，它就不再有任何效果了，你可以去对我们的服务发起 DoS 攻击（我会很有兴趣围观）。

```
CONSTRAINT not_constant CHECK length(content) < 10000 OR arrayReduce('uniqUpTo(1)', extractAll(content, '.')) > 1,
```

这条会检查内容不是完全由同一个字节重复而成——我们用的是 `uniqUpTo` 聚合函数。

```
PRIMARY KEY (fingerprint, hash)
```

回忆一下：`hash` 是 128 位加密哈希，`fingerprint` 是短的[局部敏感哈希](https://en.wikipedia.org/wiki/Locality-sensitive_hashing)。为什么需要 `fingerprint`，为什么不直接用 `hash`？这是一项优化。表里的数据会先按 `fingerprint`、再按 `hash` 排序。这会把相似的数据排在一起，从而压缩得更好。别忘了我们要往表里存**每一次按键产生的每一次编辑**。但得益于局部敏感哈希和压缩，这些多余的数据几乎不占存储空间。

另外值得一提的是 ClickHouse 近期一项不错的改进——你可以像其他关系型 DBMS 那样，把 PRIMARY KEY 写在列清单附近。

```
ENGINE = ReplicatedMergeTree;
```

如果你用的是 Replicated 数据库，就完全不必给 ReplicatedMergeTree 写任何参数。这让人非常轻松。

当时有两个选项：ReplicatedMergeTree 和 ReplicatedReplacingMergeTree，后者可以对同一内容被多次存入的情况去重。我决定保留重复，因为我想保留 `time` 字段最早的那条记录。

## 前端实现

前端是一个无依赖的静态 HTML 页面，JavaScript 代码不到 100 行，我们逐段过一遍。

SipHash 的实现：[https://pastila.nl/?01b7bd64/ab243265ec739fb9373b81ea5fb5c973](https://pastila.nl/?01b7bd64/ab243265ec739fb9373b81ea5fb5c973)

它和参考实现一样，只是改写成了 JavaScript 版本。我们用上了 BigInt 和 TypedArray 这类现代特性。我不是 JS 开发者，所以花了大半天泡在 MDN 和 StackOverflow 上调试这份实现。

局部敏感哈希的实现更有意思：

```
function getFingerprint(text) {
    return text.match(/\p{L}{4,100}/gu).
        map((elem, idx, arr) => idx + 2 < arr.length ? [elem, arr[idx + 1], arr[idx + 2]] : []).
        filter(elem => elem.length === 3).map(elem => elem.join()).
        filter((elem, idx, arr) => arr.indexOf(elem) === idx).
        map(elem => sipHash128(encoder.encode(elem)).substr(0, 8)).
        reduce((min, curr) => curr < min ? curr : min, 'ffffffff');
}
```

首先我们从文本里抽出类似「单词」的东西：`text.match(/\p{L}{4,100}/gu)`（属于 "letter" 字符类的 Unicode 码点序列）。注意码点的分类取决于 Unicode 标准版本，因而也取决于浏览器和操作系统版本。如果内容里出现了不常见的新字符，在老浏览器上算出的 fingerprint 可能不同。但老浏览器本来也显示不了这些字符，所以这不是问题。

第二步我们把单词数组转换成 [shingles](https://en.wikipedia.org/wiki/N-gram)（三个连续单词组成的序列）数组。Shingling 是经典 NLP 里众所周知的方法。

然后我们对每个 shingle 算一个 SipHash，取[最小值](https://en.wikipedia.org/wiki/MinHash)，截断到 32 位（我们不需要那么多位）。

用伪代码简单说就是：`min(hashes(shingles(text)))`。这不是最好的局部敏感哈希，我只是即兴凑了个还算体面的。

```javascript
document.getElementById('data').addEventListener('input', (event) => {

    prev_fingerprint = curr_fingerprint;
    prev_hash = curr_hash

    const text = document.getElementById('data').value;

    curr_hash = sipHash128(encoder.encode(text));
    curr_fingerprint = getFingerprint(text);

    save(text);
});
```

这段代码订阅 textarea 的变更，并把它们存进 ClickHouse。

```
async function save(text) {
    const my_request_num = ++request_num;

    show(wait);

    const response = await fetch(
        clickhouse_url,
        {
            method: "POST",
            body: "INSERT INTO data (fingerprint_hex, hash_hex, prev_fingerprint_hex, prev_hash_hex, content) FORMAT JSONEachRow " + JSON.stringify(
            {
                fingerprint_hex: curr_fingerprint,
                hash_hex: curr_hash,
                prev_fingerprint_hex: prev_fingerprint,
                prev_hash_hex: prev_hash,
                content: text
            })
        });

    if (!response.ok) {
        show(error);
        throw new Error(`Saving failed\nHTTP status ${response.status}`);
    }

    if (my_request_num == request_num) {
        history.pushState(null, null, window.location.pathname.replace(/(\?.+)?$/, `?${curr_fingerprint}/${curr_hash}`));
        show(check);
    }
}
```

数据通过一条简单的 INSERT 语句以 JSON 形式 POST 给 ClickHouse。

如果保存成功，我们用 [History API](https://developer.mozilla.org/en-US/docs/Web/API/History_API) 修改浏览器地址栏里的 URL。

唯一的技巧是检查 `request_num` 以避免竞态——如果请求乱序完成，地址栏里的 URL 不该指向更旧的结果。我在大约一半的网站上见过这类竞态，所以我总记着这一点。

> 💡 **译注**：这篇最值得抄的其实不是 schema，而是那个 `request_num` 自增校验。异步请求乱序返回时，先发出的写请求可能后完成；如果不比对序号就无条件改写地址栏，URL 会退回到旧内容的哈希，用户一刷新就发现「刚写的东西没了」。这类 bug 在自动保存类产品里极其常见，而修复成本只有三行代码。

```
function restore() {
    const components = window.location.search.match(/^\?([0-9a-f]{8})\/([0-9a-f]{32})(\.md|\.markdown|\.html?)?/);
    if (components) load(components[1], components[2], components[3]);
}
```

页面打开时，我们读取 URL 里的哈希并加载内容。

```
async function load(fingerprint, hash, type) {
    show(wait);

    const response = await fetch(
        clickhouse_url,
        { method: "POST", body: `SELECT content, lower(hex(reinterpretAsFixedString(prev_hash))) AS prev_hash, lower(hex(reinterpretAsFixedString(prev_fingerprint))) AS prev_fingerprint FROM data WHERE fingerprint = reinterpretAsUInt32(unhex('${fingerprint}')) AND hash = reinterpretAsUInt128(unhex('${hash}')) ORDER BY time LIMIT 1 FORMAT JSON` });

    function onError() {
        show(error);
        throw new Error(`Load failed\nHTTP status ${response.status}\nMessage: ${response.body}`);
    }

    if (!response.ok) onError();
    const json = await response.json();
```

要查询 ClickHouse，我们用 [Fetch API](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API)。查询以 POST 方法发到 ClickHouse 端点。

```
SELECT
    content,
    lower(hex(reinterpretAsFixedString(prev_hash))) AS prev_hash,
    lower(hex(reinterpretAsFixedString(prev_fingerprint))) AS prev_fingerprint
FROM data
WHERE fingerprint = reinterpretAsUInt32(unhex('${fingerprint}'))
  AND hash = reinterpretAsUInt128(unhex('${hash}'))
ORDER BY time LIMIT 1
FORMAT JSON
```

我们把哈希从数字形式转成十六进制给 JavaScript，再转回去。

哈希是直接替换进查询的，看起来像 [SQL 注入](https://owasp.org/www-community/attacks/SQL_Injection)。事实上这段代码在浏览器客户端运行，而且我们本来就允许往端点发送任意 SQL 查询，所以 SQL 注入的问题不在讨论范围内。不过服务器仍然不会放行危险查询。

比较麻烦的地方是按 `time` 选出第一条记录——当编辑历史存在回环时（比如输入一个字符再按退格），这对沿历史导航更有利。

```
if (type === '.html' || type == '.htm') {
        document.open();
        document.write(content);
        document.close();
    } else if (type === '.md' || type === '.markdown') {
        await loadMarkdownRenderer();
        document.body.className = 'markdown';
        document.body.innerHTML = marked.parse(content);
    } else {
        document.getElementById('data').value = content;
```

有个巧妙的小花招：如果在 URL 后面加上 `.md`，我们会加载 Markdown 渲染器并把内容格式化显示出来。

而如果加上 `.html`，我们会直接把 HTML 渲染出来。这非常不安全，因为任意 HTML 可以包含[重定向到恶意资源](https://www.youtube.com/watch?v=dQw4w9WgXcQ)、设置 cookie、显示猫视频以及干各种怪事。不要打开这类 URL。

```
/// Huge JS libraries should be loaded only if needed.
function loadJS(src, integrity) {
    return new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = src;
        if (integrity) {
            script.crossOrigin = 'anonymous';
            script.integrity = integrity;
        } else {
            console.warn('no integrity for', src)
        }
        script.addEventListener('load', function() { marked.setOptions({ gfm: true, breaks: true }); resolve(true); });
        document.head.appendChild(script);
    });
}

let load_markdown_promise;
function loadMarkdownRenderer() {
    if (load_markdown_promise) { return load_markdown_promise; }

    return loadJS('https://cdnjs.cloudflare.com/ajax/libs/marked/4.0.2/marked.min.js',
        'sha512-hzyXu3u+VDu/7vpPjRKFp9w33Idx7pWWNazPm+aCMRu26yZXFCby1gn1JxevVv3LDwnSbyKrvLo3JNdi4Qx1ww==');
}
```

第三方依赖是惰性加载的，因为我不希望用户为用不到的东西多付一次请求。

## 用户与配额

为这个服务创建一个专用用户：

```
CREATE USER paste IDENTIFIED WITH no_password
DEFAULT DATABASE paste
SETTINGS
    add_http_cors_header = 1,
    async_insert = 1,
    wait_for_async_insert = 0,
    limit = 1,
    offset = 0,
    max_result_rows = 1,
    force_primary_key = 1,
    max_query_size = '10M';
```

它没有密码，因为设密码没有意义（它必须能从客户端访问）。

这里有很多用来约束这个用户的 settings：

`add_http_cors_header` —— 用于开启[跨源资源共享](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS)（从某个页面往另一个域发请求时，服务器需要告诉浏览器这确实是被允许的）。

`async_insert` 和 `wait_for_async_insert` —— 这是最有问题的一部分。开启[异步 INSERT](https://clickhouse.com/docs/en/operations/settings/settings/#async-insert) 后，服务器可以在自己的缓冲区里累计来自多个客户端的数据再插入，默认最多等 200ms 攒够一批写入表。如果 `wait_for_async_insert` 设为 1，这是安全的，因为客户端会等到写入确认。但如果你把 `wait_for_async_insert` 设为 0，ClickHouse 会立刻把自己变成 MongoDB。

我在大西洋两岸做了复制，服务器之间的 RTT [大约 100ms](https://www.cloudping.co/grid)，但 ClickHouse 里每次 INSERT 的元数据都要经过 RAFT 分布式共识提交，那要走多个来回。我实测到的真实数字高达 800ms。

即使开启了 `wait_for_async_insert`，异步 INSERT 仍有一个缺点：约束是在数据被攒成批之后才检查的。这意味着不同客户端的并发 INSERT 可能让别的客户端触发约束冲突。异步 INSERT 还让表里无法保留正确的 `query_id` 字段。

`limit` 和 `offset`。通常你在 SELECT 语句里用 LIMIT 和 OFFSET 子句限制结果集。ClickHouse 还支持「带外」的 limit 与 offset 设置，用来给所有 SQL 查询兜住上限。

`force_primary_key` —— 确保查询总是走主索引。

```
CREATE QUOTA paste
KEYED BY ip_address
FOR RANDOMIZED INTERVAL 1 MINUTE MAX query_selects = 100, query_inserts = 1000, written_bytes = '10M',
FOR RANDOMIZED INTERVAL 1 HOUR MAX query_selects = 1000, query_inserts = 10000, written_bytes = '50M',
FOR RANDOMIZED INTERVAL 1 DAY MAX query_selects = 5000, query_inserts = 50000, written_bytes = '200M'
TO paste;
```

ClickHouse 对用户有限流能力。这里我们定义一个配额，按时间区间限制操作次数和加载的数据量。

```
GRANT SELECT, INSERT ON paste.data TO paste;
```

最后我们允许用户执行 INSERT 和 SELECT，但不允许 DROP TABLE、ALTER 之类。

## 原文小结

这个服务能跑，而且我成功地用上了下面这些反模式：

1. ClickHouse 直接面向公网。
2. 跨大西洋复制。
3. RAFT 集群里只有两个节点而不是三个。
4. 使用实验性的 Replicated 数据库引擎。
5. 写 JavaScript 代码。

你应该照着做吗？

大概不要。

但从中学习很有意思。

"[Paste Copy Paste Copy](https://www.flickr.com/photos/14136614@N03/5904308311)" 由 [wiredforlego](https://www.flickr.com/photos/14136614@N03) 拍摄，采用 [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/?ref=openverse) 许可。

---

## 总结

- **这是一份反模式清单，不是参考架构。** 文章的价值在于给出「二维复制 + 直连公网 + 实验性引擎」这套组合在真实流量下的表现数据，而不是提供一个可复制的部署方案；作者本人在结尾明确说「大概不要」照着做。
- **`EPHEMERAL` 列是「收 hex、存数值」的最省事解法。** 客户端只愿意传十六进制字符串，表里却想按 `UInt128` 存和比较；把转换写成 `DEFAULT reinterpretAsUInt128(unhex(hash_hex))` 配合 `EPHEMERAL` 列，就不需要 `input()` 表函数或客户端预处理。
- **局部敏感哈希的作用是压缩，不是去重。** `fingerprint` 让「每按一次键的全文副本」在 MergeTree 中按相似性相邻落盘，靠压缩把冗余吃掉；如果换成 `ReplacingMergeTree` 去重，就会丢掉最早的 `time`，也就失去了编辑历史的起点。
- **开着 `wait_for_async_insert = 0` 就是在赌数据不丢。** 异步插入把攒批放在服务端，客户端拿到 200 不代表写入成功；作者只在「粘贴」这种丢一条也无所谓的场景下才敢这么设，任何计费或审计场景都不该这样用。
- **两节点跑 Keeper 是「宁可不可写也不丢数据」。** 因为数据本身有复制，一台永久掉线数据仍安全；但只要任意一台下线，写入立刻不可用。三节点才是共识的正确起点。
- **约束能挡住垃圾，但挡不住恶意。** `hash_is_correct`、`entropy()`、`uniqUpTo(1)` 只能筛掉「随机的」和「全同字节的」内容——作者自己也说，机制一公开就基本失效了。
