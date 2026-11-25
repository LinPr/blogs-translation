# 我第一次线下参加 KubeCon + CloudNativeCon NA（芝加哥 2023）的经历

> 原文标题：My KubeCon + CloudNativeCon NA Chicago 2023 Experience
> 原文链接：https://www.cncf.io/blog/2023/11/28/my-kubecon-cloudnativecon-na-chicago-2023-experience/
> 发布日期：2023-11-28
> 原文作者：Atulpriya Sharma

---

## 核心要点

- KubeCon NA 2023 于 11 月 7–9 日在芝加哥 McCormick Place 举办，11 月 6 日为第 0 天，留给项目会议与同场活动。
- 作者凭 Linux Foundation 的 **Dan Kohn Scholarship** 首次线下参会；身份是 Paralus 维护者 + CNCF Hyderabad 社区组织者。
- 会前一天有 **Cloud Native Rejekts**（第 8 届），专门给 KubeCon 落选演讲者提供舞台；KubeCon 的演讲录取率约 **10–12%**。
- 会议固定格式：每天开场是基金会领导层 keynote + 厂商演讲 + 项目更新，随后是社区投稿的各类演讲，风格从硬核技术到社区文化都有。
- 议程外的主线是「见人」：项目展位、解决方案展示、CNCF Ambassador 早餐会是作者认为最有价值的部分。
- 缺点也很直白：Wi-Fi 与餐食都「本可以更好」，素食选择尤其有限；议程太密容易顾此失彼，好在演讲都有录像。

## 导读

这不是一篇技术稿，而是一份第一人称的参会记录：一个第一次线下参加 KubeCon 的开发者大使，把会前 Rejekts、第 0 天的项目会议、三天主会的 keynotes / 演讲 / 展位、以及 ambassador 专属环节按时间顺序讲了一遍。它的价值不在技术结论，而在于给「第一次去 KubeCon 该期待什么、该把时间花在哪」提供一个真实样本——作者自己的答案很明确：演讲可以补看录像，见人不能补。文末顺带提到了 2024 年的巴黎与印度两站。

---

我想现在读这篇文章的多数人都已经知道：我线下参加了 KubeCon 芝加哥——*我的第一次线下 KubeCon！*

如果你不知道也没关系，往下读就好，我会把 KubeCon 是什么、以及我第一次线下参会的体验全部讲给你。过去几周很忙，因为我在芝加哥参加 KubeCon，所以博客上更新不多。

不过会议已经结束，我也终于回到家，是时候恢复写作，把[我第一次出国旅行](https://socialmaharaj.com/2023/11/26/my-first-international-trip-usa/)的经历，以及我线下参加 KubeCon 的体验，都写进这篇博客里。

## KubeCon 是什么？

[KubeCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 是**全球最大的 Kubernetes 会议**。用最简单的话说，Kubernetes 让我们能在云上运行应用，并让应用具备可扩展性和灵活性。*（如果这段出现在别的技术博客上，这个定义会完全不一样！）*

这场会议由 **[The Linux Foundation](https://www.linuxfoundation.org/)** 联合 **[Cloud Native Computing Foundation](https://cncf.io/)** 组织。会议有两大站：一站每年 11–12 月在美国举办，另一站每年 4–5 月在欧洲举办。

CNCF 总经理 Priyanka Sharma 在 KubeCon 芝加哥站演讲。

我是在[开始做开发者大使（developer advocate）](https://socialmaharaj.com/2022/05/06/new-job-as-a-developer-advocate/)之后，才在云原生领域接触到 Kubernetes 及相关技术的。在此之前，我对技术世界的这一面一无所知，直到最近两年才了解。也是在这时我知道了 KubeCon。我以线上的方式参加过几场，从未线下到场。但这次不一样——我第一次线下参加了 KubeCon 芝加哥！

这得益于 **Dan Kohn Scholarship**——The Linux Foundation 为开源项目维护者、以及出于多元与包容等目的设立的奖学金。我是 Paralus 的维护者，同时是 [CNCF Hyderabad](https://community.cncf.io/hyderabad/) 的组织者。非常感谢基金会让我能线下参会。

> 💡 **译注**：Dan Kohn 是 CNCF 的前执行董事、KubeCon 规模化的主要推手，于 2020 年去世，这项奖学金以他的名字命名。它覆盖的正是「有贡献但掏不起机票酒店」的那批人——维护者、学生、以及多元背景的社区成员。之所以值得单独提一句，是因为很多人以为参会必须自费或由公司出钱，而这条渠道每年的申请窗口就在会前几个月，错过只能等下一年。

## 先说说 Rejekts

在讲 KubeCon 之前，我想先聊聊另一场会议：**Cloud Native Rejekts**。如今已是第 8 届，Rejekts 已成为一场颇受追捧的会议，就在 KubeCon 之前举办。

Rejekts 的整个想法，是为那些投稿 KubeCon 但未被选中的演讲者提供舞台。*PS：KubeCon 的演讲录取率大约在 10–12%，所以你懂的，想在 KubeCon 上讲一场很难！*

你猜怎么着，这次 Maharaj 的演讲被 Rejekts 选中了！所以我提前几天到了芝加哥，在 Rejekts 演讲，也是第一次在现实中见到一些很棒的人！我讲的是 Istio 这类服务网格中的混沌工程。你可以[读这篇博客](https://www.infracloud.io/blogs/making-istio-reliable-using-litmuschaos/)，或看下面嵌入的演讲视频。

## KubeCon 芝加哥 2023——回顾

说回 KubeCon。今年的 KubeCon NA 于 11 月 7–9 日在风城芝加哥举办，第 0 天留给项目会议和同场活动。在讲今年活动的细节之前，先说说 KubeCon 的形式。

我的 KubeCon 体验

### KubeCon 的形式

这场会议有固定套路：先是由基金会领导团队做 **keynote**，随后是业内知名人士谈**云原生与 Kubernetes**，以及来自不同 CNCF 项目的更新。这套仪式在会议的每一天都会重复。

之后是当天其余时段的演讲。这些演讲由来自全球、背景与经验各异的人投稿，内容从核心技术概念、动手实践，到社区与文化相关的话题都有。所以是一个很完美的混合。

KubeCon 芝加哥 2023 的小组讨论

除演讲之外，还有**项目与解决方案展示（project and solutions showcase）**，不同的组织、团体在这里展示他们的项目，帮助观众更了解这些项目。学习固然是重要的部分，但真正抢风头的往往是这些会议上发的**周边（swag）**。从笔记本贴纸、T 恤到乐高套装甚至 PlayStation，送出的周边数量惊人。所以你会看到项目展位前挤满了人 😉

KubeCon 芝加哥的解决方案展示区

## 我在 KubeCon 芝加哥的体验

会议安排在 7–9 日，地点是巨大的 **McCormick Place**，第 0 天（*11 月 6 日*）留给项目会议和其它同场活动。下面是这几天会议的快速概览，以及期间发生的所有事。

### 第 0 天——项目会议

Maharaj 也是平台工程工作组（platform engineering working group）的一员，所以我参加了项目会议，在会上讲了工作负载规约（workload specifications）。这场会议既有趣又令人兴奋，因为我终于见到了过去几个月只在 Zoom 里交流的团队。*是的，Maharaj 也能聊技术！* 下面是演讲视频。

除此之外，我还参加了 BackstageCon 的一些演讲，人们在那里谈平台工程和 Backstage。虽然我只参加了下半场，但从分享的案例里学到了不少平台工程的东西。

### 第 1 天：Keynote、演讲与会议

进入 KubeCon 芝加哥的第一天，我们以 CNCF 总经理 Priyanka Sharma 的 keynote 开场，她演示了**在 Kubernetes 上使用 LLM**。随后是其它赞助商演讲和项目更新。

之后我去听了几场[与平台工程相关的演讲](https://kccncna2023.sched.com/overview/type/Platform+Engineering)。我参加了几场，人们讲了平台工程的细节、实施经验等等。这一天我还有几个客户会议，所以相当忙。

Maharaj 在去听演讲的路上！图片来源：CNCF

### 第 2、3 天：演讲与项目展示

第二天和第三天类似，都以一些有意思的 keynote 开场，随后是演讲与分会场。不同之处在于，因为我是一名 [CNCF ambassador](https://www.cncf.io/people/ambassadors/)（*全球 200 多位 CNCF ambassador 之一*），有一天安排了**专属早餐会**。这是结识社区其它领导者、了解他们正在做的出色工作的绝佳机会。

与 200 多位全球 ambassador 的早餐会。

我也在 KubeCon 芝加哥的各个**项目展位和解决方案展示区**见了人。有些是和我一起工作的伙伴，能线下叙旧很开心；也有一些是我新了解到的新项目。*PS：我不否认，我也收集了很多周边！*

除此之外，三天都有免费 Wi-Fi 和餐食，但这两者本都可以更好。尤其是餐食——考虑到我是素食者，选择本可以丰富得多。

项目展位与展示区。图片来源：CNCF

总结一下，**线下参加 KubeCon 芝加哥是一次很棒的体验**。对我来说最好的部分，是见到了我的客户和其它业界领袖——此前我们只在 Slack 和邮件里交流过。和他们讨论项目更新、未来路线图，也更了解他们本人，这些都很有价值。*我现在知道谁喜欢猫，谁想去印度旅行了！*

了解一个人本身要好得多，这有助于巩固关系。除此之外，这也是一座学习宝库。我不撒谎，它确实让人应接不暇。要发生的事情太多，我甚至错过了几个原本打算去听的演讲 🙁 但好在这些都有录像，我之后可以回看。

## 下一站：2024 巴黎 KubeCon EU

是的，社区里所有人都知道下一场 KubeCon 将于 2024 年在巴黎举办。*PS：2024 年印度也会有一场！* 我相信那一场也会和这次一样精彩。**Maharaj 会参加 2024 巴黎的 KubeCon EU 吗？** 这个嘛，时间会给出答案。我还得从会后假期里回过神来，才能头脑风暴下一场 KubeCon 可以投的演讲题目，并希望它被选中。

如果你是这博客的老读者，肯定在想：这篇 KubeCon 芝加哥之行里「吃和玩」的部分呢？可以去看看 [Instagram highlights](https://www.instagram.com/s/aGlnaGxpZ2h0OjE4MDE5Njc1MTc3ODA4MTQ2?story_media_id=3227225025593341740_1738999254&igshid=MzRlODBiNWFlZA==)，或者等我后续的博客——我会写我在芝加哥和纽约做的所有事 *（是的，会议结束后我在纽约待了几天逛城市，因为这是我第一次出国旅行！）*

关于我参加 2023 年 KubeCon NA 芝加哥的经历，这篇博客差不多就到这里。再次感谢 The Linux Foundation 和 CNCF 促成并帮助我线下参加 KubeCon。想了解更多 KubeCon 或技术相关的内容，可以在 [@TheTechMaharaj](https://twitter.com/TheTechMaharaj) 找我。美食与旅行的更新、建议等等，老规矩，在 Twitter 上 DM [@Atulmaharaj](https://twitter.com/Atulmaharaj)、在 [Instagram](https://instagram.com/Atulmaharaj) 上 DM，或者[联系我](https://socialmaharaj.com/get-in-touch/)。

---

## 总结

- **这类文章的正确用法是「参会规划参考」**：作者给出的时间结构（Rejekts 在会前、第 0 天项目会议、三天主会 keynotes 开场）就是 KubeCon 的典型节奏，第一次去的人可以据此排日程。
- **「见人」是线下参会的不可替代项**：作者的判断是演讲错过可以看录像，而与维护者、客户、ambassador 的面对面交流无法补看——这也是他给「该把时间花在哪」的答案。
- **Rejekts 是一条被低估的路径**：KubeCon 录取率只有 10–12%，Rejekts 专收落选演讲，且就在会前举办，对新人讲者是比 KubeCon 主会现实得多的入口。
- **奖学金是降低参会门槛的实际渠道**：Dan Kohn Scholarship 面向开源维护者与多元包容目标群体，本文作者正是以 Paralus 维护者身份申请到的；有需要的人应提前关注申请窗口。
- **注意会场的现实问题**：Wi-Fi 与餐食（尤其素食）在大型会议上是常见短板，作者明确点出了这两点；对行程较满的人来说，提前规划用餐与网络备份方案比抱怨更有用。
