# Kubernetes v1.34：用 Init Container 定义应用环境变量

> 原文标题：Kubernetes v1.34: Use An Init Container To Define App Environment Variables
> 原文链接：https://kubernetes.io/blog/2025/09/10/kubernetes-v1-34-env-files/
> 发布日期：2025-09-10

---

## 核心要点

- v1.34 新增 alpha 特性 `EnvFiles`：kubelet 可以从 Pod 内 `emptyDir` 卷的文件里读取环境变量，在容器启动时注入。
- 文件由 `initContainer` 生成，主容器**不需要**挂载这个卷，只需要在 `env` 里用 `fileKeyRef` 指明 `path`、`volumeName`、`key`。
- 文件格式就是 `KEY=VALUE`；alpha 阶段只支持 `emptyDir`，其它卷类型不行，且必须在整个集群启用 `EnvFiles` 特性门控。
- 它替代的是两类麻烦：为一两个变量去建 ConfigMap/Secret 的额外 API 调用与配置-Pod 双份更新，以及为厂商镜像的 license key 硬编码或专门挂卷。
- 安全代价明确：数据实际落在节点文件系统上，能访问节点的运维人员可以绕过容器读到它，敏感数据必须配套节点访问控制。

## 导读

只想给容器塞一两个环境变量，却要建 ConfigMap、管两套更新顺序——这类"小需求大工程"在 Kubernetes 里并不少见。`EnvFiles` 换了个思路：让 init container 把键值写进 `emptyDir` 里的文件，kubelet 读文件、注入变量，主容器连卷都不用挂。这篇短文交代了它的声明方式、支持的卷类型，以及一个容易被忽略的安全边界：文件确实躺在节点磁盘上。如果你打算用它装 token、license key，先说清楚这一条。

---

Kubernetes 通常用 ConfigMap 和 Secret 来设置环境变量，这会引入额外的 API 调用与复杂度。例如，你需要分别管理工作负载的 Pod 及其配置，同时保证配置与工作负载 Pod 两者都能有序更新。

另一种情况是：你正在使用厂商提供的容器，它需要环境变量（比如 license key 或一次性 token），但你不想为此把它们硬编码，也不想仅仅为了达成目的就去挂载卷。

如果你正处在这样的处境，现在有了一种新的（alpha）做法。只要你的集群启用了 `EnvFiles` [特性门控](/docs/reference/command-line-tools-reference/feature-gates/)，就可以让 kubelet 从卷中加载容器的环境变量（该卷必须属于容器所在的 Pod）。这项特性门控允许你直接从 `emptyDir` 卷里的文件加载环境变量，而不必真的把该文件挂载进容器。对某些出奇常见的问题来说，这是一个简单而优雅的方案。

## 这到底是怎么回事？

本质上，这项特性允许你把容器指向一个文件——由 `initContainer` 生成——并让 Kubernetes 解析该文件来设置环境变量。文件位于 `emptyDir` 卷（一种生命周期与 Pod 相同的临时存储空间）中，你的主容器不需要挂载这个卷。kubelet 会读取该文件，并在容器启动时注入这些变量。

## 工作原理

下面是一个简单的例子：

```
apiVersion: v1
kind: Pod
spec:
  initContainers:
  - name: generate-config
    image: busybox
    command: ['sh', '-c', 'echo "CONFIG_VAR=HELLO" > /config/config.env']
    volumeMounts:
    - name: config-volume
      mountPath: /config
  containers:
  - name: app-container
    image: gcr.io/distroless/static
    env:
    - name: CONFIG_VAR
      valueFrom:
        fileKeyRef:
          path: config.env
          volumeName: config-volume
          key: CONFIG_VAR
  volumes:
  - name: config-volume
    emptyDir: {}
```

用这种方式非常省事。你在 Pod spec 里用 `fileKeyRef` 字段定义环境变量，它告诉 Kubernetes 去哪里找文件、取哪个 key。文件本身遵循 `.env` 语法惯例（形如 `KEY=VALUE`），并且（至少在这个 alpha 阶段）你必须确保它被写入一个 `emptyDir` 卷。其它卷类型不支持该特性。至少有一个 init container 必须挂载那个 `emptyDir` 卷（用来写文件），但主容器不需要——它在启动时直接拿到这些变量。

{{< figure src="/images/posts/kubernetes/669-kubernetes-v1-34-env-files/01-envfiles-flow.svg"
    caption="EnvFiles 的链路：initContainer 把键值写进 emptyDir，kubelet 按 fileKeyRef 读取该文件，主容器只拿到变量、不挂载卷。" >}}

> 💡 **译注**：为什么这件事值得做成一个特性？因为 ConfigMap/Secret 注入环境变量的本质是"先有一个 API 对象，再由 kubelet 把它变成变量"，配置与 Pod 是两套生命周期，需要你自己保证更新顺序。而 init container 生成文件这条路把"值从哪来"交给 Pod 自己决定：文件随 Pod 销毁，不会留下长期存在的对象和权限面，主容器也少了一个挂载点。代价同样来自这条路——数据落在节点磁盘上，绕过了 Secret 的 RBAC 保护，所以它更适合"临时、可重建"的凭据，而不是长期密钥。

## 关于安全

虽然这项特性支持处理密钥、token 这类敏感数据，但要注意它的实现依赖于挂载进 Pod 的 `emptyDir` 卷。因此，拥有节点文件系统访问权限的运维人员可以很容易地通过 Pod 的目录路径取到这些敏感数据。

如果你用这项特性存放密钥或 token 之类的敏感数据，请确保集群的安全策略能有效保护节点、阻止未授权访问，以防止机密信息暴露。

## 结语

这项特性将消除一批今天正在用的复杂变通做法，简化应用编写，并为更多用例打开大门。Kubernetes 保持灵活、欢迎反馈。告诉我们你是怎么用这项特性的，或者还缺什么。

## 总结

- **适用场景**：一两个变量、来源需要动态生成、又不想为它建 ConfigMap/Secret 或挂卷——尤其是厂商镜像要塞 license key 的时候。
- **不适用场景**：长期有效的高敏感凭据。文件落在节点磁盘上，安全强度取决于节点访问控制，而不是 Secret 的 RBAC。
- **约束记牢**：alpha 阶段仅支持 `emptyDir`；至少一个 init container 挂载该卷负责写入；主容器不挂载，只在 `env.fileKeyRef` 里声明 `path` / `volumeName` / `key`。
- **与 ConfigMap 的分工**：ConfigMap 适合"多个 Pod 共享、需要独立于 Pod 演进"的配置；EnvFiles 适合"随 Pod 生成、用完即弃"的配置。
- **alpha 的含义**：API 形态与字段名仍可能变化，生产环境先评估替代方案，再考虑开启 `EnvFiles` 门控。
