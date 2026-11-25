# WSL+Docker：在 Windows 桌面上跑 Kubernetes

> 原文标题：WSL+Docker: Kubernetes on the Windows Desktop
> 原文链接：https://kubernetes.io/blog/2020/05/21/wsl-docker-kubernetes-on-the-windows-desktop/
> 发布日期：2020-05-21
> 原文作者：Nuno do Carmo（Docker Captain、WSL Corsair）、Ihor Dvoretskyi（CNCF Developer Advocate）

---

## 核心要点

- 整套本地方案只依赖三样东西：Windows 10 2004（Build 19041）、WSL2、Docker Desktop 2.2.0.4 稳定版；在 Docker Desktop 里勾上「Enable the experimental WSL 2 based engine」并在设置里把 Ubuntu-18.04 发行版挂上去，`docker` 与 `kubectl` 才会出现在 WSL2 发行版里。
- 开启 WSL2 后端时，Docker Desktop 会在幕后额外创建两个发行版来跑 daemon 与 CLI 工具；此时 `kubectl` 只有 Client Version（1.15.5）、没有 server，必须先建集群。
- KinD v0.7.0 用一条 `kind create cluster --name wslkind` 起单节点集群，用 `kind-3nodes.yaml` 起 1 个 control-plane + 2 个 worker 的三节点集群——多节点正是它相对 Minikube 的关键优势。
- Minikube 在 WSL2 上只能用 `--driver=none`，需要先补装 `conntrack`，再按 Daniel Llewellyn 的脚本启用 SystemD，作者因此把它的安装难度评为「中等」。
- Dashboard 的 Service 是 ClusterIP，必须借 `kubectl proxy` 转发；登录要用 `admin-user` ServiceAccount 的 token，直接填 kubeconfig 会因缺少凭据报 500「Not enough data to create auth info structure」。
- 作者给出的取舍：KinD 安装极简、支持多节点、持久化「能用但不是为它设计的」；Minikube 有内置插件与持久化，但不支持多节点。

## 导读

这是一篇从零开始的实操记录：在一台纯 Windows 10 工作站上，用 WSL2 + Docker Desktop 依次把 KinD 和 Minikube 装起来，各起一套本地 Kubernetes，再挂上 Dashboard 看可视化。真正有价值的不是那几条安装命令，而是两处「为什么」——为什么 Docker Desktop 打开 WSL2 后端后会凭空多出两个发行版，以及为什么 Windows 浏览器能通过 `localhost:8443` 摸到 WSL2 里的 apiserver。文末那张对照表（多节点、插件、持久化）直接给出了选型答案：想练多节点控制面就用 KinD，想省事用 Minikube 的插件。所有版本的 pin（Win10 2004、Docker Desktop 2.2.0.4、KinD v0.7.0、Dashboard v2.0.0-rc6）都还在文里，复现时照着抄即可。

---

## 简介

刚接触 Windows 10 与 WSL2，或者刚接触 Docker 与 Kubernetes？欢迎阅读这篇博客：我们会从零开始安装 [KinD](https://kind.sigs.k8s.io/)（Kubernetes in Docker）与 [Minikube](https://minikube.sigs.k8s.io/docs/)。

## 为什么要在 Windows 上跑 Kubernetes？

过去几年里，Kubernetes 已成为在分布式环境中运行容器化服务与应用的事实标准平台。虽然市面上有大量发行版与安装器，可以在云环境（公有云、私有云或混合云）乃至裸金属环境里部署 Kubernetes，但仍然存在本地部署并运行 Kubernetes 的需求——比如在开发者自己的工作站上。

Kubernetes 最初是为在 Linux 环境中部署和使用而设计的。然而有相当多的用户（不只是应用开发者）把 Windows 当作日常主力系统。当微软推出 WSL——也就是 [Windows Subsystem for Linux](https://learn.microsoft.com/en-us/windows/wsl/)——之后，Windows 与 Linux 环境之间的界线变得更加模糊了。

而且，WSL 几乎让「在 Windows 上跑 Kubernetes」变得毫无障碍。

下面我们简要介绍如何安装并使用各种在本地方案中运行 Kubernetes 的解法。

## 前置条件

既然本文要讲怎么装 KinD，我们就不深入展开 KinD 各项依赖的安装细节了。

不过，这里是所需前置条件及其版本/通道的清单：

- 操作系统：Windows 10 version 2004，Build 19041
- [已启用 WSL2](https://learn.microsoft.com/en-us/windows/wsl/wsl2-install)
  - 为了让发行版默认以 WSL2 方式安装，装好 WSL2 后请在 Powershell 里执行 `wsl.exe --set-default-version 2`
- 从 Microsoft Store 安装的 WSL2 发行版——本文使用的是 Ubuntu-18.04
- [Docker Desktop for Windows](https://hub.docker.com/editions/community/docker-ce-desktop-windows)，稳定通道——本文使用的是 2.2.0.4
- [可选] 从 Microsoft Store 安装的 Microsoft Terminal
  - 打开 Microsoft Store 搜索「Terminal」，它（通常）会是第一个结果

其实就这些。Docker Desktop for Windows 这会儿还不需要配置任何东西，下一节我们再讲。

整篇文章涉及的四层结构如下图所示，后面每一步都能对应到其中某一层：

{{< figure src="/images/posts/kubernetes/335-wsl-docker-kubernetes-on-the-windows-desktop/01-stack.svg"
    caption="本地方案的分层：Windows 侧只负责消费端口，WSL2 发行版提供命令，Docker Desktop 的后端提供 daemon 与 socket，最底层才是真正跑节点的 KinD 或 Minikube。" >}}

读这张图时可以记住一个判据：**某条命令能用，说明它所在的那一层已经打通**。文中那几次 `docker version` 就是这个判据的实测：只勾引擎时仍然报错（第三层没接上），把发行版挂上去之后才通过。

## WSL2：初次接触

一切就绪后，可以从开始菜单启动 WSL2 终端，输入「Ubuntu」来搜索应用与文档：

找到之后点一下名字，就会启动默认的 Windows 控制台并运行 Ubuntu 的 bash shell。

和任何正常的 Linux 发行版一样，你需要创建一个用户并设置密码。

### [可选] 更新 `sudoers`

由于我们通常是在自己的本地电脑上工作，把 `sudoers` 更新一下、让 `%sudo` 组免密会比较舒服：

```
# Edit the sudoers with the visudo command
sudo visudo

# Change the %sudo group to be password-less
%sudo   ALL=(ALL:ALL) NOPASSWD: ALL

# Press CTRL+X to exit
# Press Y to save
# Press Enter to confirm
```

### 更新 Ubuntu

在进入 Docker Desktop 的设置之前，先把系统更新一下，确保我们从一个最好的状态开始：

```
# Update the repositories and list of the packages available
sudo apt update
# Update the system based on the packages installed > the "-y" will approve the change automatically
sudo apt upgrade -y
```

## Docker Desktop：有了 WSL2 更快

在进入设置之前，先做个小测试，它会很直观地展示与 Docker Desktop 的新集成有多妙：

```
# Try to see if the docker cli and daemon are installed
docker version
# Same for kubectl
kubectl version
```

报错了？完美！这其实是好消息，接下来我们去看设置。

### Docker Desktop 设置：启用 WSL2 集成

如果 Docker Desktop for Windows 还没启动，先启动它。打开 Windows 开始菜单输入「docker」，点击名字启动应用：

现在你应该能在任务栏靠时钟那一侧看到 Docker 图标了。

点击 Docker 图标并选择设置，会弹出一个新窗口：

默认情况下 WSL2 集成是未激活的，所以请勾选「Enable the experimental WSL 2 based engine」然后点「Apply & Restart」：

> 💡 **译注**：这个勾选项背后，Docker Desktop 会在 WSL2 里额外创建两个发行版（通常叫 `docker-desktop` 与 `docker-desktop-data`），把 daemon、socket 和 CLI 都塞进去。这也解释了下一节的现象：宿主的 Windows 侧装了一份 `docker.exe`，但 Ubuntu 发行版里什么都还没有——两边是两个独立的文件系统，必须显式「挂接」才能共享这些命令。

不过，这第一个设置还不足以让我们在自己的发行版里运行命令。如果现在试，还是会碰到和刚才一样的错误。

为了修好它、真正用上这些命令，我们还需要告诉 Docker Desktop 把自己「挂接」到我们的发行版上：

现在切回 WSL2 终端，看看能不能（终于）把命令跑起来：

```
# Try to see if the docker cli and daemon are installed
docker version
# Same for kubectl
kubectl version
```

> 提示：如果什么反应都没有，重启 Docker Desktop，并在 Powershell 里重启 WSL 进程：`Restart-Service LxssManager`，然后开一个新的 Ubuntu 会话。

成功了！基础设置到此完成，接下来安装 KinD。

## KinD：把 Kubernetes 塞进一个容器

现在我们有了装好并配置好的 Docker，刚才的测试也通过了。

不过仔细看 `kubectl` 的输出会发现：它找到了「Client Version」（1.15.5），却没找到任何 server。

这很正常，因为我们并没有启用 Docker 自带的 Kubernetes 集群。所以接下来安装 KinD，创建我们的第一个集群。

出处总是值得提一句，所以我们会（部分地）照着 [KinD 官网的操作指南](https://kind.sigs.k8s.io/docs/user/quick-start/)来做：

```
# Download the latest version of KinD
curl -Lo ./kind https://github.com/kubernetes-sigs/kind/releases/download/v0.7.0/kind-linux-amd64
# Make the binary executable
chmod +x ./kind
# Move the binary to your executable path
sudo mv ./kind /usr/local/bin/
```

### KinD：第一个集群

可以创建第一个集群了：

```
# Check if the KUBECONFIG is not set
echo $KUBECONFIG
# Check if the .kube directory is created > if not, no need to create it
ls $HOME/.kube
# Create the cluster and give it a name (optional)
kind create cluster --name wslkind
# Check if the .kube has been created and populated with files
ls $HOME/.kube
```

> 提示：如你所见，终端换过了，所以那些漂亮的图标都能显示出来。

集群创建成功。因为我们用的是 Docker Desktop，网络已经替我们配好了，可以直接用。

于是我们可以在 Windows 的浏览器里打开 `Kubernetes master` 的 URL：

这正是 Docker Desktop for Windows 配 WSL2 后端的真正威力所在。Docker 做了一次非常漂亮的集成。

### KinD：数到 1 - 2 - 3

第一个集群建好了，是最「普通」的单节点集群：

```
# Check how many nodes it created
kubectl get nodes
# Check the services for the whole cluster
kubectl get all --all-namespaces
```

对大多数人来说这已经够了，但我们不妨用一下最酷的特性之一：多节点集群。

```
# Delete the existing cluster
kind delete cluster --name wslkind
# Create a config file for a 3 nodes cluster
cat << EOF > kind-3nodes.yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
  - role: worker
  - role: worker
EOF
# Create a new cluster with the config file
kind create cluster --name wslkindmultinodes --config ./kind-3nodes.yaml
# Check how many nodes it created
kubectl get nodes
```

> 提示：取决于你执行「get nodes」有多快，可能并非所有节点都已就绪；等几秒再跑一次，一切就该 Ready 了。

就这样，我们建出了一个三节点集群。再看一眼服务，会发现其中好几个已经有三个副本了：

```
# Check the services for the whole cluster
kubectl get all --all-namespaces
```

### KinD：能看到漂亮的 Dashboard 吗？

在命令行上干活总是好的，也很有洞察力。但处理 Kubernetes 的时候，我们总会在某个时刻想要一个可视化总览。

为此有了 [Kubernetes Dashboard](https://github.com/kubernetes/dashboard) 项目。它的安装和首次连接测试都很快，开始吧：

```
# Install the Dashboard application into our cluster
kubectl apply -f https://raw.githubusercontent.com/kubernetes/dashboard/v2.0.0-rc6/aio/deploy/recommended.yaml
# Check the resources it created based on the new namespace created
kubectl get all -n kubernetes-dashboard
```

由于它创建的 Service 是 ClusterIP（即内部网络地址），直接在 Windows 浏览器里输入 URL 是访问不到的：

正因如此，我们需要创建一个临时代理：

```
# Start a kubectl proxy
kubectl proxy
# Enter the URL on your browser: http://localhost:8001/api/v1/namespaces/kubernetes-dashboard/services/https:kubernetes-dashboard:/proxy/
```

最后是登录。我们可以填一个 Token（但我们还没创建），或者填入集群的 `kubeconfig` 文件。

如果用 `kubeconfig` 登录，会得到「Internal error (500): Not enough data to create auth info structure」这个错误，原因是 `kubeconfig` 文件里缺少凭据。

为了不让你踩同一个坑，我们按[推荐的 RBAC 做法](https://github.com/kubernetes/dashboard/blob/master/docs/user/access-control/creating-sample-user.md)来。

新开一个 WSL2 会话：

```
# Create a new ServiceAccount
kubectl apply -f - <<EOF
apiVersion: v1
kind: ServiceAccount
metadata:
  name: admin-user
  namespace: kubernetes-dashboard
EOF
# Create a ClusterRoleBinding for the ServiceAccount
kubectl apply -f - <<EOF
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: admin-user
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: cluster-admin
subjects:
- kind: ServiceAccount
  name: admin-user
  namespace: kubernetes-dashboard
EOF
```

```
# Get the Token for the ServiceAccount
kubectl -n kubernetes-dashboard describe secret $(kubectl -n kubernetes-dashboard get secret | grep admin-user | awk '{print $1}')
# Copy the token and copy it into the Dashboard login and press "Sign in"
```

成功！顺便看看列出来的节点：

三个节点漂漂亮亮地出现了。

## Minikube：随处可得的 Kubernetes

现在我们有了装好并配置好的 Docker，刚才的测试也通过了。

不过仔细看 `kubectl` 的输出会发现：它找到了「Client Version」（1.15.5），却没找到任何 server。

这很正常，因为我们并没有启用 Docker 自带的 Kubernetes 集群。所以接下来安装 Minikube，创建我们的第一个集群。

出处总是值得提一句，所以我们会（部分地）照着 [Kubernetes.io 网站的操作指南](https://kubernetes.io/docs/tasks/tools/install-minikube/)来做：

```
# Download the latest version of Minikube
curl -Lo minikube https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
# Make the binary executable
chmod +x ./minikube
# Move the binary to your executable path
sudo mv ./minikube /usr/local/bin/
```

### Minikube：先更新宿主

照着操作指南，它说要加 `--driver=none` 参数，让 Minikube 直接跑在宿主与 Docker 上。

不幸的是，我们会得到一个错误：运行 Kubernetes v1.18 需要「conntrack」。

```
# Create a minikube one node cluster
minikube start --driver=none
```

> 提示：如你所见，终端换过了，所以那些漂亮的图标都能显示出来。

那就装一下缺的包来解决：

```
# Install the conntrack package
sudo apt install -y conntrack
```

再试一次：

```
# Create a minikube one node cluster
minikube start --driver=none
# We got a permissions error > try again with sudo
sudo minikube start --driver=none
```

好吧，这个错误可能会很麻烦……但那是在过去。幸运的是，现在已经有了解法。

### Minikube：启用 SystemD

要在 WSL2 上启用 SystemD，我们会套用 [Daniel Llewellyn](https://twitter.com/diddledan) 的[脚本](https://forum.snapcraft.io/t/running-snaps-on-wsl2-insiders-only-for-now/13033)。

我建议大家读一读他的完整博文，看看他是怎么走到这个方案、以及为了修掉若干问题做了哪些迭代。

总而言之，命令如下：

```
# Install the needed packages
sudo apt install -yqq daemonize dbus-user-session fontconfig
```

```
# Create the start-systemd-namespace script
sudo vi /usr/sbin/start-systemd-namespace
#!/bin/bash

SYSTEMD_PID=$(ps -ef | grep '/lib/systemd/systemd --system-unit=basic.target$' | grep -v unshare | awk '{print $2}')
if [ -z "$SYSTEMD_PID" ] || [ "$SYSTEMD_PID" != "1" ]; then
    export PRE_NAMESPACE_PATH="$PATH"
    (set -o posix; set) | \
        grep -v "^BASH" | \
        grep -v "^DIRSTACK=" | \
        grep -v "^EUID=" | \
        grep -v "^GROUPS=" | \
        grep -v "^HOME=" | \
        grep -v "^HOSTNAME=" | \
        grep -v "^HOSTTYPE=" | \
        grep -v "^IFS='.*"$'\n'"'" | \
        grep -v "^LANG=" | \
        grep -v "^LOGNAME=" | \
        grep -v "^MACHTYPE=" | \
        grep -v "^NAME=" | \
        grep -v "^OPTERR=" | \
        grep -v "^OPTIND=" | \
        grep -v "^OSTYPE=" | \
        grep -v "^PIPESTATUS=" | \
        grep -v "^POSIXLY_CORRECT=" | \
        grep -v "^PPID=" | \
        grep -v "^PS1=" | \
        grep -v "^PS4=" | \
        grep -v "^SHELL=" | \
        grep -v "^SHELLOPTS=" | \
        grep -v "^SHLVL=" | \
        grep -v "^SYSTEMD_PID=" | \
        grep -v "^UID=" | \
        grep -v "^USER=" | \
        grep -v "^_=" | \
        cat - > "$HOME/.systemd-env"
    echo "PATH='$PATH'" >> "$HOME/.systemd-env"
    exec sudo /usr/sbin/enter-systemd-namespace "$BASH_EXECUTION_STRING"
fi
if [ -n "$PRE_NAMESPACE_PATH" ]; then
    export PATH="$PRE_NAMESPACE_PATH"
fi
```

```
# Create the enter-systemd-namespace
sudo vi /usr/sbin/enter-systemd-namespace
#!/bin/bash

if [ "$UID" != 0 ]; then
    echo "You need to run $0 through sudo"
    exit 1
fi

SYSTEMD_PID="$(ps -ef | grep '/lib/systemd/systemd --system-unit=basic.target$' | grep -v unshare | awk '{print $2}')"
if [ -z "$SYSTEMD_PID" ]; then
    /usr/sbin/daemonize /usr/bin/unshare --fork --pid --mount-proc /lib/systemd/systemd --system-unit=basic.target
    while [ -z "$SYSTEMD_PID" ]; do
        SYSTEMD_PID="$(ps -ef | grep '/lib/systemd/systemd --system-unit=basic.target$' | grep -v unshare | awk '{print $2}')"
    done
fi

if [ -n "$SYSTEMD_PID" ] && [ "$SYSTEMD_PID" != "1" ]; then
    if [ -n "$1" ] && [ "$1" != "bash --login" ] && [ "$1" != "/bin/bash --login" ]; then
        exec /usr/bin/nsenter -t "$SYSTEMD_PID" -a \
            /usr/bin/sudo -H -u "$SUDO_USER" \
            /bin/bash -c 'set -a; source "$HOME/.systemd-env"; set +a; exec bash -c '"$(printf "%q" "$@")"
    else
        exec /usr/bin/nsenter -t "$SYSTEMD_PID" -a \
            /bin/login -p -f "$SUDO_USER" \
            $(/bin/cat "$HOME/.systemd-env" | grep -v "^PATH=")
    fi
    echo "Existential crisis"
fi
```

```
# Edit the permissions of the enter-systemd-namespace script
sudo chmod +x /usr/sbin/enter-systemd-namespace
# Edit the bash.bashrc file
sudo sed -i 2a"# Start or enter a PID namespace in WSL2\nsource /usr/sbin/start-systemd-namespace\n" /etc/bash.bashrc
```

最后退出并启动一个新会话。你**不需要**停掉 WSL2，开个新会话就够了。

### Minikube：第一个集群

可以创建第一个集群了：

```
# Check if the KUBECONFIG is not set
echo $KUBECONFIG
# Check if the .kube directory is created > if not, no need to create it
ls $HOME/.kube
# Check if the .minikube directory is created > if yes, delete it
ls $HOME/.minikube
# Create the cluster with sudo
sudo minikube start --driver=none
```

为了能以我们自己的用户（而不是 `sudo`）来使用 `kubectl`，Minikube 建议执行 `chown`：

```
# Change the owner of the .kube and .minikube directories
sudo chown -R $USER $HOME/.kube $HOME/.minikube
# Check the access and if the cluster is running
kubectl cluster-info
# Check the resources created
kubectl get all --all-namespaces
```

集群创建成功。Minikube 用的是 WSL2 的 IP，这很有好处——其中之一就是我们可以在 Windows 浏览器里打开 `Kubernetes master` 的 URL：

而 WSL2 集成的真正威力在这里：一旦在 WSL2 发行版里开放 `8443` 端口，它其实会被转发到 Windows，于是我们不用记 IP 地址，也能通过 `localhost` 访问 `Kubernetes master` 的 URL。

> 💡 **译注**：WSL2 是一台轻量虚拟机，拥有独立的内核与虚拟网卡，所以「WSL2 里的 localhost」和「Windows 的 localhost」本来是两回事。微软在 WSL2 里加了本地端口转发：只要某个端口在 Linux 侧监听，Windows 侧访问 `localhost:<port>` 就会被代理进去。这也是为什么文中的 `kubectl proxy`（8001）和 Minikube 的 8443 都能直接在 Windows 浏览器里打开，而无须查 `ip addr`。

### Minikube：能看到漂亮的 Dashboard 吗？

在命令行上干活总是好的，也很有洞察力。但处理 Kubernetes 的时候，我们总会在某个时刻想要一个可视化总览。

为此 Minikube 内置了 [Kubernetes Dashboard](https://github.com/kubernetes/dashboard)。有了它，运行和访问 Dashboard 都非常简单：

```
# Enable the Dashboard service
sudo minikube dashboard
# Access the Dashboard from a browser on Windows side
```

这条命令同时会创建一个代理，也就是说一旦我们按 `CTRL+C` 结束命令，Dashboard 就再也访问不到了。

不过，如果去看 `kubernetes-dashboard` 这个 namespace，会发现那个 Service 仍然在：

```
# Get all the services from the dashboard namespace
kubectl get all --namespace kubernetes-dashboard
```

我们来编辑这个 Service，把类型改成 `LoadBalancer`：

```
# Edit the Dashoard service
kubectl edit service/kubernetes-dashboard --namespace kubernetes-dashboard
# Go to the very end and remove the last 2 lines
status:
  loadBalancer: {}
# Change the type from ClusterIO to LoadBalancer
  type: LoadBalancer
# Save the file
```

再查看一次 Dashboard 的 Service，然后通过 LoadBalancer 访问 Dashboard：

```
# Get all the services from the dashboard namespace
kubectl get all --namespace kubernetes-dashboard
# Access the Dashboard from a browser on Windows side with the URL: localhost:<port exposed>
```

## 结论

显然我们离「做完」还很远：还可以加上 LoadBalancing，或者接入其他服务（存储、ingress、registry 等等……）。

至于 WSL2 上的 Minikube，由于它需要启用 SystemD，我们可以把它看作一个中等难度的方案。

那么两种方案，哪个才是「最适合你的」？它们各有优点和缺点，下面这份总览只代表我们两人的看法：

| 维度 | KinD | Minikube |
| --- | --- | --- |
| 在 WSL2 上安装 | 非常容易 | 中等 |
| 多节点 | 支持 | 不支持 |
| 插件 | 手动安装 | 内置 |
| 持久化 | 支持，但不是为它设计的 | 支持 |
| 替代品 | K3d | Microk8s |

希望你能真切体会到 WSL2 - Docker Desktop - KinD/Minikube 这几个组件之间的集成，也希望它给你带来一些思路，或者更好的是，解答了你在 Windows + WSL2 上用 KinD 和/或 Minikube 的 Kubernetes 工作流中的一些疑问。

Kubernetes 的海洋里，下次冒险再见。

[Nuno](https://twitter.com/nunixtech) & [Ihor](https://twitter.com/idvoretskyi)

---

## 总结

- **这套栈的骨架是三层**：Windows 10 提供浏览器与终端；WSL2 提供 Linux 内核与发行版；Docker Desktop 的 WSL2 后端把 daemon 和 CLI 注入发行版。缺任何一层，`docker version` 都不会通——文中的「先报错、再配置、后成功」就是刻意设计的验证步骤。
- **KinD 的本质是「容器里的节点」**：每个 node 就是一个运行 kubeadm 节点的容器，所以 `kind` 才会依赖 Docker；而 Minikube 的 `--driver=none` 走的是反方向，把组件直接装在发行版里，因此需要 `conntrack` 与 SystemD 这些宿主级依赖。
- **Dashboard 的两种登录姿势里只有一个能用**：kubeconfig 里没有 client 凭据，所以 500 错误与操作无关，是数据缺失；`admin-user` + `cluster-admin` 的 ClusterRoleBinding 才是这个版本的可用路径（生产环境显然不该这么绑）。
- **多节点是分水岭**：如果目标是验证控制面在多节点下的行为（调度、探针、DaemonSet 覆盖全节点），Minikube 在 2020 年这个版本上给不了，只能选 KinD。
- **容易踩的坑**：改完 Docker Desktop 设置后 WSL 会话可能不会自动刷新，需要 `Restart-Service LxssManager`；三节点集群刚创建时节点还没全 Ready；编辑 Service 时忘了删掉末尾的 `status` 段会保存失败。
- 一句话：把 WSL2 当成一台「能被 Windows 浏览器直接访问端口的 Linux 开发机」，剩下的只是在它上面选择把 Kubernetes 塞进容器还是铺在宿主上。
