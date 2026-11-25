# 用 Argo Workflows 搭一条端到端的 CI/CD 流水线

> 原文标题：End to End Argo-Workflow for CI/CD
> 原文链接：https://www.cncf.io/blog/2025/06/21/end-to-end-argo-workflow-for-ci-cd/
> 发布日期：2025-06-21

---

## 核心要点

- 一个 `WorkflowTemplate`（`ci-build-workflow`）串起五步：clone → 用 BuildKit 构建并推送镜像 → Trivy 扫镜像 → Kubescape 扫清单 → kubectl 部署，任务间用 DAG 的 `depends` 表达依赖。
- 步骤之间靠一个 64Mi 的 PVC（`work`）交换文件，镜像仓库凭据用 `kubernetes.io/dockerconfigjson` 类型的 Secret 挂进容器，凭据不进镜像、不进仓库。
- 原文示例里 `build-image` 的 `–output` 默认是 `push=false`，要真正推镜像必须改成 `push=true`，否则后面的 Trivy 扫不到镜像。
- Trivy 的 `exit-code: "0"` 让「扫出漏洞」不中断流水线，这是可观测优先的取法，不是门禁；要当门禁须改成非零。
- `CronWorkflow` 用 `"0 9 * * 2"` 每周二 UTC 9 点跑一次，`concurrencyPolicy: Replace` 保证上一轮没跑完就被替换，历史各留 3 条成功、1 条失败。
- 部署步骤要求 Argo Workflow controller 在目标 namespace 里具备创建 pod/deployment/service 的 RBAC 权限，这是这类流水线最常见的卡点。

## 导读

这篇文章用一个完整可抄的 `WorkflowTemplate` 回答一个很具体的问题：不用 Jenkins、不用 GitLab CI，只用 Kubernetes 原生 CRD，能不能把「拉代码 → 构建 → 扫漏洞 → 扫清单 → 部署」串成一条流水线？能，而且每一步就是一个 Pod，依赖关系写成 `depends` 表达式，共享状态交给一个 PVC。文章的价值在于它把每一步的 YAML 片段都摊开了，包括那些容易踩的默认值（`push=false`、`exit-code: "0"`）。读完你应该能自己拼出模板，并且知道哪几处必须按自己的场景改。

---

Argo Workflows 是一个强大的开源容器原生工作流引擎，它把 CI/CD 流程定义成自定义资源来做自动化。你可以创建多步骤工作流，每一步都在一个容器里跑，从而把任务建模成串行序列，或者建模成有向无环图（DAG）来管理依赖关系。这个能力让 Argo Workflows 特别适合在 Kubernetes 上高效运行计算密集型作业，比如机器学习或数据处理这类场景。

如果你刚接触 GitOps 或 Kubernetes 上的 CI/CD 流水线，Argo Workflows 提供了一种强大且 Kubernetes 原生的方式来自动化你的构建流水线。

本文会走一遍用 Argo Workflows 实现的完整持续集成（CI）与持续部署（CD）流水线，它执行以下步骤：

🔁 **流水线概览：**

> ✅ 克隆一个 GitHub 仓库

> 🔧 用 BuildKit 构建并推送 Docker 镜像

> 🔐 扫描 Docker 镜像的漏洞

> 🔍 扫描 Kubernetes 清单的配置错误

> ⏭ 把 Kubernetes 清单部署到集群

下面我们逐段拆解这个工作流。不过在拆之前，先理解我这个 Argo Workflow 模板的基础部分。

⚙️ **理解 Argo Workflow 的结构**

Argo Workflows 是一个 Kubernetes 原生的工作流引擎，每个 CI/CD 流程都被定义成一个自定义资源（`Workflow` 或 `WorkflowTemplate`）。在我的例子里，我用了一个名为 `ci-build-workflow` 的 `WorkflowTemplate`，它可以手动触发，也可以通过 `CronWorkflow` 自动触发。

工作流用 Argo 的 CRD（Custom Resource Definition）定义，其中包含 `name` 或 `generateName` 这类元数据。这个值会作为前缀，用来给每个工作流步骤（也就是每个 template）所运行的 Pod 命名。

📦 **卷的处理**

和普通的 Kubernetes Pod 一样，你可以在 Argo 工作流里声明卷。像 `work` 或 `buildkitd` 这样的卷会跨不同步骤挂载，从而在容器之间共享存储。这对依赖公共目录的任务特别有用，比如先克隆仓库、再从该目录构建。

🔁 **参数化参数**

Argo 允许在工作流里使用参数，让工作流变得动态。在我的 CI 工作流里，我定义了 GitHub 仓库 owner、仓库名、Docker 镜像 tag、registry 名称等参数。这些参数可以在运行时传入，也可以写死在 `CronWorkflow` 里。

🧩 **工作流入口：DAG 模板**

```
- name: main
  dag:
    tasks:
      - name: clone-repo
        ...
      - name: build-image
        ...
        depends: clone-repo
      - name: scan-image
        ...
        depends: build-image
      - name: scan-k8s
        ...
        depends: clone-repo && build-image
     - name: deploy-kubernetes
       ...
       depends: build-image && scan-k8s && clone-repo
```

这条流水线用 DAG（有向无环图）按顺序运行任务：

– `scan-k8s` 和 `build-image` 都在克隆之后运行

– `scan-image` 在镜像构建完成之后运行

– `deploy-kubernetes` 在镜像构建完成、K8s 清单扫描完成、仓库克隆完成之后运行

这个设计确保任务按正确顺序执行，同时避免不必要的阻塞。

{{< figure src="/images/posts/cncf/1232-end-to-end-argo-workflow-for-ci-cd/01-dag.svg"
    caption="ci-build-workflow 的 DAG 骨架：五个 template 各对应一个 Pod，箭头是 depends 关系；排在后面的 scan-image 与 scan-k8s 是两条独立支路，deploy 要等它们都完成。" >}}

📂 **卷与存储**

工作流用一个共享的 `Persistent Volume Claim`（PVC）在步骤之间交换文件：

```
volumeClaimTemplates:
- metadata:
    name: work
  spec:
    accessModes: ["ReadWriteOnce"]
    resources:
      requests:
        storage: 64Mi
```

另外，`BuildKit` 用 `emptyDir` 卷保存自己的内部状态：

```
volumes:
  - name: buildkitd
    emptyDir: {}
```

{{< figure src="/images/posts/cncf/1232-end-to-end-argo-workflow-for-ci-cd/02-shared-volume.svg"
    caption="共享卷是所有步骤之间的隐式耦合：clone 写入 /work，后面的构建和清单扫描都从这里读，因此任何一个 template 忘了挂载这个 PVC，流水线就会在看似无关的步骤上失败。" >}}

在把容器镜像构建并推送到 Docker Hub 这类镜像仓库之前，我们需要先认证。Argo Workflows 用 Kubernetes Secret 安全地保存并在执行期间访问这些凭据。

在我们的工作流里，构建和推送步骤依赖凭据去认证 Docker Hub：

```
volumes:
- name: docker-creds
  secret:
    secretName: '{{inputs.parameters.docker_secret_name}}'
    items:
    - key: .dockerconfigjson
      path: config.json
```

这个卷挂载让 Docker 配置文件在运行时出现在容器内，这是 BuildKit 这类工具安全推送镜像所必需的。

_如何创建 Docker Secret：_

要生成 `.dockerconfigjson` 文件，你可以用下面的命令创建 Kubernetes Secret：

```
kubectl create secret generic docker-config \
  --from-file=.dockerconfigjson=$HOME/.docker/config.json \
  --type=kubernetes.io/dockerconfigjson
```

在工作流里，我们这样引用这个 Secret：

```
- name: docker_secret_name
  value: docker-config
```

Secret 就位之后，你的工作流就能安全认证并把构建好的镜像推送到 Docker Hub，在不暴露任何敏感信息的前提下闭合 CI 循环。

现在我们来看这个案例里涉及的每个 template。

📦 **步骤 1：克隆仓库**

```
- name: clone-repo
  template: clone
  arguments:
    parameters:
    - name: owner
      value: cloud-hacks
    - name: repo
      value: argocd-io
    - name: ref
      value: main
    - name: clone_path
      value: /work
```

我们用官方的 `alpine/git` 镜像对 GitHub 仓库做浅克隆。它把代码存到共享卷（`/work`），供后续的构建和扫描步骤使用。

🛠️ **步骤 2：构建并推送 Docker 镜像**

```
- name: build-image
  template: build-image
  arguments:
    parameters:
    - name: image
      value: example/nginx
    - name: path
      value: .
    - name: version
      value: v4
    - name: registry
      value: docker.io
    - name: docker_secret_name
      value: docker-config
    - name: insecure
      value: "false"
  depends: clone-repo
```

我们用 rootless 的 BuildKit 容器（`moby/buildkit`）来构建 Docker 镜像。它从 `/work` 读取源码，构建镜像，并设置为推送镜像（当 `–output` 里启用 `push=true` 时）。我们还提供了：

Docker 镜像名和版本

通过 Kubernetes Secret 传入的 Docker 仓库凭据

安全 / 非安全仓库的开关

注意：这个 template 里设置的是 `push=false`；如果你想推送，把它改成 `push=true`。

🐛 **步骤 3：用 Trivy 扫描镜像**

```
- name: scan-image
  template: scan-image
  arguments:
    parameters:
    - name: image
      value: example/nginx:v4
    - name: severity
      value: CRITICAL,HIGH
    - name: exit-code
      value: "0"
  depends: build-image
```

这里我们用 Trivy 扫描 Docker 镜像（`example/nginx:v4`）的已知漏洞。这有助于在镜像部署之前发现问题。

我们只扫描 `CRITICAL` 和 `HIGH` 两个严重级别

`exit-code: 0` 保证即使发现漏洞工作流也不会失败（按需自行调整）

Trivy 会从 Docker Hub 拉取镜像，所以要确保 `build-image` 步骤先把镜像推送上去。

🛡 **步骤 4：用 Kubescape 扫描 Kubernetes 清单**

```
- name: scan-k8s
  template: scan-k8s
  arguments:
    parameters:
    - name: path
      value: /work/dev
    - name: verbose
      value: "true"
  depends: clone-repo && build-image
```

我们用 `kubescape` 扫描位于 `/work/dev` 的 Kubernetes YAML 文件，检查配置错误、策略违规和安全问题。这有助于确保清单符合最佳实践。

⚙️ **步骤 5：用 kubectl 部署 Kubernetes 清单**

```
- name: deploy-kubernetes
  inputs:
    parameters:
      - name: path
      - name: namespace
  container:
    image: bitnami/kubectl:latest
    command: [sh, -c]
    args:
      - |
        echo "Deploying Kubernetes resources from {{inputs.parameters.path}}..."
        kubectl apply -f {{inputs.parameters.path}} -n {{inputs.parameters.namespace}}
    volumeMounts:
      - mountPath: /work
        name: work
```

我们用官方的 `bitnami/kubectl` 镜像。它需要一个路径参数（比如 `/work/dev`），也就是 Kubernetes 清单所在的位置。

容器挂载了克隆步骤用过的共享 work 卷，确保文件可访问。

执行时，它会对给定路径运行 `kubectl apply` 来部署资源。

🔒 **注意事项**

> 请确保你的 Argo Workflow controller 具备正确的 RBAC 权限，能在你打算部署的 namespace 里操作 Kubernetes 资源（如 pod、deployment、service 等）。

以下是到目前为止我们用 Argo Workflows 达成的东西：

| 阶段 | 工具 | 用途 |
|------|------|------|
| Clone Repo | `alpine/git` | 拉取源码 |
| Build Image | BuildKit | 以安全的方式构建 Docker 镜像 |
| Scan Image | Trivy | 识别 Docker 镜像中的漏洞 |
| Scan Manifests | Kubescape | 发现 Kubernetes YAML 的问题 |
| Deploy Kubernetes | kubectl | 部署 Kubernetes 资源 |

🕒 **用 CronWorkflow 自动化 CI**

为了让 CI 过程完全无人值守，我加了一个 `CronWorkflow`，每周二 UTC 9 点运行。这意味着我们的 CI 流水线每周自动触发一次，不需要任何人工输入。

这特别适用于：

– 每周自动构建并扫描你的基础镜像。

– 确保你的 Kubernetes 清单保持合规。

– 例行发现漏洞，即使近期没有代码变更。

`CronWorkflow` 的 spec 长这样：

```
spec:
  schedule: "0 9 * * 2"  # Every Tuesday at 9 AM UTC
  timezone: "UTC"
  concurrencyPolicy: "Replace"  # If the previous run is still running, replace it
  successfulJobsHistoryLimit: 3
  failedJobsHistoryLimit: 1
  workflowSpec:
    workflowTemplateRef:
      name: ci-build-workflow
```

有了这个，整个 CI 过程——从克隆仓库、构建并扫描镜像，到推送——每周自动完成，不需要任何开发者手动触发。

> 💡 **译注**：`concurrencyPolicy` 常被误解成「并发上限」，其实在 Argo 里它管的是「上一轮没结束时这一轮怎么办」：`Allow` 放开并行、`Forbid` 跳过本轮、`Replace` 杀掉旧的再启新的。原文选 `Replace`，是假定了「定时构建的语义是拿到最新代码」，旧的一轮跑完也没意义；但如果你的任务里有不可中断的发布动作（比如正在 `kubectl apply` 到一半），`Replace` 会在中途杀掉 Pod，留下半套资源，这时候应该选 `Forbid` 而不是 `Replace`。另外 `schedule` 的 cron 是五字段（分 时 日 月 周），`"0 9 * * 2"` 的 `2` 表示星期二——不是「每两天」。

和所有新兴工具一样，万事都有起点，Argo 的 dashboard 也是如此。虽然功能很精简，但它该做的都做了。Argo 会显示所有工作流及其步骤，自动刷新，所有进度和日志都能在这里查看。这让监控整体运行情况变得很容易。

完整的代码和配置可以在 GitHub 上找到：

GitHub 仓库链接 CI-build-Workflow：<https://github.com/Cloud-Hacks/argo-wf/blob/main/quick-start/wf-ci-workflow.yaml>

GitHub 仓库链接 CronJob 示例：<https://github.com/Cloud-Hacks/argo-wf/blob/main/quick-start/wf-cronjob-ci.yaml>

**[参考资料](https://argo-workflows.readthedocs.io/en/latest/walk-through/dag)**

🌟 来聊聊吧！

我喜欢分享关于 DevOps、Kubernetes 和 ArgoCD 这类 GitOps 工具的见解。如果你觉得这篇文章有帮助，或者有问题，我们可以在 LinkedIn 上继续聊！

👉 在 [LinkedIn](http://linkedin.com/in/afzalansari07/) 上联系我

---

## 总结

1. **Argo Workflows 的本质是「把 CI 写成 DAG」**：每个步骤是一个 Pod，`depends` 表达式决定 DAG 的形状，引擎据此决定谁先跑、谁可以并行。相比在单个 Jenkins agent 里跑脚本，这样做的好处是每步的资源、镜像、超时、重试都能独立配置，代价是步骤间不能共享内存，只能靠卷传文件。
2. **共享卷是这套方案的隐式主线**：`clone-repo` 写 `/work`、`build-image` 和 `scan-k8s` 读 `/work`、`deploy-kubernetes` 再读一次。新增步骤时最容易犯的错就是忘记 `volumeMounts`，而报错会出现在看起来毫不相关的步骤上。
3. **两处默认值必须按场景确认**：`push=false` 会让 Trivy 拉不到镜像；`exit-code: "0"` 会让漏洞扫描丧失门禁作用。原文的取值是「先跑通、后收紧」的演示配置，直接照搬到生产会把安全检查变成日志。
4. **凭据走 Secret，不走镜像**：`kubernetes.io/dockerconfigjson` 类型的 Secret 以文件形式挂进容器，`secretName` 本身由参数传入，这样一个模板可以复用到不同 registry、不同环境。
5. **定时触发要想清楚语义**：`CronWorkflow` 的 `Replace` 适合「每次都要最新结果」的构建，不适合包含不可中断发布动作的流水线；周扫基础镜像、周扫清单合规性这类需求才是它的最佳场景。
6. 一句话概括：这套流水线不是要替代 Jenkins，而是把 CI 的每一环都变成 Kubernetes 里可观测、可复现的一次 Pod 运行。
