# 11 分钟，零人工：在 Kairos 上构建自愈的 Kubernetes 升级流水线

> 原文标题：Eleven minutes, zero humans: Building a self-healing Kubernetes upgrade pipeline on Kairos
> 原文链接：https://www.cncf.io/blog/2026/08/14/eleven-minutes-zero-humans-building-a-self-healing-kubernetes-upgrade-pipeline-on-kairos/
> 发布日期：2026-08-14
> 原文作者：Olivier Calzi，CNCF Golden Kubestronaut

---

## 核心要点

- 一次真实的控制面升级全程 11 分钟：从 PR 合并到三个节点全部跑上 kernel 7.1.0-hadron，合并后人工介入为零，etcd 仲裁一次都没破，业务中断为零。
- 关键修复只有一行：`NodeOpUpgrade` 的 `concurrency: 0` 不是「一次一个节点」，而是**全部同时重启**——改成 `concurrency: 1` 之后才有串行升级。
- 六个工具各司其职：Renovate 开 PR、Gitea 存清单、Kyverno 卡镜像前缀、Cosign 验签、ArgoCD 做 GitOps 同步、kairos-operator 执行节点升级。
- `NodeOpUpgrade` 是一次性 CR：改 `spec.image` 对已完成的 CR 无效，必须让 Renovate 同时改 `metadata.name`，逼 ArgoCD 删旧建新，这才是真正的触发器。
- Renovate 的 `extractVersionTemplate` 字段并不存在于 custom manager schema 中，会静默失效——必须换成 `currentValueTemplate`，否则只改镜像不改名字，流水线「看起来坏了其实是半执行」。
- Kairos 用 A/B 分区做升级：新系统写进非活动分区、重启引导、失败指回旧分区，回滚不依赖网络也不重装。

## 导读

控制面升级一直是件熬人的事：SSH 到每台机器、手动执行、盯着 etcd 祈祷仲裁撑过每一次重启。这篇文章记录了一次真实的自动化尝试——用 OpenTofu 起的三控制面 k3s 集群、Kairos Hadron 不可变系统、外加一条由 Renovate、Gitea、Kyverno、Cosign、ArgoCD 和 kairos-operator 串起来的 GitOps 流水线。最有价值的部分不是成功，而是它第一次跑通时暴露的那个静默 bug：一个不存在的 Renovate 配置字段让自动化只做了一半，而日志看起来一切正常。

---

从前，升级 Kubernetes 控制面意味着为它熬夜。

SSH 进每一台节点。手动执行升级。全程盯着 etcd 健康状态，祈祷每一次重启之后仲裁都还撑得住。

这周我知道了：我搭的那条流水线到底有没有终结这个故事。

### 平台的根系

这个 mgmt 集群是一切的起点。

它用 [OpenTofu](https://www.linkedin.com/company/opentofuorg/) 引导，三个控制面节点、[K3s](https://www.linkedin.com/company/k3sio/) HA、[Cilium](https://www.linkedin.com/company/cilium/) CNI，在跑任何工作负载之前就全部以代码形式供给完毕。我把它看成一个会持续生长的平台的根：更多工具、更多工作负载、随时间挂上来的更多集群。

根必须在往上盖东西之前就是结实的。而在 2026 年，随着各层栈上不断落地的 CVE，我从这个根上最想要的东西不是更多功能，而是一个真正简单、真正可靠的升级流程。一个我可以信任、不必每次补丁发布就重新学一遍步骤的流程。我想尽可能多地使用[云原生计算基金会（CNCF）](https://www.linkedin.com/company/cloud-native-computing-foundation/)的工具来避免任何厂商锁定，并把我的 [Golden Kubestronaut](https://www.linkedin.com/company/goldenkubestronaut/) 知识用上。

这就是后面全部内容的由来。

### 环境配置

三个控制面节点、k3s HA，运行 Kairos Hadron——一个围绕 A/B 分区升级和 cosign 签名镜像构建的不可变 Linux 发行版。Kairos 不做原地打补丁，它把新的操作系统镜像写进非活动分区，然后重启进去。回滚就是把旧分区再引导一次。

这是一套很强的供应链叙事。但只有升级真的发生了，它才有意义。我上一版流水线里有一个隐蔽但危险的 bug：升级 spec 里的 `concurrency: 0`，我以为意思是「一次一个节点」。它的实际意思是**全部节点同时**。在一次 homelab 测试里，三个控制面节点同时重启了。etcd 仲裁活了下来。纯粹是运气，不是设计。

改成 `concurrency: 1`。这个修复是下面一切的基础。

下图是六个工具串成的完整链路：

{{< figure src="/images/posts/cncf/1575-eleven-minutes-zero-humans-building-a-self-healing-kubernetes-upgrade-pipeline-on-kairos/01-pipeline.svg"
    caption="上半排是「发版 → 开 PR → 校验 → 验签」，下半排是「同步 → 执行 → 换分区 → 重新入列」；真正保证 etcd 仲裁不破的，是 NodeOpUpgrade 里那一个 concurrency: 1。" >}}

### 完整流水线

六个工具，每个只干一件事：

[Gitea](https://www.linkedin.com/company/gitea-org/) —— 自建 git，跑在它自己的 Kairos + k3s 集群上，由一个 Gitea Actions runner 执行 CI。每一份清单、策略和升级 spec 都住在这里。

Renovate —— 盯着 Quay 上的 quay.io/kairos/hadron 找新 tag。上游发布新版本时，Renovate 开一个 PR，只 bump 两行：镜像 tag，以及升级 CR 的 `metadata.name`。

[Kyverno](https://www.linkedin.com/company/kyvernoplatform/) —— 一个 ClusterPolicy 准入闸门，拒绝任何镜像不匹配 `quay.io/kairos/hadron:*` 的升级 CR。这在配置错误和域名抢注（typosquatting）到达节点之前就挡住了它们。

Cosign —— 用上游 GitHub Actions 的 OIDC 身份校验镜像签名。它回答的不只是「tag 对不对」，而是「这个产物真的是那条 CI 流水线产出的吗」。

ArgoCD —— 来自 [Argo Project](https://www.linkedin.com/company/argoproj/) 的 GitOps。它把合并后的 PR 识别为 drift，应用新清单。没有人跑 `kubectl apply`。

kairos-operator —— 真正的升级执行者。它 watch `NodeOpUpgrade` 自定义资源，cordon 一个节点、拉镜像、写入新的 A/B 槽位、重启、等待重新入列，然后处理下一个节点。

### 实际发生了什么

7 月 7 日升级到 Hadron v0.4.0 的真实时间戳：

| 时间 | 事件 / 状态 |
| --- | --- |
| 11:40:20 | 基线 —— 3 个节点 Ready，kernel 7.0.10-hadron |
| 11:42:00 | PR #9 合并（Renovate bump，两行 diff） |
| 11:42:30 | ArgoCD 检测到 OutOfSync |
| 11:42:37 | ArgoCD Synced —— 旧 CR 删除，新 CR 创建 |
| 11:42:43 | 预检：开始拉镜像（324 MB） |
| 11:43:09 | 镜像在 25.5 秒内拉完 |
| 11:43:11 | mgmt-cp-0 被 cordon |
| 11:43:33 | 升级作业完成 —— A/B 槽位写入，触发重启 |
| ~11:47 | mgmt-cp-0 Ready —— 确认 kernel 7.1.0-hadron |
| ~11:47 | mgmt-cp-1 被 cordon、升级、重启 |
| ~11:49 | mgmt-cp-1 Ready —— kernel 7.1.0-hadron |
| ~11:49 | mgmt-cp-2 被 cordon、升级、重启 |
| 11:51:36 | mgmt-cp-2 Ready —— kernel 7.1.0-hadron。全部完成。 |

墙钟总耗时：11 分钟。合并后的人工介入：零。etcd 仲裁中断：从未发生。工作负载中断：无。

触发这一切的那个两行 diff：

```
--- a/upgrades/mgmt/hadron-upgrade.yaml

+++ b/upgrades/mgmt/hadron-upgrade.yaml

@@ -11,7 +11,7 @@ metadata:

-  name: hadron-mgmt-v0-3-0

+  name: hadron-mgmt-v0-4-0

 spec:

-  image: quay.io/kairos/hadron:v0.3.0-standard-amd64-generic-v4.1.1-k3s-v1.35.5-k3s1

+  image: quay.io/kairos/hadron:v0.4.0-standard-amd64-generic-v4.1.2-k3s-v1.35.5-k3s1
```

### 名字为什么必须改

`NodeOpUpgrade` 是一次性自定义资源。kairos-operator 会把它标记为完成，之后再也不处理它。在已存在的 CR 上 patch `spec.image` 什么也不会发生——operator 已经认为那个对象结束了。所以 Renovate 必须在同一个 commit 里 bump `metadata.name`，这迫使 ArgoCD 删掉旧 CR、创建一个真正的新 CR。那才是真正的触发器。

下图对比升级前后的两个分区：

{{< figure src="/images/posts/cncf/1575-eleven-minutes-zero-humans-building-a-self-healing-kubernetes-upgrade-pipeline-on-kairos/02-ab-slot.svg"
    caption="Kairos 把新系统写进非活动的 B 分区（v0.4.0 / kernel 7.1.0），重启后从 B 引导；如果引导失败，把引导目标指回 A 就完成回滚，整个过程不下载、不重装。" >}}

### 我没想到的那个 bug

这条流水线在第一次真实运行时并非完美。

Renovate 的 custom regex manager 用了名为 `extractVersionTemplate` 的字段，意图是把 CR 名里带破折号的版本（`v0-3-0`）转成可比较的 SemVer。这个字段在 Renovate 的 custom manager schema 里根本不存在。它静默地什么也没做。

结果：Renovate 正确地把 `spec.image` bump 到了新 tag，但完全没动 `metadata.name`。kairos-operator 没看到新 CR——因为确实没有新 CR——于是什么也没做。流水线看起来坏了，实际上只是执行了一半。

修复方案是改用 `currentValueTemplate`：它能正确地把 `v0-3-0` 转成 `v0.3.0`，让 Renovate 的版本比较逻辑正常工作，然后再为新 tag 重建破折号格式。

这正是这条流水线里仍然保留人工评审步骤的原因。不是为了执行升级——那由自动化完成。而是为了抓住那种「自动化悄悄做错了事，看起来却像是做对了」的地方。

> 💡 **译注**：注意这个 bug 的危险性在于它是「静默」的：`extractVersionTemplate` 不存在时 Renovate 不报错、不警告，PR 照开、diff 照合，只有 `metadata.name` 得不到更新这一处没有变化。所以判据不能是「流水线跑完了」，而必须是「目标状态真的变了」——比如升级后去核对内核版本号，而不是去看 ArgoCD 是不是绿的。

### 接下来往哪走

gateway 集群——一个独立运行 Netbird 的单节点 Kairos 部署——现在已经接进了和 mgmt 相同的 ArgoCD GitOps 循环。同一套流水线，同一条自动化升级路径，不需要维护额外的流程。

下一步：在 CI 里加一个 dry-run 阶段，在 PR 合并之前对新镜像跑 `kairos-agent upgrade --recovery`，让失败在任何情况下都碰不到线上节点。

你知道能在规模下运行的不可变操作系统叫什么吗？是 [Kairos](https://kairos.io/)！

---

## 总结

- **自动化升级的第一要务是串行度。** `concurrency: 0` 是「全部同时」而不是「一次一个」，这个语义反直觉且后果严重——三个控制面节点同时重启能活下来是运气。任何滚动升级的 CR 都要先把这类默认值查清楚。
- **一次性 CR 的语义决定了触发方式。** `NodeOpUpgrade` 完成后不再处理，所以升级必须靠「新建对象」触发；只改 `spec` 等于什么都没做。凡是 operator 用 `metadata.name` 作为幂等键的资源，都有这个特性。
- **六段链路里，只有两段真的能防事故。** Kyverno 挡的是「错误的镜像来源」，Cosign 挡的是「正确的 tag 但不是真 CI 产出」——两者职责不同，缺一个都留有供应链缺口。
- **静默失败比报错更值得警惕。** 一个不存在的配置字段让 Renovate 只做了一半工作，而所有面板都是绿的；人工评审这一步保留的价值，恰恰是兜住这类「看起来成功」的执行。
- **A/B 分区把回滚变成一个几乎零成本的开关。** 不可变 OS 不做原地补丁，新系统写空闲分区、重启切换、失败指回旧分区——这是 Kairos 这类系统在供应链与可恢复性上的核心论点。
- 一句话概括：11 分钟、零人工的前提，是把「谁改什么、谁来验、谁按顺序执行」拆成六个互不重叠的职责。
