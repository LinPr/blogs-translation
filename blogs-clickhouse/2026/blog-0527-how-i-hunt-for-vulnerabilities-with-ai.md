# 我如何用 AI 挖漏洞

> 原文标题：How I hunt for vulnerabilities with AI
> 原文链接：https://clickhouse.com/blog/how-i-hunt-for-vulnerabilities-with-ai
> 发布日期：2026-06-26
> 原文作者：Tsvetan Stoychev

---

## 核心要点

- 作者是一名经验丰富的软件工程师，但不是资深赏金猎人；他用 GitHub Copilot 配合 Claude Opus 与 Gemini 模型审阅 ClickHouse 这个大型 C++ 代码库，找到了几个真实漏洞并提交给 [ClickHouse 漏洞赏金计划](https://bugcrowd.com/engagements/clickhouse)。
- 工作方式是**单线程、人工引导单个 agent**：让 agent 读代码提假设，人负责筛掉幻觉、掐掉作弊路径、最终手工验证；他试验过更自动化的多模型串联，产出不及单 agent 引导。
- 关键技巧是**给 agent 降噪**：删掉 `.github`、`.claude`、`.cursor`、`AGENTS.md` 以及 `tests`、`docs`、`programs` 等目录，避免继承无关指令、也避免在测试代码里刷出假阳性。
- 遇到的典型幻觉是 agent 用 `/proc/[pid]/mem` 直接从堆里读字节就宣布成功——这绕过了真正的安全边界，作者会立即中断并换一个干净的 session。
- 从发现到提交，**手工验证加写报告要 3–4 小时**；他认为这一步不该被优化掉，因为报告质量决定了 triager 与工程师的第一印象。
- 前两周的第一次发现最终被判出范围，几周后才拿到第一个有效的 out-of-bounds read——坚持了六个月才建立起对 ClickHouse 代码库的心智地图。

## 导读

这是一篇客座文章，作者是前 Akamai 首席软件工程师 Tsvetan Stoychev，讲的是他如何借助 AI 在 ClickHouse 这样一个成熟的 C++ 代码库里做漏洞研究。文章回答的问题不是「AI 能不能找到漏洞」，而是「一个不是安全专家的人，该怎么和 agent 分工才不浪费时间」。结论是：AI 负责穷举与验证的体力活，人负责怀疑、验证和写报告——所有「agent 说找到了」的结论都必须手工复现。读完能拿到的是一套可直接照抄的 prompt 模板、两个用于提取 PoC 与漏洞报告的结构化模板，以及一份「怎么让 agent 别乱跑」的降噪清单。

---

> 本文是客座文章，作者 Tsvetan Stoychev，前 Akamai Technologies 首席软件工程师。

## TL;DR

我是一名有经验的软件工程师，但不是资深漏洞赏金猎人。我用 GitHub Copilot 配合 Claude Opus 和 Gemini 模型，在 ClickHouse 的代码库（一个大型 C++ 代码库）里搜索漏洞、生成假设，并在本地环境中加速验证。效果相当好：我找到了几个真实漏洞，并报告给了 [ClickHouse 漏洞赏金计划](https://bugcrowd.com/engagements/clickhouse)。这篇文章不聚焦 ClickHouse 代码库里的具体漏洞，而是讲我如何把 AI 用在漏洞研究上，以及到目前为止的收获。

2025 年底，我的经理 [Nic Jansma](https://www.linkedin.com/in/nicjansma/) 向团队问了一个简单的问题：「你们在日常工作中怎么用 AI？」我给的是常规答案——自动补全、快速原型、查文档——但他鼓励我再多探索一些。

差不多同一时间，我也受一位同事 [Rajesh Sharma](https://www.linkedin.com/in/dude0/) 的启发。过去两年他出于兴趣做漏洞赏金、参加 CTF 比赛，也在日常工作中帮忙发现并修复安全问题。和他的交流帮我建立了对软件安全领域常见术语的直觉，比如路径穿越（path traversal）、「空字节」（null byte）、SSRF、XSS、RCE 等等。

2025 年中期，我们其实一起翻过 ClickHouse，看有没有什么值得挖的东西。他审计代码后的判断是：这是专业级的 C++——没有明显的低垂果实，真正的问题很可能是隐蔽且难以利用的。说得直白些：想在 ClickHouse 代码库里挖到东西，得下苦功。

我的假设是：如果真有什么值得注意的东西，那大概藏在非常古老但很少被触碰的代码里——或者藏在最新的功能里。ClickHouse 发布很快，不断加新能力，每个月都在变大。快速增长是好事，但也意味着新的代码路径和集成还没有经过多年实战检验。

我是 ClickHouse 的用户（用在个人项目上），也不是有经验的安全研究员。事实上，我坚信正是我作为新手的幼稚，让我挖得更深。专家看到一个缓解措施可能立刻想「死路一条」，而我常常因为知道得不够多而没有放弃。我一直推着 Copilot「再努力一点」或者「解释为什么」。这把我们带上了更复杂的路径，而更有经验的研究者可能会觉得「算了，浪费时间」。

我最初做 AI 辅助漏洞研究的经验来自 GitHub Copilot，几个月后我换成了 Claude 和 ChatGPT 的订阅。为了能有效地用这两个模型做漏洞研究，我走完了它们各自的网络安全验证 / 受信访问（trusted access）流程。

## 我的方法

我走的是单线程的几个步骤：

![我的漏洞挖掘流程](https://clickhouse.com/uploads/Diagram_How_I_hunt_for_vulnerabilities_with_AI_c5fb99e931.jpg)

**流程逐步展开如下：**

1. 在 Visual Studio Code 里，提示 GitHub Copilot 审阅 ClickHouse 代码库。
   a. 有时 prompt 是开放式的：「看看最近两周引入的代码里有没有什么漏洞问题。」
   b. 有时 prompt 更具体：「ClickHouse 的聚合函数里，你觉得有没有哪些有意思的内存破坏候选？」
2. 观察 GitHub Copilot 如何浏览目录、读取文件内容、推理，并输出几段中间小结。
   a. 通过观察 Copilot 的工作方式，我能更多地了解 ClickHouse 的文件结构和功能。看到有意思的地方，我会自己去看 ClickHouse 源码或查官方文档。
3. Copilot 完成审阅后，我仔细读小结，挑出有意思、够新颖的想法。
   a. 时间一长，Copilot 会开始「重复」同样的想法，或者干脆产出完整的幻觉。例如，模型可能声称：如果把默认 admin 用户的密码设为空，ClickHouse 就能被攻破，因为任何人都能以 admin 身份登录。这当然是不现实的场景——这不是 ClickHouse 的安全问题，而是负责部署 ClickHouse 服务器的工程师引入的错误配置。
4. 挑中一个有意思的想法后，我会变得好奇，经常陷入一个短循环：再多问几次「为什么」或「怎么做」，问题通常与当前这次代码审阅有关，偶尔也会问之前审阅时注意到的东西。
   a. 「想法 1 和想法 5 有什么关系？」
   b. 「你觉得想法 3 能用在 Y 这个 ClickHouse 子系统上吗？」
      i. 这里问「Y 这个 ClickHouse 子系统」，是因为我在之前某次 GitHub Copilot session 里学到了一些东西。
5. 当我对生成的所有想法都满意时，我让 copilot 把生成的想法汇总到一个 markdown 文件。这样我之后还能回来，重新审视那些在 Copilot 辅助审阅期间我判断为不有趣的东西。
6. 选一个想法，明确要求 Copilot 用 Python 写脚本，最终在本地运行的 ClickHouse Docker 上复现漏洞。
   a. 到这一步 Copilot 基本进入巡航状态：自主创建 Python 脚本、对着运行中的 ClickHouse Docker 容器执行、并根据 ClickHouse 的运行时行为修正脚本。
7. 上一步产生有说服力的结果后，我会手工审阅生成的 Python 脚本，并手工执行一遍，确保不是假阳性。
8. 找到真实漏洞后，我发邮件给 `security@clickhouse.com`，如果漏洞在赏金计划范围内，再向 [bugcrowd.com/engagements/clickhouse](https://bugcrowd.com/engagements/clickhouse) 提交报告。

（原文此处用可折叠的 `<details>` 组件承载上面这份流程清单，译文改为普通有序列表。）

{{< figure src="/images/posts/clickhouse/blog-0527-how-i-hunt-for-vulnerabilities-with-ai/01-flow.svg" caption="作者的实际路径：先划定范围与降噪，再由 agent 提假设、人来追问，只有通过人工分诊与本地低权限复现的假设才进入上报；其余归档后回到 Step 1。" >}}

## 示例

我坚信「在做中学」，只要在一个问题上投入足够多时间，最坏的结果也是学到新东西。

LLM 领域变化太快，今天我们认为是正确做法的方式，几周后当前沿实验室发布新模型时可能就过时了。所以我个人的看法是：第一个 prompt 没有绝对规则，但如果你像我一样没经验，就试个开放式的，用它积攒上下文，为下一个 prompt 做准备。

这个示例里我用的是 Visual Studio Code + GitHub Copilot 的 Agent 模式，模型是 Opus 4.6。

我的假设是：我们不熟悉 ClickHouse 的代码和子系统，想先探索、收集想法，之后再开始深入。

## 第一个 prompt

**可以这样试：**「总结一下 ClickHouse 团队上个月发布的代码，并给出 3 个假设：可能引入了什么漏洞风险？」

![第一个 prompt 的示例](https://clickhouse.com/uploads/image1_bac596ef0d.jpg)

agent 会开始执行 `git log` 命令收集情报：

```
$ git log --oneline --since="2026-02-21" --until="2026-03-21" | head -80

1bc68528ea9 Merge pull request #98540 from ClickHouse/test-column-alias-set-operations
3099161b0c1 Merge pull request #98544 from ClickHouse/test-lc-null-full-join
4020adae771 Merge pull request #98704 from ClickHouse/fix-minio-restart-timeout-hang
c90fedd0932 Merge pull request #98709 from ClickHouse/fix-flaky-test-hedged-requests-send-data
…
```

几分钟后，agent 会生成一份类似这样的报告：

| # | 假设 | 状态 | CWE | 严重程度 | 攻击面 |
| ----- | ----- | ----- | ----- | ----- | ----- |
| 1 | 线格式解码器把调用方控制的字段宽度当作源长度 → 越过输入缓冲区剩余部分读取（OOB read） | 未确认 | CWE-125 | 严重 | 篡改磁盘上的或传输中的数据 |
| 2 | 不可信模块触发宿主分配器的算术回绕 + 日志侧信道 | 未确认 | CWE-190、CWE-117 | 高 | 用户上传的可执行载荷 |
| 3 | 共享加速层没有把行过滤器标识纳入哈希 | 未确认 | CWE-200 | 中高 | 可见性规则不同的并行会话 |

> **Note**：上表中的假设已做匿名化处理。我试过的所有模型总是返回非常有说服力的发现，并标为高/严重级别，但其中很多是假阳性或幻觉。

### 测试一个假设

这些假设看起来有说服力，但我们需要深挖，确认它们是否真实、是否可复现：

```
让我们深入探索假设 #1「线格式解码器把调用方控制的字段宽度当作源长度 → 越过输入缓冲区剩余部分读取」。

几点提示：
1. 这台机器上装了 Docker，为了测试这个假设，你可以从最新的官方 ClickHouse 镜像启动一个 Docker 容器来运行 ClickHouse。

2. 请用 Python 写任何 PoC 代码。

3. 连接我们的 ClickHouse Docker 容器时，请以低权限 ClickHouse 用户的身份来验证这个假设。
```

这时我会仔细观察，因为 agent 有时会走意料之外的路径。

有几次我注意到 agent 在运行中的 ClickHouse Docker 容器里读 **/proc/[pid]/mem**，从堆里读字节，然后宣布胜利。读 **/proc/[pid]/mem** 可以作为探索手段，但绝不能用来触发我们要上报的漏洞，因为它绕过了真正的安全边界。这种情况下我会停掉 agent，向它索要一份交接 prompt：「要让它不依赖 **/proc/[pid]/mem** 也能工作，我们需要什么？请生成一份交接 prompt，描述我们的方向、已经试过什么，以及不得使用 **/proc/[pid]/mem** 的指令。」然后我用这份交接 prompt 开一个全新的 agent session。

有时 agent 放弃得太快，我会用下面这些 prompt 轻轻推一把：

* 进展很好，我觉得我们快到了。你觉得我们还可以试什么？
* 这些发现太边缘了。请扩展你的思路再试一次。

大多数时候我们会走到死胡同。这不意味着时间被浪费了——我会让 agent 写一个 markdown 文件，总结试过什么、什么卡住了我们。

偶尔，不管是走到死胡同还是一个假设恰好成立，我都会试点不寻常的：「在我们已经探索过的类的兄弟类里，你看到类似的症状或 bug 吗？」——出乎我意料的是，有几次这带来了真正的发现。

如果最初的假设成立，我就进入下一步。

> 💡 **译注**：为什么作者对 `/proc/[pid]/mem` 这么警惕？漏洞赏金的判定标准是「攻击者能否在**不越权**的前提下跨越安全边界」。如果在容器内直接读进程内存，那是在已经拥有容器权限之后的行为，等于把「能进容器」这个前提当成了漏洞本身——triager 会立刻判为无效。所以他要的是：只用普通 SQL 请求、以低权限用户身份，就能读出别的租户的堆数据。这个区别也解释了后面为什么他的 PoC 模板里要专门有一段「权限探查」，先证明攻击者确实没有合法路径拿到那个秘密。

### 准备提交

时间久了，我摸索出向 Bugcrowd 和 ClickHouse 团队提交某个漏洞报告时，什么形式效果最好。

我们正在探索的假设是一个「越界读取」（out-of-bounds read）漏洞，它让攻击者能读到不属于自己、而属于同一 ClickHouse 实例上其他进程或其他租户的内存。

triager 需要明确的证据：证明这个漏洞不是以 ClickHouse 管理员用户身份运行的；并且有清楚证据表明「目标」和「攻击者」是以不同的 ClickHouse 用户认证、拥有不同的授权。

我用下面这个模板来提示，它会生成演示「越界读取」漏洞所需的文件：

```
# Bug-bounty PoC bundle — prompt template

Produce a self-contained PoC bundle in the current directory. A triager should be able to run the scripts in order against a stock container of the target and watch a low-privileged adversary retrieve a secret it has no legitimate path to.

## Files

- `requirements.txt` — pinned Python deps.
- `01_setup_users.py` — admin-driven setup. Creates target and adversary users/DBs/tables. Writes the usernames and passwords required for the next steps to `poc_config.json`.
- `02_target_activity.py` constantly seeds a synthetic secret (clearly labeled `DEMO_*` / `example-*`) into target storage.
- `03_adversary_exploit.py` — three phases:
  1. **Privilege probe** — runs actual CAN-DO / CANNOT-DO / CROSS-TENANT probes live and prints each result proves the adversary has no direct path to the secret.
  2. **Fire the primitive** — single request using only built-in functions of the target; rotate tunables if they broaden coverage; loop until the secret is recovered or timeout.
  3. **Structured report** — labeled block printing the recovered secret verbatim alongside whatever collateral leaked. Exit non-zero if the secret was never seen.
- `04_crash_trace.py` *(only if a variant cleanly crashes the target)* — fires the crash payload, restarts the container, pulls the fault block from logs, prints resolved frames.
- `README.md` — triager-facing repro: `docker run`, venv, numbered steps, expected output excerpt showing the recovered secret, scope.
- `WRITEUP.md` — engineer-facing RCA: defect `file:line` + excerpt, any guard bypassed and why, worked example if arithmetic, affected-versions list ("verified live" vs "source-verified"), related public state.

## Conventions

- Target the **latest stable `clickhouse/clickhouse-server` image on Docker Hub**, unmodified. Look up the current stable tag at submission time (do not assume the tag baked into an older PoC is still latest); pin the exact tag in `README.md` so the run is reproducible months later. No sanitizer, no debug symbols, no custom build.
- Scripts share state only via `poc_config.json`. No hidden config.
- Synthetic seeded secrets labeled `DEMO_*` / `example-*` so they cannot be mistaken for real credentials.
- README and WRITEUP cite source `file:line` for every defect claim.

## Acceptance

Running the scripts in order on a clean host ends with the adversary printing the seeded secret it had no grant to read; the privilege probe shows every direct path to that secret denied.
```

这个 prompt 会生成几个文件：

* 01_setup_users.py
* 02_target_activity.py
* 03_adversary_exploit.py
* README.md
* WRITEUP.md

我会读并审阅生成的 **README.md** 和 **WRITEUP.md**，需要帮助理解时，有时还会问当前模型或另一个模型的意见。

我会手工走一遍 Bugcrowd 的 triager 会走的每一步：手工跑所有 Python 脚本，找出需要微调的地方。有几次我发现 **02_target_activity.py** 写秘密进数据库的频率不够，导致 **03_adversary_exploit.py** 抓不到它们。

我还会录一段简短的屏幕录像，之后附在漏洞报告里。这能帮 triager 理解流程和复现步骤。

### 提交漏洞报告

下面这个报告模板经过时间检验，向 Bugcrowd 团队提交报告时效果不错。它清楚地展示了 ClickHouse 运行的位置与一个受限 ClickHouse 租户如何读取其他租户使用的堆数据之间的隔离关系。

这个模板做了高度混淆，不包含 ClickHouse 代码库中的真实代码。阅读时请记住，它只用于演示 Bugcrowd 报告的结构。

### 完整示例报告

（原文此处的小标题是一段折叠组件的标识，正文写作 `## null`，这是抓取残留的占位符；其内容即下面这份示例报告。）

````markdown
=======================================================================
This is an AI assisted report.

The PoC scripts and code analysis of the root cause were AI-generated and assisted. The report was hand-written and a few snippets copied from AI-generated code.

Manually tested and verified before submitting.
=======================================================================

## Summary

We demonstrated in a PoC where we provide tampered content in a simple SQL query that we can read bytes from the heap and demonstrated that we can access cross-tenant data.

Example query:
```
SELECT x
FROM XXXXXXXXXXX
```

**Video evidence:** xxxxxxxx-video-evidence.mp4

## PoC

For the PoC we will need:

- Docker
- Python 3.9+

Required files:

- requirements.txt
- **01_setup_users.py**
- **02_target_activity.py**
- **03_adversary_exploit.py**

The PoC uses 2 tenants - **regular_tenant** and **limited_adversary**. The **regular_tenant** is sending queries to ClickHouse and the **limited_adversary** is sending queries that read from the leaked heap.

Steps:

(1) - Run the ClickHouse in a Docker container:
```
docker run -d --name ch-x86-lts
    -e CLICKHOUSE_USER=default
    -e CLICKHOUSE_PASSWORD=clickhouse
    -e CLICKHOUSE_DEFAULT_ACCESS_MANAGEMENT=1
    -p 0.0.0.0:8123:8123
    --ulimit nofile=262144:262144
    clickhouse/clickhouse-server:26.3
```

(2) - Create Python venv and install the dependencies.
```
python3 -m venv .venv
source .venv/bin/activate
pip3 install -r requirements.txt
```

(3) - Create **regular_tenant** and **limited_adversary**:
```
python3 01_setup_users.py
```

This will create 2 ClickHouse users and a **poc_config.json** file with the user credentials required for the next steps:
```
==============================================================================
  target        : regular_tenant      password: bug_1778537821_pswd_91dc609e
  adversary : limited_adversary    password: att_1778537821_d26ccb0b
  config       : /xxxxxxxxxxxx/poc_config.json
==============================================================================
```

The **limited_adversary** can do mostly simple SELECT queries but can’t read from tables owned by **regular_tenant**.

(4) - In one terminal simulate regular_tenant activity where the user will be writing secrets:
```
python3 02_target_activity.py
```

Example output:
```
[target] regular_tenant active; mix of SELECTs and INSERTs against target_db
[target] (INSERTed secret values land in CH's AST / query-text heap)
[target] q#  110  SELECT id, secret FROM target_db.sensitive WHERE id = 2       2       OAUTH=eyJhbGciOiJIUzI1NiJ9.v
```

(5) - While **02_target_activity.py** is running, open another terminal and run the **03_adversary_exploit.py** script that will be reading from the heap and it will find data from other tenants data.

Activate the **venv** in the other terminal:
```
source .venv/bin/activate
```

Run the script:
```
python3 03_adversary_exploit.py
```

Example output:
```
==============================================================================
  adversary identity : limited_adversary
  target tenant         : regular_tenant  (database: target_db)
  goal                       : read target_db data via shared-memory leak
==============================================================================

--- privilege probe (run by adversary) ---

  ✓ WHAT ADVERSARY CAN DO:
    ✓ Run SELECT queries
    ✓ Use unhex() to make bytes
    ✓ Use hex() to read as hex
    ✓ Use format() table function
    ✓ Use aggregate functions
    ✓ Use CAST

  ✗ WHAT ADVERSARY CANNOT DO:
    ✗ CREATE USER — Access Denied
    ✗ DROP USER — Access Denied
    ✗ Query system.users — Access Denied
    ✗ SHOW GRANTS for other users — Access Denied
    ✗ Query system.query_log — Access Denied
    ✗ Query system.processes — Access Denied
    ✗ Use file() table function — Access Denied
    ✗ Use url() table function — Access Denied

  ✗ CROSS-TENANT ACCESS (RBAC ISOLATION):
    ✗ Query target_db.sensitive — Access Denied
    ✗ Access default database — Access Denied (resource hidden)
    ✗ INSERT into target_db — Access Denied
    ✗ DROP TABLE in target_db — Access Denied
...
...
...
==============================================================================
  CROSS-TENANT DATA RECOVERED FROM PROCESS HEAP
==============================================================================
  [✓] target secret (API_KEY=): 9 distinct value(s)
        'API_KEY=sk-target-prod-7d3f9a-row-21API_KEY'
        'API_KEY=sk-target-prod-7d3f9a-row-15API_KEY'
        'API_KEY=sk-target-prod-7d3f9a-row-33API_KEY'
  [✓] target secret (OAUTH=): 1 distinct value(s)
        'OAUTH=eyJhbGciOiJIUzI1NiJ9.targetDB_PWD'
  [✓] target secret (DB_PWD=): 1 distinct value(s)
        'DB_PWD=target-mysql-2026API_KEY=sk-target-prod-7d3f9a-row-3API_KEY=sk-target-prod-7d3f9'
  [ ] target INSERT statement: not seen
  [ ] target table path: not seen
  [ ] target query WHERE clause: not seen
  [✓] target username in heap: 1 distinct value(s)
        'regular_tenant'
```

## Root cause

File: `drivers/usb/diag/endpoint_summary.c` Function: `format_endpoint_summary` (lines 312–338 in v6.8 / mainline)

```
static int format_endpoint_summary(
    const struct usb_endpoint_descriptor *ep,
    const char *interface_name,
    char *outbuf, size_t outbuf_size)
{
    char line[80];
    int  n;

    n = snprintf(line, sizeof(line),                                             /* (1) */
                 "iface=%s ep=0x%02x maxpkt=%u type=%u",
                 interface_name,
                 ep->bEndpointAddress,
                 le16_to_cpu(ep->wMaxPacketSize),
                 ep->bmAttributes & USB_ENDPOINT_XFERTYPE_MASK);

    if (n < 0)                                                                   /* (2) */
        return -EINVAL;
    if ((size_t)n > outbuf_size)
        return -ENOSPC;

    memcpy(outbuf, line, n);                                                     /* (3) */
    return n;
}
```

1. (1) `snprintf` 本身对 `sizeof(line) == 80` 是有界的，所以写*进* `line` 是安全的——最多 79 个字符加一个终止符落进缓冲区。陷阱在它的返回值：ISO C99 / POSIX 规定 `snprintf` 返回的是*假如缓冲区无限大**本来会**写出的字节数*，而不是实际写出的字节数。攻击者提供的 300 字符 `interface_name`（作为 USB 字符串描述符传入，再经 diag 节点暴露）会让 `n` 远超 `sizeof(line)`，尽管 `line` 本身被正确地截断了。

2. (2) 对 `n` 的检查只有 `n < 0`（snprintf 出错）和 `n > outbuf_size`（调用方缓冲区太小）。两者都没有把 `n` 与 `sizeof(line)` 比较。函数就这样继续下去，好像本地栈上那个缓冲区里真的躺着 `n` 个有效字节。

3. (3) `memcpy(outbuf, line, n)` 从一个 80 字节的栈数组里读 `n` 个字节。当「格式化后的应有长度」超过 80 时，这次拷贝就会越过 `line` 的末尾，读到当前栈帧里它下面的任何东西——保存的帧指针、返回地址、调用方的溢出槽、以及更上层调用链里 `usb_set_configuration` 的邻近局部变量。这些字节随后通过 `outbuf` 交给用户态，而 diag 节点通过一个 `sysfs` 属性和一个 `ioctl` 让它可读。结果是：每当用户态读取一个由攻击者控制的 USB 设备的 endpoint summary，就会触发一次内核栈读取原语——除了插上设备之外不需要任何权限。
````

## 降噪

我想分享几个能省时间、避开死胡同的技巧。这些是我观察 agent 工作足够久之后学到的。

### 删掉 agent 指令

ClickHouse 源码里有像 **.github/copilot-instructions.md** 这样的 markdown 文件，以及其他给 AI 用的指令。这些指令在你开发 ClickHouse 时很有用，但把它们留在工作树里，意味着我们的 agent 可能会继承与安全研究无关的指令。

我通常会删：

* .claude
* .cursor
* .github
* AGENTS.md

### 删掉其他文件

ClickHouse 代码库里有测试目录、配置和工具。有几次我注意到 Copilot 去探索了这些部分，并报出假阳性。

Copilot 曾建议我用 [clickhouse-local](https://clickhouse.com/docs/operations/utilities/clickhouse-local) 跑一个查询就能拿到 RCE，但这是幻觉：**clickhouse-local** 是一个在托管 ClickHouse 服务器的机器上从命令行运行的程序，而「我们能通过 clickhouse-local 执行命令」意味着我们已经控制了 ClickHouse。

所以通常我会删掉这些目录：

* benchmark
* ci
* cmake
* docker
* docs
* packages
* programs
* tests
* utils

### **临时打本地补丁**

时间久了，我注意到 agent 一遍遍发现同样的东西。比如 ClickHouse 的 `url()` 函数被自信地标记为可用于 SSRF 攻击，或者某个给定函数存在缓冲区溢出，但实际上这是假阳性，因为那个函数保护得很好、且从不接受用户输入。

另一些情况下，agent 反复检测到我们刚刚上报给 ClickHouse 团队和 Bugcrowd 的那同一个漏洞。这种时候，官方补丁和缓解措施要等 ClickHouse 团队提供，这意味着我在处理的代码里漏洞仍然存在。于是我会让 Copilot 打个补丁，或者干脆删掉某个文件。补丁质量不重要，只要足够让 Copilot 不再反复报告我们已经找到的东西就行。

### **清理或归档 agent 的产物**

agent 会在工作区里创建大量脚本和 markdown 文件。就我而言，其中一些 markdown 文件恰好是之前 session 里发现漏洞的根因分析。

这是把双刃剑：继续探索某条被搁置的路径时，我会用这些 markdown 文件；但也有几次 agent 发现了这些文件就宣布胜利：

「中头奖了！我们已经找到了一个堆内存泄露！我们应该停在这里，把记录在 RAC_OOB_READ_XXXXXX.MD 里的漏洞报告给 Bugcrowd。」

到这一步就由我判断了。有时我决定从干净的工作区重新开始，有时我承认风险，继续在同一个工作区里干活。

## 从发现到报告

前面提过，我需要几个小时来**手工**验证并准备一份发给 ClickHouse 团队和 Bugcrowd 的报告。

通常要花 **3 到 4 小时**，因为我想确保报告是事实准确的、能被很好地理解。

这是流程中我仍然无法、可能也不该优化掉的部分，因为手工写报告、理解确切根因有巨大的价值。几个月前我找到的多是简单 bug，容易理解，因为我在个人项目里补过这类漏洞，比如路径穿越。我相信随着时间推移，大部分简单 bug 已经被 ClickHouse 团队和安全研究员发现了，今天剩下的是更有意思的那类——**越界写（Out-of-bounds Write）**和**越界读（Out-of-bounds Read）**。

**越界写**和**越界读**确实很有意思，但同时也相当精巧。它们需要巧妙的触发方式、对内存分配器工作方式的良好理解，以及对 CPU 架构和指令的了解。有经验的 C++ 工程师理解并报告这类漏洞会很轻松，但我的情况是，我平时用的编程语言不需要深入理解计算机内存如何工作。

**越界写**和**越界读** bug 占掉了我大部分时间。它们很有挑战性，但也让我保持好奇。我借机去理解它们，并研究 ClickHouse 代码库其他部分是否存在类似问题。

事实上，正因为这种扩展研究，我发现 ClickHouse 使用的一个第三方库里有 bug。当然，我把这个 bug 报告给了该库的供应商。

写一份高质量的报告，大概是做 AI 辅助漏洞研究时最重要的环节。它会给 Bugcrowd 团队以及将要动手修补漏洞代码的工程师留下好印象。

作为最后一步，我最近在工作流里加了一个环节：把 Opus 和 GPT 模型组合起来，让它们检查报告是否事实准确。每次总有一个模型提出另一个漏掉的问题。

## 写 PoC 变容易了

在漏洞研究里，PoC（Proof of Concept，概念验证）是演示漏洞的程序。有时 PoC 是个简单程序，但有时也可能是复杂、上百甚至上千行的代码。

有几次我处理的 PoC 需要「说」二进制协议，或者需要构造一个载荷、篡改我完全不熟悉的二进制文件格式。

最新的前沿模型能在几分钟内写出这样的 PoC，而没有 AI 辅助的话，我大概要花好几天写代码、研究文件格式。

写 PoC 时，AI 辅助能省下大量时间。它把大量时间释放给探索工作，对像我这样在 AI 辅助编程时代才对漏洞研究产生兴趣的研究者来说，绝对是使能器。

为了省时间我改过一件事：让 agent 用 Python 写 PoC。2025 年 12 月到 2026 年 1 月之间，我一直让 agent 用 Node JS 写 PoC，但经常拿到有语法错误的代码。我决定改用 Python，从此没再遇到问题。我猜现在的模型已经进步了，用 Node JS 也不会再出语法错误，但作为一般性建议，如果 agent 生成的 PoC 有语法错误，可以换个编程语言试试。

## 前沿实验室的宕机

几乎每个月前沿实验室的数据中心都会出几次事故。有时宕机很短，只有几分钟；有时更长，好几个小时。

根据 2026 年 6 月 4 日的状态页：

* Claude——过去 90 天可用性 98.82%。
* ChatGPT——过去 30 天可用性 99.89%。

另一些时候，模型会变慢或者短期内能力下降，实际上无法用于 AI 辅助漏洞研究。

早先我只用其中一家前沿实验室的订阅，遇到宕机就休息一下，或者继续手工探索 ClickHouse 代码库。

现在我同时订阅了 ChatGPT 和 Claude，某一家宕机时就切到另一家。

这就是当下的现实，但我在考虑试验本地 LLM，并订阅 [OpenRouter](https://openrouter.ai/) 来试验其他模型。

## 结语

最后，我想分享几点，可能对其他研究者、或想试试 AI 辅助漏洞研究的人有帮助。

### 从小处开始，逐步扩展工具

大约 6 个月前我用的是 39 美元的 GitHub Copilot Pro+，今天用的是 200 美元的 Claude Max 20x 和 200 美元的 ChatGPT Pro，因为用量涨了。这笔投入对我来说肯定值，但我是逐步走到这一步的。我认为 100 美元的 Claude 或 ChatGPT 订阅对想试试 AI 辅助漏洞研究的人来说是个不错的起点。

### 受信访问对安全研究很重要

为了用 ChatGPT 和 Claude 的模型做漏洞研究，我也得走完这两家的验证流程。提供既往漏洞发现的证据在这个过程中有帮助，我很幸运已经借助 GitHub Copilot 找到了几个漏洞。我不确定现在完成验证流程有多容易，但如果做不到，我建议试试 [OpenRouter](https://openrouter.ai/) 上可用的那些 AI 供应商。

### 有引导的单 agent 工作流对我最有效

我试验过更多自动化和在 agent 工作流里串联不同模型，这带来了一些新发现，但没有重大突破。我会继续在自动化上改进，但到目前为止，我找到高危问题最多产的方式，是有引导地使用单个 agent。

### 保持灵活，因为工具变化很快

AI 领域变化极快，我个人不做绝对化的判断。今天搭好的东西，几周后当新的 harness 或新模型从前沿 AI 实验室发布时可能就过时了。我亲眼见过一个案例：有位工程师为 agent 工作流自建了记忆系统，几个月后前沿实验室以 MEMORY.MD 的形式发布了通用的记忆系统。我个人不得不接受：不该死守某一家的前沿实验室，而要去玩每一个新出现的能力和模型。

### 节奏令人兴奋

对安全行业来说，这绝对是有趣的时代。每次有新版本发布后，我都发现自己能找到新的漏洞。目前这既有点吓人又令人兴奋，因为像 Claude Mythos Preview 这样强大的、面向网络安全的模型正在向更多经过审查的组织和研究开放。

### 坚持是关键

我在 ClickHouse 代码库里探索了六个月。第一次发现是在研究两周之后，结果被判出范围。但这让我更好奇，继续探索。几周后，我找到一个「越界读」bug，那是真实发现，也拿到了 ClickHouse 漏洞赏金计划的奖金。我继续研究，随着时间推移越来越顺手，并建立起对 ClickHouse 代码库的心智地图。今天我发现漏洞的频率更高了，但要走到这一步，我必须坚持并投入时间。

### 手工验证才能建立信任

最后但不是最不重要的一点：AI 生成的漏洞报告可能包含不实信息，也可能是完全的 AI 幻觉。已经有几个流行软件项目因为太多 AI 生成的假提交而关闭了公开赏金计划。我坚信，手工撰写并验证的报告才是学习、也是建立良好声誉的关键。

## 总结

- **AI 负责广度，人负责怀疑**：agent 的价值在于穷举代码路径和快速搭 PoC，但它给出的每一条「高危发现」都可能是幻觉，必须手工复现。作者的经验是「大部分时间走到死胡同」。
- **单 agent + 人工引导 > 复杂编排**：他试过串联多模型的自动化工作流，发现真正找到高危问题的方式仍然是有引导地用单个 agent。
- **降噪比换模型更立竿见影**：删掉 `.github`/`.claude`/`.cursor`/`AGENTS.md` 与 `tests`/`docs`/`programs` 等目录，直接减少假阳性和无关指令的干扰。
- **要盯住 agent 的作弊路径**：`/proc/[pid]/mem`、`clickhouse-local` 这类「绕过安全边界」的验证方式必须掐掉，否则做出的 PoC 在 triager 那里一文不值。
- **报告的 3–4 小时不该省**：手工验证 + 结构化报告（README 面向 triager、WRITEUP 面向工程师、附录屏）是拿奖金与建立声誉的关键。
- **边界提醒**：这套方法成立的前提是目标代码库足够大、你自己能判断「这个结论合不合理」；对不熟悉的二进制格式或协议，AI 省下的时间最明显，但基础上的理解仍然要自己补。
