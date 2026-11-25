# Kubernetes：如何自动发现并处理已弃用的 API

> 原文标题：Kubernetes: How to automatically detect and deal with deprecated APIs
> 原文链接：https://www.cncf.io/blog/2020/09/01/kubernetes-how-to-automatically-detect-and-deal-with-deprecated-apis-2/
> 发布日期：2020-09-01
> 原文作者：Stepan Stipl（DoiT International 高级云架构师，原文首发于 DoiT International 博客）

---

## 核心要点

- Kubernetes 1.16 彻底移除了六个 API Group/Version 组合：Deployment、NetworkPolicy、PodSecurityPolicy、DaemonSet、StatefulSet、ReplicaSet 的 `extensions/v1beta1`、`apps/v1beta1`、`apps/v1beta2` 旧版本，再用它们创建资源会直接失败。
- 难点在于「某个资源最初是用哪个 apiVersion 创建的」通常查不到：API Server 会把它转换成首选的存储版本存下来。
- 破解办法是利用 kubectl 写入的 `kubectl.kubernetes.io/last-applied-configuration` 注解，或 Helm 存成 ConfigMap/Secret 的原始 manifest。
- 工具是 kube-no-trouble（`kubent`），一条 `sh -c "$(curl -sSL 'https://git.io/install-kubent')"` 装到 `/usr/local/bin`，它会连集群、扫描、打印受影响资源摘要，`-f json` 可输出 JSON 供 CI/CD 消费。
- 不要只改 `apiVersion`：很多默认值在版本间变了，例如 StatefulSet 的 `updateStrategy.type` 从 `OnDelete` 变为 `RollingUpdate`，行为截然不同。
- 最稳妥的迁移方式是「从 API 取回已被正确转换的新版本」：`kubectl get ingress.v1beta1.extensions -o yaml` 这种全限定写法可以指定 API 版本；旧的 `kubectl convert` 已弃用且不保证按新默认值转换。

## 导读

这篇讲的是一个具体而容易误判的运维问题：Kubernetes 1.16 移除旧 API 之后，怎么在故障发生前找出集群里还在用旧 API 的资源。作者先说明为什么「查清单文件」这条路不可靠（多团队、清单不集中、以及 API Server 会统一转存），再给出可利用的线索（last-applied-configuration 注解、Helm 存储的 manifest）和工具（kubent）。最后一段是全文最有价值的部分：为什么「只把 apiVersion 改掉」是错的，以及为什么「从 API 读回新版本」更安全。读完你能自己完成一次 1.16 升级前的 API 排查与迁移。

---

*Kubernetes 1.16 已经可用一段时间，并开始在许多托管 Kubernetes 平台上逐步铺开，你可能已经听说过 API 弃用这件事。虽然处理起来相当简单，但如果放任不管，这个变化可能严重扰乱你的服务。*

## API 弃用——这是什么？

随着 Kubernetes 的功能集演进，API 也必须演进以支撑这种变化。系统里有一套规则来保证兼容性与稳定性¹。它不是每个版本都会发生，但最终你总得改用新的 API 版本与格式，因为旧版本不再被支持。

## 为什么这在 1.16 版本里很重要？

有几个被弃用的 API 在过去几个 K8s 版本里被保留着，最终在 Kubernetes 1.16 版本中被彻底移除。即以下 API Group 与版本：

- Deployment — `extensions/v1beta1`、`apps/v1beta1` 和 `apps/v1beta2`
- NetworkPolicy — `extensions/v1beta1`
- PodSecurityPolicy — `extensions/v1beta1`
- DaemonSet — `extensions/v1beta1` 和 `apps/v1beta2`
- StatefulSet — `apps/v1beta1` 和 `apps/v1beta2`
- ReplicaSet — `extensions/v1beta1`、`apps/v1beta1` 和 `apps/v1beta2`

如果你在 1.16 上尝试用这些版本中的任何一个创建资源，操作会直接失败。

## 如何确认我是否受影响？

你可以手动翻一遍所有 manifest，但那会相当耗时。很容易漏掉一些；如果你有多个团队往同一个集群部署，或者你根本没有把所有当前 manifest 集中在一个地方，这种做法就非常不实用。这正是 Kube-No-Trouble（又名 **kubent**）能帮上忙的地方。

## 关键点在哪？

关于某个资源是用哪个 API 版本创建的，这类信息通常无法获取，因为资源在内部总是被转换成首选的存储版本（preferred storage version）并以此存储。**不过**，如果你用 kubectl 或 Helm 部署资源，原始 manifest 也会被存进集群里，于是我们就可以利用这一点²。

> 💡 **译注**：为什么 API 里查不到「当初用的版本」？因为 API Server 对所有版本共用同一个底层对象——同一个 Deployment 无论你用 `extensions/v1beta1` 还是 `apps/v1` 提交，落到 etcd 里都只有一份，按该资源的首选存储版本序列化。`apiVersion` 只是请求/响应时的编解码约定，不是对象属性。这也解释了为什么 kubent 必须绕着集群走：它读的是 `kubectl.kubernetes.io/last-applied-configuration` 这个注解里保存的**原始提交内容**，或者 Helm 存在自己 release Secret 里的 manifest——两者都是「部署工具留的副本」，不是 API 的记账。反过来说，用 `kubectl create`、`helm template | kubectl apply --server-side`（不带 last-applied）、或由 operator 直接创建的资源，就没有这份副本可查。

## 如何解决弃用带来的麻烦

最简单的安装方式是：

```bash
sh -c "$(curl -sSL 'https://git.io/install-kubent')"
```

这会把最新版本的 **kubent** 安装到 `/usr/local/bin`³。

把 kubectl 的当前 context 指向你要检查的集群，然后运行 `kubent` 工具：

```
Fig. 1: Sample output of kubent run
```

（原文此处为一张 kubent 运行输出的截图，未随正文转载。）

kubent 会连上你的集群，获取所有可能受影响的资源，扫描并打印出受影响资源的摘要。

你也可以用 `-f json` 标志拿到 JSON 格式的输出，如果你想把检查集成到 CI/CD 流水线里、或者想进一步处理结果，这种格式更合适。关于可用配置项的更多细节，见 [doitintl/kube-no-trouble](https://github.com/doitintl/kube-no-trouble) 仓库的 README。

# 检测到的资源该怎么处理？

有些情况下，只需要改一下 manifest 里的 `apiVersion`；但另一些情况下结构可能已经变了，需要相应调整。同时要注意，版本之间有很多默认值变了⁴，所以只改 apiVersion 再应用同一份 manifest，你会得到不同结果。例如 StatefulSet 的 `updateStrategy.type` 从 `OnDelete` 变成了 `RollingUpdate`，导致行为差别很大。

以前常用的 `kubectl convert` 命令现在已被弃用，而且考虑到前面提到的默认值变化，它可能无法正确转换你的资源。

可能最好的办法是：直接把资源 apply（如果你已经用 `kubent` 检测到了它们，那你手上已经有了），然后从 API 取回新版本。这样能确保资源被正确转换成新版本。你可能注意到 kubectl 在返回哪个版本这件事上有些不那么确定。要请求特定的 API 版本，请使用完整写法：

```bash
kubectl get ingress.v1beta1.extensions -o yaml
```

下图是这条排查链路的走向：

{{< figure src="/images/posts/cncf/079-kubernetes-how-to-automatically-detect-and-deal-with-deprecated-apis-2/01-flow.svg" caption="kubent 并不去读你的 Git 仓库，而是回到集群里找「部署时留下的原始 manifest」——kubectl 的 last-applied-configuration 注解或 Helm 存下的 ConfigMap/Secret；拿到旧 apiVersion 之后，迁移方向不是「手改 apiVersion」，而是让 API Server 把资源转换成新版本再读回。" >}}

# 欢迎反馈！

希望这能帮你在这些弃用 API 给你造成麻烦之前，发现并处理掉 Kubernetes 集群里的相关用法。

[**kubent**](https://github.com/doitintl/kube-no-trouble) 这个工具还很早期，我很想听听任何意见、建议，以及它是否对你有用。一路顺风！⛵⛵⛵

- **[1]** *Kubernetes 的*[*弃用策略*](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)*文档规定了系统中不同部分如何被废弃和移除。*
- **[2]** *具体形式是：kubectl 的情况为 `kubectl.kubernetes.io/last-applied-configuration` 注解，Helm 的情况为 ConfigMap 或 Secret。*
- **[3]** *如果你和我一样，不信任别人随手发在博客里的脚本，可以下载适合你平台的*[*最新 release*](https://github.com/doitintl/kube-no-trouble/releases/latest)*，解压到你喜欢的任何位置。*
- **[4]** *关于这一点，David Schweikert 有一篇好文章：*[*Kubernetes 1.16 API deprecations and changed defaults*](https://medium.com/google-cloud/kubernetes-1-16-api-deprecations-and-changed-defaults-e53ccc5c73d5)*。*

## 延伸阅读：

- [Kube-No-Trouble](https://github.com/doitintl/kube-no-trouble) — **kubent** 的 GitHub 仓库
- [Deprecated APIs Removed In 1.16: Here's What You Need To Know](https://kubernetes.io/blog/2019/07/18/api-deprecations-in-1-16/) —— Vallery Lancey 的博客文章

## 总结

- 排查的可行性依赖一个副作用：`kubectl apply` 会把上一次应用的清单完整写进 `last-applied-configuration` 注解，Helm 则存在自己的 release Secret/ConfigMap 里。没有这些痕迹的资源（比如用 `kubectl create` 直接建的、或被其他控制器创建的）无法用 kubent 反查，这是它的边界。
- 「只改 apiVersion」是最容易踩的坑：版本升级常伴随默认值变化，StatefulSet 的 `updateStrategy.type` 从 `OnDelete` 变 `RollingUpdate` 会让原本靠手动删除 Pod 触发的更新突然变成自动滚动。
- 更稳的迁移路径是让 API Server 做转换再读回（`kubectl get <resource>.<version>.<group> -o yaml`），而不是依赖已弃用的 `kubectl convert`。
- 注意 1.16 的特殊性：它对 `extensions/v1beta1` 下若干资源是**移除**而不是弃用警告，所以「先观察一段时间」的策略在 1.16 上直接失效——升级即失败。
- 落地建议：把 `kubent -f json` 挂到升级前的流水线门禁里，并在集群里保留一份可追溯的部署来源（GitOps 或 Helm），否则下次弃用潮来时你仍然无从查起。
