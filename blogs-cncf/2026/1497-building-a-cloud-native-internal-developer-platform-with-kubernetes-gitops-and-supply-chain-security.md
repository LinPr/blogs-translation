# 用 Kubernetes、GitOps 与供应链安全构建云原生内部开发者平台

> 原文标题：Building a cloud native internal developer platform with Kubernetes, GitOps, and supply chain security
> 原文链接：https://www.cncf.io/blog/2026/05/29/building-a-cloud-native-internal-developer-platform-with-kubernetes-gitops-and-supply-chain-security/
> 发布日期：2026-05-29
> 原文作者：Abu Hena Mostafa Kamal（CNCF Kubestronaut、资深软件工程师）

---

## 核心要点

- 平台拆成基础设施 / 平台 / 应用三层，背后是三个独立仓库；过早合并这三层会显著抬高维护复杂度。
- 交付链路分六个阶段：平台前置条件 → 应用流水线（Trivy 扫描 + Cosign 签名）→ 安全验证（签名验签 + 镜像扫描 + KubeSec）→ 基础设施供应 → GitOps 同步 → 运行时请求流。
- Cosign 通过 Azure Pipelines 的 OIDC 走 keyless 签名，不需要在流水线里长期保存私钥。
- Kyverno 在准入阶段强制策略，示例策略是禁止 `latest` 标签；Falco + AppArmor 补运行时防护。
- Istio mTLS 一开始就开 Strict 模式会导致连通性故障，正确路径是先 Permissive，再按 namespace 逐个切 Strict。
- 内部实验与 staging 环境的观测结果：部署成功率从约 70% 提升到约 95%，基础设施供应从数小时/数天降到 15 分钟以内，配置漂移事故接近零。

## 导读

现代软件交付的瓶颈早已不是应用代码，而是承载代码的平台。这篇文章给出一套可落地的云原生内部开发者平台（IDP）设计：三个逻辑层、三条仓库边界、一条从代码提交到运行时流量的六阶段流水线，以及一张把供应链安全、策略执行、运行时防护、密钥管理串起来的安全架构。它不只讲「用什么工具」，更讲工具之间的先后顺序——比如为什么签名必须发生在推送之前、为什么 Istio 的 Strict 模式不能一次开全、为什么安全校验要独立成一条流水线而不是塞进构建里。文中给出的 Terraform、Argo CD Application CRD、Kyverno ClusterPolicy 都是可直接改造使用的片段。

---

现代软件交付的瓶颈不再是应用代码，而是运行代码的那个平台。本文展示一个基于 Kubernetes 与 CNCF 生态工具构建的云原生内部开发者平台（Internal Developer Platform，IDP）的设计，说明如何把基础设施即代码（IaC）、GitOps 和安全优先的流水线组合成一个内聚、运维一致的整体。虽然部分实现用了托管的 AKS，但这些架构模式同样适用于任何符合 CNCF 规范的 Kubernetes 发行版。

现代分布式系统普遍面临以下运维挑战，正是这些挑战催生了本平台的设计：手工流程导致环境间的部署不一致；缺少基础设施版本控制与漂移管控，造成环境分化；CI/CD 流水线中硬编码的密钥与薄弱的安全态势；低效的扩缩策略带来不必要的成本开销；部署失败时灾备与回滚机制有限；可观测性碎片化，使根因分析既慢又不可靠。这里描述的架构通过声明式、自动化、策略驱动的控制手段，逐一回应上述缺口。

## 设计原则

平台遵循一组与 CNCF 对齐的原则，每一个架构决策都由它们指导：

- 声明式基础设施——所有资源都纳入版本控制、可复现
- 基于 GitOps 的部署，使用 Argo CD——Git 是集群状态的唯一真相来源
- 不可变基础设施与容器化工作负载——不对运行中的系统做手工改动
- 安全内建（security-by-design）——覆盖设计期的威胁建模、CI/CD 与运行时
- 可观测性是平台的核心能力，而不是部署之后可选加装的模块
- 通过模块化设计，让基础设施、平台、应用三层职责分离

## 高层架构

平台在结构上分为三个逻辑层，职责边界清晰；过早地把这些层合并，会引入显著的维护复杂度。这一点实际体现在构建基础设施、平台与应用的仓库源码结构上。基础设施层负责引导 Argo CD 这个 GitOps 控制器；一旦初始化完成，Argo CD 就通过持续监控与 reconcile 平台组件和应用层资源来管理系统，使其与 Git 中声明的期望状态一致。

下图是这三层的堆叠关系与引导顺序：

{{< figure src="/images/posts/cncf/1497-building-a-cloud-native-internal-developer-platform-with-kubernetes-gitops-and-supply-chain-security/01-three-layers.svg"
    caption="三层架构：基础设施层用 Terraform 供应云资源并引导 Argo CD，此后由 Argo CD 持续 reconcile 平台层与应用层；层与层之间只通过声明式接口交互，这是分层能长期维护的前提。" >}}

### 1. 基础设施层

负责用 Terraform 供应所有云资源，并组织成可复用的模块：

- 虚拟网络（VNet）、子网与网络安全组
- 托管 Kubernetes 集群
- 容器镜像仓库
- 身份、访问配置与密钥存储

### 2. 平台层

构建在 Kubernetes 与 CNCF 生态工具之上，通过声明式方式在独立仓库或独立目录中安装与管理：

- Argo CD——GitOps 控制器，负责持续 reconcile
- Istio——服务网格，负责流量控制、mTLS 与服务级可观测性
- Prometheus——指标采集与告警
- Grafana——看板与可视化
- Loki——集中式日志聚合
- Kyverno——准入阶段的 Policy as Code 执行

### 3. 应用层

以容器化工作负载形式部署的微服务，通过 Git 独立管理：

- 可独立部署的服务，不共享发布节奏
- 基于 Helm 的打包，保证跨环境晋级的一致性
- Git 驱动的部署生命周期，具备完整审计轨迹

## 端到端部署工作流

平台实现了一套多阶段的交付工作流，在应用构建、安全校验与基础设施供应之间强制严格分离。本节说明这条工作流如何从静态代码分析开始，经过构建，一路传播到部署。

## 阶段 1：平台前置条件

工作流从运行自动化与流水线所需的最小基础组件集合开始。

- 一个容器镜像仓库，用于存放有版本、已签名的产物
- 一个 Terraform 远程后端，用于状态管理与团队协作
- 一条安全的云厂商服务连接，用于流水线执行

## 阶段 2：应用流水线

应用流水线在每次向应用仓库（Java 或 Angular 服务）提交时触发。它的职责是产出一个安全、经过校验、可部署的容器镜像。每次变更都要经过以下阶段：

- 源码构建与编译
- 单元测试与集成测试
- 静态应用安全测试（SAST），例如 Code Analysis
- 使用 Trivy 做依赖漏洞扫描
- 创建容器镜像
- 使用 Cosign 对镜像签名，确保完整性与来源可追溯
- 把已签名的镜像推送到容器镜像仓库

只有经过验证、有版本、可防篡改的产物才会被引入平台。下面的流水线配置展示了流水线中使用的 Cosign 签名步骤。

下图是这条流水线的形态——每一步都在缩小「哪些东西可以被部署」的范围：

{{< figure src="/images/posts/cncf/1497-building-a-cloud-native-internal-developer-platform-with-kubernetes-gitops-and-supply-chain-security/02-app-pipeline.svg"
    caption="应用流水线：编译、测试、SAST、Trivy、Cosign 签名依次执行，签名发生在推送之前，所以镜像仓库里不存在未签名的可部署镜像。" >}}

**Cosign 镜像签名与验证**

```
# Stage 1: Build the container image
- task: Docker@2
  displayName: 'Build Container Image'
  inputs:
    command: build
    repository: $(ACR_NAME).azurecr.io/$(IMAGE_NAME)
    tags: $(Build.BuildId)

# Stage 2: Fetch OIDC token via Workload Identity Federation
- task: AzureCLI@2
  displayName: 'Fetch OIDC Token'
  inputs:
    azureSubscription: '$(SERVICE_CONNECTION)'
    scriptType: bash
    scriptLocation: inlineScript
    addSpnToEnvironment: true
    inlineScript: |
      echo "##vso[task.setvariable variable=AZURE_FEDERATED_TOKEN;issecret=true]$AZURE_FEDERATED_TOKEN"

# Stage 3: Sign image with Cosign (keyless via Azure Pipelines OIDC)
- script: |
    cosign sign \
      --yes \
      --identity-token=$AZURE_FEDERATED_TOKEN \
      $(ACR_NAME).azurecr.io/$(IMAGE_NAME):$(Build.BuildId)
  displayName: 'Sign Image with Cosign'
  env:
    AZURE_FEDERATED_TOKEN: $(AZURE_FEDERATED_TOKEN)
```

## 阶段 3：安全验证流水线

在任何部署或基础设施变更被执行之前，一条专门的安全验证流水线会再建立一道信任边界。这条流水线同时对产物和部署配置做校验：

- 使用 Cosign 验证容器镜像签名
- 使用 Trivy 按既定的严重性阈值扫描镜像漏洞
- 使用 KubeSec 校验 Kubernetes manifest，检测不安全的配置模式

只有通过全部三项检查的工作负载才被视为合规、可进入部署。

## 阶段 4：基础设施供应流水线

安全验证通过后，基础设施供应流水线被触发运行。这一阶段建立 Kubernetes 的地基：

- 供应虚拟网络（VNet、子网、路由）
- 部署带自动扩缩节点池的托管 k8s 集群
- 安装 Argo CD 作为 GitOps 控制器，它同时是平台组件之一
- 引导 Argo CD Application CRD
- 把基础设施 Git 仓库接入 Argo CD

下面的 Terraform 集群模块反映了实际使用的配置，包括通过 CSI driver 集成 Key Vault，以及启用 Calico 网络策略执行：

**Terraform k8s 集群模块（modules/aks/main.tf）**

```
resource "azurerm_kubernetes_cluster" "main" {
  name                = var.cluster_name
  resource_group_name = var.resource_group_name

  default_node_pool {
    name                 = "system"
    auto_scaling_enabled = true
    min_count            = 2
    max_count            = 10
  }

  identity { 
    type = "SystemAssigned"
  }

  network_profile {
    network_plugin = "azure"
    network_policy = "calico"
  }

  key_vault_secrets_provider {
    secret_rotation_enabled = true
  }
}
```

> 💡 **译注**：这里把 Argo CD 放在**基础设施供应流水线**里安装，而不是放在平台层，因为它是「谁来 reconcile 平台层」的前提条件——平台层组件本身要靠 Argo CD 来部署，存在引导顺序上的先有鸡还是先有蛋。同理，`key_vault_secrets_provider` 在集群创建时就打开，是为了让密钥轮转从第一天起就由云侧驱动，而不是等团队发现凭据过期再补。

## 阶段 5：GitOps 部署模型

基础设施供应完成后，平台遵循 GitOps 模型，Git 是唯一真相来源。Argo CD 通过监控 Kubernetes manifest 与 Helm chart，持续 reconcile **平台**层与**应用**层组件。推送到 Git 的变更会自动应用到线上集群，保证集群保持同步。这带来：

- 无需手工 kubectl 的自动 reconcile
- 通过 Git 历史与同步状态获得完整可审计性
- 用标准 Git 工作流即可轻松回滚

下面的 Argo CD Application CRD 展示了一个微服务如何配置为自动同步，并启用自愈与剪枝：

**Argo CD Application CRD——自动化 GitOps 同步**

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: microservice-api
  namespace: argocd
  labels:
    app.kubernetes.io/part-of: internal-developer-platform
spec:
  project: default
  source:
    repoURL: https://github.com/your-org/gitops-repo
    targetRevision: main
    path: apps/microservice-api/overlays/production
  destination:
    server: https://kubernetes.default.svc
    namespace: production
  syncPolicy:
    automated:
      prune: true        # Remove resources deleted from Git
      selfHeal: true     # Revert manual changes to cluster
    syncOptions:
      - CreateNamespace=true
      - PrunePropagationPolicy=foreground
    retry:
      limit: 5
      backoff:
        duration: 5s
        factor: 2
        maxDuration: 3m
```

## 阶段 6：运行时请求流

基础设施与应用工作负载部署完成后，外部用户向云负载均衡器发送请求，后者把流量转发到 API Gateway 或 Ingress 层。网关把 URL 与服务映射到相应的 Kubernetes Service，Service 再把请求分发到健康的应用 Pod 上处理并返回响应。

## 安全架构

安全被视为贯穿整个平台生命周期的横切关注点，而不是部署之后才叠加的一层。这套方法覆盖供应链完整性、策略执行、运行时防护与密钥管理。

### 1. 供应链安全

安全从产物层面开始，确保只有可信、经过验证的组件进入系统：

- Trivy 扫描容器镜像与依赖中的已知漏洞
- KubeSec 校验 Kubernetes manifest，在生命周期早期识别不安全配置
- Cosign 提供容器镜像的密码学签名与验证，通过 OIDC 的 keyless 签名确保完整性与来源

三者合起来，确保只有经过扫描、校验、签名的产物才有资格部署。

### 2. 用 Kyverno 执行策略

在集群层面，Kyverno 在准入阶段执行策略，阻止不合规工作负载被调度。下面的策略执行我们的一条基线标准——禁止所有 Pod 使用 latest 镜像标签：

**Kyverno ClusterPolicy——禁止 latest 标签**

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: disallow-latest-tag
  annotations:
    policies.kyverno.io/title: Disallow Latest Tag
    policies.kyverno.io/description: >-
      Require image tags to be pinned to a specific version.
      The 'latest' tag is mutable and can lead to unpredictable deployments.
spec:
  validationFailureAction: Enforce
  background: true
  rules:
    - name: require-image-tag
      match:
        any:
        - resources:
            kinds:
              - Pod
      validate:
        message: >-
          The 'latest' image tag is not allowed. Specify a versioned tag.
        pattern:
          spec:
            containers:
            - image: "*:*"
    - name: disallow-latest-tag
      match:
        any:
        - resources:
            kinds:
              - Pod
      validate:
        message: "Image tag 'latest' is not permitted."
        pattern:
          spec:
            containers:
            - image: "!*:latest"
```

### 3. 运行时安全

部署前的控制是必要的，但不充分。运行时安全机制监控系统行为，在工作负载执行期间检测异常：

- Falco 实时检测容器内与宿主机环境中的可疑活动，告警接入可观测性栈
- AppArmor 在 kernel 层强制执行安全 profile，限制容器能力、缩小攻击面

### 4. 密钥管理

敏感数据在应用与部署产物之外管理，从根本上消除暴露风险：

- Key Vault 通过 CSI Secrets Store driver 集成，在 Pod 启动时把密钥安全、动态地注入工作负载
- 密钥从不存放在 Git 仓库中，也不嵌入容器镜像
- 密钥轮转在 Key Vault 中集中处理，运行中的工作负载会自动获取新值

这套做法保证密钥管理保持集中、可审计、且在设计上就是安全的。

### 5. 网络与流量管理

网络层把 Kubernetes 原生原语与 Istio 的服务网格能力结合起来，提供安全、可观测、策略驱动的流量管理：

- Kubernetes Service 在集群内部以稳定的 DNS 发现暴露工作负载
- Azure Load Balancer 提供外部入口，在网络边界处提供 DDoS 防护
- Istio 管理流量路由、服务间 mTLS 加密与服务级可观测性
- Calico CNI 执行网络策略，限制 namespace 之间的横向移动

关于 Istio mTLS 的一个重要教训是：过早地在整个集群启用 Strict 模式会导致连通性问题，因为并非所有工作负载都注入了 sidecar。Istio 支持 Permissive 模式（同时接受明文与 mTLS）和 Strict 模式（只允许 mTLS）。修复方式是先在 Permissive 模式下起步，确认每个 namespace 都完成 sidecar 注入之后，再逐个 namespace 应用 Strict 模式的 PeerAuthentication。

## 可观测性栈

可观测性被实现为一个统一系统，三种互补信号全部汇入同一个 Grafana 界面：

|  |  |  |
| --- | --- | --- |
| **工具** | **信号类型** | **主要用途** |
| Prometheus | Metrics | 资源利用率、SLO 跟踪、告警 |
| Grafana | Visualisation | 看板、SLA 报表、事故响应 |
| Loki | Logs | 集中式日志聚合、与 trace 相关联 |

我们选择 Prometheus、Grafana 与 Loki，是为了对齐 Kubernetes 原生的可观测性模型。Prometheus 负责 metrics，Loki 用轻量的基于标签的索引做日志聚合，Grafana 提供统一的可视化层。相比维护一套独立的 Elasticsearch 与 Kibana 栈，这降低了运维成本与复杂度。

## 基础设施即代码策略

Terraform 被组织成与平台分层对应的模块化组件，使每一层都能独立版本化与测试：

|  |  |
| --- | --- |
| **模块** | **职责** |
| network | VNet、子网、NSG、对等连接配置 |
| 托管 k8s 集群 | K8s 集群、节点池、RBAC、Key Vault 集成 |
| security | 策略、Defender for Containers、审计日志 |
| platform-services | Argo CD、Istio、Prometheus、Grafana、Loki、Kyverno |

环境隔离通过 per-environment 变量文件实现：

- dev.tfvars——节点数更少、策略放宽、迭代更快
- staging.tfvars——与生产等价的拓扑，配合合成负载测试
- prod.tfvars——完整节点池、严格策略、启用备份计划

这套结构保证了可复用性、跨环境一致性，以及受控的环境特定定制——不需要复制模块代码。

## 关键成效

以下成效是平台全面采用后，在我们内部实验与 staging 环境中观测到的。

|  |  |
| --- | --- |
| **指标** | **观测到的变化** |
| 部署可靠性 | 提升到约 95% 成功率（手工流程时期约 70%） |
| 基础设施供应时间 | 从数小时/数天降到 15 分钟以内（靠 Terraform 自动化） |
| 部署频率 | 从每周一次提升到每天多次发布 |
| 配置漂移事故 | 接近零——被 GitOps 的持续 reconcile 消除 |
| 生产前漏洞检出 | 80% 的发现项在进入 staging 之前就被拦下 |
| 手工 kubectl 操作 | 常规部署已降到接近零 |

## 挑战与经验

在 CNCF 生态中摸索的过程，让我们看到过早引入过多功能重叠工具的风险。关键教训是：让架构驱动工具选型，像 OpenTelemetry 这样的新增项要推迟到平台稳定之后再引入。保持基础设施、平台、应用三层之间的清晰分离，对长期可维护性至关重要。早期把 Argo CD、Istio 这类工具与应用代码耦合在一起增加了复杂度，后来通过把仓库拆成不同目录才纠正过来。GitOps 提升了可一致性与可追溯性，但在仓库重组期间引入了同步问题，最终用 Argo CD 的 app-of-apps 与应用健康检查解决。把安全检查前移——构建一结束就跑 Trivy 与 KubeSec——改善了反馈速度，减少了后期阶段的失败。

## 结论

这套架构展示了如何把 Kubernetes 与 CNCF 工具组合成一个安全、自动化、可扩展的平台，而真正的价值来自部署、安全与可观测性如何作为一个系统协同工作。核心的设计决策是：尽早建立清晰的层边界、从第一天就把安全集成进来、从第一天就采用 Argo CD 的 GitOps。后续改进方向是用 Argo CD ApplicationSet 做多集群管理、用 Kyverno 加强策略执行、通过 Istio 深化零信任网络，以及把 OpenTelemetry 的分布式追踪接入可观测性栈。

---

## 总结

- **分层是这份设计里最贵的决策，也最值钱。** 基础设施 / 平台 / 应用三层对应三个仓库，层边界一旦在早期划清，后续加工具、加环境都只是往对应层里搬东西；反过来，早期合并会持续产生「改一处、动全身」的维护成本。
- **签名的位置决定了供应链安全的成色。** Cosign 在推送前签名、安全验证流水线在部署前验签，镜像仓库里因此不存在未签名却可部署的镜像——这不是流程约定，而是流水线结构保证的结果。
- **安全要分三个时间点布防。** 构建期（Trivy、KubeSec）、准入期（Kyverno）、运行时（Falco、AppArmor）分别拦截不同类型的问题，只做其中任何一个都会留下缺口。
- **Istio 的 Strict 模式是渐进迁移题，不是开关。** 在 sidecar 注入不完整的集群上直接开 Strict 会立刻打断连通性；Permissive 起步、按 namespace 逐步收紧是唯一稳的路径。
- **可观测性复用同一套后端能省下真金白银。** Prometheus + Loki + Grafana 替代 ELK，代价是放弃了全文检索的全能性，收益是运维复杂度与成本的数量级下降。
- **成效数字要在正确语境里读。** 95% 部署成功率、80% 漏洞前移检出都来自内部实验与 staging 环境，不是跨组织基准；真正可复用的部分是这些指标背后的机制，而不是数字本身。
