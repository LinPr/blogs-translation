# HackUPC 2025 上的数据叙事：庆祝 3 个用 Grafana 打造的学生黑客松项目

> 原文标题：Data storytelling at HackUPC 2025: Celebrating 3 student hackathon projects powered by Grafana
> 原文链接：https://grafana.com/blog/data-storytelling-at-hackupc-2025-celebrating-3-student-hackathon-projects-powered-by-grafana/
> 发布日期：2025-09-12

---


## 核心要点

- 活动吸引了来自全球 700 多名充满热情的科技学生，他们都在 36 小时的创意爆发中与时间赛跑，构建 Web、移动与硬件项目
- 团队是从零学会用 Grafana 的，他们在 36 小时内把这么一个复杂想法变成现实——这份坚持值得极大的骄傲
- 作为 Grafana Labs 的 developer advocate——我们一直是黑客松的坚定支持者——能在 HackUPC 2025 中担任导师与评委是我的荣幸
- 具体来说，这组黑客想探究工业发展（SDG 9）、负责任的消费（SDG 12）、气候行动（SDG 13）之间的联系，以及它们对地球与人类健康的影响
- 成果是一个综合性的 Grafana dashboard，可视化工业革命与人类活动对 CO2 排放、气候趋势与健康的历史影响

## 导读

今年早些时候，Grafana Labs 很自豪地成为 [HackUPC](https://hackupc.com/) 的赞助商——这是欧洲最大的学生黑客松之一，在 [BarcelonaTech](https://www.upc.edu/en) 举办。活动吸引了来自全球 700 多名充满热情的科技学生，他们都在 36 小时的创意爆发中与时间赛跑，构建 Web、移动与硬件项目。（全文分 4 个小节展开。）

---

作为 Grafana Labs 的 developer advocate——我们[一直是黑客松的坚定支持者](https://grafana.com/blog/2024/03/01/grafana-labs-hackathon-projects-where-are-they-now/?pg=data-storytelling-at-hackupc-2025-celebrating-3-student-hackathon-projects-powered-by-grafana&plcmt=in-text)——能在 HackUPC 2025 中担任导师与评委是我的荣幸。我们的挑战主要聚焦于**可持续性**主题，请一组学生借助 Grafana 提升人们对[联合国可持续发展目标（SDGs）](https://sdgs.un.org/goals)的关注。

这里要点名感谢 Grafana Labs 资深软件工程师、[CNCF 环境可持续性技术咨询组（TAG ENV）](https://tag-env-sustainability.cncf.io/)贡献者 Niki Manoledaki，是他启发了这个与可持续性相关的挑战！

我们这组学生可以用两种方式应对挑战：用开放数据创建有说服力的[数据可视化](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt)，揭示有意义的趋势；或者开发一个创新的 [Grafana app plugin](https://grafana.com/grafana/plugins/plugin-catalog/?pg=blog&plcmt=body-txt)，为他们选定的 SDG 提供独特的洞察或功能。

看到这些黑客如何用创造力应对全球性问题、展示数据的力量，非常鼓舞人心。本文中我们回顾并庆祝这次活动中诞生的一些 Grafana 黑客松项目。

![Grafana Labs 为 HackUPC 准备的幻灯片，深色网格背景上写着「Green Grafana Essentials: Data, Visualizations, and Plugins」](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1120%2F37ac405eca%2Fgreen-grafana-slide.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

## 项目 Graf-Anna：追踪全球气候与健康趋势

[Graf-Anna](https://devpost.com/software/graf-anna) 背后的团队想讲一个数据驱动的故事，来说明 SDG 所描述的气候变化的紧迫性，并且认识到 Grafana 是实现这个目标的强大工具。

具体来说，这组黑客想探究工业发展（[SDG 9](https://sdgs.un.org/goals/goal9)）、负责任的消费（[SDG 12](https://sdgs.un.org/goals/goal12)）、气候行动（[SDG 13](https://sdgs.un.org/goals/goal13)）之间的联系，以及它们对地球与人类健康的影响。成果是一个综合性的 Grafana dashboard，可视化工业革命与人类活动对 CO2 排放、气候趋势与健康的历史影响。这是一个出色的教育工具，用历史数据与实时数据共同构建了一个有说服力的叙事。

在下图的 Grafana dashboard 中，团队追踪了全球排放、温度变化、自然灾害、人均 CO2 与预期寿命的趋势。

![Graf-Anna 项目的 Grafana dashboard，含多张关于 CO2 水平、灾害与预期寿命的图表。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1450x814%2Fe79bcbd1c4%2Fgraf-anna-health-and-global-trends-dashboard.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

他们还追踪了[土地使用](https://ourworldindata.org/land-use)、各国当前的世界排放，以及森林砍伐带来的 CO2 排放。

![Graf-Anne 项目的 Grafana dashboard，世界地图上用绿色标记显示排放量，柱状图显示西班牙、美国、加拿大与中国的森林砍伐 CO2 排放。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1450x550%2F8ebfed3285%2Fland-use-and-emissions-dashboard.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

最后，他们做了一个结论 panel，把数据中的关键要点拆解出来。

![一个 Grafana panel 详述气候变化的影响：排放、全球排放轨迹、预期寿命、森林砍伐与可持续行动。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1447x555%2F0785ce0d8c%2Fgraf-anna-conclusion-panel.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

Graf-Anna 背后的团队从一开始就有相当宏大的目标。他们最初想构建一个带高级功能的自定义 Grafana app plugin，包括集成 LLM 来生成洞察。然而他们遇到了一些技术困难，也撞上了时间限制，于是被迫改变策略。他们决定改为搜集、整合并可视化已有数据，讲一个清晰的故事——这本身已经是一项不小的成就。

他们的项目再次印证了 Grafana 数据可视化作为叙事工具的力量，**即使不写自定义代码也一样**。这是一个在过程中学习和调整的绝佳例子，而这也正是黑客松的意义所在。

## Peaceful Protest Tracker：面向可持续发展的洞察

Graf-Anna 聚焦的是全球气候趋势，另一支团队则用数据应对另一个不同的现实问题。[Peaceful Protest Tracker: Headlines vs. Reality](https://devpost.com/software/peaceful-protest-tracker) 项目致力于促进和平包容的社会、为可持续发展提供有问责的机构，这与 [SDG 16](https://sdgs.un.org/goals/goal16) 一致。团队希望把自己在 Web 开发、AI 与数据可视化方面的技能用在一个有感染力、贴近个人的话题上——灵感来自塞尔维亚一次悲惨的铁路坍塌事故之后，那些令人困惑、常常相互矛盾的新闻报道。

他们的方案是一个动态的 Grafana dashboard，近乎实时地可视化抗议活动如何展开，数据从多家媒体抓取。这个 dashboard 用一张半实时的地图标出抗议地点。

![一个 Grafana dashboard 展示塞尔维亚的抗议数据，含地图、抗议详情，以及对比政府媒体与独立媒体报道的折线图。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x886%2Fc9b1af44f7%2Flocation-of-protests-dashboard.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

它还包含情感分析与关键词使用对比等功能，构成了一个用数据讲故事的强有力范例。

![一个 Grafana dashboard 展示饼图、折线图与统计，涉及学生指标、州提及次数与媒体中的参与人数估算。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x806%2F0c300e0e76%2Fsentiment-analysis-dashboard.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

这是一个雄心非常大的项目，团队面临的主要挑战是设计一套连接多种技术的复杂系统架构。他们用 Python 做网页抓取，用 Gemini 2.5 Flash API 做情感分析，用 Spring Boot 作为后端，用 MongoDB Atlas 在可视化之前存储数据，最后在 Grafana 里统一呈现。

团队是从零学会用 Grafana 的，他们在 36 小时内把这么一个复杂想法变成现实——这份坚持值得极大的骄傲。这是一个用技术应对关键现实问题的绝佳例子，也展示了在极强的决心（大概还有吃得太多的薯片！）之下能做成什么。

## 项目 Musigrafs：可视化全球音乐趋势

我们用最后一个项目收尾这次黑客松回顾。它与可持续性主题无关，但仍然展现了大量创意，并通过数据讲了一个有力的故事。

[Musigrafs](https://devpost.com/software/musigrafs) 项目的灵感来自音乐世界快节奏的本质，以及用 Spotify 或 YouTube Music 这类现有应用追踪新兴趋势的困难。团队着手构建一个数据驱动的 Web 应用，捕捉「全球音乐趋势的脉搏——实时」。成果是一个 Grafana dashboard，可视化各国热门流派、常用调性（key），以及热门歌曲的 energy 与 tempo 等实时音频特征。对有心气的音乐人来说，这是一个理解市场、启动职业生涯的极佳工具。

![Musigrafs 项目的 Grafana dashboard，世界地图展示音乐流派数据，柱状图展示调性使用，以及最常听歌曲与流派的列表。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x933%2F0647d5d26a%2Fmusigraf-dashboard.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

团队一开始在按期望格式展示地图上遇到了困难，不得不去翻其它仓库找灵感。为了把全球信息做对，他们用了 GeoJSON，这帮助他们表现出各国的边界。把他们自己的 [GitHub 自定义 GeoJSON](https://github.com/AlexVal03/hackupc2025/blob/main/data/genres.geojson) 接到 Grafana 上又成了一道坎，但在导师与 [Grot AI](https://grafana.com/grot/?pg=blog&plcmt=body-txt) 的帮助下，团队成功拿到了原始 GeoJSON 文件内容。最终，他们对自己的图表在视觉质量与清晰度上感到骄傲，并且成功集成了实时数据——而这正是项目的核心目标之一。

## 结语

HackUPC 的 Grafana 支持与评委团队对黑客们掌握复杂概念的速度印象极深，我们也从他们的做法与挑战中学到了很多。让他们的项目成功的关键，是出色的叙事能力、创造美观且有冲击力的可视化的最佳实践，以及他们在压力下极佳的时间管理能力！能到现场、与下一代技术人才和数据叙事者交流，我们感到非常荣幸。

我们要感谢 HackUPC 的志愿组织、所有参与的学生，以及所有同行的评委。没有你们的努力，这一切都不可能实现。我们等不及明年的 HackUPC 了！

与此同时，你可以在 [HackSheffield10](https://hacksheffield.uk/) 找到我们——那是 11 月在谢菲尔德大学举办的另一场学生黑客松，我们会在那里继续庆祝学生的热情，以及数据带来改变的力量。

---

下图把三个项目按「数据从哪来 → 怎么处理 → 讲了什么故事」串起来：

```
 Graf-Anna                        Peaceful Protest Tracker          Musigrafs
 ┌──────────────────────┐        ┌──────────────────────┐        ┌──────────────────────┐
 │ 开放数据（历史 + 实时） │        │ 多源媒体报导           │        │ 音乐平台数据           │
 │  排放/温度/灾害/寿命   │        │  政府媒体 vs 独立媒体   │        │  流派/调性/energy     │
 └──────────┬───────────┘        └──────────┬───────────┘        └──────────┬───────────┘
            ▼                               ▼                               ▼
 ┌──────────────────────┐        ┌──────────────────────┐        ┌──────────────────────┐
 │ 直接接入 Grafana       │        │ Python 抓取            │        │ 取数 + GeoJSON 边界    │
 │ (无自定义代码)         │        │   ▼                    │        │   ▼                    │
 │                      │        │ Gemini 2.5 Flash 情感  │        │ 世界地图渲染            │
 │                      │        │   ▼                    │        │   ▼                    │
 │                      │        │ Spring Boot + Mongo    │        │                      │
 │                      │        │   ▼                    │        │                      │
 │                      │        │ Grafana               │        │ Grafana               │
 └──────────┬───────────┘        └──────────┬───────────┘        └──────────┬───────────┘
            ▼                               ▼                               ▼
 「气候变化有多紧迫」            「头条 vs 现实差多远」            「全球音乐在流行什么」
 (SDG 9/12/13)                   (SDG 16)                        (非主题，纯创意)

 共同点：三者的成品都是「一张能讲故事的 dashboard」，
         而技术栈复杂度差别极大 —— 从零后端到三组件管道都有。
```

注意 Graf-Anna 那条线的分岔：**团队原本想做 app plugin + LLM，最终退回"只是可视化"**——这恰恰是黑客松里最典型的取舍。

> 💡 **译注**：**Graf-Anna 那个「从 app plugin 退回纯可视化」的转向，是本文最值得学习的工程判断，值得细看**。文中说得很直接：团队最初想构建一个带高级功能的自定义 Grafana app plugin，包括集成 LLM 生成洞察，「然而他们遇到了一些技术困难，也撞上了时间限制，于是被迫改变策略」。**注意这个决定的时间背景：36 小时**。**在 36 小时的窗口里，"写一个 app plugin"意味着你要先搭起 plugin 的开发脚手架、理解 Grafana 的 plugin API、跑通本地调试、处理打包与签名——这些加起来很容易吃掉一半时间，还没开始做功能**。更别说后面还要接 LLM。**而这个转向的聪明之处在于：它保留了项目的核心价值（讲一个关于气候变化的、有说服力的故事），只砍掉了实现方式**。**"用数据讲清一件事"和"用自定义 plugin 讲清一件事"，对观众的感染力差别不大，但对开发成本的要求差了一个数量级**。**这跟第 1830 篇那篇 tiger team 文章里的建议是同构的**：「把雄心削减到单一、激光聚焦的目标」。**实践上的通用原则是**：**在时间受限的场景里，先问"这个项目最不可替代的价值是什么"，然后把所有不直接支撑它的东西砍掉**。**对 hackathon 尤其要注意一个陷阱：技术上更炫的方案，往往在评委眼里并不加分**——评委看的是 demo 能不能跑起来、故事讲得清不清楚，而不是你的 plugin 写得多规范。

> 💡 **译注**：**Peaceful Protest Tracker 的技术栈值得单独拆解，因为它是三个项目里唯一"真的有后端"的，而它暴露了 hackathon 项目最容易踩的坑：链路太长**。看它的流向：**Python 抓取媒体 → Gemini 2.5 Flash 做情感分析 → Spring Boot 后端 → MongoDB Atlas 存数据 → Grafana 可视化**。这是**四段式管道 + 一个外部 AI API + 两个数据库/存储**。**为什么这是个风险**？因为**每一段都可能单独失败，而且失败后的调试成本是叠加的**：抓取挂了（网站改版/反爬）、Gemini 配额或超时、Spring Boot 的 CORS 或序列化格式与 Grafana 对不上、Mongo Atlas 的网络白名单没配好——**任何一个环节在 36 小时里出问题，你都可能卡掉几个小时**。**但这个项目之所以能做成，关键在两点**：**一是用了 Gemini 这种托管 API 而不是自己训模型**（把最不确定的部分外包出去）；**二是用了 MongoDB Atlas 而不是自建数据库**（省掉了运维）。**这两个选择都是"用依赖换时间"**，是时间受限项目的正确策略。**这条经验可以泛化**：**在 deadline 压力下，优先选择"托管服务"和"成熟的托管 API"，把不确定性压缩到你真正要证明的那一件事上**。**反过来，如果你在任何项目里看到"抓取 + AI + 微服务 + 数据库"四段全套自己搭，那就要警惕了**——除非其中每一段你都已经很熟。

> 💡 **译注**：**Musigrafs 团队在 GeoJSON 上卡住的那段，讲了一个很小的技术问题，但它对应的是 Grafana 新手最常撞的一堵墙：地图可视化到底要什么格式**。文中说：「为了把全球信息做对，他们用了 GeoJSON，这帮助表现出各国边界。把他们自己的 GitHub 自定义 GeoJSON 接到 Grafana 上又成了一道坎」，最后是在导师与 **Grot AI** 的帮助下才拿到原始的 GeoJSON 内容。**这里的技术要点值得说清楚**：Grafana 的地图类 panel（Geomap）支持用 GeoJSON 定义自定义图层，但**它需要的是 GeoJSON 的"原始内容"（`FeatureCollection` 对象），而不是一个 GitHub 网页链接**。**新手最常见的错误就是直接把 `https://github.com/user/repo/blob/main/x.geojson` 贴进去**——那是 GitHub 的 HTML 页面，不是 GeoJSON。**正确做法是使用 raw 地址**（`raw.githubusercontent.com/...`），或者直接把内容复制进 layer 配置。**这个坑之所以普遍**，是因为**"链接指向文件"和"链接指向文件的展示页面"在很多平台上长得几乎一样**，而工具没法替你区分。**实践提示**：任何需要你"填一个 URL 指向数据文件"的地方，都先自问一句「这个 URL 在浏览器里打开，是数据还是网页？」。**另外「Grot AI」这个细节也有意思**——它是 Grafana 内部的 AI 助手（面向 Grafana 员工），这说明**即使是在 Grafana 自己的活动里，新人也会在这些细节上卡住**，而 AI 助手的价值恰恰在于这种"一次性的、不值得写进文档的小知识"。

> 💡 **译注**：**结尾那段「什么让这些项目成功」的总结，给出了评价数据可视化作品的三条标准，值得记下来**。文中列的是：**出色的叙事能力、创造美观且有冲击力的可视化的最佳实践、以及在压力下极佳的时间管理**。**这三条其实是层层递进的**：**第一条（叙事）决定"有没有意义"**——一堆图表不等于一个故事，故事需要有主张、有因果、有结论（这也是 Graf-Anna 为什么专门做了一个 "conclusion panel"）；**第二条（最佳实践）决定"能不能被读懂"**——同样的数据，用错了图表类型、配色刺眼、坐标轴没有单位、图例缺失，就会让观众放弃阅读；**第三条（时间管理）决定"能不能交付"**——尤其在 36 小时里，这一点直接决定前两条有没有机会被看到。**这三条对我们的日常工作同样适用**：写 runbook、做事故复盘、给管理层做 dashboard，评价标准完全一样。**特别值得强调的是第一条**——**很多技术人做 dashboard 时会停在"把数据都放上去"，但从没问过"我想让看的人得出什么结论"**。**文中三支队伍都做到了这一层**：Graf-Anna 讲的是「气候变化有多紧迫」，Protest Tracker 讲的是「头条和现实差多远」，Musigrafs 讲的是「全球音乐在流行什么」。**每一句话都是一个可以被反驳的主张，而不是一个数据清单**。这才是「data storytelling（数据叙事）」这个词的实际含义。

> 💡 **译注**：**关于 Grafana 参与黑客松这件事本身，有一个容易被当成公关稿、其实很实用的事实：这是一条获取新用户和反馈的渠道**。文中提到 Grafana Labs 是赞助商、有员工担任导师与评委、还提供了 Grot AI 帮助。**从公司角度看这不只是做公益**：**黑客松里的学生是"零基础用户"，他们会用最直接的方式撞上产品的第一道墙**（就像 Musigrafs 卡在 GeoJSON 上）。**哪个功能文档缺失、哪个配置反直觉，在 36 小时里会被反复暴露出来**。**文中那句「我们从他们的做法与挑战中学到了很多」不是客套**——这也是为什么很多公司愿意在黑客松上投入工程师时间（而不是只给钱）。**另一层价值是招聘与品牌**：文中提到下个月还会去 [HackSheffield10](https://hacksheffield.uk/)。**对你的实践启示是**：**如果你在评估是否要支持（或参加）黑客松，别只看"能招到人吗"，要看"能不能拿到真实用户的第一手卡点数据"**。**而如果你是参赛者，把卡住你的地方记下来并反馈给赞助方，往往比拿奖更有长期价值**——因为你可能是少数几个会在 36 小时压力下真的去试那条路径的人。

---

## 总结

**关键结论**

- 活动吸引了来自全球 700 多名充满热情的科技学生，他们都在 36 小时的创意爆发中与时间赛跑，构建 Web、移动与硬件项目
- 团队是从零学会用 Grafana 的，他们在 36 小时内把这么一个复杂想法变成现实——这份坚持值得极大的骄傲
- 作为 Grafana Labs 的 developer advocate——我们一直是黑客松的坚定支持者——能在 HackUPC 2025 中担任导师与评委是我的荣幸

**行文脉络**

- 项目 Graf-Anna：追踪全球气候与健康趋势
- Peaceful Protest Tracker：面向可持续发展的洞察
- 项目 Musigrafs：可视化全球音乐趋势
- 结语

*（本段由正文结构与核心要点自动整理。）*
