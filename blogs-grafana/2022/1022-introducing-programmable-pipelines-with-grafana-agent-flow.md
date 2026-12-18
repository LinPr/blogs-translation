# Grafana Agent Flow：用组件拼出可编程流水线

> 原文标题：Introducing programmable pipelines with Grafana Agent Flow
> 原文链接：https://grafana.com/blog/introducing-programmable-pipelines-with-grafana-agent-flow/
> 发布日期：2022-09-30

---

## 核心要点

- Grafana Agent v0.28.0 引入实验性特性 **Flow**，把配置从「静态 YAML 层级结构」改成「可组合的组件 + 表达式」。
- Flow 用 Grafana 自研的声明式配置语言 **River** 书写，每个 block 是一个组件，组件的 `export` 字段直接作为下游组件的 `argument` 引用。
- 组件在内部被组织成 **DAG**，任一组件的 export 发生变化，所有引用它的下游组件会被就地重算——这是「配置能自更新」的关键。
- 官方定下的两个目标：降低新人上手曲线（能看懂、能跑通、能迭代），同时让熟手用组件的自由组合实现以前必须等 Agent 发版才有的工作流。
- v0.28.0 的 proof of concept 只覆盖 **Prometheus metrics** 流水线，logs 与 traces 支持在路上；静态模式仍是默认模式，会继续维护。
- 配套提供了 Web UI（`:12345`），可以查看每个组件的健康与 debug 状态，并通过 `/-/reload` 热加载配置，解决静态模式「改完不知道生效没」的痛点。

## 导读

Grafana Agent 已经用一套二进制统一了 metrics、logs、traces 的采集，但它的配置方式一直没有摆脱 Prometheus YAML 的影子：靠层级和缩进表达关系，却表达不出「数据往哪流」。Flow 的解法是把配置变成由组件和表达式组成的图。这篇文章解释了 River 语言的两个核心机制（argument 与 export）、controller 的调度方式，并给出一个 node_exporter → scrape → remote_write 的完整例子。

---

Grafana [Agent 团队](https://github.com/grafana/agent/blob/main/MAINTAINERS.md)很高兴地宣布 Grafana Agent Flow——在今天发布的 Grafana Agent [v0.28.0](https://github.com/grafana/agent/releases/tag/v0.28.0) 中，这是我们最新的实验性特性。

Flow 是一种更简单、也更强大的方式来配置、运行和调试 [Grafana Agent](https://grafana.com/docs/agent/latest/)。**🎉**

## 为什么要做 Grafana Agent Flow

Grafana Agent 是一个遥测采集器，针对 Grafana LGTM（Loki、Grafana、Tempo、Mimir）技术栈做了优化。

Grafana Agent 最初发布时，运作方式类似 Prometheus，但只把抓取（scrape）与 `remote_write` 相关的那部分功能单独拎了出来。之后，Agent 通过内嵌 Promtail 和 OpenTelemetry Collector，分别扩展出对日志与链路追踪的支持。它也是今天 [Prometheus Agent](https://grafana.com/blog/2021/11/16/why-we-created-a-prometheus-agent-mode-from-the-grafana-agent/) 的前身。

Grafana Agent 在「把所有遥测信号统一到一处采集」这件事上是成功的，还加上了实用的扩缩容机制和通用集成。但 Agent 团队想提供一种更连贯的用户体验，让它和用户心里「搭建遥测流水线」的心智模型对得上。

Flow 想同时达成两个目标：

- **降低学习曲线**：让新用户能轻松搭建、检查并迭代自己的可观测性流水线。
- **赋能熟练用户**：让高级用户以新颖的方式组合组件，实现复杂工作流，而不必等待 Agent 提供专门功能。

## Grafana Agent Flow 是怎么工作的

假设你想监控一台远程服务器。你可能会在纸上画出这样一张草图。

那么，怎么把它表达成 Agent 的配置？

在当前的「静态」Agent 模式下，YAML 可能长这样：

```
metrics:
    global:
        remote_write:
            - url: "<url>"
              basic_auth:
                  username: "<user>"
                  password: "<pass>"
    configs:
        - name: default
          scrape_configs:
              - job_name: local_scrape
                static_configs:
                    - targets: ["127.0.0.1:12345"]
                      labels:
                          cluster: "localhost"
integrations:
    node_exporter:
        enabled: true
        set_collectors:
            - “cpu”
            - “diskstats”
```

Agent 的 YAML 各小节与 Prometheus 配置兼容，但并非没有问题。复制粘贴很容易出错，只有在你已经熟悉这套体系的情况下层级关系才讲得通；而最要紧的是，它完全没有表达出我们在上面画的那张数据流图。

这正是 Flow 的用武之地。Flow 引入了**组件（component）** 的概念——小而可复用的块，彼此协作组成可编程流水线。

上面那个工作流，只要把三个组件串起来，就能用更直观的方式定义：

```
prometheus.integration.node_exporter {
   set_collectors = ["cpu", "diskstats"]
}

prometheus.scrape "my_scrape_job" {
    targets    = prometheus.integration.node_exporter.targets
    forward_to = [prometheus.remote_write.default.receiver]
}

prometheus.remote_write "default" {
    endpoint {
        url = "<url>"
        http_client_config {
            basic_auth {
                username = "<user>"
                password = "<pass>"
            }
        }
    }
}
```

组件串联后的样子如下：

![三个 Flow 组件串成一条 metrics 管道：node_exporter 导出 targets，scrape 消费 targets 并 forward_to 远端写入组件。](/images/posts/grafana/1022-introducing-programmable-pipelines-with-grafana-agent-flow/01-components.svg)

下面来细看它是怎么运作的。

### 用组件 argument 改变行为

Flow 的骨架是一种全新的配置思路，由 [River](https://github.com/grafana/agent/blob/main/docs/rfcs/0005-river.md) 驱动——一门受 Terraform 启发的声明式语言，核心概念是「表达式」，用表达式把组件彼此绑起来。

每个组件都有一组**argument（参数）** 用来改变自身行为。这里的 `set_collectors` 参数定义了希望该组件上报哪些数据：

```
prometheus.integration.node_exporter {
   set_collectors = ["cpu", "diskstats"]
}
```

argument 也不局限于字面量，它可以借助 River 标准库中的工具函数变成动态的，例如 `env(“HOME”)`、`concat(list1, list2)` 或 `json_decode(local.file.scheme.content)`。

### 用 export 字段搭建流水线

组件还可以输出若干**export（导出）** 值。在这个例子里，node_exporter 组件导出一个 `targets` 字段，可用于采集它所上报的指标：

```
prometheus.scrape "my_scrape_job" {
    scrape_interval = “10s”
    targets         = prometheus.integration.node_exporter.targets
    forward_to      = [prometheus.remote_write.default.receiver]
}
```

对这些 export 字段的引用，实际上就是把组件在一条流水线里绑在一起。

### 事件驱动求值，带来动态更新

在底层，Flow 通过**组件控制器（component controller）** 来编排组件：它负责调度组件、上报组件的健康与 debug 状态，并以事件驱动的方式对组件的 arguments 和 exports 求值。

组件被连接成一个 [DAG（有向无环图）](https://en.wikipedia.org/wiki/Directed_acyclic_graph)。无论因为什么原因，只要某个组件的 export 字段发生变化，所有引用了这些 export 的下游组件都会被就地更新。

从配置文件到组件运行，中间的分层与职责如下：

![Flow 的内部分层：River 配置被解析成组件，按依赖排成 DAG，由 component controller 调度并事件驱动地重算 arguments/exports，最终驱动各组件子系统。](/images/posts/grafana/1022-introducing-programmable-pipelines-with-grafana-agent-flow/02-controller-layers.svg)

例如，我们可以修改 `prometheus.remote_write` 组件的定义，让它用一个新组件从文件里读取密码（`local.file.token.content`）：

```
prometheus.remote_write "default" {
    endpoint {
        url = "<url>"
        http_client_config {
            basic_auth {
                username = “<user>”
                password = local.file.token.content
            }
        }
    }
}
```

每次文件内容更新，改动都会传播到 `prometheus.remote_write`，让它用新密码完成认证；同时也会传播到 `prometheus.scrape`，让它继续正确地转发指标。

> 💡 **译注**：为什么非要引入一门新语言、而不是在 YAML 上加几个字段？关键在「引用」这件事上。YAML 的层级是**静态**的——你只能写死一个值，无法写「这个值等于另一个组件的输出」。一旦配置里出现引用，配置就不再是一份静态文档，而是一张需要求值的图：某个节点变了，依赖它的节点必须重算。这正是 Flow 把配置搬进 River、并在底下用 DAG 调度的根本原因。静态模式下的典型故障——密码换了要手动改两处、改漏一处就静默失败——在 DAG 里被结构性消除了。

## 如何运行 Grafana Agent Flow

如果本机装了 Docker，用下面的命令就能跑起这个例子：

```
$ mkdir flow_example && cd flow_example
$ curl https://raw.githubusercontent.com/grafana/agent/main/docs/sources/flow/tutorials/assets/runt.sh -O && bash ./runt.sh example.river
```

否则，可以从 [v0.28.0 发布页](https://github.com/grafana/agent/releases/tag/v0.28.0) 下载对应平台的二进制，然后运行：

```
$ curl https://raw.githubusercontent.com/grafana/agent/main/docs/sources/flow/tutorials/assets/flow_configs/example.river -O
$ export EXPERIMENTAL_FLOW_ENABLED=true
$ ./agent run example.river
```

流水线跑起来之后，打开 <http://localhost:12345>。新的 Web UI 既展示所有组件的整体状态，也提供每个组件更详细的健康与 debug 信息。

在当前的「静态」Agent 模式下，改完配置往往很难立刻知道效果如何。以组件为中心的新做法让每个 Agent 子系统都能暴露自己细粒度的 debug 与健康信息，实时反映流水线每一步正在发生什么。

你可以改一改 `example.river` 配置文件，然后向 <http://localhost:12345/-/reload> 发一个请求让新配置生效，边玩边看。

## 接下来做什么

作为一个实验性特性，当前的 proof of concept 只包含 Prometheus metrics 流水线；对日志与链路追踪的支持正在路上。我们相信 Flow 能成为更强大的 Grafana Agent 的基础，值得期待的东西很多。请放心，我们会继续维护并改进当前的「静态」Agent 体验，它仍是默认模式。

我们准备了一系列 [Grafana Agent Flow 教程](https://grafana.com/docs/agent/latest/flow/tutorials/)，供你逐步上手。你可能还想翻阅详尽的 [Grafana Agent Flow 文档](https://grafana.com/docs/agent/next/flow/)，或者直接看[配置语言参考](https://grafana.com/docs/agent/latest/flow/config-language/)，以获得更完整的全貌。

作为 Grafana「big tent」理念的一部分，OpenTelemetry Collector 组件也[即将到来](https://github.com/grafana/agent/issues/2213)，让用户能在 Prometheus 与 OpenTelemetry Collector 两个生态之间无缝衔接。

请继续关注后续消息：可用组件的集合会逐步扩充，包括能读取 Prometheus Operator CRD 的组件，以及能与 Hashicorp Vault 集成的组件。我们的长期路线图还包括新的集群机制，以及研究一层轻量抽象，用于共享组件配置——类似 Terraform Modules 的思路。

## 有疑问？来参加 Grafana Agent 社区电话会议

欢迎大家来参加下一场 [Agent Community Call](https://docs.google.com/document/d/1TqaZD1JPfNadZ4V81OCBPCG_TksDYGlNlGdMnTWUSpo)，分享反馈、讨论关于 Flow 的一切。

你也可以在专设的 [Grafana Agent Flow 反馈](https://github.com/grafana/agent/discussions/1969) GitHub discussion 里告诉我们你的想法。

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——* *[现在就可以注册，获得 14 天 Grafana Cloud Pro 免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**，包含不限量的指标、日志、链路追踪和用户数，长期保留，以及一个 Enterprise 插件的使用权。*

## 总结

- **配置模型的改变比语法更重要**：Flow 真正引入的是「组件 + 引用 + DAG」这套求值模型，River 只是它的表面语法。
- **export → argument 是绑定机制**：组件之间不靠隐式约定连接，而是靠显式引用，因此依赖关系是可计算的，也就能被自动重算。
- **调试体验是这次改动的隐藏收益**：静态模式下改配置无从验证，组件化之后每个组件都能自报健康与 debug 状态，Web UI 直接呈现。
- **当前边界要清楚**：v0.28.0 只支持 metrics，要显式设置 `EXPERIMENTAL_FLOW_ENABLED=true`，且静态模式仍是默认。
- **演进方向是生态互通**：OpenTelemetry Collector 组件、Prometheus Operator CRD、Vault 集成、集群机制都已列入路线图，说明 Flow 想做的是统一的采集编排层而非又一种配置格式。
