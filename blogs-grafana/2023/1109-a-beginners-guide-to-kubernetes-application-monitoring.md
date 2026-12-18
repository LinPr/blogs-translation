# Kubernetes 应用监控入门指南

> 原文标题：A beginner’s guide to Kubernetes application monitoring
> 原文链接：https://grafana.com/blog/a-beginners-guide-to-kubernetes-application-monitoring/
> 发布日期：2023-02-01

---

## 核心要点

- Kubernetes 原生只提供集群层面的监控数据，对「跑在集群里的应用」没有开箱即用的取数方式，这是 Kubernetes APM 存在的前提。
- Kubernetes APM 关注应用自身性能，Kubernetes 监控关注集群本身；生产集群通常是 2–3 个 control plane 加 3–4 个 worker 节点，两者必须分开度量。
- 七个必看指标：请求速率、响应时间、错误率、内存使用、CPU 使用、持久存储使用、在线时长（uptime）。其中错误率与 uptime 直接对应 SLA。
- 三条采集路径：在应用代码里埋点（Prometheus client library）、Pod 内加 sidecar 容器、在节点上部署 Grafana Agent。
- 三者的取舍是「灵活度 vs 改造成本 vs 资源开销」：代码埋点最灵活但要改代码；sidecar 不改主应用但每个 Pod 多一个容器；Grafana Agent 一次性覆盖指标、日志、trace，但要求应用暴露 Prometheus 兼容端点。
- 最推荐的组合是「代码埋点 + Grafana Agent」：前者保证指标语义准确，后者负责采集与转发。

## 导读

这篇文章回答一个很具体的问题：应用已经跑在 Kubernetes 上，为什么监控还是做不好，以及有哪些办法能把应用层面的指标拿到手。作者的判断是——Kubernetes 把集群组件（control plane、kubelet、etcd）的监控做得很顺手，但对业务应用几乎不管，因为只有应用自己才知道「什么算一次请求、什么算一次错误」。基于这个前提，文中先划清 Kubernetes APM 与 Kubernetes 监控的边界，列出七个必须采集的指标，再逐一拆解三条采集路径的优缺点，最后给出规划指标策略时要先回答的三个问题。读完你能为自己的集群选出一条落地路径，并知道每条路径的代价在哪。

---

应用性能监控（APM）是一套工具与实践的组合，用来跟踪特定的性能指标。工程师用 APM 监控并维持应用的健康状况，确保更好的用户体验。

这对高质量的架构、开发与运维至关重要，但在 Kubernetes 里却不容易做到，因为这套容器编排系统并不像对待其他集群组件那样，为应用数据提供便捷的监控方式。

本文会讲清 Kubernetes APM 是什么、哪些关键指标值得跟踪，并介绍在 Kubernetes 中监控应用的三种选择：

1. 把指标逻辑构建进应用
2. 使用 Kubernetes sidecar 容器
3. 部署 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt)

我们还会讨论在 Kubernetes 中监控应用时可能遇到的一些挑战，以及一些可行的解决办法。

## 什么是 Kubernetes APM

Kubernetes APM 关注的是运行在你 Kubernetes 集群上的某个应用或服务的性能。与日志、追踪一起，开发者用 APM 获得集群中运行的应用与服务行为的全面视图，从而得到改进它们的线索。举例来说，APM 系统应当能发现某个应用存在内存泄漏、正在消耗过多 RAM。

> ### Kubernetes APM 与 Kubernetes 监控的区别
>
> 谈到监控时，人们常把 Kubernetes APM 与 Kubernetes 监控混为一谈。两者都重要，目标都是监控性能。但 Kubernetes APM 关注运行在集群里的应用的性能，而 Kubernetes 监控关注集群本身的性能。
>
> 换个说法：如果你的 Kubernetes 集群跑着多个应用，你应该分别监控每一个的性能，用指标去理解每个应用里哪些方面还有优化空间。另一方面，Kubernetes 集群的性能会影响运行其上的所有应用与服务，所以它也必须被监控。

> 💡 **译注**：为什么这个区分不是文字游戏？因为两者的**责任人和故障域**都不同。集群指标（节点 CPU、kubelet 状态、etcd 延迟）出问题时，影响的是所有租户，通常由平台团队负责；应用指标（请求速率、错误率、P99 延迟）出问题时只影响某个业务，由业务团队负责。搞混的直接后果是告警发错人——一条「CPU 使用率 90%」的告警既可能是平台问题，也可能是应用自己写了个死循环，而只有应用侧的指标才能区分这两者。

监控 Kubernetes 集群意味着跟踪 control plane/API server 与 worker 节点。control plane 是 Kubernetes API 运行的地方，同时还有集群存储（etcd）、controller manager 与 controller（它们控制集群状态）、以及 scheduler（决定 Pod 如何、在哪里运行）。这里也能找到各类 Pod，包括 kubelet（agent）、kube-proxy（网络）、DNS 与容器运行时。你还需要监控底层基础设施——在生产环境中，这可能意味着 2 到 3 个 control plane 和 3 到 4 个 worker 节点。

监控应用则意味着理解它在 Pod（承载容器的那个东西）里表现如何。你需要监控 Pod 中运行的二进制程序，因为即使应用已经不正常，Pod 也可能仍在运行。如开头所述，问题在于 Kubernetes 并不像对待集群其他组件那样，为应用数据提供便捷的监控方式。

你还应该监控集群内应用的资源使用情况。务必限制每个应用的资源（例如 CPU 与内存），以免某个应用耗尽节点上的资源，影响同节点上运行的其它应用。一种做法是使用[资源限制（resource limits）](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/#requests-and-limits)与 [limit range](https://kubernetes.io/docs/concepts/policy/limit-range/) 策略。

## Kubernetes APM 的关键指标

在谈「怎么做」之前，先要想清楚「做什么」，也就是哪些指标值得抓取。

下面是一些关键指标，你的团队可以用它们来发现影响应用性能与用户体验的问题：

- **请求速率（Request rate）。** 这个指标让你看到用户每单位时间对应用或服务发起的请求数。它便于识别用户流量的尖峰，进而帮助工程师在高需求与低需求时段规划资源扩缩容。
- **响应时间（Response time）。** 这个指标衡量应用的平均响应时间。当该值超过某个阈值，延迟就可能影响用户体验，因此监控它很重要。
- **错误率（Error rate）。** 它跟踪一定时间内发生了多少错误，因此是确保符合服务等级协议（SLA）的有用指标。
- **内存使用（Memory usage）。** 这个指标提供应用或服务内存使用情况的洞察，适合用来设置告警并跟踪应用的优化效果。
- **CPU 使用（CPU usage）。** 与内存使用类似，这个指标可以用来评估应用或服务消耗的资源。这些信息可以有多种用途，包括规划集群在高峰时段所需的资源，以及发现高于平常的 CPU 使用。
- **持久存储使用（Persistent storage usage）。** 这个指标同样与应用所需资源有关，但视角是永久存储。在 Kubernetes 中，管理持久存储与管理 CPU、内存使用同样重要，所以把这一指标纳入分析很关键。
- **在线时长（Uptime）。** 与错误率一起，这个指标对盯住 SLA 极其有用，因为它让你能算出应用保持在线的时长百分比。

想进一步了解为什么要用指标、以及如何使用与可视化它们，可以看这篇关于流行 [RED 方法](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=blog&plcmt=body-txt)的博客。

## 如何在 Kubernetes 中监控应用性能

越来越多的开发者对监控与可观测性采取[左移（shift-left）思路](https://appdevelopermagazine.com/shift-left-observability-2021-predictions/)，也就是在软件开发生命周期（SDLC）的更早阶段就引入这些实践，从而在软件发布之前发现并解决问题。要为日志、监控与指标实施这一思路，你需要先决定如何采集这些指标。

如前所述，Kubernetes 并没有提供获取集群上运行应用指标的方式——至少不是开箱即用。你可以用不同的方法从原始容器中抓取这些指标。本文会探讨前面提到的三种方法：

1. 把指标逻辑构建进应用
2. 使用 Kubernetes sidecar 容器
3. 部署 Grafana Agent

哪种方法最适合你的需求取决于具体用例，但下面给出三者的高层概览，包括每种方法的优缺点，帮你做出有依据的决定。

下图先把三条路径的采集位置摆在一起，它们的关键差别在于「指标由谁产生、在哪个层级被读取」：

![三条采集路径的取数位置：代码埋点在进程内产生指标，sidecar 在同一 Pod 内旁路读取，Grafana Agent 在节点层级统一抓取所有 Pod 暴露的端点。](/images/posts/grafana/1109-a-beginners-guide-to-kubernetes-application-monitoring/01-three-methods.svg)

### 方法一：把指标逻辑构建进应用

第一种方法对有经验的开发者来说很熟悉，因为在 Kubernetes 与云计算出现之前很久它就已经在用了。基本做法是：把插桩直接写进应用代码，例如使用与你开发语言对应的 [Prometheus 客户端库](https://prometheus.io/docs/instrumenting/clientlibs/)。

Prometheus 提供 Go、Java、Scala、Python、Ruby 和 Rust 库，用于监控你的应用与服务。此外，Bash、C、C++、Node.js、Perl、PHP 以及许多其他流行语言也有非官方的第三方客户端库。这些库都通过一个 HTTP 端点暴露指标，可被 Prometheus 这样的聚合器抓取。接着，Prometheus 可以把指标发送到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 这样的可观测性平台，用于可视化与分析。

换句话说，这个方法包含几个步骤：在待监控应用或服务的代码里实现插桩、抓取指标、再把指标导出到外部平台做分析与可视化。

> ### **优点**
>
> - 你可以实现自定义指标，在采集哪些数据方面拥有最大的灵活性。
>
> ### **缺点**
>
> - 你必须修改应用代码，而在已有应用中实施需要对该代码库有深入理解。
> - 它增加了与外部聚合器或与应用代码本身产生依赖冲突的可能性。
> - 如果你使用闭源的第三方库，它会增加厂商锁定的风险。

尽管这一方法有缺点，但它仍是监控应用的强大手段，也是我们在 Grafana Labs 推荐做法的一部分。

### 方法二：使用 Kubernetes sidecar 容器

可以把第二种方法看作第一种方法的变体。它不把插桩直接写进待监控应用或服务的代码里，而是部署一个 sidecar 容器，与承载应用的容器并排运行。这个 sidecar 容器执行插桩代码或日志 agent，并把数据导出到对应的可观测性平台。

这个策略之所以可行，是因为在 Kubernetes 中同一个 Pod 的容器[共享资源](https://kubernetes.io/docs/concepts/workloads/pods/)，例如存储卷和网络接口。换句话说，sidecar 容器可以轻易访问主容器文件系统里的日志和其他元数据。

> 💡 **译注**：sidecar 能「看到」主容器，靠的正是 Pod 这层抽象的两个共享：网络命名空间共享（同一个 Pod 的容器共用 IP 和端口，因此 sidecar 可以 `localhost` 访问主容器暴露的 metrics 端点），以及卷共享（两边把同一个 `emptyDir` 挂到同一路径，日志文件就同时出现在两个容器的文件系统里）。这也是为什么下面的示例只挂了一个 `shared-logs` 卷就能跑通——不需要任何额外的授权或网络打通。

sidecar 的优点之一是它在 Kubernetes 中部署起来很容易。下面的 `sidecar-example.yml` manifest 就是证明：

```yaml
apiVersion: v1
kind: Pod
metadata:
    name: sidecar-example
spec:
    containers:
        # Application container
        - name: main-app
          image: alpine
          command: ["/bin/sh"]
          args: ["-c", "while true; do date >> /var/log/app.txt; sleep 30;done"]
          # Mount the pod's shared log file into the app container.
          # The app writes logs here.
          volumeMounts:
              - name: shared-logs
                mountPath: /var/log
        # Sidecar container
        - name: sidecar-container
          image: busybox
          command:
              [
                  "sh",
                  "-c",
                  "while true; do cat /var/log/app.txt; sleep 30; done",
              ]
          volumeMounts:
              - name: shared-logs
                mountPath: /var/log
          # Shared volume that can be accessed by the sidecar container
          # app and sidecar share.
    volumes:
        - name: shared-logs
          emptyDir: {}
```

上面的代码定义了两个容器：`main-app` 每 30 秒把当前日期写入 `/var/log/app.txt`，`sidecar-container` 每 30 秒把 `/var/log/app.txt` 的内容打印到控制台。两个容器共享 `shared-logs` 卷，这才让这个功能成立。注意，sidecar 容器完全可以不打印到控制台，而是把数据交给日志 agent，或者做任何你需要它做的事。

> ### **优点**
>
> - 它把插桩代码与主应用代码分离开。
> - 在 Kubernetes 中实施起来相对容易。
>
> ### **缺点**
>
> - 它给集群增加了一层额外的复杂度。管理 sidecar 容器的生命周期，需要和应用本身同等程度的规划。
> - 它可能增加集群资源的使用。
> - 主应用更新时，它容易出现兼容性问题。
> - 并非所有语言都被支持。

尽管这个方法比起上一个有一些优势，它也引入了新的挑战。特别是，在大规模部署中使用更多容器会带来问题，因为资源消耗更高。因此，这个方案更适合那些无法使用 Grafana Agent 之类 agent 的中小型部署。下一种方法就来讲它。

### 方法三：部署 Grafana Agent

目前，从容器中拉取监控数据的首选做法是安装一个监控 agent，例如 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt)。这是对第一种方法的扩展。如果你使用 Grafana Agent，它会采集遥测数据并转发到 Grafana OSS Stack 的开源部署、Grafana Cloud 或 Grafana Enterprise，你的数据随后可以在那里被分析。一言以蔽之：当这个 agent 被安装在 Kubernetes 集群的每个节点上，它就能从应用及其依赖中拉取指标，并发送到外部监控平台——在这个例子里就是 Grafana。

配置这个 agent 的过程相对简单，因为它是通过一个 ConfigMap 完成的，可以按你的需求来配置。你可以在[快速开始指南](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/agent-k8s/k8s_agent_metrics/?pg=blog&plcmt=body-txt)里查看它的 manifest。

一个更方便的办法是安装 [Grafana Agent Operator](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/agent-k8s/k8s_agent_operator/?pg=blog&plcmt=body-txt)。这个自定义资源简化了流程，因为它会自动安装并配置 Grafana Agent。它免去了手工配置的工作，提供一个开箱即用的完整方案。

> ### **优点**
>
> - Grafana Agent 不仅采集指标，**它还能采集日志与 trace**，这使得在 Kubernetes 集群中落地一套完整的可观测性方案变得容易。
> - 它与 Grafana 栈原生协作，你也可以把指标发送到任何兼容 Prometheus 的端点，因此不会被厂商锁定。
> - 通过 ConfigMap 或 Grafana Agent Operator 实施起来都很容易。
>
> ### **缺点**
>
> - 如果你的应用不支持 Prometheus 库，它可能不是最佳方案。

可以看到，这个方法比前面几个有更多优势。而当它与第一种方法配合使用时，你处在抓取并暴露这些指标以支撑应用监控的最佳位置。不过如前所述，每个用例都是独特的，所以你需要判断哪种方法最适合你的应用或服务。

## 关键指标的挑战

在规划指标策略时，你通常会面对三个问题：

1. 指标是否公开可用？
2. 你如何采集这些指标？
3. 你如何基于这些指标告警？

如果你的应用公开了 metrics 端点，你就能轻松摄入并消费这些指标。采集指标的方式取决于你如何、在哪里存储它们——例如存进 TSDB。至于告警，你需要确定哪些用例最相关、以及该通知给谁。举例来说，如果正在发生 503 错误，这应该由平台工程团队还是开发团队来处理？

## 结语

没有恰当的监控与可观测性，你永远不会知道一个应用表现如何，甚至不知道它是否已经宕机。把 APM 实践用于 Kubernetes，会在解决潜在问题、维持集群与应用健康方面带来决定性的差别。

如你在本文中所见，[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 提供多种方式让你在 Kubernetes 集群上落地 APM。它带来的额外可见性与分析能力，可以帮助你提升应用质量，也提升你的 Kubernetes 工作流。

*如果你对托管监控方案感兴趣，可以看看* *[Kubernetes Monitoring in Grafana Cloud](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)**，它面向所有 Grafana Cloud 用户开放，包括我们慷慨的免费套餐用户。如果你还没有 Grafana Cloud 账号，可以* *[今天就注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **先确定「谁的指标」再选工具**：集群指标归平台团队、应用指标归业务团队，两套 data source、两套告警规则。混在一起的结果是告警发错人、故障定位时互相甩锅。
- **七个指标里，请求速率 / 响应时间 / 错误率才是应用健康的核心**，CPU、内存、存储、uptime 是支撑信息。CPU 高不等于服务坏，错误率高才是真的坏——这也是为什么只靠 cAdvisor 类指标做应用监控必然失败。
- **三条路径的选择标准是「你能不能改代码」**：能改代码就埋点（语义最准、成本最低），不能改就 sidecar（但每个 Pod 多一个容器，规模大了资源开销明显），既不想改又不想加容器就让节点上的 Grafana Agent 去抓端点。
- **推荐组合是「代码埋点 + Grafana Agent」**：埋点负责产生 Prometheus 格式的指标，Agent 负责抓取、转发，并顺带把日志与 trace 一起收走，避免为三种信号各维护一套采集链路。
- **动手前先回答三个问题**：端点是否可达、指标存哪里（TSDB 还是远端）、告警发给谁。第三个问题最容易被跳过，却决定了整套监控最后有没有人用。
- 一句话：Kubernetes 不替你看应用，它只保证 Pod 在跑；应用好不好，得由应用自己说出来。
