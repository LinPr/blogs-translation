# 用 KubeVirt 优化 VM 生态的建设

> 原文标题：Optimizing the construction of the VM ecosystem with KubeVirt
> 原文链接：https://www.cncf.io/blog/2024/01/08/optimizing-the-construction-of-the-vm-ecosystem-with-kubevirt/
> 发布日期：2024-01-08

---

## 核心要点

- 生产化之前的坑集中在三处基础组件：kubelet 的 10255 只读端口在 Kubernetes 1.26+ 默认不再开放、ServiceAccount token 自 1.21 起有了有效期、controller-manager 与 scheduler 分别改用 10257 / 10259 安全端口。
- containerd 需要显式配置私有仓库（`config_path = "/etc/containerd/certs.d"`）与 `SystemdCgroup = true`，并在 KubeletConfiguration 里同步把 `cgroupDriver` 改成 `systemd`。
- 一个社区 issue：containerd 从 v1.6.21 升到 v1.6.22 后，若 `/etc` 是只读的，systemd 服务起不来，也不会发 `READY=1` 通知。
- VM 镜像走容器仓库（containerDisk）路线：qcow2 打进镜像的 `/disk/` 目录，VM 启动时由 Pod 中 `container-disk` 容器通过 `disk_0.sock` 把磁盘交给 virt-launcher。
- hostdisk 官方只支持 raw 格式、扩容只能走 PVC；作者做了 qcow2 与在线扩容的改造，但迁移仍选择基于 rsync 的冷迁移，而非 live migration。
- 扩容策略上刻意保留「静态扩容」：当前版本虽已支持 CPU 热插拔，但 VM 是临时性负载，资源不足时连启动都过不去，静态扩容更好排查。

## 导读

这是一篇 KubeVirt 生产落地前的踩坑记录，与作者的上一篇《迁移 VM 集群到 KubeVirt 1.0 的最佳实践》构成上下篇。基础选型是 AlmaLinux + Kubernetes 1.28 + cgroup v2，但真正卡住上线的不是 KubeVirt 本身，而是 Kubernetes 与 containerd 之间那些「默认值已经变了」的细节。文章按 Kubernetes、containerd、KubeVirt 三层把问题拆开，再讲存储方案（containerDisk 与 hostdisk）和功能扩展（静态扩容、qcow2、冷迁移）。如果你正准备把虚拟机负载搬进 Kubernetes，这里的每一条都对应一个会在上线前夜冒出来的具体错误。

---

## 最新进展

KubeVirt 把 QEMU 与 libvirt 这一层可信虚拟化做了容器化，从而可以把 VM 当作标准的 Kubernetes 资源来管理。这条路让虚拟机管理更灵活、更可扩展、也更贴近当代的运维方式。但随着项目推进，我们发现了若干误解、配置错误，以及可以增强 KubeVirt 功能的机会，尤其是在 Kubernetes 1.28 + containerd 这个组合下。细节如下。

#### *Kubernetes*

**kubelet 只读端口**

出于安全考虑，我们对 Pod 与容器可能遭受的恶意攻击做了缓解。具体来说，对于运行 Kubernetes 1.26 及更高版本的集群，我们不再默认开放 kubelet 那个不安全的只读端口 10255，改由 kubelet 使用需要认证的 10250 端口。

**ServiceAccount token 过期**

为了提升数据安全，Kubernetes 1.21 默认启用了 [BoundServiceAccountTokenVolume](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.21.md#api-change-6) 特性。该特性规定了 ServiceAccount token 的有效期，会在过期前自动续期，并在关联 Pod 被删除后让 token 失效。如果使用 client-go 11.0.0 及以上，或 0.15.0 及以上的版本，kubelet 会自动从磁盘重新加载 ServiceAccount token，以配合续期。

> 💡 **译注**：为什么这一点在 VM 场景里格外要紧？因为 KubeVirt 的 `virt-handler`、`virt-controller` 这些组件都是常驻的 Informer 型客户端，token 一旦有了硬性有效期，「启动时读一次就一直用」的老代码会在若干小时后突然 401。这也是文章后面强调 client-go 版本要跟上、以及不要再用 10255 这种免认证端口的原因——它们属于同一类「默认值变了但代码没变」的问题。

**加固 controller-manager 与 scheduler 的 metrics**

kube-controller-manager 现在默认在 10257 端口提供安全服务（可通过 `--secure-port` 配置）。委托式认证与授权使用与聚合 API server 相同的参数来配置。如果不做配置，安全端口只允许访问 `/healthz`。（#64149，@sttts）感谢 SIG API Machinery、SIG Auth、SIG Cloud Provider、SIG Scheduling 和 SIG Testing。

kube-scheduler 增加了安全端口 10259（默认启用），并废弃了旧的不安全端口 10251。在没有额外参数的情况下，启动时会在内存中生成自签名证书。（#69663，@sttts）

#### *containerd*

**私有仓库**

修改 `config.toml`（通常位于 `/etc/containerd/config.toml`），如下所示：

```toml
version = 2

[plugins."io.containerd.grpc.v1.cri".registry]
  config_path = "/etc/containerd/certs.d"
```

在 containerd 的 registry 配置中，「registry host namespace」指的是由镜像仓库主机名或 IP 地址（可带端口标识）所指定的 `hosts.toml` 文件路径。提交镜像拉取请求时，典型格式如下：

```plaintext
pull [registry_host_name|IP address][:port][/v2][/org_path]<image_name>[:tag|@DIGEST]
```

registry host namespace 部分就是 `[registry_host_name|IP address][:port]`。以 docker.io 为例，目录结构是这样的：

```plaintext
$ tree /etc/containerd/certs.d
/etc/containerd/certs.d
└── docker.io
    └── hosts.toml
```

如果没有其他 namespace 匹配，你还可以用 `_default` 这个 registry host namespace 作为兜底。

**systemd cgroup**

containerd 与 Kubernetes 默认使用旧的 cgroupfs 驱动来管理 cgroup，但在基于 systemd 的主机上，建议改用 systemd 驱动，以遵守 cgroup 的[「单写者」（single-writer）规则](https://systemd.io/CGROUP_DELEGATION/)。

要让 containerd 使用 systemd 驱动，在 `/etc/containerd/config.toml` 中加入以下选项：

```toml
version = 2
[plugins."io.containerd.grpc.v1.cri".containerd.runtimes.runc.options]
  SystemdCgroup = true
```

除配置 containerd 之外，还需要把 KubeletConfiguration 的 cgroup 驱动设为 `systemd`。KubeletConfiguration 通常位于 `/var/lib/kubelet/config.yaml`：

```yaml
kind: KubeletConfiguration
apiVersion: kubelet.config.k8s.io/v1beta1
cgroupDriver: "systemd"
```

> 💡 **译注**：为什么「单写者」规则值得单独强调？cgroup v2 把整棵层级树的写入权交给唯一的 manager，两套驱动（cgroupfs 与 systemd）同时写同一棵子树时，会出现某个进程被 systemd 挪走、而 kubelet 仍以为它还在原位置的情况——表现为容器莫名被杀或资源统计错乱。所以 containerd 与 kubelet 的 cgroup 驱动必须成对设置，改一个不改另一个等于什么都没改。

**[社区 issue] `/etc` 为只读时 containerd 启动挂起**

我们观察到，把 containerd 从 v1.6.21 升级到 v1.6.22 之后，systemd 服务无法成功启动。调试时进一步查看发现，containerd 没有完成初始化（缺少 `containerd successfully booted in …` 这条消息），也没有向 sd 通知发送 `READY=1` 事件。

**从 Docker 迁移到 containerd**

你需要把 KubeletConfiguration 里的容器运行时端点配置为 containerd。KubeletConfiguration 通常位于 `/var/lib/kubelet/config.yaml`：

```yaml
kind: KubeletConfiguration
apiVersion: kubelet.config.k8s.io/v1beta1
containerRuntimeEndpoint: "unix:///run/containerd/containerd.sock"
```

由于 `/var/lib/docker` 挂载在另一块磁盘上，切换到 containerd 时需要先进入 containerd 的根目录。

#### *KubeVirt*

**containerDisk 的数据持久化**

containerDisk 特性提供了在容器镜像仓库中存储与分发 VM 磁盘的能力。containerDisk 可以在 VirtualMachineInstance spec 的 disks 段里分配给 VM。containerDisk 是临时性（ephemeral）存储设备，可以分配给任意数量的活跃 VirtualMachineInstance。我们可以通过增量备份把数据持久化到本地。

**hostdisk 支持 qcow2 格式，并支持 hostpath 容量扩容**

### 存储方案

#### *VM 镜像存储方案*

在 KubeVirt 中，原始的虚拟机镜像文件被放到 Docker 基础镜像的 `/disk` 路径里，然后推送到镜像仓库，供创建虚拟机时使用。

示例：我们可以把一个本地的 VirtualMachineInstance 磁盘注入容器镜像。

```bash
cat << END > Dockerfile
FROM scratch
ADD --chown=107:107 almalinux.qcow2 /disk/
END

docker build -t kubevirt/alamlinux:latest .
```

启动虚拟机时会创建一个 VirtualMachineInstance（VMI）这个自定义资源（CRD），其中记录了指定的虚拟机镜像名。VMI 创建之后，virt-controller 会为它生成对应的 virt-launcher Pod。这个 Pod 由三个容器组成：承载 virt-launcher 计算进程的 compute 容器、负责管理虚拟机镜像存储的 container-disk 容器，以及 guest-console-log 容器。container-disk 容器的 `imageName` 与 VMI 中记录的虚拟机镜像名一致。virt-launcher Pod 创建完成后，kubelet 拉取 container-disk 镜像并启动 container-disk 容器。启动过程中，container-disk 会持续监控 `--copy-path` 下的 `disk_0.sock` 文件，该 sock 文件通过 hostPath 映射到宿主机的 `/var/run/kubevirt/container-disk/{vmi-uuid}/` 路径。

下图是从构建到 Pod 启动的完整链路：

{{< figure src="/images/posts/cncf/664-optimizing-the-construction-of-the-vm-ecosystem-with-kubevirt/01-image-path.svg"
    caption="containerDisk 路线：qcow2 在构建期进入镜像层，VM 启动时由 virt-controller 渲染出的 Pod 里的 container-disk 容器把磁盘交给 QEMU。" >}}

为便于在创建虚拟机时获取必要信息，virt-handler Pod 使用了 HostPid，从而能在 virt-handler 容器内看到宿主机的 pid 与挂载信息。创建虚拟机时，virt-handler 通过 VMI 的 `disk_0.sock` 文件定位 container-disk 进程的 pid，再用 `/proc/{pid}/mountinfo` 确定 container-disk 容器根磁盘的磁盘编号。随后，把 container-disk 根磁盘的编号与宿主机的挂载信息对照，定位到 container-disk 根磁盘的物理位置。最后，它拼出虚拟机镜像文件的路径（`/disk/disk.qcow2`），拿到原始虚拟机镜像在宿主机上的真实存储位置（`sourceFile`），并把 `sourceFile` 挂到 `targetFile`，作为创建虚拟机时的 `backingFile` 使用。

{{< figure src="/images/posts/cncf/664-optimizing-the-construction-of-the-vm-ecosystem-with-kubevirt/02-pod-containers.svg"
    caption="virt-launcher Pod 的三容器结构：compute 跑 QEMU，container-disk 通过 hostPath 暴露的 sock 提供磁盘，guest-console-log 负责串口日志。" >}}

#### *Host Disk 存储*

hostDisk 卷类型提供了在节点某处创建或使用磁盘镜像的能力。它的工作方式类似 Kubernetes 里的 hostPath，有两种使用类型：

- `DiskOrCreate`：如果指定位置不存在磁盘镜像，就创建一个
- `Disk`：指定位置必须已存在磁盘镜像

需要启用 HostDisk feature gate。

目前 hostdisk 特性有一些限制：hostdisk 的扩容只支持通过 PersistentVolumeClaim（PVC）的方式进行，并且磁盘格式仅限于 raw 文件。

这些细节会在「功能扩展」一节展开。

## 功能扩展

### 支持 VM 静态扩容

当 CPU/Mem 磁盘停机并扩容时，CPU/Mem 也提供了同步接口。CPU hotplug 特性在 KubeVirt v1.0 引入，使得可以在 VM 运行时增删虚拟 CPU；虽然当前版本已支持在线扩容，我们仍然选择静态扩容，主要是因为 VM 的临时性——这里的难点在于，资源不足时 VM 根本起不来。

#### *hostdisk 支持 qcow2 与在线扩容*

当前的 hostdisk 存在一些限制：扩容只支持通过 PVC 的方式进行，磁盘格式仅限 raw。为了实现该特性，我们对所有组件都做了小幅调整。

#### *冷迁移*

我们不采用 live migration，因为它在我们的具体场景下复杂度高、限制也不少。取而代之的是：数据本地持久化、VM 固定调度，然后用 `rsync` 命令做冷迁移。

#### *其他*

除上述增强功能之外，我们还为虚拟机集成了 host disk 的静态与动态增删支持、密码重置能力、物理机磁盘直通，并响应了各类用户需求，以提供更通用、更完整的使用体验。

## 结论

KubeVirt 简化了在 Kubernetes 上运行虚拟机这件事，让它和管容器一样简单，为虚拟机管理提供了一条云原生路径。KubeVirt 解决了虚拟机与容器统一管理的难题，有效发挥了两者的优势。但在实践中，这条路还很长。

<https://github.com/k8snetworkplumbingwg/multus-cni/issues/1132>

<https://segmentfault.com/a/1190000040926384/en>

<https://www.alibabacloud.com/help/en/ack/product-overview/solution-to-serviceaccount-token-expiration-after-upgrading-122-version>

<https://github.com/containerd/containerd/issues/9139>

<https://github.com/containerd/containerd/blob/main/docs/cri/config.md>

<https://www.cncf.io/blog/2023/09/22/best-practices-for-transitioning-vm-clusters-to-kubevirt-1-0/>

<https://kubevirt.io/user-guide/virtual_machines/disks_and_volumes/#hostdisk>

---

## 总结

- **先查默认值再查代码。** 文中大部分故障不是 bug，而是 Kubernetes 1.21 / 1.26 之后默认值变了：10255 关闭、token 有有效期、metrics 端口换成 10257/10259。升级基础版本时，这类变更必须逐条对照。
- **cgroup 驱动要成对改。** containerd 的 `SystemdCgroup = true` 与 kubelet 的 `cgroupDriver: "systemd"` 缺一不可，否则违反单写者规则，表现为资源统计错乱与容器异常退出。
- **containerDisk 的代价是「不可变」。** 镜像层里的 qcow2 天然只读，所以它是临时存储，持久化要靠增量备份；需要真正可写的磁盘时，走 PVC 或改造后的 hostdisk。
- **hostdisk 是能力缺口，不是现成方案。** 官方只支持 raw 格式、扩容只能走 PVC，作者是自己改组件才拿到 qcow2 与在线扩容——采用前先确认你能承担这份维护成本。
- **选择冷迁移是取舍而非退让。** 数据本地持久化 + 固定调度 + `rsync` 换来的是可预期的失败模式；live migration 在存储与网络条件不满足时，复杂度远大于收益。
- 一句话：KubeVirt 把 VM 变成 Kubernetes 资源，但「像管容器一样管 VM」的前提，是你先把 Kubernetes 与 containerd 那层的默认行为摸清楚。
