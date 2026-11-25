# Keycloak 以孵化项目身份加入 CNCF

> 原文标题：Keycloak joins CNCF as an incubating project
> 原文链接：https://www.cncf.io/blog/2023/04/11/keycloak-joins-cncf-as-an-incubating-project/
> 发布日期：2023-04-11

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，**Keycloak 成为 CNCF 孵化项目**。
- Keycloak 是 2014 年由 Bill Burke 与 Stian Thorgersen 创建的 IAM 方案，用一个轻量容器镜像提供完整的认证与授权服务，可直接用于 Kubernetes 上的 SSO 与服务间 token 鉴权。
- 项目已生产使用八年以上，采用者包括 Accenture、CERN、Cisco、Ohio Supercomputing Center、Hitachi、Okta、Quest 等。
- 加入 CNCF 时的量化里程碑：**15,000+ GitHub Stars**、**10,000+ PR**、**21,000+ issue**、**855 位贡献者**、**100+ 次发布**；2022 年 11 月官网月访问量超过 **15 万**。
- 新的 Quarkus 发行版显著改善了配置体验，并降低启动时间、内存占用与依赖数量——这是它得以「云原生化」的关键一步。
- 加入后与另外 **36 个孵化项目**并列，包括 Backstage、Cilium、Istio、Knative、OpenTelemetry 等。

## 导读

这是一则项目晋级公告，但透露出的信息比「又多了一个孵化项目」更具体：Keycloak 用八年时间把自己从 Java 应用服务器上的 IAM 组件，改造成一个能在 Kubernetes 上以 Operator 部署、对 Prometheus 暴露指标、以容器镜像分发的身份基础设施。公告里最值得读的是两处：一是它凭什么被 TOC 接受（生态集成广度与采用者名单），二是它接下来的方向（可用性，尤其是运维层面）。对正在为 Kubernetes 选型身份方案的团队，这篇公告等于一份官方背书加一份待改进清单。

---

[CNCF 技术监督委员会（TOC）](https://www.cncf.io/people/technical-oversight-committee/)已投票通过，接受 Keycloak 成为 CNCF 孵化项目。

[Keycloak](https://www.keycloak.org/) 是一套身份与访问管理（IAM）方案，为应用与 API 提供集中式的认证与授权。它在单个轻量容器镜像里提供完整、开箱即用的 IAM 服务，因此易于部署与扩展。Keycloak 既可用于部署在 Kubernetes 上的基础设施与面向终端用户的应用的单点登录（SSO），也可通过 token 保护服务之间的 API 调用。

Keycloak 由 Bill Burke 与 Stian Thorgersen 于 2014 年创建。该项目在生产环境中的使用已超过八年，使用者包括 Accenture、CERN、Cisco、Ohio Supercomputing Center、Hitachi、Okta、Quest 以及[更多组织](https://github.com/keycloak/keycloak/blob/main/ADOPTERS.md)。项目的关注度增长惊人：2022 年 11 月，keycloak.org 的月访问量超过 150,000；其 GitHub 仓库的 star 数近期也突破了 15,000。

> 「Hitachi 大量使用 Keycloak，因为它是 API 安全的关键组成部分，」Hitachi, Ltd. 董事 Yuichi Nakamura 表示。「我们长期为 Keycloak 贡献 API 安全相关功能，也愿意帮助 Keycloak 项目走完 CNCF 的孵化流程。」

Keycloak 与云原生生态集成良好。它运行在 Kubernetes 上，可用基于 Operator Framework 构建的 Operator 安装；它向 Prometheus 提供指标，并以其他方式与标准 Kubernetes 技术栈集成。CNCF 生态中的许多项目直接与 Keycloak 集成以实现身份与访问，或支持以 OpenID Connect 作为认证机制，其中包括 Argo、Envoy、Jaeger 与 Kubernetes。

> 「Keycloak 是一个被广泛使用且仍在演进的开源项目，它让开发者可以把应用的安全部分委托出去，不必自己操心认证机制，也不必理解密码学或如何安全地存储口令，」CNCF CTO Chris Anisczyck 表示。「我们很高兴又一个以安全为聚焦点的项目进入 CNCF，也期待培育其社区成长。」

**关键里程碑：**

- GitHub Stars 15,000+
- Pull Request 10,000+
- Issue 21,000+
- 贡献者 855 位
- 发布 100+ 次

> 「Keycloak 新的 Quarkus 发行版带来了显著改善的配置体验，并在启动时间、内存占用和依赖数量上大幅缩减，」Keycloak 联合创始人兼项目负责人、Red Hat 高级首席软件工程师 Stian Thorgersen 表示。「我们将继续聚焦可用性，持续让 Keycloak 的大规模部署与运维变得更简单、更云原生。尽管我们才刚起步，过去一年已经带来了很大的改进。」

展望未来，项目维护者计划聚焦于可用性，尤其是运维层面，并致力于提供真正解决实际问题的价值，让 Keycloak 作为 IAM 方案更易集成、更易使用。

> 「我们非常高兴加入 CNCF，并继续把 Keycloak 打造成更健壮的云原生身份与访问管理方案，」Keycloak 维护者、Hitachi 高级工程师 Takashi Norimatsu 表示。「在社区的支持下，我们将继续改进 OAuth 2.0 与 OpenID Connect 等特性，帮助用户实现更高水平的 API 安全。」

作为 CNCF 托管项目，Keycloak 隶属于一个与其技术利益一致的中立基金会，并归属于更大的 Linux Foundation——后者提供治理、市场支持与社区推广。该项目与另外 36 个[孵化技术](https://www.cncf.io/projects/)并列，包括 Backstage、Cilium、Istio、Knative、OpenTelemetry 等。关于各成熟度级别的要求，请参阅 [CNCF 毕业标准](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

> 💡 **译注**：为什么「换掉底层运行时」会被当成里程碑写进晋级公告？因为 Quarkus 发行版改变的不只是启动速度，而是 Keycloak 的部署形态：老版本基于 WildFly，启动慢、内存占用高，扩缩容时的冷启动代价明显；Quarkus 版本把启动压到秒级、把内存压下来，才让「按需扩缩的认证服务」在 Kubernetes 上真的成立。身份服务是所有请求的必经之路，它的冷启动和内存开销会直接放大到整个集群——所以这类「实现层重构」在基础设施项目里通常比新功能更重要。

---

## 总结

- 晋级的是**孵化（incubating）**，不是毕业。公告里那句「尽管我们才刚起步」是维护者自己的定位，别把它读成成熟度背书。
- 被 TOC 接受的理由集中在两点：生态集成广（Kubernetes Operator、Prometheus 指标、Argo/Envoy/Jaeger/Kubernetes 的 OIDC 集成）与采用者真实（八年生产使用）。
- 855 位贡献者、100+ 次发布这类数字的意义在于社区健康度，而不在于功能多少；它们解释了为什么一个 IAM 项目能维持长期迭代。
- 接下来的重点被明确写成「可用性，尤其是运维层面」——也就是说，功能不是短板，大规模部署与日常运维才是。
- 对选型者最实用的两条线索：Quarkus 发行版带来的资源与启动改善，以及它对 OIDC/OAuth 2.0 的支持使其能作为既有 Kubernetes 技术栈的统一身份层。
