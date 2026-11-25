# 用 Helm Chart 在 MicroK8s 上快速部署应用

> 原文标题：Quick application deployments on MicroK8s using Helm Charts
> 原文链接：https://www.cncf.io/blog/2021/03/23/quick-application-deployments-on-microk8s-using-helm-charts/
> 发布日期：2021-03-23
> 原文作者：Ranjan Parthasarathy

---

## 核心要点

- MicroK8s 是纯上游的精简 Kubernetes，单个 snap 包在 60 秒内装出一套单节点集群，DNS、Helm、registry、storage、ingress 都是 `microk8s enable` 一条命令的事。
- 完整流程只有五步：装 MicroK8s → 启用 add-on → 用 MetalLB 给 LoadBalancer 分 IP → `helm repo add` + `helm install` → 浏览器访问 `http://<IP>:80`。
- MetalLB 解决的是单节点环境里 `type: LoadBalancer` 永远 pending 的问题——它把这类型 Service 的 IP 从地址池里真的分配出来。
- 关键参数是 `--set global.persistence.storageClass=microk8s-hostpath`，因为 MicroK8s 默认存储类不叫 `standard`。
- 作者给出的耗时口径是"5 分钟内"，但前提是 add-on 与 IP 范围提前规划好；AWS EC2 上 MetalLB 因私网/公网 IP 配置问题可能不工作。

## 导读

这篇是一份可照着敲的操作记录：在一台 Linux 机器上用 snap 装 MicroK8s，把 Helm、DNS、ingress、registry、storage 这些 add-on 打开，再借 MetalLB 拿到一个能访问的 IP，最后用 `helm install` 部署 LOGIQ 的 Chart。它回答的是"我本地已经有一个单节点 K8s 了，怎么最快把一套完整应用跑起来并让浏览器能打开"。除了命令本身，文中还记录了两个真实的卡点：LoadBalancer 类型的 Service 没有外部 IP，以及存储类名字不是默认的 `standard`——这两点换任何 Chart 都会再遇到一次。

---

Helm 是一个 Kubernetes 包管理器，帮你发现、分享和使用为 Kubernetes 构建的软件。借助 Helm Chart，你可以把一组 Kubernetes 部署打包成单个包，一条命令就能安装。

本文会讲清楚如何在 5 分钟以内在 MicroK8s 上部署你喜欢的 Helm Chart。

{{< figure src="/images/posts/cncf/114-quick-application-deployments-on-microk8s-using-helm-charts/01-steps.svg"
    caption="整体链路：snap 装 MicroK8s，启用 add-on，由 MetalLB 分配 LoadBalancer IP，helm install 之后浏览器访问该 IP 的 80 端口。" >}}

## MicroK8s 是什么？

[MicroK8s](http://microk8s.io/) 是一个轻量、纯上游的 Kubernetes，目标是降低 K8s 与云原生应用开发的入门门槛。它以单个包的形式提供，能在 60 秒内装出一套单节点（standalone）K8s 集群。MicroK8s 包含 Kubernetes 的全部核心组件，同时它也是有主张的（opinionated）——意思是你在 Kubernetes 里通常会去找的许多 add-on，比如 DNS、Helm、registry、storage 等，都只差一条命令。

## 环境准备

在这个演示里，我们会用 **LOGIQ** 的 Helm Chart。你当然也可以用自己想试的任意 Helm Chart。这里再假设你可以使用 Linux 操作系统。

## 安装 MicroK8s

第一步，运行下面这些命令在你的机器上安装 MicroK8s：

```
sudo apt-get -y update
sudo snap install core
sudo snap install microk8s --classic
sudo usermod -a -G microk8s $USER
sudo chown -f -R $USER ~/.kube
sudo microk8s config > ~/.kube/config
```

现在，用下面的命令检查 MicroK8s 是否已经跑起来了：

```
sudo microk8s status
```

## 启用 add-on

MicroK8s 跑起来之后，我们来把集群配好，并启用 MicroK8s 现成提供的 add-on，比如 Helm、DNS、ingress、storage 和私有 registry。这些 add-on 随时可以启用或禁用，而且大多数已经预配置好，不需要额外设置就能工作。

运行下面这些命令来启用 add-on：

```
microk8s enable helm
microk8s enable storage
microk8s enable dns
microk8s enable ingress
microk8s enable registry
microk8s.kubectl config view > $HOME/.kube/config
```

## 分配一个 IP 地址

我们需要一个端点或 IP 地址来访问即将拉起的应用。这个端点可以在集群内，也可以在集群外。为此，我们借用 [MetalLB](https://ubuntu.com/kubernetes/docs/metallb)——一个能感知 Kubernetes 的解决方案，它会监视 `type` 为 **LoadBalancer** 的 Service 并给它们分配 IP 地址。另一种做法是，你在启用 add-on 时就把 IP 地址设好。

分配 IP 时，你可以用本机的 IP 地址，这样整个栈就能在 **IP-address:80** 上访问。如果你不知道本机的 IP，运行下面所示的 ifconfig 命令并使用它的输出：

```
ifconfig:
wlp60s0: flags=4163<UP,BROADCAST,RUNNING,MULTICAST> mtu 1500
inet 192.168.1.27 netmask 255.255.255.0 broadcast 192.168.1.255
```

接下来，运行下面的命令启用 MetalLB：

```
microk8s enable metallb
```

### 启用 MetalLB

输入以逗号分隔的每一段 IP 地址范围（例如 `10.64.140.43-10.64.140.49,192.168.0.105-192.168.0.111`）：**192.168.1.27-192.168.1.27**

> 💡 **译注**：为什么单节点集群一定要 MetalLB？在云厂商的托管 Kubernetes 里，`type: LoadBalancer` 由云控制器去创建真实的负载均衡器并回填 external IP；MicroK8s 跑在裸机或笔记本上，没有这层控制器，Service 的 `EXTERNAL-IP` 会一直是 `<pending>`，浏览器也就无从访问。MetalLB 补的正是这块：它从你给的地址池里挑一个地址，通过 ARP 宣告"这个 IP 在我这台机器上"，让局域网里的流量真的落到集群里。所以那段 IP 范围必须是你网段内**空闲未占用**的地址，写错就会和别的机器冲突。

**注意**：如果你是从 AWS 起的 EC2 实例，由于私网/公网 IP 的配置，MetalLB 可能不工作。我们会在另一篇文章里仔细看并解决这个问题。

## 引入 Helm Chart

配置部分就位了，现在该引入你的 Helm Chart 了。就像前面提到的，下面这些命令里我们用的是 **LOGIQ** 的 Helm Chart 和 Helm 3。如果你要试别的 chart，把下面命令里的 Helm Chart 仓库 URL 换成你自己 chart 的仓库 URL 即可。

运行：

```
helm repo add logiq-repo https://logiqai.github.io/helm-charts
```

```
helm repo update
```

## 把应用跑起来

接下来，创建一个名为 **logiq** 的 namespace，供 LOGIQ 栈从中拉起并开始运行：

```
microk8s kubectl create namespace logiq
```

然后运行 **helm install**，把 storage class 设为 **microk8s-hostpath**，如下所示：

```
helm install logiq -n logiq --set global.persistence.storageClass=microk8s-hostpath logiq-repo/logiq -f values.yaml  --debug --timeout 10m
```

**注意**：上面命令里用的 values.yml 文件是按我们集群的配置定制过的。

我们的应用现在准备好了。在启动它之前，先在我们创建的 **logiq** namespace 里查看 Pod：

```
microk8s kubectl get pod -n logiq
```

现在我们可以通过本文前面定义的 MetalLB 端点访问应用了。要找这个端点，先查一下那个知道 MicroK8s 暴露了哪个 IP 的 LoadBalancer Service。

运行命令：

```
microk8s kubectl get service -n logiq |grep -i loadbalancer
```

```
logiq-kubernetes-ingress LoadBalancer 10.152.183.45  192.168.1.2780:30537/TCP,20514:30222/TCP,24224:30909/TCP,24225:31991/TCP,2514:30800/TCP,3000:32680/TCP,514:32450/TCP,7514:30267/TCP,8081:30984/TCP,9998:31425/TCP 18m
```

现在，用你喜欢的浏览器打开上面 LoadBalancer Service 显示的那个 IP 地址：http://192.168.1.27:80

这就成了！我们用 Helm Chart 在 MicroK8s 上的 LOGIQ 部署已经跑起来了。可以看到，Helm Chart 让在 Kubernetes 集群上部署复杂应用容易得多。除了极快的部署速度，Helm Chart 还能通过自动化那些默认就需要完成的任务来帮你理顺 CI/CD 流水线，这也是我们如此喜欢它的原因。

在 [LOGIQ](https://logiq.ai/)，我们日常就在用 Helm Chart。我们最喜欢的其中一个 Helm Chart 就是 **LOGIQ**——也正是我们用来为客户、潜在客户以及想多了解我们在构建什么的人快速部署 [LOGIQ 可观测性平台](https://logiq.ai/monitoring/)的那一个。

---

## 总结

- **五步链路是一个整体**：装包 → add-on → 分 IP → 装 Chart → 访问。跳掉 add-on，`helm install` 会因为缺 CRD 或 storage class 失败；跳掉 MetalLB，Service 会一直停在 `<pending>`。
- **两个最容易踩的坑都出在"名字对不上"**：MicroK8s 的默认存储类叫 `microk8s-hostpath` 而不是 `standard`，所以 Chart 若把 storage class 写死或依赖默认值，就需要 `--set global.persistence.storageClass=...` 覆盖；同理 `kubectl` 要用 `microk8s kubectl`，本机若另装了一份 kubectl，两者指向的 Kubeconfig 可能不一致。
- **MetalLB 的地址池必须是真正空闲的网段地址**，并且对局域网可达；这是单机"假装云环境"的必要一步，也是换到 EC2 就失效的原因——EC2 的网卡与弹性 IP 不按 ARP 那套规则工作。
- **这份流程适合本地验证，不适合生产**：单节点、`hostpath` 存储、地址池写死一个 IP，本质是开发机上的一次性演示。
- **Helm 本身没有变**：文中所有价值来自 Chart 把几十个 YAML 打包成一次安装；换 Chart 时真正要改的只有仓库 URL、storage class 和 values 文件三项。
