# 用 Sysdig 监控 Kubernetes

> 原文标题：Monitoring Kubernetes with Sysdig
> 原文链接：https://kubernetes.io/blog/2015/11/monitoring-kubernetes-with-sysdig/
> 发布日期：2015-11-19
> 原文作者：Chris Crane（Sysdig）

---

## 核心要点

- Sysdig 全线产品（开源的 `sysdig` CLI 与商业的 Sysdig Cloud）都能识别 Kubernetes 的层级：namespace、service、replication controller 和 label。
- 开源侧靠 `csysdig -k http://127.0.0.1:8080` 接入 apiserver，同时用标准 API 与 watch API 轮询，直接按 k8s 视图看 CPU / 内存 / 网络 / 磁盘。
- csysdig 支持沿 Kubernetes 层级下钻：service → pod → container → 文件 / 连接 / 进程 / 线程，还带热键，例如 `f` 跟日志、`b` 用 `kubectl` exec 进容器、`x` 删除、`d` describe。
- 单机的开源版看不了分布式集群，Sysdig Cloud 才补上这块：它把物理视角（cluster > minion > pod > container）与逻辑视角（namespace > RC > pod > container）都建模成 groups。
- 关键卖点是零侵入：不需要给 WordPress、Apache 或容器本身做任何埋点或配置，就能按 service 聚合请求数、响应时间与 URL 统计。

## 导读

这篇文章回答的是「Kubernetes 跑起来之后，怎么看清里面发生了什么」。作者是 Sysdig 的 Chris Crane，通篇讲自家产品怎么接进 Kubernetes，但其中关于两种视角的描述值得所有做可观测性的人读一遍：集群管理员关心物理层级（哪台 minion 忙、谁在抢资源），应用开发者关心逻辑层级（哪个 service 慢、它的 pod 散在哪些机器上），而同一批容器可以同时被这两种层级索引。文章给了可复制的命令行、热键表，以及一个把容器指标按 service 聚合的例子。读完你能判断这类「旁路采集 + 元数据关联」的方案在 2015 年解决了什么、没解决什么。

---

Kubernetes 提供了一套完整环境，用来编写可扩展的、基于服务的应用。它替你处理容器分组、服务发现、负载均衡和自愈，你不需要操心这些事。它的设计优雅、可扩展，API 用起来很舒服。

而和任何新的基础设施平台一样，如果你想在生产环境跑 Kubernetes，你总会希望能监控它、排查它。在 Sysdig，我们是 Kubernetes 的忠实粉丝，而且：我们就是来帮你的。

Sysdig 全线产品都对 Kubernetes 提供原生可见性，包括 [sysdig](http://www.sysdig.org/)——我们开源的命令行系统探查工具，以及 [Sysdig Cloud](https://sysdig.com/)——第一个也是当时唯一一个从零开始为容器与微服务设计的监控平台。

在较高层面上，Sysdig 产品能识别整个 Kubernetes 集群层级，包括 **namespace、service、replication controller** 和 **label**。因此，采集到的丰富系统与应用数据，现在都能放在 Kubernetes 基础设施的上下文里查看。这对你意味着什么？一句话：我们认为 Sysdig 可以成为你让 Kubernetes 环境显著更易监控、更易排查的首选工具。

本文我会快速预览开源 sysdig 与 Sysdig Cloud 中的 Kubernetes 可见性，并展示几个有意思的用例。先从开源方案开始。

### 用 csysdig 探查 Kubernetes 集群

用上 sysdig 的 Kubernetes 支持最简单的办法，是启动 csysdig——sysdig 的 ncurses 界面：

```
$ csysdig -k http://127.0.0.1:8080
```

*注意：用 `-k` 参数指定 Kubernetes API server 的地址，sysdig 就会轮询所有相关信息，同时利用标准 API 和 watch API。*

现在 csysdig 跑起来了，按 F2 打开视图面板，你会注意到多了一批新视图。**k8s Namespaces** 视图可以看 namespace 列表，并观察它们在这台机器上各自占用的 CPU、内存、网络和磁盘资源：

![](https://2.bp.blogspot.com/-9kXfpo76r0k/Vkz8AkpctEI/AAAAAAAAAss/yvf9oc759Wg/s1600/sisdig%2B6.png)

类似地，可以选择 **k8s Services** 按 service 查看同样的信息：

![](https://2.bp.blogspot.com/-Ya1W3Z_ETcs/Vkz8AN3XtfI/AAAAAAAAAs8/HNv_TvHpfHU/s1600/sisdig%2B2.png)

或者选 **k8s Controllers** 查看 replication controller：

![](https://3.bp.blogspot.com/-gGkgXRC5P6g/Vkz8A1RVyAI/AAAAAAAAAtQ/SFlHQeNrDjQ/s1600/sysdig%2B1.png)

或者选 **k8s Pods**，看这台机器上运行的 pod 列表及它们的资源占用：

![](https://3.bp.blogspot.com/-PrDfWzi9F3c/Vkz8H6rPlII/AAAAAAAAAtc/f46tE6EKvoo/s1600/sisdig%2B7.png)

### 基于下钻的导航

csysdig 有个很酷的功能叫下钻（drill down）：只要选中一个元素、按下回车——砰——你就进到它内部了。下钻同样理解 Kubernetes 的层级，这意味着我可以从一个 service 出发，拿到它的 pod 列表，看某个 pod 里跑着哪些容器，再进到某个容器里探查文件、网络连接、进程甚至线程。看下面的视频。

![](https://1.bp.blogspot.com/-lQ-P2gLywlY/Vkz9MOoTgGI/AAAAAAAAAtk/UB6pW7sUbQA/s1600/image09.gif)

### Actions！

关于 csysdig 还有一点。正如[最近公布的](https://sysdig.com/csysdigs-hotkeys-turning-csysdig-into-a-control-panel-for-processes-connections-and-containers/)，csysdig 还提供「控制面板」式的功能：可以用热键基于当前选中的元素执行命令行。所以我们也确保给 Kubernetes 视图配上一批有用的热键。例如，按 `x` 可以删除一个 namespace 或 service，按 `d` 可以对它们做 describe。

不过我最喜欢的热键是 `f`——跟随某个 pod 生成的日志；以及 `b`——它借助 `kubectl` exec 给你一个 pod 内的 shell。被带进你正在观察的那个 pod 的 bash 提示符，真的很有用，说实话，有点神奇。:-)

以上就是 sysdig 中 Kubernetes 支持的快速预览。但要注意，这些功能都只针对单台机器。如果你想监控一个分布式的 Kubernetes 集群呢？这就该 Sysdig Cloud 出场了。

### 用 Sysdig Cloud 监控 Kubernetes

先快速回顾一下 Kubernetes 的架构。从物理/基础设施的角度看，一个 Kubernetes 集群由一群 **minion** 机器组成，由一台 **master** 机器统管。master 的任务包括在 minion 之间编排容器、记录状态，以及通过 REST API 和 UI 对外提供集群控制能力。

另一方面，从逻辑/应用的角度看，Kubernetes 集群按下图所示的层级组织：

![](https://1.bp.blogspot.com/-p_x0bLRdFJo/Vkz8IPR5q4I/AAAAAAAAAtg/D9UU2MfPmcI/s1600/sisdig%2B4.png)

- 所有容器都跑在 **pod** 里。一个 pod 可以只承载单个容器，也可以承载多个协作的容器；后一种情况下，pod 内的容器保证落在同一台机器上，并且可以共享资源。
- pod 通常位于 **service** 之后，由 service 负责流量均衡，并把这一组 pod 暴露为一个可发现的 IP 地址/端口。
- service 由 **replication controller**（「RC」）做水平扩展，RC 按需为每个 service 创建/销毁 pod。
- **namespace** 是可以包含一个或多个 service 的虚拟集群。

所以要说明白：多个 service、甚至多个 namespace，可以散布在同一套物理基础设施上。

在和数百位 Kubernetes 用户聊过之后，看起来典型的集群管理员往往喜欢从物理视角看问题，而服务/应用开发者则更愿意从逻辑视角看问题。

考虑到这两类用例，Sysdig Cloud 对 Kubernetes 的支持是这样工作的：

- 通过自动连接 Kubernetes 集群的 API Server 并查询 API（常规 API 与 watch API 都用），Sysdig Cloud 能推断出你微服务应用的物理结构与逻辑结构。
- 此外，我们会透明地提取 label 这类重要元数据。
- 这些信息与我们正在申请专利的 ContainerVision 技术结合，使得无需对容器或应用做任何埋点，就能探查容器内运行的应用。
  基于这一点，Sysdig Cloud 既能从**以基础设施为中心**的视角、也能从**以应用为中心**的视角提供丰富的可见性与上下文。两头的好处都拿到了！来看看实际长什么样。

Sysdig Cloud 的核心功能之一是 groups，它让你为应用和基础设施定义元数据的层级。应用合适的 groups 后，你可以按物理层级（例如 physical cluster > minion machine > pod > container）或按逻辑微服务层级（例如 namespace > replication controller > pod > container——就像下面这个例子）来探查容器。

下图把两种视角并排放在一起，注意它们的叶子节点都是同一批容器：

{{< figure src="/images/posts/kubernetes/040-monitoring-kubernetes-with-sysdig/01-compare.svg" caption="同一套集群的两种索引方式：物理层级回答「哪台机器、谁在抢资源」，逻辑层级回答「哪个 service 慢、pod 散在哪」，Sysdig Cloud 的 groups 让二者指向同一批容器。" >}}

如果你关心的是底层物理资源的利用率——比如找出 noisy neighbor——那物理层级很合适。但如果你想探查应用和微服务的性能，逻辑层级通常是最好的起点。

举个例子：这里你能看到我们 WordPress service 的整体性能：

![](https://4.bp.blogspot.com/-QAsedrM2UxI/Vkz8Aas-26I/AAAAAAAAAtM/9B7Z33vUQrg/s1600/sisdig%2B3.png)

请记住，实现这个 service 的 pod 散落在多台机器上，但我们仍然可以把该 service 的请求数、响应时间和 URL 统计聚合在一起。而且别忘了：这不需要对 wordpress、apache 或底层容器做任何配置或埋点！

从这个视图出发，我可以很方便地为这些 service 级指标创建告警，也可以随时下钻到任意单个容器做深度探查——一直到进程级——包括回看历史数据！

### 可视化你的 Kubernetes 服务

我们也在 Sysdig Cloud 著名的拓扑视图中加入了 Kubernetes 感知能力，物理层与逻辑层都支持。

![](https://2.bp.blogspot.com/-2is-UJatmPk/Vk0AtdfvYvI/AAAAAAAAAt0/9SEsl2LCpYI/s1600/image02.gif)

![](https://2.bp.blogspot.com/-hGQtaIV9XTA/Vk0RnwtlcGI/AAAAAAAAAuM/7ndiyAWpSvU/s1600/image08.gif)

下面两张图展示的是完全相同的基础设施与服务。第一张画的是物理层级，一个 master 节点加三个 minion 节点；第二张把容器按 namespace、service 和 pod 分组，同时把容器的物理位置抽象掉。

第二张（面向服务的）视图自然、直观得多，这一点大概是自明的。应用的结构和各类依赖立刻清晰可见。各个微服务之间的交互关系变得一目了然——尽管这些微服务在我们的机器集群里是混杂在一起的！

### 结论

我很有信心地说，我们在这里交付的东西代表着对 Kubernetes 环境可见性的一次巨大跃升，不会让你失望。我也希望它能成为一个有用的工具，让你在生产环境用 Kubernetes 时多一份安心。谢谢，祝你挖得开心！

*你可以在 [github](https://github.com/draios/sysdig) 和 [sysdig.org](http://sysdig.org/) 上找到开源 sysdig，也可以在 [sysdig.com](http://sysdig.com/) 注册 Sysdig Cloud 的免费试用。*

*想看看现场演示、见见项目背后的一些人，本周四来参加我们在旧金山举办的 [Kubernetes and Sysdig Meetup](http://www.meetup.com/Bay-Area-Kubernetes-Meetup/events/226574438/)。*

> 💡 **译注**：文中反复强调的「无需埋点」（ContainerVision）之所以在当时是个卖点，是因为 2015 年的监控几乎都靠应用内库或 agent 埋点；而容器把进程、文件系统、网络命名空间隔离之后，宿主机上仍然能看到这些命名空间里的系统调用。这类方案在宿主机层面抓 syscall 还原成请求与连接，再靠 apiserver 拿到的 namespace / service / label 元数据做关联——代价是必须拿到宿主机权限且与内核版本强耦合，这也是后来 eBPF 兴起的原因。

## 总结

- 监控 Kubernetes 的难点不在采集，而在「把采集到的数据挂到正确的层级上」：namespace、service、RC、label 这四个维度决定了指标能不能按业务聚合。
- 开源 csysdig 适合单机排查：`-k` 指向 apiserver，F2 切到 k8s 视图，用 `f` / `b` / `x` / `d` 热键直接从「看到」跳到「操作」。
- 集群级监控必须同时支持两种视角：物理层级定位资源争抢，逻辑层级定位服务性能，二者指向同一批容器。
- 「零埋点」是有代价的：宿主机权限、内核与运行时兼容性、以及跨机器聚合需要额外的中心化组件，不是白拿的。
- 下钻链路值得借鉴：从 service 到 pod 到 container 再到进程，每一步都靠 Kubernetes 元数据补上下文——这正是后来「资源属性（Resource attributes）」思路的雏形。
