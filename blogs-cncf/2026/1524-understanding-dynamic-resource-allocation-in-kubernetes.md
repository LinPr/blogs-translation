# 理解 Kubernetes 中的动态资源分配（DRA）

> 原文标题：Understanding dynamic resource allocation in Kubernetes
> 原文链接：https://www.cncf.io/blog/2026/07/01/understanding-dynamic-resource-allocation-in-kubernetes/
> 发布日期：2026-07-01
> 原文作者：ChengHao Yang（CNCF Ambassador）

---

## 核心要点

- DRA（Dynamic Resource Allocation）在 Kubernetes v1.35 正式 GA；NVIDIA 已把 `dra-driver-nvidia-gpu` 移交给 Kubernetes SIGs 维护，文档也去掉了 Beta 标记。
- 对象模型照搬存储子系统：`DeviceClass` 约等于 `StorageClass`，`ResourceSlice` 记录每个节点上驱动所管理的设备，`ResourceClaim` / `ResourceClaimTemplate` 对应 PVC / volumeClaimTemplate。
- 用 CEL 选择器可以按 `.attributes`（例如 `productName == "NVIDIA RTX A5000"`）或 `.capacity`（例如 `memory.isGreaterThan(quantity("20Gi"))`）精确挑选设备，`firstAvailable` 还支持按优先级回退。
- `ResourceClaimTemplate` 配合 Deployment 扩容时，如果首选 GPU 仍被 Terminating 的旧 Pod 持有（RollingUpdate 尚未释放 claim），新 Pod 会直接退到次选设备。
- `firstAvailable` 找不到匹配设备时 Pod 会卡在 `Pending`，事件里报 `cannot allocate all claims`——T10 只有 16 GiB，因此「至少 20 GiB」的请求永远落不到它身上。
- 在 `.spec.devices.config` 里下发 `GpuConfig` 并把共享策略设为 `TimeSlicing`，就不用再声明切片数量，4 个 Pod 可以直接共用一块 A5000。

## 导读

这篇文章来自 CNCF Ambassador 在 CNTUG Infra Labs 的实机实验，用一块 A5000 加两块 T10 把 DRA 的完整用法走了一遍：先装 NVIDIA GPU Operator 与 DRA Driver，理解 DeviceClass / ResourceSlice / ResourceClaim 三件套，再依次演示四类真实需求——两容器共享一块 GPU、Deployment 里优先 A5000 并回退 T10、按显存容量下限筛选、以及回退到 Time Slicing 共享模式。读完之后你会清楚 DRA 相对 Device Plugin 到底简化了什么，以及哪些坑（例如滚动更新时 claim 未释放）会让人以为「配置没生效」。

---

## 什么是 DRA，为什么现在值得看

Dynamic Resource Allocation（DRA）最近在 Kubernetes v1.35 达到 GA，相信不少人都想上手试试。助推这一波热度的还有 NVIDIA：它把 `dra-driver-nvidia-gpu` 移进了 Kubernetes SIGs，文档也去掉了 Beta 标记——这算是技术与标准正在逐步成熟的信号。

为了写这篇文章，我把 [CNTUG Infra Labs](https://docs.cloudnative.tw/) 里现有的 NVIDIA GPU 全部借了出来，用来学习如何用 DRA 优雅地分配设备与资源。

## CNTUG Infra Labs：实验环境概览

CNTUG Infra Labs 的成立初衷是培养台湾软件基础设施领域的下一代学生与工程师。实验室托管在 Equinix 的东京数据中心，由几位 CNTUG 社区成员共同出资。环境搭建用了一整套开源项目，包括 OpenStack、Ceph 和 Ansible。

基础设施软件的学习曲线很陡，又需要相当数量的计算、存储与网络资源，因此 CNTUG Infra Labs 的目标是提供一个云平台，让学生和社区成员可以试验并托管相关服务。空闲容量也会开放给开源社区，用来托管网站、Mattermost、Jitsi Meet 这类服务，或者举办 workshop。更多细节可以看[用例说明](https://docs.cloudnative.tw/usecase)。

## 实验环境

我们使用一套由 Cluster API + OpenStack 构建的 Kubernetes 集群。为简洁起见，这里省略搭建过程——可以去看其他博客，或者等我后面写完再发一篇。

- 操作系统：Ubuntu 24.04
- Kubernetes v1.35.3
- Containerd 2.2.2
- 节点：
  - 1 个 Control Plane + etcd
  - 3 个 Worker
    - 无 GPU
    - T10 × 2
    - A5000 × 1
- NVIDIA GPU Operator v26.3.1
- NVIDIA DRA Driver GPU v25.12.0

执行 `kubectl get node` 应该会看到类似这样的输出：

```
NAME                                   STATUS   ROLES           AGE     VERSION
capi-dralabs-control-plane-xtcth       Ready    control-plane   8m7s    v1.35.3
capi-dralabs-md-0-p4xkh-rpfxc          Ready    <none>          6m55s   v1.35.3
capi-dralabs-md-gpua5000-jw4mx-d64jz   Ready    <none>          2m37s   v1.35.3
capi-dralabs-md-gput10-gzl84-f2m2d     Ready    <none>          6m49s   v1.35.3
```

## 安装 NVIDIA GPU Operator

安装 GPU Operator 之前，先给带 GPU 的节点打标签。在我的环境里是这样：

```
kubectl label node capi-dralabs-md-gpua5000-jw4mx-d64jz \
  nvidia.com/dra-kubelet-plugin=true
kubectl label node capi-dralabs-md-gput10-gzl84-f2m2d \
  nvidia.com/dra-kubelet-plugin=true
```

添加 NVIDIA 的 Chart 仓库：

```
helm repo add nvidia https://helm.ngc.nvidia.com/nvidia
helm repo update
```

创建一个 `values-gpu-operator.yaml`，安装时用：

**values-gpu-operator.yaml**

```
# version: v26.3.1
devicePlugin:
  enabled: false

driver:
  manager:
    env:
    - name: NODE_LABEL_FOR_GPU_POD_EVICTION
      value: "nvidia.com/dra-kubelet-plugin"
```

**注意**

如果你用的是别的 Kubernetes 发行版（例如 Rancher 或 K3s），Containerd 的默认安装路径可能不同——记得把下面这段加进 `values-gpu-operator.yaml`：

```
toolkit:
  env:
  - name: CONTAINERD_SOCKET
    value: /run/k3s/containerd/containerd.sock
```

安装 NVIDIA GPU Operator：

```
helm upgrade --install gpu-operator nvidia/gpu-operator \
  --version=v26.3.1 \
  --create-namespace \
  --namespace gpu-operator -f values-gpu-operator.yaml
```

等 GPU Operator 起来。它会安装 NVIDIA GPU Driver 并调整容器运行时配置。如果有特定的调优需求，请参考 [NVIDIA 官方文档](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/overview.html)。

## 安装 NVIDIA DRA Driver GPU

创建一个 `values-nvidia-dra-driver-gpu.yaml`，安装时用：

**values-nvidia-dra-driver-gpu.yaml**

```
# version: 25.12.0
nvidiaDriverRoot: /run/nvidia/driver
gpuResourcesEnabledOverride: true
image:
  pullPolicy: IfNotPresent
kubeletPlugin:
  nodeSelector:
    nvidia.com/dra-kubelet-plugin: "true"
resources:
  gpus:
    enabled: true
  computeDomains:
    enabled: false # No NVLink here
# featureGates:
#   TimeSlicingSettings: true
```

如果你之后想试场景 IV 的 GPU Time Slicing，现在就可以打开 `TimeSlicingSettings` Feature Gate；否则先注释掉，需要时再 `helm upgrade`。

安装 NVIDIA DRA Driver GPU：

```
helm upgrade -i nvidia-dra-driver-gpu nvidia/nvidia-dra-driver-gpu \
  --version="25.12.0" \
  --namespace nvidia-dra-driver-gpu \
  --create-namespace -f values-nvidia-dra-driver-gpu.yaml
```

用 `kubectl get pod` 确认 NVIDIA DRA Driver GPU 已经起来：

```
kubectl get pod -n nvidia-dra-driver-gpu
NAME                                         READY   STATUS    RESTARTS   AGE
nvidia-dra-driver-gpu-kubelet-plugin-6skhp   1/1     Running   0          10m
nvidia-dra-driver-gpu-kubelet-plugin-jswk6   1/1     Running   0          10m
```

## 初识 DRA

### DeviceClass

装好之后，你会发现 NVIDIA DRA Driver GPU 已经建好了 `DeviceClass` 和 `ResourceSlice`。顾名思义，`DeviceClass` 表示设备类别——展开来看能看到普通 GPU、MIG 和 VFIO。（如果没有禁用 ComputeDomains，还会看到 ComputeDomains 的信息。）

```
kubectl get deviceclass
```

**DeviceClass 输出示例**

```
NAME                  AGE
gpu.nvidia.com        44m
mig.nvidia.com        44m
vfio.gpu.nvidia.com   44m
```

### ResourceSlice

`ResourceSlice` 由 DRA driver 在每个节点上自动更新，记录该节点上驱动所管理的全部设备。

同一个节点上、由同一个驱动管理的设备属于同一个 Pool。当设备数量超过单个对象能容纳的上限（最多 128 条，如果有设备使用了 taints 或 counters 则是 64 条），驱动会把 Pool 拆成多个 `ResourceSlice`。

`.spec.pool.generation` 和 `.spec.pool.resourceSliceCount` 让调度器能判断自己手里的设备清单对某个节点来说是否完整、是否最新。

```
kubectl get resourceslice
```

**ResourceSlice 输出示例**

```
NAME                                                        NODE                                   DRIVER           POOL                                   AGE
capi-dralabs-md-gpua5000-jw4mx-d64jz-gpu.nvidia.com-w9fnv   capi-dralabs-md-gpua5000-jw4mx-d64jz   gpu.nvidia.com   capi-dralabs-md-gpua5000-jw4mx-d64jz   5m13s
capi-dralabs-md-gput10-gzl84-f2m2d-gpu.nvidia.com-dtgtc     capi-dralabs-md-gput10-gzl84-f2m2d     gpu.nvidia.com   capi-dralabs-md-gput10-gzl84-f2m2d     23m
```

可以用 `-o yaml` 展开完整内容：

```
kubectl get resourceslices -o yaml
```

点开下面的面板可以看到完整输出。每个 `ResourceSlice` 在 `.metadata.ownerReferences` 里记录自己所属的节点，在 `.spec.devices` 里记录设备。每个设备都带 `.attributes`，包括（但不限于）架构、产品名和驱动版本。

由于这个实验里每个节点最多只有 2 块 GPU——远低于单个 `ResourceSlice` 128 条的上限——所以每个节点只显示一个 `ResourceSlice`。

**▼ 完整 ResourceSlice 输出**

```
apiVersion: v1
items:
- apiVersion: resource.k8s.io/v1
  kind: ResourceSlice
  metadata:
    creationTimestamp: "2026-05-04T14:40:17Z"
    generateName: capi-dralabs-md-gpua5000-jw4mx-d64jz-gpu.nvidia.com-
    generation: 1
    name: capi-dralabs-md-gpua5000-jw4mx-d64jz-gpu.nvidia.com-w9fnv
    ownerReferences:
    - apiVersion: v1
      controller: true
      kind: Node
      name: capi-dralabs-md-gpua5000-jw4mx-d64jz
      uid: 83aafab6-7eb3-42d0-9faf-6118f78341ef
    resourceVersion: "11490"
    uid: d03fd27e-f6cb-4386-ae61-80aa84309e77
  spec:
    devices:
    - attributes:
        addressingMode:
          string: HMM
        architecture:
          string: Ampere
        brand:
          string: NvidiaRTX
        cudaComputeCapability:
          version: 8.6.0
        cudaDriverVersion:
          version: 13.0.0
        driverVersion:
          version: 580.126.20
        productName:
          string: NVIDIA RTX A5000
        resource.kubernetes.io/pciBusID:
          string: "0000:00:06.0"
        resource.kubernetes.io/pcieRoot:
          string: pci0000:00
        type:
          string: gpu
        uuid:
          string: GPU-e13ce856-7474-797f-d143-16e99b65c0c3
      capacity:
        memory:
          value: 23028Mi
      name: gpu-0
    driver: gpu.nvidia.com
    nodeName: capi-dralabs-md-gpua5000-jw4mx-d64jz
    pool:
      generation: 1
      name: capi-dralabs-md-gpua5000-jw4mx-d64jz
      resourceSliceCount: 1
- apiVersion: resource.k8s.io/v1
  kind: ResourceSlice
  metadata:
    creationTimestamp: "2026-05-04T14:21:53Z"
    generateName: capi-dralabs-md-gput10-gzl84-f2m2d-gpu.nvidia.com-
    generation: 1
    name: capi-dralabs-md-gput10-gzl84-f2m2d-gpu.nvidia.com-dtgtc
    ownerReferences:
    - apiVersion: v1
      controller: true
      kind: Node
      name: capi-dralabs-md-gput10-gzl84-f2m2d
      uid: d7ecdc93-1d6c-4868-8503-4251bcf8cf3b
    resourceVersion: "7408"
    uid: 66f32713-c547-4369-84de-97f86430d18d
  spec:
    devices:
    - attributes:
        addressingMode:
          string: HMM
        architecture:
          string: Turing
        brand:
          string: Nvidia
        cudaComputeCapability:
          version: 7.5.0
        cudaDriverVersion:
          version: 13.0.0
        driverVersion:
          version: 580.126.20
        productName:
          string: Tesla T10
        resource.kubernetes.io/pciBusID:
          string: "0000:00:06.0"
        resource.kubernetes.io/pcieRoot:
          string: pci0000:00
        type:
          string: gpu
        uuid:
          string: GPU-dae084a2-974c-00e2-6dec-4ba1999b8652
      capacity:
        memory:
          value: 16Gi
      name: gpu-0
    - attributes:
        addressingMode:
          string: HMM
        architecture:
          string: Turing
        brand:
          string: Nvidia
        cudaComputeCapability:
          version: 7.5.0
        cudaDriverVersion:
          version: 13.0.0
        driverVersion:
          version: 580.126.20
        productName:
          string: Tesla T10
        resource.kubernetes.io/pciBusID:
          string: "0000:00:07.0"
        resource.kubernetes.io/pcieRoot:
          string: pci0000:00
        type:
          string: gpu
        uuid:
          string: GPU-d1bf2033-42f6-096c-b0c6-470575bc08df
      capacity:
        memory:
          value: 16Gi
      name: gpu-1
    driver: gpu.nvidia.com
    nodeName: capi-dralabs-md-gput10-gzl84-f2m2d
    pool:
      generation: 1
      name: capi-dralabs-md-gput10-gzl84-f2m2d
      resourceSliceCount: 1
kind: List
metadata:
  resourceVersion: ""
```

有了这些信息，Pod 该怎么告诉 Kubernetes 自己想要哪些设备？这就轮到 `ResourceClaim` 和 `ResourceClaimTemplate` 出场了！

### ResourceClaim 与 ResourceClaimTemplate

如果你希望多个 Pod 共享同一台设备，可以手动创建 `ResourceClaim`。它完全独立，不随 Pod 的创建或删除而变。

如果你希望每个 Pod 都有自己独占的设备呢？`ResourceClaimTemplate` 可以让你预先定义一个 `ResourceClaim`。Deployment 按名字引用这个模板之后，每个新建的 Pod 都会自动获得一个对应的 `ResourceClaim`；反过来，删除 Pod 也会连带删除它的 claim。

这些概念是不是有点熟悉？DRA 的建模参照了 Kubernetes 的存储子系统——`PersistentVolumeClaim` 和 `PersistentVolumeClaimTemplate`（后者只存在于 StatefulSet 里），而 `DeviceClass` 大致扮演 `StorageClass` 的角色。

下图是本篇用到的 DRA 对象与调度路径之间的关系：

{{< figure src="/images/posts/cncf/1524-understanding-dynamic-resource-allocation-in-kubernetes/01-object-model.svg"
    caption="DRA 的分配链路：DRA driver 为每个节点发布 ResourceSlice（设备清单与属性/容量），Pod 通过 ResourceClaim 或 ResourceClaimTemplate 声明需求，kube-scheduler 的 DRA 插件按 DeviceClass 与 CEL 选择器在 ResourceSlice 中挑选设备，kubelet 再把它注入容器。" >}}

## 动手实践 DRA

### 场景 I：两个容器共享一块 GPU

用 `ResourceClaim` 声明需要一块 NVIDIA GPU，然后跑一个带两个容器的 Pod，让它们共享这块卡。

**lab01-rc.yaml**

```
apiVersion: resource.k8s.io/v1
kind: ResourceClaim
metadata:
  name: must-nvidia-gpu
spec:
  devices:
    requests:
    - name: gpu
      exactly:
        deviceClassName: gpu.nvidia.com
        count: 1
```

应用这个资源：

```
kubectl apply -f lab01-rc.yaml
```

用 `get` 查看 `ResourceClaim`：

```
kubectl get resourceclaim
```

状态是 `pending`，因为还没有 Pod 消费它。

```
NAME              STATE     AGE
must-nvidia-gpu   pending   10s
```

现在定义一个带两个容器的 Pod，两个容器都引用刚创建的 `must-nvidia-gpu` ResourceClaim。

**lab01-pod.yaml**

```
apiVersion: v1
kind: Pod
metadata:
  name: must-nvidia-gpu-pod
spec:
  restartPolicy: Never
  containers:
  - name: ctr0
    image: ubuntu:24.04
    command: ["bash", "-c"]
    args: ["nvidia-smi -L; trap 'exit 0' TERM; sleep 9999 & wait"]
    resources:
      claims:
      - name: gpu
  - name: ctr1
    image: ubuntu:24.04
    command: ["bash", "-c"]
    args: ["nvidia-smi -L; trap 'exit 0' TERM; sleep 9999 & wait"]
    resources:
      claims:
      - name: gpu
  resourceClaims:
  - name: gpu
    resourceClaimName: must-nvidia-gpu
```

应用这个 Pod：

```
kubectl apply -f lab01-pod.yaml
```

再查一次 `ResourceClaim`：

```
kubectl get resourceclaim
```

因为现在有 Pod 在用这个资源，状态变成了 `allocated` 和 `reserved`。

```
NAME              STATE                AGE
must-nvidia-gpu   allocated,reserved   16s
```

现在可以用日志把输出打出来：

```
kubectl logs pod must-nvidia-gpu-pod --all-containers --prefix
[pod/must-nvidia-gpu-pod/ctr0] GPU 0: Tesla T10 (UUID: 
GPU-dae084a2-974c-00e2-6dec-4ba1999b8652)
[pod/must-nvidia-gpu-pod/ctr1] GPU 0: Tesla T10 (UUID: 
GPU-dae084a2-974c-00e2-6dec-4ba1999b8652)
```

实际跑起来不一定是 T10，也完全可能是 A5000。

现在删掉 Pod：

```
kubectl delete -f lab01-pod.yaml
```

再查一次 `ResourceClaim`：

```
kubectl get resourceclaim
```

因为已经没有 Pod 在用，状态又回到 `pending`。

```
NAME              STATE     AGE
must-nvidia-gpu   pending   3m39s
```

删除 `ResourceClaim`：

```
kubectl delete -f lab01-rc.yaml
```

上面的例子只要求「一块 GPU」，但没告诉我们最终会拿到哪一块。

这个场景跟原来的 Device Plugin 差别并不大，对吧？接下来才是 DRA 真正发光的地方！

### 场景 II：ResourceClaimTemplate——在 Deployment 里优先要 A5000

今天有位工程师找我要一个推理模型，希望优先用 A5000，但 A5000 很紧张，扩容时退到 T10 也可以接受。

除了 `exactly`，`ResourceClaim` 还支持用 `firstAvailable` 表达带优先级的偏好。回看完整的 `ResourceSlice` 输出，我们可以用 `.attributes.productName` 按名字定位 GPU。

配置长这样：

**lab02.yaml**

```
apiVersion: resource.k8s.io/v1
kind: ResourceClaimTemplate
metadata:
  name: first-a5000
spec:
  spec:
    devices:
      requests:
      - name: gpu
        firstAvailable:
        - name: a5000
          deviceClassName: gpu.nvidia.com
          selectors:
          - cel:
              expression: device.attributes["gpu.nvidia.com"].productName == "NVIDIA RTX A5000"
        - name: fallback-t10
          deviceClassName: gpu.nvidia.com
          selectors:
          - cel:
              expression: device.attributes["gpu.nvidia.com"].productName == "Tesla T10"
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: first-a5000-deploy
  labels:
    app: first-a5000-deploy
spec:
  replicas: 1
  selector:
    matchLabels:
      app: first-a5000-deploy
  template:
    metadata:
      labels:
        app: first-a5000-deploy
    spec:
      containers:
      - name: ctr0
        image: ubuntu:24.04
        command: ["bash", "-c"]
        args: ["nvidia-smi -L; trap 'exit 0' TERM; sleep 9999 & wait"]
        resources:
          claims:
          - name: gpu
      resourceClaims:
      - name: gpu
        resourceClaimTemplateName: first-a5000
```

把上面的内容存成 `lab02.yaml` 并应用：

```
kubectl apply -f lab02.yaml
```

确认 Pod 处于 Running，并用 `nvidia-smi -L` 的输出验证它拿到了 A5000：

```
kubectl get pod
kubectl logs deployments/first-a5000-deploy --all-pods
NAME                                 READY   STATUS    RESTARTS   AGE
first-a5000-deploy-8c6cf4568-2lsv9   1/1     Running   0          9s

[pod/first-a5000-deploy-8c6cf4568-2lsv9/ctr0] GPU 0: NVIDIA RTX A5000 (UUID: GPU-e13ce856-7474-797f-d143-16e99b65c0c3)
```

现在扩到 2 个副本，看看新 Pod 会拿到哪块 GPU：

```
kubectl scale deployment first-a5000-deploy --replicas 2
kubectl logs deployments/first-a5000-deploy --all-pods
[pod/first-a5000-deploy-8c6cf4568-2lsv9/ctr0] GPU 0: NVIDIA RTX A5000 (UUID: GPU-e13ce856-7474-797f-d143-16e99b65c0c3)
[pod/first-a5000-deploy-8c6cf4568-865jj/ctr0] GPU 0: Tesla T10 (UUID: GPU-dae084a2-974c-00e2-6dec-4ba1999b8652)
```

第一个 Pod 已经占走了唯一的 A5000，所以第二个 Pod 退到 T10——这正是 `firstAvailable` 在首选不可用时的预期行为。

我们也能看到对应的 `ResourceClaim`：

```
kubectl get resourceclaim
NAME                                           STATE                AGE
first-a5000-deploy-8c6cf4568-2lsv9-gpu-bdz9j   allocated,reserved   4m29s
first-a5000-deploy-8c6cf4568-865jj-gpu-mqfcx   allocated,reserved   3m29s
```

**⚠️ 警告——如果删掉占着 A5000 的那个 Pod，重建的 Pod 会回到 A5000 吗？**

按上面的配置，**不会**。Deployment 默认的 `strategy.type` 是 `RollingUpdate`；旧 Pod 在 Terminating 期间，它的 `ResourceClaim` 还没有被释放。

Deployment 控制器会立刻创建新 Pod，并根据 `ResourceClaimTemplate` 生成新的 claim。此时 A5000 仍被旧 Pod 持有，新 claim 就只能退到 T10。

最后清理：

```
kubectl delete -f lab02.yaml
```

> 💡 **译注**：这一点很容易被误判成「DRA 选择器没生效」。DRA 的分配发生在**调度时刻**，看的是当时 `ResourceSlice` 里的可用设备，而不是你声明的偏好顺位；滚动更新时新旧 Pod 短暂共存，旧 Pod 的 claim 仍处于 reserved 状态，GPU 就不会被腾出来。真要让重建的 Pod 重新拿回 A5000，得先把副本缩到 0 等 claim 释放，或者改用 `Recreate` 策略。

### 场景 III：只要显存 ≥ 20 GiB 的 GPU

今天工程师要部署一个 LLM，需要一块显存至少 20 GiB 的 GPU。由于还在测试阶段，算力要求比较宽松——任何满足显存阈值的可用 GPU 都行。

除了 `.attributes`，我们还可以用 `.capacity.memory`。比较规则怎么表达？看第 15 行：

**lab03.yaml**

```
apiVersion: resource.k8s.io/v1
kind: ResourceClaimTemplate
metadata:
  name: gt20g
spec:
  spec:
    devices:
      requests:
      - name: gpu
        firstAvailable:
        - name: gt20g
          deviceClassName: gpu.nvidia.com
          selectors:
          - cel:
              expression: device.capacity["gpu.nvidia.com"].memory.isGreaterThan(quantity("20Gi"))
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: gt20g-deploy
  labels:
    app: gt20g-deploy
spec:
  replicas: 1
  selector:
    matchLabels:
      app: gt20g-deploy
  template:
    metadata:
      labels:
        app: gt20g-deploy
    spec:
      containers:
      - name: ctr0
        image: ubuntu:24.04
        command: ["bash", "-c"]
        args: ["nvidia-smi -L; trap 'exit 0' TERM; sleep 9999 & wait"]
        resources:
          claims:
          - name: gpu
      resourceClaims:
      - name: gpu
        resourceClaimTemplateName: gt20g
```

我们用 CEL 的 `isGreaterThan(quantity("20Gi"))` 要求显存大于 20 GiB。

应用这个 YAML：

```
kubectl apply -f lab03.yaml
```

确认 Pod 处于 Running，并且拿到了 A5000：

```
kubectl get pod
kubectl logs deployments/gt20g-deploy --all-pods
NAME                           READY   STATUS    RESTARTS   AGE
gt20g-deploy-5ff576476-hdz8f   1/1     Running   0          5m16s

[pod/gt20g-deploy-5ff576476-hdz8f/ctr0] GPU 0: NVIDIA RTX A5000 (UUID: GPU-e13ce856-7474-797f-d143-16e99b65c0c3)
```

现在看看扩容会发生什么：

```
kubectl scale deployment gt20g-deploy --replicas 2
```

扩容后检查是否新增了 Pod：

```
kubectl get pod
NAME                           READY   STATUS    RESTARTS   AGE
gt20g-deploy-5ff576476-hdz8f   1/1     Running   0          8m9s
gt20g-deploy-5ff576476-vjss8   0/1     Pending   0          26s
```

对 `gt20g-deploy-5ff576476-vjss8` 执行 describe：

```
kubectl describe pod gt20g-deploy-5ff576476-vjss8
Events:
  Type     Reason            Age   From               Message
  ----     ------            ----  ----               -------
  Warning  FailedScheduling  98s   default-scheduler  0/4 nodes are available: 1 node(s) had untolerated taint(s), 3 cannot allocate all claims. still not schedulable, preemption: 0/4 nodes are available: 4 Preemption is not helpful for scheduling.
```

由于集群里再没有第二块显存 ≥ 20 GiB 的 GPU——T10 只有 16 GiB——新 Pod 就一直卡在 `Pending`。

清理资源：

```
kubectl delete -f lab03.yaml
```

需要更复杂的匹配逻辑，见 [CEL in Kubernetes](https://kubernetes.io/docs/reference/using-api/cel/)。

### 场景 IV：DRA 里的 GPU Time Slicing

**读者须知：**

截至 2026 年 6 月，NVIDIA 官方文档和 NVIDIA DRA Driver GPU 的 wiki 里都没有 Time Slicing 的教程。

下面的配置改编自 [demo/specs/quickstart/v1/gpu-test5.yaml](https://github.com/kubernetes-sigs/dra-driver-nvidia-gpu/blob/95e0744565cd23a7cbb2f91c4e401ba50024f927/demo/specs/quickstart/v1/gpu-test5.yaml)，并辅以阅读部分源码；Feature Gate 部分参考了第三方文章。

这套配置在后续版本里可能会变——请留意！

今天那位工程师又回来了，问我：「我知道 DRA 在资源分配上很好用，但有没有办法退回到 Time Slicing 模式？」

想回到老模式？没……完全没问题！

只要在 `.spec.devices.config` 下指定设备，并把共享策略切成 `TimeSlicing` 就行。看这个例子：

**lab04.yaml**

```
apiVersion: resource.k8s.io/v1
kind: ResourceClaim
metadata:
  name: time-slicing-manual
spec:
  devices:
    requests:
    - name: ts-gpu
      exactly:
        deviceClassName: gpu.nvidia.com
    config:
    - requests: ["ts-gpu"]
      opaque:
        driver: gpu.nvidia.com
        parameters:
          apiVersion: resource.nvidia.com/v1beta1
          kind: GpuConfig
          sharing:
            strategy: TimeSlicing
            timeSlicingConfig:
              interval: Long
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ts-gpu-deployment
spec:
  replicas: 4
  selector:
    matchLabels:
      app: ts-gpu
  template:
    metadata:
      labels:
        app: ts-gpu
    spec:
      containers:
      - name: ctr
        image: nvcr.io/nvidia/k8s/cuda-sample:nbody-cuda11.6.0-ubuntu18.04
        command: ["bash", "-c"]
        args: ["trap 'exit 0' TERM; /tmp/sample --benchmark --numbodies=4226000 & wait"]
        resources:
          claims:
          - name: gpu
      resourceClaims:
      - name: gpu
        resourceClaimName: time-slicing-manual
```

把上面的内容存成 `lab04.yaml` 并应用：

```
kubectl apply -f lab04.yaml
```

确认所有 Pod 都在运行：

```
kubectl get pod
NAME                                 READY   STATUS    RESTARTS   AGE
ts-gpu-deployment-549c945798-6t2dx   1/1     Running   0          4s
ts-gpu-deployment-549c945798-tlgp4   1/1     Running   0          4s
ts-gpu-deployment-549c945798-x2gbv   1/1     Running   0          4s
ts-gpu-deployment-549c945798-xbv22   1/1     Running   0          4s
```

由于 4 个 Pod 共享同一个 `ResourceClaim`，`kubectl get resourceclaim` 只会返回一条记录——这本身就是它们在共享的证据：

```
kubectl get resourceclaim
NAME                  STATE                AGE
time-slicing-manual   allocated,reserved   30s
```

用 `describe` 深入看，会看到 4 个 Pod 都列在 `Reserved For` 下面：

```
kubectl describe resourceclaim time-slicing-manual
Status:
  Allocation:
    Devices:
      Config:
        Opaque:
          Driver:  gpu.nvidia.com
          Parameters:
            API Version:  resource.nvidia.com/v1beta1
            Kind:         GpuConfig
            Sharing:
              Strategy:  TimeSlicing
              Time Slicing Config:
                Interval:  Long
        Requests:
          ts-gpu
        Source:  FromClaim
      Results:
        Device:   gpu-0
        Driver:   gpu.nvidia.com
        Pool:     capi-dralabs-md-gpua5000-jw4mx-d64jz
        Request:  ts-gpu
    Node Selector:
      Node Selector Terms:
        Match Fields:
          Key:       metadata.name
          Operator:  In
          Values:
            capi-dralabs-md-gpua5000-jw4mx-d64jz
  Reserved For:
    Name:      ts-gpu-deployment-549c945798-x2gbv
    Resource:  pods
    UID:       be21eecf-2d58-4891-9cac-ac3674f4ff09
    Name:      ts-gpu-deployment-549c945798-6t2dx
    Resource:  pods
    UID:       37d504a0-966e-4263-9fcd-b713d73c0e77
    Name:      ts-gpu-deployment-549c945798-xbv22
    Resource:  pods
    UID:       2b5ec297-9889-4cb9-8079-b626a854b292
    Name:      ts-gpu-deployment-549c945798-tlgp4
    Resource:  pods
    UID:       ee836856-8c6b-4161-9582-4bc4ff63a606
```

这就是在 DRA 下开启 Time Slicing 的方式——效果与旧 Device Plugin 的 Time Slicing 模式类似，区别在于我们不需要指定切成多少份，只要配置 `timeSlicingConfig` 和它的 interval。

最后清理资源：

```
kubectl delete -f lab04.yaml
```

## 与 Device Plugin 的差别

下图把两种模式的差异并排放一下：

{{< figure src="/images/posts/cncf/1524-understanding-dynamic-resource-allocation-in-kubernetes/02-device-plugin-vs-dra.svg"
    caption="Device Plugin 把同类设备当作可计数的整数资源，只能靠节点标签与亲和性间接筛选；DRA 把每台设备的属性与容量暴露成 ResourceSlice，由调度器按 CEL 表达式精确匹配并直接分配。" >}}

## 小结

与 Device Plugin 相比，DRA 现在提供了一套干净得多的使用模型，让开发者和集群管理员都能更精确地分配设备。不再需要把同类设备集中在同一个节点上，也不必在 `nodeSelector` 或 Affinity 里写复杂的规则。

从 K8s v1.36 开始，设备健康上报也可用了，Pod 不再只是笼统地显示 Error——我们可以判断故障到底来自设备，还是来自应用。

过去，当 Kubernetes 集群的 CPU 或内存不足时，Cluster Autoscaler 可以拉起新机器。未来，GPU 短缺可能也是同样处理——Cluster Autoscaler 或许能按需供给 GPU 节点，让资源分配更高效。

---

## 总结

- **DRA 解决的是「设备是有限、异构、带属性的资源」这个问题**：Device Plugin 只提供 `nvidia.com/gpu: 1` 这样的计数，选哪块卡基本靠节点标签；DRA 把每台设备的型号、架构、显存、PCI 地址都放进 `ResourceSlice`，让调度决策可以基于真实属性。
- **对象模型刻意对齐存储子系统**：`DeviceClass` ≈ `StorageClass`、`ResourceClaim` ≈ `PVC`、`ResourceClaimTemplate` ≈ volumeClaimTemplate。熟悉 PVC 的人几乎零成本迁移心智模型；区别是 `ResourceClaimTemplate` 在 Deployment 里也能用，不限 StatefulSet。
- **`exactly` 与 `firstAvailable` 是两种语义**：前者要求「必须满足」，不满足就 Pending；后者是「按优先级列表依次尝试」，首选被占就退到次选。需要确定性时用 `exactly`，需要弹性时用 `firstAvailable`。
- **CEL 选择器是 DRA 表达力的核心**：`device.attributes[...]`、`device.capacity[...]` 加上 `isGreaterThan(quantity("20Gi"))` 这类函数，把过去只能写进调度器插件或自定义控制器的逻辑变成了声明式配置。
- **滚动更新是这类偏好型分配最容易踩的坑**：旧 Pod 未释放 claim 时，新 Pod 会静默退到次选设备，看起来像「优先级没生效」。排查时先看 `kubectl get resourceclaim` 的 `reserved` 状态。
- **Time Slicing 仍可作为逃生口**：`.spec.devices.config` 里的 opaque `GpuConfig` 让 DRA 保留对共享策略的控制，迁移期不必二选一。

一句话概括：DRA 把 GPU 这类设备从「按数量申请」变成了「按属性声明」，代价是要理解 claim 的生命周期——尤其是它跟你以为的 Pod 生命周期并不同步。
