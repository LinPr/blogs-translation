# Linkerd 2.10 发布：extensions、opaque ports、多集群 TCP，还有更多

> 原文标题：Announcing Linkerd 2.10: extensions, opaque ports, multi-cluster TCP, and more!
> 原文链接：https://www.cncf.io/blog/2021/03/11/announcing-linkerd-2-10-extensions-opaque-ports-multi-cluster-tcp-and-more/
> 发布日期：2021-03-11
> 原文作者：William Morgan

---

## 核心要点

- Linkerd 2.10 引入**可插拔 extensions**，把 Prometheus、Grafana、dashboard 等非核心组件从控制面移出，默认控制面启动内存从 2.9 的约 **500MB** 降到 **200MB**。
- 默认随 2.10 提供三个 extension：`viz`（集群内指标栈）、`multicluster`（跨集群通信）、`jaeger`（分布式追踪采集与 UI）。
- 多集群支持从「仅 HTTP」扩展到**所有 TCP 连接**，安全性与透明性保证与 pod-to-pod 通信一致。
- 新增**opaque ports**：显式声明某端口跳过协议探测、直接代理，从而把 mTLS 与指标覆盖到此前无法处理的流量（典型如非 TLS 的 MySQL 连接）。
- 代理默认使用 TLS 1.3（保留 TLS 1.2 以兼容旧代理版本），并新增仅限 loopback 访问的 `/shutdown` 管理端点，供批处理任务优雅终止代理。
- 该版本由 50 多位贡献者参与；下一个稳定版的重点是给 Linkerd 引入 **policy**，在 mTLS 基础上进一步加强安全姿态。

## 导读

这是一篇版本发布公告，回答「2.10 相比 2.9 变了什么」。三个实质变化：控制面模块化（extensions）、多集群从 HTTP 扩到全 TCP、以及 opaque ports 这个补丁式的协议探测逃生口。其余是长串的修复与运维改进，其中 `/shutdown` 端点、PodDisruptionBudget、外部证书自动刷新这几项对生产环境意义更大。读完后你能判断升级后该先开哪个 extension、什么流量需要标成 opaque port，以及为什么 2.10 的控制面资源占用能砍掉一半以上。

---

我们非常高兴地宣布 Linkerd 2.10 发布，这是迄今为止最好的 Linkerd 版本！这个版本为 Linkerd 增加了可插拔的 *extensions*，并把非关键组件搬进按需启用的 extension，从而大幅缩小默认控制面的体积。2.10 还把 Linkerd 无缝、安全的多集群支持扩展到所有 TCP 连接，而不只是 HTTP。最后，Linkerd 2.10 增加了 *opaque ports*，作为把 Linkerd 的覆盖范围延伸到某些与协议探测不兼容场景的一种方式。

这个版本包含了 50 多位贡献者的辛勤工作。特别感谢 [Lutz Behnke](https://github.com/cypherfox)、[Björn Wenzel](https://github.com/DaspawnW)、[Filip Petkovski](https://github.com/fpetkovski)、[Simon Weald](https://github.com/glitchcrab)、[GMarkfjard](https://github.com/GMarkfjard)、[hodbn](https://github.com/hodbn)、[Hu Shuai](https://github.com/hs0210)、[Jimil Desai](https://github.com/jimil749)、[jiraguha](https://github.com/jiraguha)、[Joakim Roubert](https://github.com/joakimr-axis)、[Josh Soref](https://github.com/jsoref)、[Kelly Campbell](https://github.com/kellycampbell)、[Matei David](https://github.com/mateiidavid)、[Mayank Shah](https://github.com/mayankshah1607)、[Max Goltzsche](https://github.com/mgoltzsche)、[Mitch Hulscher](https://github.com/mhulscher)、[Eugene Formanenko](https://github.com/mo4islona)、[Nathan J Mehl](https://github.com/n-oden)、[Nicolas Lamirault](https://github.com/nlamirault)、[Oleh Ozimok](https://github.com/oleh-ozimok)、[Piyush Singariya](https://github.com/piyushsingariya)、[Naga Venkata Pradeep Namburi](https://github.com/pradeepnnv)、[rish-onesignal](https://github.com/rish-onesignal)、[Shai Katz](https://github.com/shaikatz)、Takumi Sue、[Raphael Taylor-Davies](https://github.com/tustvold) 和 [Yashvardhan Kukreja](https://github.com/yashvardhan-kukreja) 的付出！

## Extensions

在 Linkerd 2.10 中，随着 *extensions* 的引入，Linkerd 控制面变得模块化、可扩展。Extensions 是按需启用、作为 Linkerd 控制面一部分运行的软件组件。2.10 的默认控制面现在只保留运行所需的最小集合，Prometheus、Grafana、dashboard 以及其他非关键遥测组件被打包成 `viz` extension。这一改动让默认 Linkerd 控制面启动时从 Linkerd 2.9 的 **~500mb** 降到 **200mb**！

2.10 默认随附三个 extension：

- **viz**，包含集群内指标栈：Prometheus、Grafana、dashboard 等；
- **multicluster**，包含跨集群通信的机制；
- **jaeger**，包含 Jaeger 分布式追踪采集器与 UI。

转向 extensions 有两个目的：第一，它让 Linkerd 采用者能精确选择要在集群上安装 Linkerd 的哪些部件——这是一个很常见的需求，尤其是对已经有集群外指标管道的用户。

第二，extensions 让 Linkerd 社区能够构建 Linkerd 专属的 operator 与 controller，而不必修改 Linkerd CLI 核心。Extensions 可以来自任何地方，而由于这些 extension 融入 Linkerd 的 CLI，它们「感觉」就像 Linkerd 的一部分。

更多内容见 [关于 Linkerd Extensions 的完整博客文章](https://linkerd.io/2021/03/01/linkerd-2.10-and-extensions/)。

## 为所有 TCP 连接提供无缝、安全的多集群

多集群支持[在 Linkerd 2.8 中引入](https://linkerd.io/2020/06/09/announcing-linkerd-2.8/)，它让 Linkerd 能跨集群边界连接 Kubernetes 服务，方式是安全的、对应用完全透明的，且不依赖底层网络的拓扑。但直到现在，这个能力只限于 HTTP 连接。在 Linkerd 2.10 中，[Linkerd 的多集群特性](https://linkerd.io/2/features/multicluster/)已扩展到所有 TCP 连接，并具备与 Linkerd 的 pod 到 pod 通信相同的安全性与透明性保证。

想试试？装上 `multicluster` extension 就行！

> 💡 **译注**：为什么从「仅 HTTP」扩到「全 TCP」是个大改动？因为 Linkerd 的多集群网关在跨集群转发时需要知道「这条连接对应哪个目标服务」，而 HTTP 能靠 `:authority`、path 之类的请求元数据把流量路由到具体 Service；裸 TCP 没有这层信息，只能靠网关上的端口与 Service 的确定性映射来决定发往哪里。换句话说，HTTP 时代是「按请求路由」，TCP 时代变成「按连接 + 端口映射路由」，粒度更粗但覆盖面大得多——这也解释了为什么它需要单独的 `multicluster` extension 与网关类型支持。

## Opaque ports

2.10 增加了一个新的 *opaque ports* 特性，扩展 Linkerd 处理特定类型流量的能力。opaque port 就是 Linkerd 会代理、但**不**做协议探测的端口。协议探测是 Linkerd 简单易用的关键，但某些类型的流量与之不兼容，最常见的是使用非 TLS 的 MySQL 连接。在 Linkerd 2.9 及更早版本中，这些情况是通过在代理层面直接跳过处理来应对的。在 Linkerd 2.10 中，用户可以把这些连接显式标记为 opaque port，Linkerd 会在不尝试协议探测的前提下代理它们。这让 Linkerd 能在此前无法处理的场景里应用透明 mTLS 与指标采集等能力。

更多内容见关于 [Linkerd 中 opaque ports](https://linkerd.io/2021/02/23/protocol-detection-and-opaque-ports-in-linkerd/)的完整博客文章。

## 还有非常多

Linkerd 2.10 还有一长串其他改进、性能增强与 bug 修复，包括：

- 代理升级使用 TLS 1.3（为兼容旧版代理，对 TLS 1.2 的支持仍然开启）
- 修复了一个问题：入向代理可能拒绝来自旧版代理（stable-2.8.x 那一代）的、经 mesh 处理的 HTTP/1 请求
- 新增 `/shutdown` 管理端点，只能通过 loopback 网络访问，让批处理任务可以在完成时优雅终止代理
- 为控制面组件增加 PodDisruptionBudget，避免在干扰事件中它们被同时全部终止
- 修复了 proxy-injector、sp-validator 与 tap APIServer 在证书由外部提供（例如通过 cert-manager）时不会自动刷新证书的问题
- 引入 `linkerd identity` 命令，用于获取被注入 Pod 的 TLS 证书
- 新增 `linkerd viz list` 命令，用于列出开启了 tap 的 Pod
- 支持 LoadBalancer 之外类型的多集群网关
- Docker 镜像托管迁移到 `cr.l5d.io` registry
- 以及非常非常多的其他改动。

详见[完整发布说明](https://github.com/linkerd/linkerd2/releases/tag/stable-2.10.0)。

## Linkerd 的下一步

Linkerd 背后的势头持续让我们惊讶。像 **Elkjøp**（见案例研究「[一家 40 亿美元零售商如何构建由 Linkerd 驱动的企业级 Kubernetes 平台](https://www.cncf.io/blog/2021/02/19/how-a-4-billion-retailer-built-an-enterprise-ready-kubernetes-platform-powered-by-linkerd/)」）、**Giant Swarm**、**PlexTrac** 和 **Mythical Games** 等公司，加入了 **HP**、**H-E-B**、**Microsoft**、**Clover Health**、**Mercedes Benz**、**Subspace** 以及更多近期采用者之列。新成立的 [Linkerd 指导委员会](https://linkerd.io/2021/01/28/announcing-the-linkerd-steering-committee/)由大规模运行 Linkerd 的生产用户组成，正在积极向维护者提供反馈与指引。最后，Linkerd 被评为 [2020 年度最佳开源 DevOps 工具](https://devops.com/buoyant-wins-tech-ascension-award-recognizing-linkerd-service-mesh-as-best-open-source-devops-tool-of-2020/)。

但我们才刚刚开始。在下一个稳定版中，我们会专注于把 *policy* 带到 Linkerd，以 mTLS 为基础，进一步增强各地 Kubernetes 应用的安全姿态。

服务网格不必复杂，安全也不必高摩擦。Linkerd 的未来建立在这两个信念之上，我们希望它们也能与你产生共鸣。

## 今天就试试！

准备好试 Linkerd 了吗？一直通过[每周 edge 版本](https://linkerd.io/2/edge)跟踪 2.x 分支的朋友，已经看到过这些特性在跑。无论如何，你都可以通过运行下面的命令下载稳定的 2.10 版本：

`curl https://run.linkerd.io/install | sh`

用 Helm？见我们的[用 Helm 安装 Linkerd 指南](https://linkerd.io/2/tasks/install-helm/)。要从更早的版本升级？我们也准备好了：见 [Linkerd 升级指南](https://linkerd.io/2/tasks/upgrade/)，了解如何使用 `linkerd upgrade` 命令。

## Linkerd 属于所有人

Linkerd 是一个社区项目，由[云原生计算基金会](https://www.cncf.io/)托管。Linkerd [承诺开放治理](https://linkerd.io/2019/10/03/linkerds-commitment-to-open-governance/)。如果你有功能需求、问题或意见，欢迎加入我们快速成长的社区！Linkerd 托管在 [GitHub](https://github.com/linkerd/) 上，我们在 [Slack](https://slack.linkerd.io/)、[Twitter](https://twitter.com/linkerd) 和[邮件列表](https://linkerd.io/2/get-involved/)上都有活跃社区。来一起玩吧！

---

## 总结

- 升级 2.10 后你会立刻失去 dashboard 与 Prometheus——它们搬到了 `viz` extension 里，需要显式安装。这是「控制面瘦身」的代价，也是最常见的升级后误判。
- 200MB 与 500MB 的差别不只是内存数字：非关键组件从「必须随控制面启动」变成「按需安装」，意味着控制面故障域更小，也便于已有外部指标管道的团队完全跳过 `viz`。
- opaque ports 是协议探测的逃生口，不是性能优化开关。把它用在正常可探测的端口上，会失去按请求级别的指标与路由能力。
- 多集群 TCP 的粒度比 HTTP 粗：HTTP 能按请求元数据路由，裸 TCP 只能靠网关端口与服务的映射，因此设计跨集群拓扑时要预留端口规划。
- 那几条「小修复」其实更值得关注：PodDisruptionBudget 防止干扰事件里控制面被一次性终止，外部证书自动刷新影响 cert-manager 用户，`/shutdown` 端点让批处理任务的代理退出变得干净。
- 下一个版本重点是 policy。如果安全是你的主要诉求，2.10 提供了 mTLS 与 opaque ports 这个基础，但细粒度授权还在路上。
