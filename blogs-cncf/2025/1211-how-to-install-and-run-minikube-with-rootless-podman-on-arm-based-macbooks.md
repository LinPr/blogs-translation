# 如何在基于 ARM 的 MacBook 上用无根 Podman 安装并运行 Minikube

> 原文标题：How to install and run Minikube with Rootless Podman on ARM-based MacBooks
> 原文链接：https://www.cncf.io/blog/2025/05/13/how-to-install-and-run-minikube-with-rootless-podman-on-arm-based-macbooks/
> 发布日期：2025-05-13

---

## 核心要点

- 在 ARM Mac 上跑 minikube 不需要 Docker Desktop：用 Podman 5.4.0 + minikube 1.35.0 两个 brew 包即可，全程无根运行。
- 关键只有两条配置：`minikube config set rootless true`，以及 `minikube start --driver=podman --container-runtime=containerd`。
- Podman machine 是一台跑在 Mac 上的小型 Linux VM，作者给它的规格是 4 CPU / 4 GiB 内存 / 25 GiB 磁盘；`podman machine start` 每次重启 Mac 后都要执行一次。
- Podman driver 在本文写作时仍处于 experimental 阶段；启动 minikube 前必须先有 Podman machine 在跑，否则会得到 `PROVIDER_PODMAN_NOT_RUNNING`。
- 无根模式默认端口不能低于 1024，访问集群内服务要用 `kubectl port-forward`（示例把 8080 转到宿主机的 7080）。
- minikube 1.35.0 拉起的是 Kubernetes v1.32.0 + containerd 1.7.24，容器内限制为 2 CPU / 3846MB 内存。

## 导读

Mac 上用 minikube 的老路是 Docker Desktop，但它需要授权、要跑一个特权守护进程，而且许可证对企业不友好。这篇教程给出替代路径：让 Homebrew 装 Podman，把 Podman machine 当 Linux VM 用，再把 minikube 的 driver 指过去。作者的 4 个章节基本对应四个动作——装 Podman、建并启动 machine、装 minikube、跑一个 demo 应用——每一步都贴了实际终端输出，包括失败时的报错。照着做大约十分钟能得到一个可用的本地集群。

---

[minikube](https://minikube.sigs.k8s.io/docs/) 在 macOS、Linux 和 Windows 上提供本地 Kubernetes 集群。minikube 的[主要目标](https://minikube.sigs.k8s.io/docs/concepts/principles/)是成为**本地 Kubernetes 应用开发**的最佳工具，并支持所有适合该环境的 Kubernetes 特性。它以容器方式运行，也运行在 VM 里，在 Linux 上还可以直接部署（即裸金属）。两种操作系统的基于容器与基于 VM 的部署都有多种选择。你可以在 [minikube Drivers 文档页](https://minikube.sigs.k8s.io/docs/drivers/)看到完整的选项列表。本文中，我将演示如何在基于 ARM 的 MacBook 上用 Podman 安装并运行 Minikube。**注意**：在撰写本文时，Podman driver 仍处于*实验性*阶段。

## 安装 Podman

因为要用 Podman，前提是在 Mac 上装好 [Podman](https://podman.io/) 并且有一个 Podman machine 在运行。多亏了 [Homebrew](https://brew.sh/)（*macOS 缺失的包管理器*），安装 Podman（以及 minikube）比以往更容易。一条 `brew install podman` 就够了：

```
gvenzl@gvenzl-mac ~ % brew install podman
==> Downloading https://ghcr.io/v2/homebrew/core/podman/manifests/5.4.0
Already downloaded: /Users/gvenzl/Library/Caches/Homebrew/downloads/ec2ed8ba7b7cc27d27dc15f5ac0c4661b7ffb9d5debdcdafa267a209cc0081e3--podman-5.4.0.bottle_manifest.json
==> Fetching podman
==> Downloading https://ghcr.io/v2/homebrew/core/podman/blobs/sha256:8000fe73e511908388ca85e95fdddcb69bca121ef920aaf922fac46e8167afaf
####################################################################################################################################################### 100.0%
==> Pouring podman--5.4.0.arm64_sonoma.bottle.tar.gz
```

==> Caveats

为了在本地运行容器，podman 依赖一个 Linux 内核。可以用本包自带的 `podman machine` 手动启动一个。要在登录时自动启动 podman VM，还可以安装 cask "podman-desktop"。

```
zsh completions have been installed to:
  /opt/homebrew/share/zsh/site-functions
==> Summary
🍺  /opt/homebrew/Cellar/podman/5.4.0: 201 files, 78.3MB
==> Running `brew cleanup podman`...
Disable this behaviour by setting HOMEBREW_NO_INSTALL_CLEANUP.
Hide these hints with HOMEBREW_NO_ENV_HINTS (see `man brew`).
gvenzl@gvenzl-mac ~ %
```

> 💡 **译注**：为什么 Mac 上的 Podman 一定要一台「machine」？容器本质上是 Linux 内核特性（namespace + cgroup），macOS 没有这些原语，所以 Podman 只能先起一台轻量 VM，再把容器跑在里面。这一点和 Docker Desktop 的 LinuxKit VM 是同一思路，区别在于 Podman 的 VM 由 `podman machine` 显式管理——它不会开机自启（除非装 Podman Desktop），所以每次重启 Mac 后 `podman machine start` 是必须的一步，漏掉就会遇到后文那个 `PROVIDER_PODMAN_NOT_RUNNING`。

接下来需要创建并启动一个 Podman machine。Podman machine 本质上是跑在你 Mac 上的一台微型 VM，内部是一个 Podman 环境。这台 machine 可以用 `podman machine init` 初始化，用 `podman machine start` 启动。`init` 命令接受额外参数，用于指定 CPU、内存和分配给 VM 的磁盘大小等。挑一些适合你笔记本的值（我选的是 4 CPU、4GB 内存、25GB 磁盘），然后执行下面的命令：

```
gvenzl@gvenzl-mac ~ % podman machine init --cpus 4 --memory 4096 --disk-size 25
Looking up Podman Machine image at quay.io/podman/machine-os:5.4 to create VM
Getting image source signatures
Copying blob a5202b5e26ab done   |
Copying config 44136fa355 done   |
Writing manifest to image destination
a5202b5e26abdb846baed95761c47a42c5d49529752fa6fba45ea7a5ea046b52
Extracting compressed file: podman-machine-default-arm64.raw: done
Machine init complete
To start your machine run:
 
    podman machine start
 
gvenzl@gvenzl-mac ~ %
```

### 启动 Podman machine

要启动这台 machine，正如 `podman machine init` 的输出所提示的，执行 `podman machine start`。除非你改用 [Podman Desktop](https://podman-desktop.io/) 这类工具，否则每次启动 Mac 后都要执行一次这个命令。Podman machine 可以以*有根*（rootful，带 root 权限）或*无根*（rootless，默认）方式运行。我建议先用*无根*，除非你有非常好的理由不这么做。为什么？因为基本的安全考虑。如果以*有根*方式运行，你的容器（以及 minikube 环境）会带着 root 权限运行——在 Mac 的 Podman machine VM 里这可能不算大事，但在生产环境里就未必了：

```
gvenzl@gvenzl-mac ~ % podman machine start
Starting machine "podman-machine-default"
```

这台 machine 当前配置为无根模式。如果你的容器需要 root 权限（例如端口号小于 1024），或者你遇到与非 podman 客户端的兼容性问题，可以用下面的命令切换：

```
podman machine set --rootful
 
API forwarding listening on: /var/folders/t_/jtt4g5455pn3cbmxcjj4nszw0000gn/T/podman/podman-machine-default-api.sock
```

系统辅助服务未安装；podman 无法使用默认的 Docker API socket 地址。如果你希望安装它，请运行以下命令：

```
        sudo /opt/homebrew/Cellar/podman/5.4.0/bin/podman-mac-helper install
        podman machine stop; podman machine start
```

你仍然可以在终端会话中设置 `DOCKER_HOST` 来连接 Docker API 客户端：

```
        export DOCKER_HOST='unix:///var/folders/t_/jtt4g5455pn3cbmxcjj4nszw0000gn/T/podman/podman-machine-default-api.sock'
 
Machine "podman-machine-default" started successfully
gvenzl@gvenzl-mac ~ %
```

最后同样重要的是，你可以用 `podman machine ls` 查询 Podman machine 的状态：

```
gvenzl@gvenzl-mac ~ % podman machine ls
NAME                 	VM TYPE 	CREATED     	LAST UP        	CPUS    	MEMORY  	DISK SIZE
podman-machine-default*  applehv 	32 seconds ago  Currently running  4       	4GiB    	25GiB
gvenzl@gvenzl-mac ~ %
```

## 安装 minikube

和 Podman 一样，minikube 也可以通过 Homebrew 获取。直接运行 `brew install minikube`：

```
gvenzl@gvenzl-mac ~ % brew install minikube
==> Downloading https://formulae.brew.sh/api/formula.jws.json
==> Downloading https://formulae.brew.sh/api/cask.jws.json
==> Downloading https://ghcr.io/v2/homebrew/core/minikube/manifests/1.35.0
Already downloaded: /Users/gvenzl/Library/Caches/Homebrew/downloads/d45c630cc9dec65c97d897010d979d5c0c105ab7c4d983e27f33ee86a7ff62aa--minikube-1.35.0.bottle_manifest.json
==> Fetching minikube
==> Downloading https://ghcr.io/v2/homebrew/core/minikube/blobs/sha256:5736711e2
Already downloaded: /Users/gvenzl/Library/Caches/Homebrew/downloads/28a4e66e37ea4fae2794d9f8156d07f283ecc40d27cc6a4fbba9edb260e5158f--minikube--1.35.0.arm64_sonoma.bottle.tar.gz
==> Pouring minikube--1.35.0.arm64_sonoma.bottle.tar.gz
==> Caveats
zsh completions have been installed to:
  /opt/homebrew/share/zsh/site-functions
==> Summary
🍺  /opt/homebrew/Cellar/minikube/1.35.0: 10 files, 118.2MB
==> Running `brew cleanup minikube`...
Disable this behaviour by setting HOMEBREW_NO_INSTALL_CLEANUP.
Hide these hints with HOMEBREW_NO_ENV_HINTS (see `man brew`).
gvenzl@gvenzl-mac ~ %
```

### 启动 minikube

在启动 minikube 环境之前，请确认你有一个**正在运行的** Podman machine。第一步是告诉 minikube 你使用的是*无根* Podman machine，通过 `minikube config set rootless true` 完成。这条命令不会有任何输出：

```
gvenzl@gvenzl-mac ~ % minikube config set rootless true
gvenzl@gvenzl-mac ~ %
```

第二步是通过下面的命令启动 minikube：

```
 minikube start --driver=podman --container-runtime=containerd

gvenzl@gvenzl-mac ~ % minikube start --driver=podman --container-runtime=containerd
😄  minikube v1.35.0 on Darwin 15.3.1 (arm64)
    ▪ MINIKUBE_ROOTLESS=true
✨  Using the podman (experimental) driver based on user configuration
📌  Using rootless Podman driver
👍  Starting "minikube" primary control-plane node in "minikube" cluster
🚜  Pulling base image v0.0.46 ...
💾  Downloading Kubernetes v1.32.0 preload ...
    > preloaded-images-k8s-v18-v1...:  357.10 MiB / 357.10 MiB  100.00% 18.54 M
    > gcr.io/k8s-minikube/kicbase...:  452.84 MiB / 452.84 MiB  100.00% 23.24 M
E0305 18:03:24.209927   24330 cache.go:222] Error downloading kic artifacts:  not yet implemented, see issue #8426
🔥  Creating podman container (CPUs=2, Memory=3846MB) ...
📦  Preparing Kubernetes v1.32.0 on containerd 1.7.24 ...
    ▪ Generating certificates and keys ...
    ▪ Booting up control plane ...
    ▪ Configuring RBAC rules ...
🔗  Configuring CNI (Container Networking Interface) ...
🔎  Verifying Kubernetes components...
    ▪ Using image gcr.io/k8s-minikube/storage-provisioner:v5
🌟  Enabled addons: storage-provisioner, default-storageclass
🏄  Done! kubectl is now configured to use "minikube" cluster and "default" namespace by default
gvenzl@gvenzl-mac ~ %
```

下图示意这四层叠加关系：Homebrew 装在 macOS 上，Podman machine 是中间那台 Linux VM，minikube 的 kicbase 容器再跑在它内部的 rootless Podman 上：

{{< figure src="/images/posts/cncf/1211-how-to-install-and-run-minikube-with-rootless-podman-on-arm-based-macbooks/01-four-layers.svg"
    caption="四层嵌套：macOS 上只有客户端二进制，内核与容器运行时全在 Podman machine VM 内，minikube 再以 rootless 容器形式承载控制平面。" >}}

> 💡 **译注**：注意输出里那行 `E0305 ... Error downloading kic artifacts: not yet implemented`——它是 error 级别却不会中断启动。原因是 Podman driver 走的是另一条路径：kicbase 镜像由 `podman pull` 直接拉取（输出里那行 `gcr.io/k8s-minikube/kicbase... 452.84 MiB`），而 cache.go 里针对旧式缓存归档的逻辑在 Podman driver 下尚未实现。看到这行不必处理，只要后面出现 `Done!` 就说明集群已就绪。

**注意**：如果你在 Podman machine 没有运行时执行 `minikube start`，会看到这个错误：

```
gvenzl@gvenzl-mac ~ % minikube start --driver=podman --container-runtime=cri-o
😄  minikube v1.35.0 on Darwin 14.7.1 (arm64)
✨  Using the podman (experimental) driver based on user configuration
 
💣  Exiting due to PROVIDER_PODMAN_NOT_RUNNING: "podman version --format <no value>" exit status 125: Cannot connect to Podman. Please verify your connection to the Linux system using `podman system connection list`, or try `podman machine init` and `podman machine start` to manage a new Linux VM
Error: unable to connect to Podman socket: failed to connect: dial tcp 127.0.0.1:58608: connect: connection refused
📘  Documentation: https://minikube.sigs.k8s.io/docs/drivers/podman/
 
gvenzl@gvenzl-mac ~ %
```

## 使用 minikube

minikube 装好之后就可以开始了。这里有几个常用命令：

- 停止 minikube：`minikube stop`
- 重启已有的 minikube 环境：`minikube start`
- 在不影响已部署应用的前提下暂停 Kubernetes：`minikube pause`
- 取消暂停：`minikube unpause`
- 用 kubectl 与 minikube 交互：
  - 如果你没装 kubectl，用 `minikube kubectl --`，例如 `minikube kubectl -- get po -A` 获取所有 Pod
  - 你可以为 `minikube kubectl` 创建别名：`alias kubectl="minikube kubectl --"`
  - 如果你装了 kubectl，minikube 已经把它配置好去连接本地集群。你可以在上面 `minikube start ...` 命令输出的最后一行看到这一点
- 启动 Kubernetes Dashboard：`minikube dashboard`，dashboard 会自动在你的默认浏览器中打开

### 在 minikube 上运行你的应用

[minikube Get Started!](https://minikube.sigs.k8s.io/docs/start) 页面列出了一个方便部署到集群的示例应用，见第 4 节「Deploy applications」。要测试你的 minikube 安装，可以启动 echo-server 应用。记住你可以用 `minikube kubectl` 的简写，但为了完整性，我使用完整语法。

创建一个示例 Deployment 并把它暴露在 8080 端口：

```
minikube kubectl -- create deployment hello-minikube --image=kicbase/echo-server:1.0
minikube kubectl -- expose deployment hello-minikube --type=NodePort --port=8080
```

Deployment 的部署可能需要一点时间，但最终它会在你运行 `minikube kubectl -- get services hello-minikube` 时出现：

```
gvenzl@gvenzl-mac ~ % minikube kubectl -- get services hello-minikube
NAME         	TYPE   	CLUSTER-IP  	EXTERNAL-IP   PORT(S)      	AGE
hello-minikube   NodePort   10.104.20.158   <none>    	8080:31532/TCP   9s
gvenzl@gvenzl-mac ~ %
```

应用现在通过 8080 端口暴露在集群*内部*。要让它可以从外部世界访问——也就是直接从你的 Mac 访问——需要使用端口转发。例如，要把应用转发到 7080 端口：`minikube kubectl -- port-forward service/hello-minikube 7080:8080`

```
gvenzl@gvenzl-mac ~ % minikube kubectl -- port-forward service/hello-minikube 7080:8080
Forwarding from 127.0.0.1:7080 -> 8080
Forwarding from [::1]:7080 -> 8080
```

现在你可以在 <http://localhost:7080/> 访问该应用了。

---

## 总结

- **两条配置决定成败**：`minikube config set rootless true` 必须与 Podman machine 的无根模式一致，否则 minikube 会按有根路径去连 socket 并失败。
- **启动顺序不可颠倒**：先 `podman machine start`，再 `minikube start`；重启 Mac 后两者都需要重新拉起，报错信息 `PROVIDER_PODMAN_NOT_RUNNING` 就是顺序错乱的信号。
- **资源是两处独立分配**：`podman machine init` 的 `--cpus/--memory` 定的是 VM 规格，`minikube start` 里容器实际拿到的是 2 CPU / 3846MB，别以为改了 VM 参数 minikube 就会全用上。
- **无根模式的端口限制**：不能直接绑 1024 以下端口，外部访问一律走 `port-forward`；NodePort 的 31532 只在集群网络内有效。
- **driver 仍是 experimental**：`cache.go` 那条 error 是无害的实现缺口，但意味着升级 minikube 时 Podman driver 的行为可能变化，生产用途请改回稳定 driver。
