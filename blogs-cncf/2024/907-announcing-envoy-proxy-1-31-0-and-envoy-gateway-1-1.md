# 发布 Envoy Proxy 1.31.0 与 Envoy Gateway 1.1

> 原文标题：Announcing Envoy Proxy 1.31.0 and Envoy Gateway 1.1
> 原文链接：https://www.cncf.io/blog/2024/08/27/announcing-envoy-proxy-1-31-0-and-envoy-gateway-1-1/
> 发布日期：2024-08-27
> 原文作者：Jimmy Song、Erica Hughberg、Alyssa Wilk、Guy Daich

---

## 核心要点

- Envoy 项目同时发布 **Envoy Proxy 1.31.0** 与 **Envoy Gateway 1.1.0**，两者均已支持 **Kubernetes Gateway API 1.1** 版本。
- Envoy Gateway 1.1 是其 **GA 之后的第一个版本**，重点是让 Envoy Proxy 作为 Kubernetes Gateway 在规模化场景下更易配置、运行与使用。
- Proxy 1.31 的亮点集中在连接与安全：HTTP/3 与 DNS 解析错误上报改进、HTTP/3「happy eyeballs」提升上游连通性、HTTP/2 安全性显著增强。
- Gateway 1.1 的六项重点能力里，**配置灵活性、mTLS 灰度上线、可观测性（Grafana 面板 + Zipkin + Route Metadata）、Wasm/ExtProc 扩展、Service Cluster IP 路由**是最具操作价值的几项。
- 扩展能力通过 **EnvoyExtensionPolicy** 统一暴露，既能挂 WebAssembly（Wasm）扩展，也能通过 ExtProc 调用外部进程。

## 导读

Envoy 的两条产品线这次同步发版：底层数据面 Envoy Proxy 走到 1.31.0，Kubernetes 侧的控制面 Envoy Gateway 走到 GA 之后的第一个版本 1.1.0，二者都对齐到 Gateway API 1.1。对运维者来说，值得关注的是三件事——Proxy 层在 HTTP/3 与 HTTP/2 上的连接性、安全性改进；Gateway 层新增的过滤器排序与后端/客户端流量策略复用；以及用 EnvoyExtensionPolicy 把 Wasm 与 ExtProc 两种扩展方式统一起来。这篇公告按 Proxy → Gateway 的顺序列出各自主打能力，并给出发布说明与文档入口。读完你能判断这次升级对现有网关配置是否有破坏性影响，以及哪些新能力值得马上试用。

---

## 引言

我们非常高兴宣布 Envoy 项目的新版本：Envoy Proxy 1.31.0 与 Envoy Gateway 1.1.0，它们现在都支持 Kubernetes Gateway API 的 1.1 版本。

Envoy Gateway 1.1 控制面让你能把 Envoy Proxy 1.31 作为 Kubernetes Gateway 时发挥出更强的能力。这是 Envoy Gateway 在 GA 之后的第一个版本，继续让大家更容易地在规模化场景下配置、运行与使用 Envoy Proxy。

多元而活跃的 Envoy 社区持续用共同的方案解决共通的流量管理难题，让我们在云原生环境里能做到更多。这也展现了多公司共建的开源方案在行业中真实的力量与影响。

下图是这次发版涉及的两层结构：

{{< figure src="/images/posts/cncf/907-announcing-envoy-proxy-1-31-0-and-envoy-gateway-1-1/01-architecture.svg"
    caption="Envoy Gateway 作为控制面 watch Gateway API 资源并翻译为 Envoy 配置，通过 xDS 下发给 Envoy Proxy 数据面执行转发。" >}}

> 💡 **译注**：为什么「支持 Gateway API 1.1」值得单独拿出来讲？因为 Envoy Gateway 的定位是**把 Envoy 的 xDS 复杂度藏在声明式 API 后面**：用户只写 `GatewayClass` / `Gateway` / `HTTPRoute`，控制面负责翻译与校验，数据面只认 xDS。Gateway API 每升一个版本，都会带来新的字段与语义（比如后端协议、流量切分），控制面必须跟上，否则用户没法用上游标准能力。这也解释了为什么 Envoy Gateway 的发版节奏常常紧跟 Gateway API。

## Envoy Proxy

这些更新带来大量新特性、改进与优化，用来强化你的云原生基础设施：

- 数十项新特性，涵盖健康检查改进、镜像（mirroring）与重试增强、访问日志扩展
- 改进了 HTTP/3 与 DNS 解析错误的错误上报
- 新增 HTTP/3 的「happy eyeballs」特性，改善上游连通性
- Proxy Protocol 现在默认支持「带类型」的元数据（typed metadata）
- 在 Bloom 1.0.0 中扩展了对 Redis 命令的支持
- HTTP/2 安全性显著增强

更多信息请参阅 [Envoy Proxy 1.31.0 发布摘要](https://github.com/envoyproxy/envoy/releases/tag/v1.31.0) 与完整的[发布说明](https://www.envoyproxy.io/docs/envoy/v1.31.0/version_history/v1.31/v1.31.0)。

## Envoy Gateway

Envoy Gateway 1.1 简化了 Envoy 的管理与部署，让它作为 Kubernetes ingress gateway 更易上手、更好用。

以下是重点：

1. **用上 Gateway API 1.1**：Envoy Gateway 社区力求与 Gateway API 的演进保持一致，确保变更实现能快速跟进。
2. **新的配置灵活性带来更多流量处理控制**：可以定义过滤器并为其排序，应用后端与客户端流量处理策略，并在不同的 gateway route 之间复用后端流量处理策略。
3. **通过 mTLS 灰度上线增强安全性**：为「客户端到网关」的 TLS 逐步启用 mTLS，确保平滑过渡、不造成中断。
4. **改进可观测性以缩短问题定位时间**：集成 Grafana 面板、支持 Zipkin、以及为流量报表提供 Route Metadata，带来更好的可观测性，便于监控与更快排障。
5. **用自己的代码定制流量处理**：通过 EnvoyExtensionPolicy 以外部进程扩展 Envoy 的可编程能力，既可用 WebAssembly（Wasm）扩展，也支持用 ExtProc 调用外部进程。
6. **更轻松地与 Service Mesh 集成**：通过支持把流量路由到 Service Cluster IP 目标，增强了与 service mesh 的集成。

更多细节请查阅 [Envoy Gateway 文档](https://gateway.envoyproxy.io)。

## 结论

请持续关注，我们会深入介绍这些令人兴奋的新能力，以及它们能如何帮到你的项目。无论你是在优化性能、强化安全、获取更深的洞察，还是在拓展可编程性的边界，EG 1.1 都提供了你需要的工具与特性。今天就开始采用或升级到 EG 1.1，体验 Kubernetes 入口管理的未来。

---

## 总结

- **版本对齐是关键信息**：Proxy 1.31.0 与 Gateway 1.1.0 同时对齐 Gateway API 1.1，说明控制面与数据面这次是配套升级，混搭旧版本可能拿不到新 API 字段。
- **Proxy 层看连接与协议**：HTTP/3 的 happy eyeballs 与错误上报改善直接影响上游连接建立的成功率与排障效率；HTTP/2 安全性增强则属于应当尽快跟进的修复类改进。
- **Gateway 层的实用性排序**：过滤器定义与排序、后端与客户端策略复用解决的是「配置重复」问题；mTLS 灰度上线解决的是「开启加密不能中断业务」问题——这两项最容易在生产里立刻用上。
- **可观测性三件套**：Grafana 面板、Zipkin 链路、Route Metadata 分别对应监控看板、分布式追踪与流量报表归因，补的是「网关出问题时怎么定位」这一环。
- **扩展有两条路**：Wasm 适合在进程内做轻量、可沙箱化的定制；ExtProc 适合复用已有的外部服务逻辑。二者都从 EnvoyExtensionPolicy 进入，意味着策略管理与扩展实现解耦。
- **一处需要看原文的细节**：公告中「Bloom 1.0.0」与 Redis 命令支持的表述较简略，具体范围应回到 1.31.0 的 release notes 核对，不要仅凭公告做容量或兼容性判断。

一句话概括：这次发版的主线是「让 Envoy 作为 Kubernetes Gateway 更好配」，Proxy 补连接韧性，Gateway 补策略复用与安全灰度。
