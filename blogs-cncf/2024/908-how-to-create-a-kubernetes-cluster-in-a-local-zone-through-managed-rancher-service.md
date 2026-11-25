# 如何通过 Managed Rancher Service 在 Local Zone 中创建 Kubernetes 集群

> 原文标题：How to create a Kubernetes cluster in a Local Zone through Managed Rancher Service
> 原文链接：https://www.cncf.io/blog/2024/08/27/how-to-create-a-kubernetes-cluster-in-a-local-zone-through-managed-rancher-service/
> 发布日期：2024-08-27
> 原文作者：Aurélie Vache

---

## 核心要点

- OVHcloud 的 Managed Rancher Service（MRS）当时处于 **Beta**，基于开源 Rancher 构建，Beta 期间可以免费试用。
- Local Zone 是 region 的延伸，把云服务推到离用户更近的位置，目的是降低时延、提升性能并满足数据驻留要求。
- 整个演示落地在一个 Local Zone 的 **5 台 Compute 实例**上：3 台 `etcd + controlplane`、2 台 `worker`，由 Rancher 的 Custom driver 用注册命令自举成 k3s 集群。
- 高可用底线是「`etcd` 至少 3 节点、`controlplane` 至少 2 节点、`worker` 至少 2 节点」，且 `worker` 角色不应与 `etcd` / `controlplane` 混部在同一节点上。
- 最终 `kubectl get no` 显示 5 个节点全部 `Ready`，版本 `v1.27.14+k3s1`，集群状态从 `Active` 可直接用下载的 kubeconfig 连接。
- 生产环境建议选 **RKE2** 而不是 k3s，k3s 只是这篇文章为了让步骤更轻量而选的示例。

## 导读

当 Kubernetes 集群越管越多，「怎么把控制面本身托管出去」就成了运维成本的拐点——OVHcloud 给出的答案是 Managed Rancher Service（MRS）：Rancher 实例预先建好，点几下就能拿到一个可用的 Rancher 控制面。这篇官方实操把它和另一个新产品 Local Zone 拼在一起，演示了最典型的落地路径：先在靠近用户的 Local Zone 里开 5 台空白 Compute 实例，再从 Rancher 生成注册命令把角色装进去。文章的价值不在「点哪里」，而在于它顺手写清了节点角色的高可用配比（3 个 etcd、2 个 controlplane、2 个 worker）以及为什么 worker 不该和 etcd 混部。照着做一遍，你能得到一套位于边缘位置、可用 `kubectl` 直连的 k3s 集群。

---

容器编排已经成了现代应用部署的基石，它带来可扩展性、灵活性和资源效率。同时管理多个 Kubernetes 集群早已是常态，但要把这件事做得高效，一套称手的工具必不可少。

这篇文章里，我们来看如何通过 Managed Rancher Service 在 OVHcloud 的 Local Zone 中创建一个 Kubernetes 集群。

## Managed Rancher Services（MRS）

Managed Rancher Services（MRS）目前处于 Beta 阶段，它基于 Rancher——一个开源的容器管理平台——构建，用来简化 Kubernetes 集群的部署与管理。OVHcloud 的 Managed Rancher Service 为顺畅地编排 Kubernetes 集群提供了一个强大的平台。

更多信息见专门的 [Managed Rancher Services 页面](https://www.ovhcloud.com/fr/public-cloud/managed-rancher-service/)。

**注：产品处于 Beta 阶段，因此你可以[免费试用 Managed Rancher Services](https://www.ovh.com/auth/?onsuccess=https%3A%2F%2Fwww.ovh.com%2Fmanager%2F%23%2Fpublic-cloud%3Fcontext%3Dwebsite&ovhSubsidiary=GB&_gl=1*rqcgpi*_gcl_au*ODk0Njk3ODc2LjE3MjA3NzExMTE.)！**

## Local Zones（LZ）

今年我们还发布了 Local Zones。Local Zone 是 [region](https://www.ovhcloud.com/en-gb/public-cloud/regions-availability/) 的延伸，把 OVHcloud 的服务搬到离特定地理位置更近的地方，从而为应用带来更低的时延和更好的性能。

Local Zone 被策略性地部署在靠近高用户需求的区域。它的主要目标是尽量缩短数据在用户与云之间传输的时间，让服务更快、响应更及时，同时满足数据驻留的要求。

更多信息见专门的 [Local Zone 页面](https://www.ovhcloud.com/en-gb/public-cloud/local-zone-compute/)。

***注：2024 年 8 月 31 日之前，你可以[免费试用 Local Zones](https://www.ovh.com/auth/?onsuccess=https%3A%2F%2Fwww.ovh.com%2Fmanager%2F%23%2Fpublic-cloud%3Fcontext%3Dwebsite&ovhSubsidiary=GB&_gl=1*rqcgpi*_gcl_au*ODk0Njk3ODc2LjE3MjA3NzExMTE.)！***

## Compute 实例上的 Kubernetes

OVHcloud 有托管 Kubernetes 服务（Managed Kubernetes Services），但如果你希望自己管理集群，也可以在 Compute 实例上部署 Kubernetes。

更多信息见专门的 [Compute instances 页面](https://www.ovhcloud.com/en-gb/public-cloud/compute/)。

## 演示

这个演示里我们会：

- 在某个 Local Zone 上创建 5 台 Compute 实例（3 台用于 Kubernetes 的 etcd + controlplane，2 台用于 worker）
- 创建一个托管的 Rancher
- 在 Rancher 里配置这些实例，把 Kubernetes 集群部署进去（按你的需求和场景选 k3s 或 RKE2）

下图是这套演示的最终形态：Rancher 并不托管业务流量，它只负责把注册命令发给每台机器，集群的角色分配由命令行参数决定。

{{< figure src="/images/posts/cncf/908-how-to-create-a-kubernetes-cluster-in-a-local-zone-through-managed-rancher-service/01-topology.svg"
    caption="MRS 为两类节点生成两条注册命令，带 --etcd --controlplane 的 3 台实例构成 quorum，带 --worker 的 2 台只承载业务 Pod。" >}}

## 创建 Compute 实例

首先，登录 [OVHcloud 控制台](https://help.ovhcloud.com/csm/en-gb-public-cloud-kubernetes-create-cluster?id=kb_article_view&sysparm_article=KB0049683)，打开 **Public Cloud** 区域，然后在 **Compute** 下进入 **Instances**。

点击 **Create an instance** 按钮。

选择一个型号（即实例类型 / flavor，例如 `B3-8`，你也可以按需选别的）。

选择一个 local zone（例如 `Marseille`）：

选择一个发行版（例如 `Ubuntu`）。

选择你的 SSH 密钥（稍后我们要登录这些实例）。

把要创建的实例数量设为 `5`，并修改实例名前缀（例如 `lz-kube`）。

勾选 `Public network`（这样才有公网 IP）。

实例需要几分钟才能创建完成。

## 部署 Managed Rancher

仍然在 OVHcloud 控制台里，点击 **Create a Managed Rancher Service** 按钮。

填入名称（例如 `my_lz_rancher`），选择 **Standard** 套餐和推荐版本，然后点击 **Create a Managed Rancher Service** 按钮。
Rancher 实例是预置好的，所以你的实例会立刻创建完成。

在已有的 Managed Rancher Service 列表中点击你的实例，然后点击 **Generate access code** 按钮，生成登录 Rancher 用的账号和密码。保存账号和密码，再点击 **Go to Rancher** 按钮。

把密码粘贴到 **password** 输入框，点击 **Log in with Local User** 按钮。

系统会生成一个新密码，务必保存！同时保存服务器 URL，勾选 **End User License Agreement** 复选框，然后点击 **Continue** 按钮。

## 配置 Rancher 以部署 Kubernetes 集群

### 创建集群

在 Rancher UI 中点击 **Create** 按钮，然后选择 **Custom** 驱动：

填入集群名称（例如 `lz-k3s`）。

在 Kubernetes 版本列表里，选择目标 OS 的最新版本。这篇文章里我们选 K3s 的最新版本；但如果是生产环境，我们推荐改用 RKE2。

然后点击 `Create` 按钮。

### 配置集群

**注意**：
在 Rancher 里配置节点时，可以为节点分配三种角色：`etcd`、`controlplane` 和 `worker`。

这里有几条好的实践：

- 至少需要 3 个带 `etcd` 角色的节点，才能在损失 1 个节点时仍然存活，并构成 `etcd` 的最低高可用配置。中小集群通常 3 个 `etcd` 节点就足够，大型集群则用 5 个。
- 至少需要 2 个带 `controlplane` 角色的节点，以实现 master 组件的高可用。
- 可以给同一台实例同时设置 `etcd` 和 `controlplane` 两个角色。
- `worker` 角色不应分配给、也不应叠加到带 `etcd` 或 `controlplane` 角色的节点上。
- 至少需要 2 个带 `worker` 角色的节点，以便在节点故障时重新调度工作负载。

配置我们的 `etcd + control plane` 节点时，只勾选 `etcd` 和 `control plane` 两个 Nodes Roles：

然后把注册命令复制粘贴到一个文件里。
配置我们的 `worker` 节点时，取消勾选，只勾选 `Worker` 复选框：

同样把注册命令复制粘贴到一个文件里。

在 OVHcloud 控制台中点击 **Instances** 按钮。

在搜索框里填入实例名的前缀：`lz-kube`。

对前三台实例，取出它们的公网 IP，在本地终端里通过 ssh 登录，然后粘贴第一条注册命令（用于 etcd 和 control plane 节点）：

```
$ ssh root@xxx.xxx.xxx.xxx
The authenticity of host 'xxx.xxx.xxx.xxx (xxx.xxx.xxx.xxx)' can't be established.
ED25519 key fingerprint is SHA256:dqsdqsdqsdqsd/dqsdqsdqsdqsdqsdqsdq.
This key is not known by any other names
Are you sure you want to continue connecting (yes/no/[fingerprint])? yes
...
root@lz-kube-1:~# curl -fL https://dsqdsqdqsd.p7mg.rancher.ovh.net/system-agent-install.sh | sudo  sh -s - --server https://dsqdsqdqsd.p7mg.rancher.ovh.net --label 'cattle.io/os=linux' --token kbv5k48vc8thhgqqhmtd8tn55qtlpgw7jp4llm4m4tvnp9sznscmpf --etcd --controlplane
  % Total    % Received % Xferd  Average Speed   Time    Time     Time  Current
                                 Dload  Upload   Total   Spent    Left  Speed
100 30794    0 30794    0     0   156k      0 --:--:-- --:--:-- --:--:--  157k
[INFO]  Label: cattle.io/os=linux
...
```

对最后两台实例，取出它们的公网 IP，在本地终端里通过 ssh 登录，然后粘贴第二条注册命令（用于 worker 节点）：

```
$ ssh root@xxx.xxx.xxx.xxx
The authenticity of host 'xxx.xxx.xxx.xxx (xxx.xxx.xxx.xxx)' can't be established.
ED25519 key fingerprint is SHA256:dqsdqsdqsdqsd/dqsdqsdqsdqsdqsdqsdq.
This key is not known by any other names
Are you sure you want to continue connecting (yes/no/[fingerprint])? yes
...

root@lz-kube-4:~# curl -fL https://dsqdsqdqsd.p7mg.rancher.ovh.net/system-agent-install.sh | sudo  sh -s - --server https://dsqdsqdqsd.p7mg.rancher.ovh.net --label 'cattle.io/os=linux' --token kbv5k48vc8thhgqqhmtd8tn55qtlpgw7jp4llm4m4tvnp9sznscmpf --worker

  % Total    % Received % Xferd  Average Speed   Time    Time     Time  Current
                                 Dload  Upload   Total   Spent    Left  Speed
100 30794    0 30794    0     0   156k      0 --:--:-- --:--:-- --:--:--  157k
[INFO]  Label: cattle.io/os=linux
...
```

等待集群进入 `Active` 状态。

## 用 kubectl CLI 连接集群

在 Rancher UI 中点击 `lz-k3s` 集群。

然后点击 **Download KubeConfig** 图标下载 kubeconfig 文件，并把 kubeconfig 的路径保存到环境变量里：

```
$ export KUBE_CLUSTER=$(pwd)/lz_k3s.yml
```

测试与 Kubernetes 的连接：

```
$ kubectl --kubeconfig=$KUBE_CLUSTER cluster-info
```

列出节点：

```
$ kubectl --kubeconfig=$KUBE_CLUSTER get no

NAME        STATUS   ROLES                       AGE     VERSION
lz-kube-1   Ready    control-plane,etcd,master   9m9s    v1.27.14+k3s1
lz-kube-2   Ready    control-plane,etcd,master   9m28s   v1.27.14+k3s1
lz-kube-3   Ready    control-plane,etcd,master   10m     v1.27.14+k3s1
lz-kube-4   Ready    worker                      8m59s   v1.27.14+k3s1
lz-kube-5   Ready    worker                      9m      v1.27.14+k3s1
```

> 💡 **译注**：这里之所以让 3 台机器同时扛 `etcd` 和 `controlplane` 两个角色、另外 2 台只当 `worker`，是因为这两类角色的资源与故障模型完全不同。`etcd` 是 Raft 集群，写操作需要多数派（quorum）确认，节点数与磁盘延迟直接决定 API server 的写延迟；而 `worker` 上跑的是业务 Pod，秒级抖动无所谓，怕的是和 `etcd` 抢 I/O。文章里「worker 不应与 etcd / controlplane 混部」这条实践，本质就是避免业务负载把写入延迟抖上去、连累整个集群的元数据操作。

## 结论

我们在 Local Zone 的 Compute 实例上部署并配置好了一个 Kubernetes 集群，用的是新的 Managed Rancher Services，并走通了连接它的流程。
在 Beta 阶段 MRS 是免费的，所以别犹豫，去试试。

**想更进一步？**

访问我们关于 OVHcloud Managed Rancher Service 的技术[指南与操作说明](https://help.ovhcloud.com/csm/en-gb-documentation-public-cloud-containers-orchestration-managed-rancher-service?id=kb_browse_cat&kb_id=574a8325551974502d4c6e78b7421938&kb_category=ba1cdc8ff1a082502d4cea09e7c8beb9&spa=1)。

---

## 总结

- **MRS 的定位是「托管控制面」**：Rancher 实例预置、按套餐开箱即用，它不接管你的业务流量，只负责把 system-agent 注册命令下发到目标节点。
- **Local Zone 换的是物理距离**：把集群放在离用户更近的机房，收益是时延和响应速度，代价是你得自己维护这套 Compute 实例上的集群，而不是用托管 Kubernetes 服务。
- **节点角色的配比是硬约束**：3 个 `etcd` 保证丢 1 台仍有 quorum，2 个 `controlplane` 保证 API server 高可用，2 个 `worker` 保证故障时 Pod 有地方重调度。规模再大就把 `etcd` 加到 5 台。
- **别把 `worker` 塞进控制面节点**：混部会让业务负载的 I/O 抖动直接体现在 `etcd` 写延迟上，这是自建集群最常见的一类「玄学慢」。
- **k3s 是演示用的轻量选择**：原文明确说生产环境应改用 RKE2，两者的自举流程一致（都是 system-agent 注册命令），换发行版不需要改架构。
- 一句话：这套方案适合「需要边缘低时延 + 想统一用一个 Rancher 管多集群」的场景，不适合想完全免运维的团队。
