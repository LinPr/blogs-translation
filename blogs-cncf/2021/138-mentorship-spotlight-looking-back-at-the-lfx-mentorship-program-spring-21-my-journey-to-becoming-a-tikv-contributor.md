# 导师计划聚焦：回顾 LFX Mentorship 2021 春季班——我成为 TiKV 贡献者的历程

> 原文标题：Mentorship Spotlight: Looking back at the LFX Mentorship Program Spring ’21: My journey to becoming a TiKV contributor
> 原文链接：https://www.cncf.io/blog/2021/07/26/mentorship-spotlight-looking-back-at-the-lfx-mentorship-program-spring-21-my-journey-to-becoming-a-tikv-contributor/
> 发布日期：2021-07-26
> 原文作者：Andreas Zimmerer

---

## 核心要点

- 作者在 LFX Mentorship 2021 春季班中为 TiKV 实现了「可插拔 coprocessor」框架，历时三个月，导师是 Andy Lok 与 Alex Chi。
- coprocessor 要解决的问题是「把计算下推到存储节点」：KV 接口只有 GET/PUT/DELETE，按谓词过滤会让客户端先拉全量数据，既浪费带宽也没用上存储节点的硬件。
- 传统 coprocessor 只提供一组预定义算子（filter、map、count、sum），而可插拔框架允许把任意程序编译成动态库下发到存储节点执行——这个思路源自 Google 为 BigTable 设计的内部框架，Apache HBase 后来也采用了。
- 申请环节本身就有筛选：TiKV 要求从给定任务列表里完成至少一个并提 PR，题目直接取自仓库的真实 issue，作者多做了几个，PR 都被合并进上游并部署到生产。
- 项目节奏是「首周对齐范围 → 共享文档拆任务 → GitHub roadmap issue 跟踪 → 每个 PR 逐个 review」，跨三个月的沟通主要走 Slack 与 GitHub issue。
- 作者收获的核心技能是动态库加载（dynamic library loading）、Rust 工程能力，以及数据库与分布式系统的理解；他的结论是申请不需要已有深厚背景，从小 issue 起步即可。

## 导读

这篇文章回答的是「一个普通研究生如何在三个月里真正进入一个生产级数据库项目的核心代码」。作者先讲动机：他喜欢数据库内部实现、想碰生产级系统、而且 TiKV 是 Rust 写的（`cargo test` 就能拉齐依赖，类型系统还能兜住他不熟的代码）。接着他用很大篇幅讲清 coprocessor 是什么、为什么需要「可插拔」版本，以及 Google BigTable 与 HBase 的先例。最后是流程细节：申请任务、Slack 频道、首周对齐、roadmap issue、逐个 PR review。读完你能拿到一份可复制的开源参与路径，以及一个具体的技术判断——为什么把任意代码下推到存储节点值得做，代价又在哪里。

---

我是德国慕尼黑工业大学（TUM）计算机系的研究生。今年春天（2021 年），我有幸在 LFX Mentorship Program 中，与导师 [Andy Lok](https://github.com/andylokandy) 和 [Alex Chi](https://github.com/skyzh) 一起，为 [TiKV](https://github.com/tikv/tikv) 贡献了新 coprocessor 框架的主要部分。

## 背景

在我申请 [LFX Mentorship Program](https://mentorship.lfx.linuxfoundation.org/) 之前，我只在空闲时间给各种开源项目做过一些小事，比如改进文档、修一些小问题等等。这些经历在申请 TiKV 时当然是加分项，但绝不是必需的！LFX Mentorship Program 是进入开源软件及其社区世界的完美起点 🙂

我经常听到其他同学说开源开发很难上手，有时是觉得自己不具备所需的技能或知识。你可能不熟悉项目里用到的所有技术，也可能觉得自己对项目的主要编程语言还不够熟练。但别怕：不要用不必要的借口把自己拦住，直接开始就好！给开源项目做贡献是学习新技术、提升编程能力的*绝佳*机会，因为你会得到别处很难获得的宝贵反馈。从报告 bug 或其他问题开始，从小处着手。如果你想挑战一下，可以问维护者能不能在他们的帮助下修某个 issue。然后提交你的第一个 PR，拿到反馈，打磨代码，最终你的代码会被合并！那种感觉非常棒，也许下一次你就会挑一个稍大一点的 issue。毕竟这是一段有趣的旅程，而不是一脚油门就到底的自驾。

总的来说，LFX Mentorship Program 是开始开源软件开发的最佳机会。

我第一次听说 LFX 项目是在 Twitter 上，TiKV 在那里发布了他们的 coprocessor 挑战。

> 🥳好消息！
> 🤗[#TiKV](https://twitter.com/hashtag/TiKV?src=hash&ref_src=twsrc%5Etfw) [#LFX](https://twitter.com/hashtag/LFX?src=hash&ref_src=twsrc%5Etfw) [#Mentorship](https://twitter.com/hashtag/Mentorship?src=hash&ref_src=twsrc%5Etfw) 项目的申请已开放！[@CloudNativeFdn](https://twitter.com/CloudNativeFdn?ref_src=twsrc%5Etfw)
> 👨‍💻 如果你在寻找 [#𝗢𝗽𝗲𝗻𝗦𝗼𝘂𝗿𝗰𝗲](https://twitter.com/hashtag/%F0%9D%97%A2%F0%9D%97%BD%F0%9D%97%B2%F0%9D%97%BB%F0%9D%97%A6%F0%9D%97%BC%F0%9D%98%82%F0%9D%97%BF%F0%9D%97%B0%F0%9D%97%B2?src=hash&ref_src=twsrc%5Etfw) 项目经验，并且熟悉 [#𝗥𝘂𝘀𝘁](https://twitter.com/hashtag/%F0%9D%97%A5%F0%9D%98%82%F0%9D%98%80%F0%9D%98%81?src=hash&ref_src=twsrc%5Etfw)，看看参与流程，在 𝗙𝗲𝗯 𝟭𝟮 之前申请！<https://t.co/cyLgTXfvBN> [pic.twitter.com/rzxFJfHBo5](https://t.co/rzxFJfHBo5)
>
> — TiKV (@tikvproject) [2021 年 2 月 3 日](https://twitter.com/tikvproject/status/1357043353360162817?ref_src=twsrc%5Etfw)

读到这条推文时我立刻被吸引住了，因为：

- 我*热爱*数据库内部实现！我几乎修了学校所有关于数据库系统设计与实现的课程，包括事务理论。
- 我从没有机会参与一个生产级数据库系统。
- 它是用 Rust 写的。这里有两点好处：我的 Rust 水平还算过得去；Rust 生态还有一个优势，通常不需要什么奇怪的配置，一个 `cargo test` 就能拉齐所有依赖。而且类型系统能保证你在碰不熟悉的代码时不会彻底搞砸。

要注意，虽然你需要通过 LFX 网站提交简历和求职信这类申请材料，但个别项目可能有自己额外的申请流程。最终是由项目导师决定录取谁，所以务必满足要求里的条件。

## 任务

我在这个项目里的任务是实现「TiKV 的可插拔 coprocessor」。申请时我并不太清楚「可插拔 coprocessor」到底长什么样。

但首先：TiKV 是什么？

根据[他们的 GitHub 仓库](https://mentorship.lfx.linuxfoundation.org/#projects)，「TiKV 是一个开源的、分布式的、支持事务的键值数据库」，由 [PingCAP](https://pingcap.com/) 开发。它用 Rust 编写，最初是为了给一个功能完整的数据库系统 [TiDB](https://github.com/pingcap/tidb) 充当存储层。

TiKV 是[云原生计算基金会](https://www.cncf.io/)（CNCF）的毕业项目。

那么，coprocessor 是什么，为什么需要它？

> 💡 **译注**：「下推」（push down）的本质是把计算搬到离数据更近的地方。判断一个系统该不该做下推，看两个量就够：一是被过滤掉的数据比例（选择性），二是存储节点是否有空闲 CPU。选择性低、网络又贵时，下推的收益可能还不如把全量数据拉回来——这也是为什么可插拔 coprocessor 的接口必须让插件自己决定「在哪一层停」，而不是无脑把所有算子都塞到存储端。

键值存储通常有非常简单的 API：`GET(key)`、`PUT(key, value)` 和 `DELETE(key)`。这个 API 很通用，效果也不错，在分布式场景下尤其如此。但现在假设你只想取回满足某个谓词的记录，你仍然需要把全部数据拉回来，再在自己的机器上过滤。这不好，因为：

- 它占用大量网络带宽；
- 它没有利用存储服务器上已有的硬件资源。

而由于 TiKV 被用作兼容 SQL 的数据库的存储层，这类操作非常常见。如果我们能把这些操作「下推」到存储节点，会聪明得多。这正是 coprocessor 能做到的：它提供一组定义好的算子（filter、mapping、count、sum 等），可以直接在存储服务器上执行，像一个简化的查询引擎。它甚至能做聚合，当然每个节点的结果最终还需要合并。这也正是 TiKV 和大多数其他数据库系统目前在做的事。

不过，我们想再往前走一步。几年前，Google 为 BigTable 提出了「可插拔 coprocessor」框架（见 [Jeff Dean 在 LADIS '09 的演讲，第 66–67 页](https://de.scribd.com/doc/21631448/Dean-Keynote-Ladis2009)）。它没有对用户开放，所以很遗憾你用不上，但他们在内部使用。思路是：你可以部署*任意*程序，直接运行在存储节点上！这能节省大量网络带宽，并利用存储节点已有的硬件资源。这意味着我们从「*一组固定的、可在存储节点执行的算子*」走到了「*任意代码*」。

{{< figure src="/images/posts/cncf/138-mentorship-spotlight-looking-back-at-the-lfx-mentorship-program-spring-21-my-journey-to-becoming-a-tikv-contributor/01-coprocessor-compare.svg" caption="两种 coprocessor 的边界：传统方案只下推预定义算子，可插拔框架把下推单元从算子换成任意插件，代价是插件拿到的数据访问权限要靠约定与审核来约束。" >}}

它长什么样？你先按数据库的某个接口开发一个「coprocessor」。这个 coprocessor 有直接的数据访问权限（所以你必须小心，别把事情搞砸）。然后你把「coprocessor 插件」部署到数据库里。激活之后，你就可以向 coprocessor 发请求；coprocessor 处理请求并返回你想要的结果。但由于我们面对的是一个*分布式*数据库，你只能拿到各个节点的结果，因此可能需要自己合并。

举例来说，你可以开发一个机器学习的 coprocessor，直接在数据库里做分布式训练。这会带来巨大的加速！

后来，[Apache HBase 也采用了这种方案](https://blogs.apache.org/hbase/entry/coprocessor_introduction)，现在同样支持为其开发自定义 coprocessor。

而现在，因为 LFX Mentorship Program，TiKV *也允许你开发自定义的 coprocessor 插件并部署到存储节点*！

## 流程与其他细节

如前所述，有些项目可能有自己的申请流程，TiKV 就是如此。对 TiKV，我需要从给定列表里完成一个任务，并用我的解法开一个 pull request。任务可以自己挑（完成一个即可）。但因为题目都不大而且挺有意思，我多做了一些。这对我的申请显然也有帮助。

导师们挑题目时非常用心，因为所有题目都与之后的 LFX 项目高度相关。这些任务是 TiKV 仓库里的真实 issue，对应的 PR 也确实被合并进上游、部署到了生产环境。所以项目还没开始，就已经产生了第一次有意义的贡献！

我还需要加入 [TiKV Slack](https://slack.tidb.io/invite?team=tikv-wg&channel=general)。导师们专门建了一个频道，申请人可以在那里求助：如何搭建开发环境、各项机制怎么工作，等等……大家非常帮忙，回复也很快。

申请截止几天后，我通过 Slack 收到一条非正式的私信，说导师们决定录取我。我当然超级开心！🎉

最开始，我和导师们开了一次欢迎通话，讨论项目的提纲和范围。在项目进行的三个月里，我们大部分沟通和讨论都通过 Slack 或 GitHub issue 完成。这对我和导师们都非常有效；据我所知，他们对我的工作也很满意。

第一周我们建了一份共享文档，参照新 coprocessor 对应的 RFC，把各项任务写得更细。我还在 GitHub 上开了一个 [roadmap issue](https://github.com/tikv/tikv/issues/9747)，方便跟踪哪些任务已完成、哪些还没做。从那个 roadmap issue 可以看到，这个项目涉及开很多 PR，每个都被仔细 review 过。

总的来说，我学到了很多关于动态库加载（dynamic library loading）的知识，提升了 Rust 编程能力，也加深了对数据库和分布式系统的理解。这一切都要感谢我那些既有启发性又乐于助人的导师 [Andy Lok](https://github.com/andylokandy) 和 [Alex Chi](https://github.com/skyzh)！

总之，我强烈推荐大家参与 LFX Mentorship Program 和 TiKV！

哦，还有最棒的一点：**为出色的开源项目做贡献、成为社区的一部分，这种感觉真的很好！**

---

## 总结

- **申请前的准备可以很轻**：作者当时只有零散的文档与小修复贡献，真正起作用的是 TiKV 自设的「完成一个真实 issue 并提 PR」环节——题目直接来源于仓库，做出来就是可验证的产出。
- **「可插拔」的技术含义要说准**：coprocessor 不是缓存或代理，而是把计算搬到了数据所在的节点；可插拔版本把下推单元从固定算子集换成任意动态库，因此收益是带宽与硬件利用率，代价是插件直接持有数据访问权限。
- **distributed 的后果要自己承担**：插件在每个存储节点上独立执行，只返回本节点结果，全局聚合必须由调用方完成——这一点在写插件接口时就决定了它的能力上限。
- **流程上的可复制经验**：加入项目 Slack、首周与导师对齐范围并用共享文档拆任务、开一个 roadmap issue 跟踪进度、每个 PR 单独 review。这套做法让三个月的远程协作保持了节奏。
- **最容易踩的坑是「等准备好再开始」**：作者的判断是语言不熟、技术栈不全都不是理由，Rust 的 `cargo test` 与类型系统本身就能兜住初学者的错误，真正的门槛是愿不愿意提第一个 PR。

一句话概括：这次实习的技术核心是把计算下推到存储节点，而它真正的产出是一个从 issue 出发、被合并进上游的可复现路径。
