# Kubernetes v1.37：用 bind mount 选项与 EmptyDir 权限加固容器存储

> 原文标题：Kubernetes v1.37: Hardening Container Storage with Bind Mount Options and EmptyDir Permissions
> 原文链接：https://kubernetes.io/blog/2026/09/16/kubernetes-v1-37-hardening-container-storage/
> 发布日期：2026-09-16
> 原文作者：Nispriha Jagan (Red Hat), Neeraj Krishna Gopalakrishna (Red Hat)

---

## 核心要点

- v1.37 新增两个 Alpha 特性：`VolumeBindMountOptions` 允许在 volumeMount 上声明 `noexec` / `nosuid` / `nodev`，`EmptyDirVolumeMode` 允许给 `emptyDir` 指定创建权限模式（如 `01777`、`0750`）。
- 两个门控**默认关闭**，必须在 API server 与 kubelet 上同时启用；不配置就用 `0777` 与无 flag 的旧行为，默认值一点没变。
- 补的是一个被审计反复点名的洞：此前容器运行时为卷创建 bind mount 时不带 `noexec`，即使设了 `readOnlyRootFilesystem: true`，被攻陷的进程仍能往任意可写卷里下载二进制、`chmod +x` 并执行。
- `bindMountOptions` 支持 `emptyDir`、PersistentVolume、CSI、projected volume、ConfigMap、Secret 等，**唯独镜像卷（image volumes）明确不支持**；`mode` 支持 `emptyDir` 的 disk、`Memory`（tmpfs）、`HugePages` 三种 medium。
- `bindMountOptions` 要求容器运行时支持 CRI 的 `mount_options` 字段并通过 `runtimeFeatures` 上报，调度器据此避免把 Pod 放到不兼容节点；**没有静默降级**，Pod 落到不兼容节点会被 kubelet 拒绝。`mode` 则不需要运行时支持。
- 与 PV 的 `mountOptions` 不冲突也不重复：后者是 CSI 驱动在存储层加的 filesystem flag，前者是运行时在容器内 bind mount 上加的 flag，两者在不同层生效。

## 导读

容器安全加固里有个长期的尴尬：Pod 明明设了只读根文件系统，攻击者却还能往挂进来的可写卷里扔一个二进制、`chmod +x` 然后执行——因为运行时创建 bind mount 时默认不带 `noexec`。`noexec`、`nosuid`、`nodev` 这些 VFS flag 一直存在于 Linux，Kubernetes 却没法在 volumeMount 上声明它们；`emptyDir` 更是把目录权限硬编码成 `0777`，谁都能删别人的文件。v1.37 用两个 Alpha 特性把这两个缺口补上：`VolumeBindMountOptions` 和 `EmptyDirVolumeMode`。这篇文章先用一节复习 Linux 的 bind mount flag 与 sticky bit，再讲动机（含两次安全审计的 Finding）、四个真实用例、可直接套用的 Pod manifest，以及在容器里验证限制确实生效的命令。

---

Kubernetes v1.37 带来了重要的存储安全特性：`emptyDir` 权限模式与 bind mount 选项。它们帮助应用开发者和安全从业者直接在 Kubernetes 里实施严格的安全策略——例如禁止跨容器删除文件、禁止从可写卷执行任意二进制——而不需要任何复杂的绕行手段。

## Linux 存储与权限基础

在深入 Kubernetes 的新特性之前，先简要回顾让这些特性得以实现的 Linux 底层安全机制。

### Bind mount 标志位

当 Linux 挂载或重新挂载一个目录时，Virtual File System（VFS）flag 决定该文件系统上允许哪些操作：

- **`noexec`**：不允许直接执行挂载文件系统上的任何二进制。
- **`nosuid`**：不允许 set-user-identifier 或 set-group-identifier 位生效。
- **`nodev`**：不解释文件系统上的字符设备或块设备。

### 目录权限与 sticky bit

标准 Unix 权限在三个作用域上管控访问：Owner、Group、Others（例如 `0755` 或 `0777`）。

除了标准的读、写、执行位，Linux 还支持 *sticky bit*（例如模式 `01777`）。当它作用于目录时，sticky bit 保证目录内的文件只能由文件属主或 root 删除或改名。对于 `/tmp` 这类共享可写目录，这是必需的。

> 💡 **译注**：三个 flag 里 `noexec` 最常被误解成「这个目录不可写」——它只管「不可执行」，写入依然允许。真正的价值在于切断「落盘 → 提权 → 执行」这条链路：没有 `noexec` 时，一个能写卷的进程可以把 payload 写到卷上再执行；有 `noexec` 时 payload 能落地但内核拒绝执行它，攻击者就得多找一步（比如借 `nosuid` 之外的路径）才能提权。`nosuid` 防的是「卷上的 setuid 二进制变成 root 跳板」，`nodev` 防的是「卷上伪造的设备节点读写宿主磁盘」。

## 改进的动机

Kubernetes 为什么需要 bind mount 选项和 `emptyDir` 权限？

这两类特性的首要目标是提升 Kubernetes 工作负载的安全性：允许在卷挂载上指定与安全相关的 bind mount 选项。默认情况下，卷由容器运行时和 kubelet bind mount 进容器，不带 `noexec`、`nosuid` 或 `nodev` flag。这个默认值会削弱安全性。举例来说，缺少 `noexec` 时，一个被攻陷的进程可以利用任意可写卷（`emptyDir`、PersistentVolume 等）下载、`chmod +x` 并执行任意二进制——即使容器已经设置了只读根文件系统（`readOnlyRootFilesystem: true`）。支持 `noexec`、`nodev`、`nosuid`，给用户提供了一种原生方式来加固卷挂载，使其符合安全基准与策略。

这个缺口在 `emptyDir` 卷上最明显——它是最常见的可写卷类型，也是多次安全发现的当事者：

- [Issue #48912](https://github.com/kubernetes/kubernetes/issues/48912)：已确认的安全缺口——无法为 `emptyDir` 设置挂载选项，在一次审计中被指出，直到现在仍未解决。
- [Issue #119627](https://github.com/kubernetes/kubernetes/issues/119627)：Kubernetes 1.24 安全审计（Finding NCC-E003660-7HM）——外部审计方明确指出，无法以 `noexec` 挂载 `emptyDir` 构成一次安全失败。

然而，同样的缺口适用于所有卷类型。PersistentVolume 有 `mountOptions` 字段，但那些选项是 CSI 驱动在节点上施加的文件系统级 flag，不能可靠地转换成容器内部的 bind mount flag。此前根本不存在任何机制，可以为容器运行时为任意卷类型创建的 bind mount 设置 `noexec`、`nosuid` 或 `nodev`。

此外，`emptyDir` 卷类型默认以硬编码的 `0777` 模式创建目录。这意味着**任何**能发现该卷的进程都可以读取、写入、删除卷里的任何内容，不管它是谁创建的。

你过去可以——现在仍然可以——用 init container 设置不同的访问模式，但这更复杂，而且难以在合规检查中验证。

这带来了真实的问题：

- 共享同一个 `emptyDir` 的多容器 Pod，无法阻止一个容器删除另一个容器的文件。sticky bit（`01777`）能解决这个问题，但没有原生方式去设置它。
- 一些应用和安全框架期望 `/tmp` 目录带 sticky bit（模式 `01777`）。在缺少原生设置 `emptyDir` 模式的能力时，用户只能用 init container 或换用其他卷类型来满足这一要求。
- 想要更严格权限的平台工程师（例如仅属主与属组可访问的 `0750`）不得不用跑 `chmod` 的 init container，这增加了不必要的复杂度。

`emptyDir` 卷类型是一个明显的缺口。作为 Kubernetes 中最常见的可写卷类型之一，它此前没有任何办法控制创建时的权限。

## 真实用例

应用开发者与安全工程师紧密协作，负责维持应用的安全态势，并确保工作负载不会给更大的基础设施带来风险。这些特性让开发团队能够有信心地处理关键安全场景：

**防止可写挂载上的提权：** 配置临时工作区卷（如 `emptyDir` 或 `/tmp` 挂载）的应用开发者，可以确保它们以 `nosuid` 和 `noexec` 挂载。这保证即使应用被攻陷、恶意 payload 已被下载，工作负载也无法执行该 payload，或借它在节点上提权。

**保护多容器 Pod 里的共享暂存空间：** 配置 CI/CD 流水线 Pod 的开发者，常需要多个容器（例如 builder 容器与 sidecar 日志器）共享一个工作区。通过在 `emptyDir` 上设置 `mode: 01777`，开发者能让共享工作区表现得像传统的 Unix `/tmp` 目录：每个容器可以独立写文件，但一个容器里被攻陷的进程无法删除另一个容器产出的构建产物。

**为应用数据落实最小权限原则：** 部署数据库 Pod 的应用开发者，可以锁定数据库临时存储的访问。通过在 `emptyDir` 上设置 `mode: 0750`，开发者确保只有特定的数据库用户与属组能读写该卷，显式拒绝同一 Pod 内其他进程或 sidecar 的访问。

**注意：** 两个特性在 Kubernetes v1.37 中都处于 Alpha 特性门控之后。要使用它们，请在 API server 和 kubelet 上启用 `VolumeBindMountOptions` 与 `EmptyDirVolumeMode`。

![两层不要混：PersistentVolume 的 mountOptions 是 CSI 驱动在节点文件系统上施加的 flag，落在存储层；新的 bindMountOptions 是容器运行时给容器内 bind mount 施加的 flag，落在容器层。后者才是决定「容器里能不能执行这个卷上的文件」的那一层。](/images/posts/kubernetes/769-kubernetes-v1-37-hardening-container-storage/01-two-layers.svg)

## 示例 1：强制 bind mount 选项

下面这个完整 Pod manifest 把 `emptyDir` 卷以 `bindMountOptions: [noexec, nosuid]` 挂载到 `/tmp`。

```
apiVersion: v1
kind: Pod
metadata:
  name: hardened-bindmount-pod
  namespace: default
spec:
  os:
    name: linux
  containers:
    - name: hardened-app
      image: alpine:latest
      command: ["sleep", "3600"]
      securityContext:
        readOnlyRootFilesystem: true
      volumeMounts:
        - name: temp-storage
          mountPath: /tmp
          bindMountOptions:
            - noexec
            - nosuid
  volumes:
    - name: temp-storage
      emptyDir: {}
```

## 示例 2：带 sticky bit 的 `emptyDir` 卷权限模式

下面这个完整 Pod manifest 创建一个使用 `mode: 01777` 的 `emptyDir` 卷，在多个容器之间强制实施标准 Unix `/tmp` 的 sticky bit 保护。

```
apiVersion: v1
kind: Pod
metadata:
  name: hardened-emptydir-pod
  namespace: default
spec:
  os:
    name: linux
  containers:
    - name: app-container
      image: alpine:latest
      command: ["sleep", "3600"]
      volumeMounts:
        - name: shared-tmp
          mountPath: /tmp
  volumes:
    - name: shared-tmp
      emptyDir:
        mode: 01777
```

![同样是共享 emptyDir：0777 下任何容器都能删掉别人创建的文件；01777 下 sticky bit 把删除与改名权限收紧到文件属主与 root，于是 guest 建的文件 nobody 删不掉——这正是 /tmp 的语义。](/images/posts/kubernetes/769-kubernetes-v1-37-hardening-container-storage/02-sticky-bit.svg)

## 在 Linux 中验证这些特性

要验证这些特性确实在施加限制，可以用 `kubectl exec` 进入容器。下面的例子模拟尝试执行被这些特性成功阻断的操作。

### 验证 noexec

尝试在带 `noexec` 挂载的卷上写脚本并运行：

```
# 1. Exec into the pod
kubectl exec -it hardened-bindmount-pod -- sh

# 2. Create an executable script on the mounted volume
cd /tmp
echo '#!/bin/sh' > test.sh
echo 'echo "Executing untrusted code..."' >> test.sh
chmod +x test.sh

# 3. Attempt to run the script
./test.sh
```

预期结果：

```
sh: ./test.sh: Permission denied
```

即使可执行文件已经创建出来，Linux 内核仍然拒绝执行，因为 `MS_NOEXEC` 在 bind mount 层面生效了。

### 验证 sticky bit

尝试在权限模式为 `01777` 的 `emptyDir` 中删除另一个用户的文件：

```
# 1. Exec into the pod
kubectl exec -it hardened-emptydir-pod -- sh

# 2. Verify directory permissions on /tmp
ls -ld /tmp
# Output: drwxrwxrwt 2 root root ... /tmp (Notice the 't' indicating sticky bit)

# 3. Create a file as the guest user
su -s /bin/sh -c "touch /tmp/guest_file" guest

# 4. Attempt to delete that file as nobody
su -s /bin/sh -c "rm /tmp/guest_file" nobody
```

预期结果：

```
rm: can't remove '/tmp/guest_file': Operation not permitted
```

内核阻止了删除，因为 sticky bit（`01777`）把文件的删除权限严格限制在文件属主手里。

## 需要知道的细节

开始使用这些特性时，请记住以下关键点。完整细节见官方文档：[bind mount 选项](https://kubernetes.io/docs/tasks/configure-pod-container/configure-bind-mount-options/)、[`emptyDir` 卷模式](https://kubernetes.io/docs/tasks/configure-pod-container/configure-emptydir-volume-mode/) 和 [`emptyDir` 卷](https://kubernetes.io/docs/concepts/storage/volumes/#emptydir)。

- **默认值不变：** 如果不写 `bindMountOptions`，或没有设置 `emptyDir` 的 `mode`，得到的就是标准默认行为（例如 `0777` 权限），与之前完全一致。
- **卷类型支持广泛：** `bindMountOptions` 适用于 `emptyDir`、PersistentVolume、CSI 卷、projected 卷、ConfigMap、Secret 等。唯一的例外是镜像卷（image volumes），明确不支持。`mode` 字段适用于所有 `emptyDir` medium 类型：默认（磁盘支持）、`Memory`（tmpfs）和 `HugePages`。
- **运行时能力很重要（针对 `bindMountOptions`）：** 容器运行时**必须**支持 CRI 的 `mount_options` 字段，并通过 `runtimeFeatures` 上报该能力。调度器使用*节点声明特性*（node declared features）来避免把 Pod 放到不兼容节点上。如果 Pod 还是落到了这样的节点，kubelet 会拒绝它。没有静默降级。不过，为 `emptyDir` 使用 `mode` 不需要运行时支持。
- **与 PV 的 mountOptions 不是一回事：** PersistentVolume 的 `mountOptions` 经 CSI 驱动在存储层生效。新的 `bindMountOptions` 控制的是运行时在容器内部施加的 bind mount flag。它们在不同的层工作，并不冲突。
- **与 fsGroup 的相互作用：** 如果 Pod 的 security context 里设置了 `fsGroup`，`fsGroup` 施加的组权限会覆盖为 `emptyDir` 卷指定的 `mode`。这与 Secret、ConfigMap 卷上 `defaultMode` 的既有行为相同。
- **仅限 Linux：** `noexec`、`nosuid`、`nodev` 以及 Unix 权限模式都是 Linux 概念。`bindMountOptions` 在 Windows 节点上没有效果。在 Windows 上，`emptyDir` 卷的 `mode` 字段同样会被跳过，因为 Windows 不支持 Unix 风格的文件权限。
- **版本偏差安全：** 两个特性都是增量式的。对 `emptyDir` 的 `mode`：如果 API server 开了门控而 kubelet 没开，字段会被接受但被忽略——kubelet 回退到 `0777`。对 `bindMountOptions`：调度器使用 Node Declared Features 阻止把 Pod 放到缺少运行时支持的节点上；如果 Pod 还是到了这样的节点，kubelet 会拒绝它，而不是静默忽略这些选项。
- **特性门控：** 两项能力在 Kubernetes v1.37 中都作为 Alpha 特性提供：
  - `VolumeBindMountOptions`：控制卷挂载上的 bind mount flag。
  - `EmptyDirVolumeMode`：控制 `emptyDir` 卷的创建权限模式。

## 如何参与

这些新特性由 [SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node/) 和 [SIG Storage](https://www.kubernetes.dev/community/community-groups/sigs/storage/) 推动。更多细节见对应的 KEP：[KEP-5855](https://www.kubernetes.dev/resources/keps/5855/)（bind mount 选项）与 [KEP-5502](https://www.kubernetes.dev/resources/keps/5502/)（`emptyDir` 权限模式）。

联系 SIG Node：

- Slack: [#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [Mailing list](https://groups.google.com/forum/#!forum/kubernetes-sig-node)

联系 SIG Storage：

- Slack: [#sig-storage](https://kubernetes.slack.com/messages/sig-storage)
- [Mailing list](https://groups.google.com/forum/#!forum/kubernetes-sig-storage)

---

## 总结

- **两个 Alpha、默认关闭、默认行为不变。** 不写字段就还是 `0777` + 无 flag，所以升级不会突然让卷变得不可执行——想加固必须显式配置。
- **`noexec` 补的是「只读根文件系统」留下的洞。** `readOnlyRootFilesystem: true` 只保护根文件系统，被攻陷的进程照样能往任何可写卷里写并执行 payload；`noexec` 才真正切断执行这一环。
- **三层加固应该一起用。** 临时工作区用 `bindMountOptions: [noexec, nosuid, nodev]`，多容器共享目录用 `mode: 01777`，需要收窄权限的用 `mode: 0750`。
- **别和 PV 的 `mountOptions` 混淆。** PVC 的 `mountOptions` 是 CSI 驱动在节点文件系统上的 flag，管不了容器内的 bind mount；要让「容器内不可执行」生效，必须用 `bindMountOptions`。
- **两个坑提前记住。** 一是 `fsGroup` 会覆盖 `emptyDir` 的 `mode`；二是 `bindMountOptions` 依赖运行时上报 CRI `mount_options`，没有该能力的节点上 Pod 会被直接拒绝，而不是降级成不加固。
