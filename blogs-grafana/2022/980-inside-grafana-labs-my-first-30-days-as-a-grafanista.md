# 走近 Grafana Labs：我成为 Grafanista 的头 30 天

> 原文标题：Inside Grafana Labs: My first 30 days as a Grafanista
> 原文链接：https://grafana.com/blog/inside-grafana-labs-my-first-30-days-as-a-grafanista/
> 发布日期：2022-07-30

---

## 核心要点

- 作者在欧洲一家大型航空公司做了 3 年飞机与部件维修学徒，又读了机械工程，做了十多年部件维修的 key account manager，2019 年参加 coding bootcamp 后转为初级开发。
- 她加入的是 Grafana Labs 的 Observability Experience Squad，做前端开发；入职计划有 9 页，包含工具链接、文档与「从哪里入手」的建议。
- Grafana Labs 默认的透明度是具体的：绝大多数 Slack 频道公开、会议要么录屏要么有会议记录、公司级到个人的 OKR 每季度公开。
- Week 3 的第一个开发任务是把 [Explore](https://grafana.com/docs/grafana/latest/explore/) 里的单元测试从 enzyme 迁到 React Testing Library，并顺手熟悉 Explore 相关组件的代码库。
- Week 4 是 GrafanaFest：600 多名 Grafanista 在加拿大 Whistler 聚了一周，这是两年多来第一次大规模线下见面。

## 导读

这是一篇新人视角的入职手记，价值不在技术细节，而在它把「远程优先」拆成了可观察的具体做法：公开的 Slack、公开的 OKR、录屏或记录的会议、9 页的个性化 onboarding 计划、以及一个可以随手提问的 onboarding buddy。作者的轨迹也说明这类岗位并不要求科班出身——机械工程、航空维修、coding bootcamp 都能接上前端开发。如果你正在评估一家远程公司到底靠什么维持协作，或者准备入职 Grafana Labs，这篇里的一周一周的节奏可以直接当作预期管理。

---

在落到可观测性和 Grafana Labs 之前，我的职业走的是完全另一个方向。

在欧洲一家大型航空公司做了 3 年飞机与部件维修学徒之后，我去读了机械工程，方向是飞机维护。后来转到技术客户服务，做部件维修的 key account manager。但在同一个行业里转了十多年之后，我决定是时候试试新东西了。好奇心把我带到 2019 年的一期 coding bootcamp，它成了我拿到一家德国创业公司初级开发岗位的入场券。

就在我享受在这个新领域起飞时，疫情来了，也教会了我自己在雇主身上看重什么。随着远程办公的转变，我对自己的时间有了更多自由和自主权，而在各个组织试图推行回办公室政策或混合办公模式时，这份自由是我不愿放弃的。但同时，我也想要一个有活力的工作环境，能有源源不断的项目，做得既新鲜又刺激。

幸运的是，去年一位朋友入职的公司恰好能提供这一切：我申请了 Grafana Labs 的 [Observability Experience Squad](https://grafana.com/blog/2022/05/13/how-the-growing-grafana-observability-team-restructured-themselves-successfully/?pg=blog&plcmt=body-txt) 的岗位，并接受了前端开发的职位。从那一刻起，就进入了通往新职业旅程的倒计时。

> ### 我在 Grafana Labs 头几周学到了什么
>
> 经过风风火火的四周，以下是我到目前为止对 Grafanista 生活的几点体会：
>
> - **主动社交** Grafana Labs 的很多人鼓励我主动联系、参加 teatime 线上茶聚、也主动邀请别人。我很享受这种开放。
> - **有勇气承认自己卡住了** 总有人愿意帮忙。
> - **新工作要有点耐心** 我的个性化入职计划有 9 页长，想在一两个月内把上面列的事全做完是不可能的。

## 两周通知期——以及准备

3 月我向前公司递交辞呈之后，两家公司之间的过渡又快又猛。Grafana Labs 希望我尽快入职，所以在接受 offer 的两周内，我换了电脑、开始收到欢迎邮件，并处理完所有必要的文书（比如德国的背景调查、建立我的 Grafana Labs 内部档案等等）。我还得知，我需要在 5 月安排一趟去加拿大 Whistler 的行程，参加 GrafanaFest——这是 Grafana Labs 主办的全公司聚会，也是我第一次有机会在线下见到我的团队和其他同事。

## 第 1 周：认识 Grafana Labs

第一周，我见到了我的经理、我的 onboarding buddy（在入职初期帮我熟悉一切的人），以及我所在 squad 的成员。从一开始，这就是我在公司经历过的最好的入职体验。团队准备了一份入职计划，里面有我上手所需的一切，包括工具、文档和更多信息的链接，以及该先从哪里深入的建议。同时，我可以自由决定自己的节奏，决定某一天准备好处理哪个话题。

于是我把这一周用来认识人和了解公司。我由此得到了关于 Grafana Labs 价值观的第一个重要发现：透明度。在 Grafana Labs，透明度意味着大多数 Slack 频道是公开的，所以每个人都能看到关于产品、问题的消息，当然还有可爱的宠物。所有会议要么有录屏，要么有会议记录——两者都对所有人开放。

甚至从公司层面到个人目标的 OKR（[Objectives and Key Results](https://en.wikipedia.org/wiki/OKR)）也是每季度公开的。我一直不理解为什么 OKR 通常要保密，所以不再把目标限制在我和经理之间的对话里，这让人耳目一新。同时，我也得适应这种透明度：它不仅意味着大量信息由我提供出去，也意味着每天有太多信息在流动，我必须学会挑选哪些值得读、哪些可以跳过。

> “Grafana 社区对 Grafana Labs 来说就是一切。我们每天都和他们紧密合作，把产品做得更好。”

## 第 2 周：入职训练营

Grafana Labs 的一些新人得等上一阵才能参加公司的入职训练营，因为它每月只办一次。幸运的是，4 月的入职训练营正好落在我入职的第二周。那几个下午，我的日历上排满了会议：财务、销售、市场、产品等所有部门都会做自我介绍，概述他们做什么、工作怎么开展。另一些会议则深入讲 Grafana Labs 的文化与商业策略。还有几场与更小群体和个人的 teatime 线上茶聚，用来互相熟悉。

和第 1 周一样，这周塞满了信息，我学到了非常多。但我最大的发现是：[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 社区对 Grafana Labs 来说就是一切。我们每天都和他们紧密合作，把产品做得更好。

## 第 3 周：技术起飞

配好本地环境之后，我终于可以开始第一批开发任务了。入职计划里有一个专门的章节，团队在其中列了一些适合上手的开放 GitHub issue。于是我在 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 里把单元测试从 enzyme 迁移到 React Testing Library，同时研究实际的组件、熟悉代码库。

这一周我最大的发现是：只要我需要，我的 onboarding buddy 立刻就会搭把手。我倾向于自己往 issue 里钻而不问人，因为我总觉得自己到现在应该已经懂很多了。但在这里，*不懂*是安全的。

## 第 4 周：GrafanaFest

好几周以来，Grafana Labs 上下都在谈论 [GrafanaFest](https://www.youtube.com/watch?v=WAX4kxgJ_ns)，因为这是两年多以来第一次有机会让公司大部分人线下聚在一起。600 多名 Grafanista 聚集在不列颠哥伦比亚省的 Whistler，用一周时间互相认识，并参加为我们安排的满满当当的精彩活动。我们听了几段关于 Grafana Labs 起源的历史课，也看到了[Grafana Labs 未来](https://grafana.com/blog/2022/07/22/grafana-labs-founders-on-the-future-of-observability-and-how-to-scale-an-open-source-company/?pg=inside-grafana-labs-my-first-30-days-as-a-grafanista&plcmt=in-text)的宏大愿景。我们在更大的跨职能小组和更小的专业小组里讨论产品的新特性。我们甚至可以在 Whistler 的美丽背景里自选冒险项目。（我人生第一次玩了山地车下坡！）

这是认识我所在 squad 的伙伴、以及我从未听说过的团队的人的最好方式。我也更好地理解了 Grafana Labs 内部不同 org 里究竟谁在做什么。到这时最大的感悟是：在几周的 Zoom 通话和 Slack 消息之后，看到同事们是真实的、立体的活人——而且他们确实有腿——感觉真好。

> “我倾向于自己往 issue 里钻而不问人，因为我总觉得自己到现在应该已经懂很多了。但在这里，*不懂*是安全的。”

## 我作为 Grafanista 的未来

开了个好头之后，现在该学更多东西、在技术工作上安定下来，同时继续和更多人建立联系。接下来几个月，我会深入可观测性和 Grafana 代码库，启动自己的 work-related 项目，并在公司持续扩张的过程中认识很多新面孔。（Grafana Labs 有个专门约 teatime 的 Slack 频道，我已经报名了！）

另外，我也把 Grafana 带进了个人生活。我被那些监控自家植物、甚至监控酸面团酵种的同事启发了。（你看过 [Ivana 的那篇博客](https://grafana.com/blog/2020/06/17/how-to-monitor-a-sourdough-starter-with-grafana/?pg=blog&plcmt=body-txt)了吗？）所以我现在正在规划我的第一个 homelab 项目，会借助 Grafana 来实现。

*了解 [Grafana Labs 团队](https://grafana.com/about/team/?pg=blog&plcmt=body-txt)与我们的[远程优先文化](https://grafana.com/categories/culture/?pg=blog&plcmt=body-txt)，想知道如何成为正式的 Grafanista，请访问我们的[招聘页面](https://grafana.com/about/careers/?pg=blog&plcmt=body-txt)。*

> 💡 **译注**：这里值得注意的不是「远程优先」这个标签，而是它靠什么落地。完全分布式、600 多人跨时区协作时，信息不对称是最大的隐性成本，所以 Grafana Labs 把默认值设成「公开」：Slack 频道默认 public、会议默认录屏或留记录、OKR 连个人目标都公开。这样做的代价是信息过载——作者必须学会「哪些该读、哪些该跳过」——收益则是新人不必靠打听就能自取上下文，也不必担心问出「蠢问题」。这对评估任何一家远程公司都有参考价值：看它默认公开什么，比看它宣传什么更准确。

---

## 总结

- **这是一篇新人手记，不是技术文**：它的可迁移价值在于把「远程优先」拆成了可验证的具体机制——公开 Slack、公开 OKR、录屏/记录的会议、9 页个性化 onboarding 计划、专属 onboarding buddy。
- **入职节奏可分三段**：第 1 周认识人与公司（并撞上「透明度」这个核心发现），第 2 周参加每月一次的入职训练营（各部门自述 + 文化与商业策略），第 3 周才真正写代码（第一个任务是 Explore 里 enzyme → React Testing Library 的测试迁移）。
- **「不懂是安全的」是这套机制的关键产物**：作者自述有「不问人、自己硬钻」的习惯，而 onboarding buddy 的即时响应让她改了习惯。对远程团队来说，这比任何口号都更能降低新人的沉默成本。
- **GrafanaFest 的作用是补上线上协作缺的那一半**：600 多人、两年多来首次线下聚集，除了听愿景与产品讨论，更重要的是建立跨 org 的人际图谱——「谁在哪个 org 做什么」在纯异步环境里几乎无法获得。
- **背景说明岗位不设科班门槛**：航空维修学徒 → 机械工程 → key account manager → coding bootcamp → 前端开发，这条路径本身就是「可观测性行业的人才来源很杂」的一个样本。
