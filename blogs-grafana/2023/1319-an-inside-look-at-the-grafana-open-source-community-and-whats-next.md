# 深入看看 Grafana 开源社区，以及接下来的计划

> 原文标题：An inside look at the Grafana open source community and what’s next
> 原文链接：https://grafana.com/blog/an-inside-look-at-the-grafana-open-source-community-and-whats-next/
> 发布日期：2023-10-14

---


## 核心要点

- 这个模型如下图所示，分为 4 个阶段，代表社区内逐级升级的参与程度
- 该法则指出，多数社区都存在参与不平等：90% 的成员是被动的，9% 是间歇性贡献者，1% 是重度贡献者
- 因为我们为自家社区构建的模型有 4 个阶段，而基准模型只有 3 个，所以把中间两个阶段合并计算：阶段 1 与阶段 2 合计预期占 9%
- 7 万人大概就是这个样子
- %3Aquality(90)%2F&w=3840&q=75)

## 导读

开源社区对 Grafana Labs 很重要，我们希望更好地理解社区如何运转，以便提供支持。我们也重视透明文化，努力在公开场合谈论开源社区时，与我们内部讨论的方式保持一致。（全文分 4 个小节展开。）

---

因此，在这篇文章里，我想描述 Grafana Labs 如何看待并度量自己的开源社区，同时给出一份简短的「社区现状」概览。

不过在此之前，我们得先说明对社区如何运作的看法，好让大家清楚我们究竟想度量或改进什么。社区在某种程度上是这样一个成长过程：人们在使用软件的同时[「公开学习（learning in public）」](https://grafana.com/blog/2023/09/22/learning-in-public-how-to-speed-up-your-learning-and-benefit-the-oss-community-too/?pg=blog&plcmt=body-txt)，并把所学回馈出去，让别人也能这样做。当你把这种动态与一组特定技术（比如 Grafana、Prometheus、Kubernetes）结合，就得到了我们想理解并改进的那种社区。

> ### 建设 OSS 社区：系列文章
>
> 本文是我们关于 OSS 社区及其繁荣要素系列文章中的一篇。看看这些其他文章以了解更多：
>
> [什么造就了一个好的开源社区？](https://grafana.com/blog/2023/09/01/what-makes-a-good-open-source-community/?pg=blog&plcmt=body-txt)
>
> [为什么「良好的回复能力」在开源社区很重要](https://grafana.com/blog/2023/09/08/why-good-reply-game-matters-in-open-source-communities/?pg=blog&plcmt=body-txt)
>
> [公开学习：如何加速自己的学习，同时让 OSS 社区受益](https://grafana.com/blog/2023/09/22/learning-in-public-how-to-speed-up-your-learning-and-benefit-the-oss-community-too/?pg=blog&plcmt=body-txt)

## 一个刻画 OSS 社区的模型

我们构建了一个模型，试图从成员视角刻画一个好社区是什么样子，重点是我们要看到的成果：富有成效的协作。

这个模型如下图所示，分为 4 个阶段，代表社区内逐级升级的参与程度。我们选择了 [90/9/1 法则](https://www.nngroup.com/articles/participation-inequality/)作为某种基准，用来衡量我们做得如何。该法则指出，多数社区都存在参与不平等：90% 的成员是被动的，9% 是间歇性贡献者，1% 是重度贡献者。

因为我们为自家社区构建的模型有 4 个阶段，而基准模型只有 3 个，所以把中间两个阶段合并计算：阶段 1 与阶段 2 合计预期占 9%。

我们的开发者关系（developer advocacy）团队使用一款叫 [Common Room](https://www.commonroom.io/solutions/developer-relations/) 的社区智能工具来度量这些数字。Grafana 社区聚集在许多不同地方 —— 主要是我们的[社区站点](https://community.grafana.com/?pg=blog&plcmt=body-txt)，还有[社区 Slack 频道](https://slack.grafana.com/?pg=blog&plcmt=body-txt)，以及 Twitter、Reddit、Stackoverflow 等许多其他场所。Common Room 让我们能跟踪所有这些渠道里发生的事情，整体感知社区在讨论什么。每当有人发帖或回复，就会获得一定数量的影响力分值（impact points）。随后我们可以用这些分值粗略度量每个人（包括开发者关系团队和所有其他 Grafana Labs 员工）对社区的贡献。影响力分值本身其实没什么意义；因为并非所有帖子都等值，它只是整体活跃度的一个笼统信号。

%3Aquality(90)%2F&w=3840&q=75)

这个模型反映了我们的看法：多数社区成员会从提问、寻求帮助开始，只有到后来（当他们构建出解决自己需求的东西之后）才有能力回馈，成为别人技术难题的解决方案的一部分。

## 度量方法

我们依据影响力分值的阈值把个人划入上述 4 个阶段之一，层级越高所需的活跃度越高。这些阈值多少有些随意，但我们试图遵循「参与度递增」模型：如果一位成员只贡献过一次，他是否会再发帖是不确定的；但如果他已发帖 30 次，那么第 31 次很可能也会贡献，因为这已成了他的习惯。

我们只统计过去一年内在社区中活跃的人；因此，如果你一年内什么都没发，就不计入这些数字。另外，这些数字也不包含*所有 Grafana 用户*，只包含参与 OSS 社区的人。

我们清楚自己的方法并不完美：社区参与有许多美好的形式 —— 比如办 meetup、在会议上演讲、参加线下活动 —— 这些数字并未完全覆盖。但从方向上看，我们认为这个模型展示的社区规模在真实整体规模的几个百分点之内，能给我们一个不错的信号，说明社区在往哪个方向走。

## 我们社区的现状

那么，截至 2023 年 10 月 1 日，Grafana 社区是这样的：

%3Aquality(90)%2F&w=3840&q=75)

我们的活跃社区有 71,366 名用户，他们参与过 Grafana 的部分 OSS 社区论坛与相关活动。这相当于一座体面的小城，也足够填满慕尼黑的安联球场（Allianz Arena）。7 万人大概就是这个样子：

%3Aquality(90)%2F&w=3840&q=75)

看到这么多人在 Grafana 的大帐篷下取得成就，既令人印象深刻也令人鼓舞，但我们还没完。你会注意到，我们并未达到想要的 90/9/1 比例。初学者比我们希望看到的更多，能达到阶段 3 并有资格申请 [Grafana Champion](https://grafana.com/blog/2023/08/17/introducing-the-grafana-champions-program-celebrating-our-open-source-community/?pg=blog&plcmt=body-txt) 的人则偏少。我们还有硬仗要打。

那么我们要怎么做？以下是我们眼下正在做的 3 件事：

1. **我们相信更好的文档、教程与参考资料能让更多人成功，所以我们正全力让这些东西更易得。** 如果一位刚接触可观测性领域的人受挫或困惑后不再继续，他就永远不会成为优秀的社区成员。
2. 我们专门启动了 [Champions 计划](https://grafana.com/community/champions/?pg=blog&plcmt=body-txt)，用于表彰和鼓励我们领域最优秀的贡献者。如果你在社区里待过，很可能已经见过这个计划里的人。他们是让整件事运转起来的关键部分。**我们计划在彰显贡献方面做更多事情。**
3. 未来几个月我们将调整网络呈现的一些方面。**我们希望为社区的聚集地、求助与支援提供一套更聚焦的选项。** 现状是社区分散在许多不同渠道，把人摊薄了，也提高了你提的问题没人看到的概率。我们想把人们引导到正确的地方 —— 也就是彼此身边。

这些举措背后的原则很简单：第一，OSS 社区建立在人们用某项技术把事办成的成功之上，所以改进社区要从改进 Grafana 开始。第二，认可与 [egoboo](https://en.wikipedia.org/wiki/Egoboo)（自我满足感）很重要。当人们做出很棒的工作，他们理应听到称赞。我们相信，把时间和注意力放在你希望看到更多的事情上很重要。

下图示意这个四阶段参与模型与 90/9/1 基准的对应关系：

```
   阶段 1            阶段 2            阶段 3            阶段 4
 ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
 │  提问者  │───▶│ 偶尔回答 │───▶│ 稳定贡献 │───▶│  Champion│
 │  ask     │    │ answer   │    │ contribute│   │  领导者  │
 └──────────┘    └──────────┘    └──────────┘    └──────────┘
      │                └──────┬───────┘               │
      │  90% 被动              │ 9%（阶段1+2 合计）    │ 1% 重度
      ▼                       ▼                       ▼
 ┌─────────────────────────────────────────────────────────┐
 │            90 / 9 / 1 参与度基准（理想分布）             │
 └─────────────────────────────────────────────────────────┘
                    现实：初学段偏多，阶段 3 偏少
```

模型的用意不是给人贴标签，而是定位「漏斗在哪一段漏水」——目前漏点就在从阶段 2 到阶段 3 的跃迁上。

> 💡 **译注**：Common Room 这类社区智能工具的做法是把 Slack、论坛、Twitter、Reddit、Stack Overflow 等渠道的账号统一关联到「同一个人」，再对发帖、回复等行为加权算影响力分值。所以文中强调它只是「活动量的粗略信号」，而非贡献质量的度量。

## 我们想听听你的反馈！

我们希望让 Grafana 社区尽可能地适合每个人，无论背景、能力、经验或其他条件如何。我们非常在意这件事，因为 Grafana 成功的大部分来自社区，我们也努力善待社区。我们诞生于开源社区，也打算一直留在那里。

当然，我们并不完美。如果你对 Grafana 社区如何运转、或我们如何能做得更好有想法或评论，我们非常想听。去我们的 [Grafana 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)开始吧 —— 也欢迎 @davidallen5 找我，聊聊你对本文或 OSS 社区的任何想法。

本文也反映了我们在 Grafana Labs 的[部分核心价值观](https://grafana.com/blog/2020/12/09/the-7-cultural-values-that-drive-grafana-labs/?pg=blog&plcmt=body-txt) —— 也就是：帮助彼此成长、默认开放透明地分享、把 OSS 留在我们的 DNA 里。

如果这些价值观与你共鸣，我们在招人！看看我们的[招聘页面](https://grafana.com/about/careers/?pg=blog&plcmt=body-txt)，了解在 Grafana Labs 工作是怎样的，包括我们如何看待[远程办公](https://grafana.com/blog/2023/05/12/inside-grafana-labs-remote-first-is-relationship-first/?pg=blog&plcmt=body-txt)以及作为 Grafanista 的一些福利。你也可以浏览我们的[开放职位](https://grafana.com/about/careers/open-positions/?pg=blog&plcmt=body-txt)，看看是否有适合你的机会。

---

## 总结

**关键结论**

- 这个模型如下图所示，分为 4 个阶段，代表社区内逐级升级的参与程度
- 该法则指出，多数社区都存在参与不平等：90% 的成员是被动的，9% 是间歇性贡献者，1% 是重度贡献者
- 因为我们为自家社区构建的模型有 4 个阶段，而基准模型只有 3 个，所以把中间两个阶段合并计算：阶段 1 与阶段 2 合计预期占 9%

**行文脉络**

- 一个刻画 OSS 社区的模型
- 度量方法
- 我们社区的现状
- 我们想听听你的反馈！

*（本段由正文结构与核心要点自动整理。）*
