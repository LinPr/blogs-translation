# 用 Kamaji 和 HAMi 在模拟硬件上搭建多租户 GPU Kubernetes

> 原文标题：Multi-tenant GPU Kubernetes on simulated hardware with Kamaji and HAMi
> 原文链接：https://www.cncf.io/blog/2026/10/23/multi-tenant-gpu-kubernetes-on-simulated-hardware-with-kamaji-and-hami/
> 发布日期：2026-10-23
> 原文作者：Anish Bista，CNCF Golden Kubestronaut

---

## 核心要点

- GPU 团队长期在两种坏选择之间摇摆：每个团队一套集群（每套都要付一个控制面），或共用一套集群（隔离很弱）；而且 Kubernetes 只能整卡分配，需要 80 GB 卡上 4 GB 的 Pod 也会占住整张卡。
- 解法是把两层问题拆给两个项目：**Kamaji** 把每个租户的 Kubernetes 控制面以 Pod 形式跑在同一个管理集群里，**HAMi** 让 Pod 按 `nvidia.com/gpumem`（MB）和 `nvidia.com/gpucores`（%）申请一张卡的切片。
- 整套实验在一台 4 核 / 8 GB 内存 / 20 GB 磁盘的 Linux 主机上完成，**无需物理 GPU**——用 HAMi 的 mock device plugin 在节点注解里声明假卡，webhook、调度器与配额逻辑照常运行。
- 关键集成点是**准入回调的回程**：租户 API server 在管理集群内，HAMi 的 webhook 在租户 worker 上，因此每次创建 GPU Pod 都依赖 Kamaji 的 Konnectivity 隧道，这条路径首次即通。
- 8 个测试全部通过：3 个各要 20 GB / 30% 的 Pod 共卡运行（60,000 MB、90% 算力）；第 4 个因 `CardInsufficientCore` 保持 Pending；申请 90,000 MB 的 Pod 报 `CardInsufficientMemory`；两个租户互相看不到对方的节点、Pod 与 GPU 容量。
- 实验证明了接线与调度决策，**不证明运行时隔离**：没有真实显存/算力限制、没有 CUDA 性能数据，节点设备信息与 allocation 收尾都是手工模拟的。

## 导读

这是一篇带完整复现步骤的实验报告，解决的问题很具体：手里没有 GPU，怎么把「多租户 + GPU 切片」这套平台先搭起来验证。作者的答案是 Kamaji 负责集群层、HAMi 负责 GPU 层，两者不重叠，唯一需要证明的接缝是「托管在管理集群里的租户 API server，如何回调运行在租户节点上的 HAMi webhook」。文中给出了五个步骤的完整命令、8 个测试的实测输出，以及 3 个踩坑记录（IPv6 网关、HAMi 节点锁、手工补设备插件的工作）。最后还老实列了四条这套 lab 证明不了的事，这部分比结论更有价值。

---

GPU 团队通常面对一个糟糕的取舍。给每个团队一套自己的 Kubernetes 集群，就要为每个团队付一个控制面的钱；把所有人塞进一套共享集群，隔离又很弱。而且不管选哪条路，Kubernetes 都按整张卡来分配 GPU，所以一个只需要 80 GB 卡上 4 GB 的 Pod，照样会占住整张卡。

本文把两个开源项目组合起来，给出另一条路：

- [Kamaji](https://kamaji.clastix.io/) 把每个租户的 Kubernetes 控制面当作 Pod，跑在同一个管理集群内部。
- [HAMi](https://project-hami.io/) 让 Pod 申请一张 GPU 的切片（按 MB 申请显存、按 % 申请算力），并把多个 Pod 打包到同一张卡上。

我在一台没有物理 GPU 的机器上把整套东西搭了出来，用 HAMi 的 [mock device plugin](https://github.com/Project-HAMi/mock-device-plugin) 模拟显卡。结果是：两个完全隔离的租户集群，各自通过 HAMi 调度分片 GPU 的工作负载，8 个测试全部通过。

下面所有内容都可复现：确切的版本、真正跑通的命令、我撞上的错误以及怎么修的。

## 架构

一个 kind 集群承载 Kamaji 和两个租户的控制面；每个租户的 worker 是一个独立容器，接入 kind 网络并运行 HAMi。

租户之间从不共享节点，也不共享 API server。唯一被共享的是管理集群和 `kamaji-etcd` 这份数据存储，而每个租户的数据在其中是分开存放的。

下图是这套 lab 的实际布局：管理集群里是 Kamaji 与两个托管的控制面，集群之外是两个各自独立的 worker 容器。

{{< figure src="/images/posts/cncf/1641-multi-tenant-gpu-kubernetes-on-simulated-hardware-with-kamaji-and-hami/01-topology.svg"
    caption="实验拓扑：kind 管理集群内跑 Kamaji 与两个租户的控制面 Pod，租户 worker 是接入 kind 网络的独立容器并各自运行 HAMi；租户之间只共享管理集群与 kamaji-etcd（数据分租户存放）。" >}}

## 为什么是 Kamaji + HAMi

Kamaji 解决集群问题，HAMi 解决 GPU 问题；它们工作在不同的层次上，所以不会重叠。

有意思的地方在于它们相接的位置。租户的 API server 活在管理集群里，但 HAMi 的 webhook 活在租户的 worker 节点上。因此每一次 GPU Pod 的创建，都依赖 API server 通过 Kamaji 的 [Konnectivity](https://kamaji.clastix.io/concepts/konnectivity/) 隧道反向进入租户。证明这条路径能通，就是这个 lab 的主要目标。

> 💡 **译注**：为什么这条「回程」特别值得单独验证？因为托管控制面把「API server 与 kubelet 同机」这个隐含假设打破了。普通的准入 webhook 调用是 API server 主动连出去（`service` 指向集群内 endpoint），但在 Kamaji 里租户的 Pod 网络完全在另一套集群里，API server 无法用普通 Service 路由到达 HAMi 的 webhook，只能走 Konnectivity 的隧道。这条链路一旦断开，症状不是报错，而是 GPU Pod 被默认调度器接走、HAMi 悄悄不生效——所以必须显式验证。

## Lab 环境

所有东西都以 Docker 容器形式跑在一台 Linux 主机上；4 个 CPU 核、8 GB 空闲内存和 20 GB 磁盘就够。

**没有 GPU 怎么测 GPU 共享？**

HAMi 真正的 device plugin 要和 NVIDIA 驱动对话，所以没有硬件就起不来。mock device plugin 跳过硬件发现：你在节点注解里描述假卡，它据此注册 `gpumem` 和 `gpucores` 容量。之后 HAMi 的 webhook、调度器和配额逻辑就完全按真实节点的方式运行。

两个模拟配置让租户容易区分：

- **tenant-a：** 1 × NVIDIA A100 80 GB（81,920 MB，100 核）
- **tenant-b：** 2 × NVIDIA L4 24 GB（49,152 MB，200 核）

## 逐步搭建

搭建分五步；第 3 步一次创建两个租户，第 4、5 步按租户重复。裸 `kubectl` 和管理集群对话；`--kubeconfig tenant-a.kubeconfig` 和某个租户对话。

**第 1 步：管理集群、cert-manager 和 MetalLB**

```
kind create cluster --name kamaji

kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.21.2/cert-manager.yaml

kubectl -n cert-manager wait pod --all --for=condition=Ready --timeout=180s

kubectl apply -f https://raw.githubusercontent.com/metallb/metallb/v0.16.1/config/manifests/metallb-frr-k8s.yaml

kubectl -n metallb-system wait pod --all --for=condition=Ready --timeout=180s
```

找到 kind 网络的 IPv4 子网，然后在它的高位段给 MetalLB 划一个范围：

```
docker network inspect kind | grep Subnet
cat <<EOF | kubectl apply -f -

apiVersion: metallb.io/v1beta1
kind: IPAddressPool
metadata:
 name: kind-ip-pool
 namespace: metallb-system
spec:
 addresses:
 - 172.18.255.200-172.18.255.250
---
apiVersion: metallb.io/v1beta1
kind: L2Advertisement
metadata:
 name: empty
 namespace: metallb-system
EOF
```

**第 2 步：安装 Kamaji**

```
helm repo add clastix https://clastix.github.io/charts
helm upgrade --install kamaji clastix/kamaji \
 --namespace kamaji-system --create-namespace \
 --set 'resources=null' --version 0.0.0+latest

kubectl -n kamaji-system get pods
```

**第 3 步：创建租户控制面**

这会同时创建 `tenant-a` 和 `tenant-b` 两个租户：

```
export TENANT_VERSION=v1.36.4
kubectl create namespace tenants
for t in tenant-a tenant-b; do
cat <<EOF | kubectl apply -f -
apiVersion: kamaji.clastix.io/v1alpha1
kind: TenantControlPlane
metadata:
 name: ${t}
 namespace: tenants
 labels:
   tenant.clastix.io: ${t}
spec:
 controlPlane:
   deployment:
     replicas: 1
   service:
     serviceType: LoadBalancer
 kubernetes:
   version: "${TENANT_VERSION}"
   kubelet:
     configurationJSONPatches:
       - op: add
         path: /cgroupDriver
         value: systemd
 networkProfile:
   port: 6443
   podCidr: 10.244.0.0/16
 addons:
   coreDNS: {}
   kubeProxy: {}
   konnectivity:
     server:
       port: 8132
     agent:
       mode: DaemonSet
EOF
done
```

两个租户控制面 Pod 都 Running 之后，为每个租户保存一份 kubeconfig：

```
for t in tenant-a tenant-b; do
 kubectl -n tenants get secret ${t}-admin-kubeconfig -o jsonpath='{.data.admin\.conf}' | base64 -d > ${t}.kubeconfig
 kubectl --kubeconfig ${t}.kubeconfig cluster-info
done
```

每个租户控制面都是管理集群 `tenants` 命名空间里的单个 Pod，跑在 `kamaji-control-plane` 节点上。READY 列里的 4/4 指的是它的四个容器：

- `kube-apiserver`：租户的 API server，通过 MetalLB IP 暴露
- `kube-scheduler`：租户的默认调度器
- `kube-controller-manager`：运行租户内置的控制器
- `konnectivity-server`：隧道的管理集群一端，让 API server 能到达租户的 worker 节点

**第 4 步：加入一个 worker 节点**

Kamaji 没有为 worker 提供 kind 辅助工具，所以 worker 就是 kind 网络上的一个 kindest/node 容器，用标准 kubeadm 加入。它的版本必须和租户一致。

```
docker run -d --name tenant-a-worker --hostname tenant-a-worker \
 --network kind --privileged \
 --security-opt seccomp=unconfined --security-opt apparmor=unconfined \
 --tmpfs /tmp --tmpfs /run -v /var -v /lib/modules:/lib/modules:ro \
 kindest/node:v1.36.4@sha256:099e049362a1526b2db71494e1947aae99bd16290d7c895f2b7ea312e3cbfaed
sleep 15

docker exec -i tenant-a-worker sh -c 'cat > /root/tenant-a.kubeconfig' < tenant-a.kubeconfig
JOIN_CMD=$(docker exec tenant-a-worker kubeadm token create --print-join-command \
  --kubeconfig /root/tenant-a.kubeconfig)
echo "$JOIN_CMD"

docker exec tenant-a-worker bash -c "${JOIN_CMD} --ignore-preflight-errors=all"
```

在租户里（不是管理集群里）安装 Calico，并把它的地址池设成租户的 `podCidr`：

```
curl -sLO https://raw.githubusercontent.com/projectcalico/calico/v3.31.2/manifests/calico.yaml

sed -i 's|# - name: CALICO_IPV4POOL_CIDR|- name: CALICO_IPV4POOL_CIDR|; s|#   value: "192.168.0.0/16"|  value: "10.244.0.0/16"|' calico.yaml

kubectl --kubeconfig tenant-a.kubeconfig apply -f calico.yaml

kubectl --kubeconfig tenant-a.kubeconfig get nodes
```

**第 5 步：租户里的 HAMi 与模拟 GPU**

不要给 worker 打上 `gpu=on` 标签；那会启动 HAMi 真正的 NVIDIA device plugin，而它没有驱动就会失败。

```
export KUBECONFIG=$PWD/tenant-a.kubeconfig
helm repo add hami-charts https://project-hami.github.io/HAMi/
helm install hami hami-charts/hami -n kube-system

# wait for hami-scheduler Running, and the hami-scheduler-device ConfigMap to exist

kubectl apply -f https://raw.githubusercontent.com/Project-HAMi/mock-device-plugin/master/k8s-mock-rbac.yaml

kubectl apply -f https://raw.githubusercontent.com/Project-HAMi/mock-device-plugin/master/k8s-mock-plugin.yaml

# Simulate 1 x A100 80 GB

NODE=tenant-a-worker

kubectl patch node $NODE --subresource=status --type=json \
 -p '[{"op":"add","path":"/status/capacity/nvidia.com~1gpu","value":"10"}]'

kubectl annotate node $NODE \
 'hami.io/node-nvidia-register=[{"id":"GPU-MOCK-0","count":10,"devmem":81920,"devcore":100,"type":"NVIDIA-A100-SXM4-80GB","health":true,"numa":0,"mode":"hami-core"}]'
```

大约 30 秒后，节点就会报出这张假卡：

```
{

 "nvidia.com/gpu": "10",

 "nvidia.com/gpucores": "100",

 "nvidia.com/gpumem": "81920",

 "nvidia.com/gpumem-percentage": "100"

}
```

对 `tenant-b`，用 `tenant-b` 的名字重复第 4、5 步。它的注解描述两张卡（`GPU-MOCK-B0` 和 `GPU-MOCK-B1`，各 24,576 MB 和 100 核），`nvidia.com/gpu` 容量设为 20。

## 一个 GPU Pod 是怎么被调度的

一个 GPU Pod 在落到节点之前，要从管理集群穿过租户再穿回来，而这段往返正是两个项目协作的关键。

下图中虚线那一跳就是关键集成点。API server 跑在管理集群里，但 HAMi 的 webhook 跑在租户 worker 上，所以准入调用要穿过 Kamaji 的 Konnectivity 隧道。如果这一跳断了，GPU Pod 就会退回默认调度器，HAMi 永远不会看见它们。

{{< figure src="/images/posts/cncf/1641-multi-tenant-gpu-kubernetes-on-simulated-hardware-with-kamaji-and-hami/02-schedule-hop.svg"
    caption="GPU Pod 的调度往返：请求进入租户 API server 后，准入 webhook 调用必须穿过 Konnectivity 隧道回到租户 worker 上的 HAMi webhook，再由 hami-scheduler 完成绑定——这一跳断了，Pod 就会落到默认调度器。" >}}

## 测试结果

8 个测试全部通过。

**TC-03 与 TC-05：三个 Pod 共享一张卡**

每个 Pod 申请 20,000 MB 和一张卡的 30%。下面这个循环把三个都创建出来。每个 Pod 调度完成后，要手动释放 HAMi 的节点锁，因为 mock 插件从不自己释放（见[坑 2](https://anishbista.org/blog/multi-tenant-gpu-kubernetes-on-a-laptop-kamaji-hami/#gotchas-and-fixes)）：

```
export KUBECONFIG=$PWD/tenant-a.kubeconfig

for i in 1 2 3; do
cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: Pod
metadata:
 name: gpu-share-${i}
spec:
 containers:
   - name: app
     image: busybox
     command: ["sleep", "infinity"]
     resources:
       limits:
         nvidia.com/gpu: 1
         nvidia.com/gpumem: 20000   # MB
         nvidia.com/gpucores: 30    # % of one card
EOF
 kubectl wait pod/gpu-share-${i} --for=condition=PodScheduled --timeout=120s

 kubectl annotate pod gpu-share-${i} hami.io/bind-phase=success --overwrite

 kubectl annotate node tenant-a-worker hami.io/mutex.lock-

done
```

webhook 把这个 Pod 路由给了 HAMi，HAMi 把它放到了那张假卡上：

```
$ kubectl get pod gpu-share-1 -o jsonpath='{.spec.schedulerName}'

Hami-scheduler

Annotations:  hami.io/vgpu-devices-allocated: GPU-MOCK-0,NVIDIA,20000,30:;

             hami.io/vgpu-node: tenant-a-worker

Events:

 Normal  FilteringSucceed  hami-scheduler  find fit node(tenant-a-worker), 0 nodes not fit, 1 nodes fit

 Normal  BindingSucceed    hami-scheduler  Successfully binding node [tenant-a-worker] to default/gpu-share-1
```

三个这样的 Pod 最终跑在了同一张卡上：占用 60,000 MB 和 90% 算力。

```
NAME          READY   STATUS    NODE
gpu-share-1   1/1     Running   tenant-a-worker
gpu-share-2   1/1     Running   tenant-a-worker
gpu-share-3   1/1     Running   tenant-a-worker
```

**TC-06 与 TC-07：HAMi 拒绝超卖**

第四个 30% 的 Pod 会需要 100 核里的 120 核：

```
cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: Pod
metadata:
 name: gpu-share-4
spec:
 containers:
   - name: app
     image: busybox
     command: ["sleep", "infinity"]
     resources:
       limits:
         nvidia.com/gpu: 1
         nvidia.com/gpumem: 20000   # MB
         nvidia.com/gpucores: 30    # % of one card
EOF
```

它保持 Pending，HAMi 给出了原因：

```
$ kubectl describe pod gpu-share-4 | sed -n '/Events/,$p'
Events:
 Type     Reason            Age                From            Message
 ----     ------            ----               ----            -------
 Warning  FailedScheduling  15s                hami-scheduler  0/1 nodes are available: 1 1/1 CardInsufficientCore. no new claims to deallocate, preemption: 0/1 nodes are available: 1 No preemption victims found for incoming pod.

 Warning  FilteringFailed   15s (x2 over 15s)  hami-scheduler  1 nodes CardInsufficientCore(tenant-a-worker)
 Warning  FilteringFailed   15s (x2 over 15s)  hami-scheduler  no available node, 1 nodes do not meet
```

一个申请 90,000 MB 的 Pod 超出了 81,920 MB 的卡：

```
cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: Pod
metadata:
 name: gpu-mem-big
spec:
 containers:
   - name: app
     image: busybox
     command: ["sleep", "infinity"]
     resources:
       limits:
         nvidia.com/gpu: 1
         nvidia.com/gpumem: 90000   # MB, more than the whole card
         nvidia.com/gpucores: 10    # % of one card, fits in the free 10%
EOF
```

它同样保持 Pending，这次的原因是 `CardInsufficientMemory`。

**TC-08：租户之间互相看不见**

对每个租户的 API server 跑同样的查询，然后比较返回结果：

```
for t in a b; do
 echo "===== tenant-$t ====="

 kubectl --kubeconfig tenant-$t.kubeconfig get nodes
 kubectl --kubeconfig tenant-$t.kubeconfig get pods -A | grep -E 'gpu-|NAME'
 kubectl --kubeconfig tenant-$t.kubeconfig get nodes -o json \
   | jq '.items[].status.allocatable | with_entries(select(.key|test("gpumem|gpucores")))'
done

===== tenant-a =====
NAME              STATUS   ROLES    AGE   VERSION
tenant-a-worker   Ready    <none>   29m   v1.36.4
NAMESPACE     NAME          READY   STATUS    RESTARTS   AGE
default       gpu-share-1   1/1     Running   0          14m
default       gpu-share-2   1/1     Running   0          12m
default       gpu-share-3   1/1     Running   0          12m
{
 "nvidia.com/gpucores": "100",
 "nvidia.com/gpumem": "81920",
 "nvidia.com/gpumem-percentage": "100"
}
===== tenant-b =====
NAME              STATUS   ROLES    AGE     VERSION
tenant-b-worker   Ready    <none>   5m28s   v1.36.4
NAMESPACE     NAME          READY   STATUS    RESTARTS   AGE
{
 "nvidia.com/gpucores": "200",
 "nvidia.com/gpumem": "49152",
 "nvidia.com/gpumem-percentage": "200"
}
```

每个租户只看得到自己的 worker、自己的 Pod 和自己的 GPU 容量：

两个控制面跑在同一个管理集群里，但没有任何一个租户的 API 会返回属于另一个租户的东西。

## 踩过的坑与修法

过程中有几处坏掉，每个都有一行修法。

**1. kind 网络上的 IPv6 破坏了 MetalLB 地址池。** Kamaji 指南里的网关查询打印出了 `fc00:f853:ccd:e793::1172.18.0.1`，IPv6 和 IPv4 网关粘在了一起。修法：用 `docker network inspect kind | grep Subnet` 读 IPv4 子网，然后直接把范围写成 `(172.18.255.200-172.18.255.250)`。

**2. GPU Pod 卡在「节点锁竞争」。** 第一个 GPU Pod 之后，后续的 Pod 一直 Pending 并报：

```
Warning  BindingFailed  hami-scheduler  node tenant-a-worker has been locked within 5m0s: node lock contention
```

HAMi 在绑定 Pod 时会锁住节点，把 `hami.io/bind-phase` 标成 `allocating`。在真实节点上，HAMi 的 device plugin 会完成分配并释放锁。mock 插件不会，所以锁只能等 5 分钟后过期。lab 环境下的修法是：手工替 device plugin 干这件事。

```
kubectl annotate pod gpu-share-1 hami.io/bind-phase=success --overwrite
kubectl annotate node tenant-a-worker hami.io/mutex.lock-
```

下一个 Pod 几秒内就绑定成功了。这是仅在 mock 场景下出现的产物，不是 Kamaji 或 HAMi 的 bug。

## 这个 lab 证明不了什么

这个 lab 证明的是接线和调度决策，不是运行时的 GPU 隔离。

- **没有真实的显存或算力限制。** HAMi-core 通过 NVIDIA 驱动在容器内强制 GPU 限额。假卡没有任何东西可执行。
- **没有性能数据。** 没跑过 CUDA 工作负载，所以吞吐量和吵闹邻居效应都没有测。
- **手工构造的设备数据。** 在真实节点上，HAMi 的 device plugin 负责写节点注解并完成每次分配；这里两件事都是我手工做的。
- **非官方的 worker 路径。** 用 kindest/node 容器加入是可以的，但 Kamaji 官方支持的 worker 路径是在真实机器上用 kubeadm，或者 Cluster API。

## 结论

Kamaji 和 HAMi 拼在一起不需要任何胶水代码。Kamaji 让每个团队都有自己的 Kubernetes API，又不必为每个团队准备一台控制面机器；HAMi 则在那些集群内部把每张 GPU 变成一组切片池。唯一真实的集成风险——托管的 API server 通过 Konnectivity 回身调用 HAMi 的 webhook——第一次就通了。如果你手上没有 GPU，mock device plugin 足够让你在买卡之前把整个平台搭起来并测完。

---

## 总结

- **两层问题分给两个项目。** Kamaji 在控制面层解决「每租户一套 API 但不想每租户一台机器」，HAMi 在设备层解决「一张卡切给多个 Pod」；它们的接缝只有一处——准入 webhook 的回程调用。
- **验证顺序很重要：先验证接缝，再跑功能。** 作者把「API server 经 Konnectivity 反向调用 worker 上的 webhook」当作主要目标，因为这条链路断掉时症状是静默降级（Pod 走默认调度器），而不是显式报错。
- **没有硬件也能搭平台。** mock device plugin 跳过硬件发现，用节点注解声明假卡，webhook / 调度器 / 配额逻辑照常执行；90000 MB 请求报 `CardInsufficientMemory`、第四个 30% 请求报 `CardInsufficientCore`，说明调度决策是真的在跑。
- **两个必定会遇到的坑。** kind 网络的 IPv6 网关会污染 MetalLB 地址段，要显式读 IPv4 子网；mock 插件不释放 `hami.io/mutex.lock`，需要手工补 `bind-phase=success` 并清锁——这是 mock 场景专属，不是项目 bug。
- **适用边界要说清。** 该实验只证明接线与调度，不证明运行时隔离、性能与吵闹邻居影响；生产环境应走 kubeadm 或 Cluster API 的官方 worker 路径。
- 一句话概括：先用假卡把「托管控制面 + GPU 切片」的集成路径跑通，再花钱买真卡，是这个组合最实际的用法。
