# 如何在 Nutanix Karbon 上让容器与虚拟机并存运行

> 原文标题：How to run containers and VMs side-by-side on Nutanix Karbon
> 原文链接：https://www.cncf.io/blog/2021/10/11/how-to-run-containers-and-vms-side-by-side-on-nutanix-karbon/
> 发布日期：2021-10-11
> 原文作者：Nimal Kunnath（Nutanix Senior Systems Reliability Engineer）

---

## 核心要点

- KubeVirt 通过 Kubernetes 的 Custom Resource Definitions 引入 `VirtualMachineInstance`（VMI）对象，让 VM 像原生对象一样被 `kubectl` 管理，从而不必为 VM 单独维护一套管理平面。
- 在 Karbon 上装 KubeVirt 有两个必改点：把 `useEmulation` 设为 `true`（Karbon worker 节点当时不支持硬件虚拟化），以及把 `virt-handler` DaemonSet 的 `hostPath` 从 `/var/lib/kubelet/pods` 改成 `/var/nutanix/var/lib/kubelet/pods`。
- 镜像导入走 CDI 的 DataVolume：从 Prism Central 的 v3 REST API `images/{uuid}/file` 拉磁盘，凭据放 Secret、证书放 ConfigMap，最终落成 4Gi 的 PVC。
- Prism Central 证书必须带 Subject Alternative Name（SAN），因为底层 Go 库强制要求 SSL 证书使用 SAN；没有 SAN 的证书需要更换，不能绕过。
- VM 的对外访问有两条路：`virtvnc` 提供 NodePort 的 VNC 控制台，或自建 NodePort Service 把 22 端口映射出去做 SSH。
- 容器与 VM 共享同一个 Pod 网络：VM 拿到的是 Pod IP（示例中 `172.20.152.142`），集群内的 Pod 可以直接 ping 通它。

## 导读

这篇文章回答一个很具体的迁移问题：已经在 VMware 或 AHV 上跑着一堆 VM 的组织，切到 Kubernetes 之后，那些暂时重构不了的 VM 该放在哪里。答案是 KubeVirt——把 VM 变成 Kubernetes 的一个自定义资源。作者以 Nutanix Karbon 为例，完整走了一遍「装 KubeVirt → 装 CDI → 从 Prism Central 导入磁盘 → 创建 VMI → 通过 VNC 和 SSH 访问」的流程，并且把 Karbon 环境里两处必须改的配置单独点出来了。读完你能拿到一份可照抄的 YAML 清单，也会明白 VM 与容器在同一个集群里究竟共享了什么、隔离了什么。

---

全世界的组织都在以惊人的速度采用 Kubernetes 与云原生技术。容器已成为应用打包的新常态，而 Kubernetes 站在最前线，大规模地编排并运行容器。应用现代化正日益成为 IT 的头号优先级之一。疫情之后，各行业为快速响应新需求而加速了这一转变。Gartner 指出，[69% 的董事会在 COVID-19 冲击后加速了数字化业务举措](https://www.gartner.com/en/newsroom/press-releases/2020-09-30-gartner-says-sixty-nine-percent-of-boards-of-directors-accelerated-their-digital-business-initiatives-folloing-covid-19-disruptions)。

然而，这种转变说起来容易做起来难。大多数组织在 VM 上投入巨大，也建立了一整套跨生命周期的维护实践。跑在虚拟化计算平台上的遗留应用，必须经过重构或重新平台化，才能利用新的云原生环境。这既耗时，也必须谨慎推进，把对业务的影响降到最低。同时还要保持相同的质量与性能，这是另一个重大挑战。

这时 KubeVirt 登场了。KubeVirt 是一个开源项目，它让 VM 能够被 Kubernetes 与容器一起管理。在「一个应用里包含某个必须跑在 VM 中的服务」这类场景下，这一点尤其有价值。关键在于：VM 借助原生的 Kubernetes 工具被当作一等公民对待。运维人员可以选择只用一个平台，从而减少同时管理两套技术栈、多个管理平面所带来的复杂性。

Nutanix 因其运行虚拟化工作负载的能力，持续被认可为[行业领导者](https://www.nutanix.com/press-releases/2020/nutanix-a-leader-in-gartner-magic-quadrant-for-hyperconverged-infrastructure-software-for-fourth-year)。Nutanix 也通过其托管 Kubernetes 方案 Nutanix Karbon 支持容器化工作负载运行。有了 KubeVirt，客户现在可以在两者之间自由迁移 VM 工作负载，同时继续享受 Nutanix 的[分布式横向扩展存储](https://www.nutanix.com/press-releases/2021/nutanix-recognized-as-a-gartner-peer-insights-customers-choice-vendor-for-distributed-file-systems-and-object-storage)。

Nutanix 最近宣布与 Red Hat 建立战略合作，这在这个方向上更令人期待——Red Hat 提供的 OpenShift Virtualization 正是基于 KubeVirt。OpenShift 进一步以先进的运维和监控能力提升了用户体验。

下面来看看如何用 Nutanix Karbon 运行和管理 VM。

下载随本文提供的示例文件：

```
git clone https://github.com/nkunnath/kubevirt-karbon.git && cd kubevirt-karbon
```

## 安装 KubeVirt

由于 KubeVirt 是 Kubernetes 的虚拟机管理附加组件，集群应当已经用 Nutanix Karbon 部署完成。KubeVirt 的核心机制是通过 [Kubernetes 的 Custom Resource Definitions API](https://kubernetes.io/docs/tasks/access-kubernetes-api/extend-api-custom-resource-definitions/) 新增一个「VM」对象来扩展 Kubernetes。这样 Kubernetes API 就能像管理其他原生对象一样管理 VM。

以下步骤会在集群中安装 KubeVirt。

```
export RELEASE=v0.35.0

kubectl apply -f https://github.com/kubevirt/kubevirt/releases/download/${RELEASE}/kubevirt-operator.yaml         # Deploy the KubeVirt operator

kubectl apply -f https://github.com/kubevirt/kubevirt/releases/download/${RELEASE}/kubevirt-cr.yaml   # Create the KubeVirt CR which triggers the actual installation

kubectl -n kubevirt wait kv kubevirt --for condition=Available --timeout=-1s   # Wait until all KubeVirt components are up
```

默认情况下，KubeVirt 会尝试启用硬件模拟（hardware emulation）。由于 Karbon 的 Kubernetes worker 节点目前不支持硬件虚拟化，我们将使用软件模拟（software emulation）。

启用软件模拟的方式是编辑 KubeVirt CR：

```
kubectl edit -n kubevirt kubevirt kubevirt

```
在 `spec.configuration` 中添加以下片段：
```
    spec:
      configuration:
        developerConfiguration:
          useEmulation: true
```

Karbon 的 hostPath 路径不同——是 `/var/nutanix/var/lib/kubelet/pods`。为了适配这一点，我们要修改 KubeVirt 部署的 DaemonSet，让卷挂载正常工作。由于此时还没有 VM 在运行，直接对这个对象做在线修改即可。

```
kubectl edit daemonsets.apps virt-handler -n kubevirt

```
把 `spec.template.spec.volumes[].hostPath` 从 `/var/lib/kubelet/pods` 改成 `/var/nutanix/var/lib/kubelet/pods`。最终改动如下所示。
```

- name: kubelet-pods-shortened
  hostPath:
    path: /var/nutanix/var/lib/kubelet/pods
    type: ''
- name: kubelet-pods
  hostPath:
    path: /var/nutanix/var/lib/kubelet/pods
    type: ''
```

这会使 `virt-handler` 的 Pod 重启——它们负责处理 VM 操作，把 VM 推到期望状态。

## 安装 CDI

创建虚拟机时，有多种方式提供持久化存储。这里我们使用 Containerized Data Importer（CDI）项目提供的 [DataVolume](https://github.com/kubevirt/containerized-data-importer/blob/main/doc/datavolumes.md)。DataVolume 是一种把虚拟机磁盘从 Web 服务器或容器镜像仓库自动导入到 PVC 的方式。这里我们要从 Nutanix 云导入一份正在运行的 Ubuntu VM 磁盘。

与 KubeVirt 类似，后续步骤会安装 CDI operator 与 Custom Resource。

```
VERSION=$(curl -s https://github.com/kubevirt/containerized-data-importer/releases/latest | grep -o "v[0-9]\.[0-9]*\.[0-9]*")

kubectl create -f https://github.com/kubevirt/containerized-data-importer/releases/download/$VERSION/
cdi-operator.yaml

kubectl create -f https://github.com/kubevirt/containerized-data-importer/releases/download/$VERSION/cdi-cr.yaml
```

我们将把 VM 和磁盘部署在 `vm-objects` 命名空间中。

```
kubectl create namespace vm-objects
```

为了让 DataVolume 能导入到 Kubernetes，我们需要提供 Prism Central 的访问凭据。Prism Central 及其 v3 REST API 端点将是所有外部流量的主要接入点。

用下面的模板创建 Secret，按需修改用户名与密码：

```
cat <<EOF > pc-secret.yaml
apiVersion: v1
kind: Secret
metadata:
  name: pc-access-secret
  namespace: vm-objects
type: Opaque
data:
  accessKeyId: "YWRtaW4="       # Prism Central user name, base64 encoded>
  secretKey: "TnV0YW5peC8xMjM0" # Prism Central password, base64 encoded>
EOF
```

我们还需要为数据导入指定自定义 TLS 证书。另一个要求是 Prism Central 证书必须指定 Subject Alternative Name。这主要是因为底层 Go 库强制要求 SSL 证书使用 SAN。如果你的环境中使用的证书已经包含 SAN 扩展，就需要把该证书添加为 ConfigMap，在访问 PC 时使用（见下文）。

如果证书没有 SAN，请与安全团队协作更换它们。

在下面的演示中，我替换了实验室服务器上的自签名 SSL 证书，把 IP 地址加入 SAN。你可以随意使用该模板并更新字段（`san.cnf`），以符合所在组织的安全最佳实践。

生成新证书的方式如下：

```
openssl req -x509 -nodes -days 3652 -newkey rsa:2048 -keyout pckey.pem -out pccert.pem -config san.cnf
```

用新证书创建 ConfigMap 对象，稍后导入 DataVolume 时会用到：

```
kubectl create configmap pc-config-map -n vm-objects --from-file=pccert.pem
```

同时请确认新证书已上传到 Nutanix Prism Central，且浏览器已反映该变化。该流程的更多细节请见[这里](https://portal.nutanix.com/page/documents/details?targetId=Nutanix-Security-Guide-v6_0:mul-security-ssl-certificate-pc-t.html)。

- 如果替换或修改证书不可行，你可能需要先下载磁盘，再把它[上传到本地系统](https://github.com/kubevirt/containerized-data-importer/blob/main/doc/upload.md)。

现在可以创建卷和 VM 了。

下图把 KubeVirt 与 CDI 这两条安装路径，以及镜像从 Prism Central 到 PVC 的流向串起来：

{{< figure src="/images/posts/cncf/155-how-to-run-containers-and-vms-side-by-side-on-nutanix-karbon/01-architecture.svg" caption="KubeVirt operator 创建 CR 后由 virt-handler 在每个节点上落地 VM 操作；CDI 的 datavolume-controller 则通过 Secret 与 ConfigMap 访问 Prism Central 的 v3 REST API，把磁盘镜像写成 PVC，再由 VMI 以 virtio 挂载。" >}}

## 创建 DataVolume

我们要用 Prism Central 的 REST API v3 拿到所需的磁盘镜像。本次演示已把一份运行中的 Ubuntu VM 磁盘上传为可用镜像。我们可以针对 `v3/images` 端点快速查询镜像列表及其 UUID（运行命令前先安装 jq）：

```
curl -k -s -u admin:<password> -X POST --header "Content-Type: application/json" --header "Accept: application/json" -d '{"kind": "image", "length": 25}' "https://10.63.19.14:9440/api/nutanix/v3/images/list" | python -mjson.tool | jq .'entities[].spec.name' | cat -n
     1 "karbon-ntnx-1.0"
     2 "cirros"
     3 "Bionic Beaver - UEFI---SCSI disk image"
     4 "Bionic Beaver---SCSI disk image"
     5 "Virt IO"
     6 "SQL Server 2014"

curl -k -s -u admin:<password> -X POST --header "Content-Type: application/json" --header "Accept: application/json" -d '{"kind": "image", "length": 25}' "https://10.63.19.14:9440/api/nutanix/v3/images/list" | python -mjson.tool | jq .'entities[].metadata.uuid' | cat -n
     1 "6a43a6f6-3474-493e-ae83-8565f5824725"
     2 "a98e24d4-8502-48df-8fd0-0f9ba78407a0"
     3 "d69dcf69-7117-438e-9745-72529f323815"
     4 "c6987acd-27b8-474b-99e1-0bacf488af59"
     5 "575b94bd-021f-4d77-9406-ffec6f0ab171"
     6 "cdddfdd6-6347-4cb2-9f4f-d5c282e80356"
```

第 4 项就是我们选中的磁盘镜像。现在用下面的配置文件创建 DataVolume：

```
cat <<EOF > bionic-image-dv.yaml
apiVersion: cdi.kubevirt.io/v1beta1
kind: DataVolume
metadata:
  name: bionic-image-dv
  namespace: vm-objects
spec:
  source:
      http:
         url: "https://10.63.19.14:9440/api/nutanix/v3/images/c6987acd-27b8-474b-99e1-0bacf488af59/file" 
         secretRef: "pc-access-secret"     
         certConfigMap: "pc-config-map"    
  pvc:
    storageClassName: virtual-machine-sc
    accessModes:
      - ReadWriteOnce
    resources:
      requests:
        storage: "4Gi"
EOF
```

确认 DataVolume 与对应的 PVC 创建成功。视源磁盘大小与网络带宽不同，这可能需要几分钟：

```
kubectl get datavolumes -n vm-objects                                                                   
NAME              PHASE              PROGRESS   RESTARTS   AGE
bionic-image-dv   ImportInProgress   N/A        1          48s
```

```
kubectl describe datavolumes -n vm-objects bionic-image-dv
.
.
Events:
  Type    Reason            Age                   From                   Message
  ----    ------            ----                  ----                   -------
  Normal  Pending           3m1s                  datavolume-controller  PVC bionic-image-dv Pending
  Normal  Bound             2m57s                 datavolume-controller  PVC bionic-image-dv Bound
  Normal  ImportScheduled   2m1s (x2 over 2m57s)  datavolume-controller  Import into bionic-image-dv scheduled
  Normal  ImportInProgress  118s (x2 over 2m37s)  datavolume-controller  Import into bionic-image-dv in progress
  Normal  ImportSucceeded   81s                   datavolume-controller  Successfully imported into PVC bionic-image-dv
```

```
kubectl get pvc -n vm-objects                                                                                
NAME              STATUS   VOLUME                                     CAPACITY   ACCESS MODES   STORAGECLASS         AGE
bionic-image-dv   Bound    pvc-55f3d5fb-ff5d-426c-9cc8-c000b3079f0a   4Gi        RWO            virtual-machine-sc   3m23s
```

磁盘导入成功后，就可以继续创建 VM 了。

## 创建 VM

按需修改 cloud-init 配置中的密码/SSH 密钥。同时注意 worker 节点要有足够的 CPU/内存来分配所请求的资源。

```
cat <<EOF > bionic-image-vm.yaml
apiVersion: kubevirt.io/v1alpha3
kind: VirtualMachineInstance
metadata:
  labels:
    kubevirt.io/vm: bionic-image-vm
  name: bionic-image-vm
  namespace: vm-objects
spec:
  domain:
    cpu:
      cores: 2
    devices:
      disks:
      - disk:
          bus: virtio
        name: datavolumedisk1
      - disk:
          bus: virtio
        name: cloudinitdisk
      interfaces:
      - name: default
        bridge: {}
    resources:
      requests:
        memory: 2048M
  networks:
  - name: default
    pod: {}
  volumes:
  - dataVolume:
      name: bionic-image-dv
    name: datavolumedisk1
  - cloudInitNoCloud:
      userData: |-
        #cloud-config
        password: nutanix/4u
        ssh_pwauth: True
        chpasswd: { expire: False }
    name: cloudinitdisk
EOF
```

确认 VM 实例已创建：

```
kubectl get virtualmachineinstance -n vm-objects                                                           
NAME              AGE   PHASE     IP              NODENAME
bionic-image-vm   48s   Running   172.20.152.142   karbon-nk-krbn-kubevirt-107bb6-k8s-worker-0
```

你也可以直接在 VM spec 中定义 DataVolume spec。参考 UEFI 启用 VM 的示例并随意修改：

```
kubectl create -f vm/uefi-vm.yaml
```

## 访问 VM

VM 已经在 Kubernetes 中运行，我们需要一种方式访问它。KubeVirt 提供了一个用于 VNC 访问的 websocket API。用下面一条命令部署：

```
kubectl create -f vnc/vnc.yaml
```

```
# Get the NodePort of virtvnc service
kubectl get service -n kubevirt virtvnc                                                                    
NAME      TYPE       CLUSTER-IP       EXTERNAL-IP   PORT(S)          AGE
virtvnc   NodePort   172.19.48.180   <none>        8001:30952/TCP   3m2s
```

要访问 VNC 控制台，浏览到 `http://NODE_IP:VNC_NODE_PORT`。查询参数 namespace 可用于按命名空间过滤 VM：

你也可以通过创建 NodePort Service，从集群外部访问 VM：

```
cat <<EOF > bionic-svc.yaml
apiVersion: v1
kind: Service
metadata:
  name: bionic-vm-ssh
  namespace: vm-objects
spec:
  ports:
  - name: bionic-vm-ssh
    nodePort: 30120
    protocol: TCP
    port: 22
    targetPort: 22
  selector:
    kubevirt.io/vm: bionic-image-vm
  type: NodePort
EOF
```

使用上一步创建的 NodePort 连接 VM。

之前在 VM 内创建的演示文件仍然留在文件系统中。我们还可以通过向集群外 ping www.nutanix.com 来验证网络。

```
ssh ubuntu@10.63.19.28 -p 30120    
                                                                                               
The authenticity of host '[10.63.19.28]:30120 ([10.63.19.28]:30120)' can't be established.
ECDSA key fingerprint is SHA256:p9cz7RBCymP8A5RS0Yq5xOS+zGUY9Qf3eOW9Yerzo3g.
Are you sure you want to continue connecting (yes/no/[fingerprint])? yes
Warning: Permanently added '[10.63.19.28]:30120' (ECDSA) to the list of known hosts.
ubuntu@10.63.19.28's password: 
Welcome to Ubuntu 18.04.5 LTS (GNU/Linux 4.15.0-154-generic x86_64)
.
.
.
ubuntu@bionic-image-vm:~$
ubuntu@bionic-image-vm:~$ ls -lh *
-rw-rw-r-- 1 ubuntu ubuntu 500M Sep  4 14:58 demofile.img

demo-dir:
total 301M
-rw-rw-r-- 1 ubuntu ubuntu 300M Sep  4 14:58 another-demofile.img
ubuntu@bionic-image-vm:~$ 

ubuntu@bionic-image-vm:~$ ifconfig
enp1s0: flags=4163<UP,BROADCAST,RUNNING,MULTICAST>  mtu 1440
        inet 172.20.152.142  netmask 255.255.255.255  broadcast 0.0.0.0
        inet6 fe80::bc63:cdff:fe42:81c3  prefixlen 64  scopeid 0x20<link>
        ether be:63:cd:42:81:c3  txqueuelen 1000  (Ethernet)
        RX packets 11139  bytes 22950392 (22.9 MB)
        RX errors 0  dropped 0  overruns 0  frame 0
        TX packets 1524  bytes 112378 (112.3 KB)
        TX errors 0  dropped 0  overruns 0  carrier 0  collisions 0

lo: flags=73<UP,LOOPBACK,RUNNING>  mtu 65536
        inet 127.0.0.1  netmask 255.0.0.0
        inet6 ::1  prefixlen 128  scopeid 0x10<host>
        loop  txqueuelen 1000  (Local Loopback)
        RX packets 202  bytes 15746 (15.7 KB)
        RX errors 0  dropped 0  overruns 0  frame 0
        TX packets 202  bytes 15746 (15.7 KB)
        TX errors 0  dropped 0  overruns 0  carrier 0  collisions 0

ubuntu@bionic-image-vm:~$ ping www.nutanix.com
PING e9966.g.akamaiedge.net (23.196.2.132) 56(84) bytes of data.
64 bytes from a23-196-2-132.deploy.static.akamaitechnologies.com (23.196.2.132): icmp_seq=1 ttl=57 time=60.2 ms
64 bytes from a23-196-2-132.deploy.static.akamaitechnologies.com (23.196.2.132): icmp_seq=2 ttl=57 time=58.1 ms
64 bytes from a23-196-2-132.deploy.static.akamaitechnologies.com (23.196.2.132): icmp_seq=3 ttl=57 time=58.2 ms
64 bytes from a23-196-2-132.deploy.static.akamaitechnologies.com (23.196.2.132): icmp_seq=4 ttl=57 time=58.2 ms

^C--- e9966.g.akamaiedge.net ping statistics ---
```

此外，我们还可以验证集群内另一个 Pod 能否访问该 VM：

```
kubectl get pods -o wide                                                                                                     
NAME     READY   STATUS    RESTARTS   AGE   IP             NODE                                         NOMINATED NODE   READINESS GATES
centos   1/1     Running   0          125s   172.20.72.199   karbon-nk-krbn-kubevirt-107bb6-k8s-worker-1   <none>           <none>

kubectl exec -it centos -- /bin/ping 172.20.152.142                                                                            
PING 172.20.152.142 (172.20.152.142) 56(84) bytes of data.
64 bytes from 172.20.152.142: icmp_seq=1 ttl=62 time=3.38 ms
64 bytes from 172.20.152.142: icmp_seq=2 ttl=62 time=1.11 ms
64 bytes from 172.20.152.142: icmp_seq=3 ttl=62 time=1.05 ms
```

如果你想与 VM 进行更高级的交互，建议安装 [virtctl](https://kubevirt.io/user-guide/operations/virtctl_client_tool/) 工具。

## 结语

走向容器与微服务架构是不可避免的。随着混合云与多云环境被更广泛采用，IT 领导者必须确保现代应用所要求的弹性、可扩展性与灵活性。有了 KubeVirt，用户就有了一条通往应用现代化的即时路径。它提供了组织所需的宝贵时间，把现有应用重新设计为云原生部署。借助 Karbon 做 Kubernetes 管理，Nutanix 用户可以充满信心地开启这段旅程，还省去了学习一个额外管理工具的成本。随着 Red Hat OpenShift 与 Nutanix AHV 的互操作性不断演进，我们很可能会在这个领域看到更多进展。

## 总结

- **KubeVirt 带来的是「同一控制面」，不是「同一运行时」**：VM 变成一个 CRD，用 `kubectl` 管理，调度、网络、存储都复用 Kubernetes 的机制；但 VM 内部仍是完整操作系统，内核、驱动、cloud-init 都是另一套东西。别把它当成「更重的容器」。
- **Karbon 上的两处环境适配是硬要求**：`useEmulation: true` 因为 worker 节点没有硬件虚拟化能力，性能会明显低于 KVM 加速；`virt-handler` 的 hostPath 必须跟随 Karbon 的 kubelet 路径改到 `/var/nutanix/...`，否则卷挂载失败、VM 起不来。
- **证书 SAN 不是可选项**：Prism Central 证书缺 SAN 时，CDI 的导入会失败，因为底层 Go TLS 实现强制校验 SAN。这条依赖藏在工具链里，最容易在「证书明明是有效的」情况下浪费时间。
- **DataVolume 是「导入」而非「挂载」**：磁盘从 Prism Central 拉下来后写成 PVC，之后与源端解耦。这意味着源镜像更新不会自动同步，重新导入需要新建 DataVolume；同时 4Gi 的 PVC 只是示例值，要按实际磁盘大小预留。
- **访问方式决定暴露面**：`virtvnc` 的 NodePort 把 VNC 控制台暴露在节点 IP 上，SSH 的 NodePort 直接把 22 端口映射出去——两者都是集群级暴露，生产环境应叠加 NetworkPolicy 或改走 Ingress/Bastion。

> 💡 **译注**：为什么 VM 在这种架构下能直接拿到 Pod IP？因为 KubeVirt 的 VMI 本质是一个由 `virt-launcher` 承载的 Pod，VM 的网卡通过 bridge 绑定到该 Pod 的 network namespace，所以 `pod: {}` 网络模式下 VM 用的就是 Pod 网络。这也解释了 `mtu 1440`——它继承自集群 CNI 的 overlay 开销，而不是 VM 镜像里的默认值。理解这一点，排查 MTU 相关问题时才不会往 VM 内部找原因。
