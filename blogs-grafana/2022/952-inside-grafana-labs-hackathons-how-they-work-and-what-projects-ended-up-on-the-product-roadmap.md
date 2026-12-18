# 走进 Grafana Labs 黑客松：它如何运转，哪些项目最终进了产品路线图

> 原文标题：Inside Grafana Labs hackathons: how they work and what projects ended up on the product roadmap
> 原文链接：https://grafana.com/blog/inside-grafana-labs-hackathons-how-they-work-and-what-projects-ended-up-on-the-product-roadmap/
> 发布日期：2022-06-18

---

## 核心要点

- 每年办 3 次，每次一整周；8 个月内办了 3 场，平均每场约 130 人参与，累计产出 150 多个项目。
- 规则只有两条：这一周允许放下日常工作、**在上班时间**做项目；并且不设主题、不设目标，完全开放。
- 冠军由 5 分钟路演视频决出，先由评委筛出决赛名单，再在全公司 all-hands 上展示、全员投票。
- 奖金是四位数金额，但受访者普遍认为竞争不是主要动机——真正的动机是「有想法的人获得可见性」。
- 项目能进路线图靠的是 demo 造出的势能：Stonks 'n' Crypto 直接催生了 Grafana 8.3 的 candlestick 可视化面板。
- 演示质量会反噬公平性：路演水平高的人更容易赢，Grafana Labs 打算签约制作团队、开设开放办公时间来抹平这个差距。

## 导读

这是一期播客文字稿，主持人是 Tom Wilkie 和 Mat Ryer，嘉宾是负责 Grafana Labs 黑客松的 Ash Mazhari，以及两支冠军队的代表 Ward Bekker 和 Ryan McKinley。他们聊的不是「黑客松多好玩」，而是它的机制细节：为什么必须在工作时间办、为什么不设主题、为什么要评奖、评奖又如何扭曲行为。读完之后你会拿到一套可以直接照搬的组织设计，也会看到它在演示能力、跨职能协作上的真实副作用。

---

每年三次，世界各地的 Grafanista 会放下日常职责整整一周，把创造力投入到一件已经迅速成为 Grafana Labs 文化符号的事情上：[我们全公司范围的黑客松](https://grafana.com/blog/2022/01/14/all-about-the-grafana-labs-hackathon-2.0/?pg=inside-grafana-labs-hackathons-how-they-work-and-what-projects-ended-up-on-the-product-roadmap&plcmt=in-text)。

在短短 8 个月里，Grafana Labs 已经办了三场黑客松，平均每场约 130 人参与，累计产出 150 多个不同的项目——从已经进入产品路线图的亮眼新功能，到回答「人生的终极问题」，比如「[Grafana 能跑 Doom 吗？](https://grafana.com/blog/2022/03/31/can-grafana-run-doom/?pg=inside-grafana-labs-hackathons-how-they-work-and-what-projects-ended-up-on-the-product-roadmap&plcmt=in-text)」（答案：能。）

在[「Grafana's Big Tent」](https://bigtent.fm/)的最新一期里——这是我们[新开的播客](https://grafana.com/blog/2022/04/04/welcome-to-grafanas-big-tent-a-podcast-about-people-community-tech-and-tools-around-observability/?pg=inside-grafana-labs-hackathons-how-they-work-and-what-projects-ended-up-on-the-product-roadmap&plcmt=in-text)，聊可观测性周边的人、社区、技术和工具——主持人 Tom Wilkie 和 Mat Ryer（他是 Hackathon 2.0 冠军队成员！）邀请到了 Grafana Labs 企业发展副总裁、也是黑客松的负责人 Ash Mazhari。

你还会听到 Grafana Labs 高级首席解决方案工程师 Ward Bekker——他所在的团队拿下了 Hackathon 1.0 的头奖——以及 Grafana Labs 应用副总裁 Ryan McKinley，代表 Hackathon 3.0 的获胜者。他们会一起带你走进黑客松那种既竞争又协作的氛围。

另外，如果你想看更多黑客松项目，可以点播 GrafanaCONline 2022 上的[「Hackathon showcase」](https://grafana.com/go/grafanaconline/2022/hackathon-showcase-doom-drone-tracking-and-more/?pg=blog&plcmt=body-txt)。

*注：本篇文字稿经过删减与整理，以保证简洁清晰。*

## Grafana Labs 的黑客松是怎么运作的

**Tom Wilkie：** 在 Grafana Labs，黑客松到底是什么？因为不同公司对它的理解可以差很远。

**Ash Mazhari：** 对我们来说，核心就是做点偏离日常主线的酷东西。日常总有自上而下的任务：客户反馈、优先级、路线图，还有你认为要在行业里保持领先必须去的方向。但我觉得我们黑客松最酷的一点是它完全开放。你想做什么就做什么，可以真正利用你对自家产品、或者对技术本身的专业知识和理解，做出点酷东西。……而且它对所有人开放，这一点我觉得也挺独特。

**Tom：** 先描述一下场景——它持续多久？怎么参与？

**Ash：** 我们的黑客松大概持续一周。我们给大家离开本职工作的时间，让他们在上班时间内去 build。因为我们发现，很多时候如果不这么做，人们根本不会从个人生活里挤出时间来。所以我们觉得有必要划出这段时间、给大家这个空间去做，并且让他们能以不受约束的方式去做。你经常看到有主题或有明确目标的黑客松；我们刻意不要这些，让它完全开放。大家去做一周，回来给评委放视频，然后一路筛到决赛，再在（每月一次的）公司 all-hands 上展示——这也特别酷，因为它让黑客松在全公司范围内获得了可见性。

**Tom：** 难道大家平时在本职工作里做不出酷东西吗？

**Ash：** 做得出，尤其是在 Grafana Labs 这样的公司，我们有很酷的开源信条，有很多让人兴奋、让人有热情的有趣项目。但总的来说，总有一个跟公司目标挂钩的更大使命压着。黑客松最棒的地方就是把这一切都拿掉。别管客户有什么优先级，去做你一直觉得兴奋、觉得有意思的事。

**Ryan McKinley：** 对我来说，随着公司变大，这给了我一种新的希望和乐观。我加入 Grafana Labs 时公司还很小，一切都由工程主导。我们做的是自己会用的东西，我们非常清楚自己想要什么。公司变大之后，我们引入了新的基础设施、新的系统、新的团队来管理这些，让事情没那么混乱——这很好，也是走向成熟和稳定所必需的。但我们不想丢掉当初让我们有趣的那些东西。我在这里工作是因为我想 build 东西，我想我们很多人都是这样。所以这件事很棒，因为它把真正的时间投入到让每个人按最初的方式表达自己上。

**Mat Ryer：** 我加入 Grafana Labs 时就有这种感觉：这里对工程师有这样一种传统，你确实想给人机会去活动这些肌肉、参与其中。我觉得黑客松把这件事做得很好。

**Ryan：** 而且说只属于工程师，我觉得不太公平。因为我看到的另一个价值是，我们有机会真正跨公司协作。你看那些获奖项目，它们总是有来自我们各个职能的人参与。我觉得给人机会一整周忽略所有会议去……好吧，我们会说「别做你的本职工作」，但其实从来不是真的，总还有别的事情在跑……但至少有时候你有了借口取消一些会议，这很棒。

**Ward Bekker：** 确实。我是解决方案工程师，也就是说我要跟正在测试我们软件的客户打交道，我没法跟客户说「抱歉，你现在不能测我们的软件，我忙着呢」。我们在做计划时肯定会把这一点考虑进去。但总体上，我确实（在项目上）多花了些时间，不过能在一周里和一些相信这件事值得分享的人一起做事，感觉真的很好。而且能把它展示给全公司，真的给了我能量。这也让我在正常工作之后再多投入一点时间变得很容易。

> 「我们有机会真正跨公司协作。你看那些获奖项目，它们总是有来自我们各个职能的人参与。」**—— Ryan McKinley**

**Tom：** 我们这么热衷黑客松的另一个原因，是来自创业公司的背景。我觉得在可以自由追求自己兴趣的时候，我做得最好。最好的开源项目都来自「挠自己的痒」。给工程师自由去探索那些真正激励他们的想法、去解决他们日常可能遇到的问题，往往会带来新的、有意思的解法。而且你会找到意料之外的东西。

**Ash：** 特别酷的是，尤其在 Grafana Labs，我注意到这里的人太有才华、太有创造力了。你给他们空间去做自己热爱的事，他们到目前为止做出来的东西真的让我惊叹。光是能在一周时间里做出那么酷的项目，就已经说明了这里的人是什么样的。

## 要不要评奖？

**Tom：** Ash，你刚才提到我们会评比。我们会选出赢家，我们试着把它游戏化。为什么这么做？

**Ash：** 你希望这些事情有竞争精神。我觉得工程师天性上可能就带点竞争性。

**Tom：** 不只是工程师，人类都这样……你知道，工程师也是人类。

**Ash：** 大多数情况下是这样（笑）。但不管怎样，我觉得评比和展示非常重要，因为我们希望人们对「怎么讲」有感觉，知道该怎么呈现。评委也需要跟项目的评估方式保持一致，理解项目为什么可能重要。最终这一切组合得非常好。……现场有兴奋感，你能在路演里感觉到。这也助长了很多热情，因为现在大家做项目时会想着路演、想着怎么赢下评委。

**Tom：**（对获奖者）你们怎么看评比这件事？如果没有游戏化，你们还会参加吗？

**Ward：** 哦，这问题问得好。我觉得会，因为对我来说，这只是一个机会，让我拿到一个我想在 Grafana 里拥有很久很久的东西。可能有人不知道，我们做的项目叫 [Stonks 'n' Crypto](https://grafana.com/blog/2021/10/08/grafana-labs-hackathon-2021-meet-team-stonks-n-crypto/?pg=inside-grafana-labs-hackathons-how-they-work-and-what-projects-ended-up-on-the-product-roadmap&plcmt=in-text)，其中一个关键部分是 Grafana 里一个新的可视化，用来真正把股票画出来——因为我当时在做副业项目，要搭一个算法交易的基础设施。我想把数据发到 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)，然后在 [candlestick 图](https://grafana.com/docs/grafana/latest/visualizations/candlestick/?pg=inside-grafana-labs-hackathons-how-they-work-and-what-projects-ended-up-on-the-product-roadmap&plcmt=in-text)里可视化——这在股票和加密世界非常标准。但当时没有，所以我就想确保它存在。（注：candlestick 可视化在 [Grafana 8.3](https://grafana.com/blog/2021/12/01/grafana-8.3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more/?pg=inside-grafana-labs-hackathons-how-they-work-and-what-projects-ended-up-on-the-product-roadmap&plcmt=in-text) 中发布；下面是他们黑客松展示的一段节选。）

**Mat：** 有意思的是，对我来说吸引力不在竞争那一面，更多在协作。上一次黑客松里，有人在 [Grafana Incident](https://grafana.com/blog/2022/02/02/announcing-grafana-incident-smart-incident-management-for-your-teams/?pg=inside-grafana-labs-hackathons-how-they-work-and-what-projects-ended-up-on-the-product-roadmap&plcmt=in-text) 工具里加了点东西，而那正是我所在的小组在做的产品，我们还专门抽出时间去帮他们。我们希望那个项目也成功，即使它和我们自己在做的东西有竞争。所以，虽然它有竞争的一面，但我觉得大家参与（黑客松）的心态非常正面。没有人搞破坏。既然我说了这句话，以后大概会有了……

**Ryan：** 回到你那个问题——竞争是不是驱动力。我会说它挺好，能把真实的赌注摆到桌面上是好事，但我不认为它是大多数人的主要动机。我真的认为主要动机是：和我们共事的每个人都有想法，而竞争有助于获得可见性。

**Tom：** 那这里有个更有争议的观点。我们在 Grafana Labs 做的事情之一，是还发奖金——而且不少。

**Ash：** 四位数。

**Tom：** 很多人听到这会说：「这太疯狂了，为了一件你本来就拿了工资去做的事发钱。」你觉得奖金是黑客松里有意义的一部分吗？

**Ryan：** 绝对是。我们生活在资本主义里，这就是我们所在的世界。所以绝对有意义。

**Tom：** Mat，你拿奖金做了什么？

**Mat：** 我把我那份给了 Charity，那是我妻子的名字。（笑）开玩笑的……

**Tom：** 我见过你妻子，她不叫 Charity。那她知道 Charity 这个人吗？

**Mat：** 这段不会公开吧？（笑）我有种预感，我妻子不会去听 Grafana Labs 的播客……

## 路演与产品

**Mat：** 最终路演是 5 分钟的视频，在全公司面前播放。（注：随后全公司投票决定冠军。）这就是你的 pitching 方式。但它不只是做个视频，对吧？

**Tom：** 不是，但我觉得这很重要。评判标准之一就是这个项目呈现得怎么样、pitch 好不好。我清楚地记得，从第一场到第二场、第三场黑客松，路演质量大幅提升，因为大家意识到自己会在这上面被打分。对我们的团队来说，学会沟通自己的想法、并且有效地沟通，对我、对 Grafana Labs 都很重要。说实话 Mat，你赢下黑客松的原因之一，就是你的路演视频太好笑了，全场都笑到不行。它做得真的很好。

**Ward：** 呈现非常重要，而且我们看到的呈现水准高得离谱，这让那些有好点子但缺乏呈现能力的人更难赢。

**Ash：** 我觉得我们想帮所有需要视频制作协助的人做到这一点。所以我们在考虑为那一周签一个制作团队，开设开放办公时间。这样大家在剪视频时可以得到帮助，知道怎么让（视频呈现）更好。我不希望它变成对实际工作的干扰，让人感觉全是花架子。但同时，我确实认为把路演水平抬上去，对其他人来说也更有趣。

**Ryan：** 但有意思的是，制作质量是一回事，可如果没有好的脚本和内容，画面再花哨也没用。

> 「虽然它有竞争的一面，但我觉得大家参与（黑客松）的心态非常正面。没有人搞破坏。既然我说了这句话，以后大概会有了……」**—— Mat Ryer**

**Mat：** 说句公道话，Ryan，你上次的路演就算只是一块空屏幕、写上它要做什么，我也还是会投它。

**Ryan：** 也许该说说那个项目是什么……（笑）任何和 Grafana 合作过一段时间的人都想过：「嘿，你在 GitOps 上的方案是什么？」我怎么真正管理进去的东西、做版本控制。过去我们试过很多别扭的做法，所以在黑客松里，我们从头开始，用一种全新的方式做 GitOps，把它做成一等公民。我们花了一周做原型，展示可以怎么做。其中一部分是把在做的项目扔掉——有些是大家非常投入的东西——然后问：「我们真的需要那个方案吗？」看着事情随着全公司范围内的可见性而改变，真的很有意思：大家会说，这很重要，而且得尽快做。

> 💡 **译注**：Grafana 的 GitOps 之所以长期别扭，是因为它的核心对象——dashboard、alert rule、data source——历史上都是先有 UI、后补 API 的：JSON 模型里混着自增 id、面板坐标和 `version` 字段，直接塞进 Git 会产生大量无意义的 diff，也没法稳定地表达「谁拥有这个 dashboard」。这正是 Ryan 说「把在做的项目扔掉、从头来」的代价所在：不换模型就只能做语法糖，而换模型意味着动到已有的导出/导入链路。

**Mat：** 另一件好事是它是一周的黑客松。所以你有许可去走捷径、真正聚焦在重要的地方，哪怕是通过「选择做什么」来聚焦。我们做的项目基本上是动态 runbook。给定一个告警，你在里面改变量、放图表，让 runbook 活起来。我们实际做的东西之一是为它做一个编辑器，而这只是故事的一部分。这是个艰难的选择。我们决定做真正的编辑器：你在一边输入、写 markdown runbook，另一边看到带全部上下文的预览。所以我们跳过了你可能需要的其他东西。这也挺好——可以只聚焦在这些点上。

**Tom：** 那个项目后来怎么样了？

**Mat：** 这也是我们做的时候在想的另一件事——我们能不能设计出真正能快速交付的东西，范围不要太大。现在怎么样？某个时间点我们得把它排进计划，把它变成真正的工作，放到某个地方去。

**Tom：** 但它现在已经在你团队、在你们产品的路线图里了……这就是 demo 的力量，对吧？这就是把它拼出来的力量——现在人们有了具体的东西可以去瞄准。

**Ryan：** 百分之百。而且有了热情和兴奋去做一件真实、有意义的事，而不是又一个可能走不到任何地方的方向。现在有势能了。这件事会发生。要么上车，要么……

**Tom：** 没有「要么」——上车就对了。

*不想错过最新几期？你现在可以在* *[Apple Podcasts](https://podcasts.apple.com/us/podcast/grafanas-big-tent/id1616725129)* *和* *[Spotify](https://open.spotify.com/show/3beQvS8to0rYs1gxOnPrfD?si=bf046f54fe214615)**上订阅「Grafana's Big Tent」播客。*

---

## 总结

- **机制设计只有三条关键约束**：一整周、在工作时间内、不设主题。前两条解决「没人会用自己的业余时间做」，第三条解决「一有主题就变成立项评审」。
- **评奖是双刃剑**。它把路演质量整体拉高（三期之间肉眼可见的进步），但也让「表达能力强于动手能力」的人占便宜，所以 Grafana Labs 准备补上视频制作这类基础设施，而不是取消评比。
- **真正的产出是可见性，不是代码**。Ryan 的说法很直接：主要动机是「每个人都有想法，而竞争带来可见性」；一个能演示的原型会把「要不要做」的讨论直接推进到「什么时候排期」。
- **跨职能组合是获奖的共性**。获奖项目几乎都有人来自工程之外的职能，「一周内忽略所有会议」是让这种组合发生的必要条件。
- **小范围、可交付的原型比大而全的原型更容易活下来**。动态 runbook 团队刻意砍掉了周边功能，只做「编辑 + 预览」，正是为了让项目能在一周内成型、之后能排进路线图。
