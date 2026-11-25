# Argo Rollouts 1.6 发布

> 原文标题：Argo rollouts 1.6 release
> 原文链接：https://www.cncf.io/blog/2023/09/07/argo-rollouts-1-6-release/
> 发布日期：2023-09-07
> 原文作者：Zach Aller

---

## 核心要点

- 1.6 共有 **33 位贡献者**（其中 **22 位是首次贡献**）、**134 个 commit**，整体定位为一个以维护为主的版本。
- `trafficRouting.alb.ingresses` 改为**数组**，一个 Rollout 现在可以同时管理多个 ALB Ingress，不再受「只能管一个 ALB」的限制。
- 新增控制器参数 `--self-service-notification-enabled`：开启后 controller 改为到 **Rollout 自己所在的 namespace** 查找 `argo-rollouts-notification-configmap` 与 `argo-rollouts-notification-secret`，通知配置从集群管理员下放到业务团队。
- Rollouts Dashboard 重做视觉与交互：对齐 Argo CD 的 logo 与头部、引入 Ant Design 组件、移除对 Argo UI V2 的依赖，Rollout 详情页的 Steps 区域现在可以占满整个纵向空间。
- 发布产物开始提供 **SLSA Level 3** attestation，用户可以验证控制器二进制确由 Argo Rollouts 团队的 GitHub Runner 构建、未被外部篡改。
- **破坏性变更**：`controller_clientset_k8s_request_total` 的标签不再包含 Events 与 ReplicaSets 的资源名——这些名字里带生成的哈希，会造成极高的基数。

## 导读

这是一篇节奏很快的版本发布说明：Argo Rollouts 1.6 没有引入新的发布策略原语，而是把生产里最常卡住的两个工程问题修了——一是安全合规要求内外网流量走不同 ALB 时，旧版本只能管理单个 ingress；二是集群级部署时，各个团队没法自己配置通知。前者靠把 `ingresses` 从单值改成数组解决，后者靠在控制器上开一个开关，把配置查找范围下沉到 Rollout 所在的 namespace。此外这个版本还补齐了供应链安全（SLSA L3 attestation）与 Dashboard 的可用性。如果你在多团队共享一个 Rollouts controller，或者被「灰度期间通知发不出去」困扰过，这两项改动值得优先评估。

---

欢迎 [Argo Rollouts 1.6](https://github.com/argoproj/argo-rollouts/releases/tag/v1.6.0)！这个版本有 33 位贡献者，其中 22 位是首次贡献，共包含 134 个 commit。感谢所有贡献者！这个版本整体上偏向维护型发布，不过我们还是来看看其中几项关键内容。

## 支持多个 ALB Ingress

安全和合规要求常常需要为内部流量与外部流量分别使用不同的 ALB，这在过去会给 Argo Rollouts 带来麻烦，因为我们只能管理单个 ALB。从 1.6 开始，你可以传入一个 ingress 资源数组来管理。

```yaml
trafficRouting:
  alb:
    ingresses:
    - alb-rollout-multi-ingress-1
    - alb-rollout-multi-ingress-2
    rootService: alb-rollout-root
    servicePort: 80
```

多个入口共享同一个 `rootService`，再由 ALB 按权重把流量分给 stable 与 canary：

{{< figure src="/images/posts/cncf/513-argo-rollouts-1-6-release/01-multi-alb-ingress.svg"
    caption="1.6 的多 ingress 模型：Rollout 在 trafficRouting.alb.ingresses 里声明多个 ALB Ingress，它们共用同一个 rootService，由 ALB 按权重把流量分给 stable 与 canary 两个 Service。" >}}

贡献者：[n888](https://github.com/n888)

## 通知配置自助化

Argo Rollouts 现在允许团队自助配置通知。在 1.6 之前，如果 Argo Rollouts 以集群级别运行，那么只有「管理员」，或者对 Rollouts controller 所在 namespace 有权限的团队成员，才能配置通知用的 configmap 与 secret。这使得团队根本无法配置自己的 trigger、template 以及发送通知所需的 secret。

从 1.6 开始，用户可以通过控制器上的一个 CLI 参数开启该特性：`--self-service-notification-enabled`。开启后，控制器会到 Rollout 资源自身所在的 namespace 里查找名为 `argo-rollouts-notification-configmap` 的 configmap 和名为 `argo-rollouts-notification-secret` 的 secret。这样团队就可以在 namespace 边界内自行配置。

{{< figure src="/images/posts/cncf/513-argo-rollouts-1-6-release/02-self-service-notification.svg"
    caption="通知配置的查找范围变化：1.6 之前只认控制器所在 namespace、由管理员统一维护；1.6 之后 controller 到 Rollout 自己的 namespace 里找同名 configmap 与 secret，团队可以自助配置。" >}}

贡献者：[Zach Aller](https://github.com/zachaller) 与 [May Zhang](https://github.com/mayzhang2000)

> 💡 **译注**：这里的关键不是「多了一个参数」，而是运维权限边界的挪动。集群级部署的 Rollouts controller 通常只由平台团队维护，而通知配置里往往包含 Slack token、webhook 地址这类既敏感又需要业务团队自己调整的东西。把 configmap / secret 的查找位置从「controller 的 namespace」改为「Rollout 的 namespace」，等于把这份配置的所有权还给了它的使用者，平台团队不必再当人工中转。代价是每个 namespace 都要自己维护这份配置，漏配时通知会静默失效。

## Rollouts Dashboard UI 刷新

Rollout Dashboard 在 1.6 里做了一次不错的翻新，包含许多可用性上的小改进以及主题变化。原文附有几张展示部分改动的截图；这里列出其中一些变化，顺便一窥新 UI：

- 更新 logo 与头部（与 Argo CD 界面保持一致）
- 引入 Ant Design 组件
- 改进 namespace 选择器与整体布局
- 「Search」改名为「Filter」
- 改进容器编辑界面
- 改进按钮与操作确认（点击时按钮不再改变宽度）
- 健康状态图标增加 tooltip，含义更清晰
- 改进单个 Rollout 视图的布局：Steps 区域大得多，可以占满整个纵向空间
- 对过长的 ReplicaSet 名称从中间截断
- 把橙色描边改为蓝色
- 移除对 Argo UI V2 的依赖
- 修复导航到 Rollout 详情页后字母「L」失效的问题

贡献者：[Remington Breeze](https://github.com/rbreeze)

## 为发布产物生成 attestation

Argo Rollouts 跟随 Argo CD 的脚步——感谢 Justin Marquis 的出色工作——现在为发布产物提供了 [SLSA Level 3](https://slsa.dev/spec/v1.0/) 级别的 attestation。关于 Rollouts 支持的构建产物校验特性，可以在[这里](https://argo-rollouts.readthedocs.io/en/latest/security/signed-release-assets/)了解更多。这使得用户可以验证自己运行的控制器版本确实是在 Argo Rollouts 团队控制的 GitHub Runner 上构建的，没有被任何外部实体篡改。

贡献者：[Justin Marquis](https://github.com/34fathombelow)

## 插件更新

流量路由与指标提供者（metric provider）的插件仍在持续获得贡献。自上个版本以来我们新增了几个流量路由插件，首批插件的功能集也在不断完善。你可以在[这里](https://github.com/argoproj-labs?q=rollouts-plugin-&type=all&language=&sort=)查看它们；如果你想贡献一个插件，欢迎在 Slack 上联系我们，或者提交一个 GitHub issue。

## 破坏性变更提醒

`controller_clientset_k8s_request_total` 的指标标签发生了变化，不再包含 Events 与 ReplicaSets 的资源名。这些名字里含有生成的哈希，会造成极高的基数。

还有几个指标同样基数很高，但这两个是问题最严重的；我们希望随着时间推移逐步改善其中部分指标的基数。

> 💡 **译注**：为什么「带上资源名」会成为问题？Prometheus 的时间序列由指标名加一组标签值唯一确定，每出现一种新的标签组合就要多存一条 series。ReplicaSet 的名字形如 `myapp-7d9f8c5b6d`，每次发布都会生成新的哈希后缀，而 Event 名字通常还带时间戳或随机 ID。这些值进入标签后，等于每次发版都往监控里灌一批只写一次、永不复用的 series，几个月就能把指标存储撑到膨胀甚至 OOM。把高基数字段从标签里移除、需要时再通过日志或事件 API 查询，是更稳妥的做法。

## 完整变更

这个版本里还有很多细小的改进与变更，完整细节可以在[这里](https://github.com/argoproj/argo-rollouts/compare/v1.5.1...v1.6.0-rc1)以及 [changelog](https://github.com/argoproj/argo-rollouts/blob/master/CHANGELOG.md) 中查看。

---

## 总结

- **1.6 是「修痛点」而不是「加概念」的版本。** 没有新的部署策略类型，改动集中在多 ALB、通知权限、Dashboard 与供应链安全这四件生产环境里的实际阻塞点。
- **多 ALB Ingress 是为合规场景准备的。** `ingresses` 从单值改为数组后，内外网分离的 ALB 架构可以继续用 Argo Rollouts 做灰度，而不必为了满足安全要求退回手写 Deployment 流程。
- **`--self-service-notification-enabled` 改变了责任边界。** 它不是一个纯功能开关，而是把通知配置的所有权从平台团队转移到业务团队；升级前要确认各 namespace 都备好了同名 configmap 与 secret，否则通知会静默丢失。
- **指标基数是这次唯一的破坏性变更。** 如果现有告警或看板依赖 `controller_clientset_k8s_request_total` 上的资源名标签做过滤，需要在升级前先改掉，否则相关面板会直接空掉。
- **SLSA L3 attestation 把「你跑的二进制从哪来」变成可验证的问题。** 对受监管环境来说，这一项的价值往往比 UI 改进高得多。

一句话概括：1.6 让 Argo Rollouts 更适合「一个 controller 服务多个团队、多个 ALB」的真实企业拓扑，同时用一次破坏性变更提醒大家别再把高基数名字塞进指标标签。
