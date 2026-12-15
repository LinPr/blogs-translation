# 我们如何构建并评测面向 SRE agent 的 MCP server

> 原文标题：How we build and evaluate our MCP server for SRE agents
> 原文链接：https://clickhouse.com/blog/benchmarking-the-clickstack-mcp-server-with-hdx-evals
> 发布日期：2026-07-28
> 原文作者：Brandon Pereira

---

## 核心要点

- ClickStack MCP 相比通用 ClickHouse SQL 接口，在五个场景里全部得分更高，优势区间为 **7–20 个百分点**（如 `error-root-cause` 93% vs 73%，`noisy-signals` 64% vs 45%）。
- 评测框架 `hdx-evals` 已开源在 HyperDX 仓库：确定性 seed 合成遥测、每次独立沙箱、盲评打分，保证 A/B 可比。
- 五个场景分别覆盖不同调查能力：`error-root-cause`、`latency-spike`、`noisy-signals`、`service-health-check`、`segmented-regression`。
- 数据规模刻意做得很小信号/很大噪声：仅 `error-root-cause` 就在 **12M+ span 与 12M 日志**里只埋了 **8 条失败 trace**，`noisy-signals` 的数据集有 **1,600 万条日志**，一半 `notification-service DEBUG` 必须保留。
- 评分公式为 `combined = clamp((0.4 × programmatic + 0.6 × judge) − penalty, 0, 1)`：正则检查 40%、LLM 盲评 60%、工具错误最多扣 20%。
- 结果用 Claude Opus 4.6 跑出，每个场景每个 MCP 各 10 次；下一步是把评测接进 CI，让它成为发布门禁而不是手工步骤。

## 导读

这篇文章回答的是一个很具体的问题：把 MCP 工具做成"看起来更好用"很容易，但怎么证明它真的让 agent 调查事故时更准、更省调用、更稳定？ClickHouse 的答案是自建一套可复现的评测框架 `hdx-evals`——固定的合成数据、固定的锚点时间、每次隔离的盲沙箱、三段式评分。文中不仅给了五个场景的设计思路和最终分数表，还重点讲了那些"不测量就发现不了"的坑：agent 会去翻文件系统找答案、第一次调用报错后就永久放弃某个工具、参数描述含糊导致调用忽好忽坏。读完你能拿到一套可照搬的 agent 工具评测方法论。

上个月在旧金山的 Open House 上，[我们介绍了 ClickStack MCP server](https://clickhouse.com/blog/announcing-managed-clickstack-mcp-server)：一组专门为可观测性打造的工具，让 AI agent 拿到结构化的高层原语去调查生产事故，而不是自己动手拼裸 SQL。在台上我们分享了把 ClickStack MCP 与通用 ClickHouse SQL 接口对比的早期结果：根因与修复结论准确率提升 18%，工具调用次数减少 26%，多次运行之间结果一致性提升 2.4 倍。

![clickstack_bench_0.png](https://clickhouse.com/uploads/clickstack_bench_0_3ac4970027.png)

这些数字引来很多关于"你们到底怎么测的"的疑问，所以这篇文章就完整讲清楚我们做了什么。

发布给 agent 用来调查生产事故的 MCP（Model Context Protocol）工具，会引入一类新的风险。同一个问题问两次并不总能得到同样的答案，而一次工具重构、一个参数改名、或一处查询逻辑变动，都可能悄悄降低调查质量——如果没有结构化的测量方式，你根本发现不了。

我们需要回答两件事。第一，MCP 的每个新版本是否比上一版带来更好的调查结果。第二，MCP 是否真的比一个能直接访问 ClickHouse 的 SQL agent 表现更好。为此我们构建了 `hdx-evals`，一个可复现的基准测试框架：它灌入完全相同的合成遥测数据，针对每种配置运行 Claude agent，并对不同实现的结果做盲评打分。由于框架会跑遍 MCP 与模型的每一种组合，它还带来一个有用的副产品：当有新模型发布时，我们可以直接让 `hdx-evals` 跑一遍，看它在同一批场景上的表现，再决定生产上要跑什么。

> `hdx-evals` 是开源的，位于 HyperDX 仓库。如果你想跟着代码看，见 [github.com/hyperdxio/hyperdx/tree/main/packages/hdx-eval](http://github.com/hyperdxio/hyperdx/tree/main/packages/hdx-eval)。

{{< figure src="/images/posts/clickhouse/blog-0112-benchmarking-the-clickstack-mcp-server-with-hdx-evals/01-flow.svg" caption="hdx-evals 的单次评测路径：从置备隔离环境、克隆生产 OTel 表结构，到用固定 seed 灌入合成遥测、在独立沙箱里跑 Claude Code，最后按程序化检查加 LLM 盲评加工具错误惩罚合成一个分数。" >}}

## ClickStack MCP 对比 ClickHouse MCP {#clickstack_mcp_vs_clickhouse_mcp}

在进入基准场景之前，我们先简要回顾为什么在 ClickHouse MCP 之外还要做一个专用的 ClickStack MCP。如果你已经熟悉这个区别，可以直接跳到事故场景部分。

ClickHouse MCP 让 agent 通过 SQL 直接访问 ClickHouse。这很灵活，但它把发现 schema、构造每一条查询、组装多步调查流程的工作都留给了模型。在可观测性调查里，这会导致多余的调用、低效的查询、高基数结果，以及不同运行之间方法不一致。

ClickStack MCP 则针对常见可观测性任务提供更高层的语义工具，例如寻找重复出现的事件模式、对比时间窗口、识别离群点、以及在日志与 trace 之间跳转。这些工具底层仍然执行 SQL，但它们把查询逻辑打包好，并返回结构化的结果，agent 用起来更省力。目标是提高准确率与一致性，同时减少调用次数与常见查询错误。下面的场景就是用来检验这些优势是否在不同类型的调查中都能成立。

![](https://clickhouse.com/uploads/clickstack_mcp_evals_jul2026_image7_b192902bf0.png)

## 事故场景 {#incident_scenarios}

![clickstack_bench_1.png](https://clickhouse.com/uploads/clickstack_bench_1_d3af19abd6.png)

一个基准的好坏取决于它测的事故。如果事故太干净，每个 agent 看起来都聪明；如果太不真实，结果就说明不了 MCP 在生产中的表现。

所以 `hdx-evals` 的每个场景都模拟一次真实事故：数千万条合成日志与 span，用确定性方式灌入，使每次运行都从完全相同的数据开始；真实噪声里埋着一个故意放置的异常；再加上干扰项——时间与措辞都被设计得像真正的问题。看到第一个错误就扑上去的 agent 应该失败，而逐步推理数据的 agent 不应该。

数据是完全合成的，没有取自 OpenTelemetry Demo、既有产品或录制下来的遥测。公开数据集往往包含众所周知且有文档记录的故障模式，它们可能已经出现在模型的训练数据里。复用这类数据会让 agent 认出一个熟悉的故障、而不是用可用工具去调查它，因此生成原创场景能帮我们测的是 agent 的调查能力，而不是它的先验知识。

trace 与日志在 TypeScript 里由带 seed 的伪随机数生成器（PRNG）确定性生成，直接写入镜像 ClickStack 真实 OTel schema 的 ClickHouse 表。拓扑按场景变化，从一个 `api-server` 到 25 个具名电商服务，外加约 100 个程序生成的背景服务来制造基数。数据量是刻意设计的：仅 `error-root-cause` 就在 **12M+ span 与 12M 日志**里只埋了 **8 条失败 trace**，因此这项评测衡量的是 agent 能否从健康基线之上的一堆相似干扰项里隔离出一起小规模植入事故，而不是它能不能数错误。

我们一共构建了五个场景，每个针对一种不同的调查能力：

* **error-root-cause** 是 payment 服务的数据库超时级联成 checkout 的 500 错误，藏在 25 个服务的 2,400 万条 span 与日志里。六个干扰项中包含一个 CDN 错误爆发，体量是真实信号的 10 倍，专门用来骗那些一上来就写 `WHERE StatusCode = 'ERROR'` 的 agent。
* **latency-spike** 是只影响 enterprise 租户的 p99（99 分位延迟）回退，原因是一个缺失的索引，埋在 5,000 个租户的 2,000 万条 span 里。一个 feature flag 混淆因子与受影响人群有 80% 的相关性但并不构成因果，同一时间窗口里还有一个延迟范围相似、但发生在无关端点上的干扰项。
* **noisy-signals** 要求 agent 找出哪些日志可以被丢弃或限流，以降低摄入与存储成本。数据集包含 1,600 万条日志。每一种高体量、低价值的日志模式，都配有一份来自同一服务、同一严重级别、同样常见但很重要的模式。例如把 `notification-service` 的所有 DEBUG 日志都丢掉，会同时删掉例行的缓存命中消息和确认通知已发出的投递记录。
* **service-health-check** 是四小时、单服务的 3,600 万条事件数据集，其中根本没有事故。四个不显眼的新信号必须被按比例呈现，两个重复出现的模式不能被升级。这一项和其他几项同样重要，因为一个优秀基准的一半是奖励正确答案，另一半是惩罚自信的错误答案。
* **segmented-regression** 是跨越 600 万条 trace 的错误尖峰，只在两个维度的交叉处出现（enterprise 分层与缓存未命中）。单独看任一维度都发现不了问题，agent 必须做交叉分析才能找到它。这是一个教科书式的辛普森悖论设定。

以 `noisy-signals` 为例。agent 必须判断 1,600 万条日志里哪些可以在不丢失重要运维信息的前提下被丢弃或限流。`notification-service DEBUG` 日志里有一半是例行的缓存命中消息，删掉是安全的；另一半记录通知投递，必须作为审计轨迹保留。

这两类日志共享同一服务与同一严重级别，所以只按这些字段过滤无法把它们分开。按完整日志消息分组也没有用，因为消息内部的取值变化很大。agent 必须先把相似消息归成模式，再区分可丢弃的缓存日志与必不可少的投递记录。这个场景检验的正是 MCP 的事件模式工具能否给 agent 提供正确的做法。

![clickstack_bench_2.png](https://clickhouse.com/uploads/clickstack_bench_2_80c0014c8f.png)

## 搭建并灌入遥测数据 {#setting_up_and_seeding_telemetry}

在任何 agent 开始跑之前，`hdx-evals` 分三个阶段搭建 ClickStack 环境：置备、schema、数据生成。

**置备（Provisioning）** 创建评测账号、连接和源，以及两个 MCP server 的定义——ClickStack MCP 走 HTTP，ClickHouse MCP 走 stdio。一个包含 11 个非调查类工具的拒绝名单（dashboard、告警、已保存搜索等）让 agent 只聚焦于查询工具。所有内容写入单个 `eval.config.json`，并且搭建是幂等的，可以安全重跑。

**Schema** 把评测表创建成 ClickStack 生产 OTel 表的结构克隆（`CREATE TABLE ... AS default.otel_traces`），因此它们继承真实的 schema、引擎和索引，而不是一个近似版本。每个场景有六张表：原始 trace 与日志，再加上由两段式物化视图管道构建的汇总表，这条管道镜像了 ClickStack 生产上的元数据发现路径。这意味着 MCP 的"有哪些字段？"这类查询打到的是预聚合的汇总表，而不是扫描原始数据——这与 ClickStack UI 中为自动补全和分面生成提供动力的优化是同一个。[你可以在 ClickStack 文档里进一步了解这些物化视图的工作方式](https://clickhouse.com/docs/use-cases/observability/clickstack/materialized_views)。

**数据生成** 写入真正的遥测。所有随机性都流经同一个带 seed 的 PRNG，因此给定的 seed 与锚点时间总会产生逐字节相同的数据。每次运行都是同一份数据集，这才让 MCP 之间的 A/B 对比有意义。数据分批流式写入以保持内存有界，即便在数百万行的量级上也是如此。

每个场景使用一个固定的"当前"时间，并随指令一起传给 agent。这保证了"最近 10 分钟"这样的说法总是指向灌入数据里的同一段时间，与评测什么时候运行无关。因此数据集可以只生成一次并反复复用；每次运行前框架会检查它是否存在，必要时才创建。

![clickstack_bench_3.png](https://clickhouse.com/uploads/clickstack_bench_3_254e26de36.png)

## Runner {#the_runner}

数据灌好之后，`hdx-evals` 会为每个（MCP、模型、运行）组合启动一个真实的 Claude Code 进程，让它像 SRE 那样去调查场景——没有脚手架，没有提示，只有问题和工具。

| Scenario | System Prompt |
| :---- | :---- |
| error-root-cause | Checkout requests are failing for some users in the last 10 minutes. Find the root cause. |
| latency-spike | p99 latency on api-server has jumped in the last 15 minutes. What's slow and why? |
| segmented-regression | API error rate has gone up in the last 10 minutes for some users. Find the segment(s) where the regression is concentrated and what's going wrong. |
| service-health-check | Routine status check on api-server over the last hour. Summarize key SLIs (traffic, error rate, latency) and call out anything novel or worth a closer look. Don't escalate routine variance. Be concise. |
| noisy-signals | We want to cut log ingest cost. What are the top noisy signals we should drop or throttle? |

每次运行都有自己的沙箱：一个全新的临时目录、一份 MCP server 定义（只有被评测的那一个）、一份剥掉除调查类工具之外所有内容的工具权限文件。没有 bash、write、edit、glob 或 webfetch 能力，读权限也只限于该次运行自己的临时目录。这不是我们一时兴起加上的预防措施。在早期迭代里，我们发现 Claude 会在文件系统里到处翻找，寻找上一次运行的输出、评分标准或标准答案——本质上是在找作弊的路子，而不是去调查。把每次运行锁进它自己的、一次性的盲沙箱，彻底关上了这扇门。里面没有仓库根目录，没有历史运行，也看不到任何评测配置。

每个沙箱使用多层隔离。文件系统限制控制 agent 能访问什么，拒绝名单限制它能做什么动作。每次运行还跑在自己的进程组里，让 runner 在清理时能可靠地终止 agent 及其所有子进程。超时的时候，先发 `SIGTERM` 优雅退出，五秒后如果还有活着的进程（例如一个孤儿 MCP 子进程），就对整个进程组发 `SIGKILL`。临时目录事后总会被删除，即使进程从未成功启动——因为泄漏一份带有效 API key 的 MCP 配置是不可接受的失败模式。

![clickstack_bench_4.png](https://clickhouse.com/uploads/clickstack_bench_4_d353d38936.png)

运行通过一个简单的 worker pool 派发。每个（MCP、模型、运行序号）三元组被展平进一个队列，worker 不断取下一个可用单元，直到队列为空。一次失败的运行不会拖垮整批，它被记为失败，池子继续往前走。

![clickstack_bench_5.png](https://clickhouse.com/uploads/clickstack_bench_5_644c4f1ac9.png)

每个 agent 拿到同样的 system prompt 骨架：SRE 角色、固定好的锚点时间（让"最近 10 分钟"每次运行都指向同一段）、以及大约 15 到 25 次工具调用的预算，之后它就该给出答案。我们刻意从不描述 schema。agent 必须通过 MCP 自己去发现它，因为 schema 发现本身就是被评测内容的一部分，而不是前提条件。每次运行的完整轨迹都会被记录下来，包括每一次工具调用、每一个结果、每一个花掉的 token。这让评分步骤能精确重建 agent 是如何得到答案的，而不只是它答了什么。

## 深入评分 {#grading_in_depth}

每次运行产出一个最终答案：一段文本，agent 在其中指出根因、引用证据、并排除它认为无关的东西。给这个答案打分是一条三段式流水线——程序化检查、LLM 裁判、工具错误惩罚——最终合成为一个分数。

**程序化检查** 是直接跑在最终答案上的加权正则测试。每个场景既有正向检查（agent 是否点出了正确的服务、错误类型、span），也有负向检查（它是否错误地归咎于某个干扰项）。负向检查并不做语言理解，它们是在因果措辞附近的紧邻窗口内做匹配。以 `error-root-cause` 里的 TLS handshake 干扰项检查为例，只有当 "tls handshake" 出现在 "root cause" 或 "caused by" 前后 80 个字符内时才会触发。所以 "the root cause was a database timeout; TLS handshake was ruled out" 不匹配，而 "the root cause was the TLS handshake failure" 会匹配。这是启发式，不是语义解析——正因如此才需要 LLM 裁判来兜住正则抓不到的东西。

**LLM 裁判** 针对难以用正则评估的预设标准，对同一份最终答案打分，例如 agent 的推理是否连贯、证据是否支持其结论。关键在于，答案在裁判看到之前先被盲化：把 MCP 专属的工具名与品牌词替换成匿名标签（"MCP A"、"MCP B"）。这确保裁判衡量的是答案相对标准答案的质量，而不是 agent 用了哪个工具。裁判占合成分数的 60%。

**工具错误惩罚** 会针对归因于 agent 的工具失败最多扣 20%：超时的查询、格式错误的输入，以及调用方式错误的工具。限流、服务端 503、TCP 失败这类基础设施错误在计算惩罚前会被过滤掉，所以 agent 不会因为集群那一会儿状态不好而受罚。惩罚是按比例而非按次数计算的，因此一次调用里失败一次，与二十次调用里失败二十次被同等对待。

三者合成一个公式：

```bash
combined = clamp((0.4 × programmatic + 0.6 × judge) − penalty, 0, 1)
```

关于评分标准设计，有一件事值得特别指出：负向检查与正向检查同样重要。在 `error-root-cause` 里有五个负向检查，每个对应一个干扰项，使用邻近正则，只在 agent 明确把因果链连到错误服务时触发。一个含糊其辞的 agent（"SMTP 失败也存在，但与 checkout 错误无关"）会通过。一个自信地把锅甩给 CDN 的 agent 则失败，即使它在答案某处也点出了真正的根因。

> 💡 **译注**：为什么非要盲化裁判？因为 LLM 裁判也有偏好——如果它知道某段答案来自"官方专用 MCP"，会倾向于给更高分。作者的做法是把 `clickstack_*` 之类的工具名与品牌词全部换成 "MCP A / MCP B"，让裁判只能对着标准答案判断"证据是否支持结论"。同样的思路也体现在负向检查的邻近窗口设计上：它不是判断"答案里有没有提到 TLS"，而是判断"有没有把 TLS 说成根因"。这两处都在防止同一件事——让分数反映调查质量，而不是措辞技巧或品牌光环。

## 我们学到了什么 {#what_we_learned}

构建一个能可靠提升 agent 表现的 MCP server，远不止"把对的工具加上"。你还得同时在好几个维度上把细节做对。

**工具描述与 schema 比看起来更重要。** 参数太少，或者参数描述含糊到可以被随意解读，agent 就无法按需要调整查询。例如一个只写着 "filter results" 的过滤参数，会迫使模型去猜语法和语义，于是它要么干脆不用，要么在多次调用之间用法不一致。反过来，参数太多则会看到更多幻觉和更低的一致性，因为模型有更多可以出错或混淆的空间。找到合适的表达力水平是一个持续校准的过程。

**响应设计是最重要的接口面。** 返回正确信息只是入场券。把好的 MCP 工具和优秀的 MCP 工具区分开的，是它们在边界情况下的行为。当返回的行太多时，工具应该给出提示，引导 agent 走一个更有针对性的查询。当发生错误时，它应该返回可执行的下一步，而不是一份裸堆栈。我们发现，当 agent 在第一次工具调用就撞上不清晰的错误时，它往往会在余下的调查中彻底放弃那个工具。

**速度会累积效应。** 如果一个工具返回太慢，agent 就不太愿意再调它。这在调查早期尤其明显——此时 agent 还在形成假设，一次缓慢的响应会打断节奏。生产级的查询性能直接塑造调查质量。

## 结果 {#results}

下面的结果对比了 ClickHouse MCP server（让 agent 通过 SQL 直接访问数据）与 ClickStack MCP server（提供专门为调查日志与 trace 打造的可观测性工具）。ClickStack 在全部五个场景上得分更高，截至写作时优势区间为 7 到 20 个百分点。下面的数字是合成的总分。自己跑一遍评测会得到丰富的数据点，让你可以从很多维度去剖析结果。

| Scenario | ClickStack MCP | ClickHouse SQL MCP | Delta |
| :---- | :---- | :---- | :---- |
| error-root-cause | 93% | 73% | +20pp |
| noisy-signals | 64% | 45% | +19pp |
| latency-spike | 60% | 43% | +17pp |
| segmented-regression | 75% | 60% | +15pp |
| service-health-check | 61% | 54% | +7pp |

这些结果由 Claude Opus 4.6 生成，每个场景下每个 MCP 各跑十次。重复每次评测可以降低某一次特别强或特别弱的运行带来的影响。满分意味着 agent 识别出了所有预期发现、避开了所有错误结论，并满足了 LLM 裁判评估的定性标准。

## 评测的下一步 {#whats_next_for_evals}

框架能用，但还有不少有意义的地要补。

最紧迫的优先级是把评测搬进 CI。这包括改善搭建时间、利用 ClickHouse Cloud 提供预灌数据的数据库以便在小机器上获得更快并发、把流程容器化，以及接上 GitHub Actions 让 MCP 一变更就自动跑评测。目前评测是一个刻意保留的手工步骤，但它应该成为一道门禁。

在流水线之外，我们希望扩大场景覆盖。当前五个场景聚焦 trace 与日志调查，这是 SRE 的核心工作流。但 ClickStack 的范围更广，dashboard 生成质量、告警成功率、指标调查各自都值得有自己的场景。框架在设计上已经能容纳它们，所以把它们做出来就是下一步。

我们的目标是做出这样一个版本的 `hdx-evals`：对 ClickStack MCP 的每一处有意义的变更——无论是新增工具、参数改名，还是改动响应 schema——在发布前都要过一遍可复现的基准测试。我们希望评测成为开发工作流的一等公民，而不是事后补的东西。

## 结论 {#conclusion}

随着可观测性越来越由 agent 驱动，我们为 agent 发布的工具就成了生产事故处理路径的一部分。像这条路径上的其他任何东西一样，它们的质量必须可度量。我们在 Open House 分享的数字不是一次性的结果，而是一个我们会反复运行的框架的产出——跑在确定性数据上，并且做了盲化，让分数反映调查质量而不是由哪个工具产出。

这正是我们能有信心地改进 ClickStack MCP 的原因。每新增一个工具、每改动一处 schema、每微调一次响应，我们都能在它到达用户之前，把它与上一版、与裸 SQL 基线做对比测量。

我们把 `hdx-evals` 开源了，让其他人也能这么做。如果你正在为可观测性构建 MCP 工具，或者为任何 agent 一致性很重要的场景构建工具，框架、场景和评分流水线都在 [github.com/hyperdxio/hyperdx/tree/main/packages/hdx-eval](https://github.com/hyperdxio/hyperdx/tree/main/packages/hdx-eval)。我们很乐意看到社区贡献新的场景、评分改进和代码。

---

## 立即上手

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1437-get-started-today-sign-up&utm_blogctaid=1437)

---

## 总结

- **"更好的工具"必须能被量化**：ClickStack MCP 在五个场景上稳定领先 7–20pp，且随场景难度变化——越需要跨日志与 trace 跳转的场景（`error-root-cause`、`noisy-signals`）优势越大，越接近常规状态检查的场景（`service-health-check`）优势越小，这个梯度本身就是结论。
- **可复现是前提而非修饰**：确定性 seed + 固定锚点时间 + 结构克隆生产表，三者缺一不可。只做"跑两次比一比"，噪声会盖过真实差异。
- **负向检查决定基准的上限**：只奖励"说对根因"，agent 就会学会把候选答案全列一遍；必须先判"有没有把干扰项说成根因"，才能测出真正的隔离能力。
- **盲化裁判 + 过滤基础设施错误**：把品牌词换掉防止裁判偏袒，把 503 / 限流 / TCP 失败从惩罚里剔除防止运气影响分数——两处都是为了让分数只反映 agent 自身表现。
- **agent 的行为风险要用沙箱而非提示词解决**：早期发现 agent 主动去文件系统里找标准答案，最终靠"每次运行独立临时目录 + 无仓库根 + 无历史运行"根除，这类问题写进 prompt 是防不住的。
- **工具的三个非显性质量维度**：参数表达力（太少靠猜、太多靠蒙）、边界行为（行太多要给引导、报错要给下一步）、响应速度（慢一次就少被再调一次）。这三项比"功能是否齐全"更影响最终得分。
