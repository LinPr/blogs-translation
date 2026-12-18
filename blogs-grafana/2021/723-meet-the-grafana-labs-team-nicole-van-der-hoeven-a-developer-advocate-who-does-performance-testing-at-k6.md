# 认识 Grafana Labs 团队：在 k6 做性能测试的开发者布道师 Nicole van der Hoeven

> 原文标题：Meet the Grafana Labs team: Nicole van der Hoeven, a developer advocate who does performance testing at k6
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-nicole-van-der-hoeven-a-developer-advocate-who-does-performance-testing-at-k6/
> 发布日期：2021-08-14

---

## 核心要点

- Nicole van der Hoeven 在 k6 担任 Developer Advocate，但她的本职是性能测试工程师——写压测脚本和代码，同时产出博客、视频与演讲。
- 她是在 k6 于 2021 年 6 月被 Grafana Labs 收购时「顺带」加入的，加入前几个月才得知这个消息。
- 她的开源贡献集中在 k6 生态：维护同事 Simon Aronsson 写的 k6 chaos engineering 扩展 `xk6-chaos`，并给 Poké API 应用加上混沌实验。
- 她转向开发者关系（DevRel）的动机很务实：做性能测试顾问时反复回答同样的问题，把答案公开写出来效率高得多。
- 她会说七种语言（他加禄语、英语、荷兰语、西班牙语、世界语、德语、法语），生活坐标是荷兰马斯特里赫特。

## 导读

这是一篇团队人物介绍，回答的是「k6 被 Grafana Labs 收购之后，新同事是什么样的人」。被访者不是典型工程师：她是性能测试出身、自称「不是开发者」的布道师，日常在「写代码」和「做内容」之间各占一半。读完之后你能知道她在 k6 生态里的具体产出（chaos 扩展、示例应用）、她对 DevRel 这个角色为什么存在的判断，以及她那句「视频是最诚实的表达形式」背后的取舍。

---

随着 Grafana Labs 不断成长，我们希望你认识那些正在打造你所使用的好东西的团队成员。来看看我们最新的周五团队档案。

## 认识 Nicole！

**姓名：** Nicole van der Hoeven

**目前所在地/时区**

我目前住在荷兰的马斯特里赫特（Maastricht）。四年前我和丈夫从澳大利亚的墨尔本搬到这里。

**你在 Grafana Labs 做什么？**

我是 [k6](https://k6.io) 的 Developer Advocate，但我其实不是开发者——我是性能测试工程师！我猜大概没有「Performance Tester Advocate」这种头衔吧？我的工作一半是工程、一半是内容创作：我写压测脚本和代码，但我也写博客、做视频、做演讲。几个月前 [k6 被收购](https://grafana.com/about/press/2021-06-17-grafana-labs-brings-modern-open-source-load-testing-to-observability-with-acquisition-of-k6/)时，我才知道自己要加入 Grafana Labs，不过我很高兴能加入这个团队！我在 Grafana Labs 遇到了一些有趣又有干劲的人，非常期待与他们合作。

**你参与哪些开源项目？**

我算是个刚起步的开发者，还在学习社会化协作（social coding）的门道。最近我贡献过的一些东西包括：一个 [k6 的混沌工程扩展](https://github.com/nicolevanderhoeven/xk6-chaos)（由我那位才华横溢的同事 [Simon Aronsson](https://github.com/simskij) 创建）、一个我给它加上了混沌实验的、名叫 [Poké API](https://github.com/nicolevanderhoeven/pokeapi) 的应用，以及[一个 Python 脚本](https://github.com/nicolevanderhoeven/readwise2directory)，用来把我 Kindle 上的高亮推送到我常用的笔记应用 [Obsidian](https://obsidian.md)。

> 💡 **译注**：这里的 `xk6-` 前缀不是随手起的名字。k6 的扩展机制在 2021 年时是「编进二进制」而不是「运行时加载插件」，所以社区扩展统一用 `xk6-<name>` 命名、需要用户自己用 `xk6 build --with github.com/...` 重新编译一个带扩展的 k6 可执行文件。这也解释了她为什么把「给 Poké API 加混沌实验」当作学习项目——门槛不在写 Go 代码，而在走通这套构建流程。

**你的 GitHub 和 Twitter 账号是？**

GitHub：[nicolevanderhoeven](https://github.com/nicolevanderhoeven)

Twitter：[n\_vanderhoeven](https://twitter.com/n_vanderhoeven)

**空闲时间你喜欢做什么？**

我每周玩八小时《龙与地下城》（Dungeons & Dragons），给一切都[记多得离谱的笔记](https://notes.nicolevanderhoeven.com/Fork+My+Brain)，还会拍 vlog 记录[我（疫情前）的旅行](https://www.youtube.com/c/luckydippers)。

*我某局《龙与地下城》里的战斗地图。*

**你最喜欢的新玩意儿或科技玩具是？**

我的新 Rødecaster Pro，一台音频调音台，它已经迅速成为我音视频制作流程中不可或缺的一部分。它占据了我桌面上大量宝贵空间，但绝对值得！

*我目前的桌面布置，包括从笔记本电脑下方探出头来的 Rødecaster Pro（右上角）。*

**你工作中最棒的部分是什么？**

我进入开发者关系（Developer Relations）和布道这个领域，是因为我意识到：作为性能测试顾问，我总在被问同样的问题、解决同样的问题。于是我开始把自己的经验分享到网上，结果发现这样效率高得多。与其在现场一个个地反复解释，为什么不把更周全的解释发到网上、从而可能帮到无限多的人呢？我工作中的很大一部分是把技术概念简化、让初学者也能理解，而我也很喜欢通过创作「我当年还是初学者时想找的那种内容」来帮助别人。

这是我的一个 YouTube 视频：[A tester's overview of Grafana Labs open-source projects](https://www.youtube.com/watch?v=_DB-lNZW7LQ)

**你最近一次追剧是什么？**

我把 [Critical Role](https://www.youtube.com/c/criticalrole) 的两季战役全部追完了——那是一群配音演员玩《龙与地下城》的直播，观看时长超过 1000 小时。完全值得！

**你有什么超能力？**

我会说好几种语言：他加禄语（我的母语）、英语、荷兰语、西班牙语、世界语、德语和法语——按这个顺序、熟练程度各不相同。我也在学、并且学过更多语言，但还没自信到敢说自己「会说」它们！我选择旅行目的地时，会看我对学当地语言有多感兴趣。

**你的 Zoom 虚拟背景是什么，为什么？**

我不用虚拟背景。我最喜欢视频的一点是，它是最诚实的表达形式：写作、播客和摄影都远比视频更容易被编辑。我喜欢我的家庭办公室能透露我是谁、我喜欢什么，而我永远不会想掩盖这一点——连同那些乱糟糟的部分一起。

---

## 总结

- **头衔与本职的错位值得注意**：Developer Advocate 在 k6 这个位置上的实际内容是「一半工程、一半内容」，而不是纯市场角色——她的说服力来自真的会写压测脚本。
- **DevRel 的正当性论证很具体**：不是「帮公司做营销」，而是「把一对一答疑变成一对多发布」。这是判断一个 DevRel 角色好坏的实际标准。
- **她的开源贡献方向与角色一致**：`xk6-chaos` 与 Poké API 上的混沌实验，都是「把性能测试概念做成别人能直接跑的例子」，属于教学性产出。
- **适用边界**：这是人物访谈，不含技术方案或版本信息；文中提到的 k6 收购时间（2021 年 6 月）是文章自身给出的背景，不代表 k6 当前的产品状态。
