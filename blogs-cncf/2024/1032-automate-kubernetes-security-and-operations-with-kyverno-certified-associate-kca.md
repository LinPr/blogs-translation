# 用 Kyverno Certified Associate（KCA）认证自动化 Kubernetes 安全与运维

> 原文标题：Automate Kubernetes Security and Operations with Kyverno Certified Associate (KCA)
> 原文链接：https://www.cncf.io/blog/2024/11/15/automate-kubernetes-security-and-operations-with-kyverno-certified-associate-kca/
> 发布日期：2024-11-15

---

## 核心要点

- CNCF 与 Linux Foundation Education 联合推出 **Kyverno Certified Associate（KCA）**，这是 Kyverno 项目的首个官方认证，配套课程为 **LFS255**（Mastering Kubernetes Security with Kyverno）。
- Kyverno 由 Nirmata 创建，**2020 年 11 月**捐给 CNCF，**2022 年 7 月**进入孵化器；此后下载量增长近 **10 倍**，GitHub star 增加 **2000+**。
- KCA 考纲覆盖 **6 个领域**：Kyverno 基础、安装配置与升级、Kyverno CLI、策略应用、策略编写、策略管理。
- Kyverno 的核心差异点是「Kubernetes 原生」：策略本身就是 Kubernetes 资源，用 `kubectl`、`git`、`kustomize` 即可管理，**不需要学一门新的策略语言**。
- 它不只做审计与拦截，还能 **validate / mutate / generate** 三类动作，把安全策略从「事后检查」推进到「写时改写与补建资源」。
- 考试内容由 Nirmata 联合 KubeCost、PE Digital GmbH、Ohio Supercomputer Center、Snapp!、Quantela、VMware 等公司的从业者共同参与构建。

## 导读

这是一篇认证发布公告，信息量集中在三处：Kyverno 从 2020 年进入 CNCF 到 2024 年的增长曲线、KCA 考试的六个能力域、以及 Kyverno 在软件供应链安全中的定位。它值得读的地方不在技术细节，而在「为什么会有一个专门考策略引擎的认证」——当策略管理从 YAML 里的补丁演变成平台团队的日常职责，能力就需要被标准化度量。如果你在平台工程、DevSecOps 或 Kubernetes 管理岗上，想判断这个认证是否值得投入，正文里的能力域清单和 Kyverno 的功能边界就是判断依据。

---

### 宣布 Kyverno 的新 CNCF 认证

[Kyverno](https://kyverno.io/) 是一个为 Kubernetes 设计的开源策略引擎，允许团队校验（validate）、变更（mutate）和生成（generate）配置，从而把安全策略以代码的形式自动化——其能力不止于审计与强制执行。

Kyverno 由 [Nirmata](https://nirmata.com/) 创建，于 2020 年 11 月捐献给 CNCF，2022 年 7 月晋级到 CNCF 孵化器阶段。此后，它[下载量增长近 10 倍、GitHub star 增加 2000 以上](https://www.cncf.io/blog/2023/11/06/kyverno-expands-beyond-kubernetes/)，成为使用 Kubernetes 的平台工程团队的热门工具。

> 💡 **译注**：Kyverno 之所以强调「Kubernetes 原生」，是因为它把自己实现为一个 **admission webhook**——Kubernetes API Server 在对象落盘之前把请求转给它，它返回「放行 / 拒绝 / 改写后的对象」。这个位置决定了它能在对象真正写入 etcd 之前就动手，所以「拦截」和「改写」是同一个机制的两面；而策略本身又是 CRD，因此天然能被 GitOps 流水线管理。这也是它不需要引入第二套配置语言（如 Rego）的原因。

CNCF CTO Chris Aniszczyk 表示：「Kyverno 简化了 Kubernetes 的策略管理，并增强了云原生环境的安全性，对平台工程团队来说是一个有价值的工具。Kyverno 的 Kubernetes 原生特性、易用性，加上与 CI/CD 流水线的集成，共同促成了它在云原生项目中的广泛采用。」

Kyverno 面向的是负责管理和维护 Kubernetes 集群的 Kubernetes 管理员、运维人员与 DevOps 团队。在需要策略管理、资源校验和动态策略执行的场景中，它尤其有价值。

Kyverno 策略可以做到：

- **执行最佳实践**：Kyverno 可以扫描工作负载是否符合最佳实践，并通过阻断、打补丁和变更 API 请求来落实这些实践。
- **测试、校验与验证**：Kyverno 可以检查资源规格是否匹配预定义策略，包括针对 OCI 容器镜像的检查，从而帮助保障软件供应链安全。
- **测试策略**：Kyverno CLI 可用于在 CI/CD 流水线中测试策略、校验资源。
- **管理策略**：Kyverno 策略可以作为 Kubernetes 资源来管理，并可使用 `kubectl`、`git`、`kustomize` 等熟悉的工具，因此用户不必学习一门新的编程语言。
- **生成**：Kyverno 还可以创建额外的对象和资源。
- **构建规则**：Kyverno 允许用户为自己的 Kubernetes 资源构建规则，以允许或拒绝该资源被应用到集群。

**为什么 Kyverno 对安全很重要**

Kyverno 通过自动化安全、合规与最佳实践的校验来保护软件供应链。它可以验证容器镜像及其元数据，让团队能够维护一份获准用于构建容器的基础镜像白名单。此外，Kyverno 还能通过细粒度的 Pod 安全控制来定制安全配置，其灵活性允许在某个 Pod 安全配置档（pod security profile）中豁免特定控制项。

Kyverno 通过在 CI/CD 流水线中校验资源、产出展示策略判定结果的策略报告（policy report），以及以 Kubernetes 准入控制器、基于 CLI 的扫描器或运行时方式执行策略，简化了云原生环境中的 DevSecOps 工作流与安全管理。

**Kyverno 认证的价值**

获得 Kyverno 认证可以加深你对 Kubernetes 策略管理的理解，并证明你在当前岗位上处理云原生项目安全性、合规性与运维事务的能力，或帮助你推进职业发展。认证所需的学习过程会教你如何创建、应用和管理 Kyverno 策略，同时建立专业信誉、让你在竞争中脱颖而出。此外，认证还能为你胜任 Kubernetes 安全专家、DevSecOps 工程师或 Kubernetes 管理员等角色做准备。

Nirmata 联合创始人兼 CEO Jim Bugwadia 表示：「我们很高兴与 CNCF 和 Linux Foundation Education 合作推出 Kyverno Certified Associate（KCA）考试。Kubernetes 在各主要行业承载着关键任务工作负载，而 Kyverno 凭借以策略即代码自动化安全与运维的能力，已成为不可或缺的工具。通过这项认证，Kubernetes 管理员可以评估自己在 Kyverno 上的专业水平，并证明自己有能力解决组织中的关键用例。」

**宣布 Kyverno Certified Associate（KCA）认证**

CNCF 与 Linux Foundation Education 目前提供一门 Kyverno 专项课程——[**Mastering Kubernetes Security with Kyverno（LFS255）**](https://training.linuxfoundation.org/training/mastering-kubernetes-security-with-kyverno-lfs255/)，现在我们很高兴宣布 [**Kyverno Certified Associate（KCA）**](https://training.linuxfoundation.org/certification/kyverno-certified-associate-kca/) 正式推出。KCA 旨在帮助你确立「管理与保护 Kubernetes 环境专家」的定位。通过 KCA 意味着你对 Kyverno 有深入理解，并体现出你在云原生管理、策略自动化和安全方面的熟练度。掌握 Kyverno 技能之后，你将更有能力应对市场对云安全专业人员日益增长的需求，把职业生涯推向下一个阶段。

该认证覆盖的主要领域与能力如下：

- Kyverno 基础（Fundamentals of Kyverno）
- 安装、配置与升级（Installation, Configuration, and Upgrades）
- Kyverno CLI
- 策略应用（Applying Policies）
- 策略编写（Writing Policies）
- 策略管理（Policy Management）

KCA 认证由 Kyverno 的创建者 [Nirmata](https://nirmata.com/) 协作构建，并有来自 KubeCost、PE Digital GmbH、Ohio Supercomputer Center、Snapp!、Quantela 和 VMware 的人员参与。

---

## 总结

- **认证本身**：KCA 是 Kyverno 的首个官方认证，配套课程 LFS255；考纲六个领域全部围绕「装、配、写、用、管」这条动手链路，没有玄学理论题之外的部分。
- **项目成熟度信号**：2020 年 11 月进 CNCF、2022 年 7 月入孵化器、下载量近 10 倍增长——这三个节点是判断「这个项目还会不会存在」的实证依据。
- **能力边界**：validate / mutate / generate 三种动作覆盖了「拒绝坏配置」「改写请求使其合规」「按需补建资源」三类需求，比单纯审计更进一步；但运行时防护不在其职责内。
- **适用范围**：它服务于集群管理员、平台工程与 DevSecOps，前提是你已经在用 Kubernetes，并且有把策略纳入 Git 与 CI/CD 的意愿。
- **一句话概括**：KCA 考的不是「记住 Kyverno 的字段名」，而是把安全策略当成版本化代码来运营的那套工作方式。
