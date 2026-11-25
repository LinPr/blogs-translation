# CNCF 将托管 NATS

> 原文标题：CNCF to host NATS
> 原文链接：https://www.cncf.io/blog/2018/03/15/cncf-to-host-nats/
> 发布日期：2018-03-15
> 原文作者：Kristen Evans

---

## 核心要点

- 2018 年 3 月 15 日，CNCF 技术监督委员会（TOC）投票决定接纳 NATS 为**孵化级（incubation）**托管项目，与 Kubernetes、Prometheus、OpenTracing、Fluentd、Linkerd、gRPC、CoreDNS、containerd、rkt、CNI、Envoy、Jaeger、Notary、TUF、Rook、Vitess 并列。
- NATS 是一套已有七年历史的开源消息技术，实现 pub/sub、request/reply 与 distributed queue 三种通信模式，核心信条是简单、性能、可扩展与安全。
- 架构是 client-server：server 可组成集群、对外表现为单一实体，客户端连到集群交换封装在消息里的数据；持久化与「离线补消息」由基于日志的 NATS Streaming 提供，订阅者可以回放历史消息。
- 接纳时的社区规模：44 位贡献者、3,820 个 GitHub star、20 个 release、1,356 次提交、415 个 fork；Synadia 团队维护 Go 写的 NATS Server、NATS Streaming，以及 Go、Python、Ruby、Node.js、Elixir、Java、NGINX、C、C# 客户端。
- NATS 与 Kubernetes、Prometheus、gRPC、Fluentd、Linkerd、containerd 等 CNCF 项目在生产中大量搭配使用；托管服务 NATS Cloud 已下线，由 Synadia 的 NGS 取代。

## 导读

这是一篇项目接纳公告，回答的问题是「NATS 凭什么进 CNCF、它到底解决什么问题」。结论有两层：一是定位——NATS 不是又一个带复杂 broker 语义的消息中间件，而是把「进程间通信」压到极简协议上的基础设施，简单到可以当分布式应用的「中枢神经系统」；二是它填的空白——CNCF 当时缺一个成熟的云原生消息方案，而 NATS 已有七年积累、客户端覆盖十几种语言，并且和 Kubernetes、Prometheus、gRPC、containerd 天然共存。读完你能拿到 NATS 的通信模式、集群形态与 Streaming 的分工，以及 2018 年初那份社区指标。

---

今天，[云原生计算基金会](https://www.cncf.io/)（CNCF）[技术监督委员会](https://www.cncf.io/people/technical-oversight-committee/)（TOC）投票决定接纳 NATS 为孵化级托管项目，与 Kubernetes、Prometheus、OpenTracing、Fluentd、Linkerd、gRPC、CoreDNS、containerd、rkt、CNI、Envoy、Jaeger、Notary、TUF、Rook 和 Vitess 并列。

[NATS](https://nats.io) 从设计之初就以云原生为目标，是一套已有七年历史的成熟开源消息技术，实现了 publish/subscribe、request/reply 与 distributed queue 三种模式，为进程间通信（IPC）提供高性能且安全的方式。简单、性能、可扩展与安全是 NATS 的核心信条。

项目由一组开源组件构成：它们紧密集成，但可以独立部署。NATS 基于 client-server 架构，server 可以组成集群、作为一个整体对外运作——客户端连接到这些集群，交换封装在消息里的数据。

下图示意 NATS 的通信路径与集群形态：

{{< figure src="/images/posts/cncf/020-cncf-to-host-nats/01-flow.svg" caption="客户端只面对一个逻辑上的 server 集群：发布者按 subject 发消息，集群把消息投递给匹配的订阅者。这里刻意不画持久化链路——core NATS 本身不做存储，需要回放时是订阅者改走 NATS Streaming 的 channel 来补历史。" >}}

「大多数消息系统都提供持久化消息、保证投递的机制，而 NATS 是用基于日志的流式（streaming）方式做到的——我们发现这是一种更简单的存储与重放消息的方式，」Synadia Communications CEO、NATS 创造者 Derek Collison 说。「NATS 是一套简单却强大的消息系统，为支撑现代云原生架构而写。因为复杂度不可扩展，NATS 在设计上追求易用，同时充当构建分布式应用的中枢神经系统。」

NATS Streaming 的订阅者可以取回自己离线期间发布的消息，也可以重放一系列消息。Streaming 在分布式应用生态里天然提供了一层缓冲，从而提升稳定性。这让应用可以把本地的消息缓存与缓冲逻辑下沉到 NATS，并确保消息不会丢失。

> 💡 **译注**：这里要点明 core NATS 与 NATS Streaming 的分工，否则容易误读成「NATS 保证消息不丢」。core NATS 是 fire-and-forget 语义（at-most-once）：订阅者不在线，消息就过去了，server 不落盘。真正的持久化、重放、at-least-once 投递都发生在 NATS Streaming 这一层——它在 core NATS 之上加了一层基于日志的存储（早期用 file/memory store，后来可由 Stan 的 channel 配置决定），消息先写日志再投递，订阅者用 durable name + 起始位置（如 `DeliverAllAvailable`）来声明「从哪儿开始补」。所以「消息永不丢失」这句话的成立范围是「走 Streaming 的 subject」，而不是整条 NATS 通道。

NATS 正在被全球数千家公司部署，覆盖微服务架构、云原生应用与 IoT 消息等创新场景。采用它的组织包括 Apcera、Apporeto、Baidu、Bridgevine、Capital One、Clarifai、Cloud Foundry、Comcast、Ericsson、Faber、Fission、General Electric（GE）、Greta、HTC、Logimethods、Netlify、Pex、Pivotal、Platform9、Rapidloop、Samsung、Sendify、Sensay、StorageOS、VMware Acadiant、Weaveworks 和 Workiva。

NATS 由 Synadia 创始人兼 CEO Derek Collison 创造，回应的是市场对简单、高性能消息方案的需求。Synadia 团队维护用 Go 编写的 NATS Server、NATS Streaming，以及用 Go、Python、Ruby、Node.js、Elixir、Java、NGINX、C 和 C# 编写的客户端。社区贡献了不断增长的库清单，包括 Arduino、Rust、Lua、PHP、Perl 等。NATS 也曾提供托管方案 NATS Cloud。（更新：NATS Cloud 已下线，由 [NGS](https://synadia.com/ngs) 取代。）

「今天的云原生格局强调可扩展性与完全的灵活性，也就强调在进程之间快速、可靠、安全地传输数据的需求，」云原生计算基金会 COO、The Linux Foundation 开发者关系 VP Chris Aniszczyk 说。「消息技术正是为此而生。NATS 贡献给 CNCF，填补了成熟云原生消息方案的空白——广泛的客户端覆盖与协议的简洁性，会让未来云原生系统的支持与集成变得直接。」

NATS 与其他 CNCF 项目已有很强的协同与惯性——它与 Kubernetes、Prometheus、gRPC、Fluentd、Linkerd、containerd 等项目大量搭配使用。

**主要特性：**

- 纯 pub-sub
- 集群模式 server
- 订阅者自动剪除（auto-pruning）
- 基于文本的协议
- 多级服务质量（QoS）
- 持久订阅（durable subscriptions）
- 事件流服务
- 末值/初值缓存（last/initial value caching）

**值得注意的里程碑：**

- 44 位贡献者
- 3,820 个 GitHub star
- 20 个 release
- 1,356 次提交
- 415 个 fork

「消息与集成中间件的范式在云原生时代已经彻底改变，NATS 代表了对应用间、服务间 IPC 未来的一种看法，」TOC 代表、该项目赞助人 Alexis Richardson 说。「NATS 的高性能特质，使它成为构建现代、可靠、可扩展的云原生分布式系统的理想基础，这个项目非常适合 CNCF。」

作为 CNCF 托管项目，NATS 成为一个与技术利益一致的中立云原生基金会的一部分，同时也属于更大的 Linux Foundation；后者为该项目提供项目治理、市场支持与社区拓展。

想了解更多 NATS 内容，请访问 http://nats.io/documentation/，观看创始人 Derek Collison 的[视频](https://www.youtube.com/watch?v=t_USxxOGzcw)，并浏览这份关于 NATS 消息能力及其可解决问题的讲义《[Simple Solutions for Complex Problems](https://www.slideshare.net/Apcera/simple-solutions-for-complex-problems)》。NATS 架构概览见《[Understanding NATS Architecture](https://github.com/nats-io/roadmap/blob/master/architecture/ARCHITECTURE.md)》。想了解它如何与其他项目集成，请阅读《[Guest Post: Fission – Serverless Functions and Workflows with Kubernetes and NATS](https://nats.io/blog/serverless-functions-and-workflows-with-kubernetes-and-nats/)》。

## 总结

- 接纳级别值得注意：NATS 进的是**孵化级**而非毕业级，说明 2018 年 TOC 看重的是「填补消息方案空白 + 生态协同」，而不是成熟度认证本身。
- 三种模式对应三种用法：pub/sub 做广播与事件分发，request/reply 做同步调用（替代一层 RPC），distributed queue 做同一队列内多消费者分摊——选错模式会让限流与重试逻辑变形。
- 集群是「逻辑单实体」，客户端只需连一个 URL 列表；但这也意味着运维要关注集群内路由与网关（gateway）配置，跨数据中心时尤其如此。
- 持久化的边界在 Streaming 层：需要「不丢、可重放」就必须走 Streaming 并显式声明投递起点，只依赖 core NATS 然后期待消息留存是典型踩坑。
- NATS Cloud 的下线提示托管路径会变：把 NATS 当地基时，尽量只用核心协议与 Streaming API，避免把部署形态写死在某家托管服务上。
