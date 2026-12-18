# 客座博客：用 Grafana 给 Ballerina 做一次「改造」

> 原文标题：Guest Blog Post: Ballerina Makeover with Grafana
> 原文链接：https://grafana.com/blog/guest-blog-post-ballerina-makeover-with-grafana/
> 发布日期：2018-07-13

---

## 核心要点

- Ballerina 把可观测性做进了语言运行时，只要 `ballerina run hello.bal --observe` 就自带一个 Prometheus 指标端点（默认 9797 端口），不需要额外埋点库。
- 整条链路是标准的三段拉取模型：Ballerina 服务暴露 `/metrics` → Prometheus 定时 scrape（示例 `scrape_interval: 15s`）→ Grafana 用 PromQL 查 Prometheus。
- 三个组件全部可以一行 `docker run` 跑起来：Prometheus 映射 19090，Grafana 映射 3000，默认口令 `admin:admin`。
- 官方 dashboard 编号 **5841**，导入后立刻能看到 HTTP 服务/客户端、SQL 客户端、Ballerina 调度器三类指标。
- 调度器指标默认不采集，必须额外设 `b7a.runtime.scheduler.statistics=true`，否则 dashboard 里那一片面板是空的。

## 导读

这是一篇 2018 年的客座文章，回答的是「一门新语言怎么把自己的运行时指标接到 Grafana 上」这个问题。结论很直接：Ballerina 选择了 Prometheus 作为指标出口、Grafana 作为展示层，因为前者已经是云原生事实标准、后者是开源可视化的事实标准，语言本身不需要自造监控面板。读完之后你能拿到一份可复现的最小环境：一个 30 行的 Ballerina 服务、一份 `prometheus.yml`、两条 docker 命令、一个 dashboard ID。同时也能看清 2018 年「语言内置可观测性」的原始形态与它留下的坑——比如 `--observe` 默认关闭、调度器统计要单独开开关。

---

*本文是 Ballerina 团队提供的客座文章，作者 Anjana 演示了如何用 Grafana 轻松可视化 Ballerina 服务的指标，并一步步带你完成各组件的安装与配置。他们还为 Grafana 社区提供了一张 Ballerinacon 的免费门票。*

[Ballerina](https://ballerina.io) 是一门云原生编程语言，正在微服务开发领域获得越来越多的采用。Ballerina 是一门通用、并发、支持事务、静态强类型的编程语言，同时具备文本语法与图形化语法。它把分布式系统集成的基础概念、思想和工具直接引入语言本身，包括分布式事务、可靠消息传递、流处理、工作流以及容器管理平台。Ballerina 是 Apache 2.0 许可下的开源项目，由 Ballerina 社区开发。

Ballerina **在设计上就是可观测的**——这一特性被烤进了语言运行时本身。其目的是让用户能随时理解自己部署的状态，从而预测系统行为，并在必要时准备纠正措施。监控系统指标是其中最重要的一个方面，而如果只有数据、却没有合适的可视化方式，那这些数据几乎毫无用处。这就是 Ballerina 选择 Grafana 来承担这项工作的原因——它是分析可视化领域的开源行业领导者。

Grafana 是一个功能丰富的时间序列数据可视化与 dashboard 工具，可以可视化来自 40 多个不同数据源的数据，并且通过它的插件架构还能扩展到更多数据源。Ballerina 用 [Prometheus](http://prometheus.io) 收集指标，我们可以对它发起查询来做更多时间序列运算与数据变换。而 Grafana 默认就把 [Prometheus](https://grafana.com/oss/prometheus/?pg=guest-blog-post-ballerina-makeover-with-grafana&plcmt=in-text) 作为数据源支持。下面我会一步步演示如何监控并可视化一个 Ballerina 服务。

#### 实现 Ballerina 服务

先看如何写一个简单的 Ballerina 服务，以便监控它的调用指标。首先你需要[下载并安装 Ballerina](https://ballerina.io/learn/#installation)。

按下述代码创建 Ballerina 服务，保存为 `hello-service.bal`。

```
import ballerina/http;
import ballerina/log;
service<http:Service> hello bind { port: 9090 } {
    sayHello(endpoint caller, http:Request req) {
        http:Response res = new;
        res.setPayload("Hello, World!");
        caller->respond(res) but { error e => log:printError(
                           "Error sending response", err = e) };
    }
}
```

用下面的命令运行该服务：

```bash
$ ballerina run hello-world.bal --observe
```

**注意**：`--observe` 开关用于启用 Ballerina 的可观测性特性——目前它默认是关闭的。

此时服务会启动，并准备好在 <http://localhost:9090/hello/sayHello> 接受请求。你应该能在控制台看到如下输出：

启动中的 Ballerina 服务

你会注意到它还打印了 Prometheus HTTP 端点——这是一个内部服务，被拉起来专门把 Ballerina 指标提供给 Prometheus server。下一节会讲 Prometheus 是如何拉取这些数据的。

#### 配置指标采集

指标采集由 Prometheus 完成。为了快速安装，我们用 Docker 来跑 Prometheus。前提是你机器上已经[装好了 Docker](https://www.docker.com/)。

第一步，在 `/tmp` 下创建 `prometheus.yml`，写入以下内容：

```
global:
  scrape_interval:     15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'prometheus'
    static_configs:
      - targets: ['IP:9797']
```

这里的 `IP` 应该是你网络接口的 IP 地址，**不要填回环地址**。基本上，有了这份配置，Prometheus 就会去和之前由 Ballerina 服务启动的指标端点通信。上面这份 `prometheus.yml` 会以 volume 挂载的方式给到 Docker 实例，Prometheus 在容器里就把它当作配置文件。

现在执行下面的命令在 Docker 里运行 Prometheus：

```bash
$ docker run -p 19090:9090 -v /tmp/prometheus.yml:/etc/prometheus/prometheus.yml prom/prometheus
```

在 Docker 中运行 Prometheus

现在 Prometheus 会轮询 Ballerina 服务的指标数据，并存进它自己的时间序列数据存储里。

#### 用 Grafana 可视化指标

现在我们已经有了一个可查询的数据源（Prometheus），可以用 Grafana 把指标在 dashboard 里可视化出来了。

用下面的命令安装并运行 Grafana：

```bash
$ docker run -d --name=grafana -p 3000:3000 grafana/grafana
```

安装并运行 Grafana

现在访问 <http://localhost:3000/> 就能打开 Grafana。在这里你可以用默认用户名/口令登录：`admin:admin`。

接下来我们给 Grafana 新增一个数据源，设置如下：

Prometheus 数据源的设置

数据源保存后，已经准备好的 Ballerina dashboard 可以在 [https://grafana.com/dashboards/5841](https://grafana.com/dashboards/5841?pg=guest-blog-post-ballerina-makeover-with-grafana&plcmt=in-text) 找到。要把它加到 Grafana 里，点击 [+] -> Import -> 输入 5841 -> Load。dashboard 添加完成后，你立刻就能看到由它可视化出来的指标。

下图示意这条链路上「谁向谁要数据」：

![三段式拉取模型：Ballerina 只负责暴露 metrics 端点，Prometheus 按 15s 间隔主动拉，Grafana 从不直接接触 Ballerina——所以 Prometheus 挂掉不会影响业务，只会让图变空。](/images/posts/grafana/103-guest-blog-post-ballerina-makeover-with-grafana/01-flow.svg)

#### 默认 dashboard 里的可视化

**HTTP 服务 / 客户端指标**

- 服务级与客户端级统计，例如 request/min、errors/min、error%、HTTP 错误码分布等……

**SQL 客户端指标**

- RDBMS 连接器相关指标，例如 SQL 查询执行吞吐、响应时间分位数、SQL 错误分布等……

**Ballerina 系统指标**

- 主要包含基于 Ballerina 调度器的指标，例如正在运行的 worker 数、等待响应的 worker 数等……
- 要产生 Ballerina 调度器指标，必须把 Ballerina 环境变量 `b7a.runtime.scheduler.statistics` 设为 `true`：

```bash
$ ballerina run hello.bal --observe -e b7a.runtime.scheduler.statistics=true
```

我们的 hello-world 服务被调用时的指标可视化

hello-world 服务被反复调用时的 Ballerina 调度器统计

如果我们有 HTTP 客户端操作和 SQL 操作执行，Grafana dashboard 面板的预览分别如下

所以可以看到，借助 Grafana，我们不费什么力气就为 Ballerina 指标做出了一个漂亮优雅的 dashboard。它还提供了暴露各数据源独有查询特性的能力，从而能最优地利用底层 TSDB 的特性，并在 dashboard 中提供了丰富的查询模板支持。所有这些特性让我们为 Ballerina 运行时构建出了一套可用且健壮的指标可视化方案。

> 💡 **译注**：这里为什么值得单独强调「语言内置可观测性」？因为 2018 年的主流做法是给每种语言装一套 agent 或 SDK（Java 有 JMX exporter、Go 有 client_golang 库），埋点位置、指标命名、标签语义全靠开发者自觉，同一个公司里两套服务往往对不齐。Ballerina 把 metrics 端点做进 runtime，意味着「只要用 `--observe` 启动，指标就在那儿」，命名也由语言统一规定，Grafana 那边可以直接铺通用 dashboard。代价是配置项藏在环境变量里（例如 `b7a.runtime.scheduler.statistics`），默认值偏保守，不读文档就会以为面板坏了。这也是后来 OpenTelemetry 要走「自动插桩 + 语义约定」这条路线的同一个动机。

#### [Ballerinacon](https://con.ballerina.io/)

**日期：2018-07-18**

旧金山全天活动，同时向全球直播。可获得关于微服务开发最佳实践、弹性、集成、Docker 与 Kubernetes 部署、Service Mesh、serverless、测试驱动微服务开发、生命周期管理、可观测性（包括 Grafana！）以及安全的高强度培训。

Grafana 社区成员可免费参加：购票时使用优惠码 **BalCon-Grafana**，享受 100% 折扣。

## 总结

- 这套环境的价值在于「最小可复现」：一个 30 行的服务、一份 15 行 YAML、两条 `docker run`，就能把「语言运行时 → Prometheus → Grafana」跑通，适合作为接入新语言监控的模板。
- 关键参数是 `prometheus.yml` 里的 `targets: ['IP:9797']`：`9797` 是 Ballerina 内置 metrics 端点，而 `IP` 必须是网络接口地址而非 `127.0.0.1`——因为 Prometheus 跑在容器里，回环地址指向的是容器自己，这是最常踩的一个坑。
- 端口映射有意的错位（Prometheus 宿主 19090、Grafana 3000）避免了与宿主上已有服务抢占 9090/9090 的冲突，但在 Grafana 里配数据源时 URL 要写宿主可达的那个地址。
- 调度器指标默认关闭，需要显式加 `-e b7a.runtime.scheduler.statistics=true`；只加 `--observe` 时 dashboard 那一排面板会一直是空的，很容易被误判成数据链路断了。
- 文章时代感明显：dashboard 靠社区编号 5841 手工导入，数据源靠手填表单；今天这些步骤大多被 provisioning（YAML 声明式数据源与 dashboard）取代，但「拉取模型 + 单一查询入口」的骨架没变。
