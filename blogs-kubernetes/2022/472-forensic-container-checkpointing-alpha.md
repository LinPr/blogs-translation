# Kubernetes 中的取证式容器检查点

> 原文标题：Forensic container checkpointing in Kubernetes
> 原文链接：https://kubernetes.io/blog/2022/12/05/forensic-container-checkpointing-alpha/
> 发布日期：2022-12-05
> 原文作者：Adrian Reber (Red Hat)

---

## 核心要点

- 取证式容器检查点（forensic container checkpointing）在 Kubernetes v1.25 以 Alpha 引入，基于 CRIU，能在容器**无感知**的前提下生成带状态的副本。
- 检查点通过 kubelet 的 `POST /checkpoint/<namespace>/<pod>/<container>` 接口触发，最终由 CRI 运行时调用 `criu` 落盘成 tar，默认位于 `/var/lib/kubelet/checkpoints/`。
- 运行时支持情况不对称：CRI-O v1.25 已支持（需 `--enable-criu-support=true`），containerd 的支持仍在 PR #6965 讨论中。
- 除了取证，它还能把容器从一个节点迁移到另一个节点而不丢内部状态，对有长初始化过程的有状态容器可以显著缩短启动时间。
- 在 Kubernetes 内恢复检查点需要先把 tar 转成镜像（例如用 buildah），这个镜像格式**尚未标准化**（pre-alpha），只在开了 CRIU 支持的 CRI-O 上有效。

## 导读

容器跑起来之后，我们对它的内部状态几乎是「只能看不能存」——内存、文件描述符、挂载点这些都随进程生死。取证式检查点改变了这一点：借助 CRIU，把一个正在运行的容器冻结成磁盘上的完整状态副本，而容器本身不会察觉。这对安全分析的意义在于「不给攻击者反应时间」——你在沙箱里随便重放、反复分析，原容器毫无感知。本文说明它在 v1.25 的 Alpha 形态、CRI-O 下的完整操作步骤，以及在 Kubernetes 内外两条恢复路径各自的门槛。

---

取证式容器检查点基于 [Checkpoint/Restore In Userspace](https://criu.org/)（CRIU），它允许为一个正在运行的容器创建带状态的副本，而容器本身并不知道自己正在被检查点。这个副本可以在沙箱环境中被反复分析和恢复，原容器不会察觉。取证式容器检查点在 Kubernetes v1.25 中作为 Alpha 特性引入。

## 它是怎么工作的？

借助 CRIU，可以检查点并恢复容器。CRIU 已集成进 runc、crun、CRI-O 和 containerd，而 Kubernetes 中实现的取证式容器检查点正是使用了这些已有的 CRIU 集成。

## 为什么它重要？

借助 CRIU 与相应的集成，可以把一个运行中容器的全部信息与状态落到磁盘上，供后续取证分析使用。取证分析在需要检查一个可疑容器、同时又不能停止或影响它的时候很重要。如果容器确实正被攻击，攻击者可能会察觉到有人在检查它。做一次检查点，并在沙箱环境里分析容器，就提供了这样一种可能：原容器（可能还有攻击者）不会知道这次检查。

除了取证这一用例，它还可以把一个容器从一个节点迁移到另一个节点而不丢失内部状态。尤其是那些初始化时间很长的有状态容器，从检查点恢复可能省下重启后的时间，或者带来快得多的启动速度。

## 我该怎么使用容器检查点？

该特性位于[特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)之后，所以在使用新特性之前，请确认已开启 `ContainerCheckpoint` 门控。

运行时也必须支持容器检查点：

- containerd：支持仍在讨论中。详见 containerd 的 PR [#6965](https://github.com/containerd/containerd/pull/6965)。
- CRI-O：v1.25 支持取证式容器检查点。

### 配合 CRI-O 的使用示例

要在 CRI-O 下使用取证式容器检查点，运行时需要用命令行选项 `--enable-criu-support=true` 启动。对 Kubernetes 而言，集群需要在 `ContainerCheckpoint` 特性门控开启的状态下运行。由于检查点功能由 CRIU 提供，还需要安装 CRIU。通常 runc 或 crun 依赖 CRIU，因此它会被自动安装。

同样需要说明的是，写作时该检查点功能在 CRI-O 和 Kubernetes 中都属于 Alpha 级别，其安全影响仍在评估之中。

容器与 Pod 跑起来之后就可以创建检查点了。[检查点](/docs/reference/node/kubelet-checkpoint-api/)目前只在 **kubelet** 层暴露。要检查点一个容器，你可以在该容器所在节点上执行 `curl` 来触发：

```
curl -X POST "https://localhost:10250/checkpoint/namespace/podId/container"
```

对于 `default` 命名空间中名为 *counters* 的 Pod 里名为 *counter* 的容器，**kubelet** 的 API 端点地址是：

```
curl -X POST "https://localhost:10250/checkpoint/default/counters/counter"
```

完整起见，还需要下面这些 `curl` 命令行选项，才能让 `curl` 接受 *kubelet* 的自签名证书，并授权使用 *kubelet* 的 `checkpoint` API：

```
--insecure --cert /var/run/kubernetes/client-admin.crt --key /var/run/kubernetes/client-admin.key
```

触发这个 **kubelet** API 会请求 CRI-O 创建检查点。CRI-O 向你下层的运行时（例如 `runc`）请求检查点。看到该请求后，`runc` 调用 `criu` 工具完成实际的检查点操作。

下图是这次跨进程调用的完整路径：

{{< figure src="/images/posts/kubernetes/472-forensic-container-checkpointing-alpha/01-checkpoint-path.svg"
    caption="检查点链路：kubelet 收到 POST /checkpoint 后请求 CRI-O，CRI-O 再请求 runc，最终由 criu 把容器状态写成 tar 归档。" >}}

检查点完成后，归档应位于 `/var/lib/kubelet/checkpoints/checkpoint-<pod-name>_<namespace-name>-<container-name>-<timestamp>.tar`

之后你就可以用这个 tar 归档在别处恢复容器。

### 在 Kubernetes 之外恢复检查点容器（使用 CRI-O）

有了检查点 tar 归档，就可以在 Kubernetes 之外、一个沙箱化的 CRI-O 实例里恢复容器。为了获得更好的恢复体验，我建议使用 CRI-O GitHub *main* 分支上的最新版本。如果你用的是 CRI-O v1.25，那么需要手动创建一些 Kubernetes 在启动容器前会创建的目录。

在 Kubernetes 之外恢复容器的第一步，是用 *crictl* 创建一个 Pod sandbox：

```
crictl runp pod-config.json
```

然后就可以把先前检查点的容器恢复进这个新建的 Pod sandbox：

```
crictl create <POD_ID> container-config.json pod-config.json
```

在 `container-config.json` 里，不要指定镜像仓库中的容器镜像，而要指定你先前创建的检查点归档路径：

```
{
  "metadata": {
      "name": "counter"
  },
  "image":{
      "image": "/var/lib/kubelet/checkpoints/<checkpoint-archive>.tar"
  }
}
```

接下来执行 `crictl start <CONTAINER_ID>` 启动这个容器，先前被检查点的容器副本就应该跑起来了。

### 在 Kubernetes 内部恢复检查点容器

要在 Kubernetes 中直接恢复先前检查点的容器，需要把检查点归档转换成可以推到镜像仓库的镜像。

一种可行的转换方式是借助 [buildah](https://buildah.io/) 执行以下步骤：

```
newcontainer=$(buildah from scratch)
buildah add $newcontainer /var/lib/kubelet/checkpoints/checkpoint-<pod-name>_<namespace-name>-<container-name>-<timestamp>.tar /
buildah config --annotation=io.kubernetes.cri-o.annotations.checkpoint.name=<container-name> $newcontainer
buildah commit $newcontainer checkpoint-image:latest
buildah rm $newcontainer
```

生成的镜像并不符合任何标准，只能配合 CRI-O 使用。请把这个镜像格式视为 pre-alpha。目前正在进行[讨论](https://github.com/opencontainers/image-spec/issues/962)，以标准化这类检查点镜像的格式。要记住的重点是：这个尚未标准化的镜像格式仅在 CRI-O 以 `--enable-criu-support=true` 启动时才有效。以 CRIU 支持启动 CRI-O 的安全影响尚不清楚，因此无论该功能还是镜像格式都应谨慎使用。

现在，你需要把该镜像推送到容器镜像仓库。例如：

```
buildah push localhost/checkpoint-image:latest container-image-registry.example/user/checkpoint-image:latest
```

要恢复这个检查点镜像（`container-image-registry.example/user/checkpoint-image:latest`），需要在 Pod 的声明里列出它。下面是一个示例 manifest：

```
apiVersion: v1
kind: Pod
metadata:
  namePrefix: example-
spec:
  containers:
  - name: <container-name>
    image: container-image-registry.example/user/checkpoint-image:latest
  nodeName: <destination-node>
```

Kubernetes 会把新 Pod 调度到某个节点上。该节点上的 kubelet 指示容器运行时（本例中是 CRI-O）基于 `registry/user/checkpoint-image:latest` 指定的镜像创建并启动容器。CRI-O 能检测到 `registry/user/checkpoint-image:latest` 指向的是检查点数据而不是容器镜像。于是，它跳过通常的容器创建与启动步骤，改为拉取检查点数据，并从该检查点恢复容器。

这个 Pod 里的应用会像从未做过检查点一样继续运行；在容器内部，应用看起来、表现起来就和任何正常启动、而非从检查点恢复的容器一样。

> 💡 **译注**：为什么「恢复」需要借道镜像仓库？因为 kubelet 与 CRI 之间只有一条创建容器的通道，Pod spec 里能表达的只有镜像引用，没有「从 tar 恢复」这种字段。把检查点包成镜像走镜像仓库，本质是**借用镜像分发链路来搬运这段状态数据**——registry 在这里只是一个能跨节点访问的 blob 存储。这也解释了为什么它必须依赖 CRI-O 的客户端识别逻辑（看到特定注解就改走 CRIU 恢复），而换一个运行时就不成立。

通过这几个步骤，你可以把一个节点上运行的 Pod 替换成另一个节点上运行的等价新 Pod，同时不丢失该 Pod 中容器的状态。

两条恢复路径对比如下——区别不在 tar 本身，而在于「谁有权读它」：

{{< figure src="/images/posts/kubernetes/472-forensic-container-checkpointing-alpha/02-restore-paths.svg"
    caption="同一个检查点归档的两条恢复路径：crictl 直接引用 tar 做沙箱分析，或打成未标准化镜像经 registry 分发后在集群内恢复。" >}}

## 我该如何参与？

你可以通过几种方式接触 SIG Node：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)

## 进一步阅读

关于如何分析容器检查点，请参阅后续文章[取证式容器分析](/blog/2023/03/10/forensic-container-analysis/)。

---

## 总结

- **能力边界**：检查点在 v1.25 是 Alpha，仅通过 kubelet 的 `/checkpoint` 接口暴露，没有 kubectl 子命令也没有 API 对象，操作方式是直接对节点上的 10250 端口发 `curl`。
- **前置条件比想象中多**：`ContainerCheckpoint` 特性门控、CRIU、运行时支持三者齐备才行；CRI-O 需要 `--enable-criu-support=true`，containerd 在写作时还没有合并支持。
- **两条恢复路径代价不同**：Kubernetes 外恢复只需 `crictl` 加 tar 路径，适合取证的沙箱分析；Kubernetes 内恢复要额外用 buildah 打成镜像并推仓库，且格式是 pre-alpha、仅 CRI-O 可用。
- **最容易踩的坑**：v1.25 的 CRI-O 不会替你创建 Kubernetes 侧目录，跨节点恢复前要手动补齐；以及开启 CRIU 支持的安全影响尚未评估，不要在生产集群上默认打开。

一句话概括：取证式检查点把「运行中的容器」变成了一个可以反复重放的 tar；它确实能用，但在当前 Alpha 与未标准化镜像格式的前提下，只该在受控、沙箱化的环境里用。
