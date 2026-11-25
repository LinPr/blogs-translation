# 在本地基础设施上用 GitOps 跑 K3s：从零写一个自定义 k0rdent 模板

> 原文标题：K3s on On-Prem Infrastructures the GitOps Way: Writing a Custom k0rdent Template from Scratch
> 原文链接：https://www.cncf.io/blog/2026/04/17/k3s-on-on-prem-infrastructures-the-gitops-way-writing-a-custom-k0rdent-template-from-scratch/
> 发布日期：2026-04-17
> 原文作者：Shivani Rathod（Improwised Tech）、Prithvi Raj（CNCF Ambassador）

---

## 核心要点

- k0rdent 不自带 Proxmox provider，作者用一份约「只干基础设施」的自定义 Helm Chart 补上了这一层，走的是 **BYOT（Bring Your Own Template）** 路线。
- 不动态构建 VM 镜像，而是克隆预先准备好 cloud-init、SSH 和基础软件包的 **Proxmox 模板**，把镜像构建从关键路径上彻底拿掉。
- 三层职责严格切分：**Infrastructure** 造 VM、**Control Plane** 决定拓扑、**Bootstrap** 装 Kubernetes，每层只做一件事。
- Bootstrap 与 Control Plane 都用 `k3s-io/cluster-api-k3s` 的 **v0.3.0** 组件，通过 `BootstrapProvider` / `ControlPlaneProvider` 两个 CR 声明式安装。
- 最终效果是「删掉重来只是改配置」：集群可随时重建、扩缩、销毁，不再依赖只有作者看得懂的 bash 脚本。

## 导读

Kubernetes 在本地机房（on-prem）落地时最痛的不是装不上，而是装完就没人敢动——手工建 VM、一次性的 bash 脚本、不可复现的集群。这篇文章给出一条具体出路：用 k0rdent 做声明式多云/多集群管理，用 K3s 做轻量级 Kubernetes 引导，用 Proxmox 做承载 VM 的底座。作者不讲理论，直接把「我们集群真实是怎么被创建出来的」拆成三个 provider 逐层写给你看，包括自建 Helm Chart 的边界、`BootstrapProvider` 的 CR 长什么样、以及为什么选 BYOT 而不是每次重建镜像。如果你正在给本地机房找一个可复现的 GitOps 方案，这篇是可直接照抄的骨架。

---

Kubernetes 今年满 12 岁。这十二年里，它从 Google 的一个副项目长成了现代基础设施的操作系统——从大型机到 GPU，从多云、混合云到本地机房与边缘，到处都在跑。CNCF 生态也随之扩张，把 Kubernetes 当初留下的那些空白一块块补上。

这篇博客不打算覆盖所有空白，只讲一个具体交集：**用 K3s 在本地基础设施（本文的场景是 Proxmox）上跑轻量级 Kubernetes，并用 k0rdent 做声明式的多集群管理。**

如果你在本地机房跑过 Kubernetes，下面这些痛你肯定熟：

- 手工创建 VM
- 只有*你自己*看得懂的 bash 脚本
- 集群装好能用一次，之后就再也没人敢碰

我们想要的是声明式、可重复、干净，同时又对本地环境友好的东西。k0rdent、Proxmox 和 K3s 就是在这个诉求下凑到一起的。

本文会完整走一遍我们如何整理出一个交付用例，然后用 k0rdent 在本地环境里交付一个 K3s 集群：自己写 Helm Chart，走 k0rdent 的 **Bring Your Own Template（BYOT）** 路径。这不是一篇理论文章，我们的集群就是这么创建出来的。

## 全貌

我们想搭的东西是这样的：

- 很多终端用户把自己的基础设施层放在本地机房，那就让我们来帮你把这层建起来。
- 用**已有的 VM 模板**，而不是每次重新构建镜像
- 用 **k0rdent** 管理完整的集群生命周期
- 用 **K3s** 作为 Kubernetes 的引导层

宏观上看，流程是这样：

```
User → k0rdent
         ↓
Proxmox Infrastructure (BYOT VMs)
         ↓
Control Plane Provider
         ↓
Bootstrap Provider (K3s)
         ↓
Running Kubernetes Cluster
```

每一层只负责一件事，并且把它做好。

## 为什么「本地机房 + k0rdent」是成立的组合

Proxmox 只是自建环境的一个例子。但 Kubernetes 落到本地机房，结果往往是手工打磨出来的、难以扩容、更难复现。

k0rdent 改变的是这种思维方式。你不再用脚本描述*事情该怎么做*，而是声明*你想要什么*，剩下的交给 reconcile 循环。

下图是 k0rdent 的三层职责切分：

{{< figure src="/images/posts/cncf/1468-k3s-on-on-prem-infrastructures-the-gitops-way-writing-a-custom-k0rdent-template-from-scratch/01-provider-layers.svg"
    caption="三层各管一段：基础设施层只造 VM，控制面层决定哪些节点承担 control plane，引导层负责把 K3s 装上去。三者之间只通过 CR 与状态的声明式契约耦合。" >}}

k0rdent 提供了清晰的关注点分离：

1. **Infrastructure** —— 交付 VM
2. **Control Plane** —— 配置集群拓扑
3. **Bootstrap** —— 安装并初始化 Kubernetes

正是这种切分，让 Proxmox 的集成出乎意料地干净。

## 第一步：基础设施 Provider（BYOT）

k0rdent 并不自带原生的 Proxmox provider，所以我们自己写了一个。

我们创建了一份自定义 Helm Chart，让它充当 Proxmox 的 Infrastructure Provider。

### 为什么要 Bring Your Own Template？

我没有在每次交付时动态构建 VM 镜像，而是直接使用已有的 Proxmox VM 模板。这些模板里已经启用了 cloud-init、配好了 SSH 访问、装好了基础 OS 软件包。

这带来三个好处：

- **VM 交付更快** —— 关键路径上没有任何镜像构建
- **操作系统加固更可控** —— 加固在 Kubernetes 工作流之外完成
- **排障更容易** —— 出问题时，VM 这一层是已知量

### 这份 Helm Chart 做什么

Proxmox 基础设施 Chart 的职责是刻意收窄的——它*只*处理基础设施：

- 与 Proxmox API 通信
- 从模板克隆 VM
- 设置 CPU、内存和网络
- 注入 SSH 密钥
- 把 VM 元数据回传给 k0rdent

这里面没有任何 Kubernetes 逻辑，只有干净的 VM 交付。

## 第二步：控制面 Provider

Proxmox provider 的 Helm Chart 在这里可以找到：<https://github.com/Improwised/charts/tree/main/charts/cluster-api-provider-proxmox>

VM 一旦存在，控制面 Provider 就接手了。它的职责是：

- 决定哪些节点是控制面节点
- 应用集群级配置
- 与 bootstrap provider 协同

在我们的部署里，控制面节点跑在 Proxmox VM 上，VM 的详细信息由基础设施 Provider 直接流入。

角色是声明式分配的，于是集群给人的感觉是**刻意设计出来的**，而不是意外长成的。

## 第三步：用 K3s 引导 Kubernetes

引导层我选了 K3s——它在这里非常合适。

**为什么是 K3s？** 它轻量、安装快、依赖极少，而且本身就是为本地机房和边缘环境量身定做的。

Provider 的定义长这样：

```yaml
apiVersion: operator.cluster.x-k8s.io/v1alpha2
kind: BootstrapProvider
metadata:
  name: k3s
spec:
  version: v0.3.0
  fetchConfig:
    url: https://github.com/k3s-io/cluster-api-k3s/releases/v0.3.0/bootstrap-components.yaml
  {{- if .Values.configSecret.name }}
  configSecret:
    name: {{ .Values.configSecret.name }}
    namespace: {{ .Values.configSecret.namespace | default .Release.Namespace | trunc 63 }}
  {{- end }}
```

---

```yaml
apiVersion: operator.cluster.x-k8s.io/v1alpha2
kind: ControlPlaneProvider
metadata:
  name: k3s
spec:
  version: v0.3.0
  fetchConfig:
    url: https://github.com/k3s-io/cluster-api-k3s/releases/v0.3.0/control-plane-components.yaml
  {{- if .Values.configSecret.name }}
  configSecret:
    name: {{ .Values.configSecret.name }}
    namespace: {{ .Values.configSecret.namespace | default .Release.Namespace | trunc 63 }}
  {{- end }}
```

### Bootstrap Provider 做什么

Bootstrap Provider 的 Helm Chart 负责 K3s 的生命周期：

1. 在第一个控制面节点上安装 K3s
2. 取出 cluster token
3. 把其余控制面节点和 worker 节点拉进集群
4. 生成 kubeconfig 访问凭据

这一步完成，Kubernetes 就起来了。

> 💡 **译注**：为什么这里是两个 CR 而不是一个？这是 Cluster API 的「provider 三段式」抽象在起作用：Infrastructure Provider 产出机器（`ProxmoxMachine`）、Control Plane Provider 决定这些机器里谁是控制面（`K3sControlPlane`）、Bootstrap Provider 负责把某个机器变成可加入集群的节点（`K3sConfig`）。拆开的好处是三者可以自由组合——同一套 Proxmox VM 交付逻辑，既能引导 K3s，也能换成 kubeadm；同一套 K3s 引导逻辑，既能跑在 Proxmox 上，也能跑在 AWS 上。代价是你必须接受「一个集群的创建要被三个控制器接力完成」这个心智模型，出问题时要判断是哪个控制器卡住了。

## k0rdent 如何把这一切串起来

通过这种方式，系统会**持续 reconcile** 期望状态：

1. 交付 Proxmox VM
2. 等待它们变得可达
3. 把 VM 数据交给控制面 Provider
4. 触发 K3s 引导流程
5. 持续 watch —— 并纠正漂移

下图是这个持续调和回路：

{{< figure src="/images/posts/cncf/1468-k3s-on-on-prem-infrastructures-the-gitops-way-writing-a-custom-k0rdent-template-from-scratch/02-reconcile-loop.svg"
    caption="k0rdent 不是一次性执行脚本，而是常驻的控制器：只要实际状态偏离期望，回路就会重新走一遍，漂移被自动拉回。" >}}

结果是：**一个完全声明式、被托管的 K3s 集群，跑在你自己的本地环境里。**

## 最终你得到什么

等一切稳定下来，你会有：

- 一个跑在本地 VM 上的可用 K3s 集群
- 声明式交付出来的控制面与 worker 节点
- 一套随时可以重建、扩容或销毁的环境

扩集群不再是一个周末项目，重建它也不再是件可怕的事——它只是配置而已。

在本地机房跑 Kubernetes，不一定非得靠胶带和 bash 脚本。借助 k0rdent 的 BYOT 路径，你的本地基础设施就成了一等公民：声明式、可复现、被当作正式资产对待。如果你的基础设施没有被开箱支持，那就自己写模板。这正是全部意义所在。

---

## 总结

- **BYOT 的价值在于补生态空白**：k0rdent 没有原生 Proxmox provider，写一份只处理「造 VM」的 Helm Chart 就够，不必等上游支持。
- **把镜像构建移出关键路径**：克隆预置模板（cloud-init + SSH + 基础包）比每次构建镜像快得多，也让 OS 加固和 Kubernetes 工作流解耦。
- **三段式 provider 是这套方案的核心抽象**：Infrastructure / Control Plane / Bootstrap 各自独立、可自由组合，代价是排障时要判断三个控制器里是哪个卡住了。
- **声明式的真正收益是「可重建」**：集群能随时重建、扩缩、销毁，从「一次性的手工制品」变成「一份配置」。
- **适用边界**：文中方案面向本地机房与边缘这类缺少托管 K8s 的环境；如果你已经在公有云上，k0rdent 的这层抽象带来的收益会小很多。
