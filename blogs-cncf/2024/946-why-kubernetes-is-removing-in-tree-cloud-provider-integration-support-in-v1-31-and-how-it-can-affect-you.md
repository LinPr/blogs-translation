# 为什么 Kubernetes 在 v1.31 中移除 in-tree 云厂商集成支持，以及它会如何影响你

> 原文标题：Why Kubernetes is removing in-tree cloud-provider integration support in v1.31, and how it can affect you
> 原文链接：https://www.cncf.io/blog/2024/09/27/why-kubernetes-is-removing-in-tree-cloud-provider-integration-support-in-v1-31-and-how-it-can-affect-you/
> 发布日期：2024-09-27
> 原文作者：Reza Ramezanpour

---

## 核心要点

- Kubernetes v1.31 起，`--cloud-provider` 的合法取值只剩 `external`；`gcp`、`aws` 等 in-tree 取值会导致 kubelet 报错甚至无法启动。
- 移除 in-tree 集成的目的有二：让云厂商脱离 Kubernetes 发版节奏独立迭代；让没有 in-tree provider 的云厂商站在同一起跑线。
- 收益是核心二进制（kubelet、kube-apiserver、kube-controller-manager）不再引入云厂商 SDK 依赖，二进制更小、外部依赖带来的安全面更窄。
- 迁移三步：kubelet 加 `--cloud-provider=external`、关掉发行版自带的 cloud-controller（K3s 是 `--disable-cloud-controller`）、再部署独立的 cloud-controller-manager。
- 用 Calico 这类自带 IPAM 的 CNI 时，必须传 `--controllers=*,-nodeipam` 与 `--configure-cloud-routes=false`，否则会和 CNI 抢地址分配；节点在 CCM 初始化完成前会一直带着一个不会被移除的 taint，这是「节点一直 NotReady」的常见原因。
- 排障入口只有一个：`kubectl logs -n kube-system ds/cloud-controller-manager`；端口 10258 被占用通常意味着旧的内置 controller 没关。

## 导读

这篇文章回答一个很具体的迁移问题：Kubernetes v1.31 把 in-tree 云厂商集成彻底删掉之后，一个跑在 GCP 上的自建集群该怎么改。作者不是泛泛讲设计动机，而是拿 K3s + Calico + GCP 这套真实组合，一步步走完 kubelet 参数、K3s 内置 controller 关闭、cloud.config、CCM DaemonSet 的镜像与启动参数，最后用创建 LoadBalancer Service 验证。中途他还给出两个真实报错日志，一个是端口冲突、一个是权限缺失，都是迁移时最容易撞上的。读完你能拿到一份可以照着做的清单，以及一套判断「卡在哪一层」的方法。

---

Kubernetes 以其模块化、以及与云环境的集成能力著称。在其发展历程中，Kubernetes 为大多数云厂商提供了 in-tree 的云厂商集成，让我们可以通过 API 调用创建云上资源，而不必为了部署一个能用上底层网络基础设施能力的集群而绕一大圈。然而随着 Kubernetes v1.31 的发布，这一行为[将会改变](https://kubernetes.io/blog/2024/08/13/kubernetes-v1-31-release/#removal-of-in-tree-provider-feature-gates)，而现在正是为它做规划的最佳时机。

本文会以 Google Cloud Provider 基础设施为例，审视云厂商集成是怎么工作的、以及我们如何在不破坏现有环境的前提下升级到更高版本的 Kubernetes。

## 什么是云厂商集成？

Kubernetes 中的 cloud provider controller 负责通过 HTTP/S 请求在集群与云服务之间建立通信。它处理把云上资源（如存储或负载均衡器）接入集群运维这类任务。例如，持久卷往往绑定到由云厂商管理的磁盘申领上。此外，该控制器还支持其他云集成能力，比如为对外/对内暴露的 Service 自动创建负载均衡器。

理解云厂商集成最直观的方式是：当你在集群里创建一个 `type: LoadBalancer` 的 Service，然后等着那个「魔法」把 `external-ip` 从 `<pending>` 变成真实 IP 地址。

下图展示了我们都在等待的那一刻——一切看起来都该是这样：

## Kubernetes 社区为什么要移除 in-tree 集成

这一举措的主要目标，是让云厂商能够脱离 Kubernetes 核心的发版周期，独立开发和发布自己的服务；同时让那些没有 in-tree provider 的云厂商也能站在同一起跑线上。把云厂商相关代码从 Kubernetes 核心中分离出去之后，「Kubernetes 核心」与生态中的云厂商之间就有了清晰的职责划分。这也保证了各云厂商把自己的服务接入 Kubernetes 时，方式上的一致性与灵活性。

把每个云厂商的代码放进它自己的仓库或模块，会带来几个好处：

- Kubernetes 核心组件（如 kubelet、kube-apiserver 和 kube-controller-manager）将不再依赖云厂商特有的 API 及其关联依赖，从而得到更精简的二进制，并减少外部依赖带来的潜在安全风险。
- 云厂商可以按自己的节奏发布新特性或修 bug，不必被 Kubernetes 的发版时间线绑住。

这种思路带来了更敏捷的开发和更精简的 Kubernetes 核心生态。

下图对比两种形态的职责边界：

{{< figure src="/images/posts/cncf/946-why-kubernetes-is-removing-in-tree-cloud-provider-integration-support-in-v1-31-and-how-it-can-affect-you/01-in-tree-vs-out-of-tree.svg"
    caption="in-tree 与 out-of-tree 两种云厂商集成形态：前者的代码在 Kubernetes 仓库内、随 Kubernetes 发版；后者把 CCM 拆成独立仓库与独立镜像，cloud-provider 取值只剩 external。" >}}

好，如果你准备好了，接下来我们继续搭建一个使用 out-of-tree GCP 云厂商支持的集群。

## 前置要求

本文没有硬性要求。你可以像读一本喜欢的小说那样一路读下去，了解提升自己所需的步骤。但如果你喜欢动手，有几个条件可以让你在自己的 Google Cloud 账号里把环境搭出来。

1. 一个 Google Cloud 账号
2. 已用你的账号配置好的 Google Cloud CLI
3. git
4. Terraform
5. 能访问互联网

## 演示集群

为了帮你更好地理解这个过程，我用 Terraform 做了一个演示脚本项目，放在 [GitHub](https://github.com/frozenprocess/demo-cluster) 上。它能帮你快速搭起一个测试环境，让你可以跟着本教程一步步操作。

克隆仓库：

```
git clone https://github.com/frozenprocess/demo-cluster.git
cd demo-cluster
```

把 examples 目录下的 gcp 模板复制到当前目录：

```
cp examples/main.tf-gcpmulticluster main.tf
```

用你常用的编辑器打开 `main.tf`，把[自动云集成](https://github.com/frozenprocess/demo-cluster/blob/4151939c5bb153f5be18ee1b4752557e2984cf7a/examples/main.tf-gcpmulticluster#L25)改成 `true`。

**注意：** 如果你用的是试用账号，请把 `main.tf` 文件里的[云主机类型](https://github.com/frozenprocess/demo-cluster/blob/4151939c5bb153f5be18ee1b4752557e2984cf7a/examples/main.tf-gcpmulticluster#L23)调整为试用允许的规格（[第 23 行](https://github.com/frozenprocess/demo-cluster/blob/4151939c5bb153f5be18ee1b4752557e2984cf7a/examples/main.tf-gcpmulticluster#L23)和[第 28 行](https://github.com/frozenprocess/demo-cluster/blob/4151939c5bb153f5be18ee1b4752557e2984cf7a/examples/main.tf-gcpmulticluster#L28)）。

把第 25 行从：

```
  disable_cloud_provider = false
```

……改成：

```
  disable_cloud_provider = true
```

用下面的命令安装所需的 provider：

```
terraform init
```

**注意：** 完成下一步会在你的账号里创建云资源，并按使用时长计费。

然后执行下面的命令，检查即将在你的 Google Cloud 账号中创建的资源，并确认提交：

```
terraform apply 
```

用输出里的 `demo-connection` 通过 ssh 登录实例。

### GCP 权限

由 demo-cluster 项目创建的环境，其权限是内嵌在虚拟机实例上的，这对启用云厂商集成至关重要。与实例关联的这些角色和 IAM 权限，就是向云 API 发出资源创建请求时所使用的身份。

**注意：** 你可以[在这里](https://github.com/frozenprocess/demo-cluster/blob/65ac9ccc87ccd05ee48f683ca3d3f29bf4936d72/calico-k3s-gcp/main.tf#L89)查看演示实例创建负载均衡器所需的最小权限清单。

如果你正打算在自己的环境里完成云厂商集成，请确保你有一个具备以下权限的角色：

创建这个角色之后，还需要创建一个 IAM service account 身份并与该角色关联。这一步可以[通过 Google Cloud Console](https://console.cloud.google.com/iam-admin/iam) 完成。

创建好角色和 IAM 身份后，在 GCP 里打开你的 VM 实例并编辑配置。在这里请务必给实例分配一个网络标签（用于自动化部署防火墙规则），并在 API 身份管理里选择刚创建好的 service account。

到这里，cloud provider controller 通过 GCP API 发起资源创建请求所需的一切都已配置齐全。

### 准备 kubelet

在安装云厂商集成之前，我们必须先做几步准备。首先，需要用合适的参数来运行 kubelet。

这些参数是：

```
--kubelet-arg=cloud-provider=external 
```

如果你以前配置过 Kubernetes，`cloud-provider=external` 看起来会很眼熟。在 v1.29 之前，我们可以把 cloud-provider 参数设为 `gcp`、`aws` 等来使用 in-tree 云厂商。但在较新的版本里这样用会报错，某些情况下甚至会让 Kubernetes 进程无法运行。目前在新版本中，cloud-provider 的唯一合法取值就是 `external`。

**注意：** 请记住，如果你启用了云厂商集成，节点上会带一个 taint，直到 provider 完全初始化才会被移除。相关说明见[这里](https://kubernetes.io/docs/tasks/administer-cluster/running-cloud-controller/#running-cloud-controller-manager)。

### K3s 默认 provider

默认情况下，K3s 自带一个内置的 cloud-controller 组件，在使用云厂商特定集成之前必须先把它关掉。这可以通过在 K3s 命令后追加以下参数实现：

```
--disable-cloud-controller
```

**注意：** 在全新安装时，你可以在 K3s 安装命令里一次完成这两步。[这里](https://github.com/frozenprocess/demo-cluster/blob/65ac9ccc87ccd05ee48f683ca3d3f29bf4936d72/files/k3s-cp.sh#L17-L21)是一个例子。

如果你在跟着本文的例子做、并且已经在 Terraform 里禁用了 provider，用下面的命令启用外部 provider：

```
sed -i '/^$/d' /etc/systemd/system/k3s.service
echo -e "\t'--kubelet-arg=cloud-provider=external' \\" | sudo tee -a /etc/systemd/system/k3s.service
echo -e "\t'--disable-cloud-controller'" | sudo tee -a /etc/systemd/system/k3s.service
```

用下面的命令重新加载服务并重启 K3s server：

```
sudo systemctl daemon-reload
sudo systemctl restart k3s
```

### GCP cloud provider 配置

GCP cloud provider 可以通过配置文件来配置。这个文件告诉 provider 如何与你的云资源交互、在哪儿生成所需的资源。完整的选项列表见[这里](https://github.com/kubernetes/cloud-provider-gcp/blob/8929defaa3f0403684fd6d74d60c4506a0e0bc94/providers/gce/gce.go#L203-L234)。

下面的例子展示了运行该控制器所需的最小配置：

```
[Global]
project-id=<YOUR-GCP-PROJECT-ID>
network-name=<YOUR-VPC-NAME>
node-tags=<YOUR-INSTANCE-NETWORK-TAG> We assigned this in GCP permissions step
```

> 💡 **译注**：这三行里的 `<...>` 是占位符，需要替换成你自己的 GCP project ID、VPC 名称，以及上一步给实例打的网络标签。`node-tags` 决定 CCM 给哪些节点挂防火墙规则，写错会表现为负载均衡器建好了但健康检查一直不通过——因为 CCM 找不到该放行哪些节点。

在你用 demo-cluster 项目创建的测试环境里，`/tmp/` 目录下已经生成了一个名为 `cloud.config` 的配置文件。

用下面的命令为 provider 创建所需的配置项：

```
kubectl create cm -n kube-system cloud-config --from-file=/tmp/cloud.config
```

## Cloud controller DaemonSet

所需配置和权限都准备好了，现在该部署 cloud controller 了。先从[这里](https://github.com/kubernetes/cloud-provider-gcp/blob/master/deploy/packages/default/manifest.yaml)下载 DaemonSet manifest，用你常用的编辑器打开。

**注意：** 如果你用的是演示环境，控制面的 `tmp` 目录里已经为你生成了一个名为 `cloud-controller.yaml` 的 DaemonSet 模板文件。

### Cloud controller 配置

在上一节下载的默认 manifest 里，GCP cloud provider 的配置是以[文件形式](https://github.com/kubernetes/cloud-provider-gcp/blob/8929defaa3f0403684fd6d74d60c4506a0e0bc94/deploy/packages/default/manifest.yaml#L67-L77)从宿主机挂载进去的。对本文来说这是一种很好的配置加载方式，但我们要改用上一步创建的 ConfigMap。

只需从模板里删掉下面这几行：

```
volumeMounts:

        - mountPath: /etc/kubernetes/cloud.config

          name: cloudconfig

          readOnly: true

      hostNetwork: true

      priorityClassName: system-cluster-critical

      volumes:

      - hostPath:

          path: /etc/kubernetes/cloud.config

          type: ""

        name: cloudconfig
```

删掉这些行之后，在原来的位置加上下面这段：

```
volumeMounts:

        - mountPath: /etc/kubernetes/cloud.config

          name: cloudconfig

          readOnly: true

      hostNetwork: true

      priorityClassName: system-cluster-critical

      volumes:

      - hostPath:

          path: /etc/kubernetes/cloud.config

          type: ""

        name: cloudconfig
```

> 💡 **译注**：原文这两段代码块内容一致，是排版失误——作者本意是「删掉 hostPath 挂载、换成 ConfigMap 挂载」，但贴出来的第二段没有改动。实际操作时，正确做法是把 `volumes` 里的 `hostPath` 改成引用名为 `cloud-config` 的 ConfigMap，`volumeMounts` 部分保持不变。照抄原文会得到一个仍然从宿主机读文件、而你并没有这个文件的 DaemonSet。

这一改动让我们可以把 ConfigMap 当作文件在 controller 容器里使用。

### 镜像版本

我们还需要改掉 Deployment 使用的镜像。每个镜像都对应一个 Kubernetes 版本，可以在仓库的 [release 页面](https://github.com/kubernetes/cloud-provider-gcp/tags)确认对应关系。

**注意：** 可用的镜像 tag 列表见[这里](https://github.com/kubernetes/k8s.io/blob/d71423c05e3f6d6158215ae080ccf1af778a3ae5/registry.k8s.io/images/k8s-staging-cloud-provider-gcp/images.yaml#L1-L7)。

把镜像从：

```
image: k8scloudprovidergcp/cloud-controller-manager:latest
```

……改成：

```
image: registry.k8s.io/cloud-provider-gcp/cloud-controller-manager:v27.1.6
```

我们选用 v27.1.6，因为我们这个 K3s 测试环境与它的 Kubernetes 版本最为兼容。

下图展示了 cloud manager 与 Kubernetes 版本之间的对应关系。

### 配置 Cloud Controller Manager 二进制

cloud controller manager 二进制接受大量参数，用来改变它针对底层环境的行为。

例如，我在本文中提供的 demo-cluster 配置了 Calico CNI，它为集群提供网络与安全能力。在这套配置里，Calico 被设置为给 Pod 分配 IP 地址。

回到我们的 manifest，找到下面这段：

```
       # ko puts it somewhere else... command: ['/usr/local/bin/cloud-controller-manager']
       args: [] # args must be replaced by tooling
```

……改成：

```
command:
       - /cloud-controller-manager
       - --cloud-provider=gce
       - --leader-elect=true
       - --use-service-account-credentials
       - --allocate-node-cidrs=true
       - --configure-cloud-routes=false
       - --cidr-allocator-type=CloudAllocator
```

下面快速过一遍上面这些关键改动，以及背后的考虑。

`— cloud-provider=gce` 告诉 manager 我们使用的是 Google Cloud 基础设施。

`— use-service-account-credentials` 之所以使用，是因为我们的 VM 通过分配给它们的 service account 已具备必要权限（这一步在 Terraform [这里](https://github.com/frozenprocess/demo-cluster/blob/9d82590b73efa5e114b2f0ac185e34fe26d2030d/calico-k3s-gcp/main.tf#L80-L96)完成）。

`— controllers=*,-nodeipam` 用于禁用 IPAM，因为我们的环境里由 [Calico Open Source](https://github.com/projectcalico/calico/)（演示环境里打包的 CNI）负责分配 IP 地址。这让我们可以用不属于 VPC 的独立私有 IP 来扩展集群，从而获得默认 provider 分配 IP 之外的灵活性，避免将来出现 IP 耗尽问题。

`—cloud-config=/etc/cloud-config/cloud.config` 是帮助 manager 判断把资源部署到哪儿的配置文件。

如果你想了解命令中用到的其他选项，点击[这里](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-controller-manager/)。

如果你在跟做 demo-cluster 环境，tmp 目录里已经提供了可用的副本。

```
kubectl create -f /tmp/cloud-controller.yaml
```

等待 cloud provider Pod 启动起来。

```
kubectl get pod -n kube-system
```

## 创建一个负载均衡器 Service

一切配置就绪，终于可以创建 Service 了。

用下面的命令创建一个负载均衡器 Service：

```
kubectl create -f -<<EOF
apiVersion: v1
kind: Service
metadata:
 name: example-service
spec:
 selector:
   app: example
 ports:
   - port: 8765
     targetPort: 9376
 type: LoadBalancer
EOF
```

到这一步，你的 Service 应该已经拿到来自 provider 的 IP 地址了。🎉

整条链路的走向如下：

{{< figure src="/images/posts/cncf/946-why-kubernetes-is-removing-in-tree-cloud-provider-integration-support-in-v1-31-and-how-it-can-affect-you/02-loadbalancer-path.svg"
    caption="LoadBalancer Service 的准备过程：CCM watch 到 Service 后向 GCP API 发起 HTTP/S 请求，再把分配到的地址写回 Service 的 status。" >}}

## 排障

本文有意营造出「一切都会顺利运行」的印象，但在真实场景中，你可能会遇到各种各样的问题，比如权限变化，或者组件更新后的行为与预期不符。

排查云厂商集成问题最好的地方是日志。可以用下面的命令查看：

```
kubectl logs -n kube-system ds/cloud-controller-manager
```

例如，如果你忘了禁用 K3s 内置的 cloud-controller 组件，会在 Pod 里看到这样的错误：

```
I0906 17:14:08.469610       1 serving.go:348] Generated self-signed cert in-memory

I0906 17:14:09.062781       1 serving.go:348] Generated self-signed cert in-memory

W0906 17:14:09.062820       1 client_config.go:618] Neither --kubeconfig nor --master was specified.  Using the inClusterConfig.  This might not work.

failed to create listener: failed to listen on 0.0.0.0:10258: listen tcp 0.0.0.0:10258: bind: address already in use

Error: failed to create listener: failed to listen on 0.0.0.0:10258: listen tcp 0.0.0.0:10258: bind: address already in use
```

如果缺少某项 GCP 权限，你会看到类似下面的内容：

```
E0906 17:24:43.925274       1 gce_loadbalancer_external.go:140] ensureExternalLoadBalancer(aaaaaaaaaaaaaaaaaaaaaaaaa(default/example-service)): Failed to release static IP 34.68.226.31 in region us-central1: googleapi: Error 403: Required 'compute.addresses.delete' permission for 'projects/calico-rocks/regions/us-central1/addresses/aaaaaaaaaaaaaaaaaaaaaaaa', forbidden.
```

## 清理

由于云资源是按分钟计费的，我们需要尽快清理环境。做法是先确认 Kubernetes 集群里所有 `loadbalancer` 类型的 Service 都已删除，然后退出 SSH 会话并执行：

```
terraform destroy
```

如果没有清理这些 Service，你可能会看到类似下面的错误：

```
module.cluster-a.google_tags_tag_key.tag_key: Still destroying... [id=tagKeys/281480681984856, 10s elapsed]

module.cluster-a.google_tags_tag_key.tag_key: Destruction complete after 10s

╷

│ Error: Error waiting for Deleting Network: The network resource 'projects/calico-rocks/global/networks/k3s-demo-olmxliag' is already being used by 'projects/calico-rocks/global/firewalls/k8s-ef18857c633faeda-node-http-hc'

│ 

│
```

遇到这种情况，你需要先在 Google Cloud 账号里手动删掉相应资源，然后重新执行 Terraform 的清理步骤。

## 结论

Kubernetes 是一个充满活力的项目，每一次发布都带来更多灵活性和特性。虽然现在创建集群比以往任何时候都更容易，但关注 Kubernetes 官方博客、跟上最新动态仍然很重要。

本文可以用来在 GCP 上接入 out-of-tree provider。不过同样的流程也适用于其他厂商，例如 AWS、Azure、Alibaba、IBM 等。

## 总结

- **这是一次接口性质的变更，不只是实现变更**：`--cloud-provider` 从「可以填厂商名」变成「只能填 external」，v1.29 之前的老配置在 v1.31 上不是降级而是直接跑不起来。
- **迁移的真正难点在「两套 controller 不能共存」**：K3s 这类发行版自带内置 cloud-controller，忘记 `--disable-cloud-controller` 的症状是 10258 端口被占用，日志里写得很清楚但不容易联想到根因。
- **CNI 与 CCM 的 IPAM 职责必须二选一**：用 Calico 就要显式禁用 nodeipam 与 cloud routes，否则两边同时分配地址，集群扩到一定规模才会暴露问题。
- **迁移期节点会带 taint 且不会自动解除**，直到 CCM 完全初始化。看到节点 NotReady 先看 CCM 日志，不要急着去查 kubelet 或网络。
- **排障顺序建议**：先看 CCM 日志，再看 GCP 权限报错（`403 Required 'compute.addresses.delete'`），最后才怀疑 manifest。前两者占真实故障的绝大多数。
- 一句话：这次移除不是「云上用户的事」，任何用了 `LoadBalancer` Service 或 `PersistentVolume` 的自建集群，升级前都要先把 CCM 这条链路单独跑通一次。
