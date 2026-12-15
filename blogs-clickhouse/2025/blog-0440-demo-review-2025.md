# 回顾 ClickHouse 2025 年的 Demo 开发

> 原文标题：A look back at 2025 demo development at ClickHouse
> 原文链接：https://clickhouse.com/blog/demo-review-2025
> 发布日期：2025-12-26
> 原文作者：Lionel Palacin

---

## 核心要点

- 作者盘点了 2025 年他参与构建的 **5 组 demo**：StockHouse（实时行情）、ClickGems（RubyGems 下载分析）、AgentHouse（自然语言查数）、ClickStack demo（可观测性排障），以及 Alexey Milovidov 的多个数据可视化站点。
- StockHouse 用 Go ingester 直连 Massive 的 WebSocket API、以 native 接口批量写入，**没有外部流处理器**；查询侧靠物化视图预聚合，仪表盘查询稳定在**几毫秒**。
- ClickGems 复用 ClickPy 的代码库，与 ClickPy 一同验证了同一套设计：ClickPy 今年跨过 **2 万亿行**；ClickGems 覆盖 **20 多万个 gem**。
- AgentHouse 基于 LibreChat + ClickHouse，通过 **ClickHouse MCP server** 查询 ClickHouse Cloud 里的真实数据集，用户可以看到 LLM 生成的 SQL 本身。
- ClickStack demo 基于官方 OpenTelemetry demo，含约 **40 小时**遥测数据、每天重放一次并平移时间戳；所有信号以 wide events 存进 ClickHouse，经 HyperDX 探索，日志/指标/链路不分开建后端。
- 这些 demo 的共同模式：**存原始数据、用物化视图塑形、让查询保持显式公开、用性能简化系统其余部分**。

## 导读

这篇文章是一份年终盘点，回答的是「ClickHouse 的 demo 到底在证明什么」。作者认为和 benchmark 相比，demo 让人真正「感受」到速度：StockHouse 里价格一动图表就跟着动，ClickGems 让任何人用 SQL 查 20 万个 gem 的下载史，AgentHouse 把 LLM 生成的 SQL 摊开给你看，ClickStack demo 则让你扮演 SRE 走一遍真实排障。读完你会拿到这四五个 demo 的架构要点，以及一条反复出现的设计原则——原始数据保留、物化视图预聚合、逻辑不藏在黑盒里。

---

随着一年将尽、节奏稍稍放慢，此刻正适合把视线拉远，回顾我们作为一个团队做过的工作。我在 ClickHouse 的很多时间都花在做 demo 上，我很享受这件事，所以我想回顾一下今年我们构建的最重要的几个 demo。

这个想法在节前我和同事 Tom Schreiber 的一次对话后变得更坚定。他[把大量时间花在给 ClickHouse 做 benchmark](https://clickhouse.com/blog/what-really-matters-for-performance-lessons-from-a-year-of-benchmarks) 上，而他分享的一段反思让我印象很深：

> Benchmark 很适合衡量和理解 ClickHouse 有多快，但 demo 才能让人真正感受到、体验到这种速度。

这话非常对。没有什么比一个真实世界的例子更能说明：ClickHouse 的性能让大规模构建令人印象深刻的应用程序成为可能。而且不只是我们这么说。像 Tesla 这样已经[向 ClickHouse 摄入超过一千万亿行](https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse)的客户，或者 [GitLab 这样为几千万用户提供亚秒级查询](https://clickhouse.com/blog/how-gitlab-uses-clickhouse-to-scale-analytical-workloads)的客户，大概也会同意。

这也是本文涉及的各个 demo 的共同主题，也是回顾今年所做工作的一个好起点。

## StockHouse：实时行情分析

[StockHouse](https://stockhouse.clickhouse.com/) 是一个实时行情分析应用，数据来自 [Massive APIs](https://massive.com/) 的实时股票与加密货币行情。它通过 WebSocket API 流式接收逐笔成交（tick），摄入 ClickHouse，并用 [Perspective](https://perspective-dev.github.io/) 构建的仪表盘渲染，更新延迟在毫秒级。

_[观看 StockHouse 的演示视频](https://clickhouse.com/uploads/stockhouse_video_e56eb55db3.mp4)_

> 我最喜欢这个 demo 的地方，是 ClickHouse 的速度在这里变得可触摸。价格一动，图表就跟着动，没有缓冲，也没有肉眼可见的延迟。

从工程角度看，StockHouse 展示了把实时数据摄入 ClickHouse 所需的配置有多简单。[那个 Go ingester](https://clickhouse.com/blog/building-stockhouse#ingester-in-go) 直连 Massive 的 WebSocket API，用 ClickHouse native 接口批量写入。整个链路里没有复杂的流水线，也没有外部流处理器。

查询侧，[这个 demo 依赖物化视图](https://clickhouse.com/blog/building-stockhouse#pre-aggregation-with-materialized-views)。原始逐笔数据按原样存储，但喂给实时 UI 的查询读的是预聚合表。每日开盘价、收盘价、成交量和最后更新时间戳都在写入时算好，所以仪表盘查询保持简单、快速。

这个模式很直白：原始事件保证灵活性，物化视图保证速度，查询始终在几毫秒内完成。这是 ClickHouse 里很常见的设计，但把它用在实时行情数据上，能让其中的权衡关系变得非常清楚。

无论数据来自金融市场、传感器还是可观测性流水线，StockHouse 都是构建实时仪表盘的人很好的参考。而且它是[开源的](https://github.com/ClickHouse/stockhouse/)。

## ClickGems：为 RubyGems 生态做的开放分析

[ClickGems](https://clickgems.clickhouse.com/) 起初是 [Ruby Central 团队](https://rubycentral.org/)的一个简单请求。他们希望社区能用 SQL 更轻松地探索 RubyGems 的下载统计。[把数据加载](https://clickhouse.com/blog/announcing-ruby-gem-analytics-powered-by-clickhouse)进我们的 [SQL Playground](https://sql.clickhouse.com/?query_id=HVMKR3JXFT4DA8NMAPGXKM) 之后，很快就清楚它值得一个专用界面。

[ClickGems 本质上是专为 RubyGems 定制的 ClickPy。](https://clickhouse.com/blog/announcing-clickgems)它使用同一套代码库和同样的做法：公开大规模数据集，用 ClickHouse 支撑，让用户通过快速、透明的 SQL 驱动可视化去探索。这种做法已被证明扩展性很好。[ClickPy](https://clickpy.clickhouse.com/) 今年**跨过了两万亿行的门槛**，ClickGems 也受益于同样的设计选择。

_[观看 ClickGems 的演示视频](https://clickhouse.com/uploads/Click_Gems_video_5364337b67.mp4)_

> 我最喜欢这个 demo 的地方是协作。Ruby Central 帮助完成了数据摄入与校验，Metabase 让图表可分享，它们一起让 ClickGems 在实践中变得有用。

从技术角度看，ClickGems 强化了我们在各个 demo 里通用的一个模式。数据以原始形式摄入，再由物化视图聚合成贴合常见查询的形状。每张图表都由一条 SQL 查询支撑，用户可以自己查看并运行它。可视化和数据库之间没有任何隐藏逻辑。

ClickGems 现在是一个免费的分析站点，覆盖 20 多万个 gem、包含多年的下载历史。它同时也是一个[实践范例](https://github.com/ClickHouse/clickpy/tree/clickgems)，展示了 ClickHouse 如何为公开的、读多写少的分析负载提供大规模支撑。

## AgentHouse：用自然语言查询数据

[AgentHouse](https://accounts.google.com/) 探索的是另一个方向。我们没有再做一个仪表盘，而是想展示 ClickHouse 如何作为[智能体应用](https://clickhouse.com/ai)的后端。

---

## 立即开始

想知道 ClickHouse 在你自己数据上表现如何？几分钟内就能在 ClickHouse Cloud 上开始，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-29-get-started-today-sign-up&utm_blogctaid=29)

---

AgentHouse 构建在 [LibreChat](https://www.librechat.ai/) 和 ClickHouse 之上，通过 [ClickHouse MCP server](https://github.com/ClickHouse/mcp-clickhouse) 查询托管在 ClickHouse Cloud 里的真实数据集。用户可以用自然语言提问，看到生成的 SQL，并基于真实数据得到即时回答。

_[观看 AgentHouse 的演示视频](https://clickhouse.com/uploads/agenthouse_v3_2b08d0a474.mp4)_

> 我最喜欢这个 demo 的地方，是它清楚地展示了智能体应用在实践中可以长什么样。这里没有抽象层，也没有 mock 环境。LLM 生成 SQL，在 ClickHouse 里对着实时数据运行，再基于真实结果推理——这让架构很容易理解。

AgentHouse 使用的数据集与我们的 [SQL Playground](https://sql.clickhouse.com/) 相同，包括 RubyGems、PyPI、GitHub 和 Hacker News。这让它成为一个安全的环境，可以去探索自然语言界面在大型真实数据集上会有怎样的表现。

对我们来说，AgentHouse 与其说是在替代 SQL，不如说是在拓展人们与数据交互的方式。它展示了 ClickHouse 如何融入由 LLM 驱动的系统，同时不放弃透明性、性能和控制权。

## ClickStack demo：端到端的 ClickHouse 可观测性

我们构建 [ClickStack demo](https://play-clickstack.clickhouse.com/search)，是为了让用户能轻松体验「跑在 ClickHouse 上的可观测性」究竟是什么样。想法是让你站到 SRE 的位置上，用这套技术栈去[排查一次真实的应用事故](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started/remote-demo-data)，用的是你在生产环境里会依赖的同一套工作流。

这个 demo [基于官方的 OpenTelemetry demo](https://github.com/ClickHouse/opentelemetry-demo)，后者模拟一个由微服务构成的电商应用，流量由负载生成器产生。所有服务都做了 OpenTelemetry 埋点，通过标准的 OTel Collector 把日志、链路、指标和 session 数据发进 ClickHouse。

数据集包含大约 40 小时的遥测，每天重放一次，并把时间戳平移到当前的时间窗口。所有信号都以 wide events 的形式存在 ClickHouse 里，通过 HyperDX 探索，日志、指标、链路不需要各自独立的后端。

_[观看 ClickStack demo 的演示视频](https://clickhouse.com/uploads/Click_Stack_video_751cbef773.mp4)_

> 我最喜欢这个 demo 的地方是，它映射了 SRE 真实的工作方式：从一个模糊的症状出发，通过日志逐步缩小范围，用链路和指标确认行为，再从用户视角验证影响。

## 特别提及 Alexey

ClickHouse CTO 与联合创始人 Alexey Milovidov 喜欢接纳新的数据集并构建 demo 让人轻松探索它们——当然，一如既往地用 ClickHouse。

今年，他扩展了自己最初为空中交通数据构建的可视化工具，并用在了几个新 demo 上。[最早的之一](https://clickhouse.com/blog/fsq)基于 Foursquare 数据，在地图上展示商店、餐厅、公园、游乐场和纪念碑等地点。

![fsq-screenshot.png](https://clickhouse.com/uploads/fsq_screenshot_f3955a7908.png)

后来，Alexey 探索了一个从飞机遥测数据推导天气状况的非常规数据集。数据被摄入 ClickHouse，[实验被端到端复现](https://clickhouse.com/blog/planes-weather)。

![weather-screenshots.png](https://clickhouse.com/uploads/weather_screenshots_450ade09a4.png)

[接着他转向一个关于鸟类观察的数据集](https://clickhouse.com/blog/birds)，同样摄入 ClickHouse，并在 [adbs.exposed](https://adsb.exposed/?dataset=Birds&zoom=5&lat=52.2278&lng=5.0977) 上可视化。

![birds-screenshot.png](https://clickhouse.com/uploads/birds_screenshot_66eab44304.png)

而这仍然不够。临近年末前几周，Alexey [上线了一个新网站](https://clickhouse.com/blog/velocity)，用来跟踪 ClickHouse 团队在 GitHub 上的活动。

![velocity-screenshot.png](https://clickhouse.com/uploads/velocity_screenshot_ad779dfae3.png)

谢谢你，Alexey，谢谢你今年带来的所有这些 demo。

## 为什么这些 demo 重要

回头看，这些 demo 覆盖了差异很大的用例：从实时仪表盘到公开分析站点，再到智能体驱动的界面。但它们都依赖同样的核心思路。存原始数据，用物化视图塑形，让查询保持显式，然后让性能去简化系统剩下的部分。

所有这些 demo 都是公开构建的。代码、schema 和查询都在那里，可以被阅读、复用和改造。它们不是幻灯片上的参考架构，而是可以拆开、并在此基础上构建自己应用的可运行系统。

> 💡 **译注**：为什么这些 demo 反复强调「公开可运行」而不是「架构图」？因为 demo 的真正产出不是界面，而是**可验证的取舍证据**：StockHouse 证明了一个直连 WebSocket 的 Go 进程加物化视图就够了，不需要引入 Flink 之类的外部流处理器；ClickGems 证明了「原始数据 + 物化视图 + 用户可见 SQL」这套模式在 2 万亿行规模上仍然成立。这些结论只有当代码、schema、查询全部公开、别人能自己跑一遍时才可信。反过来，幻灯片上的参考架构无法被证伪，也就无法作为选型依据。对读者来说，判断一个 demo 值不值得参考的标准很简单：你能不能把它拆下来，改成自己数据集的形状。

这种开放很重要，尤其是与真实数据和真实规模结合时。正如我在开头与 Tom 讨论的那样，demo 让人有可能感受到 ClickHouse 所允许我们运行的速度与规模。你能看到查询在毫秒内返回，看到仪表盘实时更新，探索那些用许多其他系统处理起来会不切实际的数据集。

对我来说，这正是 demo 补充 benchmark 的地方。

2026 年我们会继续构建更多 demo。

## 总结

- **demo 与 benchmark 是互补而非替代关系**：benchmark 给出数字，demo 让人感知到数字意味着什么，两者缺一都不足以支撑选型判断。
- 反复出现的设计模式只有四步：原始数据按原样保留 → 物化视图预聚合成常见查询的形状 → 查询保持显式、用户可自行运行 → 用性能把系统其余部分简化掉。
- StockHouse 说明实时摄入不一定需要流处理框架：一个直连 WebSocket 的 Go 进程用 native 接口批量写入即可，难点转移到查询侧的预聚合。
- ClickGems/ClickPy 说明同一套代码库可以承载完全不同领域的公开数据集（RubyGems 与 PyPI），2 万亿行是这套模式的已验证规模。
- AgentHouse 的边界要看清：它证明的是「LLM 生成 SQL + 真实数据 + 可见 SQL」这条链路的可行性，而不是「自然语言取代 SQL」；透明性仍是前提。
- 这些 demo 真正的价值是**可拆解**——代码、schema、查询全部开源，读者可以按自己数据集的形状改造，而不是对着架构图猜细节。
