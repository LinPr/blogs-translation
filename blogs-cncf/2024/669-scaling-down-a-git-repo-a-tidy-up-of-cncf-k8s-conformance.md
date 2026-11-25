# 给一个 Git 仓库瘦身：cncf/k8s-conformance 的整理过程

> 原文标题：Scaling down a Git repo. A tidy up of cncf/k8s-conformance
> 原文链接：https://www.cncf.io/blog/2024/01/12/scaling-down-a-git-repo-a-tidy-up-of-cncf-k8s-conformance/
> 发布日期：2024-01-12

---

## 核心要点

- `cncf/k8s-conformance` 仓库曾累积到 **7.6 GB**，克隆一次要花约 10 分钟，严重影响了提交认证结果的体验。
- 清理前的规模：超过 694 位贡献者、约 110 个组织、2658 次提交、覆盖 21 个 Kubernetes release 版本、跨度 6 年。
- 方案选型在 `git-gc`、`bfg-repo-cleaner` 与 `git filter-repo` 之间，最终选了 `git filter-repo`，因为它可以按路径模式重写历史、精确剔除不需要的内容。
- 两步操作：先用 `--path-glob '*.zip' --invert-paths` 清掉历史里的打包产物，再配合 bash + xargs 批量剔除 v1.24 及更早版本的提交目录。
- 结果仓库降到约 **2.7 GB**，克隆时间与磁盘占用同步下降。
- 代价是历史被重写：commit hash 会变、签名记录会失效，所以事先在 `cncf/k8s-conformance-archive` 留了备份；后续还通过 `verify-conformance` bot 加策略，把提交限定为四个文件。

## 导读

这是一篇「运维琐事」型的技术笔记，但它记录的痛点非常普遍：一个长期增长的 Git 仓库，最终会变成所有参与者的一道门槛——克隆十分钟、磁盘占用近 8 GB，每次提交 PR 都得先付这笔成本。作者要做的事只有一件：在保住必要历史的前提下，把与当前版本无关的旧内容从历史里彻底抹掉。文章把方案选型、具体命令、可复用的脚本片段和风险警告都写清楚了，`git filter-repo` 的 `--path` / `--invert-paths` 组合尤其值得记下来。读完之后，你手上会有一份可以套用到自己仓库的瘦身流程，以及一份「重写历史前必须准备什么」的清单。

---

## 为什么这个仓库值得整理

CNCF 的 Kubernetes conformance（一致性认证）项目，是为了确保不同实现之间 Kubernetes 稳定 API 与核心功能保持一致。

厂商通过 CNCF 申请加入该项目，并把他们的 sonobuoy 测试结果作为 PR 提交到 [cncf/k8s-conformance](https://github.com/cncf/k8s-conformance) 仓库。之后他们就可以在自己的产品上使用 *certified Kubernetes* 标志了。
这个项目让[这里列出的厂商客户与各发行版的用户](https://landscape.cncf.io/card-mode?category=certified-kubernetes-distribution,certified-kubernetes-hosted,certified-kubernetes-installer&grouping=category)对他们使用 Kubernetes 的方式有信心——可选范围确实很多。

这个仓库累计有来自约 110 个组织的 694 位以上贡献者，包含与 21 个不同 Kubernetes release 版本相关的 2658 次提交，时间跨度长达 6 年。这就带来了把旧版本[归档](https://github.com/cncf/k8s-conformance-archive)出去的需求，以便更轻松地为新版本提交结果。

## 提交内容的构成

每次有新版本发布，厂商都可以通过 pull request 向 [cncf/k8s-conformance](https://github.com/cncf/k8s-conformance) 仓库提交结果。
提交中只需要包含四个文件：

- `README.md`
- `PRODUCT.yaml`
- `e2e.log`
- `junit_01.xml`

过去，提交里可能还会包含一些其他文件，比如 *sonobuoy.tar.gz*，它让提交的体积不必要地变大了。

## 克隆之痛

要提交 pull request，首先得把仓库克隆下来。然而这个克隆过程既耗时又占存储。仓库总体积达到 7.6 GB，整个流程根据不同网络状况大约要花 10 分钟。这种不断增长的时间与存储开销让最终用户感到担忧（见[这里](https://github.com/cncf/k8s-conformance/discussions/2817)）。

## 解决方案

仓库体积必须降下来。查阅了一些资料后，出现了几个可用于缓解的选项：

- [`git-gc`](https://mirrors.edge.kernel.org/pub/software/scm/git/docs/git-gc.html)
- [bfg-repo-cleaner](https://rtyley.github.io/bfg-repo-cleaner/)
- [`git filter-repo`](https://github.com/newren/git-filter-repo)

[`git filter-repo`](https://github.com/newren/git-filter-repo) 看起来是值得选用的方案。这个程序支持多种重写仓库、聚焦内容的方式。常见的模式包括只保留选中的内容，或剔除选中的内容。

这个仓库的目录结构是以 Kubernetes release 版本命名的文件夹，里面再放各产品名。由于结构是可预测的，可以生成一份需要裁掉的 Kubernetes 版本列表，然后遍历它删除包含这些 release 版本文件夹的提交。

随后仓库被过滤，去掉所有 zip 文件：

```
git filter-repo --force --path-glob '*.zip' --invert-paths
```

这条命令选出所有匹配路径 glob `*.zip` 的文件，然后反转选择，只留下不匹配的部分。

接下来选中一个 v1.24 以下的版本目录：

```
git filter-repo --force --path v1.7 --invert-paths
```

再借助一些 bash 和 xargs 的技巧，就能把所有「比最新版本低五个 release 及以上」的版本都删掉：

```
OLDEST_UNSUPPORTED='v1.7'
LAST_KEPT_SUBMISSIONS="5"
KUBERNETES_STABLE_VERSION="$(curl -sSL https://storage.googleapis.com/kubernetes-release/release/stable.txt)"
KV_MA="$(echo "${KUBERNETES_STABLE_VERSION}" | grep -Eo '^v[1]')"
KV_MI="$(echo "${KUBERNETES_STABLE_VERSION}" | sed 's/v[1].\(.*\)\..*/\1/g')"
OLDEST_UNSUPPORTED_MI="$(echo "$OLDEST_UNSUPPORTED" | grep -Eo '[0-9]{1,2}$')"
LAST_SUPPORTED_MI="$((KV_MI-=LAST_KEPT_SUBMISSIONS))"

seq "$OLDEST_UNSUPPORTED_MI" "$LAST_SUPPORTED_MI" \
  | xargs -I{} \
    git filter-repo --force --path "$KV_MA.{}" --invert-paths
```

仓库现在约 **2.7 GB** 🎉，明显好转。

下图概括了这条瘦身路径：

{{< figure src="/images/posts/cncf/669-scaling-down-a-git-repo-a-tidy-up-of-cncf-k8s-conformance/01-size-reduction.svg"
    caption="从 7.6 GB 到 2.7 GB：先剔除历史中的打包产物，再按 release 版本目录批量裁剪旧提交，最后靠 git gc 让不可达对象真正消失。" >}}

## 一则警告

**请注意**，`git filter-repo` 的过程会重写所有提交，尤其是与被选中内容相关的部分。这可能带来危险，或根据仓库被使用的方式破坏一些东西。

例如：

- 提交的 hash 会变得不同
- 提交可能不再显示为已签名

在整理仓库之前，他们做了一个备份 fork 来保留历史，见归档库 [cncf/k8s-conformance-archive](https://github.com/cncf/k8s-conformance-archive)。

> 💡 **译注**：为什么 `git filter-repo` 能真正减小体积，而 `git gc` 不行？`git gc` 只做「打包 + 修剪」，只要对象还能从某个 ref 到达，它就会被保留；`filter-repo` 则是**重写历史**——它把每一棵 commit 树重新写一遍，被 `--invert-paths` 排除的文件路径在新的历史里根本不存在，旧 commit 也随之变成不可达对象，gc 一跑就被回收。代价是不可逆：所有下游 fork、已签名的 commit、cherry-pick 记录都会失配，所以备份 fork 是必需的前置步骤，而不是可选项。

## 后续

他们加了一条策略，确保 PR 中只包含前面提到的四个文件（`README.md`、`PRODUCT.yaml`、`e2e.log`、`junit_01.xml`），由 [verify-conformance](https://github.com/cncf-infra/verify-conformance) bot 执行校验。

`git filter-repo` 很可能在未来还需要再跑一次，不过撑过接下来几个版本应该没问题。
就目前而言，它解决了问题，带来了更快的克隆时间与更少的磁盘占用。

感谢阅读！

## 链接

- [cncf.io/ck](https://cncf.io/ck)
- [cncf.io/blog/2022/10/19/kubernetes-conformance-updates-for-october-2022](https://cncf.io/blog/2022/10/19/kubernetes-conformance-updates-for-october-2022)
- [github.com/cncf/k8s-conformance](https://github.com/cncf/k8s-conformance)
  - [hack/prune-repo.sh](https://github.com/cncf/k8s-conformance/blob/master/hack/prune-repo.sh)
- [github.com/newren/git-filter-repo](https://github.com/newren/git-filter-repo)

## 总结

- 判断标准很朴素：如果克隆时间已经成为贡献者的固定成本，那仓库就该瘦身了。7.6 GB / 10 分钟是明确的信号，而不是「忍一忍就过去了」。
- 三个方案的定位不同：`git gc` 只压缩与修剪可达对象，`bfg-repo-cleaner` 擅长清理敏感信息与大文件但表达力有限，`git filter-repo` 能按路径/glob 精确重写历史，适合「按目录版本裁剪」这类需求。
- 可复用的关键手法是 `--path` 与 `--invert-paths` 的组合，以及用 `seq | xargs -I{}` 把一整段版本号区间批量喂给 filter-repo，避免手写几十条命令。
- 重写历史是不可逆操作：先做备份 fork（这里是 archive 仓库），再接受 hash 变化与签名记录丢失这两项代价，并提前通知所有下游消费者。
- 根治靠流程而不只靠一次性清理：用 bot 校验 PR 只允许四个文件，才能避免打包产物重新回到历史里，让瘦身效果维持住。
