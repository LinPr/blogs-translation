# 如何在 Kubernetes 中安装插件，以及上手必备的那些插件

> 原文标题：How to install plugins in Kubernetes and essential plugins to get started
> 原文链接：https://www.cncf.io/blog/2024/09/10/how-to-install-plugins-in-kubernetes-and-essential-plugins-to-get-started/
> 发布日期：2024-09-10
> 原文作者：Syed Asad Raza

---

## 核心要点

- 所谓「Kubernetes 插件」几乎都指 kubectl 插件：kubectl 遇到不认识的子命令时，会在 `PATH` 里找名为 `kubectl-<子命令>` 的可执行文件并执行它，无需任何注册步骤。
- Krew 是 kubectl 插件的包管理器，本身也是一个 kubectl 插件（`kubectl-krew`），装完必须把 `~/.krew/bin` 加进 `PATH` 才能用。
- 安装 Krew 的关键是那行 `export PATH="${KREW_ROOT:-$HOME/.krew}/bin:$PATH"`，漏掉它会出现「命令存在但找不到」。
- 五个起步插件覆盖高频痛点：`neat` 清理 manifest 噪声、`ctx`/`ns` 切上下文与命名空间、`who-can` 排查 RBAC、`view-secret` 解码 Secret、`replace-image` 免编辑改镜像。
- `neat` 可以接管道使用（`kubectl get pod -o yaml | kubectl neat`），这是它最有价值的用法——把线上对象还原成可读的、可提交的干净 YAML。

## 导读

这篇文章要解决的问题很具体：kubectl 原生只覆盖「增删改查集群对象」，而日常真正耗时的是切上下文、解 Secret、查 RBAC 权限、清理 YAML 噪声这些琐事。作者的答案是先用 Krew 把插件管理这一层做掉，再装五个覆盖高频场景的插件。文章给出的是可直接复制执行的安装与使用命令，没有多余铺垫。读完你会有两条收获：一套可复用的插件管理流程，以及五个能立刻减少日常敲命令次数的工具。

---

### Kubernetes 是一个强大的容器编排平台，但它的能力可以通过插件得到显著扩展。插件提供了额外的功能，能够增强 Kubernetes 集群的运维能力、简化工作流，并加入开箱即用之外的能力。在本指南中，我们会探讨如何在 Kubernetes 中安装插件，并介绍几个帮助你上手的必备插件。

## 什么是 Kubernetes 插件？

Kubernetes 插件，或者说「kubectl 插件」，是扩展 kubectl 命令行工具功能的工具。这些插件可以由社区或 Kubernetes 管理员开发，用来增加特定功能、或自动化某些任务。它们被设计成可以无缝融入你现有的 Kubernetes 环境，在保持 Kubernetes 核心功能不变的前提下提供额外能力。

下图是它真实的调用机制——没有任何注册表，纯靠文件名匹配：

{{< figure src="/images/posts/cncf/923-how-to-install-plugins-in-kubernetes-and-essential-plugins-to-get-started/01-dispatch.svg"
    caption="kubectl 的插件分发机制：子命令未被内建实现时，kubectl 在 PATH 中查找前缀为 kubectl- 的同名可执行文件，并把参数转交它执行。" >}}

## 为什么要用 Kubernetes 插件？

插件可以帮你：

- 自动化重复性任务：通过自动化常见操作加速工作流。
- 增强安全性：集成安全工具，更好地管理与监控集群。
- 简化管理：用能提供额外洞察、或简化复杂命令的工具，让集群管理更容易。

## 在 Kubernetes 中安装插件

要在 Kubernetes 中安装插件，请按以下步骤操作：

## 第 1 步：准备环境

**确保你具备以下前置条件：**

- kubectl：Kubernetes 的命令行工具。
- krew：kubectl 插件的包管理器。

## 第 2 步：安装 Krew

Krew 是 kubectl 的插件管理器，让发现和安装插件变得容易。按以下步骤安装 Krew：

1. 下载 Krew：

```
(
  set -x; cd "$(mktemp -d)" &&
  OS="$(uname | tr '[:upper:]' '[:lower:]')" &&
  ARCH="$(uname -m | sed 's/x86_64/amd64/;s/arm.*/arm/;s/aarch64$/arm64/')" &&
  KREW="krew-${OS}_${ARCH}" &&
  curl -fsSLO "https://github.com/kubernetes-sigs/krew/releases/latest/download/${KREW}.tar.gz" &&
  tar zxvf "${KREW}.tar.gz" &&
  ./"${KREW}" install krew
)
```

2. 把 Krew 加进 PATH：

```
export PATH="${KREW_ROOT:-$HOME/.krew}/bin:$PATH"
```

3. 验证安装：

```
kubectl krew
```

如果安装成功，你应该能看到一列 Krew 命令。

下图是这条链路在做什么：

{{< figure src="/images/posts/cncf/923-how-to-install-plugins-in-kubernetes-and-essential-plugins-to-get-started/02-krew-install.svg"
    caption="krew 安装插件的链路：从索引里查到插件定义，按平台下载对应产物，解压后落到 ~/.krew/bin，由 PATH 让 kubectl 能找到。" >}}

> 💡 **译注**：为什么必须手动改 `PATH`？因为 kubectl 是「按文件名找可执行文件」，而 krew 把插件装在 `~/.krew/bin` 这种非标准目录下。不改 `PATH`，`kubectl-krew` 连同后续装的所有插件都无法被 kubectl 发现——报错会是「unknown command」而不是「plugin not installed」，很容易误判。另外 `install krew` 这步在管理员权限下会装到 `$KREW_ROOT/bin`，多用户机器上要注意 `KREW_ROOT` 指向何处。

## 第 3 步：用 Krew 安装插件

Krew 装好后，你就可以搜索并安装插件了。做法如下：

1. 搜索插件：

```
kubectl krew search
```

该命令会列出所有可用插件。

2. 安装插件：例如要安装 `kubectl neat`——它清理 Kubernetes manifest 使其更易读——执行：

```
kubectl krew install neat
```

3. 使用已安装的插件：现在只要在命令前加上 kubectl 就能用这个插件了。例如：

```
kubectl neat -f my-pod.yaml
```

该命令会清理 `my-pod.yaml` 文件，使其更易读。

## 上手必备的 Kubernetes 插件

以下是一些每位 Kubernetes 用户都值得考虑的必备插件：

1. `kubectl-neat`
   用途：通过移除 managed fields、默认值等噪声来简化 Kubernetes manifest，使其更易读易懂。

   安装：

```
kubectl krew install neat
```

   用法：

```
kubectl get pod my-pod -o yaml | kubectl neat
```

2. `kubectl-ctx` 与 `kubectl-ns`
   用途：快速在不同 Kubernetes 上下文和命名空间之间切换。这两个插件有助于高效管理多集群与多命名空间。

   安装：

```
kubectl krew install ctx
kubectl krew install ns
```

   用法：

```
kubectl ctx    # List all contexts
kubectl ctx my-context    # Switch to 'my-context'
kubectl ns my-namespace   # Switch to 'my-namespace'
```

3. `kubectl-who-can`
   用途：帮助识别哪些用户或 ServiceAccount 有权在集群中执行特定操作。这在排查 RBAC 问题时尤其有用。

   安装：

```
kubectl krew install who-can
```

   用法：

```
kubectl who-can create pods
```

4. `kubectl-view-secret`
   用途：让查看 Kubernetes Secret 更容易。该插件把 base64 编码的 Secret 解码成人类可读的格式。

   安装：

```
kubectl krew install view-secret
```

   用法：

```
kubectl view-secret my-secret
```

5. `kubectl-replace-image`
   用途：方便地替换运行中的 Kubernetes Deployment 里的容器镜像。当你想快速更换某个 Deployment 的镜像、而不想编辑 manifest 文件时很有用。

   安装：

```
kubectl krew install replace-image
```

   用法：

```
kubectl replace-image deployment/my-deployment container-name=new-image:tag
```

## 结语

插件是扩展 Kubernetes 功能、简化工作流的强大方式。使用 Krew 来安装与管理插件，你可以轻松为自己的 Kubernetes 工具箱加入新能力，并提升集群管理水平。从本指南提到的必备插件开始，再去浏览那份庞大的可用插件清单，找到最适合你需求的工具。

---

## 总结

- **插件机制极简，代价是隐式**：`kubectl-<name>` 出现在 `PATH` 里就算「已安装」，没有注册表也没有版本协议，所以出问题时先查 `PATH`。
- **Krew 解决的是分发问题，不是能力问题**：它让「发现 → 安装 → 升级」有统一入口，但插件本身仍是独立二进制，权限与安全性要自己评估。
- **`neat` 的管道用法比 `-f` 更有价值**：把线上运行对象的 YAML 还原干净，是从「存量集群」反推「可提交 manifest」的常用手段。
- **`ctx` / `ns` 与 `who-can` 属于同一类效率工具**：前者省去反复 `--context` / `-n`，后者把 RBAC 从「读 RoleBinding」变成「问一句谁能做」。
- **`view-secret` 是便利也是风险**：它降低了读到明文凭据的门槛，团队应配合审计日志一起使用。
- 一句话概括：真正的收益不在插件数量，而在这条链路上——用 Krew 管分发包，用五个插件把每天重复的 kubectl 操作压缩成一条命令。
