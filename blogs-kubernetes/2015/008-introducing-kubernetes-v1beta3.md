# 认识 Kubernetes API 版本 v1beta3

> 原文标题：Introducing Kubernetes API Version v1beta3
> 原文链接：https://kubernetes.io/blog/2015/04/introducing-kubernetes-v1beta3/
> 发布日期：2015-04-00

---

## 核心要点

- v1beta3 被视为 v1 API 的候选发布版本（release candidate），从 v0.15.0 起成为主要且默认的 API 版本。
- v1beta1 / v1beta2 已弃用，将在 6 月底、v1 API 推出后不久被移除。
- 默认的 kubectl 客户端版本与 API 存储版本都切到 v1beta3，etcd 中持久化的对象在重写时会从 v1beta1 转换。
- 关键改名：`id` → `name`、`desiredState` → `spec` + `currentState` → `status`、`/minions` → `/nodes`、容器 `entrypoint` → `command`、`command` → `args`、`hostDir` → `hostPath`。
- namespace 从 URL 参数变成路径段，所有资源集合名改为小写，watch 改为对集合 URL 加 `?watch=true` 与 `resourceVersion`。
- 使用 `-o template` 的命令会因默认 API 版本改变而失效，必须显式加 `--api-version=v1beta1` 或改用 v1beta3 语法。

## 导读

本文原文发表于 2015 年，已超过一年，内容可能已过时。请在阅读时确认页面信息是否仍然正确。

---

# 认识 Kubernetes API 版本 v1beta3

2015 年 4 月 16 日，星期四

过去几个月我们一直在努力清理 API（细节见 <https://github.com/GoogleCloudPlatform/kubernetes/issues/1519>）。成果就是 v1beta3，它被视为 v1 API 的候选发布版本。

我们希望尽快迁移到这个新的 API 版本。v1beta1 和 v1beta2 已弃用，将在 6 月底、也就是我们推出 v1 API 之后不久被移除。

在最新版本 v0.15.0 中，v1beta3 是主要且默认的 API。我们同时更改了默认的 kubectl 与客户端 API 版本，以及默认的存储版本（这意味着持久化在 etcd 中的对象在被重写时，会从 v1beta1 转换为 v1beta3）。

你可以看看 v1beta3 的示例，例如：

<https://github.com/GoogleCloudPlatform/kubernetes/tree/master/examples/guestbook/v1beta3>

<https://github.com/GoogleCloudPlatform/kubernetes/tree/master/examples/walkthrough/v1beta3>

<https://github.com/GoogleCloudPlatform/kubernetes/tree/master/examples/update-demo/v1beta3>

为帮助迁移，我们还写了一个转换[工具](https://github.com/GoogleCloudPlatform/kubernetes/blob/master/docs/cluster_management.md#switching-your-config-files-to-a-new-api-version)，并整理了一份重要的 [API 变更清单](https://github.com/GoogleCloudPlatform/kubernetes/blob/master/docs/api.md#v1beta3-conversion-tips)。

- 资源的 `id` 现在叫 `name`。
- `name`、`labels`、`annotations` 以及其他元数据现在嵌套在一个叫 `metadata` 的 map 里。
- `desiredState` 现在叫 `spec`，`currentState` 现在叫 `status`。
- `/minions` 被移到 `/nodes`，资源的 kind 是 `Node`。
- namespace 是必需的（对所有带命名空间的资源），并从 URL 参数移到了路径中：`/api/v1beta3/namespaces/{namespace}/{resource_collection}/{resource_name}`。
- 所有资源集合的名字现在改为小写——不要用 `replicationControllers`，而要用 `replicationcontrollers`。
- 要 watch 某个资源的变化，请对集合 URL 建立 HTTP 或 Websocket 连接，并提供 `?watch=true` URL 参数以及想从哪个 `resourceVersion` 开始 watch 的参数。
- 容器的 `entrypoint` 改名为 `command`，而 `command` 改名为 `args`。
- 容器、卷和节点的资源现在表示为嵌套 map（例如 `resources{cpu:1}`），而不是各自独立的字段；资源值支持[缩放后缀](https://github.com/GoogleCloudPlatform/kubernetes/blob/master/docs/resources.md#resource-quantities)，而不是固定的刻度单位（例如毫核 milli-cores）。
- 重启策略现在简单表示为一个字符串（例如 "Always"），而不是嵌套 map（"always{}"）。
- 卷的 `source` 被内联进 `volume`，而不是嵌套。
- 主机卷从 `hostDir` 改为 `hostPath`，以更好地反映它可以是文件也可以是目录。

以及最近生成的 API Swagger 规范在这里：

<http://kubernetes.io/third_party/swagger-ui/#!/v1beta3>

关于我们对 API 版本管理和迁移做法的更多细节，见：

<https://github.com/GoogleCloudPlatform/kubernetes/blob/master/docs/api.md>

我们还发现另一处变化：随着 kubectl 默认 API 版本的改变，使用 `-o template` 的命令会失效，除非你指定 `--api-version=v1beta1` 或更新为 v1beta3 语法。这类改动的一个例子见：

<https://github.com/GoogleCloudPlatform/kubernetes/pull/6377/files>

如果你使用 `-o template`，我建议始终显式指定 API 版本，而不要依赖默认值。未来我们可能会把这个设置加到 kubeconfig 里。

有任何问题请告诉我们。和往常一样，我们活跃在 IRC（#google-containers）和 GitHub issues 上。

> 💡 **译注**：这是 Kubernetes API 从“扁平字段”走向“`metadata` / `spec` / `status` 三段式结构”的那次重构。`spec` 是用户期望状态，`status` 由控制器写入实际状态，`metadata` 存放名字、标签、注解——这套划分一直沿用到今天。另外 “milli-cores” 就是现在 `500m` 这种 CPU 表示法背后的单位。

下图示意 v1beta1 扁平结构与 v1beta3 三段式结构的对应关系：

```
    v1beta1（扁平）                  v1beta3（三段式）
  ┌──────────────────────┐      ┌──────────────────────────┐
  │ id: "web"            │      │ metadata:                │
  │ labels: {...}        │─────▶│   name: "web"            │
  │ annotations: {...}   │      │   labels: {...}          │
  ├──────────────────────┤      │   annotations: {...}     │
  │ desiredState:        │      ├──────────────────────────┤
  │   replicas: 3        │─────▶│ spec:                    │
  │   template: ...      │      │   replicas: 3            │
  ├──────────────────────┤      │   template: ...          │
  │ currentState:        │      ├──────────────────────────┤
  │   replicas: 2        │─────▶│ status:                  │
  │   ...                │      │   replicas: 2            │
  └──────────────────────┘      └──────────────────────────┘
      所有字段平铺                 期望态 / 实际态 分离
```

右侧的划分让“谁写哪个字段”变得明确：`spec` 归用户，`status` 归控制器，两者不会互相覆盖。这也是后来所有 Kubernetes API 对象的标准形态。

- [←上一篇](https://kubernetes.io/blog/2015/04/kubernetes-release-0150/)
- [下一篇→](https://kubernetes.io/blog/2015/04/weekly-kubernetes-community-hangout_17/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

**关键结论**

- v1beta3 被视为 v1 API 的候选发布版本（release candidate），从 v0.15.0 起成为主要且默认的 API 版本
- v1beta1 / v1beta2 已弃用，将在 6 月底、v1 API 推出后不久被移除
- 默认的 kubectl 客户端版本与 API 存储版本都切到 v1beta3，etcd 中持久化的对象在重写时会从 v1beta1 转换

*（本段由正文结构与核心要点自动整理。）*
