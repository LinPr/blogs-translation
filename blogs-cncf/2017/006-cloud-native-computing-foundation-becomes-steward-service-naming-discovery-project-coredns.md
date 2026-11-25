# 云原生计算基金会成为服务命名与发现项目 CoreDNS 的托管方

> 原文标题：Cloud Native Computing Foundation becomes steward of service naming and discovery project CoreDNS
> 原文链接：https://www.cncf.io/blog/2017/03/02/cloud-native-computing-foundation-becomes-steward-service-naming-discovery-project-coredns/
> 发布日期：2017-03-02
> 原文作者：Natasha Woods

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票接纳 CoreDNS，身份是 **inception 项目**（今天 Sandbox 的前身），不是 incubating 或 graduated。
- CoreDNS 2016 年 3 月由 Google SRE Miek Gieben 发起，是 SkyDNS 的后继者，沿用 Caddy 的插件链模型：每个功能是一个 middleware。
- 它要解决的核心痛点是后端耦合——BIND9、NSD、Knot 能好好提供 DNS 服务，但不支持把 etcd 当后端；CoreDNS 一开始就把 etcd、Consul、Kubernetes 都当作可插拔数据源。
- 当时的能力清单已经覆盖 DNSSEC 在线签名、zone 传输、缓存、健康检查、负载均衡、Prometheus 指标、重写、代理（DNS/HTTPS-JSON/gRPC）、pprof 与 OpenTracing。
- inception 项目每 12 个月要过 TOC 复审，需绝对多数票才能续期或晋级；票数不够则项目不再续期。

## 导读

这是一篇项目接纳公告，回答的问题是「CoreDNS 凭什么进入 CNCF，它在当时能做什么」。结论有两层：技术上是「DNS 服务器 + 插件链」这个设计让不同的服务发现后端可以共存；治理上是 CNCF 用 inception → incubating → graduated 的三级制度把项目纳入，并配了 12 个月的复审闸门。读完你能拿到 CoreDNS 的架构取向、当时的完整 middleware 清单、以及 TOC 与项目方对它的定位。需要注意文中的「inception」是 2017 年的叫法，后来被改名为 Sandbox，读旧公告时不要按今天的分级去对号。

---

CNCF 的[技术监督委员会](https://github.com/cncf/toc)（TOC）最近投票把 [CoreDNS](https://coredns.io/) 纳入 CNCF 的项目组合。CoreDNS 是一个快速、灵活、现代的 DNS 服务器，加入了[日益增多](https://www.cncf.io/projects)的、对云原生计算落地不可或缺的项目行列。CoreDNS 是以 inception 项目的身份被投票接纳的——关于成熟度分级与晋级标准的说明见[此处](https://github.com/cncf/toc/blob/master/process/graduation_criteria.adoc)。

「Kubernetes 及其他技术项目都用 DNS 做服务发现，所以我们（对云原生架构的落地而言）是一个关键组件。此外，CoreDNS 的设计允许把 DNS 功能轻松扩展到各种容器栈上。」CoreDNS 核心维护者、Infoblox 杰出架构师 [John Belamaric](https://github.com/johnbelamaric) 说。「作为 CNCF 项目，我们期待基金会帮助推动开发者贡献与用户增长。与其他 CNCF 项目及云原生技术更紧密的集成、以及优先使用其 [Community Cluster](https://www.cncf.io/cluster)，对我们同样重要。」

「CoreDNS 是一个专注、轻量的 DNS 服务器，内部设计遵循微服务哲学；它是云原生架构的关键组件，对 CNCF 而言是一个重要项目。」CNCF TOC 代表、CoreOS 容器负责人兼柏林站点负责人 Jonathan Boulle 说。「TOC 让查找、提交和跟踪项目提案变得更简单。流程更顺畅之后，过去几个月我们得以加入好几个新项目，加快那些支撑云原生部署的开源软件栈的开发。」

以下是对这个年轻但成长中的、对分布式系统友好的 DNS 项目的更多介绍。它由 Google 站点可靠性工程师 [Miek Gieben](https://github.com/miekg) 发起。

**CoreDNS**

[CoreDNS](https://coredns.io/) 成立于 2016 年 3 月，是流行 DNS 服务器 SkyDNS 的后继者。它被实现为广泛使用的 [Caddy](https://github.com/mholt/caddy/) Web 服务器的服务器插件，并沿用同一模型：串联 middleware。

> 💡 **译注**：这里「被实现为 Caddy 的服务器插件」容易被读成「CoreDNS 是个 Web 服务器扩展」，其实重点在**复用 Caddy 的插件链运行时**。Caddy 在 2016 年是一个用 Go 写的 Web 服务器，它把「HTTP 处理器」组织成一条可插拔的中间件链：每个插件声明自己处理哪类请求，链上的顺序由配置里的 directive 顺序决定。CoreDNS 借用了这套「按顺序串联插件」的骨架，只是把「HTTP 请求的处理阶段」换成了「DNS 请求的处理阶段」——query 进来后依次经过 cache、etcd/k8s 后端、proxy、metrics 等 middleware，谁先应答谁就终止链条。这也是为什么下面那份能力清单读起来像一串独立小功能而不是一个整体程序：**每个 `middleware/xxx` 都是一个可单独加载的插件目录**，你可以只编译你需要的那几个。这种设计与当时 BIND9、Knot 那种「所有功能都在一个巨大配置语法里」的做法形成鲜明对比，代价是需要重新实现 Caddy 之外的一大套 DNS 语义（zone 解析、DNSSEC、区域传输），收益是扩展新后端时不用改动核心。

SkyDNS 的架构不适配云部署所需要的灵活世界（代码库靠自然生长、监控、缓存等等）。此外，其他 DNS 服务器（BIND9、NSD、Knot）在「提供 DNS 服务」这件事上可能很优秀，但不够灵活，例如不支持把 etcd 当作后端。

CoreDNS 的创造者基于 SkyDNS 的概念，并把它与其他 DNS 服务器的局限一并考虑进去，做出了一个能与多种后端（etcd、Consul、Kubernetes 等）对话的通用 DNS 服务器。CoreDNS 的目标是成为一个快速且灵活的 DNS 服务器，让用户以自己希望的方式访问和使用自己的 DNS 数据。

CoreDNS 已被扩展出直接与 Kubernetes 协作、访问服务数据的能力。这个 CoreDNS 的「middleware」实现提供了与 [KubeDNS](https://github.com/kubernetes/kubernetes/tree/master/cluster/addons/dns) 相同的面向客户端行为。CoreDNS 基于流水线的设计，使得把任意容器编排器当作 DNS 数据源来扩展都很容易。

「在创造 CoreDNS 时，我们的目标是成为*那个*云 DNS 服务器，让 Docker、Hashicorp、Weaveworks 等可以把这项技术当作库来用。」Gieben 说。「此外，CoreDNS 在云环境之外也有用，所以无论你用的是私有、公有、本地还是多云环境，都可以用 CoreDNS。」未来加入可插拔的策略引擎之后，CoreDNS 会把能力延伸到更复杂的安全与负载均衡场景。

**架构**

- 串联 DNS middleware，每个「功能」都装在一个 middleware 里，例如：
  - 监控（Prometheus）
  - 日志
  - 基于文件的 DNS
  - etcd 与 k8s 后端
- 只加载你需要的 middleware
- 每个 middleware 自包含——新增行为很容易

下图示意 CoreDNS 的插件链如何把同一个查询分派到不同的后端：

{{< figure src="/images/posts/cncf/006-cloud-native-computing-foundation-becomes-steward-service-naming-discovery-project-coredns/01-middleware-fanout.svg" caption="CoreDNS 的 middleware 链：同一个 DNS 查询按配置顺序找到能应答它的插件，后端可以是文件、etcd 或 Kubernetes；每个插件自包含，只加载需要的那些。" >}}

**图 1：CoreDNS 架构**

（原文此处附有 CoreDNS 架构图，staging 抓取时图片未保留。）

当时 CoreDNS 能做的事包括：

- 从文件提供 zone 数据；同时支持 DNSSEC（仅 NSEC）与普通 DNS（middleware/file）。
- 从 primary 服务器取回 zone 数据，即充当 secondary 服务器（仅 AXFR）（middleware/secondary）。
- 在线签名 zone 数据（middleware/dnssec）。
- 响应负载均衡（middleware/loadbalance）。
- 允许 zone 传输，即充当 primary 服务器（middleware/file）。
- 缓存（middleware/cache）。
- 健康检查（middleware/health）。
- 把 etcd 当作后端，即 SkyDNS 的替代品（middleware/etcd）。
- 把 k8s（kubernetes）当作后端（middleware/kubernetes）。
- 充当代理，把查询转发给其他（递归）名字服务器，支持 DNS、HTTPS/JSON 与 gRPC 等多种协议（middleware/proxy）。
- 重写查询（qtype、qclass 与 qname）（middleware/rewrite）。
- 提供指标（使用 Prometheus）（middleware/metrics）。
- 提供日志（middleware/log）。
- 支持 CH class：version.bind 之类（middleware/chaos）。
- 支持性能剖析（middleware/pprof）。
- 与基于 OpenTracing 的分布式追踪方案集成（middleware/trace）。

> 💡 **译注**：这份清单里真正值得注意的不是「功能多」，而是**每一项都对应一个独立的插件目录**，并且覆盖了 DNS 服务器通常做不好的两类事情。第一类是「可观测性」——`middleware/metrics` 用 Prometheus 暴露查询计数与延迟、`middleware/log`、`middleware/pprof`、`middleware/trace` 分别给日志、CPU 剖析和分布式追踪。BIND9 时代这些要靠单独的 query log 文件加上外部解析脚本，CoreDNS 把它们做成了插件，因为它在云原生环境里的主要用户是**被 Kubernetes 管理的一批实例**，必须能被同一套监控体系观测。第二类是「多协议代理」：`middleware/proxy` 同时支持 DNS、HTTPS/JSON 与 gRPC，这不是炫技——HTTPS/JSON 是 DoH（DNS over HTTPS）的前身形态，gRPC 则让 CoreDNS 能作为 gRPC 服务的名字解析入口（文末提到 CoreDNS 后来发布的 gRPC server 模块正是配合它用的）。换句话说，这份清单要按「它想让 DNS 变成云原生基础设施的一部分」去读，而不是按「DNS 服务器功能对照表」去读。

关于 CoreDNS 的更多信息，可以看 CNCF 的项目提案[这里](https://github.com/cncf/toc/pull/9)，并关注 [@corednsio](https://twitter.com/corednsio) 保持联系。

「CoreDNS 高效地提供必要的命名服务，并与许多其他云原生（CNCF）项目有效集成。」CNCF 首席运营官 Chris Aniszczyk 说。「再者，凭借高度模块化、可扩展的框架，CoreDNS 是 Kubernetes 服务发现的一个有吸引力的选项。」

作为 CNCF 的 inception 项目，CoreDNS 每 12 个月要接受 TOC 的一次投票。要把 inception 阶段的项目续期 12 个月、或把它推进到 incubating / graduated 阶段，都需要绝对多数（supermajority）票。如果这些选项中的任何一个都没拿到绝对多数，项目就不获续期。

想了解更多，可以看这几篇深入博文：给 CoreDNS 添加 middleware，以及用 CoreDNS 做 Kubernetes 服务发现（原文此处给出链接，staging 抓取时链接地址未保留）。

---

## 总结

- **接纳身份是 inception，不是「毕业」**：这是 2017 年三级制度里的最低一级，今天叫 Sandbox。读旧公告时按当时的制度理解，别用今天的分级去套。
- **CoreDNS 的核心竞争力是「后端解耦」**：它不与某一种数据源绑定，etcd、Consul、Kubernetes 都是可替换的 middleware；而 BIND9、NSD、Knot 在这件事上先天不支持，这正是它出现的空位。
- **插件链是它的架构取舍**：每个功能一个自包含 middleware、只编译需要的那些，换来灵活与可扩展，代价是要在 Caddy 骨架之上重建大量 DNS 语义（zone、DNSSEC、AXFR）。
- **注意 12 个月的复审闸门**：inception 项目要拿到绝对多数票才能续期或晋级，票数不足则不续期。这意味着「进入 CNCF」不是一次性荣誉，而是持续接受治理审查的起点。
- **Kubernetes 集成不是附加功能而是主战场**：middleware/kubernetes 提供与 KubeDNS 相同的客户端行为，这才是它在 2017 年被 TOC 接纳的实际理由——DNS 是服务发现链路上最先被替换、也最容易出问题的一环。
