# 用 Argo CD 与 GitHub Actions 搭一条 GitOps 工作流

> 原文标题：Setting up a GitOps workflow with Argo CD and GitHub actions
> 原文链接：https://www.cncf.io/blog/2023/11/15/setting-up-a-gitops-workflow-with-argo-cd-and-github-actions/
> 发布日期：2023-11-15
> 原文作者：Arsh Sharma

---

## 核心要点

- 整条链路只解决一件事：**代码合并后，镜像自动构建、manifest 里的 tag 自动更新、集群自动对齐**，开发者只管写代码。
- 关键在于 Argo CD 的「拉」模型：CI 只负责改 Git 里的 manifest，集群变更由 Argo CD 从仓库拉取，避免 CI 持有集群凭证。
- 构建 job 用 `docker/build-push-action@v5` 推两个 tag：`rinkiyakedad/go-server:${{ github.sha }}` 与 `:latest`，用 commit SHA 保证可追溯。
- 更新 job 用一条 `sed` 把 `chart/values.yaml` 的 `tag:` 换成新 SHA，然后 `git commit -am "updating image tag" && git push` 提交回主干。
- Argo CD 的 `Application` 只需声明 `source.path: chart` + `syncPolicy.syncOptions: CreateNamespace=true`，且只监视该 `path` 下的变化。
- 作者明确提醒：这是**入门示例**，生产上应用代码与 manifest 应分仓、CI 应开 PR 而非直推 main、并补测试。

## 导读

GitOps 常被讲得很玄，这篇文章把它压成一条能跑起来的链路：GitHub Actions 负责构建镜像、回写带新 tag 的 manifest；Argo CD 负责盯着仓库、把集群同步到仓库描述的状态。作者先给最终形态与数据流，再拆成「构建推送」「更新 manifest」「部署新 manifest」三段，每段都贴了可直接用的 YAML 与命令，最后还亲手演示了一次把「Hello, GitOps!」改成「Hello, World!」的完整流程。最有价值的是结尾那节最佳实践——它诚实地说明了这个 demo 为什么不能直接上生产。

---

GitOps 近来越来越流行，而且理由充分。GitOps 的原则主张把 Git 仓库作为应用基础设施与配置的最终事实来源。这个概念的核心是：把所有与应用相关的文件与 manifest 存在 Git 仓库里，把它当作部署管理的中心枢纽。把 GitOps 原则与 [Argo CD](https://argo-cd.readthedocs.io/en/stable/) 这样的声明式持续交付工具结合起来，就能显著改善部署工作流、加快交付，得到更快更高效的结果。

不过很多人刚开始时会把这件事不必要地复杂化，然后放弃，觉得自己做不到。本文想破除这个迷思，演示用 Argo CD 与 GitHub Actions 起步一条 GitOps 工作流其实有多简单。

## 最终形态是什么样

在深入 GitOps 工作流的细节前，先花点时间想象最终形态。我们的目标是自动化整条交付流水线。搭好之后，开发者只需专注写代码。每当有 commit 合并进 main 分支，我们的工作流就会：

- 触发镜像构建
- 推送到镜像仓库
- 用最新的 tag 更新我们的 manifest
- 让 Argo CD 在集群中完成更新

使用 Argo CD 最大的好处是：我们只需要更新存在 Git 仓库里的应用 manifest。Argo CD 会自动检测这些变化并把它们应用到 Kubernetes 集群。它从 Git 仓库「拉取」，把仓库内容当作期望状态，从而省去了每次手动「推送」并 apply 更新后 manifest 的需要。这种做法好得多，因为：

- 借助版本控制，更容易追踪随时间发生的变化。
- 通过只允许通过 pull request 修改集群，提升透明度与安全性。
- 方便回滚到之前的版本，撤销改动只需 revert 对应的 commit。
- 持续监视集群，确保已部署的应用与 Git 仓库里的 manifest 准确一致，有效维持期望状态。

下图帮助你可视化我们将用 Argo CD 搭起来的流程：

{{< figure src="/images/posts/cncf/603-setting-up-a-gitops-workflow-with-argo-cd-and-github-actions/01-gitops-pipeline.svg" caption="完整交付链路：git push 触发 GitHub Actions 构建并推送镜像、回写 values.yaml 中的 tag，随后 Argo CD 检测到 manifest 变化并把集群同步到期望状态。" >}}

## 搭建持续交付流水线

我已经在一个示例应用里实现了这条 GitOps 工作流，本文就用它来讲解。它能帮你理解各部分如何串起来，也能给你的项目提供灵感。这个示例应用是一个简单的「Hello World」Go 服务，我们用 `chart` 目录下的 Helm chart 把它部署到 Kubernetes：https://github.com/RinkiyaKeDad/gitops-sample

你可以在仓库的 [README](https://github.com/RinkiyaKeDad/gitops-sample/blob/main/README.md) 里找到分步说明（含安装步骤）。我们的重点放在理解整条工作流如何协同，把它拆成三部分来看。

### 构建并推送容器镜像

当有 commit 合并进 main 分支，GitHub Action 的 `build` job 就开始工作。它负责从 Dockerfile 构建容器镜像，并推送到指定的镜像仓库——这里是 [Docker Hub](https://hub.docker.com/repository/docker/rinkiyakedad/go-server/general)。

```yaml
# .github/workflows/gitops.yaml
...
jobs:
  build:
    name: Build and Push the image
    runs-on: ubuntu-latest

    steps:
    - name: Check out code
      uses: actions/checkout@v2

    - name: Login to Docker Hub
      uses: docker/login-action@v3
      with:
        username: ${{ secrets.DOCKERHUB_USERNAME }}
        password: ${{ secrets.DOCKERHUB_TOKEN }}

    - name: Build and push
      uses: docker/build-push-action@v5
      with:
        push: true
        tags: rinkiyakedad/go-server:${{ github.sha }} , rinkiyakedad/go-server:latest
```

为了让 GitHub Action 能推送构建出的镜像，你需要从容器仓库获取一个 token。Docker Hub 的做法见[这里](https://docs.docker.com/docker-hub/access-tokens/)。拿到 token 后，最佳实践是把它和用户名一起加到仓库的 secrets 里。详细步骤见 GitHub 官方文档[这里](https://docs.github.com/en/actions/security-guides/using-secrets-in-github-actions#creating-secrets-for-a-repository)。

这里要注意一点：我们用最新的 commit 给镜像打 tag。这有助于我们把 manifest 里使用的镜像名更新为包含最新提交代码的镜像。Argo CD 随后会检测到镜像变化，并协调差异，使集群的实际状态与 manifest 描述的期望状态一致。

> 💡 **译注**：为什么这里要打两个 tag 而不是只打 `latest`？因为 `latest` 是可变引用，它会随时间漂移——同一个名字昨天指向 A 代码、今天指向 B 代码。用 commit SHA 作 tag 才使「镜像 ↔ 源码提交」一一对应，出问题能精确回溯到那次 commit；`latest` 只是给人看的便利标签。这也是后面 `sed` 替换 `tag:` 时用 SHA 而不是 `latest` 的原因。

### 更新 manifest

第二块拼图由 GitHub Action 里的 `update` job 完成。看看我们的 Helm chart——镜像名并没有硬编码，而是通过 `values.yaml` 提供。

```yaml
# chart/templates/deployment.yaml
...
    spec:
      containers:
        - name: go-server
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag }}"
          ports:
            - containerPort: 8080
```

上一步成功构建镜像后，接下来的任务是把 `values.yaml` 里的镜像 tag 更新掉——把现有 tag 换成新生成的 tag，也就是最新 commit 的 SHA。这个动作在 `update` job 里完成。

```yaml
# .github/workflows/gitops.yaml
...
  update:
    name: Update Helm Manifests
    runs-on: ubuntu-latest
    needs: build

    steps:
    - name: Check out code
      uses: actions/checkout@v2

    - name: Update Image Tag Values
      run: |
        chart_dir="chart"
        new_image_tag=${{ github.sha }}

        # Update the values.yaml file with the new image tag
        sed -i "s/^  tag: .*/  tag: $new_image_tag/" "$chart_dir/values.yaml"

    - name: Commit the changes made
      run: |
        git config --global user.name 'Arsh Sharma'
        git config --global user.email 'arshsharma461@gmail.com'
        git commit -am "updating image tag"
        git push
```

改完之后，剩下要做的就是把它提交到 main 分支，这样 Argo CD 才能检测到这次更新。要授予 GitHub Action 提交代码的权限，只需进入 Repo settings → Actions → General → Workflow permissions 设置。

### 部署新的 manifest

最后一块拼图是在集群上安装 Argo CD。Argo CD 提供多种部署形态，你可以把它装在生产的同一个集群，也可以装在另一个集群来管理生产集群里的东西。为简单起见，我只装在同一个集群。安装步骤与登录 Argo CD UI 的方法见仓库 [README](https://github.com/RinkiyaKeDad/gitops-sample/tree/main)。

装好之后，进入 UI，点右上角的「New App」，再点「Edit as YAML」，把下面的配置复制粘贴进去。保存、创建应用，就可以跑了！

```yaml
# apps/go-server-prod.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: 'go-server'
spec:
  destination:
    name: 'in-cluster'
    namespace: 'prod'
  source:
    path: 'chart'
    repoURL: 'https://github.com/RinkiyaKeDad/gitops-sample'
    targetRevision: HEAD
    helm:
      valueFiles:
      - values.yaml
  project: 'default'
  syncPolicy:
    syncOptions:
      - CreateNamespace=true
```

这份配置应该很容易看懂。在 destination 里，我们把集群名写为 `in-cluster`，意思是部署到 Argo CD 所在的同一个集群。我们还指定希望这个应用部署在 `prod` namespace，并在 `syncPolicy` 段里让 Argo CD 在 namespace 不存在时创建它。另一个要注意的地方是 `source` 段：这里指定仓库位置，以及应用 manifest 所在的目录。这一点很重要，因为 **这个** 应用，Argo CD 只会在该 `path` 下寻找变化。所以，如果你在别的目录里还有别的 manifest，对这个应用来说完全无关。如果你把应用代码与 manifest 分在不同仓库（你应该这么做！），你就可以利用这一点，把所有不同应用的 manifest 放在同一个仓库里，再按应用指定不同的 `path`。

由于我们用的是 Helm，还要指定使用哪个 `values.yaml`。这是一个很棒的特性，因为它让你可以用同一套 manifest、不同的 values 部署到 staging、prod 或任何其他场景。配置就这么多！创建这个应用之后，Argo CD 就会开始监视你的仓库，并自动对集群做变更。

来看看实际效果吧！

## 看工作流跑起来

目前我访问应用时，它显示「Hello, GitOps!」。我提交一个改动，把这段文字换成「Hello, World!」。

这个 commit 合并到 main 分支后，你会看到 GitHub Action 被触发。

耐心等 action 里的两个 job 都跑完。

跑完之后，如果你去 Docker Hub，会看到镜像已经推送上去。

这时再看 Argo CD UI，你会发现我们的应用相对 HEAD 的最新代码处于「OutOfSync」状态。

点「App Diff」按钮会显示具体的差异，可以看到镜像的 tag 变了。

点 Sync 按钮即可修复这些差异，把仓库里最新的 manifest 应用上去。

一切重新同步之后，我们就可以访问那个 URL，看到更新后的应用。挺酷的吧？

请注意，如果你不想点「Sync」按钮，而是希望 Argo CD 自动同步变更，可以进入「App Details」按钮并启用 auto sync 功能。我故意关着它，以便演示整个过程。

## 最佳实践

收尾之前提醒一句。本文的目的是告诉你：起步一条 GitOps 工作流并没有看上去那么难。但我们在这里搭的东西不该直接用到生产上——为了保持指南简单，我们并没有遵循所有最佳实践。比如，我把应用代码与应用 manifest 放在了同一个仓库里。推荐做法是把它们分到不同仓库，官方文档里解释了这样做的诸多好处。那种情况下唯一要改的，就是让你的 GitHub Action 去提交代码并向另一个仓库开 pull request。如果你也想要一篇这样的教程，告诉我，我来写。另外，即便你把东西放在同一个仓库里，让 GitHub Action 直接提交到 main 分支也不理想。更好的做法是改成开一个修改 manifest 的 PR，在合并前对这个 PR 跑测试；PR 合并之后，Argo CD 自然会把魔法施展出来。

你还应该考虑在把代码推到生产之前补上一些测试。可能性是无穷的！这只是你深入 Argo CD 与 GitHub Actions 之后能达成效果的一点尝鲜。我相信你能做出比我这里展示的更安全、更健壮的东西。但要记住的关键结论是：自己动手起步 GitOps 并没有看上去那么难。所以，去做点厉害的东西吧！

## 结语

就是这样！我们用 GitHub Actions 与 Argo CD 搭好了一条全自动的 GitOps 工作流。我们对代码库做的任何改动都会被自动构建、推送到容器仓库，并部署到集群，无需人工干预。这意味着我们能更快交付，同时对部署有更强的掌控。而且这过程其实没那么吓人，对吧？

顺便说一句，如果你喜欢这篇博客，可以考虑在 [Twitter](https://twitter.com/RinkiyaKeDad) 或 [Dev.to](https://dev.to/rinkiyakedad) 上关注[我](https://arshsharma.com/)，这样我发布类似内容时你能收到更新。感谢阅读，自动化愉快！

## 总结

- **「拉」而不是「推」是这条链路的架构核心**：CI 只写 Git，Argo CD 只读 Git，集群凭证不必交给 CI，权限面因此小得多。
- **镜像 tag 用 commit SHA 是整条链路的连接件**：它让「构建出的镜像」与「manifest 里写的镜像」可确定地对应，也让 `sed` 替换这种朴素做法变得可靠。
- **`source.path` 是 Argo CD 的作用域边界**：多应用共用一仓时，每个 Application 只盯着自己的目录，manifest 的组织方式直接决定了同步的隔离性。
- **syncPolicy 与 auto sync 是两种运维节奏**：手动 Sync 适合需要人工确认变更的生产环境，auto sync 适合追求完全自动化的场景，本文刻意保留手动以便演示。
- **这个 demo 不能直接上生产**：代码与 manifest 分仓、CI 开 PR 而非直推 main、合并前跑测试，这三条是最低限度的补课项。
- 一句话：GitOps 入门不难，难的是把「谁能改集群」这件事收敛成「谁能合并 PR」。
