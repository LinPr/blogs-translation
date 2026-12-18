# 用 Boundary 和 ClickHouse 给 LLM 工作流补上工程结构

> 原文标题：Bringing structure to LLM workflows with Boundary and ClickHouse
> 原文链接：https://clickhouse.com/blog/bringing-structure-to-llm-workflows-with-boundary-and-clickhouse
> 发布日期：2025-05-14

---

## 核心要点

- Boundary 创始人兼 CEO Vaibhav Gupta 的起点是一个反差：API 有 **5%** 的失败率，工程师会放下手里一切去修；LLM 以同样比例失败，大家却耸肩说「可以接受」，AI 应用因此常常看起来像个笑话。
- Boundary 的解法是 [BAML](https://github.com/BoundaryML/baml)：一门为 LLM 专门设计的语言，把 prompt 定义成带类型签名的函数，输入、输出、schema 全部显式声明，可测试、可版本化、可调试。
- BAML 的 parser 专门处理脏输出——多余的废话、尾逗号、缺失的引号、位置奇怪的换行，只要意图还在就能强转成合法数据结构，于是可以用更弱、更快、更便宜的模型并放心上线。
- 每次 BAML 函数调用连同输入、输出、类型和 prompt 版本都会自动写入 ClickHouse，形成完整的、可查询的生产行为历史：哪些输出没过 schema 校验、什么时候 prompt 实现变了但函数签名没变，都能按类型筛出来。
- 2025 年 3 月的西雅图 ClickHouse meetup 上，Boundary 团队演示了这条从执行追踪到类型级监控的闭环：数据经 ClickHouse 进 UI，悬停某个函数就能看到按版本分组的完整输入/输出类型，官方称「没有别的工具能给你这个」。
- 整套流程把「prompt 工程」变回工程：类型、测试、真实生产样本反哺测试集，开发、测试、上线都在同一个环境里完成。

## 导读

这是一篇产品与工程理念的访谈式短文：Boundary 认为 LLM 应用不可靠的根因不是模型能力，而是我们仍然把 prompt 当成一次性字符串来写。文章用「前端从 HTML 走到 React」做类比，讲清 BAML 想做的事——给 prompt 加类型、加测试、加热重载。后半段的关键在可观测性：BAML 把每次调用的输入、输出、类型和版本都落进 ClickHouse，让「哪次输出坏了、坏在哪个版本、为什么坏」变成一次 SQL 查询。读完你能看清一条相对完整的 LLM 生产闭环长什么样，以及为什么它需要一个分析型数据库在底下接着。

---

设想一下：如果某个 API 有 5% 的调用失败，大多数工程师会放下手头的一切先去修它。可当 LLM 以同样的比例失败时，我们往往耸耸肩，说这可以接受。

「这算什么？」[Boundary](https://www.boundaryml.com/) 创始人兼 CEO Vaibhav Gupta 说，「这不该被当成正常。我们不会那样造软件，也不能依赖那样的软件。AI 应用之所以很多时候像个笑话，就是因为我们是带着这种预期把它们造出来的。」

Boundary 是 [BAML](https://github.com/BoundaryML/baml) 背后的团队。BAML 是一门新的、有表达力的编程语言，为 LLM 工作流带来类型安全和工程纪律。它不把 prompt 当成用完就扔的字符串，而是让开发者把 prompt 定义为函数——有明确的输入和输出——从而能稳定地从杂乱的模型输出里抽取结构化数据。

在 [2025 年 3 月的西雅图 ClickHouse meetup](https://www.youtube.com/watch?v=DV-zkQUvuPc) 上，Boundary 团队展示了他们如何把这种结构与可靠性扩展到整条 LLM 工作流上，并用 ClickHouse 作为分析底座，从执行追踪一直做到类型级监控。

## 网页开发的既视感

早年间，做网页开发意味着和字符串较劲。模板很脆，状态管理一团乱，想做动态组件又不弄坏别的地方几乎不可能。就连「让一个计数器保持同步」这种基础任务，也要写样板代码、小心翼翼地打补丁。最后 React 出现了，带来了 Vaibhav 所说的「工程严谨性」。但在很长一段时间里，网页开发更像是实验，而不是工程。

![boundary1.png](https://cms.clickhouse-dev.com:1337/uploads/boundary1_5cdab09b1c.png)

今天用 LLM 的感觉，诡异得很像当年。在大多数 LLM 工作流里，prompt 仍然只是纯文本字符串。开发者靠反复试错去诱导出想要的输出，几乎看不见「为什么这次行、那次不行」。改掉 prompt 的某一个地方，「下游的一切就突然崩了」，Vaibhav 说。没法测试，没法做类型检查，也没法保证一致性。

一旦出问题，开发者只能眯着眼盯着一坨格式错误的 JSON 或者缺失的字段，搞不清是模型的锅还是别的地方坏了。「上下文管理真的很难，迭代又慢，」Vaibhav 说。每发布一个新模型，基线就被重置一次。没有组件，没有热重载，没有工程严谨性。

「我们真正想要的，是能像写英语一样表达想法，同时仍然保持代码的结构，」Vaibhav 说。「因为代码是美的。HTML 是英语，React 是代码。我们想把这种东西以某种方式带进 agent 的世界。」

## 把工程重新塞回 prompt 工程

![BAML 调用如何变成可观测的 prompt 历史：每次函数调用连同输入、输出、类型与 prompt 版本一起落库](/images/posts/clickhouse/blog-0123-bringing-structure-to-llm-workflows-with-boundary-and-clickhouse/01-flow.svg)


Boundary 对这片混乱的答案是 BAML——一门专为与 LLM 打交道而设计的编程语言。开发者不再写不透明的字符串然后祈祷，而是把 prompt 定义成带类型的函数，输入、输出、schema 都清清楚楚。每个行为都可以像其他代码一样被测试、版本化、调试。

「你写一个函数，选一个模型，定义期望的输出，写测试用例，」Vaibhav 解释。「当你改 prompt、改输入、改类型时，结果会实时更新。这就像一个给 LLM 用的热重载循环。」

![boundary2.png](https://cms.clickhouse-dev.com:1337/uploads/boundary2_769e5d7e46.png)

BAML 的 parser 天生为了处理杂乱输出而生。模型开始胡说？尾逗号？引号丢了？换行出现在奇怪的位置？只要意图还在，它就能把输出强制转成有效的数据结构。这意味着开发者可以放心地从更弱、更快、更便宜的模型里稳定抽取结构化数据，并且敢上线。

[观看演示视频一](https://www.youtube.com/watch?v=SipWSQakBuM)

因为每个函数都是用代码定义的，同一套 BAML prompt 可以跨环境、跨语言使用——Python、TypeScript、Rust——全都带自动补全和类型安全。改一个 schema，你应用里的类型就自动更新。再也不会有脆弱的 prompt 字符串埋在生产线深处。

[观看演示视频二](https://www.youtube.com/watch?v=Mp-e1fLZf2k)

「BAML 的意义，」Vaibhav 说，「不只是帮你构建和测试 pipeline，而是让你一行代码都不跑就能闭环。」换句话说，BAML 把 prompt 工程变成了真正的工程——有结构、可测试、可上生产。

![boundary3.png](https://cms.clickhouse-dev.com:1337/uploads/boundary3_52e71a2726.png)

## 用 ClickHouse 让 LLM 可观测

当然，写出更好的 prompt 只是挑战的一部分。要可靠地上线和维护 LLM 应用，开发者需要看清生产环境里在跑什么：哪些 prompt 还在用、表现如何、随时间发生了什么变化。

这正是 ClickHouse 的位置。在[西雅图 meetup](https://www.youtube.com/watch?v=DV-zkQUvuPc) 上，Boundary 团队展示了每一次 BAML 函数调用——连同它的输入、输出、类型和 prompt 版本——都会自动记录并写入 ClickHouse。由此得到一份完整的、可查询的生产 prompt 行为史。

想看哪些输出没通过 schema 校验？按类型过滤。想知道某个 prompt 的实现什么时候变了、但函数签名没变？ClickHouse 也能给你看。因为整个系统在设计上就是 schema-aware 的，开发者可以在规模化场景下切片和分析结构化输出。「它让我们能写出非常非常快的查询，」Vaibhav 说。

这种可见性一直延伸到前端。「我们把所有这些数据经 ClickHouse 送进 UI，」Boundary 软件工程师 Chris Watts 解释。「你可以把鼠标悬在某个函数上，看到完整的输入/输出类型，并按版本分组。没有别的工具能给你这个。」

![boundary4.png](https://cms.clickhouse-dev.com:1337/uploads/boundary4_ca845fc80f.png)

而当某个模型在生产中把一件事做对了，开发者可以把这次输出提升为测试用例，纳入版本控制，用真实样本扩大覆盖率。因为 BAML 理解结构，反馈回路始终很快——更新、测试、部署 prompt 都在同一个环境里完成。

> 💡 **译注**：为什么这里必须把「类型」一起落库，而不是只存一份原始日志？因为 LLM 的问题往往不是「报错」，而是「没报错但字段错了」——返回的 JSON 语法合法、schema 不合法。只存文本，你事后只能靠人肉比对；把 BAML 的类型和 prompt 版本作为结构化列写进 ClickHouse，问题就变成「按 type 过滤 + 按 version 分组」这种一行 SQL 的事。分析型数据库在这里的价值不在于「能存日志」，而在于能在几十亿行里按类型、版本、时间做低延迟切片，把「猜」换成「查」。

## 对 AI 工程师的真实影响

开发与生产之间的这条紧环，已经在改变团队的工作方式。有了 BAML 和 ClickHouse，开发者不必再把时间浪费在乱跑的引号或格式错误的 JSON 上，不必猜某个 prompt 为什么失败，也不必为了「格式对」而硬绑着重量级模型。

「每次和 BAML 用户聊，他们都会惊讶于自己省了多少时间和精力，」Boundary 软件工程师 Sam Lijin 说。「他们不再操心胶水代码，开始专注真正要解决的业务问题。」

Boundary 起步于一个大胆的想法：如果 prompt 工程能像真正的软件开发那样工作——有类型、有测试、有开发者真正信任的工具——会怎么样？

用 BAML，他们把这套东西造了出来；用 ClickHouse，他们加上了规模化运行所需的可观测性与性能。现在，从第一个 prompt 到生产部署，开发者可以用明确的类型、测试覆盖和实时可观测性来构建 LLM 工作流。

「我们怎么才能走出把 prompting 当猜谜的阶段，」Vaibhav 问，「开始把它当作真正的编程，让我们构建的 pipeline 不只在代码里可靠，在数据上也可靠？那就是 BAML。而这一切只有配上 ClickHouse 才可能。」

想看看 ClickHouse 如何支撑你的 AI 工作流、改造你的数据运营，[可以免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

## 总结

- 问题的定位：LLM 应用的不可靠，很大程度是工程方式的欠债——prompt 是字符串、没有类型、没有测试，5% 的失败率被习惯性容忍。
- BAML 的切入点：把 prompt 变成带类型的函数，用 parser 兜住脏输出，把「格式对不对」从模型能力的责任转成语言层的责任，于是可以降到便宜模型上。
- 可观测性是闭环的另一半：每次调用连同输入、输出、类型、prompt 版本进 ClickHouse，让「哪个版本、哪类输出、什么时候坏」成为可查询的事实，而不是事后猜测。
- 真正被省掉的是胶水代码和调试时间：生产中的成功样本还能反哺成测试用例，覆盖率随线上流量自然增长。
- 适用边界：这套方法依赖「输出结构可以先验声明」；对于开放式生成、没有明确 schema 的场景，BAML 的类型系统能提供的帮助有限。
