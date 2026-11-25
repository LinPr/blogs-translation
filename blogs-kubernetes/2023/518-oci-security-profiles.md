# 用 OCI artifact 分发 seccomp、SELinux 与 AppArmor 安全配置

> 原文标题：Using OCI artifacts to distribute security profiles for seccomp, SELinux and AppArmor
> 原文链接：https://kubernetes.io/blog/2023/05/24/oci-security-profiles/
> 发布日期：2023-05-24
> 原文作者：Sascha Grunert

---

## 核心要点

- Security Profiles Operator（SPO）v0.8.0 支持把 base profile 存成 OCI artifact，用 `baseProfileName: oci://…` 引用。
- 拉取由 [oras](https://oras.land) 完成，签名校验由 [sigstore（cosign）](https://github.com/sigstore/cosign)完成，**未签名的 artifact 会被直接拒绝**。
- 引用既可用 tag（如 `runc:v1.1.5`）也可用 digest（`@sha256:380…`），后者把 artifact 钉死到具体内容。
- operator 内部对拉取的 artifact 缓存 24 小时、上限 1000 条；过期、缓存满或守护进程重启后重新拉取。
- `spoc push` 推送时自动签名；`spoc pull` 拉取时验签，凭据可用 `--username`/`-u` 或 `USERNAME`、`PASSWORD` 环境变量传入。
- 合并后的 syscall 集合对用户不可见，作者的做法是给 SeccompProfile 打 `syscalls` 注解把结果显式写出来。

## 导读

seccomp profile 的 base profile 机制解决了一个真实痛点：低层 runtime 需要的系统调用随版本变化，而应用 profile 不该把它们抄一遍。但一旦共享，「这份 base profile 存在哪、谁在用它、升级 runtime 时怎么同步」就成了分发问题——把 YAML 拷来拷去既没有版本，也没有来源校验。SPO 的答案是借容器镜像那一套：base profile 存进 OCI registry，用 tag 定版本、用 digest 钉内容、用 cosign 签名验来源。这篇文章交代了引用语法、解析与缓存行为、几个支持 OCI artifact 的 registry，以及 `spoc push`/`spoc pull` 的完整输出。

---

[Security Profiles Operator（SPO）](https://github.com/kubernetes-sigs/security-profiles-operator)让在 Kubernetes 内管理 seccomp、SELinux 和 AppArmor profile 变得前所未有地简单。它允许集群管理员在预定义的自定义资源 YAML 中定义 profile，再由 SPO 分发到整个集群。安全 profile 的修改与删除也由该 operator 以同样的方式管理，但这只是它能力的一小部分。

SPO 的另一个核心特性是能够叠加 seccomp profile。这意味着用户可以在 YAML 规范里定义 `baseProfileName`，由 operator 自动解析并把系统调用规则合并起来。如果某个 base profile 还带有另一个 `baseProfileName`，那么 operator 会递归解析这些 profile，直到某个深度上限。一个常见用例是为底层容器运行时（如 [runc](https://github.com/opencontainers/runc) 或 [crun](https://github.com/containers/crun)）定义 base profile，其中包含运行容器在任何情况下都需要的系统调用。另一种做法是应用开发者为自己的标准发行版容器定义 seccomp base profile，再在其上为应用逻辑叠加专用 profile。这样开发者就能专注于维护简单得多、且只覆盖应用逻辑范围的 seccomp profile，而不必把整套基础设施配置都考虑进来。

但如何维护这些 base profile？比如，某个 runtime 所需的系统调用数量会随其发布周期变化，应用侧也同样会变。base profile 必须存在于同一个集群中，否则主 seccomp profile 会部署失败。这意味着它们与主应用 profile 紧紧耦合，而这与 base profile 的初衷相悖。把它们当普通文件来分发和管理，感觉像是在给自己额外增加负担。

## OCI artifact 来救场

Security Profiles Operator 的 [v0.8.0](https://github.com/kubernetes-sigs/security-profiles-operator/releases/v0.8.0) 版本支持把 base profile 作为 OCI artifact 来管理！可以把 OCI artifact 想象成轻量级的容器镜像：它们像镜像一样把文件存在层里，但没有需要执行的进程。这些 artifact 可以像常规容器镜像一样，存放进兼容的 registry。这意味着它们可以像常规容器镜像那样被版本化、划分命名空间并添加注解。

要看实际效果，可以在 seccomp profile CRD 中指定一个以 `oci://` 为前缀的 `baseProfileName`，例如：

```
apiVersion: security-profiles-operator.x-k8s.io/v1beta1
kind: SeccompProfile
metadata:
  name: test
spec:
  defaultAction: SCMP_ACT_ERRNO
  baseProfileName: oci://ghcr.io/security-profiles/runc:v1.1.5
  syscalls:
    - action: SCMP_ACT_ALLOW
      names:
        - uname
```

operator 会用 [oras](https://oras.land) 拉取内容，并验证该 artifact 的 [sigstore（cosign）](https://github.com/sigstore/cosign)签名。如果 artifact 未签名，SPO 会拒绝它。最终生成的 profile `test` 将包含来自远端 `runc` profile 的所有 base syscalls，再加上额外允许的 `uname`。也可以用 digest（SHA256）来引用 base profile，让拉取的 artifact 更具体，例如引用 `oci://ghcr.io/security-profiles/runc@sha256:380…`。

下图是这段解析过程：

{{< figure src="/images/posts/kubernetes/518-oci-security-profiles/01-base-profile.svg"
    caption="从 SeccompProfile 里的 oci:// 引用到最终 syscall 集合：oras 负责拉取，cosign 负责验签，未签名的 artifact 会被直接拒绝；base profile 自身还可以再带 baseProfileName，由 operator 递归合并。" >}}

operator 内部会对拉取的 artifact 做缓存，最长 24 小时、最多 1000 个 profile，也就是说超过这个时间、缓存已满或 operator 守护进程重启后，它们会被重新拉取。

由于最终合并出的 syscall 对用户是隐藏的（我的 SeccompProfile 里只列了 `baseProfileName`，没有 syscall 本身），我额外给这个 SeccompProfile 打上最终 `syscalls` 的注解。

下面是我加了注解之后 SeccompProfile 的样子：

```
> kubectl describe seccompprofile test
Name:         test
Namespace:    security-profiles-operator
Labels:       spo.x-k8s.io/profile-id=SeccompProfile-test
Annotations:  syscalls:
                [{"names":["arch_prctl","brk","capget","capset","chdir","clone","close",...
API Version:  security-profiles-operator.x-k8s.io/v1beta1
```

SPO 的维护者在[「Security Profiles」GitHub 组织](https://github.com/orgs/security-profiles/packages)下提供了所有公开的 base profile。

## 管理 OCI 安全 profile

好，现在官方 SPO 提供了一批 base profile，但我怎么定义自己的？首先，我们得选一个能用的 registry。已经有一批 registry 支持 OCI artifact：

- [CNCF Distribution](https://github.com/distribution/distribution)
- [Azure Container Registry](https://aka.ms/acr)
- [Amazon Elastic Container Registry](https://aws.amazon.com/ecr)
- [Google Artifact Registry](https://cloud.google.com/artifact-registry)
- [GitHub Packages container registry](https://docs.github.com/en/packages/guides/about-github-container-registry)
- [Docker Hub](https://hub.docker.com)
- [Zot Registry](https://zotregistry.io)

Security Profiles Operator 附带了一个名为 `spoc` 的新命令行界面，它是一个小辅助工具，除了管理 OCI profile 之外还做各种本文不涉及的事。其中，`spoc push` 命令可用于把安全 profile 推送到 registry：

```
> export USERNAME=my-user
> export PASSWORD=my-pass
> spoc push -f ./examples/baseprofile-crun.yaml ghcr.io/security-profiles/crun:v1.8.3
16:35:43.899886 Pushing profile ./examples/baseprofile-crun.yaml to: ghcr.io/security-profiles/crun:v1.8.3
16:35:43.899939 Creating file store in: /tmp/push-3618165827
16:35:43.899947 Adding profile to store: ./examples/baseprofile-crun.yaml
16:35:43.900061 Packing files
16:35:43.900282 Verifying reference: ghcr.io/security-profiles/crun:v1.8.3
16:35:43.900310 Using tag: v1.8.3
16:35:43.900313 Creating repository for ghcr.io/security-profiles/crun
16:35:43.900319 Using username and password
16:35:43.900321 Copying profile to repository
16:35:46.976108 Signing container image
Generating ephemeral keys...
Retrieving signed certificate...

        Note that there may be personally identifiable information associated with this signed artifact.
        This may include the email address associated with the account with which you authenticate.
        This information will be used for signing this artifact and will be stored in public transparency logs and cannot be removed later.

By typing 'y', you attest that you grant (or have permission to grant) and agree to have this information stored permanently in transparency logs.
Your browser will now be opened to:
https://oauth2.sigstore.dev/auth/auth?access_type=…
Successfully verified SCT...
tlog entry created with index: 16520520
Pushing signature to: ghcr.io/security-profiles/crun
```

可以看到，这个工具会自动为 artifact 签名，并把 `./examples/baseprofile-crun.yaml` 推送到 registry，随后它就可以直接在 SPO 里使用了。如果需要用户名密码认证，可以用 `--username`、`-u` 参数，或导出 `USERNAME` 环境变量。设置密码则需导出 `PASSWORD` 环境变量。

还可以通过多次使用 `--annotations` / `-a` 参数、以 `KEY:VALUE` 格式为安全 profile 添加自定义注解。这些注解目前还没有效果，但将来 operator 的某些特性可能会依赖它们。

`spoc` 客户端也能从兼容 OCI artifact 的 registry 拉取安全 profile。要做到这点，只需运行 `spoc pull`：

```
> spoc pull ghcr.io/security-profiles/runc:v1.1.5
16:32:29.795597 Pulling profile from: ghcr.io/security-profiles/runc:v1.1.5
16:32:29.795610 Verifying signature

Verification for ghcr.io/security-profiles/runc:v1.1.5 --
The following checks were performed on each of these signatures:
  - Existence of the claims in the transparency log was verified offline
  - The code-signing certificate was verified using trusted certificate authority certificates

[{"critical":{"identity":{"docker-reference":"ghcr.io/security-profiles/runc"},…}}]
16:32:33.208695 Creating file store in: /tmp/pull-3199397214
16:32:33.208713 Verifying reference: ghcr.io/security-profiles/runc:v1.1.5
16:32:33.208718 Creating repository for ghcr.io/security-profiles/runc
16:32:33.208742 Using tag: v1.1.5
16:32:33.208743 Copying profile from repository
16:32:34.119652 Reading profile
16:32:34.119677 Trying to unmarshal seccomp profile
16:32:34.120114 Got SeccompProfile: runc-v1.1.5
16:32:34.120119 Saving profile in: /tmp/profile.yaml
```

profile 现在可以在 `/tmp/profile.yaml` 或通过 `--output-file` / `-o` 指定的输出文件中找到。我们可以像 `spoc push` 那样指定用户名和密码。

`spoc` 让把安全 profile 当 OCI artifact 管理变得简单，而这些 artifact 可以直接被 operator 自身消费。

下图对比 base profile 的两种分发方式：

{{< figure src="/images/posts/kubernetes/518-oci-security-profiles/02-distribute.svg"
    caption="要解决的并不是「怎么存一份 YAML」，而是一份会被多个应用共享、且随 runtime 版本演进的文件，如何拥有版本、来源校验与跨集群可用性。" >}}

> 💡 **译注**：为什么 base profile 一定要走 registry，而不是塞进 Git 仓库或 ConfigMap？关键在于「共享」与「耦合」这对矛盾：base profile 被 N 个应用 profile 引用，只要它缺失或版本不匹配，这些应用就全都部署失败；而它自己又跟着 runtime 的发版节奏在变。Git 能给版本，却没法让 operator 在解析时校验来源、也没法跨集群复用；OCI registry 恰好把版本（tag）、不可变性（digest）、来源（cosign 签名）三件事同时给了出来，且 operator 已经有 oras 和 cosign 两把工具在手。至于「未签名直接拒绝」，是把供应链安全做成了默认拒绝，而不是可选开关。

这就是我们穿越 Security Profiles Operator 最新能力的紧凑旅程！如果你有兴趣了解更多、提供反馈或寻求帮助，欢迎通过 [Slack（#security-profiles-operator）](https://kubernetes.slack.com/messages/security-profiles-operator)或[邮件列表](https://groups.google.com/forum/#!forum/kubernetes-dev)直接联系我们。

---

## 总结

- **base profile 的价值在「叠加」，成本在「分发」**：`baseProfileName` 让应用 profile 只关心业务 syscall，但只要 base profile 缺席，主 profile 就部署失败，于是分发方式直接决定了这套机制能不能用。
- **引用写法决定可复现性**：`runc:v1.1.5` 会被后续同名 tag 覆盖，`runc@sha256:…` 则钉死内容；生产环境用 digest，便于解释「为什么昨天能起、今天起不来」。
- **验签是默认拒绝，不是可选项**：未签名的 artifact 会被 SPO 直接拒绝，这意味着在私有 registry 里自建 base profile 时必须把签名流程走通，否则 profile 拉不下来。
- **缓存有边界**：24 小时 / 1000 条，且守护进程重启即失效；改了 base profile 之后别指望立刻生效，也别把 base profile 数量当成无成本的事。
- **合并结果要自己看得见**：syscall 是合并出来的，CRD 里只有引用，出问题时无从对照；给 profile 打 `syscalls` 注解是作者给出的实用做法，也提示了「可观测性要跟着抽象层走」。
- **`spoc` 是 operator 能力的对外出口**：push 自动签名、pull 自动验签，两边都复用 operator 内部的同一套实现，因此本地验证过的 artifact 与集群里被消费的是同一个东西。
