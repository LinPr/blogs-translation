# 用 Keycloak 26.2 为你的应用版图做好零信任准备

> 原文标题：Prepare your application landscape for zero trust with Keycloak 26.2
> 原文链接：https://www.cncf.io/blog/2025/04/24/prepare-your-application-landscape-for-zero-trust-with-keycloak-26-2/
> 发布日期：2025-04-24

---

## 核心要点

- Keycloak 26.2 于 2025-04-11 发布，把 Fine-Grained Admin Permissions 从 preview 转正：按 realm 开启后，可把某个组或一批 client 的管理权下放给应用负责人，日常运维不再走服务台工单。
- OAuth 2.0 Token Exchange（RFC 8693）在组织内部同一 realm 中全面可用，每个令牌必须带明确 audience、scope 既不过宽也不过窄；令牌能否交换、何时吊销、用户 consent 由 Keycloak 统一管控。
- 26.2 随版本提供开箱即用的 Grafana dashboard，配合 26.1 的 SLI 指南（可用性、延迟、错误率 + Prometheus 查询样例）支撑 SLO/SLA 与 error budget 的日常跟踪。
- 可观测性三支柱补齐细节：日志支持 ECS JSON 格式，metrics 支持 OpenMetrics 与 exemplar（可从异常指标一键跳到对应 trace），user event metrics 从 preview 转正。
- 运维侧同样在减负：Operator 支持 theme 与 provider 的滚动更新，集群改用数据库协调 + TCP 通信后不再需要 multicast/UDP，26.2 起集群通信加密自动完成，NetworkPolicy 也由 Operator 自动配置。
- 下一个特性版本计划在 2025 年 6 月发布。

## 导读

零信任落到应用层，最后都会归结为两个具体问题：管理权限能不能下放而不失控，跨服务调用时令牌能不能只带够用的权限。Keycloak 26.2 这两个方向各推进了一步——细粒度管理权限正式 GA，token exchange 覆盖到组织内所有应用。配套的还有一套可观测性「三支柱」：ECS 格式日志、OpenTelemetry trace、带 exemplar 的 Prometheus/OpenMetrics 指标，以及一张现成的 Grafana dashboard。如果你正在自托管 Keycloak，并希望把 SLO、最小权限和免 downtime 升级同时落地，这篇发布说明里的四个重点正好对应这四件事。

---

强身份与访问管理是云原生应用零信任架构的关键组成部分。[Keycloak](https://www.keycloak.org/) 以基于开放标准的单点登录能力著称，它提供了在自托管环境（无论本地还是云上）运行这套体系所需的全部构建块：安全管理用户数据、凭证与权限，提供强认证，并充当 Entra ID、Okta 这类内外部身份提供商的集成枢纽。

Keycloak 26.2 于 2025 年 4 月 11 日发布，主要亮点如下：

- **最小权限的委派式访问**：把管理任务下放给应用负责人，日常操作无需服务台工单。
- **增强的 token-exchange**：为零信任架构签发精确且范围收窄的令牌。
- **预置的 Grafana dashboard**：监控自托管实例的服务等级指标与关键指标。
- **简化的升级与配置**：提升可用性、默认安全与自动化程度。

继续往下读，你会了解这些亮点为什么重要，以及 Keycloak 是如何把它们做出来的。

### 面向有效管理的最小权限委派访问

[Fine-Grained Admin Permissions](https://www.keycloak.org/docs/latest/server_admin/index.html#_fine_grained_permissions) 允许管理员在满足零信任与最小权限要求的前提下，把管理任务委派给组和个人。这既能降低管理成本、在不打服务台工单的情况下保持信息最新，也让组织可以扩展规模并更快响应变化。

它支持这样的配置：

- 把某个组的成员管理委派给该组的所有者。
- 把某个 realm 中一组（或一个）client 的管理委派给负责这些 client 的人或团队。

在 Keycloak 26.2 中，该能力已得到完整支持，不再处于 preview 阶段，你可以按 realm 逐个开启。这个版本的一大目标是改善用户体验，同时构建一个可扩展的框架，以便对 realm 资源做更细粒度的控制。现在 realm 下有专门管理权限的区域，以及基于表单的 UI 来管理每一条权限。对于需要过滤大量资源的大型部署，它的扩展性也更好。

![在 Keycloak 管理控制台新建一条 permission：填写名称、描述、authorization scopes，选择 All Users 或 Specific Users，并绑定 policy](https://www.cncf.io/wp-content/uploads/2025/04/unnamed-2-1.jpg)

关于权限模型、scope 与资源类型的更多内容，参见 [Server Administration Guide](https://www.keycloak.org/docs/latest/server_admin/#_fine_grained_permissions) 中的配置示例。

### 为令牌精确限定范围：Token Exchange

在零信任架构中，资源访问的授权既关键又微妙。评估的核心是令牌——它必须同时精确对应应用的上下文和用户的上下文。在某些场景下，还需要记录用户是否同意某个应用访问其数据。

精确限定令牌范围的关键是 OAuth 2.0 Token Exchange，它已经被标准化为互联网标准 RFC 8693。凡是「一个应用调用另一个应用、需要把令牌转发下去」的场景，都可以使用 token exchange，而这在现代微服务架构中非常普遍。为了正确判断用户与被调用应用的上下文，每个应用的每个令牌都需要有明确的、具名的 audience，并且挂载的 scope 与权限既不能太多也不能太少：scope 太小无法满足用户需求，scope 太宽则给滥用与数据外泄留下入口。

下图展示一次跨服务调用中的令牌交换：

{{< figure src="/images/posts/cncf/1192-prepare-your-application-landscape-for-zero-trust-with-keycloak-26-2/01-token-exchange.svg"
    caption="Token Exchange 的工作方式：应用 A 持有的令牌 audience 指向自己，经 Keycloak 换发后应用 B 只拿到 aud=B、scope 更窄的新令牌。" >}}

> 💡 **译注**：为什么不能把应用 A 的令牌直接转发给应用 B？因为 access token 的 `aud` 声明了「这张票是给谁用的」，B 一旦接受一个 `aud=A` 的令牌，就等于承认「任何持有 A 令牌的调用方都能访问我」，audience 校验形同虚设。Token exchange 的价值在于：它由授权服务器（这里是 Keycloak）重新签发一张 `aud=B`、scope 收窄的新令牌，用户的身份（subject）被保留，但调用链上每一跳的权限都重新定义。这样即使某个服务被攻破，攻击者拿到的也只是那张「只对某一下游有效、几分钟就过期」的令牌，横向移动的窗口被压到最小。

组织内部 realm 中应用之间的 [token exchange 现已完全支持](https://www.keycloak.org/securing-apps/token-exchange)。哪些应用之间可以交换令牌由 Keycloak 管控，包括令牌的吊销以及对用户 consent 的跟踪。

我们还改进了 UI，用来配置哪些应用可以交换令牌、可以交换哪些 scope，使其与其他 grant type 的配置方式保持一致。

![Keycloak 的客户端 Capability config 页面：在 Standard flow、Implicit flow 之外勾选 Standard Token Exchange，即可让该 client 参与令牌交换](https://www.cncf.io/wp-content/uploads/2025/04/unnamed-1-1.jpg)

### 用服务等级指标管理自托管实例

当 Keycloak 承担起应用版图中用户与应用的身份认证时，它就成了基础设施的关键一环。为了避免宕机，你会希望用服务等级指标（SLI）跟踪它的表现。

在 Keycloak 26.1 中，我们[发布了一份指南，说明如何跟踪 Keycloak 实例的可用性、延迟与错误率这三类服务等级指标](https://www.keycloak.org/observability/keycloak-service-level-indicators)，并附带了 Prometheus 查询样例。这些指标刻画的是终端用户所感知到的系统表现。你可以用它们逐日跟踪系统表现、识别性能退化，并把结果与内部目标值对照——这个目标值就叫服务等级目标（SLO）。你也可以用这些指标与利益相关方协商目标值，此时它叫服务等级协议（SLA）；在 DevOps 场景中，它还会被折算成 error budget，覆盖计划内与计划外维护。

在最新的 26.2 版本中，我们还随版本提供了一张[开箱即用的 Grafana dashboard](https://www.keycloak.org/observability/grafana-dashboards)，用于跟踪 SLI 与其他关键指标。每个关键指标都配有详细文档，说明如何发现错误以及如何补救。

### 日志、traces 与 metrics：可观测性的三支柱

排查故障时，可观测性的三大支柱——日志、traces 与 metrics——会引导你找到根因并给出补救方案。

- **日志承载应用行为与安全事件的关键信息。**
  分析日志能帮助管理员发现事件、调查攻击。我们长期支持 JSON 与 syslog 两种结构化日志，最新版本的 [Keycloak 还支持 ECS JSON 日志格式](https://www.keycloak.org/server/logging)，这让 Keycloak 更容易接入那些已经依赖统一日志格式的既有应用版图。

- **Traces 把调用方看到的故障连到根因，比如某个外部系统连接不稳定。**
  Keycloak 提供 OpenTelemetry 格式的 trace，这已经是业界标准，工具支持面很广。对 Keycloak 而言，[它可以追踪所有进来的请求，并把它们与由此触发的活动关联起来](https://www.keycloak.org/observability/tracing)，例如数据库访问、调用外部身份提供商、内部 LDAP 访问，这在故障期间能大幅加速根因分析。

- **Metrics 用来跟踪服务等级指标，并支撑告警与自动扩缩容。** 它们记录系统与用户活动，从登录成功/失败次数，到缓存与数据库连接池的使用率。在 Keycloak 中，指标以广为人知的 Prometheus 格式和 OpenMetrics 格式暴露。[在 Keycloak 26.1 中，我们发布了一份完整的指标与故障排查指南](https://www.keycloak.org/observability/metrics-for-troubleshooting)。26.2 的新特性是支持此前处于 preview 的 [user event metrics](https://www.keycloak.org/observability/event-metrics)。我们还开始支持 exemplar：你可以从某个离群指标或错误率直接跳到对应的已记录 trace，从而定位错误或延迟的根因。

> 💡 **译注**：exemplar 解决的是「指标只能告诉你出了事，不能告诉你为什么」这个断层。传统做法是看到错误率飙升后，再去日志或 trace 系统里按时间窗口大海捞针；而 exemplar 在指标的每个时间序列样本上挂一个指向具体 trace ID 的引用（Prometheus 的 OpenMetrics 格式原生支持），Grafana 里点一下就能从曲线跳到那一条请求的完整链路。代价是采样：不是每个样本都带 exemplar，而且需要后端（Tempo、Jaeger 等）能按 ID 反查。

### 简化的升级与配置

无论部署在 Kubernetes 之内还是之外，Keycloak 的升级与配置都变得更简单了。

- [Keycloak Operator 现在支持滚动更新](https://www.keycloak.org/operator/rolling-updates)，用于 theme 与 provider 的更新，从而避免停机。我们还在继续推进其他场景下的滚动更新。同样的能力也适用于[不使用 Operator 的部署](https://www.keycloak.org/server/update-compatibility)。
- Keycloak 集群现在可以自动组建，不再需要配置 multicast 或 UDP——这在云厂商环境中一直很难做。自 Keycloak 26.1 起，[Keycloak 使用数据库来协调实例，并通过 TCP 在实例之间通信](https://www.keycloak.org/server/caching)。26.2 的新变化是：集群通信的加密自动完成，管理员不需要额外操作。
- Keycloak Operator 现在会自动配置[对应的 Kubernetes NetworkPolicy](https://www.keycloak.org/operator/advanced-configuration#_network_policies)，把内部端口挡在非预期流量之外。对管理员来说又少了一步配置，默认安全性也更好。

### 快进到下一个版本

下一个特性版本计划于 2025 年 6 月发布，相关工作已经在进行中。欢迎加入[我们的论坛与 Slack 频道](https://www.keycloak.org/community)，获取最新消息并参与贡献！

---

## 总结

- **26.2 的两条主线都是「收窄权限」**：管理侧用 Fine-Grained Admin Permissions 把管理权收窄到组或 client 一级，调用侧用 token exchange 把令牌收窄到单一 audience 与最小 scope。前者解决「谁能改配置」，后者解决「谁能访问什么」，两者合起来才是应用层的零信任。
- **SLO 的门槛不在指标，在约定**。26.1 给出 SLI 定义与 Prometheus 查询样例，26.2 补上 Grafana dashboard，剩下的工作是把 SLO 与 error budget 和业务方谈定——文中也明确说这些数字既可以是对内目标（SLO），也可以是和对外的承诺（SLA）。
- **exemplar 是把 metrics 与 traces 缝起来的那根线**。如果你已经在跑 Prometheus + Tempo/Jaeger，建议优先打开 exemplar，它比事后按时间窗口翻日志便宜得多。
- **集群组网方式的改变值得注意**：从 multicast/UDP 换成数据库协调 + TCP，意味着云上部署不再需要特殊网络配置；26.2 又补上了自动加密，但前提是你的实例之间能解析到彼此并放通相应端口。
- **升级路径**：集群通信加密已改为自动完成，不再需要管理员手工配置；Operator 用户可以直接走滚动更新；如果 theme 或 provider 有自定义，先确认它已适配 26.2 的 update-compatibility 策略。
