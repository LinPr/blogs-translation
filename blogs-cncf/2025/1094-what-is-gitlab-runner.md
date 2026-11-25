# GitLab Runner 是什么？

> 原文标题：What is GitLab Runner?
> 原文链接：https://www.cncf.io/blog/2025/01/17/what-is-gitlab-runner/
> 发布日期：2025-01-17

---

## 核心要点

- GitLab Runner 是**开源的应用**，负责执行 GitLab CI/CD 流水线里定义的任务（job），可装在虚拟机、裸金属服务器和 Kubernetes 上。
- 在 Kubernetes 上部署走 Helm 三行命令：加 `gitlab` chart 仓库、`helm repo update`、`helm install` 并传入 `gitlabUrl` 与 `runnerRegistrationToken`。
- 注册 runner 需要项目级 registration token（`Settings > CI/CD > Runners > Register a runner`），并以 `--executor kubernetes` 完成注册。
- `values.yaml` 里最该盯的是 RBAC 的 `resources` / `verbs`、`runners.kubernetes`（镜像、`privileged`、`image_pull_secrets`）和 `securityContext`（`drop: ALL`、`runAsNonRoot: true`）。
- 流水线要用到新建的 runner，只需在 job 上加 `tags: [kubernetes]`，runner 的 `runUntagged: true` 则允许无 tag 的 job 也跑。
- Kubernetes 默认不再以 Docker 作为容器运行时，因此 CI 里构建镜像要换成 **Kaniko**——它不需要 Docker daemon，直接解包基础镜像文件系统执行 Dockerfile 指令再打包。

## 导读

这是篇实操型入门文章，回答两个在 Kubernetes 上跑 CI 的人必然撞到的问题：GitLab Runner 怎么装、怎么注册；以及为什么以前 `docker build` 能跑、搬到 Kubernetes 上就不能跑了。文章给出的路径很具体——Helm 装 runner、逐个解释 `values.yaml` 里的关键字段、用 tag 把 job 路由到 Kubernetes runner，最后用 Kaniko 替代 Docker 完成镜像构建与推送。它更像一份「照着抄就能跑起来」的清单，而不是原理讲解。

---

*GitLab Runner 是一个开源应用，用于执行你在 GitLab CI/CD 流水线中定义的任务。它可以安装在多种平台上，包括虚拟机、裸金属服务器和 Kubernetes。*

理解后面所有配置的前提，是先分清「常驻组件」和「一次性组件」：runner manager 长期驻留持有权限，每个 job 换来的只是一个临时 pod。

{{< figure src="/images/posts/cncf/1094-what-is-gitlab-runner/01-job-lifecycle.svg"
    caption="Kubernetes executor 下的 job 生命周期：服务端按 tag 选 runner，runner 创建 job pod，构建与推送都发生在 pod 内部，跑完即销毁。" >}}

## 在你的项目中注册 Runner

在 Kubernetes 上部署 GitLab Runner 之后，你需要在项目中注册这个 runner，它才能执行任务。

1. 在 GitLab 中进入项目的 `Settings > CI/CD` 部分。
2. 展开 `Runners` 区域。
3. 点击 `Register a runner`。
4. 复制页面显示的 registration token。
5. 在 Kubernetes 集群上运行下面的命令，把 `YOUR_REGISTRATION_TOKEN` 替换为刚才复制的 token：  
   `sh kubectl exec -it gitlab-runner-gitlab-runner-XXXXX-XXXXX -- gitlab-runner register \ --non-interactive \ --url https://gitlab.example.com/ \ --registration-token YOUR_REGISTRATION_TOKEN \ --executor kubernetes`

> 💡 **译注**：`--executor kubernetes` 是这里最关键的一个参数，它决定了 runner 每接一个 job 就向 Kubernetes 申请一个临时 pod，job 跑完 pod 销毁。这和 `shell` executor（直接在宿主上执行、任务之间互相污染）或 `docker` executor（依赖宿主 Docker daemon）有本质区别：前者换来隔离性，代价是每个 job 都有 pod 冷启动开销。也正因为要靠 API 创建 pod，后面 `values.yaml` 里的 RBAC `resources`/`verbs` 才必须包含 `pods`、`pods/exec`、`secrets` 这些权限——权限给少了，runner 能注册成功但 job 一跑就失败。

## 用 Helm 在 Kubernetes 上部署 GitLab Runner

用 Helm 在 Kubernetes 上安装 GitLab Runner，按以下步骤操作：

1. 添加 Helm 仓库：`helm repo add gitlab https://charts.gitlab.io/`
2. 更新仓库：`helm repo update`
3. 安装 GitLab Runner：  
   `sh helm install gitlab-runner gitlab/gitlab-runner \ --set gitlabUrl=https://gitlab.example.com/ \ --set runnerRegistrationToken=YOUR_REGISTRATION_TOKEN`  
   把 `https://gitlab.example.com/` 替换成你的 GitLab URL。  
   把 `YOUR_REGISTRATION_TOKEN` 替换成在 GitLab 项目的 CI/CD 区域取得的 runner registration token。

## `values.yaml` 配置文件中的要点

### **权限规则（`rules`）**

这一段定义访问 Kubernetes 资源的权限。

- **resources**：列出 runner 可以访问的 Kubernetes 资源，例如 `configmaps`、`pods`、`pods/attach`、`secrets` 和 `services`。
- **verbs**：可对上述资源执行的动作，例如 `get`、`list`、`watch`、`create`、`patch`、`update` 和 `delete`。
- **apiGroups**：指定 Kubernetes 中的 API 组。这里为空（`''`），表示核心 API 组。
- **resources**：列出上述 API 组中的特定资源，例如 `pods/exec`。
- **verbs**：允许对 `pods/exec` 资源执行的动作，例如 `create`、`patch` 和 `delete`。

### **Runner（`runners`）**

定义 runner 的配置。

- **cache**：缓存配置，目前为空（`{}`）。
- **config**：TOML 格式的 runner 配置。
- **runners.kubernetes**：Kubernetes runner 专属配置。
  - **image**：要使用的容器镜像（`ubuntu:20.04`）。
  - **wait\_for\_services\_timeout**：等待 service 的超时时间（`-1` 表示无限等待）。
  - **privileged**：为容器启用特权模式（`true`）。
  - **allow\_privilege\_escalation**：允许提权（`true`）。
  - **image\_pull\_secrets**：拉取容器镜像所用的 secret（`aws-ecr`）。
- **configPath**：配置路径，目前为空（`''`）。
- **name**：runner 名称（`globalweb-gitlab-runner`）。
- **privileged**：表示以特权方式执行（`true`）。
- **runUntagged**：表示是否运行未打 tag 的任务（`true`）。
- **tags**：与 runner 关联的 tag（`docker, share_cache, share_cache1, amd64`）。

### **Secret（`secrets`）**

secret 列表，目前为空（`[]`）。

### **SecurityContext（`securityContext`）**

容器的安全配置。

- **allowPrivilegeEscalation**：是否允许提权（`false`）。
- **capabilities**：容器能力。
- **drop**：要移除的能力（`ALL`）。
- **privileged**：表示容器是否为特权容器（`false`）。
- **readOnlyRootFilesystem**：表示根文件系统是否只读（`false`）。
- **runAsNonRoot**：表示容器是否应以非 root 用户运行（`true`）。

### **其他关键配置**

- **Service（`service`）**：Service 设置。`enabled: false`，`type: ClusterIP`。
- **SessionServer（`sessionServer`）**：默认禁用（`enabled: false`）。
- **Termination Grace Period Seconds（`terminationGracePeriodSeconds`）**：优雅终止的超时时间（`3600` 秒）。

## 在 GitLab CI 流水线中使用新 Runner

要在 GitLab CI 流水线中使用新建的 runner，给需要跑到 Kubernetes 上的 job 加上 `kubernetes` tag。例如：

```
build_image:
  stage: build
  image: alpine:latest
  tags:
    - kubernetes
  script:
    - echo "Building image..."
```

## Kubernetes 不用 Docker 当容器运行时？交给 Kaniko

Kubernetes 不再使用 Docker 作为默认的容器运行时，这对依赖 Docker 构建镜像的 CI/CD 流水线构成挑战。Kaniko 是一个无需 Docker 就能构建容器镜像的工具。

## Kaniko 是什么，它怎么工作？

Kaniko 是一个开源工具，可以在容器或 Kubernetes 集群内依据 Dockerfile 构建容器镜像。它的工作方式是解包基础容器的文件系统、执行 Dockerfile 中的指令，再把结果打包成容器镜像。

## 在 GitLab CI 中配置环境变量

要有效使用 Kaniko，需要在 GitLab CI 中配置必要的环境变量。这些变量包括访问容器镜像仓库的凭据以及项目相关的信息。

### **为流水线配置环境变量的步骤**

1. 进入 GitLab 项目的 `Settings > CI/CD` 部分。
2. 展开 `Variables` 区域。
3. 添加以下变量，且不要勾选 protected 标记：

- `AWS_REGION`：指定资源所在的 AWS 区域。
- `AWS_ACCESS_KEY_ID`：用于认证的 AWS 公钥。
- `AWS_SECRET_ACCESS_KEY`：用于认证的 AWS 私钥。
- `REGISTRY`：存放 Docker 镜像的容器镜像仓库。

## 用 Kaniko 构建并推送容器镜像的 `.gitlab-ci.yml` 示例

```
build:
  stage: build
  image:
    name: gcr.io/kaniko-project/executor:debug
    entrypoint: [""]
  script:
    - mkdir -p /kaniko/.docker
    - echo "{\"credsStore\":\"ecr-login\",\"credHelpers\":{\"$REGISTRY/portal-colaborador-hml\":\"ecr-login\"}}" > /kaniko/.docker/config.json
    - >-
      /kaniko/executor
      --context "${CI_PROJECT_DIR}" \
      --dockerfile "${CI_PROJECT_DIR}/Dockerfile" \
      --build-arg AWS_REGION=$AWS_REGION \
      --build-arg AWS_ACCESS_KEY_ID=$AWS_ACCESS_KEY_ID \
      --build-arg AWS_SECRET_ACCESS_KEY=$AWS_SECRET_ACCESS_KEY \
      --destination "${REGISTRY}/portal-colaborador-hml:${CI_COMMIT_SHORT_SHA:0:5}"

  tags:
    - docker, share_cache, share_cache1, amd64
  only:
    - main
    - develop
```

## 结语

在 Kubernetes 上把 GitLab Runner 与 Kaniko 结合使用，可以在不依赖 Docker 作为运行时的情况下高效、安全地构建并推送容器镜像。这套配置借助 Kubernetes 的扩缩容与编排能力来管理 CI/CD 构建，让你的流水线获得更大的灵活性与更好的性能。

---

## 总结

- **Runner 是执行器，不是调度器。** 谁跑、跑在哪，由 GitLab 服务端的 tag 路由决定；runner 只负责接活并落地成 pod。理解这一点，才能明白「为什么我加了 runner 但 job 还在 pending」——通常是 tag 没对上。
- **权限给多给少都出问题。** RBAC 里 `pods/exec`、`secrets` 是 Kubernetes executor 的硬依赖，缺了 job 起不来；但 `privileged: true` 与 `allowPrivilegeEscalation: true` 又是明显放宽的安全边界。文中示例同时开了 `drop: ALL`、`runAsNonRoot: true` 和 privileged，看似矛盾，实际是把特权收敛到 job pod 层面、把 runner manager 本身收紧——这正是需要按团队威胁模型自行裁决的地方。
- **Kaniko 替代的不是 Docker，而是 Docker daemon。** 它不需要宿主提供 daemon，才能在无特权的 pod 里构建镜像。代价是不能用 BuildKit 那套缓存与多阶段优化，构建速度与缓存策略要另做打算。
- **`--destination` 用 `CI_COMMIT_SHORT_SHA` 前 5 位做 tag 是个值得警惕的习惯。** 5 位十六进制只有 16^5 ≈ 104 万种取值，团队提交量一大就会出现镜像 tag 相撞、互相覆盖；生产环境建议用完整 SHA 或不可变 tag。
- **文中命令属于旧版注册流程。** `runnerRegistrationToken` 与 `gitlab-runner register --registration-token` 是 GitLab 较早版本的写法，新版已改用 runner authentication token，照抄前请核对当前版本文档。
- 一句话：GitLab Runner + Kubernetes + Kaniko 这套组合解决的是「在无 Docker 的集群里跑 CI 构建」，而配好它真正花时间的部分不是安装，是 RBAC 与特权边界的取舍。
