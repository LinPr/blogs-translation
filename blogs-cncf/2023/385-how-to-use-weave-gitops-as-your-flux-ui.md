# 如何把 Weave GitOps 用作你的 Flux UI

> 原文标题：How to use Weave GitOps as your Flux UI
> 原文链接：https://www.cncf.io/blog/2023/04/24/how-to-use-weave-gitops-as-your-flux-ui/
> 发布日期：2023-04-24
> 原文作者：Daniel Holbach

---

## 核心要点

- Flux 当年重写的关键动机就是拆解单体：把功能拆成独立 controller，用户按需取用，集成长在 Flux 的 API 之上。
- Weave GitOps 以开源方式开发约一年，补上了 Flux 社区呼声最高的一块短板——UI。
- 除了仪表盘，它的 `GitOps Run` 只需一个集群加一个 CLI，就能自动装好 Flux 与 Dashboard。
- `GitOps Run` 的 direct 模式跳过 PR 流程，改动接近实时同步，满意后再开 PR，兼顾迭代速度和 GitOps 模式。
- terraform-controller 默认集成，Terraform 资源会直接出现在仪表盘里。
- 企业版提供模板（templates）与 GitOpsSets，这两项才是给应用团队做自助服务的关键。

## 导读

这篇来自 Flux 官方博客的客座文章，回答的是「Flux 只给了 API 和 controller，图形界面从哪来」。作者先解释 Flux 2.x 为何要拆分成多个 controller，再介绍 Weave GitOps 如何在这个生态上补一块 UI，最后给出一份可照抄的上手流程：从 brew 安装、fork podinfo、到用 `gitops beta run` 起本地开发循环，再以 Ctrl-C 切换到 GitOps 模式把清单回推 GitHub。文中还特别提醒了两个坑：Dashboard 没设密码就登不进去，以及 kustomization 里必须显式加入 `../deploy/overlays/dev`。

---

这是我们[生态（ecosystem）分类](https://fluxcd.io/tags/ecosystem/)下的最新一篇博客。重写 Flux 的核心理由之一，是把先前的单体式方案拆成若干个各自提供不同功能部分的独立 controller。这样用户可以只挑自己需要的部分，集成方也能非常容易地在 Flux 的 API 之上做构建。今天我们有了一个非常活跃的 [Flux 生态](https://fluxcd.io/ecosystem/)——我们非常乐于看到这件事发生，并把它当作成功的标志。

## Weave GitOps 简介

今天我们来聊聊 [Weave GitOps](https://github.com/weaveworks/weave-gitops)。它已经在开放环境中开发了大约一年，带来了 Flux 社区呼声最高的几项补充之一：UI。

用 Weave GitOps，你可以

- 在一处管理和查看应用
- 轻松看到持续部署的状态，以及 GitOps 究竟产出了什么
- 直接从 UI 同步最新的 git commit
- 借助 Kubernetes RBAC 控制仪表盘里的权限
- 快速查看 reconciliation 部署运行时的健康状况

Weave GitOps 团队与 Flux 社区合作非常紧密——两个团队里很多工程师本身就是同事。

除了 UI，Weave GitOps 还提供了一条几乎无摩擦的 GitOps 上手路径：[GitOps Run](https://docs.gitops.weave.works/docs/gitops-run/overview/)。你只需要一个集群和 Weave GitOps CLI，其余一切（包括 Flux 和 Weave GitOps Dashboard）都会自动为你搭好。

GitOps Run 所做的不止是初始化。你会看到改动几乎实时同步，而不是走常规那种一切都要经过 PR 流程的循环，这让你能快速迭代，同时不牺牲 GitOps 模式。等对改动满意了，照常开一个 PR 即可。这是两个世界的最佳结合。

下图示意 GitOps Run 的 direct 模式与标准 GitOps 回环的差别：

{{< figure src="/images/posts/cncf/385-how-to-use-weave-gitops-as-your-flux-ui/01-gitops-run.svg"
    caption="direct 模式下本地改动被直接同步到集群以加速迭代，满意后再走 PR 回流到 Git 仓库，兼顾反馈速度与 Git 作为唯一事实源。" >}}

看这段短视频，感受一下它的美观和易用：

如果你是 Terraform 用户，你会喜欢 terraform-controller 默认集成这一点——你的 terraform 资源同样会显示在仪表盘里。

## 上手

按上面视频那样用 GitOps Run 是最简单的上手方式。就这样。

下面是一个用 GitOps（由 Flux 驱动）搭建应用部署的例子，其中包含仪表盘。

1. `brew install fluxcd/tap/flux`
2. 打开 [podinfo](https://github.com/stefanprodan/podinfo)，fork 一个名为 `podinfo-gitops-run` 的仓库。
3. 在本地 clone 并进入该目录

   ```
   export GITHUB_USER=<your github username>
   # 如果你已经创建并 clone 了仓库，可以忽略这两条命令
   git clone git@github.com:$GITHUB_USER/podinfo-gitops-run.git
   cd podinfo-gitops-run
   ```

4. 现在运行 `gitops` 命令，并带上 `--no-session`，因为这是单用户集群，我们想以 direct 模式使用它。端口转发指向我们稍后会创建的 `podinfo` Pod。

   ```
   gitops beta run ./podinfo --no-session \
     --port-forward namespace=dev,resource=svc/backend,port=9898:9898
   ```

   其余参数指定的是存放清单的目录，同时我们为即将安装的应用设置了端口转发。

5. 安装过程中，如果 Flux 尚未安装，它会被装好；随后你会被询问是否安装 GitOps [dashboard](https://docs.gitops.weave.works/docs/getting-started/intro/)。回答 `yes` 并**设置密码**。注意：如果你不设置密码，就无法登录 GitOps UI 😱。稍后你应该就能打开仪表盘了。用户名是 `admin`，密码就是你上面设置的那个。

6. 如果你查看 podinfo 目录的内容，会发现一个 `kustomization.yaml` 文件。编辑其中的 resources 元素，把 `"../deploy/overlays/dev"` 也列进去。它看起来应该像下面这样：

   ```
   ---
   apiVersion: kustomize.config.k8s.io/v1beta1
   kind: Kustomization
   name: dev-podinfo
   resources:
   [ "../deploy/overlays/dev" ]
   ```

保存文件后，podinfo 就会被部署，并且你可以通过 http://localhost:9898 访问它。

还有更多内容：如果你在终端里用 Ctrl-C 中断正在运行的 `gitops` 进程，你会被询问是否要把这次部署切换成「GitOps 模式」。这意味着集群定义和仪表盘所需的清单也会被加入，并为你推送到 GitHub。

如你所见，Weave GitOps 替你处理了大量重复性工作和重活。这是一条优雅的上手路径，而且你知道背后一切都是 Flux 在为你干活。

> 💡 **译注**：direct 模式其实是一种「临时让渡」：它把本地目录直接同步进集群，绕过了「Git 提交 → PR → 合并 → reconcile」这条链路。所以它只适合单用户开发集群——一旦多人共用，绕过 PR 就等于绕过了评审和审计，Git 也不再是唯一事实源。这也是命令里必须显式加 `--no-session` 的原因。

## 还有更多吗？

Weave GitOps 还有[企业版](https://docs.gitops.weave.works/docs/intro-ee/)，所以如果你需要针对上述一切的商业支持，那也有覆盖。除此之外，你还能获得模板（templates）与 GitOpsSets 等高级特性——正是这些能力让你可以为应用团队构建自助服务。

Weave GitOps 团队非常友好，总是乐于帮忙并接受反馈。加入 [Weave Users Slack](https://slack.weave.works/) 的 `#weave-gitops` 频道即可找到他们。

## 来聊聊

如果你对这篇内容有反馈，可以在 Slack 或社交媒体上告诉我们；如果你自己也有故事要讲，也欢迎来找我们——你也可以在 [fluxcd.io 网站仓库](https://github.com/fluxcd/website/)上联系我们。我们希望报道更多来自生态的故事和 Flux 的成功案例。提前感谢你的联系！

---

## 总结

- **Flux 的「无 UI」是设计选择而非缺陷**：拆成多个 controller 后，UI 自然成为生态里可插拔的一层，Weave GitOps 就是这一层的实现。
- **GitOps Run 的价值在缩短反馈回路**：不用为每次改动走一遍 PR，本地改动直接同步到集群，改完再补 PR，把「迭代速度」和「Git 为准」解耦到不同阶段。
- **上手成本被压到极低**：一个集群 + 一个 CLI，Flux、Dashboard、端口转发全自动，适合快速验证和教学演示。
- **两个实操坑要记住**：安装 Dashboard 时不设密码就登不进去；`kustomization.yaml` 必须显式加上 `../deploy/overlays/dev`，否则 podinfo 不会部署。
- **自助服务的分界线在企业版**：templates 与 GitOpsSets 才是「让应用团队自己开环境」的组件，开源版给的是 UI 与开发循环。
