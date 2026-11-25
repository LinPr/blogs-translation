# Helm 项目更新：stable 与 incubator 仓库迁到新地址

> 原文标题：Helm Project Update: New Location For Stable and Incubator Charts
> 原文链接：https://www.cncf.io/blog/2020/10/30/helm-project-update-new-location-for-stable-and-incubator-charts/
> 发布日期：2020-10-30
> 原文作者：Matt Farina（原文首发于 Helm 博客）

---

## 核心要点

- stable 仓库迁到 `https://charts.helm.sh/stable`，incubator 仓库迁到 `https://charts.helm.sh/incubator`，两者都由 GitHub Pages 托管；**使用这两个仓库里的 chart 就必须在 2020-11-13 之前改配置**。
- 2020-11-13 之后 stable 与 incubator 仓库进入终态、变为只读归档；大量 chart 已迁移到社区自管的仓库，可在 [Artifact Hub](https://artifacthub.io/) 上检索新位置。
- Helm v3.4.0 会检测旧地址配置并提示迁移，一条命令可改：`helm repo add stable https://charts.helm.sh/stable --force-update`；这条命令在 v3.4.0 之前的 v3 版本上同样有效。
- v3.4.0 起用 `helm repo add` 添加旧地址会**直接失败**（而非静默自动改写），要沿用旧地址必须显式加 `--allow-deprecated-repos`。
- Helm v2.17.0 的 `helm init` 默认改用新地址；新增 `--skip-repos` 可完全跳过 stable/local 仓库（对 CI 有性能收益），`--use-deprecated-stable-repository` 可退回旧地址。
- 除了 chart 仓库，Tiller 镜像的默认位置也迁到了 `ghcr.io`，但仍可从 GCR、Docker Hub、Quay 获取。

## 导读

这篇是一则运维告警式公告：地址变了，你必须改配置，否则 2020-11-13 之后 `helm repo add` / `helm install` 会集体报错。它回答的问题很具体——旧地址是什么、新地址是什么、我用的 Helm 版本上该敲哪条命令、以及如果我的环境不允许访问 GitHub Pages 该怎么办。作者是 Helm 维护者 Matt Farina，因此文中对 v2 与 v3 的差异处理（v3 一条命令、v2 两条命令）是权威的。读完你能拿到一份可以直接贴进变更单的迁移步骤，并知道为什么新版本要「报错而不是自动改写」。

---

[正如之前宣布的](https://helm.sh/blog/helm-turns-five/)，stable 与 incubator 仓库已经迁到新地址。本文会告诉你新地址在哪，并给出开始使用的指引。

***重要提示：** 这不影响 2019 年宣布的 stable 与 incubator 仓库的废弃时间表。2020 年 11 月 13 日，stable 与 incubator 的 chart 仓库将结束开发并变为归档。你会发现许多 chart 已经迁移到其他由社区管理的仓库。你可以在 [Artifact Hub](https://artifacthub.io/) 上找到它们。关于废弃的更多信息会在后续博客与公告中给出。*

stable 仓库的新地址是 <https://charts.helm.sh/stable>，incubator 仓库的新地址是 <https://charts.helm.sh/incubator>。如果你使用了这两个地址中的 chart，你**必须**在 2020 年 11 月 13 日之前更新你使用的仓库。新地址使用 GitHub Pages 托管。

| 名称 | 旧地址 | 新地址 |
| --- | --- | --- |
| stable | https://kubernetes-charts.storage.googleapis.com | <https://charts.helm.sh/stable> |
| incubator | https://kubernetes-charts-incubator.storage.googleapis.com | <https://charts.helm.sh/incubator> |

伴随着新地址的启用，Helm v2.17.0 与 v3.4.0 也已发布，以帮助你使用新地址。建议你升级到最新版本。

## Helm v3.4.0

Helm v3.4.0 现在能检测出你配置的 stable 和 incubator 仓库仍在使用旧地址，并提醒你需要把配置更新到新地址。你可以用一条命令完成。例如，要把以 `stable` 这个名字设置的 stable 仓库更新，可以运行：

```
helm repo add stable https://charts.helm.sh/stable --force-update
```

这条命令在 v3.4.0 之前的 Helm v3 版本上同样有效。你可以在不升级到最新 Helm v3 版本的情况下使用它。

除此之外，如果你试图用 `helm repo add` 添加位于旧地址的仓库，Helm v3.4.0 及更新版本会添加失败，并提示你使用新地址。我们没有让它自动添加新地址，而是希望让用户意识到地址变更。如果你确实有理由使用旧地址，可以用新增的 `--allow-deprecated-repos` 标志允许其被使用。这个标志只在旧地址仍然可用期间有效。

> 💡 **译注**：为什么这里选择「报错」而不是「自动改写」？因为 chart 仓库地址不只是拉包用的字符串，它还决定了 `Chart.lock`、CI 缓存、内网镜像同步、以及审计记录里的来源。如果 Helm 悄悄把旧地址改写成新地址，那些依赖旧地址做镜像同步或防火墙白名单的团队会在毫无预警的情况下开始失败——错误信息里也看不出到底哪一步变了。显式失败并把新地址写在提示里，是把决策权留给运维，代价是多敲一次 `--force-update`。

## Helm v2.17.0

Helm v2 在运行 `helm init` 时默认添加 stable 仓库。这导致 Helm v2 需要一套不同的解决方案，从 v2.17.0 开始生效。

如果你不需要 stable 或 local 仓库，可以在运行 `helm init` 时使用 `--skip-repos` 标志。这是 v2.17.0 新增的标志。在你不使用 stable 仓库的某些场景下（例如 CI 系统），这能带来一些性能收益。

在 v2.17.0 中，运行 `helm init` 时会使用新地址而不是旧地址。对于定期运行 `helm init` 的 CI 系统来说，行为就是这样。如果你需要继续使用旧地址，可以给 `helm init` 传入新增的 `--use-deprecated-stable-repository` 标志。这个标志只在旧地址仍然可用期间有效。

如果你已经为 stable 或 incubator 仓库配置了旧地址，Helm 会警告你需要切换到新地址。在 Helm v2 里做这件事与 v3 略有不同，你需要用两条命令。例如，要更换 `stable` 仓库可以运行：

```
helm repo rm stable
helm repo add stable https://charts.helm.sh/stable
```

这条命令在 v2.17.0 之前的 Helm v2 版本上同样有效。你可以在不升级到最新 Helm v2 版本的情况下使用它。

*注意：除了 stable 与 incubator 仓库迁移到 GitHub Pages，[Tiller 的默认位置也已迁到 GitHub Container Repository（ghcr.io）](https://github.com/orgs/helm/packages/container/package/tiller)。[Tiller 仍然可以从 GCR 获取](https://gcr.io/kubernetes-helm/tiller)（它之前的位置）。你也可以从 [Docker Hub](https://hub.docker.com/r/helmpack/tiller) 和 [Quay](http://quay.io/helmpack/tiller) 获取 Tiller。要为 Tiller 指定非默认位置，可以在运行 `helm init` 时使用 `-i` 或 `--tiller-image` 标志。*

## 自托管一份副本

有些情况下，你能控制 Helm 可以访问哪些网络地址，而你不希望 Helm 去调用 GitHub Pages。如果你需要 stable 或 incubator 仓库里的某些 chart，一个选择是把所需的 chart 及其版本托管到自己的仓库里。你可以用 [ChartMuseum](https://github.com/helm/chartmuseum)、[Harbor](https://goharbor.io/)、静态 Web 服务器或其他系统来托管这个仓库。

Helm Org 与 Charts 的维护者之一 Scott Rigby 写了一个[脚本，可以复制全部或部分 chart 及其历史版本](https://github.com/scottrigby/helm-adopt-package-history)。这个工具以及类似的工具可以用来制作你所使用 chart 的副本，然后从一个备用位置提供服务。

在 Helm v2 中，你可以在运行 `helm init` 时用 `--stable-repo-url` 标志为 stable 仓库指定一个备用位置。

## 总结

- **迁移窗口是硬截止**：2020-11-13 之后旧地址进入归档、不再更新，任何仍指向 `kubernetes-charts.storage.googleapis.com` 的配置都会拉到过期 chart 或直接失败。
- **v3 一行、v2 两行**：v3 用 `helm repo add ... --force-update` 覆盖，v2 必须 `repo rm` + `repo add`；这两种写法在更老的次版本上也能用，所以不必为了迁移先升级 Helm。
- **新版本的默认行为变了**：v3.4.0 添加旧地址会失败（需 `--allow-deprecated-repos`），v2.17.0 的 `helm init` 默认用新地址（需 `--use-deprecated-stable-repository` 才退回）。
- **容易踩的坑**：只改了 `helm repo add` 的脚本，却漏掉 CI 里 `helm init` 的隐式 stable 仓库；以及内网环境禁止访问 GitHub Pages，必须提前用 ChartMuseum/Harbor 自建镜像，并用 `--stable-repo-url` 指过去。
- **适用边界**：本文只覆盖仓库地址与 Tiller 镜像位置，不覆盖 chart 本身迁移到哪个社区仓库——那部分要靠 Artifact Hub 逐个查。
