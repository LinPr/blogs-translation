# CNCF 将托管 SPIFFE 项目

> 原文标题：CNCF to host the SPIFFE Project
> 原文链接：https://www.cncf.io/blog/2018/03/29/cncf-to-host-the-spiffe-project/
> 发布日期：2018-03-29
> 原文作者：Kristen Evans

---

## 核心要点

- 2018 年 3 月 29 日，CNCF 接纳 [SPIFFE](https://github.com/spiffe) 进入 [Sandbox](https://github.com/cncf/toc/blob/master/process/sandbox.md)——面向早期与演进中云原生项目的层级；Sandbox 取代了原来的 Inception 级别。
- SPIFFE 全称 Secure Production Identity Framework For Everyone，是一套开源身份框架，专门为「环境高度异构、横跨 on-prem 与公有云、且通过 Kubernetes 这类技术弹性伸缩与动态调度」的分布式系统设计。
- 它解决的是工作负载身份（workload identity）的表示与签发：为身份给出一套通用、灵活的表示方式，并对身份的签发与管理规定最佳实践，而不绑定具体平台。
- 配套实现是 SPIRE（SPIFFE Runtime Environment），一个开源 SPIFFE 实现，让组织能在异构生产基础设施里签发（provision）、部署与管理 SPIFFE 身份；与 Envoy、gRPC 等 CNCF 项目配合，构成连接、认证与保护分布式工作负载的方案。
- 项目 TOC 赞助人为 Brian Grant、Sam Lambert、Ken Owens；Brian Grant 指出 Google 内部启发了 SPIFFE 的那套系统是 Google 软件与运维工程师的「拨号音」，普遍存在——SPIFFE 让团队无需为每个应用与服务单独签发、管理与轮换凭据。
- 项目主维护方是 Scytale（一家风险投资支持的公司），其 CEO Sunil James 强调「对齐一套通用、灵活的工作负载身份表示」是云原生架构普及的关键。

## 导读

这是一篇 Sandbox 层级的接纳公告，回答的问题是「SPIFFE 到底补了云原生的哪块短板」。答案是身份：当工作负载可以随时被调度到任意节点、跨任意云，静态的、按机器或按 IP 发放的凭据体系就失效了，而人工为每个服务签发与轮换证书不可能规模化。SPIFFE 的做法是把「我是谁」变成一个可验证的、与平台无关的文档（SVID），再由 SPIRE 在运行时把这份身份发给进程。读完你能理解 SPIFFE 与 SPIRE 的分工、它为什么在 2018 年只能进 Sandbox，以及它与 mTLS、Envoy、gRPC 的衔接点在哪。

---

今天，[云原生计算基金会](http://www.cncf.io)接纳 [SPIFFE](https://github.com/spiffe) 进入 CNCF [Sandbox](https://github.com/cncf/toc/blob/master/process/sandbox.md)——这是面向早期阶段与演进中云原生项目的家园。

SPIFFE 全称 Secure Production Identity Framework For Everyone，是一套开源身份框架，专门为部署到高度异构环境中的分布式系统设计：这些环境横跨 on-premise 与公有云厂商，还可能通过 Kubernetes 这类技术进行弹性伸缩与动态调度。

下图示意 SPIFFE/SPIRE 在运行时如何把身份交给工作负载：

{{< figure src="/images/posts/cncf/023-cncf-to-host-the-spiffe-project/01-flow.svg" caption="SPIRE Server 是签发方（持有信任根与注册条目），SPIRE Agent 在每个节点上做节点证明并把 SVID 交给工作负载；工作负载用这张 SVID 与对端做 mTLS，对端只需校验签发链，不必知道工作负载跑在哪台机器上。" >}}

「SPIFFE 社区相信，对齐一套通用、灵活的工作负载身份表示，并为身份签发与管理规定最佳实践，是云原生架构得以广泛采用的关键，」Scytale CEO Sunil James 说。Scytale 是一家风险投资支持的公司，也是 SPIFFE 的主要维护方。「SPIFFE 参照了 Google、Netflix、Twitter 等公司类似的生产系统，把这项平台能力带给其他人。加入 CNCF 能进一步推进这项基础技术，帮助我们建立多元的社区，并把一个日益普及的身份框架交付给更广泛的云原生社区——它会与 Kubernetes 等 CNCF 项目良好集成。」

与 SPIFFE 相伴的是 SPIRE（即「SPIFFE Runtime Environment」），这是一个开源的 SPIFFE 实现，使组织能够在异构生产基础设施中签发、部署与管理 SPIFFE 身份。与 [Envoy](https://www.envoyproxy.io/) 与 [gRPC](https://grpc.io/) 等 CNCF 项目结合，SPIRE 构成了在分布式环境中连接、认证与保护工作负载的强大方案。

该项目的 TOC 赞助人包括 Brian Grant、Sam Lambert 和 Ken Owens。

> 💡 **译注**：这里必须把「规范」与「实现」分开看，否则很容易把 SPIFFE 当成一个软件去装。SPIFFE 是**规范**：它定义工作负载身份长什么样（SPIFFE ID，形如 `spiffe://trust-domain/path`）、身份如何被编码与验证（SVID，当前实现用 X.509 证书或 JWT）、以及信任域（trust domain）的边界。SPIRE 才是**实现**：它由 Server（签发与注册）与 Agent（部署在每台机器上、替工作负载做证明并取回 SVID）组成。所以「SPIFFE 有没有 bug」这种问法不成立，出问题的永远是某个实现。也正因为先定规范、再实现，SPIFFE 才能宣称「不绑定平台」——同一套 ID 与 SVID 语义可以被 SPIRE 实现，也可以被别的系统实现，这正是它能进 CNCF 的前提。

「SPIFFE 提供了启用云原生生态所缺失的最重要能力之一，」Google 首席工程师、CNCF [技术监督委员会（TOC）](https://www.cncf.io/about/technical-oversight-committee)成员 Brian Grant 说。「启发了 SPIFFE 的 Google 内部系统是 Google 软件与运维工程师的『拨号音』；它无处不在、普遍存在。SPIFFE 让开发与运维团队能简单、一致地认证与授权微服务，并控制（与审计）基础设施访问，而无需为每个应用与服务单独签发、管理与轮换凭据。」

Sandbox 取代了 Inception 层级——关于 CNCF 项目成熟度层级的进一步说明，请参阅我们列出的 [Graduation Criteria](https://github.com/cncf/toc/blob/master/process/graduation_criteria.adoc)。

## 总结

- 分清规范与实现：SPIFFE 定义 ID、SVID 与信任域语义，SPIRE 才是可部署的 Server + Agent。评估方案时问「谁签发、谁证明、怎么轮换」，答案都落在实现侧。
- SPIFFE 的真正卖点是「身份与位置解耦」：身份不再由 IP、主机名或云厂商元数据决定，而是由信任域内的注册条目决定；这也是它能跨 on-prem 与多云统一的前提。
- 它与 mTLS 不是替代关系而是上下游：SPIFFE 解决「证书里该写谁、谁来签」，mTLS 解决「怎么用这张证书完成握手」；Envoy 与 gRPC 的价值就在于把这层握手做成配置项。
- 进 Sandbox 而非孵化/毕业，说明 2018 年 TOC 认定它规范已成形、生态未成形；实际落地时要有心理准备：注册条目、节点证明方式（如 join token、云厂商 attestation）与信任域划分都得自己设计，没有开箱即用的默认答案。
- 最容易踩的坑是信任域边界：跨集群、跨云、并购场景下若共用一个 trust domain，任一环境被攻破即全盘失守；若拆开，则要规划 federated trust bundle 的同步，这一步往往比装 SPIRE 本身更费事。
