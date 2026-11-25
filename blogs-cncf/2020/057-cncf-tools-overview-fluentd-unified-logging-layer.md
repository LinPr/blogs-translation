# CNCF 工具概览：Fluentd —— 统一日志层

> 原文标题：CNCF tools overview: Fluentd – Unified logging layer
> 原文链接：https://www.cncf.io/blog/2020/02/26/cncf-tools-overview-fluentd-unified-logging-layer/
> 发布日期：2020-02-26
> 原文作者：Ran Ribenzaft（原文发布于 Epsagon）

---

## 核心要点

- Fluentd 从 2011 年就存在，2016 年被 CNCF 接纳；按原文说法它是第六个「成熟到可以毕业」的项目，与 Kubernetes、Prometheus、Envoy、CoreDNS、containerd 同列。
- 它的核心价值是「统一日志层」：用一个常驻 agent，把 syslog、容器日志、应用日志等多种来源归一化后转发到多种下游。
- 所有解析、过滤、转发规则都写在同一个 agent 配置文件里，`<source>` / `<match>` 块加 tag 通配符即可组合出多输入多输出，比手工串脚本可维护得多。
- 一个 Fluentd 进程可以同时接 rsyslog 和 Docker 日志：只需在 Docker 侧加 `--log-driver=fluentd`，再在配置里加一个 `forward` 类型的 source。
- 官方提供 Helm chart 部署到 Kubernetes，并且内置 Prometheus 指标暴露——这是官方推荐的自我监控方式。
- 选型结论：已在用 Logstash 的没必要迁移；新项目或缺日志层的选 Fluentd；Rust 写的 Vector 性能与内存更好，但本文写作时尚未发布 1.0。

## 导读

这篇回答的是「分布式系统里日志散落在各处，该用什么把采集、解析、转发统一起来」。文章从裸机时代的 `ssh` + `tail` 讲到容器时代「不知道日志在哪台机器上」的困境，说明为什么自研脚本拼成的管道撑不住。主角是 Fluentd：成熟度（2011 年至今、AWS 与 GCP 都用它）、插件化的输入输出生态、以及一份类 Apache/Nginx 风格的配置文件。作者用 rsyslog、Docker 两个来源拼出一条完整管道作为示例，最后把 Fluentd 与 Logstash、Vector、Filebeat 做了横向对比。读完你能判断自己该不该引入统一日志层，以及第一份配置大概长什么样。

---

如今，从自研方案到开源工具再到企业级第三方服务，数据处理的可能性之多足以让人无所适从。合规要求也不是开玩笑的：有的法律规定了你必须记录什么、不许记录什么，哪些数据要持久保存若干年，哪些必须在第二天或应某个用户的请求删除。所有这些构成了运维人员的日常工作——前提是他们先得找到那些日志。

如果你发现自己需要日志管理，那么统一日志层是比自研方案更好的选择。本文会概览一个能帮你做到这点的工具：Fluentd。不过先讲一点背景。

## 老派的日志

在裸机或「宠物型」虚拟机（VM）的美好旧时光里，管理员通过 ssh 加 tail 就能看到关心的日志。这已经够用了，因为工作负载通常是按计划、手动运行，并且绑定在某台机器上。用今天的标准看，这就是一条毫无花哨的日志管道：应用写盘，中间有时经过 syslog，偶尔被备份。随着时间推移，业务需求增长了：日志被聚合、加工、分析，以产出有价值的洞察。这中间的每一步通常都铺着一个脚本，而那些脚本又被人一丝不苟地粘成更大的系统。

接着到来了容器、一次性 VM 和 PaaS 环境的时代，它们承诺的可用性远超单台机器。如今我们可能并不知道某个服务跑在哪台 VM（更不用说哪台物理机）上。这完全没问题——我们有软件来处理它。但一个问题随之出现：如果你不知道日志在哪，你怎么访问它？

过去那些复杂的管道急需一个更优雅的解法。胶水在被压垮之前，能承受的压力终归有限。

## Fluentd 登场

Fluentd 承诺帮你「构建你的统一日志层」（[官网页面上](https://www.fluentd.org/)是这么写的），而它确实有理由这么说。首先，这可不是什么刚发布进 beta 的全新工具。Fluentd 从 2011 年就存在了，并先后被 Amazon Web Services 和 Google 推荐用于各自的平台。后者甚至把[一个修改过的 Fluentd 版本](https://github.com/GoogleCloudPlatform/google-fluentd)当作默认日志 agent！

但成熟度只是选择一个方案而非另一个的理由之一。产品要有用，就得能和你系统的其余部分良好集成。而 Fluentd 的集成能力正是它的强项。得益于基于插件的模块化设计，你很可能已经被官方发行版自带的东西覆盖到了。

你能找到[数据源插件](https://www.fluentd.org/datasources)（比如 Ruby 应用、Docker 容器、SNMP 或 MQTT 协议）、[数据输出插件](https://www.fluentd.org/dataoutputs)（比如 Elastic Stack、SQL 数据库、Sentry、Datadog 或 Slack），以及其他多种 filter 与 middleware。万一你仍不满足——比如你自研的网络路由器不被支持——你随时可以用 Ruby 写自己的插件！

所有的日志解析、过滤、转发都集中在一个 agent 配置文件里。它的格式看起来类似 Apache 或 Nginx 的日志配置，因此运维人员会觉得眼熟。而且它很可能比大多数粘成一条管道的自研脚本干净得多。

## 来搭一条管道

无论你是 rsyslogd 的粉丝，还是大量使用应用容器，Fluentd 都能覆盖。假设你想把遗留方案现代化，用 Elasticsearch 存放 rsyslog 的事件日志，那你示例中的管道大概长这样：

```
<source>
  @type syslog
  port 32323
  tag  rsyslog
</source>

<match rsyslog.**>
  @type copy
  <store>
    @type elasticsearch
    logstash_format true
    host elasticsearch.local
    port 9200
  </store>
</match>
```

这就完了？差不多！你还得把 rsyslogd 配置成指向 Fluentd agent，然后就大功告成。

配置文件里可以有多个 source，也可以有多个 output。如果你刚开始引入 Docker，可以复用同一个 Fluentd agent 来处理 Docker 日志。和上一个例子一样，你需要做两处改动。第一，用 Fluentd driver 启动 Docker：

```
docker run --log-driver=fluentd --log-opt tag="docker.{.ID}}" hello-world
```

第二，在 Fluentd 配置里加上相应改动：

```
<source>
  @type syslog
  port 32323
  tag  rsyslog
</source>

<source>
  @type forward
  port 24224
  bind 0.0.0.0
</source>

<match *.*>
  @type copy
  <store>
    @type elasticsearch
    logstash_format true
    host elasticsearch.local
    port 9200
  </store>
</match>
```

正如可以有多个 source，配置多个 output 也是可行的。当然，每个 output 都能按 tag 过滤！假设我们想把 rsyslogd 和 Docker 日志都转发到 Elasticsearch，同时把 Docker 日志另外打到 stdout 以便调试，那就用下面这份配置：

```
<source>
  @type syslog
  port 32323
  tag  rsyslog
</source>

<source>
  @type forward
  port 24224
  bind 0.0.0.0
</source>

<match *.*>
  @type copy
  <store>
    @type elasticsearch
    logstash_format true
    host elasticsearch.local
    port 9200
  </store>
</match>

<match docker.**>
  @type stdout
</match>
```

你觉得它兑现了「配置更干净」的承诺吗？我们认为是兑现了。

这条管道里，数据在各组件之间的流动关系如下：

{{< figure src="/images/posts/cncf/057-cncf-tools-overview-fluentd-unified-logging-layer/01-flow.svg" caption="多个 source 各自带 tag 进入 Fluentd，由 match 的通配符决定路由；copy 型输出可以把同一批日志同时投给多个下游，因此一份 Docker 日志既能进 Elasticsearch 又能打到 stdout。" >}}

> 💡 **译注**：为什么 `<match *.*>` 和 `<match docker.**>` 能同时生效？Fluentd 的路由是「一个事件可以被多个 match 命中」，只要 tag 匹配，每个命中的 match 都会执行——这和传统 syslog 的「一条规则命中即停」不一样。于是 `<match docker.**>` 里的 `@type stdout` 是**追加**一路输出，而不是把 Docker 日志从 Elasticsearch 那条路上抢走。真正决定「分流」的是 tag 的命名规范：`docker.{.ID}` 让容器日志带上 `docker.` 前缀，才能被更具体的 match 单独选中。反过来说，如果两条 match 都写 `**`，同一份日志就会被写两次，这类重复入库是统一日志层里最常见的坑。

## 属于 CNCF 的一部分

由于本文是一个系列的一部分，我们必须提到 Fluentd 与 Cloud Native Computing Foundation（CNCF）的关系。Fluentd 于 2016 年被 CNCF 接纳，是第六个被证明足够成熟、从而毕业的项目。这意味着它加入了 Kubernetes、Prometheus、Envoy、CoreDNS 和 containerd 的行列。

那么 Fluentd 和它的 CNCF 伙伴们配合得如何？我们已经讲过数据源和输出的集成。很自然地，Fluentd 也支持 Prometheus 监控——这是监控 Fluentd 自身行为的推荐方式。其他可用的方式还有 Datadog 或 REST API。要部署到 Kubernetes 集群，有一个[官方稳定版 Helm chart](https://github.com/helm/charts/tree/master/stable/fluentd) 可用。而且是的，这个 Helm chart 同样带有 Prometheus 监控，所以你可以一步配好全部。

## 替代方案

Fluentd 解决了分布式系统中与日志相关的许多问题。它能处理从网络硬件、操作系统、编排器事件一直到应用逻辑的一切。它稳定、成熟，并被 CNCF 推荐。它既能与各种数据源和存储良好集成，也能与其他 CNCF 产品协作。不过，它并不是这个细分领域里唯一的产品。

你可能经常听到有人把 [Elastic Stack](https://www.elastic.co/products/) 称为 ELK Stack。中间那个「L」代表 [Logstash](https://www.elastic.co/products/logstash)，它在很多方面与 Fluentd 相似。和 Fluentd 一样，它支持多种 source、output 和 filter。它的配置文件看起来有点「异域风味」，不过这可能只是个人偏好问题。

这个领域还有一位新挑战者：[Vector](https://vector.dev/)，它承诺出色的性能和内存效率。Logstash 用 JRuby 写、Fluentd 用 Ruby 写，而 Vector 是用 Rust 构建的，所以理论上开销更小、稳定性更好。在 Vector 里你可以用 Lua 写过滤与转换逻辑，如果你不想为了这点逻辑写一整个插件，这会很有帮助。主要缺点？它仍在积极开发中，本文写作时连 1.0 版本都还没有。

其他值得考虑的替代方案还有同属 Elastic Stack 的 [Filebeat](https://www.elastic.co/products/beats/filebeat)，以及像 Epsagon 这样的 SaaS 方案。如果你想立刻开始，托管方案可能需要的配置也更少。

## 结论

如果你在寻找一个能与你使用的其他 CNCF 项目良好配合的方案，Fluentd 看起来是最佳选择。对于新项目以及缺少日志层的项目，它是一个合理的选择。如果你已经在 Logstash 上投入了，两者差异并不大，最好保留现有配置。如果你已经对 Logstash 的安装感到疲惫，那不妨盯紧 Vector，等它稳定下来。大多数情况下，上面这些统一方案都比自己创建和维护定制管道要好。

## 总结

- 统一日志层的价值不在「采集」，而在「归一化 + 路由」：把所有来源折算成带 tag 的事件流，后续换存储（Elasticsearch → 其他）只需改 `<match>`，不用动应用侧。
- Fluentd 的配置模型是 source / filter / match 三段加 tag 通配符，事件可被多条 match 同时命中，所以「多路输出」是天然能力，不需要像 rsyslog 那样写多份规则。
- 一个 agent 进程可同时接 syslog 与 Docker（`--log-driver=fluentd` + `forward` source），这是它在容器化过渡期比 Logstash 更省事的地方——不必为两种来源各跑一套。
- 选型边界：已在 Logstash 上的迁移收益有限，别为迁移而迁移；新项目或缺日志层的选 Fluentd；追求性能与低内存且能接受非 1.0 状态的，可评估 Vector；只要文件采集时 Filebeat 更轻。
- 容易踩的坑是重复入库与 tag 设计：两条 `**` 级别的 match 会让同一事件写两份；tag 的层级（如 `docker.` 前缀）一旦定错，后面所有路由规则都要跟着改。
- 别忽略 Fluentd 自身的可观测性：官方推荐用 Prometheus 指标监控 buffer 积压与重试，否则「日志延迟」这类故障很难第一时间发现。
