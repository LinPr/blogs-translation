# 推出内嵌在 ClickHouse 中的 ClickStack

> 原文标题：Introducing ClickStack embedded in ClickHouse
> 原文链接：https://clickhouse.com/blog/clickstack-embedded-clickhouse
> 发布日期：2026-07-28
> 原文作者：The ClickStack Team

---

## 核心要点

- 从 **26.2** 起 ClickStack 有了第三种分发方式：ClickStack UI 直接嵌入 ClickHouse 二进制——装完 ClickHouse 打开 `http://localhost:8123` 选 ClickStack 就能用。
- 嵌入只让二进制增大约 **4.1 MB**（正文另一处说约 4.2 MB），因为资源是 **gzip 压缩后打成静态数组**编进代码，而不是塞一整个 Node.js 运行时。
- 定位明确：**只用于本地探索、学习和观察你自己的 ClickHouse**，不做生产部署；没有持久化，因此告警、看板与查询的保存、以及依赖 WASM Python 运行时的 Event Patterns 都被裁掉了。
- 工程上的约束是硬碰硬的三条：不能引入 Node.js 依赖、文件必须编进二进制而非落在文件系统、体积不能显著膨胀。最终方案是「发布时构建静态产物 → git submodule 携带 → cmake 生成 C++ 数组 → `#include`」。
- 装上之后 `system.query_log` / `metric_log` 这些内部日志表直接变成可观测对象：用一个 Log Source 指向 `system.query_log`，就能看到查询耗时、内存占用和用了哪些 projection。

## 导读

ClickStack 过去只有两条路：Docker 单容器跑全栈，或者按组件拆开部署进生产。这次加的是第三条——把 UI 编进 ClickHouse 二进制本身。它解决的不是生产问题，而是「想试一下」的门槛问题：不用起容器、不用配 collector、不用等 UI 镜像，装完库就能看数据。文章后半段花了很大篇幅讲这 4 MB 是怎么塞进去的，读下来能看清一个成熟 C++ 项目面对「要不要引入前端运行时」时的真实取舍，以及为什么最终选择了在发布时构建、在编译期嵌入这条更笨但更可控的路。

## TLDR {#tldr}

从 26.2 开始，我们引入一种新的分发方式：**内嵌在 ClickHouse 中的 ClickStack UI**。ClickStack UI 现在被直接分发并嵌入 ClickHouse 二进制，让你可以轻松在本地实例上试验可观测性、探索自己的数据集，甚至观测 ClickHouse 本身。只需访问 https://localhost:8123，选择 "ClickStack"，就可以开始探索。

## 引言 {#introduction}

历史上，ClickStack 一直通过基于 Docker 的分发方式提供。你可以在[单个容器里跑全栈](https://clickhouse.com/docs/use-cases/observability/clickstack/deployment/all-in-one)用于测试和试验，或者在走向生产时[把每个组件独立部署](https://clickhouse.com/docs/use-cases/observability/clickstack/deployment/hyperdx-only)——用 [Helm 之类工具](https://clickhouse.com/docs/use-cases/observability/clickstack/deployment/helm)分别运行 UI、collector 和 ClickHouse。

再后来，我们在 ClickHouse Cloud 里[推出了托管版 ClickStack](https://clickhouse.com/blog/introducing-managed-clickstack-beta)，由我们托管 UI 和 ClickHouse。用户可以享受集成鉴权，以及 ClickHouse Cloud 的存算分离——既能把数据长期保留在对象存储，又能独立伸缩算力，把每 GB 成本压到最低。

**从 26.2 起，我们加上第三种选择。**

ClickStack UI 现在直接内嵌在 ClickHouse 二进制里。乍一看，把一个 Web 应用塞进高性能 C++ 数据库听起来会让二进制体积显著膨胀。实际上我们把额外占用控制在了 **4.1 MB 以内**，确保安装依然轻量、快速。

这意味着现在安装 ClickHouse 就等于开箱获得 ClickStack。无论你用 Docker、下载二进制，还是通过喜欢的包管理器安装，ClickStack 都立即可用。只要装好 ClickHouse，访问 [http://localhost:8123](http://localhost:8123)，在菜单里选中 ClickStack，几秒之内你就可以开始探索自己的日志、trace 和指标。

官方也提供了一段演示视频：[ClickStack embedded in ClickHouse](https://www.youtube.com/watch?v=s1MGNcVNvNg)。

## 为探索与本地开发而构建 {#built-for-exploration-and-local-development}

内嵌版 ClickStack UI 是为本地探索、学习，以及用可观测性 UI 探索你自己的 ClickHouse 数据而设计的。它不面向生产部署。

这种分发方式让在本地 ClickHouse 实例上试验可观测性变得容易——你可以探索自己的数据集，甚至观测 ClickHouse 本身。ClickHouse 本就暴露了丰富的内部日志和指标，这些对诊断和优化性能极有价值；ClickStack UI 提供了便捷的可视化手段，让你更好地理解实例的行为。

![用内嵌 ClickStack 观察本地 ClickHouse 的示意图](https://clickhouse.com/uploads/clickstack_mar2026_image4_da7cac1173.png)

![ClickStack 的检索视图](https://clickhouse.com/uploads/clickstack_mar2026_image7_45f3e11739.png)

![ClickStack 的图表视图](https://clickhouse.com/uploads/clickstack_mar2026_image1_b8e282373a.png)

![ClickStack 的 ClickHouse 预设看板](https://clickhouse.com/uploads/clickstack_mar2026_image9_e4198f5349.png)

> ClickHouse 预设看板对于诊断本地问题和性能问题很有用。用户也可以检索本地日志，并在 system 指标表上构建可视化。

对于更大规模或生产部署，我们始终建议把 ClickStack 各组件独立运行。

内嵌版还刻意省略了某些能力，以保持分发包小、体验简单：没有持久状态存储，因此告警、看板与查询的持久化都被关闭；[Event patterns](https://clickhouse.com/docs/use-cases/observability/clickstack/event_patterns)功能也没有包含，因为它需要[一个 WASM Python 运行时](https://clickhouse.com/blog/event-patterns-clickstack#how-clickstack-implements-event-patterns)，会撑大体积。

其中一些限制未来可能会用浏览器端存储之类的方案解决，但目前的重心是简单与易上手。

如果你打算大规模运行 ClickStack，或者需要告警与持久化，那么[开源 Docker 版本](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started/oss)或[托管云服务](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started/managed)仍然是推荐路径。

## 技术挑战 {#the-technical-challenges}

给好奇的读者：把一个完整的 Web 应用塞进 C++ 数据库二进制，涉及一些有意思的工程决策。

### 前提约束 {#assumptions}

把 ClickStack 嵌入 ClickHouse，意味着要在核心团队设定的一组严格条件内工作，这些条件反映了对 ClickHouse 二进制的工程标准要求：

1. 给 ClickHouse 增加一个 [Node.js](http://node.js) 依赖是不可接受的
2. 文件必须嵌入二进制，而不是散落在文件系统某处
3. ClickStack 不应显著膨胀二进制体积

### Next.js 的那部分 {#the-nextjs-parts}

支撑 ClickStack 的 UI——HyperDX——是一个 Next.js 应用。熟悉的人知道，Next.js 是一个全栈框架，它在把页面发给客户端之前先在服务端渲染，也就是说前端和后端都被打包进同一个应用。它既能提供静态页面，也能提供动态 HTML。然而，要在不引入 Node.js 依赖的前提下提供动态页面，就意味着要重写大量 Next.js 内部实现。这等于把动态页面这条路排除掉了。幸运的是，ClickStack 大量使用静态页面：浏览器里仍有 React 在跑，但服务端动态渲染发生的次数很少。

ClickHouse 已经有一些现成的 HTML 页面，比如用于在 WebUI 里执行查询的 `play.html`，以及提供若干查看 ClickHouse 实例健康状况的实用看板的 `dashboards.html`。`dashboards.html` 甚至还加载了一些 JavaScript！

不过，这两者与「提供一个现代全功能网站（比如 ClickStack）的 webpack 产物」的复杂度相去甚远。我会在[打包进 ClickHouse](/blog/clickstack-embedded-clickhouse#bundling-into-clickhouse) 一节讲到那份复杂度，但现存的这些网页意味着我们只需少量自定义功能就能再挂一个 handler。

### ClickStack 现有的变体与连接 ClickHouse 的方式 {#clickstack-existing-variations-and-connecting-to-clickhouse}

ClickStack 已经依赖若干组件来完成核心功能。标准应用包含 Next.js、Express 和 MongoDB。Express 与 MongoDB 主要用于保存检索、看板和 source 的 CRUD 持久化层。Express 服务同时充当 ClickHouse 的代理，并处理鉴权，以确保数据库凭证不会泄露到前端。可以安全地假定：把 ClickStack 嵌进 ClickHouse 时，Express 后端、MongoDB 和代理层都不会存在。

不过我们此前已经有一个[演示站点](https://play-clickstack.clickhouse.com)，它具备我们所需的大部分能力：连接存在 session storage 里，source 持久化在 local storage，并且可以不经代理层直接查询 ClickHouse。唯一需要的改动是把所有链接都加上 "/clickstack" 前缀。有了这套机制，我们就可以尝试把它打包进 ClickHouse。

> 我们还决定移除 `pyodide`——一个用于 ClickStack「Event Patterns」功能的浏览器端 WASM Python 运行时，纯粹是因为它的体积会把 ClickHouse 二进制撑到超出我们能接受的程度。

### 打包进 ClickHouse {#bundling-into-clickhouse}

ClickHouse 使用大量第三方库，并通过 git submodule 管理。这意味着更新某个依赖的版本只需 checkout 特定 commit 再重新构建 ClickHouse。这给我们提供了基础：只要能把 ClickStack 做成一个可用的子模块，升级到更新的 ClickStack 版本就可能很轻松。

构建 ClickHouse 需要许多配套工具，比如 `cmake`、`ccache`、`ninja` 等等，但**不包括** Node.js。为了减少本地开发的摩擦、也缩短构建时间，引入 [node.js](http://node.js) 这种影响面很大的新依赖不是一个选项。一个好的替代方案是：在发布时生成静态打包产物，并直接放进一个 git submodule。由于不想把 ClickStack 仓库搞得很乱，我们为此新建了一个仓库，它可以可复现地 checkout 某个 ClickStack 版本、构建静态产物并更新打包结果——理想情况下，这一切在 ClickStack 发布新版本时自动完成。

但我们还有个问题：文件现在已经出现在 ClickHouse 的构建里了，可怎么把它们嵌进去？

C++ 确实有 `#embed` 宏，可以把已知文件以原始字节的形式嵌入，而不是作为文件引用。可惜 [Next.js](http://next.js) 的一个特点是它会输出看起来随机的文件名，而且数量很多。为处理这个问题，我们用一些 `cmake` 技巧**动态生成**一个 C++ 文件，它做以下事情：

1. 创建一个新文件，写入若干静态定义，特别是一个包含文件名、字节内容和 MIME 类型的结构体定义
2. 找出 contrib/clickstack/out 下的所有文件
3. 按名字排序
4. 对每个文件：
   1. 对文件做 gzip（减小二进制体积，也减小发给浏览器的字节数）
   2. 在数组中生成一个条目

生成出来的文件随后被简单 `#include` 进去。之后，当有请求打到 `/clickstack` 这个 HTTP handler 时，会做一次文件名的二分查找；找到就按对应的 MIME 类型返回文件。在浏览器里，用户必须提供用户名和密码凭证以通过 ClickHouse 鉴权，这些凭证随后被用来直接通过 HTTP 查询 ClickHouse。

![](https://clickhouse.com/uploads/clickstack_mar2026_image3_ab1eabc337.png)

最终的结果是一处非常精简的增补：约 4.2 MB，直接嵌进二进制本体。

{{< figure src="/images/posts/clickhouse/blog-0405-clickstack-embedded-clickhouse/01-flow.svg" caption="静态资源的嵌入链路：Next.js 产物在发布时构建成静态文件，由 git submodule 携带，cmake 生成含文件名/字节/MIME 的 C++ 数组，编译期 #include 进二进制，请求 /clickstack 时二分查找返回。" >}}

> 💡 **译注**：为什么「发布时构建 + 编译期嵌入」比「运行期起一个前端服务」更好？从产品看，后者只多一个进程；但从 ClickHouse 的分发现实看，代价完全不同——ClickHouse 要在几十种平台、上百种安装方式（deb/rpm/tgz/Docker/Homebrew）上以单二进制交付，任何运行期依赖都会让「装完就能用」这个承诺失效，也让构建链路多出一个 Node.js 工具链的维护面。把静态产物在发布时构建好、以 gzip 数组编进二进制，等于把复杂度锁死在发版流程里：用户侧零依赖，运行时只有一次二分查找的开销，升级 ClickStack 也只是换一个 submodule commit 再重新编译。代价是每次 ClickStack 更新都要重编 ClickHouse，以及体积确实涨了 4 MB 左右——这就是为什么它只能用于本地探索，而生产仍然推荐独立部署。

## 上手 {#getting-started}

想试内嵌在 ClickHouse 里的 ClickStack，按平常的方式安装 ClickHouse 即可。你可以用一行安装脚本：

```bash
curl https://clickhouse.com/ | sh
```

或者参考开源快速开始[指南](https://clickhouse.com/docs/getting-started/quick-start/oss)了解其他方式。

在这个例子里，我们会开启内部日志，这样你就能观察自己的 ClickHouse 实例，包括执行过的查询和资源使用情况。

下载二进制之后，切换到你希望 ClickHouse 存放数据的目录，然后创建一个配置片段来开启查询日志和指标日志：

```bash
mkdir -p config.d && echo "<clickhouse><query_log><database>system</database><table>query_log</table></query_log><query_thread_log><database>system</database><table>query_thread_log</table></query_thread_log><query_views_log><database>system</database><table>query_views_log</table></query_views_log><metric_log><database>system</database><table>metric_log</table></metric_log><asynchronous_metric_log><database>system</database><table>asynchronous_metric_log</table></asynchronous_metric_log></clickhouse>" | sudo tee ./config.d/query_logs.xml > /dev/null
```

这会追加到默认配置之上，并开启 system 日志表。

启动服务，然后在浏览器里打开 [http://localhost:8123/clickstack](http://localhost:8123/clickstack)：

```bash
./clickhouse server
```

到本地实例的连接会自动创建。如果你已经加载了 OpenTelemetry 数据，ClickStack 会检测到并自动创建 source。在全新安装的情况下，会提示你新建一个 source。在这个例子里，我们新建一个指向 `system.query_log` 的 **Log Source**。

![](https://clickhouse.com/uploads/clickstack_mar2026_image8_3e2b3fa28f.png)

> 配置：`Name: Query Logs`
>
> `Database: system`
>
> `Table: query_log`
>
> `Timestamp Column: event_time`
>
> `Default Select: event_time, query_kind, query, databases, tables, initial_user, projections, memory_usage, written_rows, read_rows, query_duration_ms`。

保存这个 source，你会被带到检索视图，查询日志应当立刻开始出现。

到这一步，你就在观测你自己的 ClickHouse 实例了。

![](https://clickhouse.com/uploads/clickstack_mar2026_image5_4ac157885b.png)

不妨打开位于 [http://localhost:8213/play](http://localhost:8213/play) 的 play UI，跑几条查询，然后看它们出现在 ClickStack 里。用默认的选择集，你可以看到执行时间、内存占用，以及其他有用的元数据（例如用到了哪些 projection）。

我们还内置了一个 ClickHouse 预设看板，可以从左侧导航菜单打开。它能提供查询延迟与慢查询的洞察、标出最耗时的查询模式、显示每张表的查询数量，并呈现 CPU 使用率、内存消耗、S3 请求和写入活动等关键系统指标。这些视图合起来，让你对 ClickHouse 实例立即拥有可观测性，而这一切完全由内嵌的 ClickStack UI 驱动。

![](https://clickhouse.com/uploads/clickstack_mar2026_image2_42373b1362.png)

想继续探索 ClickStack、学习它的功能，我们建议用我们的[示例数据集](https://clickhouse.com/docs/use-cases/observability/clickstack/sample-datasets)来试。其中包含来自 [OpenTelemetry demo](https://github.com/ClickHouse/opentelemetry-demo) 的[可观测性示例数据](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started/sample-data)，以及用于[探索 session replay 功能](https://clickhouse.com/docs/use-cases/observability/clickstack/example-datasets/session-replay-demo)和监控[本地基础设施与 ClickHouse 实例](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started/local-data)的示例。

## 结论 {#conclusion}

ClickStack 现在直接内嵌在 ClickHouse 中，上手可观测性就像安装数据库本身一样简单。没有额外配置，没有要单独跑的服务，也没有需要部署的外部 UI。几秒之内，你就可以开始探索日志、trace、指标，乃至 ClickHouse 自身的内部行为。

我们希望这种分发方式能降低入门门槛，让人更容易用自己本地的数据集发现 ClickStack 的价值。它提供了一个实用的环境，用来学习产品、跑演示、培训团队、试验查询，并在开发过程中理解 ClickHouse 的行为。

我们期待看到社区如何使用它、并为它的演进做出贡献。

---

## 今天就上手

想看看 ClickHouse 在你自己的数据上表现如何？几分钟就能开始用 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1431-get-started-today-sign-up&utm_blogctaid=1431)

---

## 总结

- **这是「降低试错成本」的分发，不是生产方案**：目标用户是想在本地快速看一眼可观测性效果的人；没有持久化、没有告警、没有 Event Patterns，都是为把体积和复杂度压住而做的主动取舍。
- **体积账很关键**：4.1–4.2 MB 的增量和「不引入 Node.js」是硬约束下的结果——gzip 压缩的静态数组 + 编译期 `#include`，让体积和运行时开销都可控；一旦把 `pyodide` 放进来，这个账就不成立了。
- **复用演示站点是最省力的一步**：`play-clickstack.clickhouse.com` 本就具备 session storage 连接、local storage source、直连 ClickHouse 三项能力，改动只剩链接前缀，这比从零改一套免后端架构划算得多。
- **自观测是意外的高价值场景**：`system.query_log`、`metric_log`、`asynchronous_metric_log` 一开，预设看板立刻能给出查询延迟、慢查询、projection 使用情况——调试 ClickHouse 自己时，这比翻日志文件直观。
- **注意一处原文不一致**：引言说「4.1 MB 以内」，技术部分说「约 4.2 MB」，两处口径略有差异，实际值应以此为准的官方发布包为准。
