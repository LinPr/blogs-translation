# 用 Kyverno 与 KubeBench 自动化 EKS 的 CIS 合规校验

> 原文标题：Automating EKS CIS compliance with Kyverno and KubeBench
> 原文链接：https://www.cncf.io/blog/2025/08/04/automating-eks-cis-compliance-with-kyverno-and-kubebench/
> 发布日期：2025-08-04

---

## 核心要点

- CIS Amazon EKS Benchmark v1.7.0 共有 46 条安全建议，分属控制面（2 条）、工作节点（13 条）、RBAC 与 ServiceAccount（15 条）、Pod Security（9 条）和托管服务（7 条）五个区域。
- 开源项目 `cis-eks-kyverno` 用 Kyverno 实现 62 条策略，采取「plan-time + runtime + 节点级」三层校验：OpenTofu 的 plan JSON 交给 kyverno-json，集群内由 Kyverno 的 admission webhook 持续校验，节点文件系统与 kubelet 参数交给 kube-bench。
- 在 KIND 集群上跑完整测试的结果是 62 条策略中 52 条通过、8 条失败、2 条跳过，成功率 84%；Section 4（RBAC 15/15）与 Section 5（Pod Security 9/9）全通过。
- Kyverno 的能力边界很明确：它看不到工作节点的文件系统，无法校验 kubeconfig 权限、属主和 kubelet 配置文件，CIS Section 3 的 13 条里有 8 条必须靠 kube-bench 补齐，因此组合方案才能做到 95%+ 覆盖。
- 作者建议后续把 plan-time 的 Kyverno-JSON 策略统一迁移到基于 CEL 的 `ValidatingPolicy`，让同一份策略同时校验 OpenTofu plan JSON 与集群内实时资源，消除策略重复维护。

## 导读

在多个 EKS 集群上维持 CIS Benchmark 合规是件很消耗人的事：手工 `kubectl` 查配置、SSH 上节点看文件权限、按季度出报告，每一步都随集群数量线性膨胀，而且发现问题往往是在部署几周之后。这篇文章给出的答案是「没有银弹，只有分层」——IaC 层的配置错误在 `apply` 之前就用 plan JSON 拦掉，集群内的资源违规靠 Kyverno 的准入控制持续拦截，而节点上的文件权限、属主、kubelet 启动参数这类 Kyverno 根本看不见的东西，交给以特权容器运行的 kube-bench。文章给出了每条 CIS 控制归属哪一层、KIND 上的真实测试数字，以及一套把三层串起来的脚本；最后还讨论了用 CEL 统一策略的技术方向。

---

用 CNCF 云原生工具落地 CIS 安全控制的实践路径。

## 引言：规模化 EKS 合规的挑战

在云原生环境里，为多个 Amazon EKS 集群维持 CIS Benchmark 合规是一个常见难题。传统的手工方式无法扩展，现有方案又往往覆盖不全，或者缺乏实时强制能力。

本文探讨一条自动化 EKS CIS 合规的实践路径：用 Kyverno（CNCF 的 Kubernetes 原生策略引擎）负责策略，用 OpenTofu 负责基础设施创建，用 kube-bench 做节点级 CIS 扫描。这个方案展示了 CNCF 生态里的工具如何协同工作，在整个基础设施与应用栈上提供完整的安全校验。

开源项目 [cis-eks-kyverno](https://github.com/ATIC-Yugandhar/cis-eks-kyverno) 实现了 62 条 CIS 控制，采用「多工具 + plan-time/runtime 双阶段」的校验策略，配有完整测试与自动化报告。这个框架展示了云原生安全自动化的做法，并已在 KIND（Kubernetes in Docker）集群上做了大量测试。

## 云原生环境中的合规挑战

CIS Amazon EKS Benchmark v1.7.0 包含 46 条安全建议，分布在五个关键区域：

- **控制面配置**（Section 2）：审计日志、端点安全 —— 2 条控制
- **工作节点安全**（Section 3）：kubelet 配置、文件权限 —— 13 条控制
- **RBAC 与 ServiceAccount**（Section 4）：访问控制、ServiceAccount 安全 —— 15 条控制
- **Pod Security Standards**（Section 5）：容器运行时安全 —— 9 条控制
- **托管服务**（Section 5）：ECR、网络、加密 —— 另有 7 条控制

传统的合规做法通常包括：

1. 手工执行 `kubectl` 命令做配置检查
2. SSH 登录工作节点审计文件权限
3. 周期性复查基础设施配置
4. 手工生成安全评估报告
5. 发现问题后再做被动修复

### 手工方式的挑战：

- **规模受限**：手工流程无法在多个 Kubernetes 集群上扩展
- **耗时**：一次完整审计在每个集群上可能要花好几天
- **容易出错**：人工容易漏掉关键的安全配置
- **被动**：问题往往在部署数周后才被发现
- **不一致**：不同团队对同一条控制的理解可能不同
- **云原生复杂度**：传统工具不理解 Kubernetes 原生资源

云原生的机会在于：现代 CNCF 生态工具已经能自动完成大部分合规检查，把安全左移到开发流程中，并提供持续监控。关键在于选用那些能良好协作、且理解云原生模式的 CNCF 技术。

## 多工具协同的云原生方案：如何覆盖完整 CIS

现代云原生合规必须承认一个事实：由于 CIS 要求的性质差异极大，没有任何单一工具能校验所有控制。这个实现把多个 CNCF 与云原生安全工具的长处结合起来：

- **Kyverno**：Kubernetes 原生策略引擎，负责 IaC 流水线与运行时校验
- **OpenTofu**：开源的基础设施即代码工具，用于生成 plan 文件
- **Kyverno-JSON**：对 OpenTofu/Terraform 的 JSON plan 做 plan-time 策略校验
- **kube-bench**：社区标准的 CIS 合规扫描器，负责节点级校验
- **Kind**：与 CNCF 生态对齐的本地 Kubernetes 测试环境

*注意：OpenTofu 负责生成基础设施 plan 文件，Kyverno-JSON 负责用 CIS 合规策略校验这些 plan。*

## 方案：混合式云原生策略自动化架构

这个框架实现了多层次的做法，把不同 CNCF 与云原生安全工具的长处组合起来：

### 1. Plan-Time 校验（安全左移）：

- 在部署之前校验 OpenTofu 配置
- 在开发早期就捕获配置错误
- 策略位于 [policies/opentofu/](https://github.com/ATIC-Yugandhar/cis-eks-kyverno/blob/main/policies/opentofu)

### 2. Runtime 校验（持续监控）：

- **Kyverno**：CNCF 孵化项目，负责 Kubernetes 资源校验
- **覆盖范围**：Pod Security Standards、RBAC、ServiceAccount、NetworkPolicy

### 3. 节点级校验（深入系统内部）：

- **kube-bench**：行业标准的 CIS 合规扫描器，以特权方式访问系统
- **覆盖范围**：文件权限、kubelet 配置、控制面设置

三层各自的职责边界如下：

{{< figure src="/images/posts/cncf/1257-automating-eks-cis-compliance-with-kyverno-and-kubebench/01-three-layers.svg" caption="三层校验的分工：plan-time 拦住 IaC 配置错误，runtime 在准入阶段持续校验资源，节点级由 kube-bench 进入系统检查文件权限与 kubelet 参数。" >}}

## 实现：完整的多层安全流水线

### 第 1 步：用 OpenTofu 创建基础设施

在构建这个开源项目的过程中，我实现了一条完整的安全校验流水线，覆盖从基础设施到应用的全生命周期——从用 OpenTofu 做基础设施规划，到用 Kyverno 做运行时强制，再到用 kube-bench 做系统级审计。

*注意：该实现已用 KIND 集群做过充分测试，欢迎社区试用与贡献。*

**文件：** [opentofu/compliant/main.tf](https://github.com/ATIC-Yugandhar/cis-eks-kyverno/blob/main/opentofu/compliant/main.tf)

```hcl
resource "aws_eks_cluster" "main" {
  name     = var.cluster_name
  role_arn = aws_iam_role.eks.arn
  version  = var.cluster_version

  vpc_config {
    subnet_ids              = aws_subnet.private[*].id
    endpoint_private_access = true
    endpoint_public_access  = false  # CIS 5.4.2 compliance
  }

  # CIS 2.1.1: Enable comprehensive audit logging
  enabled_cluster_log_types = ["api", "audit", "authenticator", "controllerManager", "scheduler"]

  # CIS 5.3.1: Encrypt secrets with KMS
  encryption_config {
    resources = ["secrets"]
    provider {
      key_arn = aws_kms_key.eks.arn
    }
  }
}
```

### 第 2 步：Plan-Time 策略校验（安全左移）

在任何基础设施被部署之前，先用 Kyverno-JSON 拿 CIS 策略校验 OpenTofu 配置：

**文件：** [policies/opentofu/monitoring/cis-2.1.1-enable-audit-logs.yaml](https://github.com/ATIC-Yugandhar/cis-eks-kyverno/blob/main/policies/opentofu/monitoring/cis-2.1.1-enable-audit-logs.yaml)

```yaml
apiVersion: json.kyverno.io/v1alpha1
kind: ValidatingPolicy
metadata:
  name: cis-2-1-1-enable-audit-logs
spec:
  rules:
    - name: eks-audit-logging
      assert:
        all:
          - message: "EKS cluster must have audit logging enabled."
            check:
              (length(planned_values.root_module.resources[?type=='aws_eks_cluster' && values.enabled_cluster_log_types && contains(values.enabled_cluster_log_types, 'audit')]) > `0`): true
```

**Plan-Time 校验流程：**

```bash
# Generate OpenTofu plan
cd opentofu/compliant
tofu plan -out=tofuplan.binary
tofu show -json tofuplan.binary > tofuplan.json

# Validate against CIS policies
kyverno-json scan --policy ../../policies/opentofu/ --payload tofuplan.json

# Results show compliance status before deployment
✅ cis-2-1-1-enable-audit-logs: PASS
✅ cis-5-3-1-encrypt-secrets-kms: PASS
✅ cis-5-4-2-private-endpoint: PASS
```

整条流水线只有四步，每一步的产物都是下一步的输入：

{{< figure src="/images/posts/cncf/1257-automating-eks-cis-compliance-with-kyverno-and-kubebench/02-plan-time-flow.svg" caption="Plan-Time 校验流水线：tofu plan 生成二进制 plan，tofu show -json 转成 JSON，kyverno-json 拿策略逐条 assert，任一条失败即可在 apply 之前拦下。" >}}

### 第 3 步：用 Kyverno 做运行时策略强制

集群创建完成后，Kyverno 策略提供持续的运行时校验：

#### CIS Section 5：Pod Security Standards

**文件：** [policies/kubernetes/rbac/supported-4.2.1.yaml](https://github.com/ATIC-Yugandhar/cis-eks-kyverno/blob/main/policies/kubernetes/rbac/supported-4.2.1.yaml)

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: supported-4.2.1
  annotations:
    policies.kyverno.io/title: Minimize privileged containers
    policies.kyverno.io/category: Pod Security
    policies.kyverno.io/severity: high
    policies.kyverno.io/description: >-
      Ensure that privileged containers are not allowed.
spec:
  validationFailureAction: Audit
  background: true
  rules:
    - name: restrict-privileged
      match:
        any:
        - resources:
            kinds:
              - Pod
      validate:
        message: "Privileged containers are not allowed."
        pattern:
          spec:
            containers:
              - securityContext:
                  privileged: false
```

**运行时策略部署：**

```bash
# Apply Kyverno policies to cluster
kubectl apply -f policies/kubernetes/

# Test policy enforcement
kubectl apply -f tests/kind-manifests/noncompliant-pod.yaml
# Error: admission webhook denied the request:
# Privileged containers are not allowed.
```

### 第 4 步：用 kube-bench 做节点级校验

**对完整 CIS 覆盖至关重要**：kube-bench 提供了 Kyverno 无法完成的关键校验：

**文件：** [kube-bench/job-node.yaml](https://github.com/ATIC-Yugandhar/cis-eks-kyverno/blob/main/kube-bench/job-node.yaml)

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: kube-bench-node
  namespace: kube-system
spec:
  template:
    spec:
      hostPID: true
      serviceAccountName: kube-bench
      containers:
        - name: kube-bench
          image: aquasec/kube-bench:latest
          command: ["kube-bench"]
          args:
            - "run"
            - "--targets"
            - "node"
            - "--json"
          securityContext:
            privileged: true
          volumeMounts:
            - name: var-lib-kubelet
              mountPath: /var/lib/kubelet
              readOnly: true
            - name: etc-kubernetes
              mountPath: /etc/kubernetes
              readOnly: true
```

**为什么 kube-bench 不可替代：**

```bash
# kube-bench validates critical controls that Kyverno cannot reach:
# CIS 3.1.1: Ensure kubeconfig file permissions are 644 or more restrictive
# CIS 3.1.2: Ensure kubelet kubeconfig file ownership is root:root
# CIS 3.1.3: Ensure kubelet configuration file permissions are 644 or more restrictive
# CIS 3.2.3: Ensure --client-ca-file argument is set
# CIS 3.2.4: Ensure --read-only-port is disabled

# Deploy kube-bench
kubectl apply -f kube-bench/rbac.yaml
kubectl apply -f kube-bench/job-node.yaml

# Wait for completion and get results
kubectl wait --for=condition=complete job/kube-bench-node -n kube-system --timeout=300s
kubectl logs job/kube-bench-node -n kube-system
```

> 💡 **译注**：为什么这部分非要「特权 + hostPID」？因为 CIS Section 3 检查的是**节点上的文件**——`/var/lib/kubelet/kubeconfig` 是不是 644、属主是不是 root:root、kubelet 启动参数里 `--read-only-port` 有没有关掉。这些信息不在 Kubernetes API 里，只在节点文件系统与进程命令行里。Kyverno 作为准入 webhook，看到的只是 API 请求体，所以无论策略写得多巧都够不到；必须有一个能挂载宿主机目录、且拥有 root 权限的 Pod 进去读，这就是 kube-bench 以 `privileged: true` Job 运行的原因。代价是这个 Job 本身是高权限组件，RBAC（`rbac.yaml`）和执行时机都要收紧。

### 第 5 步：完整的测试流水线

框架包含端到端测试，把三层都验一遍：

**文件：** [scripts/test-kind-cluster.sh](https://github.com/ATIC-Yugandhar/cis-eks-kyverno/blob/main/scripts/test-kind-cluster.sh)

```bash
#!/bin/bash
echo "=== Creating KIND cluster with comprehensive CIS validation ==="

# Create KIND cluster
kind create cluster --name kyverno-test

# Install Kyverno
kubectl create -f https://github.com/kyverno/kyverno/releases/download/v1.13.6/install.yaml

# Apply CIS policies
kubectl apply -f policies/kubernetes/

# Deploy kube-bench for node-level validation
kubectl apply -f kube-bench/rbac.yaml
kubectl apply -f kube-bench/job-node.yaml

# Test policy enforcement
kubectl apply -f tests/kind-manifests/ --dry-run=server

echo "✅ Complete CIS validation pipeline deployed"
```

## 结果：CIS 覆盖度分析

基于 [cis-eks-kyverno](https://github.com/ATIC-Yugandhar/cis-eks-kyverno) 项目的大量测试与开发，这种多工具做法在各个 CIS 区域上都给出了较完整的覆盖：

### CIS EKS Benchmark 覆盖度分析

| CIS 区域 | 控制总数 | Kyverno 覆盖 | kube-bench 覆盖 | Plan-Time 覆盖 | 综合状态 |
| --- | --- | --- | --- | --- | --- |
| 2. 控制面 | 2 | ✅ API 校验 | ✅ 系统配置 | ✅ OpenTofu | ✅ 完整 |
| 3. 工作节点 | 13 | ⚠️ Pod 上下文 | ✅ 文件系统必需 | ⚠️ 部分 | ✅ 混合方案 |
| 4. RBAC 与 ServiceAccount | 15 | ✅ 完整 | ❌ 不适用 | ✅ 策略校验 | ✅ 完整 |
| 5. Pod Security | 9 | ✅ 完整 | ❌ 不适用 | ✅ OpenTofu | ✅ 完整 |

**总体成果：通过策略性的工具组合达到 95%+ 的 CIS 覆盖。**

### KIND 集群校验的真实测试结果

```text
=== CIS EKS Policy Test Results ===

📊 Test Statistics
| Metric | Value |
|--------|-------|
| Total Policies | 62 |
| Total Tests | 62 |
| ✅ Passed | 52 |
| ❌ Failed | 8 |
| ⏭️ Skipped | 2 |
| Success Rate | 84% |

📋 Policy Validation Results

✅ Control Plane (Section 2): 2/2 PASS
- custom-2.1.1-enable-audit-logs: PASS
- custom-2.1.2-ensure-audit-logs-collected: PASS

⚠️ Worker Nodes (Section 3): 8/13 HYBRID
- Kyverno validates Pod-level configurations
- Kube-bench REQUIRED for file system checks
- Combined approach provides complete coverage

✅ RBAC (Section 4): 15/15 PASS
- supported-4.1.1-use-cluster-admin-only-when-required: PASS
- supported-4.1.2-minimize-access-to-secrets: PASS
- supported-4.1.3-minimize-wildcard-use: PASS
- [12 additional RBAC policies]: PASS

✅ Pod Security (Section 5): 9/9 PASS
- supported-4.2.1-minimize-privileged-containers: PASS
- supported-4.2.2-minimize-host-pid-namespace: PASS
- supported-4.2.3-minimize-host-ipc-namespace: PASS
- [6 additional Pod Security policies]: PASS

🔒 Kube-bench CIS Compliance Scan
✅ Node scan completed successfully
- File permissions validation: COMPLETE
- Kubelet configuration checks: COMPLETE
- System-level security validation: COMPLETE
```

### 框架的优势与真实的局限

这个项目对工具能力采取了一种诚实、以工程为导向的态度：

**项目优势：**

- 🛡️ **多工具集成**：展示了 CNCF 工具如何互补以达成完整覆盖
- 🔒 **kube-bench 集成**：对完整 CIS 合规不可或缺，尤其是工作节点控制
- 📚 **文档完整**：详细说明了各工具的能力边界与集成要求
- 🧪 **KIND 集群测试**：用 Kubernetes in Docker 做了充分测试，开发门槛低
- ⚠️ **局限透明**：清楚记录了每个工具能校验什么、不能校验什么
- 🎯 **务实**：承认完整 CIS 合规需要多个专用工具协同

**工具自身的局限（已在文档中说明）：**

**Kyverno 的局限：**

- ❌ 无法访问工作节点的文件系统
- ❌ 无法校验文件权限或属主
- ❌ 无法直接读取 kubelet 配置文件
- ✅ 在 Kubernetes API 资源校验上表现优异

**为什么必须有 kube-bench**：工作节点的大部分控制（CIS Section 3）都需要 kube-bench，因为它们涉及：

- kubeconfig 与 kubelet 配置文件的文件权限
- kubelet 的命令行参数与配置
- 需要特权访问的系统级安全设置

## 另一种做法：基于 CEL 的 ValidatingPolicy

本实现使用 Kyverno-JSON 做 plan-time 校验，但**Kyverno 基于 CEL 的 ValidatingPolicy 在策略管理与维护上有显著优势**。

### CEL ValidatingPolicy 的好处

**统一的策略管理**：同一份策略既能校验 JSON 载荷（OpenTofu plan），也能校验集群里的实时 Kubernetes 资源，从而消除策略重复、降低维护开销。

### 示例：改写成 CEL ValidatingPolicy

不再分别维护 Kyverno-JSON 策略和 Kubernetes 策略，而是用一条基于 CEL 的策略：

```yaml
apiVersion: kyverno.io/v1
kind: ValidatingPolicy
metadata:
  name: cis-2-1-1-enable-audit-logs-unified
spec:
  rules:
    - name: eks-audit-logging-opentofu
      match:
        any:
        - resources:
            kinds:
            - "*"
      cel:
        expressions:
        - expression: |
            // For OpenTofu plans
            has(object.data) &&
            has(object.data.planned_values) &&
            object.data.planned_values.root_module.resources.
            filter(r, r.type == 'aws_eks_cluster' &&
                   has(r.values.enabled_cluster_log_types) &&
                   'audit' in r.values.enabled_cluster_log_types).size() > 0
          message: "EKS cluster must have audit logging enabled in OpenTofu plan"
        - expression: |
            // For live Kubernetes Event resources
            object.kind == 'Event' &&
            object.metadata.namespace == 'kube-system' &&
            (has(object.reason) && object.reason in ['AuditEnabled', 'PolicyLoaded'])
          message: "Cluster should generate audit events indicating logging is enabled"

    - name: eks-audit-logging-kubernetes
      match:
        any:
        - resources:
            kinds:
            - Event
            - Node
            - Pod
            namespaces:
            - kube-system
      cel:
        expressions:
        - expression: |
            // Kubernetes resource validation (same as before)
            object.kind == 'Event' &&
            (has(object.metadata.annotations) &&
             has(object.metadata.annotations['audit.k8s.io/level'])) ||
            object.kind == 'Node' &&
            (has(object.metadata.annotations) &&
             has(object.metadata.annotations['audit-config']))
          message: "Kubernetes resources should indicate audit logging is properly configured"
```

### 后续增强

在这个框架的后续迭代中，我们会探索如何利用基于 CEL 的 ValidatingPolicy 来做：

- **统一策略管理**，同时覆盖 OpenTofu plan 与 Kubernetes 资源
- **简化维护**，用同一份策略文件同时做 plan-time 和 runtime 校验
- **增强测试策略**，用同一批策略覆盖多种校验上下文
- **迁移范式**，从 Kyverno-JSON 转向基于 CEL 的做法
- **多云支持**，把合规校验扩展到 AKS 与 GKE

## 上手使用这个框架

### CNCF 社区成员快速开始

```bash
# Clone and test the complete framework
git clone https://github.com/ATIC-Yugandhar/cis-eks-kyverno.git
cd cis-eks-kyverno

# Test all policies (unit tests)
./scripts/test-kubernetes-policies.sh

# Test OpenTofu compliance (plan-time validation)
./scripts/test-opentofu-policies.sh

# Test with KIND cluster (integration with kube-bench)
./scripts/test-kind-cluster.sh

# Generate comprehensive compliance reports
./scripts/generate-summary-report.sh
```

### 仓库结构

```text
cis-eks-kyverno/
├── 📚 docs/                    # Documentation
├── 🛡️ policies/                # Organized Kyverno policies
│   ├── kubernetes/             # Runtime policies by CIS section
│   │   ├── control-plane/      # Section 2: Control Plane
│   │   ├── worker-nodes/       # Section 3: Worker Nodes
│   │   ├── rbac/               # Section 4: RBAC & Service Accounts
│   │   └── pod-security/       # Section 5: Pod Security
│   └── opentofu/               # Plan-time policies
├── 🧪 tests/                   # Comprehensive test cases
├── 🔧 scripts/                 # Automation scripts
├── 🏗️ opentofu/                # Infrastructure examples
│   ├── compliant/              # CIS-compliant configurations
│   └── noncompliant/           # Non-compliant for testing
├── 🔒 kube-bench/              # CIS node-level scanning
└── 📊 reports/                 # Generated compliance reports
```

## 📖 相关资源

- **[CIS EKS Benchmark v1.7.0](https://github.com/ATIC-Yugandhar/cis-eks-kyverno/blob/main/CIS_EKS_Benchmark_v1.7.0.md)**：完整控制清单（46 条）
- **[官方 CIS EKS Benchmark](https://www.cisecurity.org/benchmark/amazon_web_services)**：CIS 官方指南
- **[Kyverno 文档](https://kyverno.io/docs/)**：Kyverno 官方文档
- **[Kube-bench](https://github.com/aquasecurity/kube-bench)**：节点级 CIS 扫描
- **[AWS EKS 最佳实践](https://aws.github.io/aws-eks-best-practices/)**：AWS 安全指引
- **[OpenTofu 文档](https://opentofu.org/)**：基础设施即代码

## 结论

这个实现展示了如何用 Kyverno 策略把 CIS EKS 合规自动化。这套做法承认了一件事：不同类型的控制需要不同的校验工具。

KIND 测试环境提供了一条实用路径，让团队无需承担云上基础设施成本就能验证策略行为。每条策略都配有完整测试，用于验证合规与不合规两种场景下的预期行为。

这个实现可以作为参考，帮助理解 CIS 控制如何映射到 Kyverno 策略，以及自动化合规校验中需要考虑的实际问题。

---

## 总结

- **合规自动化的正确姿势是分层，不是找万能工具**：plan-time 管 IaC 配置（CIS 2.x/5.x 的静态部分），runtime 管集群资源（CIS 4.x/5.x），节点级管文件系统与进程参数（CIS 3.x）。三者边界清晰，硬要用一种工具覆盖全部，结果一定是漏检。
- **Kyverno 的边界要提前认清**：它挂在 admission webhook 上，只看得见 API 请求体，看不见节点文件、权限、属主和 kubelet 命令行。CIS Section 3 的 13 条控制里，Kyverno 只能碰到 Pod 上下文那一小部分。
- **kube-bench 是必要的高权限组件，也是风险点**：`privileged: true` + `hostPID` + 挂载 `/etc/kubernetes` 与 `/var/lib/kubelet`，意味着这个 Job 本身就是一个高危工作负载。生产里应限制其 ServiceAccount、把执行收敛到专用命名空间并审计其运行记录。
- **84% 的成功率是「测试结果」而不是「覆盖率」**：62 条策略中 52 通过、8 失败、2 跳过，Section 3 的 8/13 标为 HYBRID 表示必须靠 kube-bench 补齐；引用 95%+ 覆盖时应注明口径是「工具组合后可达」，而非单次扫描结果。
- **CEL ValidatingPolicy 是更可持续的方向**：一份策略同时吃 plan JSON 与集群资源，能消除 Kyverno-JSON 与 Kubernetes 策略两套维护的重复，也便于扩展到 AKS/GKE。
- 一句话：CIS 合规的难点不在「写策略」，而在「知道每条控制该由哪一层来判」。
