# 非 root 容器与设备

> 原文标题：Non-root Containers And Devices
> 原文链接：https://kubernetes.io/blog/2021/11/09/non-root-containers-and-devices/
> 发布日期：2021-11-09
> 原文作者：Mikko Ylinen (Intel)

---

## 核心要点

- 问题根因：Pod 的 `securityContext` 设置了 `runAsUser`/`runAsGroup`，但 OCI `config.json` 里设备节点的 `uid`/`gid` 是**从宿主原样复制**的，容器进程不属于宿主那个组，于是非 root 用户拿不到设备权限。
- 手动把设备 gid 写进 `supplementalGroups` 不可行：同一个设备在 **Fedora 33 是 gid 39/997，Ubuntu 20.04 是 gid 44/133**，硬编码会随节点发行版漂移。
- 最终方案是**复用 `runAsUser`/`runAsGroup` 作为设备节点的 `uid`/`gid`**：`runc` 在容器 namespace 内 `mknod(2)` 创建设备后，用 `chmod(2)` 把属主改成它们。
- 该行为通过 `device_ownership_from_security_context` 开关显式启用，**默认 `false`**，避免已有部署被静默改变。
- 落地版本：**CRI-O v1.22 已提供，containerd v1.6 排队中**；rootless 模式与非 `runc` 的 OCI runtime 尚不支持。
- 验证效果可见：非 root 的 DPDK Pod 中，`/dev/vfio/*` 设备节点属主变为 `1000 2000`，HugePages 目录由 `fsGroup` 给出可写权限。

## 导读

安全基线要求容器以非 root 运行，而 GPU、QAT、DPDK 这类加速器又要求进程能打开设备节点——这两件事在 Linux 上一直打架。这篇文章把冲突点定位到 OCI `config.json` 中设备条目的 `uid`/`gid`：运行时默认从宿主复制，而容器的非 root 用户根本不属于那个宿主组。作者梳理了被否决的几个方案（手工 `supplementalGroups`、device plugin 注解），说明了最终「复用 `runAsUser`/`runAsGroup`」的取舍，并给出在 containerd 与 CRI-O 上开启开关、用 DPDK Pod 实测的完整步骤。

---

Pod `securityContext` 中与用户/组 ID 相关的安全设置，在用户想在 Linux 上部署使用加速器设备（通过 [Kubernetes Device Plugins](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/)）的容器时会引发问题。本文讨论这个问题，并介绍到目前为止为它做的工作。这不是一篇讲[这个 k/k issue](https://github.com/kubernetes/kubernetes/issues/92211) 如何被修好的长篇故事。

相反，本文旨在提升大家对这个问题以及重要设备用例的关注。之所以需要这样做，是因为 Kubernetes 正在推进相关新特性，例如对 user namespace 的支持。

## 非 root 容器为何用不了设备，以及这事为什么重要

在 Kubernetes 中运行容器的关键安全原则之一是**最小权限原则**。Pod/容器的 `securityContext` 指定了为实现这一点要设置的配置项，例如 Linux capabilities、MAC 策略，以及用户/组 ID 取值。

此外，集群管理员还能借助 [PodSecurityPolicy](https://kubernetes.io/docs/concepts/security/pod-security-policy/)（已废弃）或 [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/)（alpha）这类工具，对部署到集群中的 Pod 强制实施期望的安全设置。这些设置可能要求容器必须 `runAsNonRoot`，或者禁止以 root 的组 ID 出现在 `runAsGroup` 或 `supplementalGroups` 中。

在 Kubernetes 中，kubelet 构建要提供给容器的 [`Device`](https://pkg.go.dev/k8s.io/cri-api@v0.22.1/pkg/apis/runtime/v1#Device) 资源列表（依据来自 Device Plugins 的输入），并把该列表包含在发给 CRI 容器运行时的 CreateContainer CRI 消息里。每个 `Device` 携带的信息很少：宿主/容器设备路径，以及期望的 devices cgroup 权限。

[OCI Runtime Spec for Linux Container Configuration](https://github.com/opencontainers/runtime-spec/blob/master/config-linux.md) 要求，除 devices cgroup 字段外，还必须提供关于设备的更详细信息：

```
{
        "type": "<string>",
        "path": "<string>",
        "major": <int64>,
        "minor": <int64>,
        "fileMode": <uint32>,
        "uid": <uint32>,
        "gid": <uint32>
},
```

CRI 容器运行时（containerd、CRI-O）负责从宿主为每个 `Device` 获取这些信息。默认情况下，运行时直接复制宿主设备的用户 ID 与组 ID：

- `uid` (uint32, OPTIONAL) - 容器 namespace 内设备属主的 id。
- `gid` (uint32, OPTIONAL) - 容器 namespace 内设备所属组的 id。

类似地，运行时基于 CRI 字段准备 `config.json` 中其他必需段落，其中包括 `securityContext` 里定义的 `runAsUser`/`runAsGroup`，它们通过以下字段成为 POSIX 平台 user 结构的一部分：

- `uid` (int, REQUIRED) 指定容器 namespace 内的用户 ID。
- `gid` (int, REQUIRED) 指定容器 namespace 内的组 ID。
- `additionalGids` (array of ints, OPTIONAL) 指定要加到进程上的、容器 namespace 内的附加组 ID。

然而，当同时做到「添加了设备」和「通过 `runAsUser`/`runAsGroup` 设置了非 root 的 uid/gid」时，生成的 `config.json` 就会触发问题：容器内的用户进程没有权限使用该设备，即使它的组 id（gid，从宿主复制而来）对非 root 组是可访问的。原因是容器用户并不属于那个宿主组（例如没有通过 `additionalGids` 加入）。

以非 root 用户运行使用设备的应用是正常且被期望可以工作的，只有这样才能满足安全原则。因此，我们考虑了几种替代方案，想用 PodSec/CRI/OCI 今天已经支持的能力把这个缺口补上。

下图是设备权限落地的完整链路，问题就出在「补齐设备 uid/gid」这一步：

![CRI 只传设备路径与 cgroup 权限，设备节点的 uid/gid 由容器运行时补齐后再写进 OCI config.json，由 runc 落到容器 namespace。](/images/posts/kubernetes/406-non-root-containers-and-devices/01-device-ownership.svg)

## 问题是怎么解决的？

从上面的问题定义你可能已经注意到，至少存在一种绕过办法：手工把设备的 gid 加到 `supplementalGroups`，或者只有一个设备时，把 `runAsGroup` 设成该设备的组 id。但这很成问题，因为设备的 gid 可能随集群中节点的发行版/版本而不同。例如对于 GPU，不同发行版与版本下，下面这些命令会返回不同的 gid：

Fedora 33：

```
$ ls -l /dev/dri/
total 0
drwxr-xr-x. 2 root root         80 19.10. 10:21 by-path
crw-rw----+ 1 root video  226,   0 19.10. 10:42 card0
crw-rw-rw-. 1 root render 226, 128 19.10. 10:21 renderD128
$ grep -e video -e render /etc/group
video:x:39:
render:x:997:
```

Ubuntu 20.04：

```
$ ls -l /dev/dri/
total 0
drwxr-xr-x 2 root root         80 19.10. 17:36 by-path
crw-rw---- 1 root video  226,   0 19.10. 17:36 card0
crw-rw---- 1 root render 226, 128 19.10. 17:36 renderD128
$ grep -e video -e render /etc/group
video:x:44:
render:x:133:
```

在 `securityContext` 里该填哪个数字？还有，如果 `runAsGroup`/`runAsUser` 的取值无法硬编码，因为它们是在 Pod 准入阶段由外部安全策略自动分配的，又该怎么办？

与带 `fsGroup` 的卷不同，设备没有 `deviceGroup`/`deviceUser` 这类官方概念可供 CRI 运行时（或 kubelet）使用。我们考虑过使用 Device Plugin 设置的容器注解（例如 `io.kubernetes.cri.hostDeviceSupplementalGroup/`）来得到自定义的 OCI `config.json` uid/gid 值。但这需要修改所有现存的 Device Plugin，并不理想。

因此，更受青睐的是一个**对最终用户无缝、且不需要设备插件厂商参与**的方案。最终选定的做法是：在 `config.json` 中为设备**复用 `runAsUser` 与 `runAsGroup` 的值**：

```
{
        "type": "c",
        "path": "/dev/foo",
        "major": 123,
        "minor": 4,
        "fileMode": 438,
        "uid": <runAsUser>,
        "gid": <runAsGroup>
},
```

在 `runc` OCI runtime 中（非 rootless 模式），设备会在容器 namespace 内被创建（`mknod(2)`），并用 `chmod(2)` 把属主改为 `runAsUser`/`runAsGroup`。

#### 注意：

[Rootless 模式](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-in-userns/)与设备不被支持。

在容器 namespace 内更新属主是合理的，因为只有该用户进程会访问这个设备。只有 `runAsUser`/`runAsGroup` 会被考虑，例如容器镜像里的 `USER` 设置目前是被忽略的。

虽然「有问题的」部署（即非 root `securityContext` + 设备）很可能并不存在，但为了绝对确保没有部署被破坏，containerd 与 CRI-O 都新增了一个显式开启（opt-in）的配置项来启用新行为：

`device_ownership_from_security_context (bool)`

它默认为 `false`，必须启用才能使用该特性。

下图对比开关打开前后的设备属主：

![同一个 securityContext 下，默认行为让设备 uid/gid 保持宿主值从而拒绝非 root 进程，开启开关后设备属主被改成 runAsUser/runAsGroup。](/images/posts/kubernetes/406-non-root-containers-and-devices/02-before-after.svg)

> 💡 **译注**：为什么选「改设备属主」而不是「把用户加进宿主组」？后者要动容器的 `supplementalGroups`，而组的数字 ID 是节点发行版相关的、无法在 Pod 清单里静态写死，还会把 Pod 与特定节点的 /etc/group 绑死。前者把改动限制在容器 namespace 内：宿主的 `/dev/foo` 一个字节都没变，容器里看到的才是被 chown 过的那一份。代价是这条路径依赖 `mknod`/`chmod` 能在 user namespace 内成功，所以 rootless 模式被明确排除。

## 修复之后，看看非 root 容器怎么用设备

为演示新行为，我们用一个使用硬件加速器的 Data Plane Development Kit（DPDK）应用为例，配合 Kubernetes CPU manager 与 HugePages。集群中的 containerd 配置为：

```
[plugins]
  [plugins."io.containerd.grpc.v1.cri"]
    device_ownership_from_security_context = true
```

或 CRI-O 配置为：

```
[crio.runtime]
device_ownership_from_security_context = true
```

运行 DPDK 的 crypto-perf 测试工具的 `Guaranteed` QoS 类 Pod 使用如下 YAML：

```
...
metadata:
  name: qat-dpdk
spec:
  securityContext:
    runAsUser: 1000
    runAsGroup: 2000
    fsGroup: 3000
  containers:
  - name: crypto-perf
    image: intel/crypto-perf:devel
    ...
    resources:
      requests:
        cpu: "3"
        memory: "128Mi"
        qat.intel.com/generic: '4'
        hugepages-2Mi: "128Mi"
      limits:
        cpu: "3"
        memory: "128Mi"
        qat.intel.com/generic: '4'
        hugepages-2Mi: "128Mi"
  ...
```

验证结果，先看容器运行所使用的用户与组 ID：

```
$ kubectl exec -it qat-dpdk -c crypto-perf -- id
```

如预期，它们被设为非零值：

```
uid=1000 gid=2000 groups=2000,3000
```

接着检查设备节点权限（`qat.intel.com/generic` 暴露的是 `/dev/vfio/` 下的设备）对 `runAsUser`/`runAsGroup` 是否可访问：

```
$ kubectl exec -it qat-dpdk -c crypto-perf -- ls -la /dev/vfio
total 0
drwxr-xr-x 2 root root      140 Sep  7 10:55 .
drwxr-xr-x 7 root root      380 Sep  7 10:55 ..
crw------- 1 1000 2000 241,   0 Sep  7 10:55 58
crw------- 1 1000 2000 241,   2 Sep  7 10:55 60
crw------- 1 1000 2000 241,  10 Sep  7 10:55 68
crw------- 1 1000 2000 241,  11 Sep  7 10:55 69
crw-rw-rw- 1 1000 2000  10, 196 Sep  7 10:55 vfio
```

最后，检查非 root 容器是否也被允许创建 HugePages：

```
$ kubectl exec -it qat-dpdk -c crypto-perf -- ls -la /dev/hugepages/
```

`fsGroup` 给出了一个 `runAsUser` 可写的 HugePages emptyDir 挂载点：

```
total 0
drwxrwsr-x 2 root 3000   0 Sep  7 10:55 .
drwxr-xr-x 7 root root 380 Sep  7 10:55 ..
```

## 帮我们测试并反馈！

这里描述的功能预期会有助于集群安全与设备权限的可配置性。要允许非 root 容器使用设备，需要集群管理员通过设置 `device_ownership_from_security_context = true` 显式启用该功能。要让它成为默认设置，请测试并通过 SIG-Node 会议或 issue 提供反馈！

该开关已在 CRI-O v1.22 发布中提供，并已排入 containerd v1.6。

要让它被*恰当*支持，还有更多工作要做。已知它在 `runc` 下可用，但也需要让它在其他适用的 OCI runtime 上工作。例如 Kata Containers 支持设备直通，也允许在 VM 沙箱内把设备提供给容器。

此外，user namespace 与设备的支持带来了额外挑战。这个问题仍然[未解决](https://github.com/kubernetes/enhancements/pull/2101)，需要更多讨论。

最后，还需要弄清楚 `runAsUser`/`runAsGroup` 是否足够，或者 PodSpec/CRI v2 是否需要类似 `fsGroup` 的设备专属设置。

## 致谢

感谢 Mike Brown（IBM，containerd）、Peter Hunt（Red Hat，CRI-O）与 Alexander Kanevskiy（Intel）提供反馈与有益的讨论。

---

## 总结

- **冲突点极其具体**：不是「非 root 不能碰设备」这种笼统说法，而是 OCI `config.json` 里设备条目的 `uid`/`gid` 来自宿主，而容器里的非 root 用户不属于那个宿主组。
- **别硬编码 gid**：`video`/`render` 组在 Fedora 33 与 Ubuntu 20.04 上的数字 gid 完全不同，把 gid 写进 `supplementalGroups` 的 Pod 清单必然在异构节点上翻车。
- **方案是复用而非新增字段**：直接让设备的 `uid`/`gid` 等于 `runAsUser`/`runAsGroup`，改的是容器 namespace 内的节点属主，宿主设备不受影响。
- **默认关闭是有意为之**：新增 `device_ownership_from_security_context` 布尔开关而非直接改默认行为，避免存量部署在升级运行时后行为突变。
- **适用边界**：`runc` 可用，rootless 模式不支持，Kata 等 VM 沙箱 runtime 与 user namespace 场景仍在讨论中；要成为默认值需要社区测试后反馈。
