# 1.16 中移除的废弃 API：你需要知道的事

> 原文标题：Deprecated APIs Removed In 1.16: Here’s What You Need To Know
> 原文链接：https://kubernetes.io/blog/2019/07/18/api-deprecations-in-1-16/
> 发布日期：2019-07-18
> 原文作者：Vallery Lancey (Lyft)

---

## 核心要点

- **v1.16 停止服务** `extensions/v1beta1`、`apps/v1beta1`、`apps/v1beta2` 三个 API 组下的 NetworkPolicy、PodSecurityPolicy、DaemonSet、Deployment、StatefulSet、ReplicaSet；它们的替代者分别是 `networking.k8s.io/v1`、`policy/v1beta1` 与 `apps/v1`。
- **已持久化的对象不会消失**：数据仍可通过新版本 API 读取与更新，被切断的只是旧端点的读写入口。
- 迁到 `apps/v1` 有三个硬性行为差异：`spec.selector` 变为**必填且创建后不可变**，Deployment 的 `spec.rollbackTo` 被删除，DaemonSet 与 StatefulSet 的 `updateStrategy.type` 默认值从 `OnDelete` 变成 `RollingUpdate`。
- Deployment 的默认值也变了：`progressDeadlineSeconds` 默认 **600 秒**、`revisionHistoryLimit` 默认 **10**、`maxSurge` 与 `maxUnavailable` 默认 **25%**。
- v1.16 计划于 2019 年 9 月发布；要审计的不只是 YAML，还有自定义控制器、ingress controller 与 CD 系统这类会直接调用旧 API 的组件。
- Ingress 的 `extensions/v1beta1` 计划在 **v1.22** 才停止服务，且迁移只改 API 路径、字段不变。

## 导读

Kubernetes 的 API 一旦「废弃」并不会立刻消失，中间隔着若干个 release，真正让人出事的是删除那一刻——而这一刻在 v1.16 集中到来，一次性涉及六个内置资源。这篇文章把三件事说清楚了：哪些旧 apiVersion 会停止服务、每个资源该迁到哪个新版本、以及迁移时哪些默认值和字段语义会跟着变。它还给了两个可操作的抓手：用 `kubectl convert` 转换存量对象，用 `--runtime-config` 把资源关掉来提前暴露依赖。如果你的集群里还有引用 `extensions/v1beta1` 或 `apps/v1beta1` 的 YAML 与老版本 Helm chart，这篇是升级前必读。

---

随着 Kubernetes API 的演进，API 会被周期性地重组或升级。当 API 演进时，旧的 API 会被废弃，并最终被移除。

**v1.16** 版本将停止服务下列废弃的 API 版本，改用更新、更稳定的 API 版本：

- **extensions/v1beta1** API 版本中的 NetworkPolicy 不再被服务
  - 迁移到 **networking.k8s.io/v1** API 版本，自 v1.8 起可用。
    已持久化的数据可以通过新版本读取/更新。
- **extensions/v1beta1** API 版本中的 PodSecurityPolicy
  - 迁移到 **policy/v1beta1** API，自 v1.10 起可用。
    已持久化的数据可以通过新版本读取/更新。
- **extensions/v1beta1** 与 **apps/v1beta2** API 版本中的 DaemonSet 不再被服务
  - 迁移到 **apps/v1** API 版本，自 v1.9 起可用。
    已持久化的数据可以通过新版本读取/更新。
  - 值得注意的变化：
    - `spec.templateGeneration` 被移除
    - `spec.selector` 现在是必填项，且创建之后不可再修改；要用现有的 template label 作为 selector，才能做到无缝升级
    - `spec.updateStrategy.type` 现在默认是 `RollingUpdate`（`extensions/v1beta1` 中的默认值是 `OnDelete`）
- **extensions/v1beta1**、**apps/v1beta1** 与 **apps/v1beta2** API 版本中的 Deployment 不再被服务
  - 迁移到 **apps/v1** API 版本，自 v1.9 起可用。
    已持久化的数据可以通过新版本读取/更新。
  - 值得注意的变化：
    - `spec.rollbackTo` 被移除
    - `spec.selector` 现在是必填项，且创建之后不可再修改；要用现有的 template label 作为 selector，才能做到无缝升级
    - `spec.progressDeadlineSeconds` 现在默认是 `600` 秒（`extensions/v1beta1` 中的默认值是不设期限）
    - `spec.revisionHistoryLimit` 现在默认是 `10`（`apps/v1beta1` 中的默认值是 `2`，`extensions/v1beta1` 中的默认值是全部保留）
    - `maxSurge` 与 `maxUnavailable` 现在默认是 `25%`（`extensions/v1beta1` 中的默认值是 `1`）
- **apps/v1beta1** 与 **apps/v1beta2** API 版本中的 StatefulSet 不再被服务
  - 迁移到 **apps/v1** API 版本，自 v1.9 起可用。
    已持久化的数据可以通过新版本读取/更新。
  - 值得注意的变化：
    - `spec.selector` 现在是必填项，且创建之后不可再修改；要用现有的 template label 作为 selector，才能做到无缝升级
    - `spec.updateStrategy.type` 现在默认是 `RollingUpdate`（`apps/v1beta1` 中的默认值是 `OnDelete`）
- **extensions/v1beta1**、**apps/v1beta1** 与 **apps/v1beta2** API 版本中的 ReplicaSet 不再被服务
  - 迁移到 **apps/v1** API 版本，自 v1.9 起可用。
    已持久化的数据可以通过新版本读取/更新。
  - 值得注意的变化：
    - `spec.selector` 现在是必填项，且创建之后不可再修改；要用现有的 template label 作为 selector，才能做到无缝升级

换一个角度看这次移除：对象没有被删掉，消失的只是访问它的那条 URL。

{{< figure src="/images/posts/kubernetes/293-api-deprecations-in-1-16/01-api-version-paths.svg"
    caption="废弃 API 移除的实质：etcd 里只存一份内部表示，旧 apiVersion 只是一个即将关闭的读写入口；同一个对象改从新版本端点读出来仍然完好，字段语义按新 schema 解释。" >}}

把上面的对应关系压缩成一张表：

| 资源 | 停止服务的旧 API 版本 | 迁移到 | 新版本自 |
|------|----------------------|--------|---------|
| NetworkPolicy | `extensions/v1beta1` | `networking.k8s.io/v1` | v1.8 |
| PodSecurityPolicy | `extensions/v1beta1` | `policy/v1beta1` | v1.10 |
| DaemonSet | `extensions/v1beta1`、`apps/v1beta2` | `apps/v1` | v1.9 |
| Deployment | `extensions/v1beta1`、`apps/v1beta1`、`apps/v1beta2` | `apps/v1` | v1.9 |
| StatefulSet | `apps/v1beta1`、`apps/v1beta2` | `apps/v1` | v1.9 |
| ReplicaSet | `extensions/v1beta1`、`apps/v1beta1`、`apps/v1beta2` | `apps/v1` | v1.9 |
| Ingress（v1.22 起停止服务） | `extensions/v1beta1` | `networking.k8s.io/v1beta1` | v1.14 |

**v1.22** 版本将停止服务下列废弃的 API 版本，改用更新、更稳定的 API 版本：

- **extensions/v1beta1** API 版本中的 Ingress 将不再被服务
  - 迁移到 **networking.k8s.io/v1beta1** API 版本，自 v1.14 起可用。
    已持久化的数据可以通过新版本读取/更新。

## 该怎么做

Kubernetes 1.16 预计在 2019 年 9 月发布，所以现在就来审计你的配置与集成！

- 修改 YAML 文件，让它们引用更新的 API
- 更新自定义集成与控制器，让它们调用更新的 API
- 更新第三方工具（ingress controller、持续交付系统），让它们调用更新的 API

迁移到新的 Ingress API 只需要修改 API 路径，API 字段都保持不变。不过迁移其他资源（例如 Deployment）会因为字段变化而需要做一些改动。你可以用 `kubectl convert` 命令自动转换一个已有对象：`kubectl convert -f <file> --output-version <group>/<version>`。

举例来说，要把一个旧版 Deployment 转成 apps/v1，可以运行：`kubectl convert -f ./my-deployment.yaml --output-version apps/v1`。注意这可能用上并不理想的默认值。想了解某个具体资源，请查阅 Kubernetes 的 [API 参考](https://kubernetes.io/docs/reference/#api-reference)。

你可以通过以禁用上述资源的方式启动一个 apiserver 来测试你的集群，从而模拟即将到来的移除。把下面这个标志加到 apiserver 的启动参数里：

`--runtime-config=apps/v1beta1=false,apps/v1beta2=false,extensions/v1beta1/daemonsets=false,extensions/v1beta1/deployments=false,extensions/v1beta1/replicasets=false,extensions/v1beta1/networkpolicies=false,extensions/v1beta1/podsecuritypolicies=false`

## 想了解更多？

废弃公告会出现在 Kubernetes 的 release notes 里。你可以在 [1.14](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.14.md#deprecations) 与 [1.15](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.15.md#deprecations-and-removals) 的 release notes 里看到这些公告。

关于 Kubernetes API 以及其他 Kubernetes 组件的废弃策略，你可以阅读[我们的废弃策略文档](https://kubernetes.io/docs/reference/using-api/deprecation-policy/#deprecating-parts-of-the-api)。废弃策略会因组件而异（例如主 API 与运维 CLI），也会因成熟度而异（alpha、beta 或 GA）。

这些细节此前也在 kubernetes-dev 邮件列表上[公布过](https://groups.google.com/forum/#!topic/kubernetes-dev/je0rjyfTVyc)，伴随 Kubernetes 1.14 与 1.15 的发布。来自 Jordan Liggitt：

```
In case you missed it in the 1.15.0 release notes, the timelines for deprecated resources in the extensions/v1beta1, apps/v1beta1, and apps/v1beta2 API groups to no longer be served by default have been updated:

* NetworkPolicy resources will no longer be served from extensions/v1beta1 by default in v1.16. Migrate to the networking.k8s.io/v1 API, available since v1.8. Existing persisted data can be retrieved/updated via the networking.k8s.io/v1 API.
* PodSecurityPolicy resources will no longer be served from extensions/v1beta1 by default in v1.16. Migrate to the policy/v1beta1 API, available since v1.10. Existing persisted data can be retrieved/updated via the policy/v1beta1 API.
* DaemonSet, Deployment, StatefulSet, and ReplicaSet resources will no longer be served from extensions/v1beta1, apps/v1beta1, or apps/v1beta2 by default in v1.16. Migrate to the apps/v1 API, available since v1.9. Existing persisted data can be retrieved/updated via the apps/v1 API.

To start a v1.15.0 API server with these resources disabled to flush out dependencies on these deprecated APIs, and ensure your application/manifests will work properly against the v1.16 release, use the following --runtime-config argument:

--runtime-config=apps/v1beta1=false,apps/v1beta2=false,extensions/v1beta1/daemonsets=false,extensions/v1beta1/deployments=false,extensions/v1beta1/replicasets=false,extensions/v1beta1/networkpolicies=false,extensions/v1beta1/podsecuritypolicies=false
```

> 💡 **译注**：为什么「对象还在」却依然会炸？因为 `apiVersion` 不是对象的属性，而是**地址的一部分**。etcd 里存的 Deployment 只有一个内部表示，apiserver 负责把它按请求的版本编解码；旧端点被关掉之后，`kubectl apply -f old.yaml`、Helm chart 里的 `apiVersion: extensions/v1beta1`、乃至某个还在用旧 clientset 的 operator，请求会直接 404，而对象本身完好无损。所以这次迁移的重点不是搬数据，而是**把所有会发出旧 URL 的客户端找出来**——这也是为什么文章把「第三方工具」和「自定义控制器」单独列成一条，它们往往比 YAML 更晚被发现。另外 `kubectl convert` 之所以「可能用上不理想的默认值」，是因为它按新版本 schema 补默认值：你原来没写的 `maxUnavailable`，转换后就变成显式的 `25%`，行为可能与旧集群不同，转完要人工过一遍。

## 总结

- **v1.16 的移除面很宽**：六个内置资源、三个 API 组，凡是 1.9 之前风格的 YAML 都值得拿出来查一遍。
- **`spec.selector` 是迁移里最容易卡住的一条**：它既变成必填，又创建后不可变，所以老的 Deployment 必须在首次 apply 时就把 selector 写对，写错只能删掉重建。
- **默认值变化比字段删除更隐蔽**：`progressDeadlineSeconds`、`revisionHistoryLimit`、`maxSurge`/`maxUnavailable` 都换了默认值，滚动更新的节奏会跟着变，升级窗口比平时更长或更短都不奇怪。
- **Ingress 不用急着改**：`extensions/v1beta1` 的 Ingress 到 v1.22 才停止服务，而且 API 路径之外没有字段变化，优先级可以排在六个 v1.16 资源之后。
- **两个验证抓手**：`kubectl convert` 处理存量对象，`--runtime-config` 关闭资源做一次空跑，后者更能暴露运行时依赖。
- **一句话**：废弃策略给了足够长的缓冲期，但缓冲期结束是按 release 一次性生效的，不会因为你没准备好而推迟。
