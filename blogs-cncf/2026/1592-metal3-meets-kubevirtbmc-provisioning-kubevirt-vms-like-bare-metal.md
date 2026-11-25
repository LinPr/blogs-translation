# Metal3 遇上 KubeVirtBMC：像裸金属一样纳管 KubeVirt 虚拟机

> 原文标题：Metal3 meets KubeVirtBMC: Provisioning KubeVirt VMs like bare metal
> 原文链接：https://www.cncf.io/blog/2026/09/02/metal3-meets-kubevirtbmc-provisioning-kubevirt-vms-like-bare-metal/
> 发布日期：2026-09-02
> 原文作者：Anish Bista（CNCF Kubestronaut）、Zespre Chang（KubeVirtBMC 作者）

---

## 核心要点

- KubeVirtBMC 为 KubeVirt 虚拟机补上 Redfish / IPMI 端点，于是 Metal3 可以像对待物理服务器一样注册、巡检、装机，全程不需要 PXE 和 DHCP。
- 完整链路是 BareMetalHost → BMO → Ironic → Redfish → KubeVirtBMC → Kubernetes API → KubeVirt VM，Metal3 一侧完全不知道对面是虚拟机。
- BareMetalHost 的六个状态（registering / inspecting / preparing / available / provisioning / provisioned）在 VM 上同样全部走完，inspection 阶段靠虚拟介质引导 IPA ramdisk 采集硬件信息。
- 最容易踩的三个坑：必须显式钉住 VM 的 `macAddress` 且与 `bootMACAddress` 一致；BMC 地址必须带 `+http`；必须设 `.spec.tls.disableVirtualMediaTLS: true`，否则 CDI 处理不了 Ironic 生成的证书。
- 这套组合的现实价值是 CI 与开发内循环：Metal3、Ironic 的集成测试可以在分钟级起停的 VM 上跑，不必维护一机柜物理服务器。

## 导读

裸金属纳管工具（Metal3、Ironic）与虚拟化（KubeVirt）原本是两条互不相干的路径：前者假设机器上有个真实的 BMC，后者只提供 Kubernetes 原生的虚拟机 API。KubeVirtBMC 做的事情就是在两者之间插一层协议翻译，把 Redfish 请求翻译成对 `VirtualMachine` 资源的 Kubernetes API 调用。本文是一篇可以逐条复现的端到端教程，从安装 cert-manager、KubeVirtBMC、IrSO、BMO 开始，一路走到用 ISO 完成装机并验证状态。真正值得带走的是文末那份「坑位清单」——MAC 地址、HTTP/HTTPS、虚拟介质与网络引导的差别，这几处决定了你第一次尝试是十分钟跑通还是卡一晚上。

---

在[上一篇文章](https://blog.zespre.com/kubevirtbmc-enabling-bare-metal-provisioning-for-kubevirt-virtual-machines/)里，我们介绍了 KubeVirtBMC，展示了它如何为 KubeVirt 虚拟机提供虚拟 BMC 端点，并用裸 IPMI 与 Redfish 命令做了验证。那挺好玩，但 KubeVirtBMC 的真正威力，要等你把它和真实的裸金属装机工具配在一起才会显现。

本文是一个完整的端到端演示：用 [Metal3](https://metal3.io/) 通过 [KubeVirtBMC](https://github.com/kubevirtbmc/kubevirtbmc) 管理和装机 KubeVirt 虚拟机，就像对待物理服务器一样。你可以跟着一步步复现。

## 为什么是 Metal3？

[Metal3](https://metal3.io/)（Metal Kubed）是一个 CNCF 孵化项目，把裸金属主机管理带进 Kubernetes 生态。它在底层借助 [OpenStack Ironic](https://ironicbaremetal.org/) 承担重活：巡检硬件、设置启动设备、把操作系统镜像写进磁盘。

核心抽象是 BareMetalHost 自定义资源。你声明想要什么（BMC 地址、凭据、目标镜像），剩下的交给 Metal3。典型的 BareMetalHost 生命周期如下：

{{< figure src="/images/posts/cncf/1592-metal3-meets-kubevirtbmc-provisioning-kubevirt-vms-like-bare-metal/02-lifecycle.svg"
    caption="BareMetalHost 的状态流转：注册、巡检、准备、可用、装机、已装机。整个过程中 Metal3 只使用标准 Redfish 调用。" >}}

Metal3 期望通过 IPMI 或 Redfish 与 BMC 通信。物理服务器自带这些接口，KubeVirt 虚拟机没有——除非你用 KubeVirtBMC 给它一个。

## 我们要搭什么

下面是演示环境的高层概览：

{{< figure src="/images/posts/cncf/1592-metal3-meets-kubevirtbmc-provisioning-kubevirt-vms-like-bare-metal/01-topology.svg"
    caption="组件拓扑：Metal3（BMO + Ironic）通过 Redfish 访问 KubeVirtBMC 暴露的虚拟 BMC，KubeVirtBMC 再把请求翻译成对 VirtualMachine 的 Kubernetes API 调用。" >}}

所有组件都跑在同一个 Kubernetes 集群里。Metal3 管理那些指向 KubeVirtBMC 所创建虚拟 BMC 端点的 BareMetalHost 资源。当 Metal3 让 Ironic 给主机上电或挂载引导镜像时，Ironic 会向 BMC Pod 发送 Redfish 请求。BMC Pod 把这些请求翻译成 Kubernetes API 调用，去控制 KubeVirt 虚拟机。Metal3 并不知道（也不关心）自己面对的是虚拟机。

## 前置条件

开始之前，请确认你具备：

- 一个支持虚拟化的 Kubernetes 集群（嵌套虚拟化或裸金属）
- 已安装并可正常工作的 KubeVirt
- 一个存储提供方（用于虚拟机磁盘）
- 本地安装了 kubectl、helm 和 kustomize

如果还没有可用集群，可以参考[上一篇文章](https://blog.zespre.com/kubevirtbmc-enabling-bare-metal-provisioning-for-kubevirt-virtual-machines/)用 KubeVirt CI 搭建，或者直接用 [Harvester](https://harvesterhci.io/)。

## 步骤 1：安装 cert-manager

KubeVirtBMC 和 Metal3 的组件都需要 cert-manager 来签发 webhook 证书。

```
helm upgrade --install cert-manager oci://quay.io/jetstack/charts/cert-manager \
    --namespace=cert-manager \
    --create-namespace \
    --set=crds.enabled=true
```

## 步骤 2：安装 KubeVirtBMC

```
helm upgrade --install kubevirtbmc kubevirtbmc \
    --repo=https://charts.kubevirtbmc.io \
    --namespace=kubevirtbmc-system \
    --create-namespace
```

验证：

```
$ kubectl get pods -n kubevirtbmc-system
NAME                                      READY   STATUS    RESTARTS   AGE
kubevirtbmc-controller-manager-xxxxx      1/1     Running   0          30s
```

## 步骤 3：创建一台带 BMC 的 KubeVirt 虚拟机

我们要创建一台模拟裸金属服务器的虚拟机。它需要一块磁盘、一个网络接口，并且应该以关机状态启动，这样 Metal3 才能从零开始管理它的生命周期。

先为虚拟机的根盘创建 PVC：

```
cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: metal3-demo-vm-disk
  namespace: default
spec:
  accessModes:
  - ReadWriteOnce
  resources:
    requests:
      storage: 20Gi
EOF
```

创建 VirtualMachine，用 `runStrategy: Halted` 让它保持关机：

```
cat <<EOF | kubectl apply -f -
apiVersion: kubevirt.io/v1
kind: VirtualMachine
metadata:
  name: metal3-demo-vm
  namespace: default
spec:
  runStrategy: Halted
  template:
    spec:
      domain:
        cpu:
          cores: 4
        memory:
          guest: 8Gi
        devices:
          disks:
          - name: rootdisk
            disk:
              bus: virtio
          - name: cdrom
            cdrom:
              bus: sata
          interfaces:
          - name: default
            macAddress: "02:00:00:00:00:01"
            bridge: {}
        firmware:
          bootloader:
            efi:
              secureBoot: false
      networks:
      - name: default
        pod: {}
      volumes:
      - name: rootdisk
        persistentVolumeClaim:
          claimName: metal3-demo-vm-disk
EOF
```

有几点值得说明：

- `runStrategy: Halted` 让虚拟机保持关机。等 Metal3 准备好时，它会来开机。
- 我们加了一个 `cdrom` 设备，这样 KubeVirtBMC 之后可以通过 Redfish 挂载虚拟介质（ISO 镜像）。
- 我们在接口上显式设置了 `macAddress: "02:00:00:00:00:01"`。这一点很重要，因为 Metal3 要求每个 BareMetalHost 都有 `bootMACAddress`，且必须与机器上真实的网卡一致。在这里把 MAC 钉住，就免去了事后去发现随机生成 MAC 的麻烦。
- 为简单起见我们使用 BIOS 固件（译注：原文这样表述，但上面的示例 YAML 实际用的是 `efi` 引导器并关闭了 `secureBoot`，照抄示例即可）。如果你的装机镜像需要 UEFI，可以切换过去。

> 💡 **译注**：为什么必须钉住 MAC？Ironic 在巡检时要把「BMC 报出来的主机」和「网卡上看到的引导请求」对上是同一台机器，靠的就是 MAC 地址。裸金属上 MAC 是印在网卡上的常量，而 KubeVirt 默认每次创建都会生成随机 MAC——不显式声明，两边就永远对不上。

现在创建 VirtualMachineBMC 及其凭据 Secret：

```
cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: Secret
metadata:
  name: demo-bmc-secret
  namespace: default
stringData:
  username: admin
  password: password
---
apiVersion: bmc.kubevirt.io/v1beta1
kind: VirtualMachineBMC
metadata:
  name: demo-bmc
  namespace: default
spec:
  virtualMachineRef:
    name: metal3-demo-vm
  authSecretRef:
    name: demo-bmc-secret
EOF
```

等待 BMC 就绪，并记下它的 ClusterIP：

```
kubectl wait --for=condition=Ready virtualmachinebmcs demo-bmc 
--timeout=60s
```

```
$ kubectl get virtualmachinebmcs demo-bmc
NAME       VIRTUALMACHINE   SECRET           CLUSTERIP       READY
demo-bmc   metal3-demo-vm   demo-bmc-secret  10.96.xxx.xxx   True
```

记下 Service 名称：

```
$ kubectl get services -l kubevirt.io/virtualmachinebmc-name=demo-bmc
NAME                     TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)          AGE
metal3-demo-vm-virtbmc   ClusterIP   10.96.xxx.xxx   <none>        80/TCP,623/UDP   58s
```

这个 BMC Service 在集群内可以通过 `metal3-demo-vm-virtbmc.default.svc.cluster.local` 访问。

## 步骤 4：安装 Metal3

Metal3 由两个主要组件构成：Bare Metal Operator（BMO）和 Ironic。我们将使用 [Ironic Standalone Operator](https://book.metal3.io/irso/introduction.html)（IrSO）来部署 Ironic，这也是新装环境的推荐做法。

### 安装 Ironic Standalone Operator

从 bleeding-edge 构建安装 IrSO，因为 `ironic.spec.networking.disableHostNetwork` 字段在写作时刚引入不久，尚未进入任何发行版。

```
git clone https://github.com/metal3-io/ironic-standalone-operator.git
cd ironic-standalone-operator
make install deploy

kubectl -n ironic-standalone-operator-system wait --for=condition=Available \
    deploy/ironic-standalone-operator-controller-manager \
    --timeout=120s
```

### 部署 Ironic

我们沿用 [Metal3 quickstart](https://book.metal3.io/quick-start.html) 的模式，用一个 kustomization 同时部署 Ironic 和 BMO。先创建命名空间和所需的 TLS 证书：

```
kubectl create ns baremetal-operator-system
```

Ironic 需要一张 TLS 证书。用 cert-manager 创建自签名证书：

应用 cert-manager 资源

```
cat <<EOF | kubectl apply -f -
apiVersion: cert-manager.io/v1
kind: Issuer
metadata:
  name: selfsigned-issuer
  namespace: baremetal-operator-system
spec:
  selfSigned: {}
---
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: ironic-cacert
  namespace: baremetal-operator-system
spec:
  commonName: ironic-ca
  isCA: true
  issuerRef:
    kind: Issuer
    name: selfsigned-issuer
  secretName: ironic-cacert
---
apiVersion: cert-manager.io/v1
kind: Issuer
metadata:
  name: ca-issuer
  namespace: baremetal-operator-system
spec:
  ca:
    secretName: ironic-cacert
---
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: ironic-cert
  namespace: baremetal-operator-system
spec:
  secretTemplate:
    labels:
      environment.metal3.io/ironic-standalone-operator: "true"
  dnsNames:
  - ironic.baremetal-operator-system.svc
  - ironic.baremetal-operator-system.svc.cluster.local
  issuerRef:
    kind: Issuer
    name: ca-issuer
  secretName: ironic-cert
EOF
```

除了 TLS 证书，还需要一组凭据来保护 API 端点。否则在创建 Ironic 自定义资源时会自动生成随机凭据。为简单起见，我们在这里显式创建：

应用凭据 Secret

```
cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: Secret
metadata:
  labels:
    environment.metal3.io/ironic-standalone-operator: "true"
  name: ironic-credentials
  namespace: baremetal-operator-system
type: kubernetes.io/basic-auth
stringData:
  username: ironic
  password: supersecret
EOF
```

现在创建 Ironic 自定义资源。由于我们采用的是基于虚拟介质的装机方式（不需要 PXE / DHCP），配置可以非常精简：

应用 Ironic 资源

```
cat <<EOF | kubectl apply -f -
apiVersion: ironic.metal3.io/v1alpha1
kind: Ironic
metadata:
  name: ironic
  namespace: baremetal-operator-system
spec:
  apiCredentialsName: ironic-credentials
  networking:
    disableHostNetwork: true
  tls:
    certificateName: ironic-cert
    disableVirtualMediaTLS: true
  version: "37.0"
EOF
```

需要注意的一点是 `.spec.tls.disableVirtualMediaTLS` 必须设为 `true`，因为我们不希望动态生成的镜像被托管在一个受 TLS 保护的 HTTP 服务上。写作时，无论是 KubeVirtBMC，还是它用来准备卷的底层组件 CDI，都无法正确处理 Ironic 创建的证书，也无法跳过证书校验（见 [containerized-data-importer#4166](https://github.com/kubevirt/containerized-data-importer/issues/4166)）。

IrSO 会使用你提供的 API 凭据（或自动生成一份）并创建 Ironic Pod。等待它就绪：

```
kubectl -n baremetal-operator-system wait --for=condition=Ready \
    ironic/ironic \
    --timeout=300s
```

**注意：** 我们在这里不配置 DHCP，也不配置装机网络。本演示依赖 Redfish 虚拟介质：Ironic 通过 Redfish API 挂载引导镜像，而不是走 PXE 引导，因此不需要专用的装机网络。

> 💡 **译注**：虚拟介质与 PXE 的差别决定了整个演示的复杂度。PXE 要求被装机的机器与 Ironic 处于同一个二层网络，还要有 DHCP、TFTP 和一个能跑起来的引导服务器；虚拟介质则是让 BMC 自己把 ISO「插」给机器，等于把引导数据的传递交给了带外管理通道。KubeVirtBMC 正好能把这件事翻译成「给 VM 挂一个 CD-ROM」，所以整条链路可以收进一个集群、不需要任何二层网络配置。

### 安装 Bare Metal Operator

克隆 baremetal-operator 仓库并部署 BMO：

```
git clone https://github.com/metal3-io/baremetal-operator.git
cd baremetal-operator
```

创建一个把 BMO 指向集群内 Ironic 的 kustomization。[Metal3 quickstart](https://book.metal3.io/quick-start.html) 的推荐做法是使用 kustomization overlay：

配置 BMO overlay

```
mkdir -p config/overlays/kubevirtbmc-demo

cat > config/overlays/kubevirtbmc-demo/kustomization.yaml <<EOF
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: baremetal-operator-system
resources:
- ../../default
components:
- ../../components/basic-auth
- ../../components/tls
EOF

# Configure the Ironic connection
cat > config/default/ironic.env <<EOF
DEPLOY_KERNEL_URL=
DEPLOY_RAMDISK_URL=
IRONIC_ENDPOINT=https://ironic.baremetal-operator-system.svc
IRONIC_CACERT_FILE=/opt/metal3/certs/ca/tls.crt
IRONIC_INSECURE=false
EOF
```

部署 BMO：

```
kustomize build config/overlays/kubevirtbmc-demo | kubectl apply -f -

kubectl -n baremetal-operator-system wait --for=condition=Available \
    deploy/baremetal-operator-controller-manager \
    --timeout=120s
```

确认所有 Metal3 组件都在运行：

```
$ kubectl get pods -n baremetal-operator-system
NAME                                                      READY   STATUS    RESTARTS   AGE
baremetal-operator-controller-manager-xxxxx               1/1     Running   0          60s
ironic-service-xxxxx                                      4/4     Running   0          2m
```

## 步骤 5：把虚拟机注册为 BareMetalHost

奇迹发生的地方就在这里。我们创建一个指向 KubeVirtBMC 端点的 BareMetalHost 资源。Metal3 并不知道自己在跟一个虚拟 BMC 对话，它看到的只是一个标准的 Redfish 接口。

```
cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: Secret
metadata:
  name: metal3-demo-vm-bmc-secret
  namespace: default
stringData:
  username: admin
  password: password
---
apiVersion: metal3.io/v1alpha1
kind: BareMetalHost
metadata:
  name: metal3-demo-vm
  namespace: default
spec:
  online: true
  bootMACAddress: "02:00:00:00:00:01"
  bmc:
    address: redfish-virtualmedia+http://metal3-demo-vm-virtbmc.default.svc.cluster.local:80/redfish/v1/Systems/1
    credentialsName: metal3-demo-vm-bmc-secret
    disableCertificateVerification: true
  rootDeviceHints:
    deviceName: /dev/vda
EOF
```

关于 `bmc.address` 字段，有几个重要细节：

- `redfish-virtualmedia` 让 Ironic 使用带虚拟介质支持的 Redfish 驱动（用 ISO 引导而不是 PXE）。全部可用驱动类型见[受支持硬件](https://book.metal3.io/bmo/supported_hardware.html)页面。
- `+http` 显式选择明文 HTTP，因为 BMC Pod 默认不提供 HTTPS。HTTPS 可以通过 Ingress 资源启用，但这里为简单起见使用 HTTP。如果漏掉 `+http` 后缀，Ironic 会默认走 HTTPS，连接就会失败。
- 主机部分 `metal3-demo-vm-virtbmc.default.svc.cluster.local:80` 就是 KubeVirtBMC 创建的那个集群内 Service。
- `/redfish/v1/Systems/1` 是 KubeVirtBMC 暴露的 Redfish system 路径。

注意 `bootMACAddress` 与我们在步骤 3 中钉在 VirtualMachine 接口上的 MAC 地址 `02:00:00:00:00:01` 一致。

观察 BareMetalHost 走完它的生命周期：

```
$ kubectl get bmh metal3-demo-vm -w
NAME             STATE          CONSUMER   ONLINE   ERROR   AGE
metal3-demo-vm   registering                true             5s
metal3-demo-vm   inspecting                 true             30s
metal3-demo-vm   preparing                  true             9m30s
metal3-demo-vm   available                  true             9m31s
```

在 **registering** 阶段，Ironic 通过向 KubeVirtBMC 端点发送 Redfish 请求来校验 BMC 凭据。在 **inspecting** 阶段，Ironic 通过虚拟介质在 VM 上引导 IPA（Ironic Python Agent）ramdisk，采集 CPU、内存、磁盘、网卡等硬件细节。巡检完成后，主机变为 **available**，可以开始装机了。

你可以查看探测到的硬件清单：

```
kubectl get bmh metal3-demo-vm -o 
jsonpath='{.status.hardware}'
```

## 步骤 6：用操作系统镜像装机

现在用实际的 OS 镜像给虚拟机装机。我们采用 live-iso 方式，它让 Ironic 通过虚拟介质从 ISO 镜像引导主机。这个模式是为对接站点专属安装器而设计的——Metal3 只负责把 ISO 引导起来，安装过程交给 ISO 里跑的东西。

```
kubectl patch bmh metal3-demo-vm --type=merge -p '
{
  "spec": {
    "image": {
      "url": "https://releases.ubuntu.com/resolute/ubuntu-26.04-live-server-amd64.iso",
      "format": "live-iso"
    }
  }
}'
```

**注意：** live-iso 格式不需要校验和，Metal3 对 live-iso 镜像[不强制校验](https://book.metal3.io/bmo/live-iso.html)。

如果你更希望直接写磁盘镜像（这才是 Metal3 的典型工作流），改用带校验和的 qcow2 或 raw 镜像：

```
kubectl patch bmh metal3-demo-vm --type=merge -p '
{
 "spec": {
   "image": {
     "url": "https://cloud-images.ubuntu.com/resolute/current/resolute-server-cloudimg-amd64.img",
     "checksum": "https://cloud-images.ubuntu.com/resolute/current/SHA256SUMS",
     "checksumType": "auto",
     "format": "qcow2"
   }
 }
}'
```

观察装机进度：

```
$ kubectl get bmh metal3-demo-vm -w
NAME             STATE          CONSUMER   ONLINE   ERROR   AGE
metal3-demo-vm   provisioning              true             5m
metal3-demo-vm   provisioned               true             12m
```

背后发生的事情是这样的：

{{< figure src="/images/posts/cncf/1592-metal3-meets-kubevirtbmc-provisioning-kubevirt-vms-like-bare-metal/03-provision.svg"
    caption="装机时的调用链：BMO 更新 image 字段，Ironic 组装引导介质，通过 Redfish 让 KubeVirtBMC 挂载虚拟介质，最终由 KubeVirt 把虚拟机开机并进入安装流程。" >}}

整条流程是透明的。Metal3 和 Ironic 使用的都是标准 Redfish 调用。KubeVirtBMC 把它们翻译成针对 VirtualMachine 资源的 Kubernetes API 操作，再由 KubeVirt 负责虚拟机的实际生命周期。

## 步骤 7：验证与清理

检查最终状态：

```
$ kubectl get bmh
NAME             STATE         CONSUMER   ONLINE   ERROR   AGE
metal3-demo-vm   provisioned              true             15m

$ kubectl get vm
NAME             AGE   STATUS    READY
metal3-demo-vm   20m   Running   True
```

要解除装机（擦除主机并放回可用池）：

```
kubectl patch bmh metal3-demo-vm --type=json \
   -p '[{"op": "remove", "path": "/spec/image"}]'
```

清理全部资源：

```
kubectl delete bmh metal3-demo-vm
kubectl delete virtualmachinebmc demo-bmc
kubectl delete secret demo-bmc-secret metal3-demo-vm-bmc-secret
kubectl delete vm metal3-demo-vm
kubectl delete pvc metal3-demo-vm-disk
```

## 坑与提示

在这套环境里折腾时，有几处容易绊倒人：

- **MAC 地址不匹配。** BareMetalHost 里的 `bootMACAddress` 必须与 VM 上真实的接口一致。这就是我们在 VirtualMachine spec 里把它钉成 `02:00:00:00:00:01` 的原因。忘了这一步，KubeVirt 会生成随机 MAC，Ironic 在巡检时就匹配不上主机。
- **HTTP 与 HTTPS。** KubeVirtBMC 默认以明文 HTTP 提供 Redfish 服务。务必在 BMC 地址里用 `redfish-virtualmedia+http://`。没有 `+http` 后缀时 Ironic 默认走 HTTPS，注册阶段就会连接失败。
- **虚拟介质与网络引导。** `redfish-virtualmedia` 驱动通过虚拟介质（挂载 ISO）引导 IPA ramdisk 和装机镜像，这意味着不需要 PXE、不需要 DHCP、也不需要装机网络。如果你用 `redfish` 驱动（不带 `virtualmedia`），就得配好 DHCP 并相应配置 Ironic 的 networking 段（这部分我们留到后续文章讲）。
- **Ironic 的主机网络。** 默认情况下 IrSO 部署的 Ironic 启用了 host networking。Ironic Pod 必须能从 VM 内运行的 IPA ramdisk 访问到。如果所有组件都在同一个集群里，这开箱即用。本文关闭 host networking 纯粹是为了演示，这样可以依赖集群内 DNS 解析 Ironic Service 并把流量路由到对应 Pod。在更复杂的网络拓扑里，你可能需要调整 Ironic 的网络配置。
- **跨集群场景。** 如果 Metal3 与 KubeVirt 跑在不同集群，可以用 Ingress 或 NodePort 把 KubeVirtBMC 的 Service 暴露出去，然后相应更新 BareMetalHost 里的 BMC 地址。

## 为什么这件事重要

这次集成证明 KubeVirtBMC 不是只能手动发 IPMI 命令的玩具。它可以直接接入真实世界里生产级的裸金属装机工作流：

- **裸金属工具的 CI/CD。** Metal3、Ironic 以及类似项目可以用 KubeVirtBMC 在 KubeVirt 虚拟机上跑集成测试，而不必维护一机柜物理服务器。
- **开发者内循环。** 如果你在开发裸金属装机功能，用几秒钟就能起来的 VM 迭代，速度会快得多。
- **培训与演示。** 展示 Metal3 不再需要一柜子服务器，一个装了 KubeVirt 的 Kubernetes 集群就够了。

## 下一步

KubeVirtBMC 项目仍在活跃演进。还有工作在进行中，用于改进 Redfish 兼容性、扩展 BMC 的功能集合。如果你想跟进进度或参与贡献，请前往 [GitHub 仓库](https://github.com/kubevirtbmc/kubevirtbmc)。

如果这篇文章对你有帮助，或者你在尝试时踩了坑，欢迎开 issue 或留言。反馈是开源项目持续下去的动力。

祝装机愉快！

## 总结

- **协议翻译是关键，不是模拟硬件。** KubeVirtBMC 不实现一个假的 IPMI 芯片，而是把 Redfish 请求翻译成 Kubernetes API 调用。这一层薄翻译让裸金属工具链完全不需要改动。
- **虚拟介质把网络复杂度降到了零。** 用 `redfish-virtualmedia` 就不需要 PXE、DHCP 和专用二层装机网络，所有组件都能待在一个 Kubernetes 集群里——这也是这个组合能作为 CI 方案的前提。
- **两处硬性配置不能漏：** BMC 地址的 `+http` 后缀（否则 Ironic 默认 HTTPS）和 `.spec.tls.disableVirtualMediaTLS: true`（否则 CDI 无法处理 Ironic 生成的证书）。
- **身份锚点是 MAC 地址。** `bootMACAddress` 必须与 VirtualMachine spec 中显式钉住的 `macAddress` 一致；这是让「BMC 看到的主机」和「网卡上引导的机器」对上号的唯一凭据。
- **适用边界：** 演示用的是单集群、关闭 host networking 的简化拓扑。跨集群、IPv6 或需要真实二层网络的场景，还需要额外调整 Ironic 的 networking 段，这部分作者留到了后续文章。
