# 如何用 k6、GitHub Actions 和 Grafana 把性能测试塞进 CI 流水线

> 原文标题：How to build performance tests into your CI pipeline with k6, GitHub Actions, and Grafana
> 原文链接：https://grafana.com/blog/how-to-build-performance-tests-into-your-ci-pipeline-with-k6-github-actions-and-grafana/
> 发布日期：2021-11-30

---

## 核心要点

- Vonage 的 QA 架构师 Matthew Churcher 把性能测试直接做进 CI/CD：k6 负责压测、GitHub Actions 负责编排、Grafana 负责可视化，每次提交都能跑一遍。
- 选 k6 的理由是可量化对比的吞吐：与 Locust、hey 等工具相比，k6 给出的 requests per second（rps）显著更高；它同时适合容器化，Docker 仓库里有官方镜像。
- 阈值不要设成「目标延迟」本身，而要留出余量；他建议用生产环境的验收标准来定阈值，而不是「期望值」，否则会在还来得及修的时候就把构建判死。
- 判断「该不该失败构建」的标准是别因为零星几个请求就挂掉整次构建，例如可以要求 95% 的请求落在某个耗时以内。
- 他的做法是在流水线里构建样例应用并部署到 Kubernetes，再把 k6 也部署到 Kubernetes 上跑，最后用 Grafana Cloud 看板看结果；看板里除了 active VU、rps、每秒错误数，还有按 build number 而非时间聚合的趋势图。

## 导读

性能测试长期被放在研发流程的后段，由一个独立团队甚至第三方来做，原因通常是「跑一次太贵、太慢」。这篇文章记录了 Vonage 把这个动作左移的具体做法：不是买一套压测平台，而是把 k6 当成 CI 里一个普通步骤，和构建、部署共用同一条流水线。文中既有「为什么选 k6」的横评结论，也有「阈值怎么设才不至于天天误报」的经验——后者往往是这类改造真正卡住的地方。读完你能拿走一条可复制的流水线骨架，以及一套不会把团队逼疯的阈值设定原则。

---

性能测试是构建快速、可靠 Web 服务的必备环节。直到不久之前，这类测试通常发生在研发流程的后段，并且常常由一个独立团队、甚至第三方来执行。但速度才是公司的竞争优势，而在研发过程中优先安排测试，可以缩短新应用上市的时间。现在，很多公司都在「左移」：把性能测试大幅提前到研发流程中，而且往往就放在研发团队内部。

![ObservabilityCON 2021 演讲：把性能测试做进 CI/CD 流水线](https://a-us.storyblok.com/f/1022730/30758dd827/obscon21_tuesday9_session8_ondemand.png)

## 用 CI 流水线做性能测试的好处

在[他在 ObservabilityCON 2021 上的演讲](https://grafana.com/go/observabilitycon/2021/performance-testing-vonage/?pg=blog&plcmt=in-text)中，[Vonage](https://www.vonage.com/) 的 QA 架构师 Matthew Churcher 演示了他如何用 [k6](https://k6.io/)、GitHub Actions 和 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 把性能测试直接做进 CI/CD 流水线。「有句老话说：'没有测试，那就是坏的。'」Churcher 说，「这话对功能测试成立，对性能测试同样成立。」

把性能测试直接纳入 CI 流水线，并不一定痛苦或昂贵，反而能省下拿到最终构建的时间。「在流水线里更早测试，你就能更早发现 bug。已经有很多证据表明，bug 发现得越早，修起来越便宜、越容易。」Churcher 说。

在搭建这套方案时，Churcher 选中了 [Grafana Labs 的开源负载测试工具 k6](https://grafana.com/about/press/2021/06/17/grafana-labs-brings-modern-open-source-load-testing-to-observability-with-acquisition-of-k6/?pg=how-to-build-performance-tests-into-your-ci-pipeline-with-k6-github-actions-and-grafana&plcmt=in-text)，原因是它的开源基因和出色的性能。与 Locust、hey 等其他性能测试工具相比，k6 给出的 requests per second（rps）显著更高。它也很适合容器化，Docker 仓库里提供了官方镜像。再加上用 GitHub Actions 做 CI/CD、用 Grafana 可视化结果，Churcher 得到了一套可以在每次提交时都跑性能测试的方案，既不会烧钱，也不会把所有工程师都占住。

在演讲中，Churcher 展示了他这套方案的架构。他在流水线里构建一个样例应用，并把它部署到 Kubernetes。接着他把 k6 也部署到 Kubernetes，然后用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 打开自己的性能测试看板查看结果。

![把压测当成 CI 里的普通一步：GitHub Actions 构建并部署样例应用到 Kubernetes，k6 以 Job 形式施加负载，结果写进 Grafana Cloud；阈值不通过时构建失败，反馈回到开发者手里。](/images/posts/grafana/801-how-to-build-performance-tests-into-your-ci-pipeline-with-k6-github-actions-and-grafana/01-ci-loop.svg)

> 💡 **译注**：为什么把 k6 也部署到 Kubernetes 里，而不是在 CI runner 上直接跑？因为压测工具本身会成为瓶颈：如果 k6 和被压的服务跑在同一台 runner 上，或者跑在跨地域的公网上，测出来的延迟里会混进大量与业务无关的噪声，甚至工具本身先被 CPU 打满，结果就是「压不上去」而不是「服务扛不住」。把 k6 放进集群内、靠近被测服务，压出来的数字才接近真实容量；代价是要为压测 Job 单独规划资源，并在结果里区分「被测服务的瓶颈」与「压测节点的瓶颈」。

![样例应用的 k6 性能测试看板：活跃虚拟用户、rps 与每秒错误数](https://a-us.storyblok.com/f/1022730/e72e3cbcbb/obscon2021-vonage-dashboard.png)

*上图：一张 Grafana 看板，展示了某个样例应用的 k6 性能测试结果。*

看板里呈现的是几项很有用的指标，比如活跃虚拟用户数（来自多台主机）、每秒请求数和每秒错误数。这是了解应用在整场测试中表现如何的顺手总览。Churcher 还有一些展示随时间变化的趋势的可视化，方便他追踪测试是否在变好。此外他做了一个自定义可视化：用 graph 插件按 build number 而不是按时间展示趋势。

## 设定 k6 阈值的最佳实践

Churcher 还分享了几条设置性能测试阈值的最佳实践。「把阈值设对很重要，」他说，「你不会希望因为零星几件事就让一次构建失败。」

他建议改用 k6 阈值来表达「我希望 95% 的请求落在某个耗时以内」这类要求。他还建议不要把期望的延迟本身设成阈值。「你得比那个再宽松一点，这样才不会过早采取行动。」Churcher 说。更合适的做法是把生产环境的验收标准算出来，用它作为阈值。

「请一定要试着把性能测试加进你的 CI/CD 流水线。」Churcher 说。他还分享了一些免费的入门资源，包括 Grafana 的监控相关资源、云上指标以及看板。

*想进一步了解性能测试的最佳实践，并看看如何按时间和按 build 展示趋势，请[观看完整的 ObservabilityCON 演讲](https://grafana.com/go/observabilitycon/2021/performance-testing-vonage/?pg=blog&plcmt=in-text)。ObservabilityCON 2021 的所有专场现在都可以[点播观看](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text)。*

*上手 k6 最简单的方式是通过 Grafana Cloud k6。免费套餐包含每月 500 虚拟用户小时的 k6 测试时长以及更多。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **左移的收益来自反馈周期，不是工具**：这套方案真正的价值是「每次提交都能拿到性能数字」，至于用 k6 还是别的工具是次要的。判断自己该不该做这件事，看的是当前从「性能退化」到「有人知道」之间隔了多久。
- **阈值要按验收标准定，不要按期望值定**：把目标延迟直接当阈值，会让构建在还来得及修的时候就已经失败，团队很快就会开始忽略红灯。留出余量、用生产验收标准、并允许「95% 的请求达标」这类比例型判定，才能让门禁长期有效。
- **压测工具的部署位置决定数字的可信度**：把 k6 跑在被测服务所在的集群里，能剔除公共网络与 CI runner 自身的噪声；反过来，如果压测 Job 与被测服务抢同一批节点，你需要确认测出来的到底是哪一方的上限。
- **容器化与官方镜像是隐性成本项**：k6 适合容器化、Docker 仓库有官方镜像，是它能被塞进任意 CI 的前提。评估同类工具时，这类「能不能直接进流水线」的工程属性往往比峰值 rps 更影响落地。
- **按 build number 看趋势比按时间看更有用**：性能回归的因果关系挂在「哪次提交引入了它」，而不是「哪天测的」。这也是文中那个自定义可视化的意义所在。
- 一句话：性能测试要变成 CI 里一个不引人注意的普通步骤，而不是一件需要专门排期的项目。
