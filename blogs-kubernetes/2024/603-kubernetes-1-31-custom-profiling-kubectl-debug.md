# Kubernetes 1.31：kubectl debug 支持自定义 profile，进入 beta

> 原文标题：Kubernetes 1.31: Custom Profiling in Kubectl Debug Graduates to Beta
> 原文链接：https://kubernetes.io/blog/2024/08/22/kubernetes-1-31-custom-profiling-kubectl-debug/
> 发布日期：2024-08-22
> 原文作者：Arda Güçlü (Red Hat)

---

## 核心要点

- `kubectl debug` 在 **v1.31** 新增 `--custom` 标志，可传入一份 YAML 或 JSON 的**部分 `Container` spec**，用来定制临时容器，该能力已进入 **beta**。
- 它补上了静态 profile 的缺口：像「健康检查依赖某个环境变量、需要临时换值」这类 Pod，以前只能整份复制 Pod，现在可以只改想改的字段。
- 扩展是**有边界的**：`command`、`image`、`lifecycle`、volume devices、容器名这些字段被明确禁止覆盖，避免用户把调试容器变成另一个东西。
- 可改范围被限定在 Pod spec 里的 `containers` 字段，因为这是「临时容器调试 / Pod 复制 / 节点调试」三种模式的**最大交集**；Pod 的其他字段不支持改。
- 一次 `--custom` 可以同时改多个字段（端口、`resources` limits/requests、环境变量），YAML 和 JSON 两种格式都行。

## 导读

排障时最常用的入口是 `kubectl debug`，但它内置的几套静态 profile 是写死的：`general`、`baseline`、`netadmin` 各有各的适用面，遇到「这个容器必须拿到某个环境变量才能起来」的场景就没有出口了。v1.31 引入的 `--custom` 让用户自己递一份容器字段片段进去，由 kubectl 合并成临时容器。这篇文章说明了它怎么用、哪些字段被禁止改，以及为什么能力范围只能覆盖到 `containers` 这一层——理解最后这条限制，才能判断哪些问题它能解、哪些还得靠 Pod 复制。

---

排障集群里的 Pod 和节点有很多方式，但 `kubectl debug` 是其中最简单、使用最广、也最显眼的一个。它提供了一组静态 profile，每个 profile 对应一类角色。比如从网络管理员的角度看，调试节点应该就这么简单：

```
$ kubectl debug node/mynode -it --image=busybox --profile=netadmin
```

另一方面，静态 profile 也带来了固有的刚性，对某些 Pod 来说，这种刚性又抵消了它的易用性。因为 Pod（或节点）的种类太多，各自有各自的具体需求，遗憾的是，有些 Pod 光靠静态 profile 是调试不了的。

举一个简单的 Pod 为例：它只有一个容器，而这个容器的健康与否取决于一个环境变量。

```
apiVersion: v1
kind: Pod
metadata:
  name: example-pod
spec:
  containers:
  - name: example-container
    image: customapp:latest
    env:
    - name: REQUIRED_ENV_VAR
      value: "value1"
```

目前，在 `kubectl debug` 里复制 Pod 是唯一能调试这种 Pod 的机制。更进一步说，如果用户为了深入排障，需要把 `REQUIRED_ENV_VAR` 改成别的值呢？没有任何机制可以做到这一点。

## 自定义 profile

自定义 profile 是 `--custom` 标志下的一项新功能，引入 `kubectl debug` 是为了提供扩展性。它期望收到一份 YAML 或 JSON 格式的**部分** `Container` spec。

为了用临时容器调试上面那个 example-container，我们只需定义这样的 YAML：

```
# partial_container.yaml
env:
  - name: REQUIRED_ENV_VAR
    value: value2
```

然后执行：

```
kubectl debug example-pod -it --image=customapp --custom=partial_container.yaml
```

下图对比了两种方式的能力边界：

{{< figure src="/images/posts/kubernetes/603-kubernetes-1-31-custom-profiling-kubectl-debug/01-static-vs-custom.svg"
    caption="左侧静态 profile 是写死的几套字段组合，遇到需要改动容器字段的场景只能退回 Pod 复制；右侧 v1.31 的自定义 profile 允许只覆盖想改的字段，但 command、image 等被禁用。" >}}

再看另一个例子，用 JSON 一次性修改多个字段（改端口号、加资源限制、改环境变量）：

```
{
  "ports": [
    {
      "containerPort": 80
    }
  ],
  "resources": {
    "limits": {
      "cpu": "0.5",
      "memory": "512Mi"
    },
    "requests": {
      "cpu": "0.2",
      "memory": "256Mi"
    }
  },
  "env": [
    {
      "name": "REQUIRED_ENV_VAR",
      "value": "value2"
    }
  ]
}
```

从 `--custom` 到最终注入的临时容器，中间要过一道合并与校验流程：

{{< figure src="/images/posts/kubernetes/603-kubernetes-1-31-custom-profiling-kubectl-debug/02-custom-merge-path.svg"
    caption="自定义 profile 的生效路径：CLI 只接收容器字段片段，解码后与 kubectl debug 生成的默认容器 spec 合并，命中禁用字段直接报错，通过校验的才作为临时容器注入目标 Pod。" >}}

## 约束

不受控的扩展性会损害可用性。因此，自定义 profile 不允许覆盖某些字段，例如 `command`、`image`、`lifecycle`、volume devices 和容器名。将来如果需要，还可以往禁用列表里增加更多字段。

> 💡 **译注**：为什么偏偏禁掉这几个字段？因为它们决定了「这个容器到底是什么」——`command` 和 `image` 决定跑什么进程，`lifecycle` 会在容器生命周期上挂钩子，volume devices 会把宿主设备映射进来，容器名则影响到注入点的定位。允许覆盖这些，`kubectl debug` 就不再是「在目标 Pod 旁边开一个调试容器」，而是「往别人的 Pod 里塞一个任意程序」，权限模型和可审计性都会崩掉。把可改范围收到「运行参数」这一层，扩展性和安全边界才同时成立。

## 限制

`kubectl debug` 命令有三个面向：用临时容器调试、复制 Pod、调试节点。这三个面向最大的交集，是 Pod 内部的容器 spec。正因如此，自定义 profile 只支持修改 `containers` 下定义的字段。这带来一个限制：如果用户需要修改 Pod spec 里的其他字段，目前不支持。

## 致谢

特别感谢所有从最初构想直到实际实现过程中评审和评论这项特性的贡献者（按字母序）：

- [Eddie Zaneski](https://github.com/eddiezane)
- [Maciej Szulik](https://github.com/soltysh)
- [Lee Verberne](https://github.com/verb)

---

## 总结

- **能力定位**：`--custom` 是静态 profile 的逃生舱，专门解「容器字段需要临时改一改」的问题，v1.31 起进入 beta。
- **用法**：写一份只含 `Container` 字段片段的 YAML/JSON，用 `--custom=<file>` 交给 `kubectl debug`，与 `-it`、`--image` 组合使用。
- **边界**：`command`、`image`、`lifecycle`、volume devices、容器名不可覆盖；Pod spec 中 `containers` 以外的字段也不支持改。
- **设计取舍**：可改范围取三种调试模式的交集，牺牲一部分表达力换取语义清晰与安全。
- **替代路径**：真要改 Pod 级字段（比如卷、`securityContext` 之外的结构），仍然只能用 Pod 复制那条老路。
