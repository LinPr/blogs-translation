# 我们如何用新一轮融资支持社区与客户的成功

> 原文标题：How we’re supporting the success of our community and customers with our recent funding rounds
> 原文链接：https://grafana.com/blog/how-were-supporting-the-success-of-our-community-and-customers-with-our-recent-funding-rounds/
> 发布日期：2021-08-25

---

## 核心要点

- Grafana Labs 完成 2.2 亿美元 C 轮融资，延续 2019 年 2400 万美元、2020 年 5000 万美元两轮融资的方向：加速开源可观测性平台开发。
- Grafana Cloud 免费层再扩容：在原有 50GB Loki 日志、10,000 条 Prometheus series、3 个 dashboard 用户的基础上，新增 50GB traces。
- traces 由 2021 年 6 月刚 GA 的 Grafana Tempo 支撑，Tempo 从发布到 1.0 只用了 8 个月。
- 平台形态已从单一 Grafana 扩展为 metrics + logs（Loki）+ traces（Tempo），并集成 100 多个数据源。
- 2021 年还收编了 k6 与 Pace.dev 两个团队，前者补上负载测试能力。

## 导读

这是一篇融资公告，回答的是「Grafana Labs 拿到的 2.2 亿美元 C 轮会花在哪里」。答案不是扩张销售，而是继续投开源、并把 Grafana Cloud 免费层做得更有用——具体动作是给免费套餐加 50GB traces。读完之后你能知道免费层当前的准确配额，以及 Grafana 从单一可视化工具走向 metrics/logs/traces 三件套的时间线。

---

今天上午，我们宣布 Grafana Labs 完成了 [2.2 亿美元 C 轮融资](https://grafana.com/about/press/2021-08-23-grafana-labs-raises-220m-to-accelerate-global-adoption-and-development-of-open-source-visualization-and-observability-platform/)。与我们在 [2019 年](https://grafana.com/blog/2019/10/24/what-24-million-means-for-our-open-source-community/)和 [2020 年](https://grafana.com/blog/2020/08/17/introducing-the-grafana-accelerator-program-one-of-the-investments-were-making-in-the-community-after-raising-50-million/)的前几轮融资一样，这笔资金将让我们专注于加速开源可观测性平台的开发，并支持社区与客户的成功。

这里有一个我们朝这些目标推进的例子：今年早些时候，我们推出了「真正有用」的 [Grafana Cloud](https://grafana.com/products/cloud/) 永久免费层，提供业界最慷慨的零成本、全托管可观测性技术栈，包含 50GB Loki 日志、10,000 条 Prometheus metrics series，以及 3 个 Grafana dashboard 用户。现在，我们在这个免费方案上再加 50GB traces，这要归功于最近刚刚 GA、可用于生产环境的 [Grafana Tempo OSS 项目](https://grafana.com/blog/2021/06/09/grafana-tempo-is-now-ga-with-the-release-of-v1.0/)。

公司们很容易说一句「把 metrics、logs 和 tracing 放在一起就是可观测性的极乐世界」，但我们清楚这并没那么简单。和我们的开源日志方案 [Loki](https://grafana.com/oss/loki/) 一样，我们对 tracing 的设想是用 [Prometheus](https://grafana.com/oss/prometheus/) 来启发我们的做法。我们尤其为 Tempo 项目的推进速度感到自豪——从发布到 1.0 只用了 8 个月。这证明了我们投入开源、并持续交付用户真正需要的东西的承诺。

七年前，Grafana Labs 从一个开源项目起步。凭借流畅的 dashboard 和易用的界面，Grafana 革新了数据可视化，让组织内每个人都能更容易地接触 metrics。此后，我们把开源可观测性平台扩展为包含 Loki 的 logs 和 Tempo 的 traces，并集成了 100 多个不同的数据源。

最近我们还把 [k6](https://grafana.com/about/press/2021-06-17-grafana-labs-brings-modern-open-source-load-testing-to-observability-with-acquisition-of-k6/)——这款开源压测工具背后的公司——以及 [Pace.dev](https://grafana.com/blog/2021/07/22/grafana-labs-welcomes-the-pace-dev-team-experts-in-building-tools-with-great-developer-experience/)，一个以打造开发者体验出色的工具而闻名的团队，纳入了 Grafana Labs 大家庭。我们迫不及待想和你分享我们共同构建的东西。

> 💡 **译注**：免费层里「50GB logs + 10,000 series metrics + 50GB traces」这三种配额的计量单位各不相同，不能直接相加比较。日志和 trace 按存储/摄入字节算，metrics 按**活跃 series 数**算——10,000 series 卡的是基数（卡片数量），不是数据体积。这也是为什么后面 GEM 1.5 要专门做 per-tenant usage metrics：series 一旦失控，成本增长是量级式的，而字节数只线性增长。

致 Grafana Labs 团队：感谢你们的辛勤付出与热情，是你们造就了今天的这家公司。

致我们的新老投资人：感谢你们相信 Grafana Labs 和我们的使命。

致我们的用户与客户社区：有了这轮新融资，我们很兴奋能继续这段旅程，帮你重新定义现代可见性与可观测性对你的意义。谢谢你们不断地启发我们。

---

## 总结

- **这笔钱的用途被明确限定在开源与平台**，而不是商业化扩张；判断依据是公告里给出的具体动作（免费层加 traces）而非口号。
- **免费层配额要按各自的计量维度理解**：logs/traces 是字节，metrics 是活跃 series 数，三者的「慷慨程度」不可直接横向比较。
- **Tempo 的 8 个月到 1.0 是这篇文章里最硬的时间数字**，它说明 traces 后端在这个阶段已经具备生产可用性，而不是实验特性。
- **适用边界**：文中配额与融资信息是 2021 年 8 月的状态，Grafana Cloud 的免费层与定价此后多次调整，不要拿这篇文章的数字当作现行方案。
- **容易误解的点**：traces 免费额度只解决「存得下」，并不解决采样与成本控制；真实接入时 trace 体量通常远大于 metrics，需要配合采样策略。
