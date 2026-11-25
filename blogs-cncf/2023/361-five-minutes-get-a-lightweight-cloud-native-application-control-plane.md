# 五分钟！拿到一个轻量级云原生应用控制平面

> 原文标题：Five minutes! Get a lightweight cloud native application control plane
> 原文链接：https://www.cncf.io/blog/2023/04/05/five-minutes-get-a-lightweight-cloud-native-application-control-plane/
> 发布日期：2023-04-05
> 原文作者：Zhongpei Qiao（阿里云，KubeVela 项目）

---

## 核心要点

- VelaD 把「装 Kubernetes + 装应用交付平台」压缩成一条 `velad install`：离线执行约 1 分钟，底层是 K3s/K3d，装完之后 KubeVela 与 `vela` CLI 都在里面。
- 唯一前置依赖是能跑 Docker 的环境——Mac/Windows 需要 Docker Desktop，Linux 无需任何准备。
- 控制平面的能力靠插件叠加而非重装：VelaUX 控制台、FluxCD（交付 Helm Chart）、kruise-rollout、terraform、可观测性插件都是可插拔的 addon，当前官方仓库有 70+ 个。
- 单机控制面可以通过 `velad token` + `velad join` 加 worker 节点扩容；多集群则用 `velad install --cluster-only` 再建一个集群，`vela cluster join` 纳管。
- 高可用控制平面由三部分组成：2 个以上 server 节点、一个外部数据库、一个负载均衡器，全部靠 `velad` 的几条命令装完。

## 导读

云原生的能力越来越强，入门门槛却一直很高：想试一试应用交付，先得有个 Kubernetes；想有个 Kubernetes，先得准备机器和网络。这篇文章介绍 VelaD 这个小工具，它能在你的笔记本上用一条命令、离线、一分钟内拉起一套 K3s + KubeVela 的控制平面，然后从部署一个 WordPress 开始，逐步演示加节点、加集群、做多环境灰度、最后搭出高可用控制平面的全过程。如果你一直想动手试试 KubeVela 但被环境挡在门外，这篇是完整的操作路径。

---

云原生技术的持续成熟，让大量基础设施能力可以直接被业务应用使用。但许多开发者在入门时被陡峭的学习曲线和高昂的启动成本劝退，没能深入了解云原生生态的工具集。今天我们来介绍一个实用工具：它可以帮助你在离线环境中快速安装 Kubernetes 集群，以较低的学习门槛轻松部署业务应用，还能提供多集群、云资源等高级能力——而这一切只要求你有一个能跑 Docker 的系统环境。

这个工具就是 [VelaD](https://github.com/kubevela/velad)。它能帮助开发者在短短三分钟内，从零开始构建一个基于 K3s 和 KubeVela 的云原生应用控制平面。

{{< figure src="/images/posts/cncf/361-five-minutes-get-a-lightweight-cloud-native-application-control-plane/01-velad-stack.svg"
    caption="VelaD 拉起的分层结构：一条 velad install 自下而上装完 K3s 与 KubeVela，上层能力再通过 addon 逐个开启。" >}}

## **前置条件**

1. 如果你使用 Mac 或 Windows，需要准备好 Docker 环境，推荐使用 [Docker Desktop](https://www.docker.com/products/docker-desktop/)。
2. 如果你使用 Linux，则不需要任何准备。

### **安装 VelaD**

**Mac/Linux**

```
curl -fsSl https://static.kubevela.net/script/install-velad.sh | bash
```

**Windows**

使用 Powershell 运行

```
powershell -Command "iwr -useb https://static.kubevela.net/script/install-velad.ps1 | iex"
```

安装过程中需要输入当前用户的密码，以便把它安装到 PATH 中。用下面的命令确认安装成功：

```
velad version

Core Version: v1.7.5
VelaD Version: v1.7.5
```

### **一键安装 Kubernetes 与 KubeVela 控制平面**

最简单的场景下，用 VelaD 创建一个多集群控制平面，只需要一条命令：

```
velad install
```

整个安装过程离线完成，耗时约 1 分钟。除了 Kubernetes，它还会安装 KubeVela——一个现代化的云原生应用交付与管理平台，帮你轻松上手云原生应用的部署。除此之外，你还可以继续添加更多节点和数据库，以保证集群数据的更高可用性。另外，上面这条命令创建的控制平面不会自动把集群暴露到公网。如果你需要从公网访问自己在远程服务器上创建的控制平面，请参阅[远程访问文档](https://github.com/kubevela/velad/blob/main/docs/05.expose-cluster.md)。

这条命令基于 K3s/K3d 技术，会在你的机器上创建一个单节点 Kubernetes 集群，并在其中安装 KubeVela 及其命令行工具 `vela`。有了这个环境，你就可以立刻开始交付业务应用了。

## **开箱即用的应用交付能力**

### **启用 VelaUX**

执行 `velad install` 的同时，流行的控制台插件 VelaUX 也已经在你机器上准备好了。注意 `velad install` 完成后的提示：

💡 To enable dashboard, run `vela addon enable /Users/qiaozp/.vela/addons/velaux`
🔑 To access the cluster, set KUBECONFIG:
    export KUBECONFIG=$(velad kubeconfig –name default –host)

复制安装成功后的提示，执行命令以启用 VelaUX 插件。命令中的路径在你的环境中可能不同。

**Linux/Mac**

```
export KUBECONFIG=$(velad kubeconfig --name default --host)
vela addon enable $HOME/.vela/addons/velaux
```

**Windows**

```
$env:PATH += ";$HOME\.vela\bin;"
$env:KUBECONFIG = $(velad kubeconfig --host)
vela addon enable $HOME\.vela\addons\velaux
```

VelaUX 是运行在控制平面上的一个应用，你可以通过浏览器访问它。先把 VelaUX 的端口转发到本机：

```
vela port-forward addon-velaux -n vela-system 8080:80
```

用上下方向键选择 > local | velaux | velaux。接下来就可以在浏览器中访问：<http://127.0.0.1:8080/>。初始管理员用户名和密码分别是 `admin` 和 `VelaUX12345`，登录后需要设置邮箱和密码。

### **部署一个应用**

下面我们用 VelaUX 分三步部署一个 WordPress 应用。WordPress 是知名的博客软件，可以通过 Helm Chart 部署。

第 1 步：在插件列表中启用 FluxCD 插件。FluxCD 插件为 KubeVela 提供交付 Helm Chart 的能力。等待 FluxCD 插件就绪，状态变为 running。

> 小贴士：KubeVela 的微内核设计让系统能力可以通过插件体系持续扩展，使你能够不断采纳云原生领域的最新实践。目前 KubeVela 官方插件目录已有 40+ 个官方插件、30+ 个实验性插件，覆盖工作负载、云资源、可观测性、灰度发布等多个领域，并且还在不断扩展。

第 2 步：创建应用，输入名称 `wordpress`，主组件类型选择 `helm`，并绑定到 default 环境。

> 小贴士：环境（Environment）是 VelaUX 中的重要概念，可以帮助用户区分开发、测试、生产等不同环境。

点击「下一步」，填写以下参数：

仓库地址：https://charts.bitnami.com/bitnami

Chart：wordpress

启用高级参数，在 Values 中添加四项：

service.type: ClusterIP

wordpressUsername: admin

wordpressPassword: wordpress\_password

mariadb.db.password: mariadb\_password

小贴士：这些参数来源见 [wordpress/README.md](https://github.com/helm/charts/blob/master/stable/wordpress/README.md)。你也可以选择其他你需要的参数。上面的参数可以保证我们完成这次交付。

第 3 步：点击「Deploy」，你就能看到运行中的工作流。我们的应用没有额外的 workflow 配置，因此 VelaUX 会生成一个默认工作流。点击左侧的状态栏，可以追踪整个应用拓扑。等待工作流完成，且资源拓扑图中的所有资源都达到健康状态。

> 小贴士：除了通过应用拓扑观察所有底层资源的状态，你还可以在其他的 Tab 中查看容器状态、事件、日志、资源指标等信息。如果启用了 cloudshell 插件，用户还可以进入 pod 的 shell 执行命令。整个过程都受 VelaUX 多租户权限体系的严格控制。关于权限管理与 SSO 问题，可以通过 [KubeVela 文档](https://kubevela.io/docs/how-to/dashboard/user/)进一步了解。

> 小贴士：应用工作流是 KubeVela 中应用发布过程的一部分。它提供了面向流程的灵活性，可以支持条件判断、暂停、状态等待、数据流转、多环境灰度等复杂操作。

### **访问应用**

接下来就可以访问新部署的应用了！运行下面的命令，把 WordPress 的端口转发到本机。用上下方向键和回车键选择 local | wordpress | wordpress:80

```
vela port-forward wordpress 8081:80
```

用浏览器访问 <http://127.0.0.1:8081/login>，用刚才填写的用户名和密码以管理员身份登录：admin/wordpress\_password。

我们一直用端口转发访问应用，但实际场景中，你可能会用其他更高效、更安全的方式来暴露服务。不过在测试环境中，端口转发已经足够好了。在高级特性部分，我们将演示如何跨不同的环境部署，而且不同环境甚至可以位于不同的集群——这是因为 KubeVela 中的多集群应用部署是一等公民。

### **回收应用**

在 WordPress 应用的 Default 环境中，通过选择左侧边栏即可回收该应用。这个操作会回收已下发的应用及其工作负载。

### **添加插件来扩展你的应用控制平面**

从上面的过程可以知道，KubeVela 通过插件提供了许多功能。VelaUX、FluxCD 和 dex 都是优秀的 KubeVela 插件体系的一部分。插件帮助我们推广「以应用为中心」的理念。要增强控制平面的应用交付与管理能力，你只需要启用不同的插件。

- 需要快速迭代并控制发布风险？`kruise-rollout` 插件提供应用灰度发布能力，支持原生 Deployment/Helm Chart，见[文档](https://kubevela.io/docs/end-user/traits/rollout)。
- 需要提升团队生产力与协作效率？`backstage` 插件帮助把应用信息与开发者门户关联起来，见 [demo](https://www.youtube.com/watch?v=yM4x5Hjp0Ig&t=160s&ab_channel=OAMDeveloper)。
- 需要更高的资源弹性与可用性？`terraform` 插件为平台赋予交付云资源的能力，帮你用所需的云资源完成应用构建，见[文档](https://kubevela.io/docs/tutorials/consume-cloud-services)。
- 需要掌握应用运行状态？一组可观测性插件集成了 Prometheus、Loki、Grafana 等可观测性项目，提供全栈[声明式可观测能力](https://kubevela.io/docs/platform-engineers/operations/observability)，帮业务开发者灵活定制，轻松洞察各类复杂的云原生工作负载。

KubeVela 插件仓库中还包含工作流、网关、大数据、安全、混合部署等领域的插件。更多来自社区的最佳实践正在以插件的形式沉淀下来。

## **高级特性**

### **添加节点——扩容集群**

此特性要求在 Linux 上安装 VelaD 控制平面。

如果你想把 VelaD 当作轻量级控制平面使用，当你在控制平面上添加更多 addon 或部署太多应用时，单节点可能会触及计算资源上限。这种情况下，你可以为原控制平面添加 worker 节点来扩容集群。

1. 在已经执行过 `velad install` 的第一个节点上，运行 `velad token` 获取集群的注册 Token。

```
velad token
```

2. 在第二个节点上，运行下面的命令把新的 worker 节点加入控制平面，形成一个多节点控制平面。

```
velad join --master-ip <master-ip> --token <token> --worker-name <worker-name>
```

其中：

`<master-ip>`：VelaD 控制平面第一个节点的 IP 地址。只要 worker 节点能访问这个 IP 即可，比如两者位于同一内网环境。当 worker 需要通过公网访问第一个节点时，请参考远程访问文档来创建第一个节点。（必填参数）

`<token>`：第一步命令的执行结果，即 VelaD 控制平面的 Token。（必填参数）

`<worker-name>`：新 worker 节点的名称。（可选参数）

3. 在任意节点上运行下面的命令确认节点已加入，出现两条记录表示加入成功。

```
kubectl get node
```

4. 需要卸载某个节点时，只要在待卸载的节点上运行 `velad uninstall` 即可。

### **添加集群——跨多集群环境部署应用**

前面提到 VelaD 可以作为多集群控制平面使用，但到目前为止，你可能会问：多个集群在哪儿？下面介绍如何用 KubeVela 跨集群环境部署应用。我们继续以 VelaUX 作为演示平台。这一次的目标是把 WordPress 部署到**跨集群、跨环境**的场景中，并在生产环境做一些定制，具体是：

1. 在本地集群发布一个测试版本，人工确认无误后，再把应用发布到生产集群。
2. 在生产集群中，把 WordPress 容器的副本数提高到 2，以提升可用性。

#### **准备集群**

我们需要一个（相对于 KubeVela 控制集群的）子集群作为生产集群。如果你没有另一个可用集群，可以在单台 MacOS 或 Windows 机器上用 VelaD 轻松再建一个：

*Linux 平台怎么办？VelaD 不支持在单台 Linux 机器上创建多个集群。如果你使用 Linux 并想用 VelaD 作为多集群控制平面，可以在其他 Linux 机器上创建集群后继续。如何把子集群暴露给其他机器，参见[远程访问文档](https://github.com/kubevela/velad/blob/main/docs/05.expose-cluster.md)。*

```
velad install --name cluster-worker --cluster-only
```

与之前的安装命令相比，这条命令多了一个 name 参数（默认是 `default`）。由于这个集群将作为子集群，我们用 `--cluster-only` 标志跳过 KubeVela 的安装。用下面的命令检查两个集群的状态：

```
velad status
```

预期输出：

Checking cluster status…
K3d images status:
✔ image rancher/k3s:v1.24.8-k3s1 ready
✔ image ghcr.io/k3d-io/k3d-tools:latest ready
✔ image ghcr.io/k3d-io/k3d-proxy:5.4.6 ready
Cluster(K3d) status:
✔ cluster [cluster-worker] ready
  ➤ kubevela status: not installed
✔ cluster [default] ready
  ✔ kubevela status: deployed
Checking KubeVela status…
Vela status:
✔ Vela CLI installed
✔ Vela CLI path: /usr/local/bin/vela
✔ VelaUX addon dir ready
✔ VelaUX addon dir path: /Users/qiaozp/.vela/addons/velaux

> 小贴士：VelaD 创建的第二个集群用来模拟实际的生产集群，它仍然运行在本地 Docker 环境的容器中。

#### **把子集群加入控制平面管理**

用安装时自带的 `vela` 命令行工具把子集群加入控制平面管理。**Linux/Mac**

```
WORKER_KUBECONFIG=$(velad kubeconfig --name cluster-worker --internal)
vela cluster join $WORKER_KUBECONFIG --name=cluster-worker
```

**Windows**

```
$WORKER_KUBECONFIG = $(velad kubeconfig --name cluster-worker --internal)
vela cluster join $WORKER_KUBECONFIG --name=cluster-worker
```

预期输出

```
I0316 15:37:50.867738 92684 virtual_cluster.go:337] joining cluster cluster-worker with version: v1.24.8+k3s1

Successfully add cluster cluster-worker, endpoint: https://172.19.0.5:644
```

子集群加入后，你可以用 `vela cluster list` 查看所有被管理的集群，也可以在 VelaUX 中看到新加入的集群。本地集群的名字是 `default`，即 KubeVela 所在的控制平面集群，也就是你创建的第一个集群。

```
vela cluster list
```

预期输出

```
CLUSTER ALIAS TYPE ENDPOINT     ACCEPTED LABELS

local Internal -     true

cluster-worker X509Certificate https://172.19.0.5:6443    true
```

#### **升级插件**

新集群加入后，我们需要回到插件页面升级 FluxCD 插件，让它在新的集群中生效。

#### **添加新环境与交付目标**

在左侧的环境列表中添加一个 `prod` 环境，然后依次创建并添加两个交付目标：

- local 集群，wordpress-test 命名空间
- cluster-worker 集群，wordpress-prod 命名空间

#### **部署应用**

在 WordPress 应用的配置中：

1. 绑定 `prod` 环境

2. 添加一条新策略，把生产环境的副本数设为 2。这里要添加的策略是配置覆盖（configuration override）。先选择要应用的工作流与步骤，再选择组件。

选择「Add a component patch」添加一个 Patch，并选择 WordPress 组件。由于 Properties patch 非常灵活，VelaUX 提供了一个编写 YAML 的黑屏界面来打开它。选择「Assign the default properties」，点击右上角绿色方框里的「switch to dark screen」图标。在如图所示的 value 字段中添加一行 `replicaCount: 2`，最后创建策略。

点击上方的 `prod` 环境，VelaUX 会可视化地编辑应用工作流。选择 Workflow Canvas，在两个步骤之间添加一个 suspend 步骤并保存。这样我们就可以在工作流运行过程中暂停、检查测试环境中的应用状态，并人工确认后继续工作流，完成到生产环境的部署。点击 Deploy，选择 `prod` 环境的工作流与部署。

由于我们添加了 suspend 步骤，在 local/wordpress-test 部署成功后，我们会在旁边看到 SUSPENDING 状态，提示我们是否继续工作流。假设此时我们访问测试环境：

- 确认应用工作正常，批准继续执行。
- 或者发现测试环境中的应用不正常，选择停止部署工作流以排查问题。

这里我们继续工作流。工作流成功执行后，通过 Status 栏可以看到，我们的生产环境——即在 `cluster-worker` 子集群中——有两个正在运行的 wordpress-prod Pod 副本。这就验证了我们的应用策略设置。当然，KubeVela 在多集群管理上还有更多能力，你可以在 [KubeVela 文档](https://kubevela.io/docs/case-studies/multi-cluster)中找到更多用法。

### **高可用控制平面**

单 master 节点的控制平面可以满足部分使用需求，但对控制平面稳定性要求更高的用户，VelaD 也能帮助构建可用性更高的多集群控制平面。它由以下几部分组成：

- 两个或更多 server 节点
- 一个外部数据库
- 一个负载均衡器

*注意：这些组件的要求是：server 与负载均衡节点需要 Linux 系统，外部数据库可以使用云服务或自建数据库。*

VelaD 尽量让整个搭建过程简单顺手。要搭建一个高可用控制平面，你只需要运行几条命令：

1. 在第一个 server 节点上运行：

```
velad install --bind-ip=<LB_IP> --database-endpoint=<DB_ENNDPOINT> --token=<TOKEN> --node-ip=<IP>
```

`<LB_IP>` 是负载均衡节点的 IP 地址。`<DB_ENNDPOINT>` 是外部数据库的连接串，格式见[数据库格式文档](https://github.com/kubevela/velad/blob/main/docs/db-connect-format.md)。

2. 在其他 server 节点上运行几乎相同的命令，只是额外加上 `--cluster-only` 参数，表示只把该节点作为集群中的 master 加入、跳过 KubeVela 的安装——因为 KubeVela 已在第一个 server 节点上执行命令时装好了。

```
velad install --bind-ip=<LB_IP> --database-endpoint=<DB_ENNDPOINT>\
              --token=<TOKEN> \
              --cluster-only
              --node-ip=<IP>
```

3. 在任意节点上运行负载均衡配置向导，得到负载均衡器的配置命令。

```
velad load-balancer wizard
```

要在充当负载均衡器的节点上完成设置，运行下面的命令：

```
  velad load-balancer install --http-port 32196 --https-port 30297 --host=<IP1>,<IP2>
```

4. 在负载均衡节点上，复制并运行向导输出的第二行。

```
velad load-balancer install --http-port 32355 --https-port 30421 --host=172.19.0.5
```

小贴士：其中 IP1 等是 server 节点的 IP 地址。`load-balancer install` 命令会帮用户建立一个转发到 Server 的 Nginx 服务。

{{< figure src="/images/posts/cncf/361-five-minutes-get-a-lightweight-cloud-native-application-control-plane/02-ha-topology.svg"
    caption="高可用控制平面拓扑：负载均衡器把流量分发到多个 server 节点，节点之间共享同一个外部数据库，任一节点故障不影响控制平面可用性。" >}}

5. 在任意 server 节点上打印 kubeconfig 位置，并把文件复制到任何能访问负载均衡节点的位置（例如你的笔记本）。`--external` 标志表示这个 kubeconfig 用于从外部访问集群。

```
velad kubeconfig --external
```

Boom！现在你可以用这个 kubeconfig 访问并管理这个控制平面了！任何一个 server 节点故障都不会影响控制平面的可用性。

## **总结**

这次的内容就到这里，感谢阅读与尝试。云原生的逐步成熟带来了大量开箱即用的生态能力，但云原生复杂的生态图景往往让大多数开发者望而却步。今天我们介绍了 VelaD 项目，目标是帮助你尽可能快速、简单地入门云原生并开始交付应用。随着你的需求增长，VelaD 可以持续提升控制平面的容量与可用性。你也可以通过向控制平面注册子集群，把应用部署到你需要的更多地方。

底层的 KubeVela 项目基于开箱即用的应用交付能力，持续以插件的形式为你带来云原生领域的最佳实践，让你更快速、更轻松地增强应用交付流程。官方插件仓库已有 70+ 个插件，覆盖变体工作负载、云资源、可观测性、灰度发布等多个领域。KubeVela 的插件生态仍在快速成长，欢迎在社区中提出需求或做出贡献。
KubeVela 即将发布 v1.8 版本，将引入一键式集群资源管理特性，帮助用户无缝迁移遗留系统；同时提供大规模应用场景的压力测试报告、性能优化与控制器分片方案，帮助你从容应对业务规模增长带来的挑战。

## 结语

你对 VelaD 或 KubeVela 有任何需求或疑问？欢迎通过以下材料进一步了解 VelaD 与 KubeVela 的项目细节：

- VelaD 代码仓库 <https://github.com/kubevela/velad> 欢迎 Star/Watch/Fork！
- KubeVela 代码仓库 <https://github.com/kubevela/kubevela> 欢迎 Star/Watch/Fork！
- 项目官方主页与文档 kubevela.io
- 项目钉钉群：23310022；Slack：CNCF #kubevela Channel
- 要加入微信群：请添加以下维护者的微信号，并说明你想加入 KubeVela 用户群：

> 💡 **译注**：这类「一条命令装完控制平面」的工具，本质是把 K3s 与 KubeVela 的安装顺序、CRD 依赖、证书与 addon 初始化这些隐性知识固化进了 CLI。它的价值不在于省下多少敲命令的时间，而在于让「本机就能跑通完整交付链路」成为默认体验——你在笔记本上验证过的 Application 与 workflow 定义，可以原样搬到真实集群，不需要重写。代价是它依赖 Docker 的网络与端口转发，所以文中所有访问都要走 `vela port-forward`。

---

## 总结

- **门槛被压在 Docker 上**：Mac/Windows 装好 Docker Desktop、Linux 什么都不用准备，`velad install` 离线一分钟就能拿到 K3s + KubeVela 的控制平面，这是它最核心的卖点。
- **能力靠 addon 叠加，不靠重装**：VelaUX、FluxCD、kruise-rollout、terraform 都是插件，启用即生效；这也意味着你随时可以用 `vela addon` 试一个新能力，而不必担心污染控制平面。
- **扩容有两条路径**：单机资源不够时用 `velad token` + `velad join` 加 worker 节点；需要多集群时用 `--cluster-only` 再建集群，再用 `vela cluster join` 纳管。
- **多环境交付的关键是 Environment + 交付目标 + workflow**：env 划分环境，交付目标把环境映射到「集群 + 命名空间」，workflow 里的 suspend 步骤给了人工卡点。
- **生产化之前先想清楚可用性**：单 master 只适合验证，真正在意的场景要按「多 server 节点 + 外部数据库 + 负载均衡」三件套搭建，且 server 与 LB 必须是 Linux。
