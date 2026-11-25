# 用 Grafana、Apache Kafka 与 Strimzi 在 Kubernetes 上实时监控 F1 遥测数据

> 原文标题：Real-time monitoring of Formula 1 telemetry data on Kubernetes with Grafana, Apache Kafka, and Strimzi
> 原文链接：https://grafana.com/blog/real-time-monitoring-of-formula-1-telemetry-data-on-kubernetes-with-grafana-apache-kafka-and-strimzi/
> 发布日期：2021-02-03
> 原文作者：Paolo Patierno

---

## 核心要点

- 一套「UDP 采集 → Kafka 缓冲 → InfluxDB 存储 → Grafana 展示」的链路就能承载 F1 级别的遥测流：只有最前端的采集程序跑在游戏机上，Kafka、第二个 Camel 应用与 InfluxDB 部分都在 Kubernetes 里。
- Kafka 之所以是必需的：遥测包由赛车持续高速推来，需要低延迟、高吞吐且可持久化的入口，裸机部署 Kafka 已经麻烦，Kubernetes 上更难，Strimzi 用 operator 模式把它变成声明式资源。
- 原始字节的解码靠自研的 Java `formula1-telemetry` 库完成，它把 F1 2020 游戏的 UDP 包还原成车手、车况、圈速的领域模型，供链路上其他环节直接消费。
- 写入侧用 Apache Camel 起多条 route，把 UDP 数据拆成三类 Kafka topic：未加工原始包、聚合后的车手数据、比赛事件（测速点、最快圈）。
- 展示侧只做了一件事：用 InfluxDB 作为 Grafana 数据源，把 Kafka 里的数据转成时序，一块仪表盘同时对比所有车手的速度、油门、刹车、G 力、轮胎与损伤。

## 导读

这篇文章回答的是「怎么把一条高吞吐的实时遥测流从设备一路接到工程师的仪表盘上」。作者用 F1 2020 游戏模拟真实遥测数据，把采集、缓冲、存储、可视化四层各用一个开源件填满，除最前端的采集程序外都跑在 Kubernetes 里。结论是这套组合不需要专用时序数据库协议、也不需要自研中间件：Kafka 负责削峰与持久化，InfluxDB 负责压成时序，Grafana 负责把多车手数据摆在一起比对。读完你能拿到一条可直接复用的实时监控参考架构，以及「Kafka topic 怎么按消费用途切分」「为什么仪表盘的价值在并排对比而不是单看一条曲线」这两个实操判断。

---

数据流对实时洞察和尽可能快地响应事件很重要。它的应用范围很广，从银行交易、网站点击分析，到 IoT 设备与赛车运动。

最后一个例子是很有意思的用例。想想 F1 赛道：练习赛和排位赛期间，每辆赛车都会发出大量遥测数据，工程师分析这些数据来改进赛车性能，并给试图赢下比赛的车手提供关键提示。

本文将描述如何搭一套技术栈来监控 F1 遥测数据——从数据摄入一直到在工程师仪表盘上展示——并且一切都跑在云原生环境里。

## 获取遥测数据

当然，真实 F1 数据不容易拿到，所以最好的办法是模拟。

这里用 Codemasters 出的 F1 2020 游戏，它允许在比赛过程中通过 UDP 发布所有可用遥测数据（比如从 Microsoft Xbox 上发出）；所有可能的包格式说明都可以在网上免费拿到，所以可以像我一样解码它们——我为此用 Java 开发了 [formula1-telemetry](https://github.com/ppatierno/formula1-telemetry) 库。

这个库包含解码每个 UDP 包原始字节的逻辑，并提供一个更高层的模型，包含车手、车况、圈速等全部信息。这些数据可以很容易地被栈里的其他部分消费。

## 基于 Kubernetes 的摄入平台

第一步是把遥测数据摄入一个能提供低延迟、高吞吐和持久化存储的系统。理想答案是 [Apache Kafka](https://kafka.apache.org/)，但运行 Apache Kafka 在裸机上通常就不容易，在 [Kubernetes](https://kubernetes.io/) 上更难——而我们为了得到混合部署、云原生的方案，恰恰需要 Kubernetes。幸运的是，[Strimzi](https://strimzi.io/) 项目让这件事变得非常容易！

Strimzi 是一个开源 [CNCF sandbox](https://www.cncf.io/sandbox-projects/) 项目，在部署和管理 Apache Kafka 集群及其相关生态时提供 Kubernetes 原生的体验。借助 Kubernetes 自身为可扩展性提供的 Custom Resource Definition 机制，Strimzi 提供了一批新的自定义资源，用来描述 Apache Kafka 集群、创建 topic 和用户等等。它用 operator 模式实现这一点，从安装到升级都替你照看集群。

你可以用声明式的方式，通过一个 Kafka 资源轻松定义 broker 数量、存储类型、broker 与 listener 的配置、指标暴露方式（用 Prometheus 和 Grafana）等等。Strimzi operator 会监听这些自定义资源，把变更反映成一组 StatefulSet、Service、PersistentVolumeClaim 以及运行 Apache Kafka 集群所需的其他 Kubernetes 原生资源。

关于 Strimzi 工作方式的更多信息可以在官网和[文档](https://strimzi.io/documentation/)里找到；你也可以在[博客](https://strimzi.io/blog/)里找到有意思的文章和用例。

> 💡 **译注**：这里的关键不是「Kafka 能跑在 Kubernetes 上」，而是「Kafka 集群本身变成了一个可以被 Git 管理的对象」。手写 StatefulSet 加 PVC 的时代，改一个 broker 配置要同时协调镜像、启动脚本、证书和滚动顺序；operator 把这些都收进 CRD，升级与扩缩容变成改一行 YAML 后等它收敛。代价是把集群的生命周期托付给 operator 的版本，所以 Strimzi 升级要先看它的兼容矩阵。

## 摄入遥测数据

为了把 UDP 暴露的数据送进跑在 Kubernetes 上的 Apache Kafka，这里用了一个基于 [Apache Camel](https://camel.apache.org/) 的应用。Apache Camel 是一个开源集成框架，让你能快速、容易地集成各种消费或生产数据的系统。

在这个具体用例里，应用实现了多条 Camel route，从 UDP 接收数据并分发到不同的 Apache Kafka topic，分别包含：

- 解码后的原始包，不做额外处理
- 聚合后的车手数据，带上车况、遥测、运动与圈速的全部对应信息
- 比赛事件，比如测速点（speed trap）和最快圈

当然，这个应用运行在本地，也就是能通过 F1 2020 游戏拿到模拟数据的那台机器上。

遥测数据被摄入运行在 Kubernetes 集群里的 Apache Kafka 之后，就可以用 [InfluxDB](https://www.influxdata.com/) 作为 Grafana 的数据源，把它当作时序数据来监控了。

为此用了另一个基于 Apache Camel 的应用，这次它和 Apache Kafka 集群一起跑在 Kubernetes 上，负责从 topic 取数据并写入 InfluxDB 数据库。

> 💡 **译注**：为什么中间要插一个 Kafka，而不是让 Camel 直接把 UDP 写进 InfluxDB？因为遥测是**突发式**的：一段直道没多少数据，进弯瞬间包速率会陡增。Kafka 在这里是天然的缓冲层和重放盘——写库的程序慢一拍不会丢包，仪表盘改需求时还能回放同一场比赛。这也是「实时链路里为什么总有一个 topic 层」的通用答案：把生产者与消费者的节奏解耦，容忍下游短时抖动。

## 遥测监控仪表盘

到这里，用 Grafana 展示摄入的遥测数据就非常简单了。用 InfluxDB 作为时序数据库相当合适，它只是 Grafana 可以使用的[众多数据源](/grafana/plugins?type=datasource&pg=real-time-monitoring-of-formula-1-telemetry-data-on-kubernetes-with-grafana-apache-kafka-and-strimzi&plcmt=in-text)之一。

一块仪表盘有多个 panel，把数据按所有车手绘出来，以便实时对比。telemetry 区展示速度和引擎转速，以及与油门、刹车的相关性。

motion panel 提供 G 力信息，包括纵向和横向。纵向 G 力可以与油门、刹车曲线关联来看，显示车手在加速和减速时承受的是什么性质的力。横向 G 力在赛车过弯时更有意思，或者当赛车在比赛中因为事故被另一辆车撞到的时候。

说到事故，车况 panel 展示赛车前后翼的损伤；油箱里的燃油也在这个区里显示。

这块仪表盘展示比赛中发生的主要事件；例如车手在赛道上达到的最高速度以及最快圈。

上一块仪表盘非常适合跨车手展示和对比数据。也可以专门做一块仪表盘，通过 dashboard variable 选择某一位车手，展示他的主要遥测数据。

顶部提供一些 stat panel，显示圈速、距离以及车手在比赛中的位置。

底部有一些图表，每张图都不只展示一种遥测数据。例如，把油门和刹车关联起来看很有意思，速度和引擎每分钟转速也是。这里显示的其他有用信息包括刹车温度、方向盘位置，以及车手当前使用的挡位。

最后一节展示轮胎信息，包括配方（compound）、年龄、磨损（同时用 gauge 和图表）、胎面温度以及损伤。

用一个游标在三块 panel 上高亮并移动，就能很容易地从上述所有角度看出赛车的行为。这块仪表盘为遥测工程师提供了重要洞察，让他理解赛车哪里还能改进，以及车手在哪一段赛道上损失了时间。

{{< figure src="/images/posts/grafana/588-real-time-monitoring-of-formula-1-telemetry-data-on-kubernetes-with-grafana-apache-kafka-and-strimzi/01-pipeline.svg" caption="F1 遥测数据的端到端链路：游戏经 UDP 发出原始包，本机 Camel 应用解码并按用途分主题，Kubernetes 内的 Kafka 做缓冲，第二个 Camel 应用消费并写入 InfluxDB，最后由 Grafana 查询展示。" >}}

## 结论

以模拟的 F1 遥测数据为例，可以看到不同技术如何被串起来，从数据捕获到解读，构建一条复杂的实时分析流水线。你可以在这个[短视频](https://www.youtube.com/watch?v=Re9LOAYZi2A)里看到整套东西跑起来；如果想了解更多，欢迎在 2 月 19 日的 [DevConf.CZ](http://DevConf.CZ) 上，和我的同事 Tom Cooper 一起参加[「Formula 1 telemetry processing using Kafka Streams」](https://devconfcz2021.sched.com/event/gmKr/formula-1-telemetry-processing-using-kafka-streams)这个 session。

很酷的一点是，这套方案几乎每一部分都是开源的。当然，你需要一份游戏和一台能玩的主机。除此之外，Grafana、InfluxDB 和 Strimzi 都是开源的，而且我开发的所有组件都放在一个 [GitHub 仓库](https://github.com/ppatierno/formula1-telemetry-kafka)里：动手自己跑起来所需的全部说明、配置和仪表盘都在里面！

最后要感谢我 8 岁的儿子，他提供了本文使用的数据！让他替我打游戏，我并没有费太多劲。:-)

---

## 总结

- **分层而不是堆叠**：采集、缓冲、存储、展示四层各自只解决一个问题，任何一层换实现都不影响其余三层；Camel route 是这层边界上的胶水。
- **Kafka 的位置决定了一切**：它既是削峰缓冲，也是重放盘。把它放在 UDP 与 InfluxDB 之间，才让「下游慢一拍不丢包」和「赛后回放同一场比赛」同时成立。
- **topic 按消费用途切分**：原始包、聚合车手数据、比赛事件三类分开，消费者各取所需，不必在读取端再做一次分拣。
- **Strimzi 的收益是运维模型而不是性能**：Kafka 集群变成声明式资源，扩缩容与升级走 Kubernetes 的收敛逻辑，代价是绑定 operator 版本的升级节奏。
- **仪表盘的价值在并排对比**：多车手同图、游标联动、把油门/刹车与 G 力摆在一起，才能回答「这一圈时间丢在哪里」，单条曲线给不出这个答案。
