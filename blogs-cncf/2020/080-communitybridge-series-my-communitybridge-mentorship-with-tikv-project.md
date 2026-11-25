# CommunityBridge Spotlight：我在 TiKV 项目的 CommunityBridge 导师计划经历

> 原文标题：CommunityBridge Spotlight: My CommunityBridge Mentorship with TiKV project
> 原文链接：https://www.cncf.io/blog/2020/09/03/communitybridge-series-my-communitybridge-mentorship-with-tikv-project/
> 发布日期：2020-09-03
> 原文作者：Chi Zhang

---

## 核心要点

- CommunityBridge（Linux Foundation 主办）是一套 12 周全时段的导师计划，CNCF 把它当作跨项目通用的导师平台，作者以学员（mentee）身份参与了 TiKV 的 Full Chunk-based Computing 课题。
- TiKV 的选拔不看简历包装，而要提交简历、求职信加两道编码题；作者拿到的题目是写一个简化版的 TiKV coprocessor 向量化框架，直接对应入选后的真实工作。
- 项目本身是把计算期的内存布局从 `Rust Vec` 的松散行式存储换成 chunk 格式：null 用 bitmap 表达、字符串连续存放，从而提升 cache 友好度与计算效率。
- 迁移分三步走：先按 RFC 改对外接口，再重构 coprocessor 框架，最后引入 chunk vector 结构完成迁移；作者原计划里漏掉了「还需重构两个模块」这一步。
- 学员阶段最有效的四个动作是提前规划并拆小任务、主动向导师要建议、每周把未合入 PR 同步到 Slack、把想法公开讲出来让其成熟。
- 作者的判断：代码能力提升是副产品，真正难练的是在异步、跨时区的开源社区里把问题说清楚。

## 导读

这篇是一位大二学生对自己 12 周 CNCF 导师计划的完整复盘：从怎么被选上、选题的技术内核是什么、到每周具体怎么做才不至于卡死。它回答的不是「开源社区有多好」，而是一个更实际的问题——一个没有真实项目经验的在校生，怎样才能在三个月里把「改别人的数据库内核」这件事真正做完。结论集中在两点：技术上要把大改动拆成有顺序的迁移步骤（接口 → 框架 → 新结构），协作上要把自己的进度和障碍持续、主动、公开地暴露出来。读完你能拿到一份可直接照抄的开源新人工作节奏：先花一周读代码库、把计划拆到 GitHub Project 看板、每周固定同步未合入的 PR。

---

*本文是客座文章，原文首发于 [TiKV 博客](https://tikv.org/blog/communitybridge-mentorship/)，作者 Chi Zhang 是 TiKV 项目在 CommunityBridge 导师计划中的学员，同时也是上海交通大学的大二学生。*

[CommunityBridge](https://communitybridge.org/) 是 Linux Foundation 打造的 12 周全时段导师计划，目的是帮开发者补齐必要技能，让他们能够动手试验、学习，并有效地为开源社区做贡献。Cloud Native Computing Foundation 把这套计划当作跨越各个 CNCF 项目的导师平台来用。我很荣幸也很幸运地参与了 [TiKV](https://tikv.org/)（CNCF 孵化项目）提出的 Full Chunk-based Computing 课题。本文我想以 TiKV 项目学员的身份，分享自己在 CommunityBridge 导师计划里的经历。

## 申请这个项目

作为计算机科学专业的学生，我一直热衷于做玩具项目，尤其是用 Rust 构建应用。今年春天，我开始寻找参与真实 Rust 项目的机会。很幸运，我看到有人在 Rust 学习群里转发了 TiKV 项目参与 CommunityBridge 计划的招募过程。翻完全部信息后，我意识到这个计划能让我与 TiKV 社区紧密协作、并为 TiKV 做贡献，于是我毫不犹豫地决定申请。

这个计划里每个项目的选拔流程都不同。就 TiKV 项目而言，申请者需要提交一份简历、一封求职信以及两道编码任务。我的编码任务是写一个简化版的 TiKV coprocessor 向量化框架。题目本身不难，但与学员接下来几个月要做的事情高度相关。因此我格外认真、格外用力：读 TiKV 源码，反复优化自己的代码，让它更健壮、更高效。同时，我还在 Slack 频道里帮助那些没有 Rust 背景的候选人——我一直觉得分享想法、帮助他人比写代码本身有趣得多。这一点让导师们印象很深，我最终被选为 TiKV 项目的学员。

## 编码阶段

我在这个计划里的项目是 [Full Chunk-based Computing](https://github.com/tikv/tikv/issues/7724)。它要做的是改变计算过程中数据在内存里的存放方式。此前 TiKV 的内存布局相当松散、对 cache 不友好，因为所有数据都存在一个 Rust vector 里。改用 chunk 格式可以换来更紧凑的内存布局——某个 cell 是否为 null 用 bitmap 表示；字符串连续存放。这让计算过程更高效。

下图示意两种内存布局的差别：

{{< figure src="/images/posts/cncf/080-communitybridge-series-my-communitybridge-mentorship-with-tikv-project/01-compare.svg" caption="左侧是 TiKV 原本的 Rust Vec 行式存储，右侧是 chunk 格式的列式紧凑存储；差异集中在 null 的表示方式与同类型数据的相邻性上，这正是 cache 命中率的分水岭。" >}}

一眼看上去，用一个新的数据结构替换 Rust vector 似乎是琐事，但实现起来绝不容易。与导师讨论一周后，我们拿出了一个三步迁移方案。

1. 按 [RFC](https://github.com/tikv/rfcs/pull/43) 修改对外的开发者接口
2. 重构 coprocessor 框架
3. 引入新的 chunk vector 结构并完成迁移流程

按这个方案，我为项目制定了下面的路线图，以便更好地管理和跟踪任务。

TiKV Full Chunk-based Computing 的路线图

> 💡 **译注**：为什么「换个数据结构」要先改接口、再重框架？因为 chunk 不是 `Vec<T>` 的等价替换：它的类型系统要能表达「某列为 null」，还要让上层算子按列而不是按行访问。如果先改内部结构再动接口，接口层的假设（比如「按 index 取一行」）会迫使你在新结构里保留行式访问，等于白改。先由 RFC 把接口约定固化下来，重构才有明确的验收标准。

编码期间我发现，及时与社区和导师沟通是项目里至关重要的一环。因此我把一些经验总结如下，希望能对参与开源社区的人有所帮助。

**提前规划。** 我花了大约一周时间通读 TiKV 代码库，对「Chunk-based Computing」该怎么实现形成基本认识。之后我把计划拆成小任务，加进[我的 GitHub Project](https://github.com/skyzh/tikv/projects/1)。我用 GitHub 项目看板跟踪进度，这样导师就能清楚地知道我做了什么、接下来要做什么。

我的 TiKV Full Chunk-based Computing GitHub Project

**主动要建议。** 编码过程一开始很顺利，直到我发现有件事被忽略了：引入 chunk vector 还需要再重构两个模块，这超出了原计划！我反复尝试，重构后的代码仍然编译不过。我向导师解释了障碍，并把失败的尝试一一摆出来。幸运的是，导师几分钟内就给出了解决方案。他们的建议给了我很大启发，我最终成功提交了这个 [PR](https://github.com/tikv/tikv/pull/8141)，并把项目继续推进下去。

**保持同步。** 一个 pull request 的评审与合入可能耗时很久。因此与社区沟通、把 PR 合进上游分支就很重要。每周我都会把尚未合入的 PR 发到 Slack 频道，并详细解释我的改动，让评审流程更快。

**分享想法。** 每当我有新想法，TiKV 社区的其他贡献者总是很欢迎我去讨论。这个过程能帮想法成熟起来，也能提前发现可能的缺陷。把想法讲清楚，能让导师和其他协作者更好地了解我在做什么，从而给出更具体的建议。

## 计划结束之后

在 TiKV 项目里工作的这段时间非常愉快。我的导师经验丰富，总能在如何把项目做得更好上给出有远见的建议。TiKV 社区非常友好，评审与合入流程清晰、容易跟上。大量检查与评估都可以交给自动化机器人 "ti-srebot" 完成，这让整个流程一致而高效。

在实现「Chunk-based Computing」RFC 的过程中，我感到自己的编码能力在随时间提升。现在我对 Rust 的类型系统、泛型和过程宏（procedural macro）有了更好的理解。除了编码技能，我对如何在开源社区里协作也有了更清晰的认识。我把一些最佳实践用到了自己的开源项目上，团队里的 code review 流程因此高效了很多。

最后，我想感谢 @breeswish 和 [@TennyZhuang](https://github.com/TennyZhuang) 对我的指导——他们对 TiKV 项目了如指掌，帮了我很多。也感谢 TiKV 社区和 sig-copr 的成员，这个项目属于他们。感谢 CNCF 和 Linux Foundation 组织 CommunityBridge 计划。还要感谢 TiKV 社区的项目管理员 Wenting，她在这个计划的行政事务上帮了我很多。

**关于作者：**

Chi Zhang 是 TiKV 项目在 CommunityBridge 导师计划中的学员，同时也是上海交通大学的大二学生。

## 总结

- 选拔靠的是「与真实工作同构的编码任务」而不是刷题：TiKV 给的两道题就是 coprocessor 向量化框架的简化版，做得细不细直接决定导师对你的判断。
- 大改动的正确切法是三步：先用 RFC 把对外接口定下来，再重构框架，最后引入新结构。顺序错了就会在新结构里被迫保留旧的访问方式。
- 计划一定要写进公开看板。导师的判断依据是「你做了什么、下一步做什么」，而不是你口头说了什么，看板就是最低成本的证据。
- 卡住时不要独自硬扛，但也不要只报告「我卡住了」：把失败的尝试一起摆出来，导师才能几分钟内给出方向。
- 跨时区社区里，PR 评审是异步的长尾环节，每周主动把未合入的 PR 同步到 Slack 是缩尾的最有效手段。
- 容易踩的坑是把「等待评审」当成空闲期——作者的案例说明，被阻塞的那段时间应该用来补领域知识，而不是开新战场。
