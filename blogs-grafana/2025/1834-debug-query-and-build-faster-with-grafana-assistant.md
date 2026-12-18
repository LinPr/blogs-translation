# 用 AI 更快地调试、查询与构建：我们在 Grafana Labs 如何使用 Grafana Assistant

> 原文标题：Debug, query, and build faster with AI: How we use Grafana Assistant at Grafana Labs
> 原文链接：https://grafana.com/blog/debug-query-and-build-faster-with-grafana-assistant/
> 发布日期：2025-09-11

---


## 核心要点

- public preview 发布给 Grafana Cloud，而我们很兴奋地看到客户们已经把它变成了日常可观测性工作流的一部分
- Assistant 能通过建议正确的前进路径来省下时间
- 你提供的细节越多，结果就越有用
- Assistant 通过处理批量编辑 query 或 panel 这类任务让它变简单，既省时间又减少重复劳动
- 在你明知数据存在、却想不起该用哪个查询或哪些 label 名时省下时间

## 导读

我们最近把 [Grafana Assistant 作为 public preview 发布](https://grafana.com/blog/2025/07/16/grafana-assistant-your-ai-powered-observability-companion/?pg=debug-query-and-build-faster-with-grafana-assistant&plcmt=in-text)给 Grafana Cloud，而我们很兴奋地看到客户们已经把它变成了日常可观测性工作流的一部分。（全文分 6 个小节展开。）

---

与此同时，Assistant 正在成为 Grafana Labs 内部开发者的首选伙伴——无论他们是在处理 on-call 问题、帮助客户，还是努力回忆那些棘手的 PromQL 语法。我们的开发者很喜欢它如何自然地融入既有工作流，帮他们省时间、减少摩擦。出于透明的精神，我们想给你看看幕后，分享他们是如何最大化利用这个集成式 chat agent 的。

具体来说，你会读到一些来自真实场景的评价，讲的是 Assistant 如何：

- 在你明知数据存在、却想不起该用哪个查询或哪些 label 名时省下时间
- 简化那些你记不全的查询的编写
- 用大白话解释难以理解的日志
- 加速新用户的上手
- 让创建或编辑 dashboard 更快更容易

## 找到你确信存在的信息

有时最难的一步不是运行查询，而是知道该运行哪个查询。当你确信数据一定在*某个地方*、却想不起怎么取到它时，这一点尤其明显。

Assistant 能通过建议正确的前进路径来省下时间。为了让它的答案更准确，附上重要的上下文会很有帮助，比如：

- 你正在使用的 data source
- 你在意的 metrics 或 labels
- 你想应用的任何特定过滤条件

你提供的细节越多，结果就越有用。

> *「随着 Grafana Labs 的规模扩大，要记住各 data source 里所有的 metrics 和 label 变得越来越难。我确信我需要的数据在日志里，但完全不知道该怎么写查询。我想找到某个区域里运行某个特定 Grafana 版本的客户，但卡在了怎么做到这里。Grafana Assistant 在几秒钟内给了我需要的解释，省下我至少 30 分钟。它把一个让人沮丧的问题变成了我能快速解决的事，也不用去打扰同事。」*
>
> —— Sarah Zinger，Grafana Core Services Staff Software Engineer

> *「我在帮一个用户估算 Pyroscope 部署的规模，需要知道我们生产 bucket 用了多少 S3 存储。我知道这个数据一定存在于我们的 metrics 或 logs somewhere，但无论是用 Grafana 还是 AWS CLI，找它都要花时间。最后一次尝试时我问了 Assistant，结果它成了。它立刻给了我那个数字，省了我大约一小时的翻找。最棒的是，无论我在 Grafana 里走到哪儿，它都一直在那儿。」*
>
> —— Bryan Huhta，Grafana Pyroscope Senior Software Engineer

**要点：** 当你确信数据在那儿、只是不知道怎么取到时，Assistant 能在几秒内搭起那座桥。

![一个 Grafana dashboard 界面，展示针对 dev 集群上 Prometheus 数据的查询，折线图显示按 slug 划分的请求活动。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1165%2Ff74128499f%2Ffind-query-slugs-prometheus.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

## 用大白话解释 logs、traces 与 profiles

on call 的时候，每一分钟都很重要。logs、profiles 与 traces 这类遥测信号里往往就藏着答案，但解读它们可能很慢——而且让人不知所措。现在所有这些信号都自带「Analyze in Assistant」或「Explain this log line」选项，直接在可视化上就能用，让你能直接与它们交互，而不是在原始数据里翻找。

Assistant 把错误与性能数据拆解成大白话，并直接指向关键之处，从而加速这个过程。

> *「这件事有点好笑，因为 Assistant 实际帮我调试的是 Assistant 后端服务自身的问题。我们收到一条请求错误骤增的告警，于是开始排查。关键时刻出现在我们查看后端服务的一些 trace，并用了「Analyze this trace」。Assistant 没有让我们自己去拼凑 spans 与耗时，而是把整个 trace 翻译成了大白话，标出了时间正在哪里流失，甚至把这些数据与我们在 metrics 中看到的其它延迟尖峰关联起来。这很快把我们指向了根因：一个新发布的功能消耗了前所未有的资源，导致我们的数据库把连接、内存与 CPU 都耗尽了。」*
>
> —— Sven Großmann，Grafana Assistant Staff Software Engineer

**要点：** Assistant 让 traces 与 spans 更容易理解，帮你从告警到根因走得更快。

![Grafana Cloud UI 截图，展示一次 HTTP POST 操作带图表的性能分析、指标与总结。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x917%2F6e72ff7479%2Ftrace-analysis.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

> *「on call 时，我在日志里撞上一个晦涩的错误，它提到一个 invalid UUID，却没给出任何真正的上下文。我没有去硬啃原始输出，而是用了「Explain this log line」——它就在日志行的菜单下拉里。Assistant 精确指出了带无效值的那个字段，解释了它为什么导致错误，并建议了怎么修。本来可能要花很久手工调试的事，变成了一次快速解决。」*
>
> —— Ivana Huckova，Grafana Data Sources Senior Software Engineer（本文合著者）

**要点：** Assistant 用大白话帮你理解错误，让你不用再盯着令人困惑的日志发呆。

## 创建与编辑 dashboard

构建与维护 dashboard 可能是在 Grafana 里最耗时的部分之一。Assistant 通过处理批量编辑 query 或 panel 这类任务让它变简单，既省时间又减少重复劳动。

> *「我用 Assistant 最有帮助的一次，是需要更新一个跟踪我正在做的新功能使用情况的 dashboard。我想改掉所有 panel 里用于高亮采用率的阈值，但没有一个个手工编辑，而是直接描述了这次改动。Assistant 帮我生成了这些更新，把一个通常要几分钟繁琐工作的事变成了几乎瞬间完成。」*
>
> —— Piotr Jamróz，Observability Traces and Profiling Staff Software Engineer

![一个含多个数据 panel 的 Grafana dashboard，用绿、黄、红三色显示百分比。右侧是与助手的对话，含用户反馈。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1012%2F1b852a112c%2Ffeature-tracking.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

> *「我们内部用很多 SQL 表来看使用数据。Grafana Assistant 帮我快速筛这些表、找到我感兴趣的内容，还帮我起手写查询来搭 panel。采用率、留存、churn 以及其它业务 KPI，用 assistant 一句话就能拿到。」*
>
> —— Maurice Rochau，Grafana AI Senior Product Manager（本文合著者）

**要点：** Grafana Assistant 帮你自动化繁琐的 dashboard 工作，好让你专注于其它事情。

## 更快地把问题变成查询

无论你是新手还是老手，都容易忘掉精确的查询语法，或者在工具之间转换做法时卡住。Assistant 在这两种情况下都能帮上忙——在需要的时候给出正确的语法、并把最佳实践摆出来。

![分屏显示：左侧是带 PromQL 代码的编辑器，右侧是文档，含语法说明。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x958%2F66c16562f5%2Fsyntax-question-answer.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

> *「我经常用 Assistant 求助查询，尤其是那些我永远记不住的 PromQL 语法，比如 `label_replace` 或 `group_left`。与其去翻文档，我只需描述我想要什么，就能在我写查询的地方直接拿到正确的查询。例如我用它把状态码按首位数字用 `label_replace` 分组；还有一次用 `group_left` 做指标 join，从 info metric 里拉 label。它内建在 Grafana 里，意味着我写查询时从不会中断心流。」*
>
> —— Dafydd Thomas，Grafana Core Services Staff Software Engineer

> *「作为 solutions engineer，我们经常和客户一起研究从一家可观测性厂商迁移到另一家会是什么样。考虑到外面工具如此之多，这始终是件有挑战的事。过去这通常意味着依赖我自己的经验，或者把领域专家拉进来。例如，我曾经在 Slack 上问怎么在 Loki 里搜索所有日志行，虽然最终得到了不错的答案，但很花时间，而且不可扩展。有了 Assistant，我能立刻拿到同样的答案，甚至在客户规划从他们的厂商迁移到 Grafana Cloud Logs 时直接问最佳实践。它不只是语法翻译，它把对话引向推荐做法，这让与客户的讨论有价值得多。」*
>
> —— David Tupper，Associate Solutions Engineer

**要点：** Assistant 帮助回答问题——不管问题是什么，只要数据在那儿。

## 更容易上手 Grafana

学习一个新平台可能让人不知所措。有新概念要理解，有陌生的工具要配置。Assistant 让上手变得交互式且有上下文：你可以直接就自己的设置提问，它会一步步带你走过真实的工作流。

> *「作为 Grafana 的新人，Assistant 让起步顺畅、高效得多。**我不必花几个小时读文档、或者向队友问基础问题，而是可以直接向 Assistant 询问我的设置。**例如在为我家服务器的 Nextcloud 实例创建 dashboard 时，它带我走过了查询语法与 panel 配置。本来要花我几个小时试错的事，在很短的时间里就完成了。」*
>
> —— Kevin Adams，Grafana Assistant Senior Software Engineer

**要点：** 对新员工或新用户而言，Assistant 把上手的体验从「压倒性」变成「赋能」。如果你想深入这个话题，可以看我们的深度文章：[用 assistant 帮你的团队更快上手 Grafana Cloud](https://grafana.com/blog/2025/08/14/ai-for-grafana-onboarding-get-your-teams-started-quicker-with-grafana-assistant/?pg=debug-query-and-build-faster-with-grafana-assistant&plcmt=in-text)。

## 今天就开始使用 Assistant

Grafana Assistant 的使命是放大知识。开发者驱动整个过程，但有 Assistant 在身边，他们会少花时间卡住、多花时间解决问题。

下次你在调试、在写一个棘手的查询、或者在摸索一个新工作流时，让 Assistant 帮把手。Grafana Assistant 目前处于 **public preview**，在每个 Grafana Cloud 实例中都可用。你不需要额外安装任何东西——只要登录 Grafana Cloud，找那个 pulsar 图标。你会发现 Assistant 已经在你的 dashboard、Explore 等地方待命。

如果你还没试过 Grafana Cloud，今天就可以[注册一个永久免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)，立刻开始用 Grafana Assistant 探索。

想了解更多关于 Grafana Cloud AI 的信息，包括 Assistant 与其它 AI 能力的常见问题，请看我们的 [AI observability](https://grafana.com/products/cloud/ai-observability?pg=the-year-in-ai-at-grafana-labs&plcmt=in-text) 页面。

---

下图把文中七位开发者描述的用法，按「卡在哪一环」归了类：

```
        开发者在某一环卡住                      Assistant 介入点
 ┌─────────────────────────────┐      ┌─────────────────────────────┐
 │ ① 知道数据存在，不知怎么查     │─────▶│ 描述需求 → 给出查询路径        │
 │   (记不住 metrics/label 名)  │      │ (Sarah / Bryan)             │
 └─────────────────────────────┘      └─────────────────────────────┘
 ┌─────────────────────────────┐      ┌─────────────────────────────┐
 │ ② 不会写语法                  │─────▶│ 就地生成正确语法 + 用法示例    │
 │   (label_replace/group_left)│      │ (Dafydd / David)            │
 └─────────────────────────────┘      └─────────────────────────────┘
 ┌─────────────────────────────┐      ┌─────────────────────────────┐
 │ ③ 信号看不懂                  │─────▶│ 翻译成大白话 + 指向根因        │
 │   (trace 一堆 span / 怪日志)  │      │ (Sven / Ivana)              │
 └─────────────────────────────┘      └─────────────────────────────┘
 ┌─────────────────────────────┐      ┌─────────────────────────────┐
 │ ④ 重复劳动                    │─────▶│ 批量改写（描述改动即可）        │
 │   (N 个 panel 改同一阈值)     │      │ (Piotr / Maurice)           │
 └─────────────────────────────┘      └─────────────────────────────┘
 ┌─────────────────────────────┐      ┌─────────────────────────────┐
 │ ⑤ 不会用平台                  │─────▶│ 结合「你的设置」逐步引导       │
 │   (新人 + 陌生概念)           │      │ (Kevin)                     │
 └─────────────────────────────┘      └─────────────────────────────┘

 共同特征：卡点都在「已有上下文、但表达不出来」的地方，
           而不是「需要凭空创造知识」的地方。
```

注意最后一条：这些用例的共同点是**把已知的东西转述出来**，而不是**发明新的知识**——这也解释了为什么 Assistant 在这些场景下表现好。

> 💡 **译注**：**这篇「客户案例式」文章其实藏着一个很值得提炼的技术判断：LLM 辅助工具在可观测性领域最先跑通的价值，全部集中在「知识的检索与转述」，而不是「推理与判断」**。看这七条用例的分布就清楚了：找查询（你知道数据在哪、不知道怎么写）、写语法（你知道要什么、不记得 `group_left` 怎么拼）、解释日志（数据就在眼前、看不懂它的意思）、批量改阈值（你知道改成什么、懒得点 N 次）、新手引导（文档存在、不知道从哪读）。**这五类事情有一个共同结构：答案已经以某种形式存在于系统里**（在 label 里、在语法文档里、在 trace 的时间分布里、在你脑子里），**缺的只是"把手"**。**这跟"帮我判断这个服务要不要扩容"是完全不同的问题**——后者需要业务判断和外部信息。**对你的实践含义是：评估一个 AI 可观测性助手时，先测它能不能做好这五类"转述型任务"**（这几乎必然能做好，且收益立竿见影），**再谨慎地看它在"判断型任务"上的表现**。**把这两类混在一起评估，会让你对工具的能力产生错误预期**。

> 💡 **译注**：**Sven Großmann 那段「Assistant 帮我调试 Assistant 自身的后端问题」是全文信息量最大的一条，值得拆开看**。注意他描述的关键动作不是"给答案"，而是三件具体的事：**（1）把 trace 翻译成大白话**（谁调用了谁、花了多久）；**（2）标出时间在哪里流失**（这需要理解 span 的嵌套结构与时序，是把原始 span 数据变成了"哪里慢"的判断）；**（3）把 trace 数据与 metrics 中的其它延迟尖峰关联起来**（跨信号关联）。**第（3）点才是真正有价值的一步**。因为**单个 trace 只能告诉你"这一次请求慢"，而"这次慢"和"metrics 里 14:00 那个尖峰"是否同源，需要有人去做这个连接**。**文中最后定位到的根因是「一个新发布的功能消耗了前所未有的资源，导致数据库耗尽连接、内存与 CPU」**——注意这个根因的表述方式很有代表性：**它不是"某一行代码有 bug"，而是"资源耗尽导致的连锁反应"**。**这类故障恰恰是最难靠人肉读 trace 找到的**，因为**表面上看起来慢的地方（比如某个 API）和真正的原因（数据库连接池打满）在调用链上可能隔了好几层**。**实践提醒**：AI 帮你关联跨信号的数据是好事，但**告警触发后的第一件事仍然应该是确认"最近有没有发布"**——这个案例里根因就是一次新功能发布，而这是任何自动化工具都不会替你想到的（因为它不知道你的部署记录，除非你把它接进去了）。

> 💡 **译注**：**「Explain this log line」这个功能入口的位置（日志行菜单下拉）比功能本身更值得注意，它代表了一种设计取向：AI 能力的「最小可及距离」**。注意 Ivana 的描述：她不是"打开一个 chat 页面、把日志复制进去、粘贴、然后问"，而是**在日志行上直接用了菜单里的一个选项**。**这个差别在事故处理时是决定性的**。因为 **on-call 时的注意力是极度稀缺的资源**：任何一次"切换上下文"（打开新 tab、复制粘贴、重新描述问题）都会打断排查的连贯性，而且**复制粘贴的瞬间你可能会丢失"哪一行是哪一行"的上下文**（尤其是在查看大段日志时）。**"就地（in-place）"这个设计把 AI 从"另一个要去访问的工具"变成了"当前视图上的一个动作"**，这把调用成本从"几十秒 + 一次分心"降到了"一次点击"。**这个原则可以推广到所有工具设计**：**当某个辅助能力需要用户离开当前工作对象才能使用时，它的实际使用率会大幅下降**，无论它多有用。**文中后面提到的「Analyze in Assistant」「Analyze this trace」都是同一个思路**——**AI 入口必须长在数据旁边，而不是长在导航栏里**。

> 💡 **译注**：**Piotr 那条「改所有 panel 的阈值」的用例，揭示了一个容易被低估的 AI 应用方向：不是"生成内容"，而是"执行批量修改"**。注意他的描述：「我想改掉所有 panel 里用于高亮采用率的阈值，但没有一个个手工编辑，而是直接描述了这次改动」。**这件事的技术难点其实不在"理解需求"，而在"定位所有需要改的地方并保持结构正确"**。一个 dashboard 的 JSON 里，阈值可能出现在十几个 panel 里，每个 panel 的 field config 结构略有不同，**手工改容易漏、容易改错、也容易把某个 panel 的其它配置搞乱**。**而"描述一次意图、由工具批量应用"的做法，把这类工作的成本从 O(N) 降到 O(1)**。**这个模式的价值在于它适用于大量"配置类"的重复劳动**：改一批告警的阈值、给一批 panel 加同样的 unit、把一批查询里的某个 label 换掉。**不过这里必须提醒一个风险，文中没有强调但很重要**：**批量修改是不可逆的，如果改错了，你面对的是"全站 dashboard 一起错"**。**实践上应该先在一个 dashboard 上验证，确认效果后再批量应用**；**如果 dashboard 是用 Git Sync 或 Terraform 管理的，那修改应当回到代码里去做**（否则下次 apply 会覆盖掉 AI 的改动）。**"AI 批量改配置"和"IaC"是两套互斥的所有权模型，选一个，不要混用**。

> 💡 **译注**：**关于发布状态，有两个必须看清的信息点：Assistant 是 public preview，且只对 Grafana Cloud 可用**。文中的原文是「currently in public preview and is available in every Grafana Cloud instance」。**这两条限制合在一起意味着：自建（self-managed）Grafana 用不了它**。**这不是一个可以忽略的细节**，因为 Assistant 是一个需要与 Grafana 后端深度集成的服务（要能读你的 data source 元数据、要能执行查询、要能修改 dashboard），**这类能力在自建环境里涉及大量权限与数据出域的顾虑**，所以 Grafana 先只在自家托管环境里提供。**对企业的实际影响**：**如果你的组织有"遥测数据不得出网"的合规要求，那这个功能本质上不可用**——即使未来支持自建，让 AI 读到你的 metrics/label/dashboard 内容本身就是一个需要评审的数据流向问题。**另外 「public preview」也是个重要的状态标记**：它意味着功能可能变化、可能有 bug、SLA 不保证。**用在日常效率提升上可以，用在关键告警链路上要谨慎**。**顺便一个实用观察**：文中说"不需要额外安装，找那个 pulsar 图标"——**这提示了一个常见困惑，即很多用户升级后找不到新功能**。Grafana 的功能入口常常藏在图标或二级菜单里，找不到时先看版本号是否满足、再看是否需要组织级开关。

---

## 总结

**关键结论**

- public preview 发布给 Grafana Cloud，而我们很兴奋地看到客户们已经把它变成了日常可观测性工作流的一部分
- Assistant 能通过建议正确的前进路径来省下时间
- 你提供的细节越多，结果就越有用

**行文脉络**

- 找到你确信存在的信息
- 用大白话解释 logs、traces 与 profiles
- 创建与编辑 dashboard
- 更快地把问题变成查询
- 更容易上手 Grafana
- 今天就开始使用 Assistant

*（本段由正文结构与核心要点自动整理。）*
