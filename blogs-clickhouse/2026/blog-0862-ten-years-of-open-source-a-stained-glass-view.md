# 开源十年：从一扇彩绘玻璃看过去

> 原文标题：Ten years of open source: a stained-glass view
> 原文链接：https://clickhouse.com/blog/ten-years-of-open-source-a-stained-glass-view
> 发布日期：2026-06-19

---

## 核心要点

- ClickHouse 开源满十年。Open House San Francisco 第二天的主题演讲换了一个比喻：不是大教堂与集市，而是**彩绘玻璃**——彩色玻璃定形、铅条把它们固定住而不抹平彼此、石头撑住整个框架，光穿过时画面才有意义。
- 生产环境的例证是 MSK（Memorial Sloan Kettering）的 [cBioPortal](https://www.cbioportal.org/)：把重的过滤从应用层下推到 ClickHouse 的 SQL 里，关键路径快了约 **10 倍**，查询从一分钟以上降到秒级。
- 数据面全部用 ClickHouse 自身来读：git 历史（裸克隆，`INSERT ... FORMAT JSONEachRow` 载入）、GH Archive 中单个仓库单个月份的公开事件、以及随二进制一起发布的 `system.contributors`。
- 2026 年 3 月 19 日，`ClickHouse/ClickHouse` 的 issue + PR 合并计数器越过 **100,000**；演讲时 issue 解决率 **83%**（27,600 中的 23,016），PR 关闭率 **99%**（71,284 中的 70,362）。
- 被展示的那次构建里 `SELECT count() FROM system.contributors` 返回 **2,632**——贡献者名单是产品的一部分，和引擎同一个发布物，用同一条 SQL 可查；但作者承认这张表有「接缝」，schema 偏向「进入了构建」的那部分工作。
- 2025 年 4 月单月，`ClickHouse/ClickHouse` 上约有 **11,000** 个公开事件，按类型依次是评论、push 与 PR、review、新 issue。

## 导读

这是一篇主题演讲的书面长文版，作者是 ClickHouse 的 Tyler Hannan，场合是开源十周年。它想做两件事：一是用彩绘玻璃这个比喻解释「成千上万人多年协作」如何变成一个世界真正在跑的软件，并且拒绝把它压缩成一个英雄故事；二是用 ClickHouse 自己查自己的开源痕迹——git 历史、GitHub 公开事件、随二进制发布的贡献者表。前一半是修辞，后一半是可验证的数字。读完你能拿到一组关于项目活跃度与响应率的真实口径，也能理解为什么「把致谢做进产品里」对一个开源项目来说是结构性选择。

---

ClickHouse 已经开源十年了。在 Open House San Francisco，我们在第二天的主题演讲里更详细地探讨了这件事。以下是该演讲的书面长文版，并标注了关键幻灯片。

我们都听过把开源描述成大教堂与集市、大帐篷之类的说法。

我们尝试了另一个比喻：彩绘玻璃。不是把它当装饰，而是把它当成一幅画——看数千人经年累月的工作如何变成一件世界真正在运行的东西，同时又不把其中任何人压平成一个英雄故事。

![stained-glass-light-lead-pieces.jpg](https://clickhouse.com/uploads/stained_glass_light_lead_pieces_47c5c13085.jpg)

**太长不看**

* 彩绘玻璃是理解十年开源的一个有用视角：许多玻璃片被铅条固定住，光只有穿过它时才有意义，而修复是它得以存活足够久、以至于真正重要的方式。
* cBioPortal 展示了这在生产环境中的样子：当查询从几分钟变成几秒，研究者就会持续探索下去。
* ClickHouse 把贡献者致谢做进了产品本身，通过 `system.contributors` 提供，用你查自己数据的同一个引擎就能查。
* 社区故事与产品故事是同一个采光口：git 历史、GitHub 活动、随版本发布的致谢，全部可以用 SQL 读出来。

## 光、铅条与许多碎片

彩色玻璃是按形状切割好送来的，每一片都根据它将要在的位置被挑选。金属槽把碎片固定住，又不让它们彼此糊成一团。石头撑住整个框架，让光可以透进来。从里面看，画面在发光。从街上看，你常常先看到一片幽暗的格子，然后在边缘看到颜色。

彩绘玻璃窗不是挂在墙上的画。它是外部与内部之间的一个接口，而画面只有在光真正穿过它时才有意义。公开数据集也是同样的读法：同样的事实，站的位置不同，看起来就不一样。

在中世纪欧洲的伟大哥特式教堂里，窗是光的建筑学。神学与故事活在碎片里，为那些永远不会去读拉丁文手稿的人而存在。窗是公共接口：高到足以抬起你的视线，亮到足以用颜色阅读。行会守护着红宝石色与蓝色的配方。玫瑰窗不是某一个自我。它是一份委托，比任何一双具体的手活得更久。

![gothic-rose-window.jpg](https://clickhouse.com/uploads/gothic_rose_window_7ab6f219d8.jpg)

这门手艺没有留在中殿里。它走进了宫殿、市政厅，以及工业世纪。Tiffany 把玻璃当作材料科学与工厂编排来处理：金属氧化物带来的虹彩、炉子、成组的切割工挑选并给碎片贴箔。那比大教堂更接近我们构建软件的方式：配方、工具、品味、吞吐量，以及一扇仍然必须从远处读得懂、还能扛住天气的窗。

![tiffany-industrial-stained-glass.jpg](https://clickhouse.com/uploads/tiffany_industrial_stained_glass_caae5c572f.jpg)

你知道巴黎圣母院。2019 年 4 月，尖塔在直播镜头里倒下了。有几个小时，看起来八个世纪会在一夜之间结束。它没有。修复花了五年、34 万名捐赠者，以及一批必须重新学习一门有一代人没再需要过的技艺的工匠。巴黎圣母院在 2024 年 12 月重新开放。玫瑰窗还在：新的铅条，能留下的地方还是旧玻璃。修复就是它得以存活足够久、以至于真正重要的方式。

![notre-dame-restoration.jpg](https://clickhouse.com/uploads/notre_dame_restoration_4208081965.jpg)

## 是马赛克，不是壁画

正是那些世纪，让演讲里的三句话对我们来说不是口号：

* 是马赛克，不是壁画：作者身份保持颗粒度，你的眼睛仍然找得到切口。
* 是一扇窗，不是墙纸：要有纵深与透射，而不是一块假装底下没有结构的平铺纹理。
* 许多切口，一个采光口：许多种工作，透过世界共享的同一个开口被看见。

没有这些，几何只是好看。接下来的内容是计数、时间与参与：整扇窗，而不是裁剪过的英雄特写。

## 穿过一扇真实窗户的光：cBioPortal

Memorial Sloan Kettering 在运营 [cBioPortal](https://www.cbioportal.org/)，这是一个面向癌症基因组学的开放平台：突变、队列、生存期、治疗。它 2011 年在 MSK 起步，随后扩散到全世界的研究机构。数十万份患者记录。数十亿个数据点。

瓶颈从来不是缺数据。是等数据库。在旧的技术栈上，一个过滤条件可能要花一分钟甚至更久，研究者就不再做探索了。团队把重的过滤下推成 ClickHouse 里的 SQL，而不是把巨大的结果集拉进应用。门户在真正重要的路径上快了大约十倍。当引擎足够快时，人们就会持续用它。这就是我们说的「光穿过窗」。

![cbioportal-study-view.png](https://clickhouse.com/uploads/cbioportal_study_view_91b18310bf.png)

我们在 [How Memorial Sloan Kettering Cancer Center is using ClickHouse to accelerate cancer research](https://clickhouse.com/blog/how-memorial-sloan-kettering-cancer-center-is-using-clickhouse-to-accelerate-cancer-research) 里详细写过 MSK 的工作。短版本是：这是医学里一个真实的产品，而不是我们 git 历史的一张图表。

分析必须先快起来：队列、过滤、计数要能迅速返回。然后你才能在顶上叠一层对话，而不至于让每个问题都变成一个副项目。自然语言不取代 SQL，也不取代 cBioPortal 的图表。它是另一条进入路径：用平白的语言提问，然后在你自己信任的工具里核对结果。schema、过滤条件、以及队列里实际有什么，仍然重要。底下的引擎已经在以秒而不是分钟作答。

![cbioportal-ask-the-data.png](https://clickhouse.com/uploads/cbioportal_ask_the_data_a1d89ccd82.png)

## ClickHouse 读 ClickHouse

彩绘玻璃是我们的镜头。这一节是我们的仪器：git 里的原始信号、GitHub 公开归档里的活动、以及随二进制一起发货的名字。我们用世界在跑的那个工具来查询这扇窗。

产品故事与社区故事共享同一个采光口。

### 演示是怎么搭出来的

这里没有任何隐藏电子表格的魔术。三个数据源，一个引擎：

| 来源 | 它是什么 | 它怎么来的 |
|------|----------|-----------|
| Git 历史 | 对 `ClickHouse/ClickHouse` 做裸克隆后，每个 commit 一行 | 用 `INSERT ... FORMAT JSONEachRow` 载入 ClickHouse Cloud |
| [GH Archive](https://www.gharchive.org/) | 单个仓库、单个月份的公开 GitHub 事件，按小时分文件 | 载入 `github_events` 表 |
| [`system.contributors`](https://clickhouse.com/docs/en/operations/system-tables/contributors) | 你所连接的那个构建内部的致谢行 | 随产品发布 |

三个节拍用的是同一个引擎。其中两个是我们载入的，一个随二进制一起发货。

{{< figure src="/images/posts/clickhouse/blog-0862-ten-years-of-open-source-a-stained-glass-view/01-flow.svg"
    caption="三个来源汇入同一个 ClickHouse 引擎：git 历史与 GH Archive 由外部载入，system.contributors 随二进制发布，最终由同一套 SQL 输出三类社区视图。" >}}

### 随时间累积的去重贡献者

累积曲线上的每一级台阶都是一次首次出现：一位作者第一次进入这个仓库的历史，然后时间把他们堆叠起来。这条曲线统计的是从最初到现在的去重人数，而不是每周吞吐量。是工匠们在贡献特性、通过文档与 README 调整铅条、塑造我们创造出来的东西。

![distinct-contributors-cumulative.png](https://clickhouse.com/uploads/distinct_contributors_cumulative_f2237675f8.png)

### 公开日志里的运动

同一个仓库，不同的来源。仅 2025 年 4 月一个月，`ClickHouse/ClickHouse` 上就有约 11,000 个公开事件。评论最多，其次是 push 与 pull request，然后是 review，最后是新 issue。一个仓库，一个月。不是整个 GitHub。这是在图注里就界定了窗口的参与度。

![github-archive-events-april-2025.png](https://clickhouse.com/uploads/github_archive_events_april_2025_d2845fb9fd.png)

### 一个计数器，很高的关闭率

GitHub 对 issue 和 pull request 共用同一个计数器。2026 年 3 月 19 日，`ClickHouse/ClickHouse` 上的这个计数器越过了 100,000。那是全部的公开账本：bug 报告、特性请求、变更提案。员工与外部贡献者在同一道楼梯上。

issue 数量多不是问题。它意味着人们把工作带到了门口。真正重要的是他们敲门之后发生了什么。在演讲当时，**83%** 的 issue 已解决（27,600 中的 23,016），**99%** 的 pull request 已关闭（71,284 中的 70,362）。这是一个在速度中仍然保持可读的项目的比率。

![github-counter-closure-rates.png](https://clickhouse.com/uploads/github_counter_closure_rates_cdca89b0c3.png)

关于规模的一个参照：MySQL 的合并计数器在 12 万左右。LLVM 在 18.7 万左右，issue 关闭率大约 70%。PostgreSQL 的很大一部分生命仍然发生在邮件列表上——如果你喜欢跟归档争论，那是个完全体面的 bug 跟踪器。我们和那些项目在同一面墙上。我们把关闭率放在截图旁边，是因为没有解决的吞吐量只是噪声。

> 💡 **译注**：这里选择「关闭率」而不是「issue 数」作为健康度指标，是被项目的实际处境逼出来的选择。issue 计数只反映入口流量，任何人都能刷高；而在一个十年历史、贡献者上千的仓库里，真正决定维护者负担的是**未处理队列的增速**——关闭率 99% 意味着 PR 这个入口几乎不积压，83% 意味着 issue 还留下一个可见的尾巴。把两个数字并排放在规模对照（MySQL 12 万、LLVM 18.7 万）旁边，实际上是在说：单看计数会和这些老项目比声望，单看比率会掩盖绝对量，两者必须一起读。

## system.contributors

当你查看 `system.*` 下面时，大多数表描述的是机器：part、设置、后台维护。`system.contributors` 告诉你的是人。名字作为行存在，而不是营销页脚上的一行字。它和引擎在同一个产物里发货，所以当我们问「这是谁建的？」时，我们不是从一个 CMS 里取一段氛围。我们在查询材料。

ClickHouse 第一次开源时，Alexey Milovidov 想象过这样一天：有人走进面试，被问到「你做过什么我知道的东西吗？」，然后能回答「去 ClickHouse 里查我的名字。」这就是这张表存在的原因，也是我们持续更新它的原因。致谢随产品发货，用世界已经在跑的同一个工具就能读。

在我们在 Open House San Francisco 展示的那个构建上，计数是 2,632：

```
SELECT count() FROM system.contributors
```

每一行都是某个人的工作穿过了那些把代码放进二进制的路径。这份名单很大，但仍然是有限的，这正是它有分量的原因。它和你为客户查询的对象是同一类东西。我们希望你能在这里感受到「把可读性施加于劳动」，而不只是施加于日志。

没有人为了一个主题演讲手动维护这份名单。它是从项目自己的账目里带过来的——git 已经记住的那条长长的补丁与合并的痕迹，被折成一份随每个版本旅行的名单。当一个构建被切出来时，落到磁盘上的就是那个构建的致谢集合。同一个版本上的两台笔记本读到同样的行。这是把社区作为冻结的致谢、与比特捆绑在一起，而不是一个只有内部人看得到的私有云。

这张表有接缝。不是每一份对代码的影响都以同一种方式出现，schema 偏向于「发货出去的东西」。我们宁愿展示诚实的接缝，也不愿假装这块玻璃是一次成型浇出来的。

### 找出两个版本之间的新贡献者

幻灯片上一墙名字是无法解读的。SQL 让 diff 变得可读。从两个版本导出贡献者名单，然后相减：

```
sudo docker run --rm clickhouse/clickhouse-server:26.5 clickhouse-local \
  --query "SELECT * FROM system.contributors ORDER BY name" \
  > contributors_26.5.txt

./clickhouse local --query "
  SELECT arrayStringConcat(groupArray(line), ', ')
  FROM file('contributors_26.5.txt', LineAsString)
  WHERE line NOT IN (SELECT * FROM file('contributors_25.5.txt', LineAsString))
  FORMAT TSVRaw
"
```

或者查一下你的名字是不是已经在那里了：

```
SELECT * FROM system.contributors WHERE name ILIKE '%You%'
```

也许下一个就是你。

## Champions：在已经公开的工作周围画上更清晰的铅条

图表展示了运动。贡献者表展示了随版本发货的名字。查询指回了房间里的那些人。

贡献者驱动 ClickHouse。人们以补丁、以讨论串、以演讲、以文档、以「半夜在 Slack 里回答难题的那个人」的形式出现。这些都不是二进制的支线任务。这就是故事本身。

有些贡献者会成为 [Champions](https://clickhouse.com/community)：被认可的讲师、作者与倡导者。Champions 不是贡献的替代品。它们是围绕已经公开的工作画上的更清晰的铅条。我们是在明说：我们看到了这份教学工作，我们可以帮它传播得更远。玻璃本来就在那里。Champions 是那个说明「哪些碎片该接光」的框架，让房间能更快地找到它们。

这个项目紧贴着工作实际发生的地方。名字只在本人同意的地方出现，因为同意比戏剧性的揭晓更重要。如果 Champions 适合你，[clickhouse.com/community](https://clickhouse.com/community) 有完整的项目说明：活动邀请、职业可见度、社区认可，以及在 issue、聊天与 pull request 里日常劳动之上的周边。

## 十年之后，光仍然要穿过去

ClickHouse 是一个你可以查询的社区，也是一个你可以查询的数据库，两者被固定成一扇彩绘玻璃窗：许多切口的工作，被基础设施撑在框架里，因为那个东西在外面光里跑起来而有意义。

如果你曾经怀疑过开源的致谢是真的还是表演性的，跑一条查询。名字在二进制里。issue 与 pull request 在公开日志里。MSK 的研究者正在以秒为单位过滤队列。修复是常态。光仍然要穿过去。

## 总结

- **比喻承担的是结构性论证**：铅条固定碎片但不抹平它们、石头撑框架让光能穿过、修复让东西活到有意义——分别对应协作机制、基础设施与维护，三者缺一，社区叙事就退化成英雄故事。
- **每一个说法都配了可复现的数据源**。git 裸克隆、GH Archive 月度事件、`system.contributors`，全部用 ClickHouse 自己查，读者可以照着 SQL 重跑。
- **健康度看关闭率而非计数**：100,000 这个数字只是入口流量，83% issue 解决率与 99% PR 关闭率才说明队列没有失控。与 MySQL、LLVM 的并排对照是在提示「同一量级但处理方式不同」。
- **`system.contributors` 是一次有意的产品决策**：致谢作为表随二进制发布，与引擎同版本，两台机器读到同样的行。代价是它只有「进入了构建」的那部分工作，schema 本身有偏向。
- **作者主动标出了局限**：这张表有接缝，不是所有影响力都以同样方式被记录。这一句比前面所有修辞都更值得记住——任何用贡献数据讲故事的场景，都要先问「什么被记下来了、什么没有」。
