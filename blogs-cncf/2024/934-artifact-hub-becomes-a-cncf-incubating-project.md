# Artifact Hub 成为 CNCF 孵化项目

> 原文标题：Artifact Hub becomes a CNCF incubating project
> 原文链接：https://www.cncf.io/blog/2024/09/17/artifact-hub-becomes-a-cncf-incubating-project/
> 发布日期：2024-09-17

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，Artifact Hub 从 Sandbox 晋升为**孵化（Incubating）**项目。
- 它解决的是「用通用搜索引擎找不到 Helm chart」这个问题：通过面向特定制品类型的定向检索，把云原生制品的发现、安装、发布集中到一处。
- 支持的制品类型已达 **26 种**，涵盖 Helm chart、Argo 模板、Backstage 插件、Kyverno / Kubewarden / OPA 策略、KEDA scaler、Tekton 包等，其中大部分来自其他 CNCF 项目。
- 进入 Sandbox 以来，平台上的制品数量增长 **18 倍**；目前收录约 **15k** 个包、**285k** 个版本、**4.1k** 个仓库来源，月均包浏览量约 **70 万**。
- 社区规模：**1.6k** GitHub Star、**41** 位贡献者、**41** 个 release、**2.5k** 注册组织与 **31k** 用户。
- 后续路线图聚焦三件事：接入更多 CNCF 项目制品、补齐文档、继续优化「找到制品并看懂它」的体验。

## 导读

这是一则项目晋升公告，信息密度集中在数字上。Artifact Hub 的起点可以追到 2019 年 KubeCon NA：当时 CNCF 首任执行总监 Dan Kohn 注意到「找云原生制品」这件事没人做，便在一次 KubeCon 上把相关的人凑到一起，产物就是 Artifact Hub，2020 年进入 Sandbox。这篇公告交代了晋升决定、它到底解决了什么问题、Sandbox 期间的四个阶段性成果、当前的关键指标与路线图，最后把它放进 CNCF 孵化项目的完整名单里。如果你曾经为了找一个可用的 Helm chart 在 GitHub 上翻半天，这篇讲的就是那个基础设施为什么值得基金会托管。

---

CNCF 技术监督委员会（TOC）已投票通过，接受 [Artifact Hub](https://artifacthub.io/) 成为 CNCF 孵化项目。

Artifact Hub 是一个基于 Web 的应用，用于查找、安装和发布云原生软件包与配置。用通用搜索引擎去发现 Helm chart 这类有用的云原生制品相当困难。Artifact Hub 通过提供定向检索，让查找制品变得更容易。

> 「Artifact Hub 的诞生是为了把云原生制品的发现集中起来。在 Artifact Hub 之前，人们只能用通用搜索引擎，或者针对某一特定类型的专用搜索引擎（比如如今已废弃的 Helm Hub）来找制品，」Artifact Hub 维护者、SUSE 杰出工程师 Matt Farina 说。「这个体验还有很大改进空间。CNCF 首任执行总监 Dan Kohn 注意到了这个问题，并在 2019 年圣迭戈的 KubeCon + CloudNativeCon North America 上把相关的人聚到一起。Artifact Hub 就诞生于那些对话，并在 2020 年成为 Sandbox 项目。」

它支持的制品类型非常多，包括 Argo 模板、Backstage 插件、容器镜像、CoreDNS 插件、Falco 规则、Headlamp 插件、Helm chart 与插件、Inspektor gadget、KCL 模块、KEDA scaler、Keptn 集成、Knative 客户端插件、Kubectl 插件、KubeArmor 策略、Kubewarden 策略、Kyverno 策略、Meshery 设计、OLM operator、OPA 与 Gatekeeper 策略、OpenCost 插件、Tekton 包，以及 Tinkerbell action。

加入 CNCF Sandbox 以来，Artifact Hub：

- 新增了 20 多种支持的制品类型；
- 为项目补充了更多细节——例如在制品引用容器镜像时提供漏洞扫描结果；
- 高亮展示相关制品；
- 告知用户官方来源；
- 收录的制品数量持续增长 18 倍，每月还有数百个新包加入，等等。

> 「我们很高兴能提供一个直观、易用的方案，让用户可以在一个地方发现和发布多种云原生制品。目前我们支持 26 种不同类型的制品（大部分来自其他 CNCF 项目），未来还会继续增加！」——Sergio Castaño Arteaga 与 Cintia Sanchez Garcia，CNCF 软件工程师

**关键里程碑**

主公开部署位于 https://artifacthub.io。

- **1.6k** GitHub Star
- **1.8k** 个 pull request（不含 dependabot 的）
- **818** 个 issue
- **41** 位贡献者
- **41** 个 release
- **15k** 个包与 **285k** 个版本
- **4.1k** 个仓库（Artifact Hub 上发布的包的来源）
- **2.5k** 个注册组织与 **31k** 用户
- 月度包浏览量持续增长，目前已达约 **70 万**

> 💡 **译注**：为什么「制品发现」值得单独做一个项目？因为 Helm chart、Operator、策略包这些东西不是软件本身，而是**别人写好的配置**——它们的质量、来源、是否还在维护，全靠元数据表达。通用搜索引擎只看文本，分不清「这个 chart 的 values 支持哪些参数」和「这个 chart 三年前就没人动了」。Artifact Hub 的价值在于按类型建模元数据：chart 的 values schema、引用了哪些镜像、镜像有没有 CVE、仓库是不是官方来源。这也是它能反过来给其他 CNCF 项目导流的原因——26 种类型里大部分是别的项目的产物。

未来，Artifact Hub 的[路线图](https://github.com/artifacthub/hub/blob/master/ROADMAP.md)聚焦三个方向：

1. **支持更多来自 CNCF 项目的云原生制品**
2. **改进文档**，把散落在 issue、discussion 和 Slack 对话里的有用信息整合起来
3. 继续**改善用户体验**，让人更容易找到制品并探索其内容

作为 CNCF 托管的项目，Artifact Hub 属于一个与自身技术利益一致的中立基金会，同时也属于更大的 Linux 基金会；后者提供治理、市场支持与社区运营。Artifact Hub 加入了这些孵化阶段的技术：Backstage、Buildpacks、cert-manager、Chaos Mesh、Cloud Custodian、Container Network Interface（CNI）、Contour、Cortex、Crossplane、CubeFS、Dapr、Dragonfly、Emissary-Ingress、gRPC、in-toto、Karmada、Keptn、Keycloak、Knative、KubeEdge、Kubeflow、KubeVela、KubeVirt、Kyverno、Litmus、Longhorn、NATS、Notary、OpenFeature、OpenKruise、OpenMetrics、OpenTelemetry、Operator Framework、Strimzi、Thanos 与 Volcano。关于各成熟度等级的要求，请参见 [CNCF 毕业标准](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

## 总结

- **晋升的含义**：Incubating 意味着项目已证明有真实用户与可持续的维护结构，但还没到 Graduated 那种「生产环境广泛采用 + 独立治理」的门槛。
- **它补的是一块基础设施**：不是运行时组件，而是元数据层——谁发布了什么制品、内容是什么、来源是否可信。这类项目平时不显眼，但一旦缺失，整个生态的分发效率都会下降。
- **26 种制品类型是护城河**：单一类型的仓库（如当年的 Helm Hub）容易随生态变迁而废弃，而按类型建模、由社区逐类补齐的目录能跟着生态一起长。
- **数字里最值得看的是 18 倍与 70 万**：前者说明供给端在持续涌入，后者说明需求端真的在用，两者同时增长才构成网络效应。
- **路线图很克制**：只列了「更多制品、更好的文档、更好的体验」三条，没有承诺新功能方向——对基础设施类项目来说，这是健康信号。
