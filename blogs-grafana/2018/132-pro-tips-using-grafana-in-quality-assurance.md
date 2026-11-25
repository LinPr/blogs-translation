# 专业技巧：在质量保证工作中使用 Grafana

> 原文标题：Pro Tips: Using Grafana in Quality Assurance
> 原文链接：https://grafana.com/blog/pro-tips-using-grafana-in-quality-assurance/
> 发布日期：2018-11-30

---

## 核心要点

- Evolution Gaming 的测试负责人 Andrejs Kalnacs 把压测结果从「一堆数字」变成 Grafana 图表后，产品负责人能直接看出新功能对性能的影响，Grafana 因此变成讨论游戏性能的公共平台。
- JMeter 原生支持按 InfluxDB 协议导出数据，从 grafana.com/dashboards 拿一个现成 dashboard 接进已有测试，几分钟就能在测试还在跑的时候看到实时结果。
- 长压测（30 分钟、1 小时、4 小时甚至一天）的关键是「边跑边看」：不必等结束才下结论，提前终止明显跑偏的测试。
- 在 CI 侧可以用 Jenkins 的 InfluxDB 插件导数据，但更通用的做法是用多语言测试报告工具 Allure，把各语言、各框架的测试结果统一收集，不依赖具体 CI 系统。
- 把不同产品、不同测试的执行时长画在一起，能量化判断「某个跑 20 分钟的测试里只有 3 分钟的单测，说明这 20 分钟太长」。

## 导读

这篇是 GrafanaCon EU 2018 一场演讲的精编版，讲的是 Grafana 在一个不那么典型的场景——软件质量保证（QA）——里怎么用。它回答的问题很具体：压测跑出来的那些数字，怎么才能变成团队能一起讨论的依据？演化路径是三步：先把测试结果放进 InfluxDB 再用 Grafana 加上下文，然后在压测**运行过程中**实时观察，最后把测试执行数据（耗时、失败率、覆盖率）也纳入进来。读完这篇，你能拿到一条从 JMeter / Gatling 到 InfluxDB 再到 Grafana 的可落地链路，也能理解为什么作者最后强调「Grafana 不只用于生产环境监控」。

---

Andrejs Kalnacs - Evolution Gaming

在 [Evolution Gaming](https://www.evolutiongaming.com/)——真人荷官博彩游戏领域的全球领导者——质量保证是一项优先事项。正如测试开发负责人 Andrejs Kalnacs 在 3 月的 GrafanaCon EU 演讲中所说，Grafana 是一个改变游戏规则的工具。

Kalnacs 和团队在很多领域都觉得 Grafana 价值巨大，下面是他们在这段旅程中学到的三条最佳实践。

下图是从压测工具到决策的完整链路，三条实践分别落在这条链路的不同环节：

{{< figure src="/images/posts/grafana/132-pro-tips-using-grafana-in-quality-assurance/01-flow.svg" caption="压测工具把结果按 InfluxDB 协议写入，Grafana 负责叠加其他指标并让团队对着同一张图讨论。" >}}

#### 1. 给测试结果补上上下文

Kalnacs 的 Grafana 之旅始于一件很简单的事：Evolution 想知道游戏加载有多快。「我拿了几个工具，做了个方案，然后得到了一些数字，」他说。「但数字就只是数字。没有上下文，它们意义不大。」他咨询了几位大数据专家，对方建议他把信息放进 InfluxDB，再用 Grafana 可视化。于是就成了！「我们得到了一些图表，可以对比不同产品，这样产品负责人就能看到新功能对性能的影响，」Kalnacs 说。「Grafana 成了讨论我们游戏性能的平台。」

> 💡 **译注**：这里说的「上下文」不是指给数字配一段文字说明，而是指**参照系**：同一个加载耗时，单独看只能说「是 800ms」，和上一版本的同指标画在同一张图上才能说「变快了还是变慢了」。这也是为什么必须先落到时序数据库——只有带时间戳、可对齐、可对比的数据，才能构成参照系。直接看 JMeter 输出的聚合报告做不到这一点，因为报告里只有一个横截面。

#### 2. 实时监控性能测试

「有时性能测试可能很长：30 分钟、1 小时、也许 4 小时，甚至可能是一天，」Kalnacs 说。「在这些测试运行过程中拿到反馈相当重要。」Evolution 的团队大量依赖开源压测工具 Apache JMeter，因为它易用：借助它的 GUI，点几下就能创建测试。而且对 Kalnacs 的用途而言，它还原生支持按 InfluxDB 协议导出数据。「我从 [grafana.com/dashboards](/dashboards?pg=pro-tips-using-grafana-in-quality-assurance&plcmt=in-text) 拿了一个 dashboard，加进一个已有测试，几分钟内我就已经拿到了测试的实时结果，」他说。「在 JMeter 里，我们可以在测试运行时观察被测系统的表现，这是个相当好的特性。如果你有长时间的性能测试，就可以边跑边监控，甚至在测试结束前就下一些结论。」

为了提供更多上下文，Kalnacs 补充说，在 dashboard 上叠加更多信息很容易。「比如你可以把被测系统的 CPU 负载这类关键性能指标加到这张图上，它会给你多得多的信息。」

Evolution 使用的另一个流行的性能工具是 [Gatling](https://gatling.io/)，它的 Frontline 企业版原生支持导出到 InfluxDB 这类时序数据库。

#### 3. 测试执行数据的可视化

「在走向持续集成的过程中，我们想弄明白我们的测试彼此相比跑得有多快，」Kalnacs 说。

他指出，如果你用 Jenkins，有一个 InfluxDB 的 Jenkins 插件，支持导出多种数据，比如测试时长或失败率，或者关于 [JUnit](https://junit.org/junit5/) 或 [Robot framework](http://robotframework.org/) 测试的信息，或者 [Cobertura](http://cobertura.github.io/cobertura/)、[SonarQube](https://www.sonarqube.org/) 这类静态分析工具，或者 Java 代码覆盖率库 [JaCoCo](https://www.eclemma.org/jacoco/) 的数据。

现实中，测试执行框架数量极多、语言各异，所以他建议使用一个开源、多语言的测试报告工具 [Allure](https://github.com/allure-framework/)。「基本上你可以用同一种方式从所有不同的测试里收集信息，不必依赖 Jenkins 这类持续集成系统，」他说。「在任何 CI 服务器上、对所有这些测试执行框架，它都以同样的方式工作。」

使用 Allure 让他「在 Grafana 里展示数据有了无数可能性」，他说。一个例子：他可以对比不同产品、不同测试的执行时长，「进而得出结论，如果测试跑 20 分钟、而其中有单个测试跑了 3 分钟，那也许这些 20 分钟的测试太长了。」

最后，Kalnacs 呼吁大家「把关于 Grafana 的知识分享给公司里的每个人，因为它可以有非常不同的用法，不只是生产环境监控。」

##### 下面可以看 Andrejs 演讲的完整视频，并[下载他的演讲幻灯片](https://www.grafanacon.org/2018/presentations/Andrejs_Kalnacs_GrafanaCon_EU_2018.pdf)。

#### 视频：在质量保证中使用 Grafana

## 总结

- 这套用法的价值不在「可视化」本身，而在建立参照系：版本之间、产品之间、测试之间能横着比，数字才有意义。设计 QA dashboard 时先想清楚「跟谁比」，比先想图表类型更重要。
- 实时监控是长压测场景的核心收益，但要成立有两个前提：压测工具能流式导出（JMeter 原生支持 InfluxDB 协议，Gatling 需要 Frontline 企业版），以及 dashboard 上叠了系统侧指标（CPU 等）作为对照，否则只能看到压测端的吞吐，看不到瓶颈在哪。
- 用 Jenkins 的 InfluxDB 插件是一条捷径，代价是把数据采集绑在了具体 CI 上；Allure 这类「先统一报告格式、再由采集端读取」的方案更耐久，换 CI 不用重做采集。
- 测试执行时长本身就是一个可优化的指标：把不同测试的耗时画在一起，才看得出哪个 20 分钟的测试被少数 3 分钟的单测拖长——不看图的话，这类结构性浪费很难被发现。
- 容易踩的坑是把 QA 数据和生产监控数据混在同一套 dashboard 里、用同一批 label：两者的保留期、采样粒度、告警语义都不同，混在一起既污染生产图，也让 QA 图难以回溯历史版本。
