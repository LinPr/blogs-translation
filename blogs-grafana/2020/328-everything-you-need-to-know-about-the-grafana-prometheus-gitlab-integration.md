# 关于 Grafana-Prometheus-GitLab 集成，你需要知道的一切

> 原文标题：Everything You Need to Know About the Grafana-Prometheus-GitLab Integration
> 原文链接：https://grafana.com/blog/everything-you-need-to-know-about-the-grafana-prometheus-gitlab-integration/
> 发布日期：2020-01-16

---

## 核心要点

- GitLab 从 11.9 起把 Grafana 打包进 Omnibus 安装包，这是这条集成线的最新一步：装完 GitLab 就自带 Prometheus 与 Grafana。
- 集成分两条独立的线：监控 GitLab 软件自身（Omnibus），以及监控跑在 Kubernetes 上的各个 GitLab 应用。
- GitLab 改用 Prometheus 是架构驱动的：它的服务化架构让每个组件都能暴露 Prometheus endpoint，采集天然成立。
- GitLab 把自家 Grafana dashboard 公开了，可以当作真实生产环境的仪表盘范例来读。
- 走 GitLab CI 构建和部署的应用，会连带被部署一套 Prometheus 做生产监控；到 2020 年初这条集成已基本完整，剩下的只是让用户知道它们存在。

## 导读

这篇回答的是一个容易被忽略的问题：GitLab 11.9 的 release notes 里那句「Grafana 现已打包进 Omnibus」到底意味着什么。答案是一条从 2017 年前后延续下来的演进路径——先为了监控 GitLab.com 而引入 Prometheus，再把 Prometheus 打包给所有自建用户，再为它补上 Grafana 可视化，最后把 Grafana 也打进安装包。读完你会清楚两条集成线各自监控什么、自建 GitLab 里这些组件默认就在哪，以及为什么「开箱即用」在这里既是优点也是限制。

---

## Grafana + [Prometheus](https://grafana.com/oss/prometheus/?pg=everything-you-need-to-know-about-the-grafana-prometheus-gitlab-integration&plcmt=in-text) + GitLab = <3

你很可能错过了它。

别不好意思。那只是[GitLab 11.9 Omnibus 发布说明](https://about.gitlab.com/blog/2019/03/22/gitlab-11-9-released/#gitlab-self-monitoring-with-grafana)里被埋没的一小段话：

> Grafana 现已打包进我们的 Omnibus 包，让你比以往更容易了解实例的运行情况。

「Omnibus」是 GitLab 对其主安装包的称呼，「Grafana」是那套时间序列可视化软件，但这段话到底是什么意思？

为了弄清楚，我们找到了 GitLab 的站点可靠性工程师（SRE）Ben Kochie。他是促成这项改动的人之一——他加入公司就是为了做 GitLab 内部的监控功能集。

大约三年前，随着 [GitLab.com](http://GitLab.com) 的整合，GitLab 团队意识到他们需要一套监控系统来管理 GitLab 相关的海量指标。Prometheus 就是在那时进入 GitLab 的。

GitLab 开始把 Prometheus 打包进 Omnibus 安装包，好让 GitLab 用户能利用 Prometheus 提供的强大监控能力。从那以后，每一份 GitLab 安装都自带一个 Prometheus 服务器。

大约一年前，[GitLab.com](http://GitLab.com) 团队意识到：没有 dashboard，指标并不怎么有用。于是他们开始集成 Grafana 服务，帮客户可视化数据，而无需手动安装 Grafana。而现在，他们把这套集成变成了 Omnibus 包的一部分。

GitLab 与 Prometheus 的集成分为两个不同的部分：

- 监控 GitLab 软件自身（Omnibus）
- 监控 Kubernetes 中各个 GitLab 应用

## Grafana/Prometheus 与 Omnibus

GitLab 面向服务的架构天然适合用 Prometheus 作为监控系统。GitLab 软件的各个组件都暴露 Prometheus endpoint，供 GitLab 采集数据。按 Ben 的说法，这是顺理成章的搭配。

本着 Ben 所说的「一家透明到离谱的公司」的精神，GitLab [把自家的 Grafana dashboard 公开了](https://grafana.com/blog/2019/06/24/a-look-inside-gitlabs-public-dashboards/?pg=everything-you-need-to-know-about-the-grafana-prometheus-gitlab-integration&plcmt=in-text)。

## Grafana/Prometheus 与你的应用

GitLab 团队想把「监控即服务」作为开发者工具链的一部分构建进 GitLab。如果你用 GitLab CI 构建应用，又用 GitLab CI 部署应用，那么 GitLab 还会顺带部署一套 Prometheus 来监控你生产环境中的应用。

如果你使用自建（self-managed）GitLab，它已经包含 Prometheus 和 Grafana。你可以去 [GitLab.com](http://GitLab.com)，用 API key 把账号连接到一个 Kubernetes 集群，然后从 [GitLab.com](http://GitLab.com) 在集群里启动 job。挺酷的，对吧？

更多信息请参考[用 Prometheus 监控 GitLab 的文档](https://docs.gitlab.com/ee/administration/monitoring/prometheus/#prometheus-as-a-grafana-data-source)。

下图把两条集成线并排对照：一条监控 GitLab 自身，一条监控你部署到 Kubernetes 的应用。

![两条集成线对照：Omnibus 线由同机 Prometheus 抓取 GitLab 各组件的 /metrics，Kubernetes 线则由 GitLab CI 在部署应用时注入 Prometheus 来监控业务应用。](/images/posts/grafana/328-everything-you-need-to-know-about-the-grafana-prometheus-gitlab-integration/01-integration-lines.svg)

> 💡 **译注**：为什么 Omnibus 里自带一套 Prometheus 反而是一种限制？打包的目的是「零配置可用」：Prometheus 以单进程、本地磁盘存储的方式跑在同一台机器上，抓取目标由 Omnibus 的配置模板写死。这对「看清这台 GitLab 自己过得怎么样」足够了，但它既不适合长期保留指标（没有远程写入、没有降采样），也不适合跨多台 GitLab 实例做全局视图——真要做容量规划，还是得把这套自监控指到外部的 Prometheus 或 Grafana Cloud。理解这一点，才能判断什么时候该用「开箱即用」、什么时候该自己搭。

## 这对 GitLab 用户现在意味着什么

到这个时候，集成已经相当完整了；没有太多可以继续扩展或补充的空间。现在要做的只是让用户知道这些集成存在，好让他们用起来。

GitLab 有一个团队负责管理和更新 dashboard。理论上用户可以安装自己的插件，但这还没有经过测试。按 Ben 的说法，默认配置是合理的，dashboard 已经就绪并完成 provision，一切开箱即用。

更多信息请参考 GitLab 关于 [Grafana Dashboard Service](https://docs.gitlab.com/omnibus/settings/grafana.html) 的文档。注意：有些 dashboard 因为查询过慢、或试图访问非公开数据而无法工作。不过 GitLab 的这套配置依然有趣且有借鉴意义！

你在用 Grafana dashboard 搭配 GitLab 吗？欢迎告诉我们你的想法！

---

## 总结

- **一次 release note 里的一句话，背后是三年的演进**：先自用 Prometheus 监控 GitLab.com，再打包给所有用户，再补 Grafana 可视化，最后把 Grafana 也打进包。
- **两条线要分清**：Omnibus 那条监控的是 GitLab 自己；Kubernetes 那条监控的是你部署上去的应用，触发条件是「用 GitLab CI 构建并部署」。
- **开箱即用的代价是固定**：打包的 Prometheus 是单机本地存储、目标写死，适合自监控，不适合长期留存和跨实例汇总。
- **dashboard 可以白拿**：GitLab 公开了自家生产 dashboard，「透明到离谱」这个说法在这里是可以直接兑现的学习资源。
- **别指望自定义插件**：文中明确说自装插件「理论上可行但没有测试过」，把它当生产方案之前要自己验证。
- 一句话：这条集成的意义是把「监控」从需要单独立项的事情，变成了装完 GitLab 就顺带拥有的默认能力。
