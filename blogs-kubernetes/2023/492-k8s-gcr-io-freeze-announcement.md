# k8s.gcr.io 镜像仓库将于 2023 年 4 月 3 日起冻结

> 原文标题：k8s.gcr.io Image Registry Will Be Frozen From the 3rd of April 2023
> 原文链接：https://kubernetes.io/blog/2023/02/06/k8s-gcr-io-freeze-announcement/
> 发布日期：2023-02-06
> 原文作者：Mahamed Ali (Rackspace Technology)

---

## 核心要点

- 2023 年 4 月 3 日起，旧仓库 `k8s.gcr.io` 冻结，Kubernetes 及相关子项目不再向它推送任何新镜像，社区自有的 `registry.k8s.io` 全面接替。
- Kubernetes **1.27 不会发布到旧仓库**；1.24、1.25、1.26 从 4 月起也不再推送补丁版本。
- 旧仓库上的最后一批版本已明确：1.23.18、1.24.12、1.25.8、1.26.3（1.23 在冻结前就已 EOL）。
- 从 1.25 起默认镜像仓库已是 `registry.k8s.io`；`kubeadm` 与 `kubelet` 仍可覆盖该值，但 4 月后指向 `k8s.gcr.io` 会因镜像不存在而拉取失败。
- 冻结影响的是**拉取**，不是已运行的工作负载：需要动手改的是清单、Helm chart、自建工具链里硬编码的仓库地址。
- 对网络受限环境，官方建议自建镜像仓库镜像（mirror），部分云厂商也提供托管方案。

## 导读

这不是一次「功能下线」，而是镜像分发基础设施的一次切换：`k8s.gcr.io`（历史上由 Google 托管）把接力棒交给 CNCF 社区共有的 `registry.k8s.io`。切换本身在几个月前就已经完成 GA，这篇文章宣布的是切换的**终点**——旧仓库停止收新镜像的具体日期与最后一批版本号。它对企业运维的直接意义只有一句话：如果哪天你的清单里还写着 `k8s.gcr.io/...`，升级到 1.27 或后续补丁版本时会直接 `ImagePullBackOff`。文中给出的排查命令能一次性列出全集群 Pod 实际引用的镜像，值得在冻结日之前跑一遍。

---

Kubernetes 项目运营着一个社区自有的镜像仓库 `registry.k8s.io`，用来托管项目的容器镜像。2023 年 4 月 3 日，旧仓库 `k8s.gcr.io` 将被冻结，Kubernetes 及相关子项目不再向旧仓库推送新镜像。

`registry.k8s.io` 取代了旧仓库，并已在过去几个月里正式可用（GA）。我们曾发布一篇[博客](https://kubernetes.io/blog/2022/11/28/registry-k8s-io-faster-cheaper-ga/)说明它对社区和 Kubernetes 项目的好处，那篇文章也预告了未来版本的 Kubernetes 将不再出现在旧仓库中。现在，那个时间点到了。

这次变更对贡献者意味着什么：

- 如果你是某个子项目的 maintainer，你需要更新自己的 manifest 和 Helm chart，改用新仓库。

这次变更对最终用户意味着什么：

- Kubernetes 1.27 版本不会发布到旧仓库。
- 1.24、1.25 和 1.26 的补丁版本从 4 月起不再发布到旧仓库。关于旧仓库上的最后一批补丁版本，请阅读下方时间线。
- 从 1.25 开始，默认镜像仓库已设为 `registry.k8s.io`。该值在 `kubeadm` 与 `kubelet` 中可覆盖，但把它设成 `k8s.gcr.io` 在 4 月之后的新版本上会失败，因为这些镜像不在旧仓库里。
- 如果你想提升集群可靠性、摆脱对社区自有仓库的依赖，或者你的 Kubernetes 运行在外部流量受限的网络中，应考虑自建本地镜像仓库镜像（mirror）。一些云厂商可能提供托管方案。

> 💡 **译注**：为什么冻结的是「推送」却会影响「拉取」？因为镜像仓库里存的是一份份固定 tag 的 manifest，冻结之后旧仓库里的既有 tag 依然可以拉取——出问题的是**新 tag**。也就是说，1.26.3 之前的所有镜像你照旧能拉，但 1.26.4、1.27.0 之类根本不存在于 `k8s.gcr.io`。所以受影响的是「升级」这个动作，而不是「现在正在跑的东西」。这也是为什么运维动作应该对齐到版本升级窗口，而不是死盯 4 月 3 日这个日期。

## 变更时间线

- `k8s.gcr.io` 将于 2023 年 4 月 3 日冻结
- 1.27 预计于 2023 年 4 月 12 日发布
- 1.23 在 `k8s.gcr.io` 上的最后一个版本是 1.23.18（1.23 在冻结之前就已到达生命周期终点）
- 1.24 在 `k8s.gcr.io` 上的最后一个版本是 1.24.12
- 1.25 在 `k8s.gcr.io` 上的最后一个版本是 1.25.8
- 1.26 在 `k8s.gcr.io` 上的最后一个版本是 1.26.3

## 接下来做什么

请确认你的集群不依赖旧镜像仓库。例如，你可以运行下面这条命令列出 Pod 使用的镜像：

```
kubectl get pods --all-namespaces -o jsonpath="{.items[*].spec.containers[*].image}" |\
tr -s '[[:space:]]' '\n' |\
sort |\
uniq -c
```

可能还存在对旧镜像仓库的其他依赖。请务必检查所有潜在依赖，以保证集群健康且保持更新。

## 致谢

**改变是困难的**，但演进我们的镜像服务平台对于确保项目可持续的未来是必要的。我们努力让每一位 Kubernetes 使用者获得更好的体验。来自社区各个角落的许多贡献者长期努力工作，确保我们做出尽可能好的决策、执行计划，并尽力把这些计划沟通清楚。

感谢 SIG K8s Infra 的 Aaron Crickenberger、Arnaud Meukam、Benjamin Elder、Caleb Woodbine、Davanum Srinivas、Mahamed Ali 和 Tim Hockin；SIG Node 的 Brian McQueen 和 Sergey Kanzhelev；SIG Cluster Lifecycle 的 Lubomir Ivanov；SIG Release 的 Adolfo García Veytia、Jeremy Rickard、Sascha Grunert 和 Stephen Augustus；SIG Contribex 的 Bob Killen 和 Kaslin Fields；以及安全响应委员会（Security Response Committee）的 Tim Allclair。同时也要非常感谢我们与云厂商合作伙伴之间的联络人：来自 Amazon 的 Jay Pipes 与来自 Google 的 Jon Johnson Jr.。

---

## 总结

- **冻结的语义要读准**：旧仓库只是停止接收新镜像，已有 tag 仍然可拉。真正的风险点是「升级到 1.26.3 之后的版本」，而不是「4 月 3 日之后集群就起不来」。
- **最需要改的是清单，不是集群**：Hard-code 了 `k8s.gcr.io` 的 Deployment、Helm chart、CI 脚本、离线镜像清单都是待办项；`kubectl get pods ... jsonpath` 那条命令能一次性把它们找出来。
- **覆盖默认值要小心**：即使 1.25 起默认是 `registry.k8s.io`，只要有人显式把 `kubeadm` / `kubelet` 的镜像仓库改回 `k8s.gcr.io`，4 月之后就会踩空。
- **网络受限环境有额外动作**：官方推荐自建 mirror，这既是可靠性手段（避免依赖社区仓库的可用性），也是合规手段（避免出网拉取）。
- **版本支持窗口与仓库切换是两件事**：1.23 在冻结前进了 EOL，说明「旧仓库的最后版本」对每个分支并不等于「该分支的最后一个版本」，升级规划要同时看 EOL 时间表。

