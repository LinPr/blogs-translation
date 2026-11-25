# CRI-O：从 OCI 仓库直接应用 seccomp 配置文件

> 原文标题：CRI-O: Applying seccomp profiles from OCI registries
> 原文链接：https://kubernetes.io/blog/2024/03/07/cri-o-seccomp-oci-artifacts/
> 发布日期：2024-03-07
> 原文作者：Sascha Grunert

---

## 核心要点

- Kubernetes 只支持 `RuntimeDefault`、`Localhost`、`Unconfined` 三种 seccomp 类型；`Localhost` 要求 JSON 文件预先出现在**每个可能调度到的节点**上，路径为 `/var/lib/kubelet/seccomp/`，否则容器创建失败（`CreateContainerError`）。
- CRI-O v1.30 新增注解 `seccomp-profile.kubernetes.cri-o.io/POD` 与 `seccomp-profile.kubernetes.cri-o.io/<CONTAINER>`，其值可以是**一个 OCI artifact 引用**，即像拉镜像一样拉取 seccomp 配置文件。
- 该特性必须显式开启：把 `seccomp-profile.kubernetes.cri-o.io` 加进 runtime 的 `allowed_annotations`，否则注解被忽略。
- v1.30.x 中它**只对 `Unconfined` 的工作负载生效**；`securityContext` 里显式指定的 profile 优先级更高，会覆盖注解。
- 注解也可写在镜像自身（构建时用 `podman build --annotation`），这样「镜像 ↔ profile」在仓库里成对存放，无需改 Pod spec。
- CRI-O 内部把 OCI artifact 当普通文件管理，为后续「多层 profile 叠加」等增强留出了空间。

## 导读

seccomp 能把进程对内核的 syscall 收窄到一个白名单，但 Kubernetes 落地它的最大障碍不是能力本身，而是**分发**：`Localhost` 类型要求 JSON 文件事先躺在节点上，集群越大、节点越弹性，这件事越难保证，结果就是大量用户退回到 `RuntimeDefault` 甚至 `Unconfined`。CRI-O v1.30 换了个思路——既然容器运行时本来就会去仓库拉镜像，那就让 seccomp profile 也变成一个可拉取的 OCI artifact，用注解引用它。这篇文章由 CRI-O 维护者 Sascha Grunert 撰写，从失败现象讲起，依次演示「Pod 级注解」「容器级注解」「镜像内注解」三种用法，最后用 ORAS 演示如何自己推送 profile。注意它的边界：v1.30.x 只对 `Unconfined` 工作负载生效。

---

seccomp 是 secure computing mode 的缩写，自 Linux 内核 2.6.12 版本起就是内核的一项特性。它可以把进程的权限沙箱化，限制进程从用户态向内核发起的系统调用。Kubernetes 允许你自动把加载到节点上的 seccomp 配置文件应用到 Pod 与容器上。

但在 Kubernetes 中分发这些 seccomp 配置文件是一大难题，因为 JSON 文件必须存在于工作负载可能运行的**所有**节点上。[Security Profiles Operator](https://sigs.k8s.io/security-profiles-operator) 这类项目通过在集群内以 Daemon 形式运行解决了这个问题，这让我不禁想：这份分发工作中，有哪一部分可以交给[容器运行时](/docs/setup/production-environment/container-runtimes/)来做？

运行时通常从本地路径应用配置文件，例如：

```
apiVersion: v1
kind: Pod
metadata:
  name: pod
spec:
  containers:
    - name: container
      image: nginx:1.25.3
      securityContext:
        seccompProfile:
          type: Localhost
          localhostProfile: nginx-1.25.3.json
```

配置文件 `nginx-1.25.3.json` 必须位于 kubelet 的根目录下、并追加 `seccomp` 目录。也就是说，该配置文件在磁盘上的默认位置是 `/var/lib/kubelet/seccomp/nginx-1.25.3.json`。如果配置文件不存在，运行时会像下面这样在创建容器时失败：

```
kubectl get pods
```

```
NAME   READY   STATUS                 RESTARTS   AGE
pod    0/1     CreateContainerError   0          38s
```

```
kubectl describe pod/pod | tail
```

```
Tolerations:                 node.kubernetes.io/not-ready:NoExecute op=Exists for 300s
                             node.kubernetes.io/unreachable:NoExecute op=Exists for 300s
Events:
  Type     Reason     Age                 From               Message
  ----     ------     ----                ----               -------
  Normal   Scheduled  117s                default-scheduler  Successfully assigned default/pod to 127.0.0.1
  Normal   Pulling    117s                kubelet            Pulling image "nginx:1.25.3"
  Normal   Pulled     111s                kubelet            Successfully pulled image "nginx:1.25.3" in 5.948s (5.948s including waiting)
  Warning  Failed     7s (x10 over 111s)  kubelet            Error: setup seccomp: unable to load local profile "/var/lib/kubelet/seccomp/nginx-1.25.3.json": open /var/lib/kubelet/seccomp/nginx-1.25.3.json: no such file or directory
  Normal   Pulled     7s (x9 over 111s)   kubelet            Container image "nginx:1.25.3" already present on machine
```

必须手动分发 `Localhost` 配置文件这一主要障碍，会让许多最终用户退回到 `RuntimeDefault`，甚至把工作负载跑成 `Unconfined`（即关闭 seccomp）。

两种分发方式的差别只在于「profile 从哪里来」：

{{< figure src="/images/posts/kubernetes/568-cri-o-seccomp-oci-artifacts/02-compare.svg"
    caption="Localhost 把 profile 的内容责任推给节点运维；OCI artifact 把 profile 变成仓库里的一个对象，由运行时按引用拉取。securityContext 这一层的语义两者完全一致。" >}}

## CRI-O 来救场

Kubernetes 容器运行时 [CRI-O](https://github.com/cri-o/cri-o) 通过自定义注解提供了多种特性。v1.30 版本
[新增](https://github.com/cri-o/cri-o/pull/7719)了对一组新注解的支持：`seccomp-profile.kubernetes.cri-o.io/POD` 与
`seccomp-profile.kubernetes.cri-o.io/<CONTAINER>`。这些注解允许你指定：

- 针对某个特定容器的 seccomp 配置文件，用法为：
  `seccomp-profile.kubernetes.cri-o.io/<CONTAINER>`（示例：
  `seccomp-profile.kubernetes.cri-o.io/webserver: 'registry.example/example/webserver:v1'`）
- 针对 Pod 内每个容器的 seccomp 配置文件，用法是不带容器名后缀、而用保留名 `POD`：
  `seccomp-profile.kubernetes.cri-o.io/POD`
- 针对整个容器镜像的 seccomp 配置文件——前提是镜像自身带有
  `seccomp-profile.kubernetes.cri-o.io/POD` 或
  `seccomp-profile.kubernetes.cri-o.io/<CONTAINER>` 注解。

只有在运行时被配置为允许该注解时，CRI-O 才会识别它，并且只对以 `Unconfined` 运行的工作负载生效。其他所有工作负载仍然会使用 `securityContext` 中的值，其优先级更高。

> 💡 **译注**：为什么 v1.30 只敢对 `Unconfined` 生效？因为 seccomp 是**降权**手段，注解来源的 profile 绕过了 Kubernetes API 的校验路径。如果允许它覆盖 `RuntimeDefault` 甚至 `Localhost`，一个能改 Pod 注解的人就能悄悄把原本受限的容器变宽松放行，而 `securityContext` 看上去毫无变化——审计和安全策略会完全失效。选择「只在用户已明确关闭 seccomp 时接管」是一种保守的切口：此时安全性由 `Unconfined` 决定，注解不会让任何东西变得更不安全，只是重新加回限制。

整条路径如下——注意注解本身只是「引用」，真正的内容由运行时去仓库取：

{{< figure src="/images/posts/kubernetes/568-cri-o-seccomp-oci-artifacts/01-pull-path.svg"
    caption="kubelet 把 Pod 上的注解透传给 CRI-O；CRI-O 解析出 OCI 引用后按 digest 拉取 artifact，取出其中的 seccomp.json 写进 OCI runtime spec，最终由 crun 在容器启动时生效。" >}}

光有注解对分发配置文件帮助不大，但注解**引用 profile 的方式**很关键！例如，你现在可以像指定普通容器镜像那样，用 OCI artifact 来指定 seccomp 配置文件：

```
apiVersion: v1
kind: Pod
metadata:
  name: pod
  annotations:
    seccomp-profile.kubernetes.cri-o.io/POD: quay.io/crio/seccomp:v2
spec: …
```

镜像 `quay.io/crio/seccomp:v2` 里包含一个 `seccomp.json` 文件，其中才是真正的 profile 内容。可以用 [ORAS](https://oras.land) 或
[Skopeo](https://github.com/containers/skopeo) 这类工具查看镜像内容：

```
oras pull quay.io/crio/seccomp:v2
```

```
Downloading 92d8ebfa89aa seccomp.json
Downloaded  92d8ebfa89aa seccomp.json
Pulled [registry] quay.io/crio/seccomp:v2
Digest: sha256:f0205dac8a24394d9ddf4e48c7ac201ca7dcfea4c554f7ca27777a7f8c43ec1b
```

```
jq . seccomp.json | head
```

```
{
  "defaultAction": "SCMP_ACT_ERRNO",
  "defaultErrnoRet": 38,
  "defaultErrno": "ENOSYS",
  "archMap": [
    {
      "architecture": "SCMP_ARCH_X86_64",
      "subArchitectures": [
        "SCMP_ARCH_X86",
        "SCMP_ARCH_X32"
```

```
# Inspect the plain manifest of the image
skopeo inspect --raw docker://quay.io/crio/seccomp:v2 | jq .
```

```
{
  "schemaVersion": 2,
  "mediaType": "application/vnd.oci.image.manifest.v1+json",
  "config":
    {
      "mediaType": "application/vnd.cncf.seccomp-profile.config.v1+json",
      "digest": "sha256:ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356",
      "size": 3,
    },
  "layers":
    [
      {
        "mediaType": "application/vnd.oci.image.layer.v1.tar",
        "digest": "sha256:92d8ebfa89aa6dd752c6443c27e412df1b568d62b4af129494d7364802b2d476",
        "size": 18853,
        "annotations": { "org.opencontainers.image.title": "seccomp.json" },
      },
    ],
  "annotations": { "org.opencontainers.image.created": "2024-02-26T09:03:30Z" },
}
```

该镜像 manifest 中包含对一个特定必需 config media type 的引用
（`application/vnd.cncf.seccomp-profile.config.v1+json`），以及一个指向 `seccomp.json` 文件的 layer
（`application/vnd.oci.image.layer.v1.tar`）。下面就来实际试一下这个新特性！

### 对特定容器或整个 Pod 使用注解

CRI-O 需要先被正确配置，才能使用该注解。做法是把该注解加到运行时的 `allowed_annotations` 数组中。可以通过一个 drop-in 配置
`/etc/crio/crio.conf.d/10-crun.conf` 来完成：

```
[crio.runtime]
default_runtime = "crun"

[crio.runtime.runtimes.crun]
allowed_annotations = [
    "seccomp-profile.kubernetes.cri-o.io",
]
```

现在，让我们运行最新 `main` 提交上的 CRI-O。既可以从源码构建，也可以使用[静态二进制包](https://github.com/cri-o/packaging?tab=readme-ov-file#using-the-static-binary-bundles-directly)
或[预发布软件包](https://github.com/cri-o/packaging?tab=readme-ov-file#usage)。

为了演示，我在命令行直接运行 `crio` 二进制，并通过 [`local-up-cluster.sh`](https://github.com/cri-o/cri-o?tab=readme-ov-file#running-kubernetes-with-cri-o) 起了一个单节点 Kubernetes 集群。集群跑起来之后，先试一个不带注解、以 seccomp `Unconfined` 运行的 Pod：

```
cat pod.yaml
```

```
apiVersion: v1
kind: Pod
metadata:
  name: pod
spec:
  containers:
    - name: container
      image: nginx:1.25.3
      securityContext:
        seccompProfile:
          type: Unconfined
```

```
kubectl apply -f pod.yaml
```

工作负载跑起来了：

```
kubectl get pods
```

```
NAME   READY   STATUS    RESTARTS   AGE
pod    1/1     Running   0          15s
```

用 [`crictl`](https://sigs.k8s.io/cri-tools) 查看容器，可以看到没有应用任何 seccomp 配置文件：

```
export CONTAINER_ID=$(sudo crictl ps --name container -q)
sudo crictl inspect $CONTAINER_ID | jq .info.runtimeSpec.linux.seccomp
```

```
null
```

现在修改 Pod，把 `quay.io/crio/seccomp:v2` 这个 profile 应用到容器上：

```
apiVersion: v1
kind: Pod
metadata:
  name: pod
  annotations:
    seccomp-profile.kubernetes.cri-o.io/container: quay.io/crio/seccomp:v2
spec:
  containers:
    - name: container
      image: nginx:1.25.3
```

我必须删除并重建 Pod，因为只有重建才会应用新的 seccomp 配置文件：

```
kubectl delete pod/pod
```

```
pod "pod" deleted
```

```
kubectl apply -f pod.yaml
```

```
pod/pod created
```

此时 CRI-O 日志会显示运行时拉取了该 artifact：

```
WARN[…] Allowed annotations are specified for workload [seccomp-profile.kubernetes.cri-o.io]
INFO[…] Found container specific seccomp profile annotation: seccomp-profile.kubernetes.cri-o.io/container=quay.io/crio/seccomp:v2  id=26ddcbe6-6efe-414a-88fd-b1ca91979e93 name=/runtime.v1.RuntimeService/CreateContainer
INFO[…] Pulling OCI artifact from ref: quay.io/crio/seccomp:v2  id=26ddcbe6-6efe-414a-88fd-b1ca91979e93 name=/runtime.v1.RuntimeService/CreateContainer
INFO[…] Retrieved OCI artifact seccomp profile of len: 18853  id=26ddcbe6-6efe-414a-88fd-b1ca91979e93 name=/runtime.v1.RuntimeService/CreateContainer
```

容器最终用上了该配置文件：

```
export CONTAINER_ID=$(sudo crictl ps --name container -q)
sudo crictl inspect $CONTAINER_ID | jq .info.runtimeSpec.linux.seccomp | head
```

```
{
  "defaultAction": "SCMP_ACT_ERRNO",
  "defaultErrnoRet": 38,
  "architectures": [
    "SCMP_ARCH_X86_64",
    "SCMP_ARCH_X86",
    "SCMP_ARCH_X32"
  ],
  "syscalls": [
    {
```

如果把 `/container` 后缀换成保留名 `/POD`，同样的做法对 Pod 内每个容器都生效，例如：

```
apiVersion: v1
kind: Pod
metadata:
  name: pod
  annotations:
    seccomp-profile.kubernetes.cri-o.io/POD: quay.io/crio/seccomp:v2
spec:
  containers:
    - name: container
      image: nginx:1.25.3
```

### 对容器镜像使用注解

把 seccomp 配置文件作为 OCI artifact 指定给特定工作负载确实很酷，但大多数最终用户更希望把 seccomp 配置文件**关联到已发布的容器镜像**上。这可以通过容器镜像注解实现：注解不再作用于 Kubernetes Pod，而是作为元数据写在容器镜像本身。[Podman](https://podman.io) 可以在构建镜像时直接加上镜像注解：

```
podman build \
    --annotation seccomp-profile.kubernetes.cri-o.io=quay.io/crio/seccomp:v2 \
    -t quay.io/crio/nginx-seccomp:v2 .
```

推送后的镜像就带有该注解了：

```
skopeo inspect --raw docker://quay.io/crio/nginx-seccomp:v2 |
    jq '.annotations."seccomp-profile.kubernetes.cri-o.io"'
```

```
"quay.io/crio/seccomp:v2"
```

如果我在 CRI-O 的测试 Pod 定义中使用这个镜像：

```
apiVersion: v1
kind: Pod
metadata:
  name: pod
  # no Pod annotations set
spec:
  containers:
    - name: container
      image: quay.io/crio/nginx-seccomp:v2
```

CRI-O 日志会显示镜像注解被求值、profile 被应用：

```
kubectl delete pod/pod
```

```
pod "pod" deleted
```

```
kubectl apply -f pod.yaml
```

```
pod/pod created
```

```
INFO[…] Found image specific seccomp profile annotation: seccomp-profile.kubernetes.cri-o.io=quay.io/crio/seccomp:v2  id=c1f22c59-e30e-4046-931d-a0c0fdc2c8b7 name=/runtime.v1.RuntimeService/CreateContainer
INFO[…] Pulling OCI artifact from ref: quay.io/crio/seccomp:v2  id=c1f22c59-e30e-4046-931d-a0c0fdc2c8b7 name=/runtime.v1.RuntimeService/CreateContainer
INFO[…] Retrieved OCI artifact seccomp profile of len: 18853  id=c1f22c59-e30e-4046-931d-a0c0fdc2c8b7 name=/runtime.v1.RuntimeService/CreateContainer
INFO[…] Created container 116a316cd9a11fe861dd04c43b94f45046d1ff37e2ed05a4e4194fcaab29ee63: default/pod/container  id=c1f22c59-e30e-4046-931d-a0c0fdc2c8b7 name=/runtime.v1.RuntimeService/CreateContainer
```

```
export CONTAINER_ID=$(sudo crictl ps --name container -q)
sudo crictl inspect $CONTAINER_ID | jq .info.runtimeSpec.linux.seccomp | head
```

```
{
  "defaultAction": "SCMP_ACT_ERRNO",
  "defaultErrnoRet": 38,
  "architectures": [
    "SCMP_ARCH_X86_64",
    "SCMP_ARCH_X86",
    "SCMP_ARCH_X32"
  ],
  "syscalls": [
    {
```

对于容器镜像，注解 `seccomp-profile.kubernetes.cri-o.io` 会被当作 `seccomp-profile.kubernetes.cri-o.io/POD` 处理，作用于整个 Pod。除此之外，在镜像上使用容器级注解也同样有效——比如某个容器名为 `container1`：

```
skopeo inspect --raw docker://quay.io/crio/nginx-seccomp:v2-container |
    jq '.annotations."seccomp-profile.kubernetes.cri-o.io/container1"'
```

```
"quay.io/crio/seccomp:v2"
```

这个特性最棒的地方在于：用户现在可以为特定容器镜像创建 seccomp 配置文件，并把它们并排存放在同一个仓库里。将镜像与 profile 关联起来，为在整个应用生命周期中维护它们提供了很大的灵活性。

### 使用 ORAS 推送 profile

如果使用 ORAS，实际创建一个包含 seccomp 配置文件的 OCI 对象要麻烦一点。我希望像 Podman 这样的工具将来能简化整个流程。目前，容器仓库必须[兼容 OCI](https://oras.land/docs/compatible_oci_registries/#registries-supporting-oci-artifacts)，[Quay.io](https://quay.io) 就是如此。CRI-O 期望 seccomp 配置文件对象的 media type 是容器镜像类型
（`application/vnd.cncf.seccomp-profile.config.v1+json`），而 ORAS 默认使用
`application/vnd.oci.empty.v1+json`。要做到这一点，可以执行以下命令：

```
echo "{}" > config.json
oras push \
    --config config.json:application/vnd.cncf.seccomp-profile.config.v1+json \
     quay.io/crio/seccomp:v2 seccomp.json
```

生成的镜像带有 CRI-O 期望的 `mediaType`。ORAS 会把单个 layer `seccomp.json` 推送到仓库。profile 的文件名关系不大，CRI-O 会取第一个 layer 并检查它能否作为 seccomp 配置文件使用。

## 未来工作

CRI-O 内部把 OCI artifact 当作普通文件来管理。这带来的好处是：可以移动它们、在不再使用时删除它们，或者存放 seccomp 配置文件之外的任何其他数据。这让 CRI-O 未来可以在 OCI artifact 之上做更多增强，也让人可以去设想「把 seccomp 配置文件叠加起来」——也就是利用 OCI artifact 的多层结构。v1.30.x 版本中它只对 `Unconfined` 工作负载生效这一限制，也是 CRI-O 希望在未来解决的另一个问题。在不牺牲安全性的前提下简化整体用户体验，似乎是容器工作负载中 seccomp 走向成功未来的关键。

CRI-O 维护者很乐意听取关于这个新特性的任何反馈或建议！感谢阅读这篇博客，欢迎通过 Kubernetes [Slack 频道 #crio](https://kubernetes.slack.com/messages/CAZH62UR1) 联系维护者，或在 [GitHub 仓库](https://github.com/cri-o/cri-o) 中提交 issue。

---

## 总结

- **把「分发」问题变成「拉取」问题**：`Localhost` 类型要求 profile 预先落到每个节点，这是 seccomp 在 Kubernetes 上难以推广的根因；CRI-O 让 profile 成为一个 OCI artifact，由运行时在创建容器时按需拉取。
- **三种粒度，优先级明确**：Pod 级（`/POD`）、容器级（`/<CONTAINER>`）、镜像内建（构建期注解）。显式 `securityContext.seccompProfile` 始终优先于注解，注解只在 `Unconfined` 工作负载上被考虑。
- **默认关闭，需要显式放行**：不把 `seccomp-profile.kubernetes.cri-o.io` 写进 runtime 的 `allowed_annotations`，注解会被静默忽略——日志里那行 `WARN` 就是它生效的痕迹。
- **改 profile 必须重建 Pod**：seccomp 在容器创建时确定，`kubectl apply` 改注解不会让运行中的容器换 profile。
- **自建 profile 用 ORAS 时注意 media type**：CRI-O 只认 `application/vnd.cncf.seccomp-profile.config.v1+json`，ORAS 默认推的是 `application/vnd.oci.empty.v1+json`，必须用 `--config` 显式覆盖。
- **v1.30 只是起点**：仅支持 `Unconfined` 是一处明显限制，多层 profile 叠加与更广的适配在后续版本中推进。
