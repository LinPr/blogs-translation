# 学 ClickHouse——一个关于社区的故事

> 原文标题：Learning ClickHouse - A Story about Community
> 原文链接：https://clickhouse.com/blog/learning-clickhouse-a-story-of-community
> 发布日期：2023-07-04
> 原文作者：Tim Davis

---

## 核心要点

- 作者 Tim Davis 入职 ClickHouse 约 **2 个月**，以新任 Developer Advocate 的身份分享自己上手 ClickHouse 时真正用到的学习资源。
- 首推 [ClickHouse Academy](https://clickhouse.com/learn)：免费、体系化的课程，Getting Started 课程可直接跳转，是入门第一站。
- 文档优先级仅次于课程：官方 quickstart 与完整文档在做技术产品选型时是硬指标，ClickHouse 这两项都过关。
- 线上学习入口共 6 个：Academy、文档、YouTube 频道（100+ 视频）、Reddit 子版、社区 Slack（约 **4000** 人）、官方博客，另有线下 Meetup。
- 一个被低估的渠道是 Reddit 与 Slack 的「历史问答」：大多数问题别人早就问过，搜索比提问更快。

## 导读

这不是一篇技术文，而是一份入门路径导览：一个刚加入 ClickHouse 的开发者布道师，把自己两个月里踩过的学习入口按优先级列了出来。它回答的问题是「想学 ClickHouse，该从哪儿开始、按什么顺序、哪些资源其实是免费的但没人知道」。文章的实用价值在于排了序——先课程建立框架，再文档查细节，然后才是视频、社区问答和线下活动；同时它给了一个很实在的判断标准：看一个技术产品的文档有没有 quickstart、更新是否及时、是否容易读懂，这三条就足以决定要不要投入时间。读者能拿到一份可以直接照抄的学习清单，以及「遇到问题先搜再问」的社区使用习惯。

---

大家好！先自我介绍一下。我是 [Tim](https://twitter.com/vtimd)，ClickHouse 最新的 Developer Advocate！我到这里大约两个月了，但你可能还没怎么听到过我的消息！我一直在，只是忙于学习。ClickHouse 提供了一个非常支持人的环境，让新成员能够跟上节奏、为成功做好准备。这其实挺令人耳目一新的——不是那种第 1 天就得立刻上工产出、同时还要边干边补的状态。这里真的是一个很棒的工作环境，我非常推荐。说到这儿，如果你觉得这一切正合你的口味，我们还有职位在招！可以到[这里](https://clickhouse.com/company/careers)看看！

好，回到正题！这篇博客不只是要告诉你「在 ClickHouse 工作有多棒」——虽然确实很棒。我想花点时间聊聊我上手 ClickHouse 过程中用到的那些资源。我第一个承认：我过去不是、现在也绝不是 ClickHouse 专家。好消息是，这样我们就可以一起学；而我可以顺便帮你指出一些有用的提示、技巧，也许还有几个坑。那么，学 ClickHouse 的地方到底有多少个？来看看吧！

## ClickHouse Academy

![Screenshot of ClickHouse Academy](https://clickhouse.com/uploads/Click_House_Academy_d77f02b41f.png)

先从最大的资源说起：[ClickHouse Academy](https://clickhouse.com/learn)！这是一座真正的免费内容金矿，目的就是帮人快速上手 ClickHouse——它是什么、为什么存在、用来干什么、怎么用。你要入门所需的一切，字面上全都在那儿。可以直接跳到 Getting Started 课程：[点这里](https://learn.clickhouse.com/visitor_catalog_class/show/913420)。毫无疑问，这是最该第一个用的单一资源。我想特别强调这一点，因为太多人根本不知道我们有这个东西！它很棒，它免费，去看看！

## 文档

好吧，说实话：有时候那些花哨的视频内容并不适合所有人。我这话还是从一个以做视频内容为工作一部分的人嘴里说出来的。但真的，我学东西时第一件事就是翻文档：有 quickstart 吗？文档更新及时吗？读起来容易理解吗？这些都非常关键。而我有个好消息：对 ClickHouse 的文档来说，这三条答案全是「有」。可以看看这个 [quickstart](https://clickhouse.com/docs/en/getting-started/quick-start)。文档对一个技术产品来说是绝对关键的，而我们的文档确实帮我很快跑了起来，并解答了我在过程中遇到的问题。完整文档在[这里](https://clickhouse.com/docs/en/intro)。

## YouTube 频道

当然我们有 YouTube 频道！毕竟这已经是 2023 年了。你可以在[这里](https://www.youtube.com/@ClickHouseDB)找到大量好视频。上面有 100 多个视频，覆盖各种主题：从 ClickHouse Cloud 的讲解，到发布网络研讨会和 ClickHouse 社区 Meetup 的录像，内容多到触手可及。我会继续往这个资源里添加更多有意思的东西，所以如果你有特别想看的视频，或者想建议什么主题，别犹豫，告诉我！

## Reddit

没错。你知道我们有 Subreddit 吗？真的有！就在[这里](https://www.reddit.com/r/Clickhouse/)！而且除了我们自己的 Subreddit，你还能在别处找到 ClickHouse 相关的内容。我长期把 Reddit 当作技术资源来用。几乎任何产品、任何方案，你都很可能不是第一个提出某个具体问题的人。比起自己提问、等回答、再等下去，我更愿意找到那个已经遇到过同样问题的人，读一读、用一用他找到的解法。想了解新东西、老问题，Reddit 永远值得一查。

## ClickHouse Community Slack

这是个特别好的资源。想了解正在发生什么、想获得支持、想和其他 ClickHouse 用户建立联系，还有什么比直接在 [Slack](https://clickhouse.com/slack) 频道里更好的方式？那里现在大约有 4000 名 ClickHouse 爱好者，专家从不缺货——其中也包括为 ClickHouse 工作的专家。所以如果你需要解答一个问题，回答你的可能正是把你问的那个东西做出来的人。这是个了不起的资源！

## ClickHouse 博客

很可能你已经知道这个的存在了。或者你现在知道了，因为你正在这里读这篇文章！我们的[博客](https://clickhouse.com/blog)版块相当庞大！里面有客户故事、工程团队的博客、[产品](https://clickhouse.com/blog?category=product)团队的新东西，以及关于 ClickHouse [公司与文化](https://clickhouse.com/blog?category=company-and-culture)的内容！这是了解 ClickHouse 世界过去发生了什么、正在发生什么的好地方，值得补的料从来不缺。

## 社区 Meetup

![meetup_banner.png](https://clickhouse.com/uploads/meetup_banner_8ca9d4bb8a.png)

更喜欢线下活动？我也是！一定去看看我们的 [Meetup.com](https://www.meetup.com/members/342570096/) 群组。我们正在全世界铺开新的群组，所以留意你所在的城市；你也可以在 [Twitter](https://twitter.com/vtimd)、[Slack](https://clickhouse.com/slack) 或[邮件](mailto:tim.davis@clickhouse.com)上找到我，告诉我下一次 Meetup 应该办在哪。

---

所以你看，学习 ClickHouse、寻求 ClickHouse 帮助，或者只是和社区互动、学点新东西，途径非常多。和往常一样，如果你有任何问题，或者只是想聊聊有意思的东西，随时联系我！

> 💡 **译注**：为什么这类「资源清单」值得认真排优先级？技术产品的上手成本往往不在产品本身，而在**信息的组织方式**：Academy 给的是「有顺序的框架」，文档给的是「可检索的细节」，Slack/Reddit 给的是「别人踩过的坑」，三者解决的是完全不同的问题。新手最常见的低效做法是一上来就泡在社区里问问题——因为缺少框架，连该问什么都不知道，问出来的问题也搜不到答案。先课程、再文档、最后社区，这个顺序其实是在用最便宜的方式建立检索所需的词汇表。

## 总结

- **入门顺序有讲究**：先 ClickHouse Academy 建立整体框架，再靠文档查细节，最后才用 Slack、Reddit 这类社区补实战经验。顺序反了会一直问「不知道该怎么问」的问题。
- **免费资源被严重低估**：Academy 是免费且体系化的课程，作者特意强调「太多人根本不知道我们有这个东西」——这本身就是一个信息差。
- **评价文档只看三条**：有没有 quickstart、更新是否及时、是否容易读懂。这三条过不了，后面投入的时间基本都会白费。
- **社区的正确用法是「先搜后问」**：Reddit 和 Slack 的历史问答覆盖了绝大多数常见问题；Slack 约 4000 人，且能直接触达产品的实现者。
- **线下 Meetup 仍然有独立价值**：视频和文档解决「知识传递」，线下活动解决「人和人的连接」，两者不能互相替代。
- **适用边界**：这是一篇 2023 年 7 月的入职随笔，文中的链接结构（如 `/docs/en/...`）与频道规模都带有当时的时间印记，具体入口以官网当前版本为准。
