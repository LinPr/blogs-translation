# 在 GitOps 世界里用 Kyverno 保留作者信息

> 原文标题：Preserving authorship in a GitOps world with Kyverno
> 原文链接：https://www.cncf.io/blog/2023/03/17/preserving-authorship-in-a-gitops-world-with-kyverno/
> 发布日期：2023-03-17

---

## 核心要点

- GitOps 工具是集群里资源的**唯一创建者**，所以基于 AdmissionReview 的 `kyverno.io/created-by` 注解只能记下 `system:serviceaccount:argocd:argocd-application-controller`，而不是真正的人。
- 解法是在合并流水线里用 Kyverno CLI 的 mutate 能力，在清单进入 Git 之前把 PR 提交者写进 `corp.org/author` 标签。
- 关键技巧是策略里的变量以 `request.` 开头（如 `{{request.githubprauthor}}`），再用 CLI 的 `--set` 在运行时赋值——这种变量在真实集群里永远不会生效，但恰好能让 CLI 放行。
- 整条链路只需一个 GitHub Actions job：触发条件为 `pull_request` 的 `closed` 事件且 `merged == true`，用 `EndBug/add-and-commit@v9` 把改好的清单提交回去。
- 同一套变量机制可扩展：`corp.org/pr`、`corp.org/merger` 分别记录 PR 编号与合并者，全部通过 `--set` 传入。

## 导读

GitOps 把「谁把资源建进集群」这件事变得单一而清晰——Argo CD 或 Flux 是唯一的主体。代价是出问题时那句「这东西是谁写的」再也回答不上来：AdmissionReview 里只有 ServiceAccount，人已经消失在流水线后面。这篇文章给出的方案并不复杂：把 mutate 策略从集群里搬到 CI 里，用 Kyverno CLI 对即将提交的清单做一次「预演式」改写，把 GitHub Actions 事件里的 `github.event.pull_request.user.login` 注入成 label。读完你会得到一份可直接改用的 workflow，以及一个利用 `request.` 前缀变量绕过 CLI 校验的小技巧。

---

现在似乎人人都在 Kubernetes 上跑 GitOps。可选工具如此之多、成熟度又如此之高，想避开它都难。但正因为只有一个工具负责把 Git 里存放的资源真正创建到集群中，「这东西的作者是谁」这个问题就变得难以甚至无法回答。这篇文章里，我要介绍一个能从 Kyverno 身上榨出更多价值的小方法：用它的 CLI 以自动化的方式回答这个问题。

Kubernetes——其实任何 IT 系统都一样——有一个必然规律：一旦某个东西被证明有效，组织里就会有更多人开始采用它。人越多，参与分蛋糕的手就越多，而能识别出这些手是谁往往相当重要。从组织视角看，人被划分到团队里，创建 Kubernetes 资源时必须提供团队名（通常以 label 或 annotation 的形式）已经是众所周知且被普遍接受的实践。这个诉求在策略层面属于治理（governance）范畴，而 Kyverno 今天用 validate 规则就能极其轻松地处理。团队往往是必要的，但它仍然无法落到具体的个人：这个团队里，究竟是哪个人负责了这块？

自动分配 owner 在今天也可以做到，如下面这条 mutate 策略所示。如果允许用户逐个直接对集群创建资源，这是个可行的做法。但在 GitOps 世界里，事情不是这样发生的。所选的工具（Argo CD、Flux 等）是这些资源的唯一创建者，因此使用这条策略的结果会是：所有资源都被标记为由同一个 ServiceAccount 创建，就像下面这段 Argo CD 把一个 Pod 部署到集群后的片段所示。

```
apiVersion: v1
kind: Pod
metadata:
  annotations:
    kyverno.io/created-by: '{"username":"system:serviceaccount:argocd:argocd-application-controller"}'
  creationTimestamp: "2023-02-12T15:51:27Z"
  generation: 1
  labels:
    app.kubernetes.io/instance: signed-development
  name: nginx-platform
  namespace: platform-a
  resourceVersion: "1750857"
  uid: ad2b0ce9-1b6e-47ed-a9d2-946c7856c179
spec:
  <snip>
```

下图对比了两种创建路径下作者信息的不同归宿。

{{< figure src="/images/posts/cncf/340-preserving-authorship-in-a-gitops-world-with-kyverno/01-why-author-lost.svg"
    caption="两条路径的差别：资源由人直接创建时，AdmissionReview 里有真实用户名；由 GitOps 工具创建时只剩 ServiceAccount，作者信息在这一步丢失。" >}}

即便本例中名为 `argocd-application-controller` 的 ServiceAccount 是负责创建该资源的主体（principal），它并不是作者。这里真正需要的，是一种自动化手段，在流水线内部把作者信息加到由人操作创建的资源上。

> 💡 **译注**：为什么「主体（principal）」和「作者（author）」必须分开讲？Kubernetes 的鉴权模型只认「谁调用了 API Server」，而在 GitOps 模式下这个调用者永远是控制器自己的 ServiceAccount。于是审计日志、`created-by` 这类注解记录的都是**执行者**，而组织真正想追责的是**提出变更的人**。二者在 GitOps 里天然分离，这也是必须额外引入一层「元数据注入」的原因——不是策略能力不够，而是信息在到达 API Server 之前就已经丢了。

Kyverno CLI 的功能相当广。其中之一是能把一个 Kubernetes 资源清单套用到某条策略上并查看结果——这对 validate 规则有效，对 mutate 规则同样有效。用在 mutate 规则上时，它还能显示改写后的最终结果。这个结果用 `-o` 参数就能很方便地写进文件。

> 执行 `kyverno apply -h` 可以看到所有可能的用法。

Kyverno 还拥有一套丰富的变量系统，并且能在 CLI 运行时为这些变量赋值。一条带变量的 mutate 规则写起来很简单，就能给任意 Kubernetes 资源加上 label 或 annotation。本例中我选了一个名为 `corp.org/author` 的 label，它的值将在下一步被动态设置。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: add-labels
spec:
  background: false
  rules:
  - name: add-author
    match:
      any:
      - resources:
          kinds:
          - "*"
    mutate:
      patchStrategicMerge:
        metadata:
          labels:
            corp.org/author: "{{request.githubprauthor}}"
```

> 如果你已经熟悉 Kyverno 及其 CLI，这里你可能已经看出的「小把戏」是：策略里用了一个以 `request.` 开头的变量。通常这类变量来自 Kubernetes API Server 的 AdmissionReview，而我只是借用了这个前缀来定义自己的变量。这显然在真实集群里永远不会生效，但它让 CLI 愿意接受这个变量，而不是把它标记为无法识别。

基本上所有 CI 工具都有某种预定义变量，用来记录发起 pull/merge request 的用户 ID。在 GitHub Actions 里（本文的示例平台），这个值位于事件类型下的 `github.event.pull_request.user.login`。于是我们就能把上面这样的 mutate 规则与这份信息配对，在请求被打开的那一刻捕获该用户的 ID。拼起来之后，就得到下面这个 GitHub Actions workflow 示例。我们来逐段拆解。

1. 用户把清单写进 `/incoming` 目录。
2. 提交 PR 时，你所有常规 workflow 都会触发。你可以在这一步校验这些资源，失败就报错，或返回消息让用户按需修正。
3. PR 合并后，workflow 用 Kyverno CLI 改写 `/incoming` 里的每个清单，把负责该 PR 的用户写成 `corp.org/author` label 的值。
4. 改写后的清单被写入 `/outgoing` 目录，`/incoming` 目录被清空。
5. 你选定的 GitOps 工具被配置为监视 `/outgoing` 目录，并部署其中的内容。
6. 新清单提交后，该工具把变更部署到集群。

{{< figure src="/images/posts/cncf/340-preserving-authorship-in-a-gitops-world-with-kyverno/02-authorship-pipeline.svg"
    caption="作者注入发生在清单进入 Git 之前：Kyverno CLI 用 --set 传入 PR 提交者，改性后的清单进入 outgoing/ 再由 GitOps 工具部署。" >}}

```
name: Merge workflow

# only trigger on pull request closed events
on:
  pull_request:
    types: [ closed ]
env:
  VERSION: v1.9.0

jobs:
  merge_job:
    # this job will only run if the PR has been merged
    if: github.event.pull_request.merged == true
    runs-on: ubuntu-latest
    permissions:
      contents: write
      actions: read
      id-token: write
    steps:
    - name: Checkout
      uses: actions/checkout@v3
      with:
        fetch-depth: 0
    - name: Write author
      run: |
        curl -sLO https://github.com/kyverno/kyverno/releases/download/${{ env.VERSION }}/kyverno-cli_${{ env.VERSION }}_linux_x86_64.tar.gz
        tar -xf kyverno-cli_${{ env.VERSION }}_linux_x86_64.tar.gz
        ./kyverno version
        for f in $(ls ./incoming)
        do
        if [[ "$f" = *\.yaml ]]
        then
            echo "Adding authorship to incoming/$f"
            ./kyverno apply author.yaml -r incoming/$f --set request.githubprauthor=${{github.event.pull_request.user.login}} -o outgoing/temp.yaml
            sed '/^[[:space:]]*$/d' outgoing/temp.yaml > outgoing/$f
            rm incoming/$f
            rm outgoing/temp.yaml
        fi
        done        
    - name: Push manifests
      uses: EndBug/add-and-commit@v9
      with:
        author_name: GitHub Actions
        commit: --signoff
        default_author: github_actions
        message: 'Manifests committed.'
```

这条流程跑完、你的 GitOps 工具把资源部署下去之后，你就能非常轻松方便地看出这个资源最初的作者是谁。在下面的输出里，从 `corp.org/author` 的值可以判断出：创建这个资源用的是我的 GitHub 账号（`chipzoller`），而跟实际执行部署的是哪个 GitOps 工具无关。

```
$ kubectl get deploy product-bravo -o yaml

apiVersion: apps/v1
kind: Deployment
metadata:
  annotations:
    deployment.kubernetes.io/revision: "1"
    kubectl.kubernetes.io/last-applied-configuration: |
            {"apiVersion":"apps/v1","kind":"Deployment","metadata":{"annotations":{},"labels":{"app.kubernetes.io/instance":"crest","corp.org/author":"chipzoller"},"name":"product-bravo","namespace":"default"},"spec":{"replicas":1,"selector":{"matchLabels":{"app":"prodb"}},"template":{"metadata":{"labels":{"app":"prodb"}},"spec":{"containers":[{"args":["sleep","1d"],"image":"busybox:1.28","name":"busybox"}]}}}}
  creationTimestamp: "2023-02-12T18:49:11Z"
  generation: 1
  labels:
    app.kubernetes.io/instance: crest
    corp.org/author: chipzoller
  name: product-bravo
  namespace: default
  resourceVersion: "1769507"
  uid: 7779e7f9-0a95-477b-9098-3758c5330e80
spec:
  progressDeadlineSeconds: 600
  replicas: 1
  revisionHistoryLimit: 10
  selector:
    matchLabels:
      app: prodb
  strategy:
    rollingUpdate:
      maxSurge: 25%
      maxUnavailable: 25%
    type: RollingUpdate
  template:
    metadata:
      creationTimestamp: null
      labels:
        app: prodb
    spec:
      containers:
      - args:
        - sleep
        - 1d
        image: busybox:1.28
        imagePullPolicy: IfNotPresent
        name: busybox
        resources: {}
        terminationMessagePath: /dev/termination-log
        terminationMessagePolicy: File
      dnsPolicy: ClusterFirst
      restartPolicy: Always
      schedulerName: default-scheduler
      securityContext: {}
      terminationGracePeriodSeconds: 30
status:
  availableReplicas: 1
  conditions:
  - lastTransitionTime: "2023-02-12T18:49:13Z"
    lastUpdateTime: "2023-02-12T18:49:13Z"
    message: Deployment has minimum availability.
    reason: MinimumReplicasAvailable
    status: "True"
    type: Available
  - lastTransitionTime: "2023-02-12T18:49:11Z"
    lastUpdateTime: "2023-02-12T18:49:13Z"
    message: ReplicaSet "product-bravo-84fc4998bd" has successfully progressed.
    reason: NewReplicaSetAvailable
    status: "True"
    type: Progressing
  observedGeneration: 1
  readyReplicas: 1
  replicas: 1
  updatedReplicas: 1
```

这个技巧还能用来给清单补充更多信息，比如参与编写或审批流程的其他人。举例来说，你可能还想知道这份资源清单来自哪个 pull request，或者是由哪个账号合并的。把这些信息作为额外的 label，并引用相应的上下文变量通过变量传给 Kyverno CLI 即可。

```
    mutate:
      patchStrategicMerge:
        metadata:
          labels:
            corp.org/author: "{{request.githubprauthor}}"
            corp.org/pr: "{{request.githubpr | to_string(@) }}"
            corp.org/merger: "{{request.githubmerger}}"
```

```
--set request.githubprauthor=${{github.event.pull_request.user.login}},\
request.githubpr=${{github.event.number}},\
request.githubmerger=${{github.event.pull_request.merged_by.login}}
```

```
apiVersion: v1
kind: Namespace
metadata:
  labels:
    corp.org/author: realshuting
    corp.org/merger: chipzoller
    corp.org/pr: "13"
  name: org-ns-bar
```

基本上就这些。这段自动化并不算特别复杂，但它确实能帮你把部署到 Kubernetes 环境里的任意资源一路追溯回它的来源。这个方法适用于任何你想用的 GitOps 工具，也适用于几乎任何你愿意使用的 CI 工具。

> 💡 **译注**：为什么这套方案要在「清单进 Git 之前」动手，而不用集群里的 webhook？因为一旦清单已经提交，作者信息就只剩 Git 历史里那个 commit author，而集群侧看到的是 GitOps 控制器的身份。放在 CI 里做注入，等于让作者信息跟着清单一起被版本化——它既能被人读到，也能被 diff、被审计、被回滚；而集群侧的 mutation 只能做事后补写，且补写时信息源已经没了。代价是 `outgoing/` 目录成了机器生成的产物，人工修改需谨慎。

---

## 总结

- **问题的本质是身份在流水线里被覆盖**：GitOps 工具的 ServiceAccount 替代了人的身份，任何依赖 AdmissionReview 记录作者的方案都会失效。想清楚「哪个环节还能看到真人」，方案自然就出来了。
- **Kyverno 不只是集群内准入控制器**：同一套策略可以由 CLI 离线套用到文件上，这让「复用已有策略资产」而不必引入新工具成为可能。
- **`request.` 前缀变量是刻意的借道**：Kyverno 只允许这个前缀的变量在策略里出现，CLI 的 `--set` 借它传自定义值。副作用是这条策略不能直接下发给集群，必须区分「CI 用」与「集群用」两份。
- **顺手就能扩展成溯源链**：作者、PR 编号、合并者三个 label 已经足够从任何运行中的资源反查到人。再往前的审批人、issue 编号同理。
- **代价是 `outgoing/` 变成生成物**：原始清单被 `rm` 掉，真正进入 Git 的是 CLI 改写后的版本。若要修改，应回到 `incoming/` 走流程，别直接手改产物。
