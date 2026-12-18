# Kubernetes 1.31：基于 OCI 制品的只读卷（alpha）

> 原文标题：Kubernetes 1.31: Read Only Volumes Based On OCI Artifacts (alpha)
> 原文链接：https://kubernetes.io/blog/2024/08/16/kubernetes-1-31-image-volume-source/
> 发布日期：2024-08-16
> 原文作者：Sascha Grunert

---

## 核心要点

- Kubernetes v1.31 引入 alpha 特性 **Image Volume Source**（[KEP-4639](https://kep.k8s.io/4639)）：Pod 可以直接把镜像引用当作 `volumes[].image.reference` 挂在容器里。
- 挂载结果是**只读（`ro`）+ 不可执行（`noexec`）**，OCI manifest 的各个层像容器镜像一样被合并进同一个目录。
- 需要同时在 **API Server 和 kubelet** 上打开 `ImageVolume` 特性门控，且容器运行时支持该能力（如 CRI-O ≥ v1.31）。
- `pullPolicy` 语义与容器镜像一致：`Always` / `Never` / `IfNotPresent`；引用为 `:latest` 时默认 `Always`，其余情况未设置时默认 `IfNotPresent`。
- 明确**不支持**子路径挂载（`volumeMounts.subpath`），`spec.securityContext.fsGroupChangePolicy` 对该卷类型也无效。
- 典型场景是模型权重、杀毒签名库、二进制制品这类「与主镜像解耦、需要独立分发」的内容。

## 导读

AI/ML 负载的一个现实需求是：模型权重、数据集、配置文件往往体积大、更新节奏和分析程序完全不同，硬塞进容器镜像既臃肿又难复用。Image Volume Source 的思路是把 OCI 仓库当成通用分发通道，让 Pod 只声明一个镜像引用，由 kubelet 和容器运行时负责拉取、合并层并挂载成只读目录。这篇文章讲清了这个 alpha 特性怎么用、pull 语义怎么继承容器镜像、以及实现上有哪些明确的边界（不支持 subPath、只读不可执行等）。读完你能判断它是否适合替你现在的 initContainer + emptyDir 方案。

---

Kubernetes 社区正在朝满足更多人工智能（AI）与机器学习（ML）用例的方向演进。过去这个项目是为微服务架构设计的，而现在，是时候听听最终用户的声音、引入更聚焦 AI/ML 的特性了。

其中一项需求，是把与 [Open Container Initiative (OCI)](https://opencontainers.org) 兼容的镜像和制品（下称 OCI 对象）直接作为一种原生卷来源来支持。这样用户就能以 OCI 标准为中心，用 OCI registry 存储与分发任意内容。这类特性给了 Kubernetes 项目一个机会，去覆盖「运行某个镜像」之外的用例。

正因如此，Kubernetes 社区很自豪地介绍 v1.31 引入的新 alpha 特性：Image Volume Source（[KEP-4639](https://kep.k8s.io/4639)）。该特性允许用户在 Pod 中以卷的形式指定一个镜像引用，同时在容器内把它当卷挂载复用：

```
…
kind: Pod
spec:
  containers:
    - …
      volumeMounts:
        - name: my-volume
          mountPath: /path/to/directory
  volumes:
    - name: my-volume
      image:
        reference: my-image:tag
```

上面这个例子会把 `my-image:tag` 挂载到 Pod 容器内的 `/path/to/directory`。

## 使用场景

这项增强的目标，是在 kubelet 内尽可能贴近既有的[容器镜像](https://kubernetes.io/docs/concepts/containers/images/)实现，同时引入新的 API 接口以支持更多扩展用例。

例如，用户可以在同一个 Pod 的多个容器之间共享一个配置文件，而不必把它塞进主镜像里，从而把安全风险和镜像总体积都压下来。用户也可以用 OCI 镜像打包分发二进制制品并直接挂载进 Kubernetes Pod，举例来说，这能让 CI/CD 流水线更顺畅。

数据科学家、MLOps 工程师或 AI 开发者可以把大语言模型权重或机器学习模型权重与 model-server 一起挂在同一个 Pod 里，从而高效地提供服务，而不必把权重打进 model-server 的容器镜像。把这些权重打包成 OCI 对象，就能利用 OCI 的分发能力并保证模型部署高效。这也让他们把模型的规格/内容与处理这些内容的可执行文件分离开来。

另一个场景是：安全工程师可以使用某个公开镜像来跑恶意软件扫描器，同时挂入一个装有私有（商业）恶意软件特征库的卷，从而在不自行构建合并镜像的前提下加载这些特征（构建合并镜像可能不被公开镜像的版权所允许）。这些文件与操作系统或扫描器软件版本无关，都能正常工作。

但从长期看，这个特性还有哪些重要用例，取决于作为项目最终用户的**你**。对于任何能支持更高级使用场景的后续增强，[SIG Node](https://github.com/kubernetes/community/blob/54a67f5/sig-node/README.md) 都乐于接收反馈与建议。欢迎通过 [Kubernetes Slack (#sig-node)](https://kubernetes.slack.com/messages/sig-node) 频道或 [SIG Node 邮件列表](https://groups.google.com/g/kubernetes-sig-node) 提供反馈。

## 完整示例

要让这个特性生效，必须在 [API Server](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-apiserver/) 以及 [kubelet](https://kubernetes.io/docs/reference/command-line-tools-reference/kubelet/) 上开启 Kubernetes 的 alpha 特性门控 [`ImageVolume`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)。如果这些条件都满足，并且[容器运行时](https://kubernetes.io/docs/setup/production-environment/container-runtimes/)支持该特性（例如 CRI-O ≥ v1.31），就可以创建下面这样的 `pod.yaml`：

```
apiVersion: v1
kind: Pod
metadata:
  name: pod
spec:
  containers:
    - name: test
      image: registry.k8s.io/e2e-test-images/echoserver:2.3
      volumeMounts:
        - name: volume
          mountPath: /volume
  volumes:
    - name: volume
      image:
        reference: quay.io/crio/artifact:v1
        pullPolicy: IfNotPresent
```

这个 Pod 用 `quay.io/crio/artifact:v1` 作为 `image.reference` 声明了一个新卷，该引用指向一个包含两个文件的 OCI 对象。`pullPolicy` 的行为与容器镜像相同，允许以下取值：

- `Always`：kubelet 总是尝试拉取该引用，拉取失败则容器创建失败。
- `Never`：kubelet 从不拉取，只使用本地已有的镜像或制品；若本地不存在该引用，容器创建失败。
- `IfNotPresent`：若磁盘上还没有该引用，kubelet 才会拉取；若本地不存在且拉取失败，容器创建失败。

`volumeMounts` 字段指明名为 `test` 的容器应把该卷挂载到 `/volume` 路径下。

现在创建这个 Pod：

```
kubectl apply -f pod.yaml
```

然后 exec 进去：

```
kubectl exec -it pod -- sh
```

接着就能查看挂载进来的内容：

```
/ # ls /volume
dir   file
/ # cat /volume/file
2
/ # ls /volume/dir
file
/ # cat /volume/dir/file
1
```

**你在 Kubernetes 里消费了一个 OCI 制品！**

容器运行时负责拉取该镜像（或制品）、把它挂载到容器并最终让它可直接使用。实现里有一堆细节与 kubelet 现有的镜像拉取行为高度对齐，例如：

- 如果 `reference` 给的是 `:latest` 标签，`pullPolicy` 默认为 `Always`；其他情况下若未设置，则默认为 `IfNotPresent`。
- Pod 被删除并重建时，卷会被重新解析，这意味着新的远端内容会在 Pod 重建后可用。Pod 启动期间解析或拉取镜像失败，会阻塞容器启动并可能带来明显的延迟。失败会按常规的卷退避策略重试，并通过 Pod 的 reason 与 message 上报。
- 拉取凭据的组装方式与容器镜像相同：查节点凭据、ServiceAccount 的 image pull secrets，以及 Pod spec 里的 image pull secrets。
- OCI 对象会被挂载进单个目录，其方式与容器镜像一致，即合并 manifest 的各层。

> 💡 **译注**：这里「合并 manifest 各层」是 OCI 镜像的标准行为——每一层是一个 tar 归档，运行时按顺序叠加解包到同一个根目录，上层同名文件覆盖下层。正因如此，Image Volume 天然适合「基础内容 + 覆盖补丁」式的分发，但也意味着你无法像 emptyDir 那样多次独立挂载同一个卷到不同路径。

- 该卷以只读（`ro`）与不可执行文件（`noexec`）方式挂载。
- 不支持容器级的子路径挂载（`spec.containers[*].volumeMounts.subpath`）。
- 字段 `spec.securityContext.fsGroupChangePolicy` 对该卷类型没有影响。
- 如果启用了 [`AlwaysPullImages` 准入插件](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/#alwayspullimages)，该特性也能与其配合工作。

下图是引用从 Pod spec 一路变成容器内只读目录的路径：

![Image Volume 的挂载链路：Pod 只声明镜像引用，kubelet 解析引用并组装拉取凭据，容器运行时通过 CRI 镜像服务拉取 OCI 对象、合并各层，最终以只读目录挂进容器。](/images/posts/kubernetes/595-kubernetes-1-31-image-volume-source/01-image-volume-flow.svg)

感谢你读到这里！SIG Node 很自豪也很高兴能在 Kubernetes v1.31 中交付这个特性。

作为本文作者，我想特别感谢**所有**参与其中的人！你们都很棒，让我们继续折腾！

## 延伸阅读

- [Use an Image Volume With a Pod](https://kubernetes.io/docs/tasks/configure-pod-container/image-volumes/)
- [`image` 卷概览](https://kubernetes.io/docs/concepts/storage/volumes/#image)

---

## 总结

- **一句话**：Image Volume 把 OCI registry 变成 Kubernetes 的通用只读内容分发通道，模型权重、配置文件、二进制制品都能像挂卷一样挂进 Pod。
- **启用条件三层缺一不可**：API Server 与 kubelet 都开 `ImageVolume` 门控，且容器运行时支持（CRI-O ≥ v1.31）。
- **pull 语义完全继承容器镜像**：`:latest` 默认 `Always`，其余默认 `IfNotPresent`，失败按卷退避重试，凭据复用 node / ServiceAccount / Pod spec 三处。
- **安全模型是收紧的**：只读、`noexec`、不支持 subPath，`fsGroupChangePolicy` 也不生效——它是「内容供给」通道，不是通用可写卷。
- **容易踩的坑**：Pod 启动时才解析引用，拉取失败会阻塞容器启动；Pod 重建会重新解析，想固定内容应使用不可变标签或 digest。
- 它替代的是「initContainer 拉包 + emptyDir 拷贝」这套土办法，而不是替代 ConfigMap/Secret 这类小配置载体。
