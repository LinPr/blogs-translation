# ClickHouse 在 FOSDEM 2026

> 原文标题：ClickHouse at FOSDEM 2026
> 原文链接：https://clickhouse.com/blog/clickhouse-at-fosdem-2026
> 发布日期：2026-04-08
> 原文作者：Tyler Hannan

---

## 核心要点

- FOSDEM 2026 于 **1 月 31 日与 2 月 1 日**在布鲁塞尔举行，ClickHouse 社区晚宴有 **106 人**参加，创始人 Alexey 到场答疑。
- 团队带来 **6 场**演讲，其中 **3 场**来自 Alexey Milovidov：地理空间可视化（[adsb.exposed](https://adsb.exposed/)）、C++ 与 Rust 集成、以及 `memcpy` 优化。
- **热补丁（hotpatching）**是今年最硬核的一场：用 LLVM **XRay** 在函数入口/出口预留可原子替换的桩，支持 `LOG`、`SLEEP`、`PROFILE` 三种 handler，**无需重新编译**就能给生产环境注入日志或延迟。
- 代价很小：二进制体积增加 **4–7%**，未激活时运行时开销**接近零**；控制入口是一条 SQL——`SYSTEM INSTRUMENT ADD LOG ...`。
- 另两场：Elmi Ahmadov 讲**倒排索引**（为什么、是什么、怎么做），以及 Georgi Kodinov / Kevin Biju 讲如何给 **MariaDB 与 Postgres** 提交贡献。

## 导读

FOSDEM 2026 的 ClickHouse 参会记录。和一般会议 recap 不同，这篇把六场演讲的技术要点都写了一两段实质内容，而不是只放个标题和链接。最值得读的是 XRay 热补丁那场——它展示了一种在 C++ 大型服务上「不改代码就加观测点」的通用手法，思路可以迁移到任何用 LLVM 工具链的项目。其余几场覆盖了倒排索引的实现取舍、跨语言集成的现实约束，以及社区贡献流程。

---

FOSDEM 2026 于 1 月 31 日和 2 月 1 日在布鲁塞尔举行，对 ClickHouse 社区来说，这是无论会场内外都很棒的一个周末。

## 社区晚宴

周末以 ClickHouse 社区晚宴开场，地点在布鲁塞尔伊克塞尔（Ixelles）的 L'Ultime Atome。**106 人**与我们一起吃晚饭、喝酒、聊出了整场会议里最好的一些对话。ClickHouse 创始人 Alexey 也在场交流、回答问题。感谢所有到场的人；那是个美妙的夜晚（部分照片在文末）。

但这不只是吃吃喝喝的场合；活动本身我们也有多场演讲。

## 我们的演讲

### 飞机、船舶、鸟——用 ClickHouse 构建实时可视化

**Track：** Geospatial · **日期：** 周六
**讲者：** Alexey Milovidov · [幻灯片](https://presentations.clickhouse.com/2026-fosdem-geospatial/)

这场演讲完整走了一遍从零构建一个分析型应用的过程，覆盖整个工作流：数据采集、处理与可视化。技术栈用的是 Leaflet、ClickHouse 加一组 shell 脚本。最终成果发布在 [adsb.exposed](https://adsb.exposed/)，演讲揭示了它是怎么造出来的。

<iframe width="560" height="315" src="https://www.youtube.com/embed/YOlEcBLDVvk?si=5EVmFmI2v--q6DKX" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

---

### 用 XRay 在生产环境给 ClickHouse 热打补丁

**Track：** LLVM · **日期：** 周六
**讲者：** Pablo Marcos · [幻灯片](https://fosdem.org/2026/events/attachments/N7MVZT-hotpatching-clickhouse-with-llvm-xray/slides/266966/hotpatchi_f1nbs5s.pdf)

你是否曾在排查生产问题时，恨不得当初多打一行日志——结果却要面对重新编译、等 CI、再整包重新部署？ClickHouse 团队集成了 LLVM 的 XRay 来解决的正是这件事。它让你能给运行中的生产系统热打补丁，向任意函数注入日志、性能剖析、甚至刻意制造的延迟，**完全不需要重新编译**。

XRay 在函数入口和出口预留空间，这些空间在运行时可以被自定义 handler 原子地替换掉。团队实现了三种 handler 类型：**LOG** 用来补上你忘了打的 trace 点，**SLEEP** 用来复现或规避对时序敏感的 bug，**PROFILE** 提供确定性剖析，作为现有采样剖析器的补充。未激活时的性能开销可以忽略不计。

控制入口是一条 SQL 查询——`SYSTEM INSTRUMENT ADD LOG 'QueryMetricLog::startQuery' 'message'`——它会立即给函数打上补丁，结果出现在 `system.trace_log` 里。演讲还覆盖了集成过程中的挑战（解析 ELF、线程安全、原子替换）、性能数字（二进制体积增加 **4–7%**，运行时开销接近零），以及来自生产环境的真实故事。

> 💡 **译注**：为什么这件事值得单独一场演讲？因为在 C++ 大型服务里，「加一行日志」的成本从来不在那行代码本身，而在编译、打包、灰度、回滚这整条链路上——一次生产事故的排查窗口往往撑不住这么长的周期。XRay 的思路是把补丁点从「编译期确定的指令」变成「运行时可替换的跳转桩」：函数入口预留的那段空间平时是空操作，只在被激活时才跳到 handler。这也解释了为什么未激活时开销接近零，而代价体现在二进制体积的那 4–7% 上。有意思的是 `SLEEP` handler——它不只是调试便利，还能人为放大某个竞态的时间窗口，让偶发问题变成可复现问题。

---

### 倒排索引：为什么、是什么、怎么做

**Track：** Databases · **日期：** 周六
**讲者：** Elmi Ahmadov · [幻灯片](https://presentations.clickhouse.com/2026-fosdem-inverted-index/Inverted_indexes_the_what_the_why_the_how.pdf)

数据库的实际使用常常涉及大量文本处理。例如在「可观测性」场景里，数据库每天必须从数十亿条日志消息中提取、存储和搜索。大多数数据库——包括许多列式 OLAP 数据库——面对如此海量的文本数据都很吃力。要在大规模下处理文本数据，唯一的方法是使用数据库中的专用**倒排索引**。

这场演讲解释了倒排索引如何工作，以及它支持哪些（文本）搜索模式。在合适的地方，我们描述了为 ClickHouse——最流行的开源分析数据库之一——添加倒排索引时的经验与踩过的坑。

<iframe width="560" height="315" src="https://www.youtube.com/embed/6eM1rCZy7XI?si=MwfUq1E_fFmQC6K8" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

---

### ClickHouse 的 C++ 与 Rust 之旅

**Track：** Rust · **日期：** 周日
**讲者：** Alexey Milovidov · [幻灯片](https://presentations.clickhouse.com/2025-p99/)

对于一个大型 C++ 代码库，整体重写成 Rust 并不是一个选项——只有逐步引入 Rust 库才是现实的，而即便这样也有许多复杂之处和粗糙的边缘。这场演讲描述了在 ClickHouse 中集成 Rust 与 C++ 代码的经验，以及团队在过程中不得不克服的一些古怪、不寻常的问题。

<iframe width="560" height="315" src="https://www.youtube.com/embed/433zALc6u3Y?si=Ux9Htf42tdWYQas-" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

---

### 如何搬动字节

**Track：** Software Performance · **日期：** 周日
**讲者：** Alexey Milovidov · [幻灯片](https://presentations.clickhouse.com/2026-fosdem-memcpy/)

如果你随手拿一个程序做剖析，通常会看到 `memcpy` 排在前列——但这并不一定意味着 memcpy 慢。正如摘要所说：一个 C++/Rust 开发者（在没人看着的时候）能做的最没指望的事，就是优化 memcpy 让字节搬得更快。这场演讲干的正是这件事。

<iframe width="560" height="315" src="https://www.youtube.com/embed/rPX-3UrFiF4?si=OP7_nRl8v16xccCf" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

---

### 为 MariaDB 与 Postgres 做贡献

**Track：** Databases · **日期：** 周六
**讲者：** Georgi Kodinov、Kevin Biju

一场由两部分组成的演讲，讲如何为大型开源数据库项目做贡献。

Georgi Kodinov 完整走了一遍「要把一个改动塞进 MariaDB 服务器代码库，实际需要付出什么」：他跟踪了一个真实的 bug 修复——只有两行代码——走完整个评审流程，并解释了为什么在这种规模的项目上，门槛比表面看起来要高。

Kevin Biju 讲述了他自己从搭建本地 Postgres 构建、到提交 bug 修复补丁和文档更新的路径。演讲梳理了 Postgres 的开发流程与社区如何运作，目的是把过程讲透，让更多工程师有信心提交自己的第一个（或下一个）补丁。

<iframe width="560" height="315" src="https://www.youtube.com/embed/BgODDRqp6yA?si=j2NchIseWMoIWAvW" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

---

## 来自社区

在 FOSDEM 上谈 ClickHouse 的不只有我们。以下是几场来自社区的、值得一看的演讲：

### 用 Web 服务器访问日志分析做动态机器人拦截

Alexander Krizhanovsky - [视频](https://fosdem.org/2026/schedule/event/3BMPMU-dynamic_bot_blocking_with_web-server_access-log_analytics/)

机器人（bot）产生了大约一半的互联网流量。有些明显是恶意的（撞库、漏洞扫描、应用层/L7 DDoS），有些只是不受欢迎（网页抓取、购物车占用、预约占位等）。传统手段（CAPTCHA、JavaScript 校验）会降低用户体验，一些厂商正在弃用它们。替代方案是流量与行为分析，它复杂得多，但也可能有效得多。

让问题更复杂的是，有些云服务不仅帮助绕过这些校验，还能模仿浏览器和人类行为。要构建能扛住这类代理服务的稳固防护体系是很困难的。

在这场演讲中，我们介绍 WebShield——一个小的开源 Python 守护进程，它分析开源 Web 加速器 Tempesta FW 的访问日志，动态地对恶意机器人分类并拦截。

你会学到：* 哪些机器人容易检测（例如 L7 DDoS、撞库），哪些更难（例如抓取器、购物车/结算滥用）。* 为什么你的秘密武器是用户的访问模式和流量统计——以及如何使用它们。* 如何高效地把 Web 服务器访问日志投递到分析数据库（例如 ClickHouse）。* 流量指纹（JA3、JA4、p0f）：它们如何计算，以及用于机器学习的适用性。* Tempesta 指纹：为自动聚类 Web 客户端而设计的轻量级指纹。* 如何关联多种流量特征，抓住偷懒的机器人开发者。* 访问日志分析的基线模型，以及如何验证它们。* 如何在不封掉半个互联网的前提下拦截大型僵尸网络。* 评分、行为分析与其他高级技术尚未实现。

## 照片

我们真希望你也在场。以下是一些能传达现场体验的照片。想参加下一场吗？告诉我们，我们可以帮你准备演讲。

![](https://clickhouse.com/uploads/IMG_2418_278b810aed.jpg)

![](https://clickhouse.com/uploads/PXL_20260201_105432126_93a240840f.jpg)

![](https://clickhouse.com/uploads/1000137544_91dc7234e1.jpg)

![](https://clickhouse.com/uploads/PXL_20260131_194611228_13bf9b1778.jpg)

![](https://clickhouse.com/uploads/PXL_20260201_141128012_622724b026.jpg)

![](https://clickhouse.com/uploads/PXL_20260131_194552756_a8aeaf6c81.jpg)

---

## 总结

- 六场演讲里技术密度最高的是 **XRay 热补丁**：函数入口/出口预留可原子替换的桩，用 `SYSTEM INSTRUMENT ADD LOG` 一条 SQL 就能在生产上注入 trace，代价是二进制大 4–7%、运行时空载开销接近零。
- 三种 handler 的用途各不相同：`LOG` 补观测点、`SLEEP` 放大竞态窗口以复现偶发 bug、`PROFILE` 提供确定性剖析以补充采样剖析器。
- **倒排索引**的引入动机是日志场景的文本检索——列式 OLAP 引擎本身不擅长这类查询，必须靠专用索引结构。
- **C++ 与 Rust 的集成**给出的判断很务实：大型 C++ 代码库不可能整体重写，只能逐步引入 Rust 库，而摩擦点集中在构建与 ABI 层面。
- 社区侧值得留意的是一场关于 WebShield 的分享，它把「访问日志 → ClickHouse → 动态拦截机器人」串成了一条完整链路。
