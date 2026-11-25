# 平台团队的 Kubernetes：用 k0s 与 k0rdent 在 OpenStack 上搭托管控制面

> 原文标题：Kubernetes for platform teams: Leveraging k0s and k0rdent
> 原文链接：https://www.cncf.io/blog/2026/04/27/kubernetes-for-platform-teams-leveraging-k0s-and-k0rdent/
> 发布日期：2026-04-27
> 原文作者：Prithvi Raj（CNCF Ambassador）、Shivani Rathod（Bacancy Technology）

---

## 核心要点

- Hosted Control Plane（HCP）把 API server、etcd 和 controller 从每个集群里抽出来，集中跑在一个管理集群中，从而砍掉「每集群至少 3 个控制面节点」的固定开销。
- 整条栈只需三件东西：k0s 起管理集群、k0rdent 做多集群编排、OpenStack 提供 worker VM；管理集群最低 4 CPU / 8 GB 即可起步。
- 新建集群退化成一次 `kubectl apply`：`ClusterDeployment` 里写 `template: openstack-hosted-cp`、`workersNumber: 2`，k0rdent 自己在后台把 VM 拉起来。
- 扩缩容同样是声明式的：把 `workersNumber` 从 2 改成 3，OpenStack 侧就会多出一台 worker VM，无需脚本或 runbook。
- 真正的收益是范式转移——从「管集群的人」变成「运维一套管集群的系统」，新集群只是系统预期内的一次事件。

## 导读

这是一篇动手向的教程，但它真正的论点是架构选择：多集群扩张时，成本失控的根源不是 worker 节点，而是每个集群都要自带一套控制面。作者用 k0s 起一个轻量管理集群，把 k0rdent 装进去当编排器，再让 k0rdent 在 OpenStack 上按声明把 worker 节点拉起来，全程 12 步走通「从零到可扩缩容的托管控制面集群」。读完你会拿到可直接粘贴的清单文件和命令，也会理解为什么「只创建了 worker 节点」这件事本身就是架构差异。

---

在我们的[上一篇博客](https://www.cncf.io/blog/2026/04/17/k3s-on-on-prem-infrastructures-the-gitops-way-writing-a-custom-k0rdent-template-from-scratch/)里，我们探讨了一个私有基础设施的 GitOps 用例：用 k0rdent 管理跑在 k3s 发行版上的多个集群。

但平台工程这个生态太大了，一篇博客连边都摸不到——要轻松管理多集群环境，或者把不同 Kubernetes 发行版各自的长处用起来，远不止这些。

说到底，成功不在于「跑起了 Kubernetes」，而在于**大规模、高效、一致地**跑起来。

这正是托管控制面（Hosted Control Plane，HCP）被设计出来要解决的问题。

### 那个没人愿意多谈的规模化问题

你怎么在管理几十上百个集群的同时，不让成本和复杂度一起失控？

开放基础设施既不小，也没在萎缩。实际上我日常遇到的多数实践者都把负载跑在 OpenStack 上。而一旦你在 OpenStack 上，多集群应用的管理难题不只是「存在」，而是会**叠加**：每加一个集群就多一层开销，而这层开销累积得很快。

这篇博客要讲的，就是把 k0s、k0rdent 和 HCP 组合起来，在 OpenStack 上得到一套可伸缩、成本可控、可上生产的 Kubernetes 平台。

### 我们到底在解决什么？

典型的 Kubernetes 部署里，每个集群都自带一套专属控制面——也就是说，光控制面本身就要占掉至少 3 个节点。把这套东西乘上 dev、staging、production 三套环境，你的资源在第一个业务 Pod 落地之前就已经被吃掉了。

这就是 HCP 要解决的问题。

HCP 不在每个集群的专属节点上跑 API server、etcd 和控制器，而是把它们全部跑在一个中心管理集群里。结果是更少的 VM、更低的成本、更简单的升级，以及覆盖整个集群舰队的单一控制面板。

而下面三者的组合：

- k0s（轻量级 Kubernetes）
- k0rdent（多集群编排）
- OpenStack（私有云基础设施）

就构成了一套**相当能打的平台工程栈**。

下图是这三层之间的职责划分：

{{< figure src="/images/posts/cncf/1472-kubernetes-for-platform-teams-leveraging-k0s-and-k0rdent/01-stack.svg"
    caption="k0rdent 跑在 k0s 管理集群里做编排，OpenStack 只负责提供 worker 节点 VM——控制面永远不落到业务集群的节点上。" >}}

#### 1. 准备环境

在碰 Kubernetes 之前，先确认基础环境是对的。绝大多数失败都发生在这一步。

**基础设施要求**

你需要：

- 一台 Linux VM 作为管理集群（推荐 Ubuntu 20.04/22.04）
  - 最低配置：4 CPU、8 GB RAM（越多越好）
- 一个可访问的 OpenStack project，具备：
  - 足够的配额（instances、volumes、floating IPs）
  - 可用的 network + subnet + router
  - 可用的镜像（Ubuntu cloud image）
  - 至少一个 flavor（例如 `m1.medium`）

#### 在 VM 上安装这些工具：

```
sudo apt update
sudo apt install -y curl wget jq unzip
```

安装 kubectl：

```
curl -LO https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl
chmod +x kubectl
sudo mv kubectl /usr/local/bin/
```

安装 Helm：

```
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
```

安装 OpenStack CLI：

```
pip install python-openstackclient
```

#### 2. 用 k0s 创建管理集群

之所以选 k0s，是因为它够轻、够简单，非常适合做管理集群。

#### 安装 k0s：

```
curl -sSLf https://get.k0s.sh | sudo sh
```

初始化并启动 controller：

```
sudo k0s install controller --single
sudo k0s start
```

等大约 30–60 秒，然后导出 kubeconfig：

```
sudo k0s kubeconfig admin > ~/.kube/config
```

验证：

```
kubectl get nodes
```

你应该看到一个处于 Ready 状态的节点。

#### 3. 在管理集群上安装 k0rdent

k0rdent 以控制器的形式运行在管理集群内，负责集群生命周期。

#### 添加 Helm 仓库：

```
helm repo add k0rdent https://charts.k0rdent.io
helm repo update
```

安装 k0rdent：

```
helm install kcm oci://ghcr.io/k0rdent/kcm/charts/kcm --version 1.8.0 -n kcm-system --create-namespace
```

验证安装：

```
kubectl get pods -n kcm-system
```

等到所有 Pod 都进入 Running 状态。如果没有，先看日志再往下走。

#### 4. 配置 OpenStack 访问凭据

这一步很关键。k0rdent 需要凭据才能代表你去创建 VM。

加载 OpenStack 凭据——你的 OpenStack 环境里应该有一个 `openrc.sh` 文件：

```
source openrc.sh
```

验证访问：

```
openstack server list
openstack network list
openstack image list
```

如果这些命令失败，先把 OpenStack 访问修好再继续。

#### 5. 为 OpenStack 凭据创建 Kubernetes Secret

k0rdent 要求的格式是 `clouds.yaml`。

创建文件：

```
apiVersion: v1
kind: Secret
metadata:
  name: openstack-cloud-config
  namespace: kcm-system
type: Opaque
stringData:
  clouds.yaml: |
    clouds:
      openstack:
        auth:
          auth_url: https://<OPENSTACK_AUTH_URL>
          username: <USERNAME>
          password: <PASSWORD>
          project_name: <PROJECT_NAME>
          user_domain_name: Default
          project_domain_name: Default
        region_name: RegionOne
        interface: public
        identity_api_version: 3
```

应用它：

```
kubectl apply -f cloud-config.yaml
```

#### 6. 创建 k0rdent 的 Credential 对象

这一步是告诉 k0rdent：去用那个 OpenStack Secret。

```
apiVersion: k0rdent.mirantis.com/v1beta1
kind: Credential
metadata:
  name: openstack-credential
  namespace: kcm-system
spec:
  type: openstack
  secretRef:
    name: openstack-cloud-config
```

应用：

```
kubectl apply -f credential.yaml
```

#### 7. 确认需要的 OpenStack 资源

必须使用你 OpenStack 环境里的真实名字。

运行：

```
openstack network list
openstack subnet list
openstack router list
openstack image list
openstack flavor list
```

你需要的值有：

- External network 名字（例如 `public`）
- 镜像名（例如 `ubuntu-20.04`）
- Flavor（例如 `m1.medium`）

*注意：这些值填错了，集群创建会静默失败或者只创建出一部分。*

#### 8. 创建 ClusterDeployment（核心步骤）

这就是你以声明方式定义 Kubernetes 集群的地方。下面是我们用的定义，你可以按需要调整：

```
apiVersion: k0rdent.mirantis.com/v1beta1
kind: ClusterDeployment
metadata:
  name: openstack-hcp
  namespace: kcm-system
spec:
  template: openstack-hosted-cp
  credential: openstack-credential

  config:
    workersNumber: 2

    flavor: m1.medium

    image:
      filter:
        name: ubuntu-20.04

    externalNetwork:
      filter:
        name: public

    identityRef:
      name: openstack-cloud-config
      cloudName: openstack
```

应用：

```
kubectl apply -f clusterdeployment.yaml
```

#### 9. 观察集群创建过程

现在系统开始在后台干活了。

观察资源：

```
kubectl get clusterdeployments -n kcm-system
kubectl get pods -n kcm-system
```

同时监控 OpenStack：

```
openstack server list
```

你应该能看到 worker VM 正在被创建出来。

重点：

- 控制面组件跑在管理集群内部
- OpenStack 里只创建 worker 节点

#### 10. 取回新集群的 kubeconfig

集群就绪后，k0rdent 会创建一个包含 kubeconfig 的 Secret。

```
kubectl get secret openstack-hcp-kubeconfig \
  -n kcm-system \
  -o jsonpath="{.data.value}" | base64 -d > kubeconfig.yaml
```

使用它：

```
kubectl get nodes --kubeconfig=kubeconfig.yaml
```

你应该能看到自己的 OpenStack worker 节点。

#### 11. 用真实负载验证

部署点简单的东西：

```
kubectl run nginx --image=nginx
kubectl get pods
```

需要的话把它暴露出来：

```
kubectl expose pod nginx --port=80 --type=NodePort
```

这一步确认集群是可用的。

#### 12. 测试扩缩容（对演示和验证都很重要）

编辑集群：

```
kubectl edit clusterdeployment openstack-hcp -n kcm-system
```

改动：

```
workersNumber: 3
```

再去 OpenStack 那边看：

```
openstack server list
```

应该会多出一台 VM。

这证明了：

> 声明式扩缩容是有效的 / k0rdent 会持续把实际状态收敛到期望状态。

很多人做到这里就以为自己「刚开了一个集群」。其实不是。我们搭出来的东西本质上是另一回事：

### 集中式控制面架构

传统部署里，每个集群都是一座孤岛：自己的 API server、自己的 etcd、自己的一整套东西。把它乘上五十，你得到的不是平台，而是**蔓延**。团队花在「让集群活着」上的时间，比花在用集群上的时间还多。

集中式控制面架构打破了这个模式。所有控制面都住在同一个管理集群里：一个地方管状态、一个地方接 API 请求、一个地方出事时去看。管理集群变成大脑，workload 集群变成它的延伸。

这不只是基础设施层面的优化，而是**责任如何分布**的架构性转变。

### 声明式的集群供给系统

在旧世界里，开一个集群意味着脚本、runbook，以及按特定顺序敲下的 CLI 命令。它是命令式的，而且只活在某个人的脑子里。

用了 k0rdent 之后，你只描述想要什么，系统自己想办法到达那里。供给过程因为**设计**而变得可复现、可审计、可版本控制——而不是碰巧如此。

### 多集群平台的地基

单个集群只是个工具。一个架构良好的多集群系统，才是一套服务于许多团队、许多负载、许多环境且保持一致性的平台，而每个使用者都不需要理解底层发生了什么。

这就是我们在这里铺下的东西。接入新集群不必重新设计架构；策略从单点强制执行；升级和观测整个舰队时，不用把每个集群都当成独一无二的雪花。

### 核心转变：从「以集群为中心」到「以平台为中心」

在这套架构之前，每个集群管自己，你的注意力和工具链会随着集群数量被切碎；在这套架构之后，一套系统管所有集群，每个新集群只是又一次预期内、已被处理的事件。

你不再把自己当成「管集群的人」，而是开始把自己当成「运维一套管集群的系统的人」。正是这个转变，让团队能在扩展基础设施的同时，不必以同等速度扩展运维心力。

你搭的不只是一个集群，你搭的是那个**生产集群的系统**。

两种拓扑的资源账对比：

{{< figure src="/images/posts/cncf/1472-kubernetes-for-platform-teams-leveraging-k0s-and-k0rdent/02-compare.svg"
    caption="传统拓扑把控制面成本乘以集群数，HCP 把控制面成本压在管理集群一处——这张账也是「从管集群到运维一套管集群的系统」的经济学基础。" >}}

### 欢迎来 k0s 和 k0rdent 社区看看

这篇博客里走完的这套栈——k0s、k0rdent、OpenStack——不只是技术上的组合。它代表着一个正在成长的生态：开源贡献者、平台工程师和基础设施实践者正在一起塑造「规模化生产级 Kubernetes」长什么样。

两个项目都是开源的、活跃维护的，而且确实是社区驱动的。如果这篇博客里的什么内容让你产生了疑问、想到了一个用例，甚至让你不同意，社区就是适合拿去讨论的地方。

想深入了解 k0rdent，可以在 [GitHub](https://github.com/k0rdent/k0rdent) 上翻项目，把问题或反馈带到 [CNCF Slack](http://slack.cncf.io/) 的 **#k0rdent** 频道。那里很活跃，贡献者和用户都在公开地建设。

至于 k0s，[GitHub 仓库](https://github.com/k0sproject/k0s)是跟进开发和贡献的最佳位置。在 [Kubernetes Slack](http://slack.kubernetes.io/) 上，**#k0s-users** 频道有实践者分享真实经验，**#k0s-dev** 则是核心开发讨论发生的地方——如果你想更深入或者向上游贡献，值得加进去。

学这套栈最好的方式不只是读：去搭它、弄坏它，然后和正在做同样事情的人一起提问。

> 💡 **译注**：HCP 之所以能省钱，关键在「控制面不跟着集群走」——API server、etcd、controller manager 是有状态且需要 quorum 的重组件，每个集群一套意味着 3 台机器长期空转。把它们挪进管理集群后，一台 VM 可以同时托管多个 workload 集群的控制面，代价是管理集群成了新的关键路径：它挂了，所有下游集群都失去 API 访问能力（业务 Pod 仍在跑，但无法调度和变更）。所以生产环境里管理集群本身要做高可用和备份，这也是 k0s 用 `--single` 起步、生产要改成 HA 控制面（`k0s controller` 多节点 + `k0s worker`）的原因。

## 总结

- **成本结构取决于控制面位置**：传统拓扑下每个集群至少 3 个节点只跑控制面，HCP 把这些节点折叠进一个管理集群，VM 数量随集群数增长得慢得多。
- **分工是三段式的**：k0s 提供轻量管理集群，k0rdent 提供编排控制器，OpenStack 只提供 worker VM——三者边界清晰，替换其中一层不至于推倒重来。
- **失败多发生在准备阶段**：网络名、镜像名、flavor、配额任一填错，集群创建会静默失败或只创建一部分，所以第 4、7 步的 `openstack ... list` 验证不能跳过。
- **声明式是收益的真正来源**：`workersNumber` 从 2 改到 3 就完成扩容，意味着供给过程可复现、可审计、可进版本库，而不是依赖某个人的记忆。
- **管理集群成了新的单点**：享受成本收益的同时，必须为管理集群自身设计高可用、备份与升级路径，否则一次故障会波及整个舰队。
