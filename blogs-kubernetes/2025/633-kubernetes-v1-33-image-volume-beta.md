# Kubernetes v1.33：Image Volume 晋级 Beta！

> 原文标题：Kubernetes v1.33: Image Volumes graduate to beta!
> 原文链接：https://kubernetes.io/blog/2025/04/29/kubernetes-v1-33-image-volume-beta/
> 发布日期：2025-04-29
> 原文作者：Sascha Grunert（Red Hat）

---

## 核心要点

- Image Volume（把 OCI 镜像当作卷挂载）随 v1.31 以 Alpha 引入（KEP-4639），在 **v1.33 晋级 Beta**，但**默认仍然关闭**，因为并非所有容器运行时都已完整支持。
- Beta 的主要新增能力是容器上的 `subPath` 与 `subPathExpr`（`spec.containers[*].volumeMounts`）：可以只挂载镜像卷里的某个子目录，且仍是只读（`ro`）。
- 子目录必须已存在——不存在的子目录不会被创建；Kubernetes 与容器运行时都会校验没有绝对路径或相对路径成分（`..`），失败时容器创建失败并通过 kubelet 事件反馈。
- 新增三个 kubelet 指标：`kubelet_image_volume_requested_total`、`kubelet_image_volume_mounted_succeed_total`、`kubelet_image_volume_mounted_errors_total`，覆盖请求数、挂载成功数与失败数。
- 运行时支持进度：CRI-O 自 v1.31 起支持初始形态，v1.33 跟进 Beta；containerd 的 Alpha 支持已合入 v2.1.0，Beta 支持在 PR #11578 中推进。

## 导读

OCI 镜像本来只用于「运行」，Image Volume 把它变成「挂载」：镜像里的文件直接以只读卷的形式出现在容器里，不需要 initContainer 复制、也不需要从网络下载。v1.33 的 Beta 补上了最实用的一块——`subPath`，让你能从镜像里挑一个子目录挂进去。这篇文章很短，主要讲清新增的 `subPath` 语义与边界、那三个 kubelet 指标，以及一份可直接跑的 YAML 示例。读完你能判断自己的场景该不该用它，以及运行时版本是否够。

---

Image Volume 随 Kubernetes v1.31 发布、作为 [KEP-4639](https://github.com/kubernetes/enhancements/issues/4639) 的一部分以 Alpha 特性引入（见[当时的文章](https://kubernetes.io/blog/2024/08/16/kubernetes-1-31-image-volume-source)）。在 Kubernetes v1.33 中，这个特性晋级为 **Beta**。

请注意，该特性**默认仍然关闭**，因为并非所有[容器运行时](https://kubernetes.io/docs/setup/production-environment/container-runtimes/)都完整支持它。[CRI-O](https://cri-o.io) 自 v1.31 起支持最初的特性形态，并将在 v1.33 中补齐对 Beta 版 Image Volume 的支持。[containerd 已合并](https://github.com/containerd/containerd/pull/10579)对该 Alpha 特性的支持，将随 v2.1.0 发布，并且正在通过 [PR #11578](https://github.com/containerd/containerd/pull/11578) 推进 Beta 支持。

### 新增内容

Image Volume 晋级 Beta 的主要变化，是支持通过 `spec.containers[*].volumeMounts.[subPath,subPathExpr]` 为容器挂载 [`subPath`](https://kubernetes.io/docs/concepts/storage/volumes/#using-subpath) 与 [`subPathExpr`](https://kubernetes.io/docs/concepts/storage/volumes/#using-subpath-expanded-environment)。这让最终用户可以挂载镜像卷中的某个子目录，而该卷仍然以只读（`ro`）方式挂载。这意味着默认情况下不存在的子目录无法被挂载。与其他 `subPath`、`subPathExpr` 取值一样，Kubernetes 会确保指定的子路径中不包含绝对路径或相对路径成分。出于安全考虑，容器运行时也被要求再次校验这些要求。如果指定的子目录在卷中不存在，运行时应当在创建容器时失败，并借助已有的 kubelet 事件向用户反馈。

除此之外，还为镜像卷新增了三个 kubelet 指标：

- `kubelet_image_volume_requested_total`：记录被请求的镜像卷数量。
- `kubelet_image_volume_mounted_succeed_total`：统计成功的镜像卷挂载次数。
- `kubelet_image_volume_mounted_errors_total`：统计失败的镜像卷挂载次数。

下图示意镜像卷从镜像仓库到容器内挂载点的路径：

![kubelet 请求容器运行时把 OCI 镜像以只读方式挂载为卷，卷在节点上只解包一次、可被多个 Pod 共享；Beta 新增的 subPath 让容器只挂载其中某个子目录。](/images/posts/kubernetes/633-kubernetes-v1-33-image-volume-beta/01-image-volume-flow.svg)

> 💡 **译注**：为什么 `subPath` 对 Image Volume 特别重要，值得专门做一个 Beta 特性？因为镜像里的文件布局是按「运行」设计的，不是按「挂载」设计的——你想要的配置文件常常深埋在 `/etc/app/conf/` 这类目录里，而直接把整个镜像根挂到 `/config` 会把整个 rootfs（含 `/usr/bin` 之类几千个文件）暴露给容器。`subPath` 让你只取出那一个子目录，既避免污染容器文件系统，也让「镜像根目录长什么样」不再是使用约束。同时它保持只读、且不创建不存在的目录，语义上不给任何越界写入口。

要使用某个镜像卷中已存在的子目录，只需把它用作容器 `volumeMounts` 的 [`subPath`](https://kubernetes.io/docs/concepts/storage/volumes/#using-subpath)（或 [`subPathExpr`](https://kubernetes.io/docs/concepts/storage/volumes/#using-subpath-expanded-environment)）取值：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: image-volume
spec:
  containers:
  - name: shell
    command: ["sleep", "infinity"]
    image: debian
    volumeMounts:
    - name: volume
      mountPath: /volume
      subPath: dir
  volumes:
  - name: volume
    image:
      reference: quay.io/crio/artifact:v2
      pullPolicy: IfNotPresent
```

然后在集群上创建这个 Pod：

```bash
kubectl apply -f image-volumes-subpath.yaml
```

现在你可以 attach 到容器里：

```bash
kubectl attach -it image-volume bash
```

并检查卷中 `dir` 子路径下文件的内容：

```bash
cat /volume/file
```

输出会类似：

```
1
```

感谢你读到这里！SIG Node 为能在 Kubernetes v1.33 中交付这个特性晋级感到自豪与高兴。

作为本文作者，我想特别强调对所有参与其中的人的感谢！

如果你想提供反馈或建议，欢迎通过 [Kubernetes Slack（#sig-node）](https://kubernetes.slack.com/messages/sig-node)频道或 [SIG Node 邮件列表](https://groups.google.com/g/kubernetes-sig-node)联系 SIG Node。

## 延伸阅读

- [Use an Image Volume With a Pod](https://kubernetes.io/docs/tasks/configure-pod-container/image-volumes/)
- [`image` 卷概览](https://kubernetes.io/docs/concepts/storage/volumes/#image)

---

## 总结

- **它替代的是「把镜像当文件搬运工」这套土办法**：以往要把镜像里的数据给容器用，得靠 initContainer 复制、或从网络重新下载，Image Volume 把这一步变成 mount，节点上只解包一次、多个 Pod 可共享。
- **Beta 的关键增量是 `subPath`，不是性能**：能力边界也由此明确——子目录必须已存在，不会被创建；只读；不允许绝对路径或相对路径成分。
- **默认关闭是运行时生态决定的，不是 KEP 决定的**：CRI-O 自 v1.31 起可用，containerd 需要 2.1.0+ 且 Beta 支持仍在推进，用之前先查节点运行时版本。
- **可观测性有了抓手**：三个 `kubelet_image_volume_*` 指标覆盖请求、成功、失败，可以把挂载失败率纳入节点级告警，而不是等 Pod 卡在 `ContainerCreating` 去翻事件。
- **适合的场景很具体**：随应用一起发布的静态资产（模型权重、规则文件、测试数据、集群级 agent 二进制），而不是需要写入或频繁变更的数据——它天生只读。

一句话概括：Image Volume 把 OCI 镜像复用成一种只读分发通道，v1.33 补上 `subPath` 后才真正好用，但能不能用取决于你的容器运行时。
