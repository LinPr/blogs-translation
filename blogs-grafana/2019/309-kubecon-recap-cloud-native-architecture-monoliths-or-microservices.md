# 【KubeCon 回顾】云原生架构：单体还是微服务？

> 原文标题：\[KubeCon Recap\] Cloud Native Architecture: Monoliths or Microservices?
> 原文链接：https://grafana.com/blog/kubecon-recap-cloud-native-architecture-monoliths-or-microservices/
> 发布日期：2019-12-04

---

## 核心要点

- Grafana Labs 的 Edward Welch 与 Goutham Veeramachaneni 在 KubeCon + CloudNativeCon 上提出 "monomicrolith"：把一组微服务模块装进**单个二进制**，按需加载。
- 单体的真正瓶颈不是代码量，而是组织：业务单元（销售、市场、培训）各自提需求，最终撞上 Conway 定律，发布一次就回滚一次。
- 微服务也不是终点：Monzo 同时跑着 1500+ 个微服务，而 Cortex 只用七到八个就已经"可控"。
- Loki 和 Cortex 都用 `target=` 参数决定本次启动加载哪些模块，默认 `All` 加载全部模块。
- 单个进程内模块之间用 gRPC 通过 localhost 互相调用，改成多进程多机部署时同一套 RPC 代码不带改的。
- 代价是两处：自调 gRPC 并非最高效的进程内通信；"airplane mode" 的文件存储实现只适合测试调试，生产要换 S3、Cassandra 这类共享存储。

## 导读

这篇文章回答的是一个被吵了很多年的问题：云原生应用到底该做成单体还是微服务。两位讲者的答案是"都不纯粹"——用单个二进制打包一组按伸缩边界切开的模块，本地一条命令就能跑起来，规模上来后又可以摇身变成分布式的微服务。读完你会看到一条从单体到微服务的完整失败路径（团队冲突、发布回滚、1500 个服务排障），也会看到 monomicrolith 靠什么把两条路径的好处拼在一起：模块化代码、单二进制、gRPC 通信、monorepo。这不是空洞的方法论，Cortex 和 Loki 就是按这个思路重写的。

---

微服务自 2015 年被提出以来一直越来越流行。但它们给开发者和用户都带来了挑战：复杂的配置与部署，常常让开发者怀念单体应用那种简单直接。

在上个月的 KubeCon + CloudNativeCon 上，Grafana Labs 的软件工程师 Goutham Veeramachaneni（同时也是开源项目 Prometheus、Loki 和 Cortex 的 maintainer）与 Edward Welch（Loki tech lead，同样参与 Cortex）提出了一个方案：一半单体，一半微服务。他们把它叫作 monomicrolith，"我们几分钟前刚刚给它注册了商标"，Welch 在演讲开场时这样开玩笑。

## 单体的历史

为了说明为什么单体是"史上最伟大的东西"，Welch 举了一个例子：启动一家遛狗服务，把网站和后端放在同一个 repo 里，先做一个基本的概念验证。"我们就沿着这条路继续做我们的单体，就像绝大多数应用的起点那样，"他说，"开发单个应用很省事。"

部署这套站点也很简单：放到一台带 SQL 数据库的服务器上，然后把 Pingdom 和 Nagios 指过去。监控和升级同样直接，因为当时根本不用考虑高可用。

然而随着业务增长——在他们的例子里，业务从遛狗扩展到遛羊驼、耍蛇——系统变得越来越复杂。单体把所有东西留在一个 repo 里，但当更多人同时开始改同一批文件，冲突就来了。Ansible 能撑起部署规模，但很难维护，因为不是每个人都会更新 playbook，也不是每个人都会把它跑完——最后一地鸡毛，只剩排障。

"我们不得不在负载均衡器上开 sticky session 才能勉强并行扩展，因为我们的应用压根不是按无状态设计的，"Welch 补充道。

本质上，它成了 [Conway 定律](http://www.melconway.com/Home/Conways_Law.html)的牺牲品。计算机科学家 Mel Conway 在 1967 年提出："任何设计系统的组织（这里的'系统'取广义）都会产出一种设计，其结构是该组织沟通结构的一份拷贝。"

也就是说，当组织开始增加业务单元——销售、市场、培训——每个单元都在向软件索取不同的能力。"界线变得越来越模糊，"Welch 解释，"应用越做越大，我们真的顶不住了。"

> 💡 **译注**：Conway 定律在这里不是一句俏皮话，而是解释"单体必然腐化"的机理：代码的模块边界如果与团队边界不一致，每次跨团队需求都会在同一个文件里拧一次麻花，冲突成本随人数平方增长。反过来说，微服务之所以"能治"这个问题，正是因为它强行让服务边界等于团队边界——代价是运维复杂度从代码搬到了基础设施上。

## 微服务的可伸缩性

为了满足这些新需求，那家假想中的遛狗服务决定转向微服务，此时 Veeramachaneni 登场，带着唯一的目标去落地：规模。

"我们增加了上百万用户，单个单体追不上这个量级。我们融了一堆钱，好买更多更大的实例，"他解释道，并补充说增长影响的不只是吞吐量，还有组织——单一代码库跟不上组织的节奏。"我们想做到每周发布，于是周一发了版，到周三耍蛇的人就耍不动蛇了，只能回滚。每个人都想把自己的功能塞进去，没人愿意去测，然后所有人都在怪别人。局面已经彻底无法维持。"

于是 Veeramachaneni 介入，把架构按团队拆成一个个独立的微服务。他模仿 Oprah Winfrey 的口气说："你也有一个微服务！你也有一个微服务！"

这确实让每个人待在了自己的车道里，但很快微服务就太多了。他翻出 Monzo 后端与平台工程师 Suhail Patel 的[一条推文](https://twitter.com/suhailpatel/status/1196171275871412224)，上面显示有超过 1500 个微服务在同时运行，Veeramachaneni 说这"疯狂又漂亮"。

但在现实中，这完全可以多到失控。

Veeramachaneni 刚加入 Grafana Labs 时，在做托管版 [Prometheus](/oss/prometheus/?pg=kubecon-recap-cloud-native-architecture-monoliths-or-microservices&plcmt=in-text) 的 CNCF 项目 Cortex，它用了大约七到八个微服务——一个可控得多的数量。

一开始它只是 run-make-test 的场景，后来长成了用 Minikube 跑 Kubernetes、每个应用带一个 Up 查询的样子。很快查询开始变慢、信息量爆炸，让人越来越想回到"所有日志都在一处"的单体。

就在他越来越沮丧的时候，他看到了 [Segment 的一篇博客](https://segment.com/blog/goodbye-microservices/)，标题是《Goodbye Microservices: From 100s of problem children to 1 superstar》。

"我当时就想，对，这就说得通了，"他说，"然后我注意到 Monomicrolith（或者 Micromonolith）开始出现。我认为这类应用就是未来。"

{{< figure src="/images/posts/grafana/309-kubecon-recap-cloud-native-architecture-monoliths-or-microservices/01-evolution.svg" caption="讲者给出的三段式路径：单体因组织膨胀而崩，微服务因数量爆炸而难以排障，monomicrolith 把模块切分留在代码里、把部署形态交给启动参数。" >}}

## 什么是 Monomicrolith？

"monomicrolith 是一个由微服务构成的单二进制单体，"Veeramachaneni 这样定义，并拿 CNCF 项目 Thanos 举例：一个单二进制系统，和 Prometheus 相似但取舍不同。

他把 Prometheus 分别放进三个集群，然后加一个 querier 服务去跟 sidecar 和各台 Prometheus 对话。接着为了做长期存储，加一层对象存储把 block 上传上去——最后再加 compactor 层，把 block 合并得更大。

"我特别喜欢的一点是它带来的是增量价值，"Veeramachaneni 说，"你可以从一个你完全理解的极简部署开始，然后加一个组件，就能拼出复杂得多的架构。"这也让排障更容易，因为它是从地上一层层长起来的："你先获得信心，再走向更复杂的形态，这很棒。"

他们对 Loki 也做了同样的事：先只是单二进制，然后回头把 Cortex 重新架构得一样简单——在本地以单实例、单进程运行，不需要 Kubernetes。之后再推到 dev 环境里更大的 Kubernetes 集群上去做规模化测试。

这种"作为 monomicrolith 渐进扩容"的策略不只适用于 Cortex、Thanos 和 Loki，也能用在 Jaeger 和 Elastic 上。"这些都是非常好的应用，获得了惊人的采用率，正因为它们是 monomicrolith，"他说。

## 如何构建一个 Monomicrolith

### 模块（Modules）

为了讲清优势，Welch 退后一步，从更高的视角看是什么核心组件让这些功能成为可能——他找到的第一件事是模块化代码库，一个从 60 年代就存在的软件概念。

"写一个模块化的应用本身不难，难的是知道模块化的线该画在哪，"他说，"在水平计算的世界里，我认为一条合理的思路是：围绕你的应用如何伸缩来划分模块。"

例如 Cortex 和 Loki，模块是围绕读路径和写路径划分的，这样它们就能各自在自己的边界上独立伸缩。

### 单二进制（Single Binary）

既然 monomicrolith 是一个可以水平扩容的单二进制应用，它自然就有吸引力。"这条路取得了巨大的成功，因为它的准入门槛极低，但它还有很多别的好处，"Welch 解释，"我们能在自己的编辑器里带着 debugger 在本地跑整个应用。"

做法是把所有模块编进同一个可执行文件，用一条命令 `./cortex` 就能启动。为达成这一点，使用一个可组合的 config 对象（该对象应当能映射到一份 config 文件）：

每个模块自己的配置——比如 querier、ingester 和 storage——可以留在各自模块内部，再被拉进组合后的 config 对象，从而用单个文件跑起 `./cortex`，整体上简化了流程。

等到需要扩容时，同一个二进制可以通过命令行参数配置成只加载应用的特定模块，它就只以整体应用中某一部分的身份运行。

Loki 和 Cortex 都用 `target=` 参数来配置这个二进制的运行时行为。

{{< figure src="/images/posts/grafana/309-kubecon-recap-cloud-native-architecture-monoliths-or-microservices/02-target-modules.svg" caption="同一份二进制靠 `target=` 选模块：默认 `All` 拉起全部模块，也可以只加载 querier 或 ingester，让它在集群里只承担一个角色。" >}}

想看在 Loki 内部具体怎么工作，可以读 `loki` 包里的 [loki.go](https://github.com/grafana/loki/blob/v1.0.0/pkg/loki/loki.go) 和 [modules.go](https://github.com/grafana/loki/blob/v1.0.0/pkg/loki/modules.go)。`target` 的值决定加载哪些模块，默认的 `All` 会加载并启动所有模块。

### 通信（Communication）

让"单进程"与"微服务"之间可以互相转换的，是 gRPC——一个高性能的开源通用 RPC 框架。"当我们注册 handler 时，各个 handler 的路径本质上是分开的，尽管它们被加载在同一个 server 和 localhost 上。所以当这个进程作为单二进制运行时，它实际上是在 localhost 上对自己发起 gRPC 调用，"Welch 解释。而当同一个二进制带上参数、只加载特定模块时，同一套 gRPC 基础设施让各组件可以继续在独立进程、独立机器上通信。

单二进制用 gRPC 调用自己可能不是最高效的做法，但它换来了易用性和简单的调试——而且它能在他所说的"airplane mode"下运行，也就是没有网络访问也能跑。"如果你依赖某个 API 或第三方服务，就用接口把它抽象出来，然后写一个简单实现——写文件系统，或者产出你可以配置的数据——因为这会大幅加快你开发应用的速度，"Welch 说。此外，当你触到单二进制的扩容上限时，用同一个二进制、同一份 config 文件转成微服务也很容易。

> 💡 **译注**：这里的巧妙之处在于"部署形态"和"调用方式"被解耦了。gRPC 的 client/server 两端都由接口描述约束，所以进程内自调用和跨机调用走的是同一条代码路径——`localhost:9095` 上的 querier 与 `10.0.3.7:9095` 上的 querier 对调用方没有区别。很多项目做不到这一点，是因为它们把"函数直接调用"和"网络调用"写成了两套代码，一旦要拆服务就得重写调用点。

### Monorepo

另一个他承认可能偏个人观点的优势是 monorepo：Loki、Cortex、Thanos 都把东西塞进同一个 repo。"把代码留在同一个代码库里、把重构代码库所需的成本压到最低，这对一致性和打 tag 是很大的优势，"Welch 总结，"我看不出把它们拆成多个 repo 有什么好处。"

## 其他考量

必须承认，这种做法仍有一些限制。尤其是 Cortex 对"airplane mode"版本的文件存储支持非常有限，那个实现很简单，只为基本的测试/调试而存在。"更好的做法是指向共享的云存储或 Cassandra、Dynamo、S3、Bigtable 这类本地存储，把你的存储接口抽象掉，"他说。

但总体上，回报是值得的。"你在性能上会有一些这边或那边的取舍，但它给你的是大得多的灵活性，"Welch 说。

"这让开发过程变得极其简单，让采用过程变成渐进的，"Veeramachaneni 补充，"等我们真的把 Cortex 从微服务世界搬回 monomicrolith 世界之后，博客文章、采用量、用户数，所有东西都猛涨——当你把开发和采用体验做得无比顺滑时，差别真的很大。"

## 总结

- **问题不在单体本身，而在组织与代码的错位**：单体拖垮项目的典型症状是同文件冲突、发布回滚、sticky session 兜底，这些都是 Conway 定律的直接后果。
- **微服务只是把复杂度挪了位置**：Cortex 用七八个服务就到了"可控"上限，Monzo 的 1500+ 是另一个极端；服务数量本身就是运维与排障成本。
- **monomicrolith 的抓手是 `target=`**：同一份二进制既能 `./cortex` 单进程跑全栈，也能在集群里只承担一个角色，部署形态不用改代码。
- **gRPC 自调用是"可转换性"的地基**：进程内 localhost 调用与跨机调用共用一套 handler，所以拆分服务是一次配置变更，而不是一次重构。
- **适用边界**：文件存储版只适合本地测试与调试，生产必须接 S3/Cassandra 等共享存储；monorepo 与自调 gRPC 的性能开销属于可接受的取舍。
- 一句话：先从一个你能完全理解的单二进制开始，把模块边界画在伸缩边界上，等真的撑不住了再拆。
