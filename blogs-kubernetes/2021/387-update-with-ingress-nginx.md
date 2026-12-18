# 让 NGINX-Ingress 改用稳定的 Ingress API

> 原文标题：Updating NGINX-Ingress to use the stable Ingress API
> 原文链接：https://kubernetes.io/blog/2021/07/26/update-with-ingress-nginx/
> 发布日期：2021-07-26
> 原文作者：James Strong、Ricardo Katz

---

## 核心要点

- Kubernetes 1.22 移除了 `networking.k8s.io/v1beta1` 版 [IngressClass](https://kubernetes.io/docs/concepts/services-networking/ingress/#ingress-class)，以及 [Ingress](https://kubernetes.io/docs/concepts/services-networking/ingress/) 的所有 beta 版本（`extensions/v1beta1` 与 `networking.k8s.io/v1beta1`），只剩稳定的 v1 可用。
- Ingress-NGINX **v0.47.0** 是面向 1.21 及更早集群的收尾版本，它**不能**跑在 Kubernetes 1.22 上。
- 要支持 1.22，需要 Ingress-NGINX **v1.0.0-alpha.2**；SIG Network 承诺 1.22 发布后继续支持旧版本六个月。
- 1.19 集群的修复只提供到 1.22.0 发布后六个月为止，之后按需响应——主要看安全问题和崩溃。
- 升级路线只有三步：先升到 v0.47.0；1.22 发布后切到支持稳定 Ingress/IngressClass API 的版本；在 1.19 及以上集群上试 v1.0.0-alpha.2 并把问题报到 GitHub。

## 导读

Kubernetes 1.22 一次性删掉了 Ingress 与 IngressClass 的全部 beta API，这对使用者来说往往只是一个 YAML 里的 `apiVersion` 字段，但对 Ingress-NGINX 这样的实现方而言，意味着控制器内部要改走另一套 API 定义。这篇文章由参与该迁移的两位维护者撰写，说明 SIG Network 决定的版本支持矩阵、v0.47.0 为什么划在 1.22 之前，以及用户该按什么顺序升级。读完可以判断自己手上的集群该配哪个 Ingress-NGINX 版本，以及老版本还能拿到多久的修复。

---

与所有 Kubernetes API 一样，一个 API 从创建、维护到最终在 GA 之后被废弃，有一套固定流程。`networking.k8s.io` API 组也不例外。即将发布的 Kubernetes 1.22 会移除若干与网络相关的废弃 API：

- `networking.k8s.io/v1beta1` 版 [IngressClass](https://kubernetes.io/docs/concepts/services-networking/ingress/#ingress-class)
- [Ingress](https://kubernetes.io/docs/concepts/services-networking/ingress/) 的所有 beta 版本：`extensions/v1beta1` 和 `networking.k8s.io/v1beta1`

在 v1.22 集群上，你仍然可以通过稳定的 v1 API 访问 Ingress 和 IngressClass 对象，但通过它们的 beta API 访问就不行了。这项变更从 [2017 年](https://github.com/kubernetes/kubernetes/issues/43214)、[2019 年](https://kubernetes.io/blog/2019/07/18/api-deprecations-in-1-16/)的 1.16 API 废弃讨论开始，最近又落在 KEP-1453：[Graduate Ingress API to GA](https://github.com/kubernetes/enhancements/tree/master/keps/sig-network/1453-ingress-api#122)。

在社区会议上，网络 Special Interest Group 决定继续用 Ingress-NGINX 0.47.0 支持低于 1.22 的 Kubernetes 版本。对 Ingress-NGINX 的支持将在 Kubernetes 1.22 发布后再延续六个月。之后 Ingress-NGINX 的其他 bug 修复与 CVE 将按需处理。

Ingress-NGINX 会为这种模式维护独立的分支与发布，做法与 Kubernetes 项目本身一致。Ingress-NGINX 未来的版本将跟踪并支持最新版本的 Kubernetes。

Ingress NGINX 与 Kubernetes 版本的兼容关系如下：

| Kubernetes 版本 | Ingress-NGINX 版本 | 备注 |
| --- | --- | --- |
| v1.22 | v1.0.0-alpha.2 | 包含新特性与 bug 修复。 |
| v1.21 | v0.47.x | 仅修 bug，且只针对安全问题或崩溃。未公布终止支持日期。 |
| v1.20 | v0.47.x | 仅修 bug，且只针对安全问题或崩溃。未公布终止支持日期。 |
| v1.19 | v0.47.x | 仅修 bug，且只针对安全问题或崩溃。只提供到 Kubernetes v1.22.0 发布后六个月。 |

由于 Kubernetes 1.22 的变更，**v0.47.0** 无法与 Kubernetes 1.22 配合工作。

## 你需要做什么

团队目前正在把 ingress-nginx 升级到支持 v1 迁移，进度可以[在这里](https://github.com/kubernetes/ingress-nginx/pull/7156)跟踪。
在 Ingress v1 的支持工作完成之前，我们不会对 `ingress-nginx` 做功能改进。

在此之前，为了确保不出现兼容性问题：

- 升级到最新版本的 Ingress-NGINX；当前是
  [v0.47.0](https://github.com/kubernetes/ingress-nginx/releases/tag/controller-v0.47.0)
- Kubernetes 1.22 发布后，确认你使用的 Ingress-NGINX 版本已支持 Ingress 与 IngressClass 的稳定 API。
- 在 1.19 及以上版本的集群上测试 Ingress-NGINX v1.0.0-alpha.2，并把问题报到项目的 GitHub 页面。

欢迎社区在这项工作中提供反馈和支持。Ingress-NGINX 子项目定期召开社区会议，讨论这件事以及项目面临的其他问题。想了解该子项目的更多信息，请见 [SIG Network](https://github.com/kubernetes/community/tree/master/sig-network)。

> 💡 **译注**：为什么 v0.47.0 要「牺牲」在 1.22 之前？因为 Ingress-NGINX 控制器是直接对着 `networking.k8s.io` 里的 Go 类型编译并 watch 资源的，API 版本一删，控制器里的 list/watch 路径就指向了不存在的端点，光是「能创建对象」并不够。所以 SIG Network 选择用分支 + 双发布的方式把新旧集群隔开：旧分支只发安全修复（降低维护成本与回归风险），新分支则跟着稳定 API 走。这也是 Kubernetes 生态里 API 废弃的典型代价——废弃发生在 API 层，成本却落在所有实现方和用户的升级窗口上。

---

## 总结

- **1.22 的删除清单**：IngressClass（`networking.k8s.io/v1beta1`）、Ingress（`extensions/v1beta1`、`networking.k8s.io/v1beta1`）。集群里的存量对象不受影响，但只能通过 v1 访问。
- **版本配对是硬约束**：1.22 集群必须用 v1.0.0-alpha.2；1.19–1.21 集群继续用 v0.47.x。错配的后果是控制器无法工作，不是功能退化。
- **支持期要按版本算**：1.20/1.21 的 v0.47.x 没有公布终止日期；1.19 的支持截止于 1.22.0 发布后六个月。别把「仍在收 bug 修复」误读为「仍在维护」。
- **迁移顺序不能反**：先在旧集群升到 v0.47.0，等 1.22 发布后再切到新版；提前把 1.22 的控制器塞进旧集群，或把 v0.47.0 塞进 1.22 集群，都会出问题。
- **alpha 版本仍需验证**：v1.0.0-alpha.2 允许在 1.19+ 集群上先行测试，反馈路径是项目 GitHub；这个窗口正是用来暴露问题的。
