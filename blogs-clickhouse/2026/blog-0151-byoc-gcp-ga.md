# Google Cloud 上的 ClickHouse BYOC 正式可用

> 原文标题：ClickHouse BYOC on Google Cloud  now Generally Available
> 原文链接：https://clickhouse.com/blog/byoc-gcp-ga
> 发布日期：2026-04-06
> 原文作者：Aashish Kohli and Yiyang Shao

---

## 核心要点

- ClickHouse BYOC（Bring Your Own Cloud）在 Google Cloud 上**正式 GA**，不需要排队等白名单，也不用单独申请 private preview。
- 架构上把**控制面与数据面拆到两个 VPC**：控制面跑在 ClickHouse 自己的 VPC 里（负责编排、扩缩容、升级、监控、计费，从不接触查询数据），数据面完整跑在客户的 Google Cloud 项目内。
- 控制面通过 **Tailscale 零信任隧道**访问客户环境，仅出站、加密、且只承载编排流量；有支持权限的 ClickHouse 工程师只能看系统表，会话有时间限制并留审计。
- 开通走**三步 Terraform 流程**：建 IAM 角色与信任关系（最小权限）→ 在 BYOC 控制台选 region/VPC CIDR/AZ → 创建服务并指定 CPU/内存与副本数。
- 能力覆盖 **SharedMergeTree**、托管备份恢复（落在你自己的 GCS bucket）、水平/垂直扩缩容、Auto Idling、Warehouses 的算力-算力分离、Prometheus/Grafana/AlertManager、Datadog 集成、VPC Peering 与 Private Service Connect。
- 升级由 **ArgoCD** 在后台完成，数据库升级采用 [make-before-break](https://clickhouse.com/blog/make-before-break-faster-scaling-mechanics-for-clickhouse-cloud) 策略：先加新副本再摘旧副本，可选 Fast / Regular / Slow 三个发布通道。

## 导读

这篇是产品公告：ClickHouse BYOC 这套「控制面归 ClickHouse、数据面归你」的部署形态，从 AWS 扩展到了 Google Cloud，并且直接 GA。文章没有讲技术细节，但对理解 BYOC 的边界足够：哪些组件跑在你项目里、控制面怎么穿进来、数据会不会出边界、开通要几步、升级由谁做。如果你关心的是「数据驻留」与「托管便利」能不能兼得，以及多云团队怎么在 BigQuery/Pub/Sub 同一个 IAM 与 VPC 边界内放一层高性能 OLAP，这篇文章给出了官方答案。

---

自 [AWS 上的 BYOC 发布](https://clickhouse.com/blog/announcing-general-availability-of-clickhouse-bring-your-own-cloud-on-aws)以来，我们看到不少组织采用它，原因很直接：他们想要完全托管的 ClickHouse 服务所带来的运维简洁性，但数据必须留在自己的云账号里。随着今天的发布，Google Cloud 用户也能得到同样的东西——不用排队，也不用申请 private preview 访问权限。

## 什么是 BYOC？ {#what_is_byoc}

BYOC 把控制面和数据面拆到各自独立的 VPC 里。

- **ClickHouse 托管的控制面**：跑在 ClickHouse 自己的 VPC 中，负责编排、扩缩容、升级、监控与计费。它**从不接触你的查询数据**。
- **你的数据面**：完整跑在你的 Google Cloud 项目里。你的 GKE 集群、ClickHouse 服务端、对象存储（Google Cloud Storage）、备份与指标，全部位于你的账号边界之内。

控制面通过 Tailscale 零信任隧道与你的环境通信——**仅出站、加密，且作用域只限编排流量**。拥有支持权限的 ClickHouse 工程师被限制在系统表范围内，会话有时间限制并可审计。

结果是：你得到一套完全托管的服务，同时不必放弃数据驻留。

## 为什么是 Google Cloud？ {#why_google_cloud}

Google Cloud 承载着相当大比例的企业数据基础设施。跑着 BigQuery、Dataflow 和 Pub/Sub 管道的组织，自然希望自己的高性能 OLAP 层也在同一个环境里——同样的 IAM 原语、同样的 VPC 管控、同样的合规边界。

Google Cloud 上的 BYOC 让 ClickHouse 成为那个环境里的原生组件。你的服务跑在 GKE 上，数据与备份存在你自己的 GCS bucket 里，并通过私有网络与 Google Cloud 的其余工作负载连接——没有任何数据跨越账号或项目边界。

ClickHouse BYOC 已在所有 ClickHouse Cloud 的 Google 公有 region 可用。后续我们会把支持扩展到更多 Google Cloud region。

## 初始设置 {#initial_set_up}

开通使用基于 Terraform 的三步设置：

**1. 账号设置**：运行一个 Terraform module，创建 BYOC controller 在你的 Google Cloud 项目里管理基础设施所需的 IAM 角色与信任权限。我们遵循最小权限原则——controller 只拿到开通与维护集群所必需的东西。

**2. 基础设施供应**：在 ClickHouse BYOC 控制台里选择 Google Cloud region、配置 VPC CIDR 网段、对齐可用区。**我们建议为 BYOC 单独开一个 Google Cloud 项目**——这样成本归属清晰，资源隔离边界也清楚。

**3. 创建服务**：指定服务名，选择 BYOC 环境与 region，挑选 CPU/内存配比，并为高可用配置副本数。你的 GKE 集群、ClickHouse 节点与监控栈会被自动供应。

如果你有自定义网络需求，或希望与已有的 VPC 集成，请联系 ClickHouse Support——我们支持这类配置的定制化开通。

## 包含哪些能力 {#whats_included}

Google Cloud 上的 BYOC 提供运行生产级 ClickHouse 工作负载所需的完整能力：

- **SharedMergeTree**，用于高效的分布式存储
- **托管备份与恢复**：存放于你的 GCS bucket，永不离开你的项目
- **垂直与水平扩缩容**：按工作负载调整副本数与节点规格
- **Auto Idling / Wake up**：在空闲时段自动进入 idle 以降成本
- 通过 [Warehouses](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud) 实现**算力-算力分离**——把不同的查询工作负载隔离到各自的计算组
- **Prometheus / Grafana / AlertManager** 监控栈
- **Datadog 集成**，面向已有集中式可观测性管道的团队
- **VPC Peering 与 Private Service Connect**，用于企业网络配置

## 升级与维护 {#upgrades_and_maintenance}

ClickHouse 会在后台通过 ArgoCD 同时处理 ClickHouse 数据库升级与配套基础设施升级（Kubernetes operator、Istio、监控组件）。数据库升级遵循 [make-before-break 策略](https://clickhouse.com/blog/make-before-break-faster-scaling-mechanics-for-clickhouse-cloud)：先加入更新后的副本，再摘除旧副本，从而把中断降到最低。你可以选择 Fast、Regular 或 Slow 发布通道，升级会与配置好的维护窗口对齐。

> 💡 **译注**：BYOC 的「数据不出边界」承诺之所以成立，关键不在合同而在网络拓扑。控制面与数据面各在独立 VPC，中间只有一条 Tailscale 出站隧道，而且隧道里跑的只有编排指令——GKE 的 provision 调用、扩缩容决策、升级调度。查询流量（客户端 → ClickHouse 节点 → GCS）根本不经过 ClickHouse 的 VPC。所以「数据驻留」在这里是可验证的结构性事实：即便控制面被完全攻破，攻击者也只能发指令，读不到数据。理解这一点，才能判断 BYOC 与你自建 ClickHouse 的运维边界到底差在哪里——差的是控制面那套编排/升级/监控，而不是数据面。

---

## 立即开始

Google Cloud 上的 BYOC 现在已经可用。联系我们的支持团队或你的客户团队，安排一次引导式开通。BYOC 文档详细覆盖了完整架构、安全模型与配置选项。

[阅读 BYOC 文档](https://clickhouse.com/docs/cloud/reference/byoc/overview?loc=blog-cta-320-get-started-today-read-the-byoc-documentation&utm_blogctaid=320)

---

## 总结

- **BYOC 的本质是把「运维」与「数据」切开卖**：你买的是控制面提供的托管体验（编排、扩缩容、升级、监控、计费），付出的是在自己云账号里保持一套数据面的运维边界。
- **边界靠拓扑而非承诺保证**：控制面在独立 VPC，唯一通路是仅出站的 Tailscale 隧道，作用域限定为编排流量；支持会话限时且可审计。
- **建议单独开项目**：成本归属与资源隔离都更干净，这是官方明确给的建议，不只是最佳实践的美化说法。
- **能力不是精简版**：SharedMergeTree、Warehouses 的算力分离、Auto Idling、VPC Peering / Private Service Connect 都在，说明 BYOC 与托管版的能力差距主要在「谁持有账号」而不是「谁跑哪些特性」。
- **升级策略值得抄**：make-before-break 加三个发布通道加维护窗口，是托管数据库升级的标准答案——先加后减，永远不在副本数不足时继续推进。
