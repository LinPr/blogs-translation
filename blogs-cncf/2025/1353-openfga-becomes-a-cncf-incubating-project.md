# OpenFGA 成为 CNCF 孵化项目

> 原文标题：OpenFGA Becomes a CNCF Incubating Project
> 原文链接：https://www.cncf.io/blog/2025/11/11/openfga-becomes-a-cncf-incubating-project/
> 发布日期：2025-11-11

---

## 核心要点

- **2025-11-11**，CNCF 技术监督委员会（TOC）投票通过，OpenFGA 从 Sandbox 升为孵化项目；它于 **2022 年 9 月**以 Sandbox 身份加入。
- OpenFGA 受 Google 的 Zanzibar 启发，实现**基于关系的访问控制（ReBAC）**，把授权逻辑从应用代码中抽出来，变成一次外部 API 调用。
- 项目由 Okta 员工开发，是 Auth0 FGA 商业产品的底座；已有 **37 家公司**公开声明在生产环境使用它。
- 一年内新增能力包括：Python / Java SDK、VS Code 与 IntelliJ 集成、支持模型测试的 CLI、Grafana Labs 捐赠的 SQLite 存储适配器、TwinTag 贡献的 MySQL 适配器，以及 `ListObjects` / `ListUsers` 两个关系查询端点。
- 里程碑数据：**4,300+ GitHub Stars**、2,246 个 PR、459 个 Issues、89 个 Release、96 位贡献者（跨仓库 652 位）。
- 后续路线图聚焦：Ruby / Rust / PHP SDK、AuthZen 标准支持、开源 playground 工具、流式 API 端点、以及更完善的写冲突处理。

## 导读

权限判断大概是每个后端团队都写过、又都写错过的代码。它会随着业务长出十几种分支判断，散落在几十个 service 里，最后没人敢改——这就是 OpenFGA 想解决的问题：把「谁能对什么做什么」从代码里搬出来，变成一份可测试、可审计的关系模型，由一个独立服务来回答。这篇文章是它晋级 CNCF 孵化的公告，但真正值得读的是中间那段能力清单：SQLite/MySQL 存储适配器、关系查询端点、缓存实现——这些才是「能不能真的上生产」的分水岭。如果你正在评估外部化授权方案，这篇文章给不了完整答案，但能让你知道它现在走到了哪一步。

---

[CNCF 技术监督委员会](https://www.cncf.io/people/technical-oversight-committee/)（TOC）已投票通过，接受 OpenFGA 成为 CNCF 孵化项目。

## OpenFGA 是什么？

[OpenFGA](https://openfga.dev/) 是一个授权引擎，解决的问题是在现代软件应用中、以规模化方式实现复杂的访问控制。受 Google 全球访问控制系统 Zanzibar 的启发，OpenFGA 采用**基于关系的访问控制（Relationship-Based Access Control，ReBAC）**。这让开发者可以依据用户与对象之间的关系来定义权限（例如谁可以查看哪份文档）。它作为一个带 API 和多种 SDK 的外部服务，把授权逻辑集中并从应用代码中抽象出来。这种关注点分离极大提升了开发效率——安全实现被简化，访问规则在所有服务之间保持一致、可扩展、易于审计，从而为构建分布式系统的开发者解决了一个关键的复杂性难题。

下图是一次授权检查经过的环节：

{{< figure src="/images/posts/cncf/1353-openfga-becomes-a-cncf-incubating-project/01-check-path.svg"
    caption="SDK 把问题发给 OpenFGA server，server 按已存储的授权模型对关系元组求值，元组本身落在可替换的存储适配器里。" >}}

> 💡 **译注**：ReBAC 与 RBAC 的根本差别在「权限挂在谁身上」。RBAC 把权限挂在角色上，问的是「你这个角色能不能读」；ReBAC 直接把权限表达成图上的路径，问的是「你和这份文档之间有没有一条 `viewer` 的边」——可以是直接授予，也可以是「你是这个 team 的 member，team 是 folder 的 owner，folder 是 document 的 parent」。后者能自然表达「分享给某个人」这种 RBAC 需要爆炸式建角色的场景，代价是每次判断都要在图上求值，所以缓存和查询能力（`ListObjects`）才成了生产可用的关键。

## OpenFGA 的历史

OpenFGA 由一组 Okta 员工开发，是 Auth0 FGA 商业产品的基础。

该项目于 2022 年 9 月[被接受](https://www.cncf.io/projects/openfga/)为 CNCF Sandbox 项目。自那以后，它被数百家公司部署，并收到大量贡献。一些重要时刻与更新包括：

- 37 家公司在[公开列表](https://github.com/openfga/community/blob/main/ADOPTERS.md)中声明在生产环境使用它。
- 来自 Grafana Labs 和 GitPod 的工程师成为正式维护者。
- OpenFGA 受邀在 KubeCon + CloudNativeCon Europe 2025 的 Maintainer's track 上进行分享。
- MySQL 存储适配器由 [TwinTag](https://twintag.com/) 贡献，SQLite 存储适配器由 [Grafana Labs](https://grafana.com/) 贡献。
- OpenFGA 自 2023 年 4 月起每月举办[社区会议](https://www.youtube.com/watch?v=7HG0ajwhsIw&list=PLUR5l-oTFZqUneyHz-h4WzaJssgxBXdxB)。
- 若干开发者体验改进，例如：
  - 新增 Python 和 Java SDK
  - VS Code 与 IntelliJ 的 IDE 集成
  - 一个支持模型测试的 CLI
  - 由 [Maurice Ackel](https://www.linkedin.com/in/maurice-ackel/) 捐赠给项目的 Terraform Provider
- 过去一年发布了新的缓存实现以及多项性能改进。
- OpenFGA 还新增了 [`ListObjects` 端点](https://openfga.dev/docs/interacting/relationship-queries)，用于检索某个用户与某资源存在特定关系的所有资源。此外，OpenFGA 新增了 `ListUsers` 端点，用于检索与某资源存在特定关系的所有用户。

此外，OpenFGA 与多个 CNCF 项目集成：

- [OpenTelemetry](https://opentelemetry.io/)，用于[追踪与遥测](https://github.com/openfga/js-sdk/blob/main/docs/opentelemetry.md)
- [Helm](https://helm.sh)，用于[部署](https://github.com/openfga/helm-charts)
- Grafana 仪表盘，用于[监控](https://github.com/openfga/openfga/blob/main/telemetry/grafana/dashboards/openfga.json)
- [Prometheus](https://prometheus.io/)，用于[指标采集](https://github.com/openfga/openfga/blob/main/telemetry/prometheus/prometheus.yml)
- [ArtifactHub](https://artifacthub.io/)，用于[分发 Helm chart](https://artifacthub.io/packages/helm/openfga/openfga)

## 维护者视角

"看到企业在生产环境中成功部署 **OpenFGA**，证明了它作为授权方案的可行性。我们现在关注的是增长。**CNCF 孵化**带来了更高的**可信度与可见度**——吸引更广泛的贡献者，并帮助确保长期可持续性。我们预期这一阶段能支持我们共同打造那个云原生生态可以持续信任的、权威且集中的**细粒度授权**服务。"

—— **Andres Aguiar**，OpenFGA 维护者、Okta 产品总监

"当 Grafana 采用 OpenFGA 时，社区的欢迎程度令人难以置信，我们也很幸运能就 SQLite 支持等增强功能展开协作。我们很高兴与 CNCF 一起推动 OpenFGA 平台的持续演进。"

—— **Dan Cech**，Grafana Labs 杰出工程师

## TOC 的声音

"授权是分布式系统中最复杂、最关键的问题之一，而 OpenFGA 提供了一个干净、可扩展、开发者真的能落地的方案。它的 ReBAC 模型与 API-first 思路简化了团队思考访问控制的方式，把层层自定义逻辑从应用中移走。在尽职调查过程中最打动我的是项目的势头——强劲的社区增长、多元的维护者、真实的生产部署。OpenFGA 正在快速成为安全云原生应用的基础构件。"

—— **Ricardo Aravena**，CNCF TOC Sponsor

"作为 OpenFGA 孵化的 TOC Sponsor，我有机会与维护者紧密合作，亲眼看到他们深厚的技术严谨性与对卓越的坚持。OpenFGA 体现了推动 CNCF 生态前行的那种深思熟虑的工程与协作。通过开发者友好的 API 把授权外部化，OpenFGA 让团队能够以与基础设施相同的敏捷度来扩展安全能力。在整个孵化过程中，维护者对反馈的响应极为及时、处理极为精确，展现了项目的成熟度与进一步被广泛采用的准备程度。凭借不断增长的采用和扎实的技术基础，我很期待 OpenFGA 社区继续扩展能力，帮助组织加强云原生环境中的访问控制。"

—— **Faseela Kundattil**，CNCF TOC Sponsor

## 主要组件

项目的一些主要组件包括：

- OpenFGA server，设计目标是以规模化方式快速应答授权请求
- Go、.NET、JS、Java、Python 的 SDK
- 一个用于与 OpenFGA server 交互、并测试授权模型的 CLI
- 用于部署到 Kubernetes 的 Helm Charts
- 与 VS Code、JetBrains 的集成

## 重要里程碑

- 4,300+ [GitHub Stars](https://github.com/openfga/openfga/stargazers)
- 2,246 个 [Pull Requests](https://github.com/openfga/openfga/pulls)
- 459 个 [Issues](https://github.com/openfga/openfga/issues)
- 96 位[贡献者](https://github.com/openfga/openfga/graphs/contributors)，跨仓库共 652 位
- 89 个 [Release](https://github.com/openfga/openfga/releases)

## 展望

OpenFGA 是一个数据库，而与任何数据库一样，针对每一种查询类型都有持续的性能改进工作要做。[路线图](https://github.com/orgs/openfga/projects/1)的未来目标包括：让维护者更容易为 SDK 做贡献；推出 Ruby、Rust 和 PHP 的新 SDK；增加对 AuthZen 标准的支持；增加新的可视化选项并开源 OpenFGA playground 工具；改进可观测性；增加流式 API 端点以获得更好性能；以及加入更健壮的错误处理与新的写冲突选项。

你可以[在这里](https://openfga.dev/)进一步了解 OpenFGA。

作为 CNCF 托管的项目，OpenFGA 归属于一个与自身技术利益一致的中立基金会，同时也属于更大的 Linux Foundation，后者提供治理、市场支持与社区外联。OpenFGA 加入了这些孵化阶段的技术项目：Backstage、Buildpacks、cert-manager、Chaos Mesh、CloudEvents、Container Network Interface（CNI）、Contour、Cortex、CubeFS、Dapr、Dragonfly、Emissary-Ingress、Falco、gRPC、in-toto、Keptn、Keycloak、Knative、KubeEdge、Kubeflow、KubeVela、KubeVirt、Kyverno、Litmus、Longhorn、NATS、Notary、OpenFeature、OpenKruise、OpenMetrics、OpenTelemetry、Operator Framework、Thanos 和 Volcano。关于每个成熟度级别的要求，请访问 [CNCF 毕业标准](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

---

## 总结

- **它解决的不是「认证」而是「授权」**：谁是谁由你的 IdP 负责，能不能读这份文档由 OpenFGA 回答——两者边界清楚，别指望它替你做登录。
- **迁移的真实成本在建模**，不在部署。Helm chart 十分钟能装好，但把散落在代码里的 `if user.role == 'admin'` 改写成关系模型，是一次需要业务方参与的重构。
- **生产就绪的关键信号是存储与查询**：SQLite / MySQL 适配器、`ListObjects` / `ListUsers`、新的缓存实现——这三样决定了它能否撑住「列出我能看的所有文档」这类真实需求，而不是只有单点 `Check`。
- **生态已经成形**：OpenTelemetry 追踪、Prometheus 指标、Grafana 仪表盘、Helm chart、Terraform Provider 都有，接入现有可观测体系不需要自己造轮子。
- 需要注意边界：路线图里的 AuthZen、流式 API、写冲突选项**都还没落地**，如果你现在就需要这些能力，得先确认版本。

一句话：如果你正在被「越写越复杂的权限判断」拖住，OpenFGA 值得做一次概念验证；但请把它当成一次数据建模项目来立项，而不是一次组件安装。
