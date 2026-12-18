# k6 与 JMeter 负载测试对比

> 原文标题：Comparing k6 and JMeter for load testing
> 原文链接：https://grafana.com/blog/k6-vs-jmeter-comparison/
> 发布日期：2021-01-28

---

## 核心要点

- JMeter 1998 年由 Apache 基金会发布、用 Java 编写，当前版本 5.4，靠 GUI 起家，22 年的社区积累换来极厚的文档与第三方教程。
- k6 2017 年由 Load Impact 发布、用 Go 编写、脚本用 JavaScript，当前版本 0.30，卖点是「测试即代码」和开发者体验。
- 执行模型是两者性能差距的根源：JMeter 是 1 线程 1 虚拟用户，线程默认栈 1 MB、阻塞即浪费；k6 是 1 goroutine 1 虚拟用户，起始约 100 KB，由 Go Scheduler 复用线程。
- 实测内存差距悬殊：同一份压测，JMeter 占 760 MB，k6 占 256 MB；单实例 k6 常能跑到 3–4 万并发 VU、约 30 万 RPS。
- 测试级阈值（thresholds）是 k6 的原生能力，JMeter 只能靠 Duration Assertion、定时器、Jenkins Performance Plugin 等四种绕法拼出来。
- 结论不是「谁更好」：传统测试团队、需要大量协议与现成报告选 JMeter；跨职能协作、要进 CI/CD、要和 JavaScript 应用代码同源选 k6。

## 导读

这篇文章回答的是一个很容易被问成「站队」的问题：k6 和 JMeter 到底该选哪个。作者本人是从 JMeter 阵营转过来的性能测试顾问，他没有给出「k6 更好」的结论，而是把两个工具各自擅长的场景拆开讲——快速上手、社区厚度、分布式压测、内置报告，以及执行模型、脚本可维护性、目标导向测试。读完你会拿到一张可以对照自己团队情况的决策表，也会明白为什么「1 线程 1 用户」这个看似无害的设计，会在压测规模上去之后变成真金白银的成本。

---

当我在[去年 11 月底加入 k6 团队](https://www.youtube.com/watch?v=zcYeboT5FYE&list=PLJdv3RhAQXNHsC8OOV3ZjwZvC9tRoAYF2)时，脑子里最先冒出来的问题是：「它和 JMeter 比起来怎么样？」我来自性能测试咨询背景，过去几年里 JMeter 一直是我毫无疑问的首选工具。

那么我为什么会在 k6 的地盘上谈我有多喜欢 JMeter？首先，k6 团队相当开放透明，尤其是在 k6 还有哪些地方可以改进这件事上；其次，我想分享自己愿意把 k6 当作[负载测试](https://grafana.com/load-testing/?pg=k6-vs-jmeter-comparison&plcmt=in-text)工具来探索的理由——也正是这些理由，最终说服我加入了做它的团队。

## JMeter 是什么？

[JMeter](https://jmeter.apache.org/) 是 [Apache 基金会](https://www.apache.org/)完全用 Java 构建的开源[负载测试工具](https://grafana.com/load-testing/load-testing-tools/?pg=k6-vs-jmeter-comparison&plcmt=in-text)。它于 1998 年首次发布，当年引起轰动，是因为它敢于挑战那些更流行但收费的负载测试工具：别人卖大价钱的东西，它直接免费公开给所有人使用。虽然脚本也可以用代码扩展，但 JMeter 里大部分脚本工作是通过 UI 完成的。截至本文写作时，JMeter 的最新版本是 5.4。

## k6 是什么？

k6 是 [Load Impact](https://loadimpact.com) 于 2017 年发布的开源[负载测试工具](https://github.com/grafana/k6)。LoadImpact 此前的业务由 SaaS 平台（即今天的 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=k6-vs-jmeter-comparison&plcmt=in-text)）和专业服务两部分组成。k6 用 Go 编写，但脚本用 JavaScript 编写。与 JMeter 的路子相反，k6 的主要卖点是基于代码的脚本编写，以及把开发者体验放在极高的优先级上。k6 的最新版本是 0.30。

## 哪个更好？

本文讨论的不是哪个工具*更好*。因为无论我们多想要一个干脆的答案，世上都不存在「最好的工具」。一切取决于你团队所处的具体情形：测什么、怎么测、为什么测、什么时候测。

我在这里想回答的问题是：*这两个工具各自在什么场景下更出色？*

---

## JMeter 在哪些场景下更出色？

### 当你想快速上手时

JMeter 有 GUI。很多测试团队仅仅凭这一点就决定了负载测试工具的选型。有时候，如果团队里没人做过负载测试、需要从零学一个新工具，那么像 JMeter 这样由 GUI 驱动的工具就是摩擦最小的选择。对于习惯了 Postman、SOAPUI 这类基本无需写代码的界面的测试人员来说，带 GUI 的工具没那么吓人。

我一直认为 JMeter 对用户友好，但一位做开发的朋友最近指出：你第一次打开 JMeter 时看到的 Test Plan 界面，完全没有提示你该怎么创建一个 HTTP sampler，也没有任何一个图标能往 test plan 里添加元素。你得自己摸索一阵才会发现，右键点击 test plan，或者走 **Edit** > **Add**，才会弹出你真正需要的「Add」菜单。他说得有道理：UI 的好坏在某种程度上是主观的。但我仍然认为，对非开发者来说，摸索一个 UI 肯定比摸索一段代码更容易。

k6 的工具本身不带 GUI，但 [k6 Test Builder](https://grafana.com/docs/k6/latest/using-k6/test-authoring/test-builder/?pg=k6-vs-jmeter-comparison&plcmt=in-text) 是免费提供的。它是一个用 GUI 界面创建测试的方式，虽然它被放在 k6 cloud 里，但使用它不需要任何订阅。不过它的功能没有 JMeter 那么完整。

JMeter 还开箱支持大量协议与特性。下面是 JMeter [官方列出的支持协议](https://jmeter.apache.org/index.html)：

- Web - HTTP、HTTPS（Java、NodeJS、PHP、[ASP.NET](http://ASP.NET)，……）
- SOAP / REST web services
- FTP
- 通过 JDBC 访问数据库
- LDAP
- 通过 JMS 访问面向消息的中间件（MOM）
- 邮件 - SMTP(S)、POP3(S) 和 IMAP(S)
- 原生命令或 shell 脚本
- TCP
- Java Objects

作为对比，k6 支持以下协议：

- Web - HTTP/1.1、[HTTP/2](https://grafana.com/docs/k6/latest/using-k6/protocols/http-2/?pg=k6-vs-jmeter-comparison&plcmt=in-text)（Java、NodeJS、PHP、[ASP.NET](http://ASP.NET)，……）
- [WebSockets](https://grafana.com/docs/k6/latest/using-k6/protocols/websockets/?pg=k6-vs-jmeter-comparison&plcmt=in-text)
- [gRPC](https://grafana.com/docs/k6/latest/using-k6/protocols/grpc/?pg=k6-vs-jmeter-comparison&plcmt=in-text)
- SOAP / REST web services

以上是原生支持的协议。不过两个工具都允许开发第三方插件来扩展协议支持。通过 xk6 构建的 [k6 社区扩展](https://github.com/topics/xk6)数量在增长，但 [JMeter 插件](https://jmeter-plugins.org/)的数量仍然更多。很多情况下，你的应用所使用的协议会直接替你把工具选掉。

JMeter 还具备一次基础负载测试所需的绝大部分功能，而且这些都不需要你自己写代码。它的父子元素结构意味着，你可以用同样的轻松程度去修改某一个元素（比如某个 HTTP 请求），或者修改所有 HTTP 请求。给所有请求加思考时间，只需要往线程组里加一个 Uniform Random Timer，组内所有请求都会继承它。而用基于代码的负载测试工具，在没有 UI 的情况下要弄清「能做什么」会稍微困难一些；不过一个有良好自动补全的 IDE 能弥补其中一部分差距。

### 当你想要一个成熟社区和海量文档时

JMeter 很老，而有时候老是一件好事。它从 1998 年活到现在，意味着它有 22 年时间去改进并积累追随者。几乎所有社区网站上都有 JMeter 的身影，无论你的使用场景多冷门，大概率都已经有人做过了。搜索「How to load test X with JMeter」，必然能翻出成千上万条结果，还有一些视频手把手教你怎么做。

JMeter 的 [Component Reference](https://jmeter.apache.org/usermanual/component_reference.html) 就是它文档完备程度的最好证明。每一个元素、函数和属性都被讨论得比大多数人想知道的还详细，而这还只是 Apache 站点上的「官方」文档。此外还有成千上万本 JMeter 书籍、教程和课程，出自它热情的用户之手。

截至 2020 年 12 月，[JMeter 的 GitHub 仓库](https://github.com/apache/jmeter)已有 17,290 次提交——这证明了过去二十年里有一群开发者往 JMeter 里投入了时间和经验。

相比之下，k6 的社区在成长，但仍然很小。它有一个官方且[集中的社区论坛](https://community.grafana.com/?pg=k6-vs-jmeter-comparison&plcmt=in-text)，让用户分享使用 k6 的经验，这一点是 JMeter 社区所没有的。[k6 仓库](https://github.com/grafana/k6)的 star 数确实更多，但提交数少得多，只有 3,795 次。当然，这种差距很大程度上是因为 k6 太年轻——这个开源工具 2017 年才发布。

### 当你需要一种高性价比的分布式压测方式时

JMeter 绝对最好的特性之一，是它给你提供了一套运行分布式负载测试的框架。对一个免费开源工具来说，这相当特别。

分布式测试指的是把压测产生的负载量级拉上去，通常做法是增加虚拟用户数，并在其他压测机上同时运行多份脚本。JMeter 的实现方式是：指定一个 controller 节点，然后让你配置若干 worker 节点。每个 worker 节点上都需要有一份 `jmeter-server`，这是随每次 JMeter 安装一起提供的工具（位于 `jmeter/bin` 下）。

这些 worker 节点随后会运行你的 test plan 副本，向你的应用服务器施压。worker 节点既可以用本地机器，也可以用云主机。这样一次分布式执行需要一点配置功夫，但效果出奇地好。

k6 通过一个 Kubernetes operator 支持分布式压测模式：[k6 Operator](https://github.com/grafana/k6-operator) 允许你在 Kubernetes 集群内创建一个 k6 自定义资源对象。除了对已经跑在 Kubernetes 上的应用有用之外，这个 operator 也让分布式测试变得很简单。

值得注意的是，JMeter 相当吃资源，因此它比 k6 更可能需要多台压测机来产生同样的负载。取决于压测机的资源，JMeter 平均能跑大约一千个虚拟用户，再往上扩就得搭分布式执行环境。而在相同资源下，单个 k6 实例就能跑几万个虚拟用户。后面会细说。

### 当你想要压测工具自带现成报告时

JMeter 的众多 listener 让你可以精确决定用哪种格式查看结果。要调试？用 View Results Tree。想要这次压测的指标？用 Summary 或 Aggregate Report。

此外，JMeter 还能基于压测结果生成 HTML 报告。这些报告目前还比较有限，但可用，而且自带若干默认图表帮你分析压测结果。它们不是交互式的，但很容易生成，是搭建自己测试报告模板的好起点。

k6 没有内置报告。它的模块化天性更适合与众多数据分析工具集成，包括 Grafana、Datadog、New Relic、Amazon CloudWatch 和 k6 Cloud——这些都是更好的分析工具，能提供比 JMeter 报告更多的洞察，但代价是你得再搭一套工具来分析测试结果。如果你时间紧张、又能凑合用它的报告，那么 JMeter 在「开箱即用地提供额外价值」这件事上做得确实不错。

## k6 在哪些场景下更出色？

### 当你想快速上手时

没错，这一条我同时写进了 JMeter 和 k6 两节。JMeter 和 k6 都可以很容易上手，但原因完全不同。

**安装**

k6 装起来极快；我第一次在 macOS 上安装它，用 `brew install k6` 花了[七秒钟](https://www.youtube.com/watch?v=y5tteMKZUqk&t=99)。它也不需要 nodeJS 或任何其他依赖。

JMeter 本身安装起来也相当容易，但在装 JMeter 之前，你得先装 Java。尤其如果你用 Windows，那么一个新 JMeter 用户被 Java 所需的环境变量卡住，几乎算一种成人礼。

要判断哪个 Java 版本才是对的，也容易让人困惑。有 JDK、有 JRE，最近 Oracle 又添了一把乱：它宣布某些版本的 Java（不是全部）将需要许可证。

> 注意：Oracle Java SE 的 Oracle Technology Network License Agreement 与之前 Oracle Java 的许可证[有实质性区别](https://www.java.com/en/download/)。Oracle 建议你在下载和使用之前先阅读条款。

虽然通过 OpenJDK 使用 JMeter 仍然免费，但我跟几位测试人员聊过，他们误以为自己得为 JMeter 付钱。看到 Oracle 在这里亮肌肉，还是有点让人不安，尤其是当你已经围绕 JMeter 在 Java 上搭好了整套性能测试体系。

**插件**

k6 [支持插件](https://grafana.com/docs/k6/latest/extensions/?pg=k6-vs-jmeter-comparison&plcmt=in-text)，但插件不是必需的。大多数场景下，k6 的内置功能就绰绰有余。这与 JMeter 形成鲜明对比：在 JMeter 里一切都是插件……连 [Plugin Manager](https://jmeter-plugins.org/wiki/PluginsManager/) 自己都是插件！

大多数 JMeter 用户会认为，在开始使用之前，有一组标准插件是你应该先下载的。而一个新 JMeter 用户未必知道去哪儿找这些插件，于是开箱体验可能就没那么令人满意。

如果你坚持用一个原版、不装任何插件的 JMeter，下面这些是*不会*有的：

- **Thread groups**：没有自定义负载曲线、没有 stages、没有 rendezvous
- **Controllers**：没有并行控制器，无法并发执行请求
- **Samplers**：不支持 HTTP/2
- **Test Data**：无法对 CSV 文件中的行做随机化（只能顺序取）
- **Timers**：没有 throughput shaping timer，无法分阶段设定吞吐

而这些功能在 k6 里开箱即用。

**脚本编写**

k6 脚本用 JavaScript 编写，写起来、跑起来都很简单。你只需要一个安装包（在 Microsoft Windows 上）或终端里的单条命令，再加任意一个文本编辑器。用 JMeter 的话，你得先在本地装好几样东西才能开始：Java、JMeter 本身，以及你需要的那套标准插件。这对新用户来说容易混乱。谁在学 JMeter 的时候没被环境变量折磨过呢，尤其是在 Windows 上？

而且学习任何新 UI 都要花时间，而 JavaScript 几乎无处不在，何况做 Web 站点压测时，它本来就是一个值得学的语言。

### 当你想最大化性能与效率时

**先测你的测试工具！**

为什么这件事重要？

当我们谈模拟大量虚拟用户时，性能差 = 成本高。你用的压测机数量是有代价的，不管这代价是购买和维护机器（本地部署），还是云服务的账单。

所以在用某个负载测试工具去优化你自己应用的性能之前，先考虑这个工具本身的性能上限，是合理的。

**k6 建立在 Go 出色的性能之上**

k6 用 Go 编写，而 Go 在设计上就把性能放在心上。Go 是编译型语言，不像 Java 或 Python 那样需要解释执行，没有额外的复杂层。它也没有外部依赖，这是件好事——对性能测试人员来说，活动部件越少，可能的瓶颈来源就越少。

负载测试工具运行虚拟用户最简单、最常见的方式，是把一个虚拟用户分配到一个内核线程或操作系统线程上。但「1 线程 : 1 虚拟用户」这个范式有个严重缺陷：当虚拟用户等待响应、或者执行脚本里的 `sleep()` 时，线程也被一起阻塞了，无法处理其他工作。

在 k6 里，每个虚拟用户跑在一个 goroutine 上，而不是线程上。这有什么区别？goroutine 可以由一个叫 Go Scheduler 的东西调度，它就像一个交通警察：复用空闲线程、智能地分配工作，允许线程之间「偷工作」（work stealing）和交接工作。听起来耳熟吗？这正是负载均衡器的基本原理：由一个外部监控者统筹工作的流动，从而提升整体性能。Go 本身就以许多编程语言不具备的方式内建了负载均衡，这使它成为负载测试工具的完美地基。

能够利用 Go 内在的性能优化，也直接转化为显著更低的内存占用。一个跑 k6 的线程不会超过 100 KB，而 JMeter 使用的 JVM 线程，[默认是 1 MB](https://www.baeldung.com/jvm-configure-stack-sizes)。这比 k6 多了 1000%！当然，Java 允许用户调整应用的内存占用，所以实际差距通常没有这么夸张，但 Go 的起点低得多，这一点仍然值得注意。

> 「在 Java 里创建新线程并不是内存高效的做法。每个线程大约消耗 1 MB 的堆内存，如果你最终开起成千上万个线程，它们会给堆带来巨大压力，并因 out of memory 导致进程退出。另外，如果你想在两个或更多线程之间通信，那是非常困难的。」—— [Keval Patel](https://medium.com/@kevalpatel2106/why-should-you-learn-go-f607681fad65)

![JMeter 与 k6 的执行模型对比：前者的虚拟用户绑定在 JVM 线程上，等待即阻塞；后者跑在 goroutine 上，由 Go Scheduler 在少量线程上复用调度，因此同样的机器能撑起数量级更多的 VU。](/images/posts/grafana/584-k6-vs-jmeter-comparison/01-threading-model.svg)

### 实践中的性能收益

**需要更少的压测机**

k6 相对更好的性能，意味着产生既定负载量所需的压测机更少。Rafaela Azevedo 做过一次 k6 与 JMeter 的内存对比，[结果如下](https://azevedorafaela.com/2020/07/06/load-tests-jmeter-vs-k6/)：

JMeter 占用了 760 MB 内存。

而 k6 占用了 256 MB 内存。

Rafaela 的发现也被我们自己的 benchmark 进一步印证。

k6 更低的内存占用，正是它能跑更多虚拟用户、产生更多负载的原因。不管你用的是本地压测机还是云上压测机，用 k6 的采购成本都更低。这份成本节省让 k6 成为预算敏感团队的好工具。

> 「许多压测人员的常见误解是：要想产生大负载，就必须用分布式执行（把压测分发到多台机器上）。在 k6 里并非如此。」—— [Rafaela Azevedo](https://azevedorafaela.com/2020/07/06/load-tests-jmeter-vs-k6/)

负载测试工具[有很多不同类型](https://grafana.com/load-testing/types-of-load-testing/?pg=k6-vs-jmeter-comparison&plcmt=in-text)，但 k6 的不同之处在于它处理硬件资源的方式。单个 k6 进程会高效地用满压测机的所有 CPU 核心。一个 k6 实例通常就足够产生 30,000–40,000 个并发用户（VU）的负载。这个量级的 VU 可以打出每秒 30 万次以上的请求（RPS）。

**不会遇到内存溢出错误**

k6 也适合你时间紧张的时候。用 JMeter 意味着你得熟悉如何给 Java 做性能调优、如何解决[最常见的 Java 性能问题](https://www.eginnovations.com/blog/top-10-java-performance-problems/)，因为这类问题不止一个。我自己用 JMeter 时最常撞见的是这个：

```
ERROR - jmeter.threads.JMeterThread: Test failed! java.lang.OutOfMemoryError:
Java heap space.
```

没见过这个报错，你都不算真正做过 JMeter 压测。:)

这个错误的起因通常是分配给 JMeter 的堆内存不足。没错，除了监控压测机的内存使用，你还得监控 JVM 的内存使用。你可以通过修改 JMeter 的可执行脚本本身、改动下面这一行，来设定分配给 JMeter 的堆内存大小：

```
# This is the base heap size -- you may increase or decrease it to fit your
# system's memory availability:
: "${HEAP:="-Xms1g -Xmx1g -XX:MaxMetaspaceSize=256m"}"
```

连 JMeter 官方文档都建议你在跑第一次压测之前，就把 Java 堆大小调到 1 GB 以上。

> 「增大 Java 堆大小。JMeter 默认以 1 GB 堆运行，这对你的测试来说可能不够，具体取决于 test plan 和你打算运行的线程数。」—— [Apache JMeter](https://jmeter.apache.org/usermanual/get-started.html)

**没有 GUI，意味着压测期间没有资源开销**

GUI 通常会给应用带来显著的额外开销，这也是 k6 不做 GUI 的原因之一。

跑负载测试时，最佳实践本来就是从命令行运行——否则它会干扰你的结果。基于代码的负载测试工具从一开始就是高效的。

JMeter 里到处是关于 GUI 影响性能的警告。[JMeter 文档](https://jmeter.apache.org/usermanual/get-started.html)里就有一句：「不要用 GUI 模式跑负载测试！」

JMeter 启动时也会弹出这样一条提示。

没有 GUI，就少了一个坑。你在 k6 里写的任何压测脚本，随时都可以直接拿去正式执行。

### 当你想做目标导向的测试时

一个压测人员在新项目开始时能问的最重要的问题是「为什么」。Test plan 应当直接针对团队做负载测试的理由来制定，而这应当体现在非功能需求里。非功能需求又应当给出可接受性能的边界。这类边界（也就是阈值）的一个常见例子是：测试期间所有事务的平均响应时间低于 3 秒。k6 通过[全局阈值](https://grafana.com/docs/k6/latest/using-k6/thresholds/?pg=k6-vs-jmeter-comparison&plcmt=in-text)把这件事做成了脚本里的原生能力，你还可以自定义指标并在阈值里使用：

```js
import http from 'k6/http';
import { Rate } from 'k6/metrics';

const myFailRate = new Rate('failed requests');

export const options = {
  thresholds: {
    'failed requests': ['rate<0.1'], // 自定义指标上的阈值
    'http_req_duration': ['p(95)<500'], // 标准指标上的阈值
  },
};

export default function () {
  const res = http.get('https://test-api.k6.io/public/crocodiles/1/');
  myFailRate.add(res.status !== 200);
}
```

JMeter 并不原生支持测试级阈值。我试过的绕法有这几种：

- **Duration Assertion**：你可以给 JMeter 里任意一个 sampler 加 Duration Assertion，为那个请求设定可接受的响应时间（毫秒），超过就把该请求（以及包含它的事务）标记为失败。但这仍然只作用在单个请求层面，即使把 duration assertion 元素放在 Test Plan 层级，也只是把同一个阈值套用到每个子请求上，它并不构成整场测试的通过/失败判据。
- **Timers**：对于吞吐相关的判据，你可以用 Constant Throughput Timer 或 Throughput Shaping Timer（插件）。这类做法控制的是每秒发出多少请求。以我的经验，在使用嵌套事务控制器时值得测一下这些定时器的行为——可能需要重新调整结构才能对。
- **Performance Plugin**：把 JMeter 集成到 Jenkins 时，可以用 Performance Plugin 设置错误阈值，并在 Jenkins 里把测试运行（build）标记为不稳定或失败。
- **Custom Code**：你可以用 JSR223 Sampler 写一点 Groovy 或 BeanShell 代码，收集并解析响应指标。

问题在于：即便这些选项让 JMeter 里设置阈值成为可能，它们仍然是绕路方案——要么不随 JMeter 开箱提供，要么无法充分覆盖不同类型阈值（错误、响应时间、吞吐、CPU、内存）的建立。我最终更常做的，是把原始数据从 JMeter 导出，再用另一个工具自己分析。

> 💡 **译注**：阈值之所以值得较真，是因为「压测跑完看几张图」和「压测能进 CI 当门禁」是两种完全不同的用法。前者靠人看图下判断，后者需要一条机器可判定的通过/失败结论——k6 的 `thresholds` 在进程退出码上直接体现（不达标则非零退出），所以能卡住流水线。JMeter 的 Duration Assertion 只能标记单个 sampler，整场测试的结论仍然要靠人汇总，这就是「有指标」和「有判据」的差别。

### 当你是「一群人写脚本」的团队时

在不止一个人写脚本的场景里，k6 会发光。

**它是开发者与测试人员都能接受的中间地带**

软件质量不该只是测试人员的责任；质量应当被烘焙进构建软件的每一项活动中。然而落实这个理念的挑战之一是：不同职能的团队成员传统上使用不同的工具和语言。开发者用一套工具，测试人员用另一套。在这种环境里，很难鼓励开发者去测试、也很难鼓励测试人员去写代码，而很多测试工具还在进一步强化这种割裂。开发者没法拿 JMeter 去做测试之外的任何事，所以他们投入精力去学它的动机就更低。

k6 通过把测试概念和特性带进开发者本来就在花时间的语言与环境，弥合了这道裂缝。JavaScript 不只能用来写负载测试脚本，而 k6 能和任何 IDE 或文本编辑器配合。无摩擦的开发者体验是 k6 哲学的核心。

**脚本协作更容易**

一旦你说服开发者和测试人员都来贡献压测脚本，接下来怎么跟踪改动？多人同时改的脚本怎么管？既然测试即代码，最简单的办法就是用 Git 这类版本控制工具——你大概已经在用它管应用代码了。同样，不需要学新框架或新流程。k6 的简洁和可移植性在协作场景里确实是优势。为了说明这一点，我们来看一个包含几样东西的简单测试脚本：

- 对测试站点 <https://test.k6.io> 发一个 GET 请求
- 一个事务，调用该请求，名为 `01_Home`
- 一个检查（check），用于在响应不是 HTTP 200、或响应体不含「Collection of simple web-pages suitable for load testing」时失败
- 可变的思考时间
- 我们只以单个用户、单次迭代来跑它

这个脚本在 k6 里长这样：

```js
import http from 'k6/http';
import { sleep, check } from 'k6';

export default function () {
  const res = http.get('https://test.k6.io', { tags: { name: '01_Home' } });
  check(res, {
    'is status 200': (r) => r.status === 200,
    'text verification': (r) =>
      r.body.includes('Collection of simple web-pages suitable for load testing'),
  });
  sleep(Math.random() * 5);
}
```

JMeter 脚本也可以放上 Git。同一个脚本在 JMeter 里是这样的：

> 💡 **译注**：原文这里贴了等价测试的完整 `.jmx` 文件——一个发往 `test.k6.io` 的 GET、一个校验响应体包含「Collection of simple web-pages suitable for load testing」的响应断言，再加上一个 Uniform Random Timer，全部由层层嵌套的 `<hashTree>` 与 `<…Prop>` 节点描述。该 XML 在抓取时已丢失标签、只剩文本节点，无法忠实还原，故此处以文字概括；这也恰好说明了文章要表达的对比：同样的逻辑，JavaScript 是十几行可读代码，XML 是一棵需要 GUI 才能编辑的树。

哪一个更容易看懂？如果让你改这个脚本、加一个请求，你会选哪种格式？

用 XML 写脚本更容易产生合并冲突，自动化流水线里的破坏性变更也更难定位。

我过去和别人协作过 JMeter 脚本，我们总是用 GUI 打开脚本——在那里更容易看出改动。但这同时也带来了新的问题。

### 当你想让维护成本更低时

**负载测试的版本管理**

当压测扩展到多台压测机时，跟踪各个必要组件的版本，才能保证一台压测机发出的流量和另一台一致。科学实验里「减少变量」的价值，在负载测试里同样成立。

用 k6，你只需要关心 k6 的版本和脚本，没有其他依赖。如果你用了插件，也需要跟踪插件版本，但如前所述，k6 里插件并不像某些其他工具那样必不可少——而且 k6 提供 Docker 镜像，能进一步减少这类麻烦。

换成 JMeter 这类工具，要考虑的层级就更多了：JMeter 本身的版本、Java 的版本、插件的版本，最后才是脚本。每多一层，就多一份不兼容的可能。在我之前做过的项目里，总有人试了个新插件却忘了跟团队说，于是任何用自己那份 JMeter 打开该脚本的人都会看到这个错误。

这个错误的意思是：脚本用到了一个 JMeter 不认识的插件。但取决于具体插件，定位是哪一个并不总是这么容易（这次是 Ultimate Thread Group）。你绝不希望这种事发生在压测进行到一半的时候，仅仅因为你忘了往某几台压测机上装插件！

**测试代码更容易与应用代码关联**

如果你的应用代码是 JavaScript，k6 就是天造地设的压测工具。你可以构建与应用代码紧密集成的测试：导入对象，让测试直接与它们交互。当对象发生变化时，这种做法能省下大量重构测试脚本的时间。

如果你本来就用 VS Code，k6 甚至有 [VS Code 插件](https://marketplace.visualstudio.com/items?itemName=k6.k6)。

**测试即代码给你控制权**

把脚本写成纯代码，能减少歧义：你不会被糟糕的 UI 设计或第三方插件的 bug 限制住。k6 脚本是 TypeScript 类型的，所以大多数 IDE 在你写脚本时都支持自动补全——相当于代码版的提示气泡，只不过通用得多。k6 脚本还让你可以自由导入并使用 JS 库，从而在别人已经写好的代码上构建。虽然 k6 不是 NodeJS，但甚至有[一些 NodeJS 包](https://grafana.com/docs/k6/latest/using-k6/modules/?pg=k6-vs-jmeter-comparison&plcmt=in-text)可以打包给你的脚本用。

**没有外部依赖**

k6 运行不需要 NodeJS 或任何其他东西，这也降低了出现影响脚本的 bug 的可能性。举例来说，因为 JMeter 跑在 Java 上，它就依赖 Java。当 Java 发布新版本时，往往也需要跟着更新 JMeter。JMeter 的版本落后 Java 版本是可以理解的——开发者要重构代码——但这段时间差可能让旧版 Java 里潜在的安全问题迟迟得不到修补。

用 k6，开发可以独立于任何第三方组件推进，因此重大问题也更容易解决。

## 对比表：JMeter vs k6

| **项目** | **JMeter** | **k6** |
| --- | --- | --- |
| **编写语言** | Java | Go |
| **脚本语言** | 有限：少量 Java（Groovy、BeanShell 等） | JavaScript |
| **协议** | 通过插件支持大多数协议（原生支持 HTTP/1.1、SOAP、FTP、JDBC、LDAP、经 JMS 的 MOM、SMTP、POP3、IMAP、shell 脚本、TCP、Java Objects） | 原生支持的现代协议较少（HTTP/1.1、HTTP/2、WebSockets、gRPC） |
| **浏览器自动化** | 有，通过 [Selenium/WebDriver](https://github.com/undera/jmeter-plugins-webdriver) | 有，通过 [xk6-browser](https://github.com/grafana/xk6-browser) |
| **外部依赖** | Java | 无 |
| **资源利用率** | 差；一台压测机只能模拟几千个虚拟用户 | 很好；一台压测机能模拟几万个虚拟用户 |
| **内存管理** | 必须设定 JVM 堆内存 | 直接使用压测机的内存 |
| **线程模型** | 1 线程 : 1 虚拟用户；性能更差、资源成本更高 | 1 goroutine : 1 虚拟用户；性能更好、资源成本更低 |
| **脚本易用性** | GUI 驱动，可插入代码块 | 代码驱动；有 VS Code 插件 |
| **测试级阈值** | 不支持，只能到单个请求 | 支持 |
| **脚本格式** | XML | JavaScript |
| **协作** | 难以同时编辑；对测试人员友好；改脚本必须开 GUI 应用 | 对开发者友好，易于版本化；JavaScript 格式便于协作 |
| **可维护性** | 脚本冗长；XML 格式难读 | 脚本更简洁；JavaScript 易读 |
| **社区** | 始于 1998 年；第三方教程多；文档详尽；没有集中的社区 | 始于 2017 年；文档详尽；第三方教程较少；有[官方社区](https://community.grafana.com/?pg=k6-vs-jmeter-comparison&plcmt=in-text) |
| **插件支持** | 很多功能都依赖插件，但可用插件非常多 | 大多数功能原生支持，但插件机制较新、可用插件稀少 |
| **分布式压测** | 支持 | 支持（通过 [k6 Operator](https://github.com/grafana/k6-operator)） |
| **预生成报告** | 默认与自定义 HTML 报告；通过 listener 记录日志 | 无内置预生成报告；通过第三方 dashboard 与分析工具集成 |
| **网站** | [jmeter.apache.org](https://jmeter.apache.org/) | [k6.io](https://k6.io/) |
| **源码** | [链接](https://github.com/apache/jmeter) | [链接](https://github.com/grafana/k6) |

## 结论

选负载测试工具时最好的建议是：对最有希望的几个候选做一个概念验证。某些特性或 bug 在实际的测试周期里可能比想象中更重要。不过，不要过度看重两个不同工具压测*结果*之间的对比——每个工具记录指标的方式不同，拿同一个工具的历次运行结果做比较才更有意义。换工具时，每换一次都要在新工具里重新建立基线。

下面这份总结或许能帮你在 JMeter 和 k6 之间做决定。

### **两个工具都擅长：**

- 通过脚本化复杂用户流程，向应用服务器施加协议级负载
- 借助可变思考时间、测试数据的生成与复用、可定制的工作负载模型，写出贴近真实的脚本
- 功能文档完善，发布节奏稳定

### **两个工具都不支持：**

- 细致的结果分析（JMeter 有预生成的 HTML 报告和 listener，但远不理想）。用户应当预期把结果接到数据库和数据可视化软件上。

### **JMeter 最适合：**

- 传统测试团队
- 想要一个 GUI 驱动、第三方教程海量、协议支持广泛的测试工具的人
- 以前用过 LoadRunner、NeoLoad 这类商业工具的用户

### **k6 最适合：**

- 协作型、跨职能的工程团队，测试工作横跨多个角色
- 想要一个简单轻量、但功能完整的负载测试工具的人
- 想把测试集成进现有开发流程和 CI/CD 流水线的团队

对负载测试的成功而言，脚本工具绝对不是最重要的因素。知道*为什么*要测、需求是什么、能理解并沟通结果，这些可以说都更重要。选对工具能让你在处理这些问题的同时，把摩擦降到最低。不存在绝对「最好」的工具，只有最适合*你的*项目和情境的工具。

### 另见

- 本文的视频版总结：[JMeter vs k6: Comparing two popular open source load testing tool](https://youtu.be/noZppBruOSY)
- [Load tests: Jmeter vs K6](https://azevedorafaela.com/2020/07/06/load-tests-jmeter-vs-k6/)，Rafaela Azevedo。
- [K6 vs. JMeter - Head2Head](https://www.linkedin.com/pulse/k6-vs-jmeter-head2head-twan-koot/)，Twan Koot。
- [Olo delivers faster testing and improved collaboration](https://grafana.com/success/k6-olo/?pg=k6-vs-jmeter-comparison&plcmt=in-text)
- [k6 testimonials](https://grafana.com/success/?technology=k6&pg=k6-vs-jmeter-comparison&plcmt=in-text)

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 Grafana k6 与性能测试最省事的方式。我们提供慷慨的永久免费额度，以及面向各种场景的付费方案。[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

- **先问场景，再问工具**：JMeter 赢在生态与协议广度，k6 赢在性能密度与协作体验。选错通常不是因为工具差，而是因为团队拿「别人说好用」代替了「我们要测什么」。
- **资源效率是可以折成钱的**：760 MB 对 256 MB、1 MB 栈对 100 KB，差距在单机几十个 VU 时无所谓，在上万 VU 时就是压测机数量、也就是账单上的数字。
- **JMeter 的坑集中在依赖链上**：Java 版本、插件版本、JVM 堆、GUI 开销，任何一环没对齐都会在压测中途炸掉；反过来这些也正是它「开箱即用」的代价。
- **阈值决定压测能不能当门禁**：只有把通过/失败写成脚本里的判据并在退出码上体现，压测才能真正进 CI；JMeter 的四种绕法都停在「有数据、无结论」。
- **不要比较两个工具的结果绝对值**：两者采集指标的语义不同，换工具时必须重新建立基线，只能拿同一工具的历次运行做纵向对比。
