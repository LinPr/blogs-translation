# macOS 上的 Docker 很慢，以及怎么修

> 原文标题：Docker on MacOS is slow and how to fix it
> 原文链接：https://www.cncf.io/blog/2023/02/02/docker-on-macos-is-slow-and-how-to-fix-it/
> 发布日期：2023-02-02
> 原文作者：Paolo Mainardi

---

## 核心要点

- 根因不是 Docker「不行」，而是 **Linux 容器必须跑在 Linux 内核上**，macOS 只能靠虚拟机兜底，而虚拟机与宿主机之间共享文件系统的那一层就是性能瓶颈。
- 文件系统共享经历了三代：**OSXFS**（Docker 私有实现，慢且已废弃）→ **gRPC FUSE** → **VirtioFS**；作者实测 gRPC Fuse 场景可慢到 **10 倍**，VirtioFS 是当前唯一值得选的方案。
- 作者用空 `create-react-app` 项目跑 `npm install` 做基准：Linux 上原生 **5.73s**、bind mount **6.81s**、bind mount + volume **6.18s**；macOS 上原生 **4.09s**、bind mount **7.65s**，但 bind mount + volume 反而是 **21.05s**。一个空 React 应用的 `node_modules` 就有 **328M、3.7 万个文件**，小而多的文件正是跨界文件系统最怕的工作负载，PHP 的 `vendor` 同理。
- **named volume** 性能接近原生，但代价是宿主机和 IDE 看不到容器内写入的文件，DX 严重退化。
- 想要「几乎原生性能 + 可用 DX」，现实答案只有三个：VirtioFS、bind mount + volume 再配 Mutagen 双向同步、以及 **Development Containers**（`devcontainer.json`）。
- OSS 侧的两个替代品 **Rancher Desktop** 与 **Colima** 都基于 **Lima**，同样在往 VirtioFS 收敛；Docker Desktop 则是闭源产品，超过 250 名员工或年收入 1000 万美元的公司需付费订阅。

## 导读

这是一篇「把原理讲透再给方案」的性能长文。作者没有停在「换个选项就好」，而是从 Docker 在 macOS 上的架构讲起（Linux 内核、虚拟机、文件系统共享），再拆 volumes 与 bind mounts 的语义差异，最后用可复现的 benchmark 支撑结论。全文最有价值的不是那个「用 VirtioFS」的结论，而是它示范了一种正确的排查顺序：先搞清楚数据在哪一层被搬运、每个文件操作要跨几次边界，再谈工具选型。如果你在 M 系列 Mac 上被 `npm install` 或 `composer install` 折磨过，这篇是必读。

---

## TL;DR

在撰写本文时，想同时获得*体面的性能*和*良好的 DX*，只有这几种可行选项：

1. 用 **VirtioFS** 共享文件系统（[Docker Desktop](https://www.docker.com/blog/speed-boost-achievement-unlocked-on-docker-desktop-4-6-for-mac/)、[Rancher Desktop](https://github.com/rancher-sandbox/rancher-desktop/issues/3488)、[Colima](https://github.com/drud/ddev/issues/3750)）——[目前仍有一些问题](https://github.com/docker/roadmap/issues/7#issuecomment-1360243730)。
2. 使用 **named volumes**；如果你用 VSCode，可以借助 [DevContainers](https://code.visualstudio.com/docs/devcontainers/containers) 这类东西获得良好的 DX——🚀 **彩蛋**：[PoC 项目](https://github.com/paolomainardi/docker-backstage-devcontainers)，用 Backstage 与 DevContainers 搭的。
3. PHP 项目可以用 [DDEV](https://ddev.com/) + [Mutagen](https://ddev.readthedocs.io/en/latest/users/install/performance/)（对 JS 的支持很快会来）。
4. 如果你是 **VI/Emacs** 用户，你需要的只是容器里的编辑器和工具；或者如果你想要一个极简的 Linux GUI 环境，[可以从这里找些灵感](https://github.com/mitchellh/nixos-config)。

## Docker 在 macOS 上是怎么工作的？

*图（原文配图）：Docker 在 macOS 上的架构 —— 来源 <https://collabnix.com/how-docker-for-mac-works-under-the-hood>*

在 macOS 和 Windows 上，**Docker engine** 都需要一个 **Linux Kernel**；这里没有例外，你看不到它，但它就在那里干着所有脏活*（HN：*[*https://news.ycombinator.com/item?id=11352594*](https://news.ycombinator.com/item?id=11352594)*）*。

而 **Docker CLI** 和 **docker-compose** 在**所有操作系统**上都是**原生二进制**。

关于微软，有**两件事**值得一提；**第一件**是 Windows（这一点有时会造成混淆）**原生支持**用 [Docker 运行 Windows 容器](https://learn.microsoft.com/en-us/virtualization/windowscontainers/about/)。

这个实现要归功于 **2016 年微软与 Docker 的共同努力**——[**2016 年**](https://www.docker.com/blog/dockerforws2016/)两家合作在 Windows 上实现了一个符合 Docker 规范的容器引擎；为微软点赞。

**第二件**是微软过去曾尝试**原生支持 Linux 进程**，做法是实时转换系统调用，让未修改的 Linux 进程跑在 Windows 内核上（WSL1）。

[你可以在这里](https://subscription.packtpub.com/book/cloud-and-networking/9781800562448/2/ch02lvl1sec04/exploring-the-differences-between-wsl-1-and-2)找到关于这项出色技术非常详细的深入解析；尽管微软仍然支持它，但[它有显著的局限](https://en.wikipedia.org/wiki/Windows_Subsystem_for_Linux#:~:text=WSL%201%20is%20not%20capable,device%20drivers%2C%20cannot%20be%20run.)，在性能与兼容性上都是如此。这就是微软发布新引擎 **WSL2** 的原因——它基于更传统的做法：一个运行未修改 Linux 内核的轻量虚拟机，外加一些内核模块以更好地与 Windows 集成。

总之，回到正题。

[Docker for Mac](https://docs.docker.com/desktop/install/mac-install/) 是 Docker 公司官方产品，用于在 macOS 上尽可能顺滑地运行 Docker 容器；它甚至支持 Kubernetes。

Docker for Mac 的一些**显著特性**：

- Docker for Mac **运行在** [LinuxKit VM](https://github.com/linuxkit/linuxkit/blob/master/examples/docker-for-mac.md) 中，并且[最近切换](https://github.com/docker/for-mac/issues/6578)到了 [Virtualization Framework](https://developer.apple.com/documentation/virtualization)，不再用 [HyperKit](https://github.com/docker/HyperKit/)。
- **文件系统共享**由一项名为 OSXFS 的*私有技术*实现。[由于它在涉及大量文件的多数场景里都很慢](https://www.google.com/search?q=osxfs+slow&ie=utf-8&oe=utf-8&aq=t)*（对，我说的就是 Node 和 PHP）*，一个新产品正从实验室里慢慢走向前台；我说的是 [VirtioFS](https://virtio-fs.gitlab.io/)——[它看起来非常有希望](https://www.docker.com/blog/speed-boost-achievement-unlocked-on-docker-desktop-4-6-for-mac/)。
- **网络**基于 [VPNKit](https://github.com/moby/vpnkit)。
- 它可以运行 [**Kubernetes**](https://docs.docker.com/desktop/kubernetes/)。
- 它是**闭源**产品，满足条件时需要[付费订阅](https://www.docker.com/legal/docker-subscription-service-agreement/)（撰写本文时：「员工数超过 250 人**或**年收入超过 1000 万美元的公司」）。

有两个可用的 OSS 替代品：

- [Rancher desktop](https://rancherdesktop.io/)
- [Colima](https://github.com/abiosoft/colima/)

它们都使用 [Lima](https://github.com/lima-vm/lima)，文件系统共享的[问题在这里跟踪](https://github.com/lima-vm/lima/issues/20)，VirtioFS 的支持[刚刚落地](https://github.com/lima-vm/lima/issues/20#issuecomment-1323111870)。有意思的是，围绕 [VirtioFS](https://gitlab.com/virtio-fs) 的共识得到了印证，开源再一次定了规则。

**总结一下**：

1. Docker 容器仍然是 **Linux 进程**，在其他操作系统上运行需要一台**虚拟机**。
2. docker-cli 与 docker-compose 是**原生二进制**。
3. 由于 Docker 跑在虚拟机里，**必须有某种机制把宿主机文件系统共享给虚拟机**；我们可以在 ***OSXFS***（私有且已废弃）、[***gRCP FUSE***](https://www.docker.com/blog/speed-boost-achievement-unlocked-on-docker-desktop-4-6-for-mac/) 或 ***VirtioFS*** 之间选择。它们都有各自的问题，而 [**VirtioFS 是最有希望的那个**](https://www.jeffgeerling.com/blog/2022/new-docker-mac-virtiofs-file-sync-4x-faster)。
4. 要在 Mac 上运行 **Docker 容器**，你可以在 [**Docker for Mac**](https://docs.docker.com/desktop/install/mac-install/)（闭源）、[**Rancher Desktop**](https://rancherdesktop.io/)（OSS）、[**Colima**](https://github.com/abiosoft/colima)（OSS）之间选择。

下图把这几层叠起来看，就能理解为什么每一次文件读写都要跨界：

{{< figure src="/images/posts/cncf/303-docker-on-macos-is-slow-and-how-to-fix-it/01-macos-layers.svg"
    caption="macOS 上 Docker 的分层：容器仍是 Linux 进程，跑在 LinuxKit 虚拟机里；宿主机目录要经 OSXFS / gRPC FUSE / VirtioFS 共享进虚拟机，这一层决定了 bind mount 的性能。" >}}

## 什么是 Docker volume？

现在我们知道底层是怎么工作的了，可以快速进入另一个容易让人困惑的话题：[**Docker Volumes**](https://docs.docker.com/storage/volumes/)。

Docker 容器是*短暂的（ephemeral）*，也就是说容器里存在的文件，只在容器存在期间存在，看个例子：

```
➜  ~ # Run a container and keep it running for 300 seconds.
➜  ~ docker run -d --name ephemeral busybox sh -c "sleep 300"
d0b02322a9eef184ab00d6eee34cbd22466e7f7c1de209390eaaacaa32a48537

➜  ~ # Inspect a container to find the host PID.
➜  ~ docker inspect --format '{{ .State.Pid }}' d0b02322a9eef184ab00d6eee3
4cbd22466e7f7c1de209390eaaacaa32a48537
515584

➜  ~ # Find the host path of the container filesystem (in this case is a btrfs volume)
➜  ~ sudo cat /proc/515584/mountinfo | grep subvolumes
906 611 0:23 /@/var/lib/docker/btrfs/subvolumes/b237a173b0ba81eb0a60d35b59b0cc5ed7247423bed4b4dcbb5af57a1c3318eb

➜  ~ # Read the container filesystem from the host.
➜  ~ sudo ls -ltr /var/lib/docker/btrfs/subvolumes/b237a173b0ba81eb0a60d35
b59b0cc5ed7247423bed4b4dcbb5af57a1c3318eb
total 4
lrwxrwxrwx 1 root   root     3 Nov 17 21:00 lib64 -> lib
drwxr-xr-x 1 root   root   270 Nov 17 21:00 lib
drwxr-xr-x 1 root   root  4726 Nov 17 21:00 bin
drwxrwxrwt 1 root   root     0 Dec  5 22:00 tmp
drwx------ 1 root   root     0 Dec  5 22:00 root
drwxr-xr-x 1 root   root    16 Dec  5 22:00 var
drwxr-xr-x 1 root   root     8 Dec  5 22:00 usr
drwxr-xr-x 1 nobody nobody    0 Dec  5 22:00 home
drwxr-xr-x 1 root   root     0 Dec 10 18:37 proc
drwxr-xr-x 1 root   root     0 Dec 10 18:37 sys
drwxr-xr-x 1 root   root   148 Dec 10 18:37 etc
drwxr-xr-x 1 root   root    26 Dec 10 18:37 dev

➜  ~ # Now write something from the container and see if it's reflected on the host filesystem.
➜  ~ docker ps -l
CONTAINER ID   IMAGE     COMMAND               CREATED         STATUS         PORTS     NAMES
d0b02322a9ee   busybox   "sh -c 'sleep 300'"   4 minutes ago   Up 4 minutes             ephemeral
➜  ~ docker exec -it d0b02322a9ee touch hello-from-container
➜  ~ sudo ls -ltr /var/lib/docker/btrfs/subvolumes/b237a173b0ba81eb0a60d35b59b0cc5ed7247
423bed4b4dcbb5af57a1c3318eb | grep hello
-rw-r--r-- 1 root   root      0 Dec 10 18:42 hello-from-container

➜  ~ # Now write something from the host to see reflected on the container.
➜  ~ sudo touch /var/lib/docker/btrfs/subvolumes/b237a173b0ba81eb0a60d35b59b0cc5ed72474
23bed4b4dcbb5af57a1c3318eb/hello-from-the-host
➜  ~ docker exec -it d0b02322a9ee sh -c "ls  | grep hello-from-the-host"
hello-from-the-host

➜  ~ # Stop the container.
➜  ~ docker stop d0b02322a9ee
➜  ~ sudo ls -ltr /var/lib/docker/btrfs/subvolumes/b237a173b0ba81e
0b0a60d35b59b0cc5ed7247423bed4b4dcbb5af57a1c3318eb
total 4
lrwxrwxrwx 1 root   root     3 Nov 17 21:00 lib64 -> lib
drwxr-xr-x 1 root   root   270 Nov 17 21:00 lib
drwxr-xr-x 1 root   root  4726 Nov 17 21:00 bin
drwxrwxrwt 1 root   root     0 Dec  5 22:00 tmp
drwx------ 1 root   root     0 Dec  5 22:00 root
drwxr-xr-x 1 root   root    16 Dec  5 22:00 var
drwxr-xr-x 1 root   root     8 Dec  5 22:00 usr
drwxr-xr-x 1 nobody nobody    0 Dec  5 22:00 home
drwxr-xr-x 1 root   root     0 Dec 10 18:44 sys
drwxr-xr-x 1 root   root     0 Dec 10 18:44 proc
drwxr-xr-x 1 root   root   148 Dec 10 18:44 etc
drwxr-xr-x 1 root   root    26 Dec 10 18:44 dev
-rw-r--r-- 1 root   root     0 Dec 10 18:45 hello-from-the-host

➜  ~ # Filesystem still exists until it is just stopped, but now let's remove it.
➜  ~ docker rm ephemeral
ephemeral
➜  ~ sudo ls -ltr /var/lib/docker/btrfs/subvolumes/b237a173b0ba81eb0a
60d35b59b0cc5ed7247423bed4b4dcbb5af57a1c3318eb
ls: cannot access '/var/lib/docker/btrfs/subvolumes/b237a173b0ba81eb0
a60d35b59b0cc5ed7247423bed4b4dcbb5af57a1c3318eb': No such file or directory
```

所以这里发生了什么：

1. 在**运行**与**停止**状态下，容器在宿主机上都有一个**已分配的文件系统**。
2. **删除**容器会**一并删除关联的文件系统**。

如果你想更深入这个话题，我非常推荐这两篇优秀的读物：

1. [Deep Dive into Docker Internals - Union Filesystem](https://martinheinz.dev/blog/44)
2. [Where are my container's files? Inspecting container filesystems](https://blog.px.dev/container-filesystems/)

现在我们对 Docker 如何管理文件系统有了更清晰的理解，也就很容易明白**使用没有适当数据持久化层的容器有多危险**。这正是 Docker volume 派上用场的地方。

*图（原文配图）：Docker volumes 与 bind mounts*

### Bind mounts

正如[文档](https://docs.docker.com/storage/bind-mounts/)所说：*「Bind mounts 从 Docker 早期就存在了。相比 [volumes](https://docs.docker.com/storage/volumes/)，bind mounts 的功能有限。使用 bind mount 时，宿主机上的一个文件或目录被挂载到容器中。该文件或目录由其在宿主机上的绝对路径引用。相比之下，当你使用 volume 时，会在宿主机上 Docker 的存储目录内创建一个新目录，由 Docker 管理该目录的内容。」*

把宿主机目录 bind mount 进容器，**你只需要**这一行：

`➜ docker run -v <host-path>:<container-path> <container>`

看一个快速的真实例子（原文此处嵌入 asciinema 终端录屏，可在[原文](https://www.paolomainardi.com/posts/docker-performance-macos/)查看。）：

是的，问题恰恰**就是从这里开始的**。

bind mount 是把宿主机文件系统挂载进容器的一种方式，你可以想象，如果虚拟机夹在我们和容器之间，一切都会变得更复杂。

从一万英尺的高度看，它是这样工作的：

*图（原文配图）：Docker bind mount 示意图*

所以，当你**从 Mac 上挂载一个路径**时，你其实只是在**要求 Linux 虚拟机**去**挂载**你的 Mac 的**网络共享文件系统**上的那个路径。

通常你不需要手动配置这段繁琐的部分；工具会自动帮你完成。

在 Docker Desktop 中，你可以在下面这个位置看到挂载了什么：

Preferences -> Resources -> File sharing

*图（原文配图）：Docker Desktop 的 bind mount 设置*

从图中可以看到，我们把 `/Users` 这样的本地路径挂载为 Linux 虚拟机上的挂载路径，因此可以把 Mac 目录当作本地目录来挂载：

```
➜  ~ docker run --rm -it -v /Users/paolomainardi:$(pwd) alpine ash
/ # ls -ltr
total 60
drwxr-xr-x   12 root     root          4096 May 23  2022 var
drwxr-xr-x    7 root     root          4096 May 23  2022 usr
drwxrwxrwt    2 root     root          4096 May 23  2022 tmp
drwxr-xr-x    2 root     root          4096 May 23  2022 srv
drwxr-xr-x    2 root     root          4096 May 23  2022 run
drwxr-xr-x    2 root     root          4096 May 23  2022 opt
drwxr-xr-x    2 root     root          4096 May 23  2022 mnt
drwxr-xr-x    5 root     root          4096 May 23  2022 media
drwxr-xr-x    7 root     root          4096 May 23  2022 lib
drwxr-xr-x    2 root     root          4096 May 23  2022 home
drwxr-xr-x    2 root     root          4096 May 23  2022 sbin
drwxr-xr-x    2 root     root          4096 May 23  2022 bin
dr-xr-xr-x   13 root     root             0 Dec 11 14:33 sys
dr-xr-xr-x  260 root     root             0 Dec 11 14:33 proc
drwxr-xr-x    1 root     root          4096 Dec 11 14:33 etc
drwxr-xr-x    5 root     root           360 Dec 11 14:33 dev
drwxr-xr-x    3 root     root          4096 Dec 11 14:33 Users
drwx------    1 root     root          4096 Dec 11 14:33 root
/ # ls -ltr /Users/paolomainardi/
total 4
drwxr-xr-x    4 root     root           128 Dec 18  2021 Public
drwx------    4 root     root           128 Dec 18  2021 Music
drwx------    5 root     root           160 Dec 18  2021 Pictures
drwx------    4 root     root           128 Dec 18  2021 Movies
drwxr-xr-x    4 root     root           128 Dec 18  2021 bin
drwxr-xr-x    4 root     root           128 Dec 31  2021 go
-rw-r--r--    1 root     root            98 Apr  1  2022 README.md
drwxr-xr-x    5 root     root           160 Apr  3  2022 webapps
drwx------    6 root     root           192 Nov 12 16:50 Applications
drwxr-xr-x    3 root     root            96 Nov 28 21:23 Sites
drwxr-xr-x   14 root     root           448 Nov 28 22:22 temp
drwx------  105 root     root          3360 Dec  5 09:16 Library
drwx------  164 root     root          5248 Dec  8 01:16 Downloads
drwx------    5 root     root           160 Dec  8 01:27 Desktop
drwx------  26 root     root           832 Dec  8 01:37 Documents
```

### Volumes

正如[文档](https://docs.docker.com/storage/volumes/)所说：

> Volumes 是持久化 Docker 容器生成和使用数据的首选机制。bind mounts 依赖于宿主机的目录结构和操作系统，而 volumes 完全由 Docker 管理。相比 bind mounts，volumes 有几项优势：

Volumes 的优势包括：

- *Volumes 比 bind mounts 更容易备份或迁移。*
- *你可以使用 Docker CLI 命令或 Docker API 管理 volumes。*
- *Volumes 在 Linux 和 Windows 容器上都能工作。*
- *Volumes 可以在多个容器之间更安全地共享。*
- *Volume 驱动可以让你把 volumes 存到远程主机或云厂商，加密 volume 内容，或增加其他功能。*
- *新 volume 的内容可以由容器预先填充。*
- 在 **Mac** 与 **Windows 宿主机**上，Docker Desktop 中的 volumes **性能远高于 bind mounts**。

到这里没什么可补充的；volumes 相对 bind mounts 的**优势**是显而易见的，尤其是最后一条。

但最大的**缺点**是**开发者体验**；volumes 从设计之初就不是为了满足这个需求，用它来写代码是反直觉的、甚至不可用。

让我实际演示一下它们如何工作；我会依次展示：

1. 一个在 localhost 上跑起来的 JavaScript node API
2. 宿主机上的开发流程
3. 创建一个 Docker Volume
4. 用这个 docker volume 创建一个容器
5. 在带 volume 的容器内进行开发工作流

（原文此处嵌入一段 asciinema 终端录屏，可在[原始出处](https://www.paolomainardi.com/posts/docker-performance-macos/)查看。）

*（我是错字之王，为了无差错地录这段 asciinema 我试了十次，这已经是我能达到的最好水平了 🏆🏆🏆）*

如你所见，这里**最大的缺点**是：我在容器外做的**任何改动**都必须用 `docker cp` 复制进容器。

我**本可以**通过在容器里**安装 VI** 来缓解这个问题，但那样我**会失去所有 dotfiles**，而且对 JavaScript 来说，我通常更喜欢用 VSCode。

## Volumes 与 bind-mounts 对比

好吧，走了这么远，还是没到解决方案 😎

至少我们学到了两件事：

1. bind mounts 是把文件搬进容器最自然的方式，但当 Docker engine 跑在虚拟机里时，它们会因为文件系统共享而承受严重的性能问题。
2. volumes 比 bind mounts 快得多，但它们缺少开发体验的基础（例如，你和本地编辑器看不到容器外的文件）。

两张图放在一起看，差异就很直观：

{{< figure src="/images/posts/cncf/303-docker-on-macos-is-slow-and-how-to-fix-it/02-bind-vs-volume.svg"
    caption="bind mount 与 named volume 的路径差异：前者每次文件操作都要穿过宿主机共享层，后者留在虚拟机内的 Docker 存储目录里，因此快但宿主机不可见。" >}}

### 基准测试

为了展示不同场景（bind、volumes）下性能受影响的程度，我写了一个简单的[测试套件](https://github.com/paolomainardi/docker-for-mac-bench)，没什么花哨的东西，只是在一个空的 [create-react-app](https://create-react-app.dev/) 项目上跑一些 `npm install` 测试。

来看看实际效果：

**环境**：

1. 上图：macOS – Docker Desktop – 启用 virtioFS
2. 下图：Linux

**测试项（npm install）**：

1. 宿主机上的原生 node
2. Docker，不使用 bind/volumes
3. Docker + bind mount，仅 `node_modules` 用 volume
4. Docker + bind mount

（原文此处嵌入一段 asciinema 终端录屏，可在[原始出处](https://www.paolomainardi.com/posts/docker-performance-macos/)查看。）

#### 合成测试结果

| 测试 | 操作系统 | 时间（s） |
| --- | --- | --- |
| Native | Linux | 5,73 |
| Docker | Linux | 5.64 |
| Docker – Bind Mount | Linux | 6.81 |
| **Docker – Bind Mount + Volume** | Linux | 6,18 |
| Native | macOS | 4.09 |
| Docker | macOS | 6.80 |
| Docker – Bind Mount | macOS | 7.65 |
| **Docker – Bind Mount + Volume** | macOS | **21.05** 🏆 |

终于能看到性能影响的结果了：仅使用 bind mount 时，macOS 大约慢 **3.5 倍**（[用 gRPC Fuse 时慢 10 倍](https://github.com/sparkfabrik/sparkdock/issues/61)），而罪魁祸首就是 `node_modules` 目录*[一个空的 React 应用就有 328M、3.7 万个文件]*。

把这个目录（`node_modules`）移进 Volume，耗时就能与 Linux 持平：7.65s。

我只是拿 Node 举例。其他开发生态也受同样问题困扰*（对，PHP，我说的就是你和你的 `vendor` 👀）*，或者更一般地说，任何包含成百上千个小文件的目录，对性能都是灾难。

## 修复方案

现在我们对各个活动部件、它们如何工作、如何组合有了整体认识，下一个问题是：

**在 Mac 上使用 Docker，想要体面性能与良好 DX，推荐的做法是什么？**

好问题！

### 使用 VirtioFS

简短的答案是：**带 VirtioFS 的 Docker Desktop for Mac** 是**性能与 DX** 之间不错的折中，尽管它比 Linux 慢；在多数场景下，这个差异**可以忽略**。

在 Node 或 PHP 项目上开发时，你不会每次都从头**重装 node_modules/vendor**，这很少见；而在这少见的情况下，你会多花几秒钟。

请记住：

1. 它是闭源产品
2. 按使用情况可能需要许可证
3. 由于是相当新的技术，[仍有许多问题和回归](https://github.com/docker/roadmap/issues/7#issuecomment-1356808914)。

那么替代方案是什么？

### Bind mounts + Volume

如下面的结果所示，这是获得**接近原生性能**的最佳方式，但它带来严重的 **DX 问题**。

看个例子（原文此处嵌入 asciinema 录屏，可在[原始出处](https://www.paolomainardi.com/posts/docker-performance-macos/)查看）：

我们无法从宿主机看到容器正在写入的文件，这是个大问题，会影响我们写代码的方式，也会影响 IDE 理解我们正在处理的代码库的能力。

怎么修？这取决于你习惯怎么开发。

#### 终端编辑器用户

你唯一需要的，是一个带编辑器和所需工具的容器；挂载你的 **dotfiles** 和**代码**，就这样；你将享受几乎**原生的体验**。

`> docker run --rm -v $HOME/.vimrc:/home/node/.vimrc -v $PWD:/usr/src/app node:lts bash`

#### GUI 编辑器 / IDE 用户

这里就**变得复杂了**。

**桌面应用**受限于它们为之设计的操作系统，通常很难理解底层的抽象，比如 Docker 容器内的文件系统。

问题在于我们无法从 docker volume 读写文件，所以我们需要一个能做双向同步的工具。

最**知名的解决方案**之一是 [Mutagen](https://mutagen.io/documentation/synchronization)。

**Mutagen** 允许在文件发生变化时，在宿主机与容器之间**双向同步**文件。你可以在[这里](https://mutagen.io/documentation/synchronization)找到如何安装与配置它。

一开始不太好理解，因为它由一个**守护进程**、一个 **CLI 工具**和一些**配置文件**组成。它原生支持 Composer，也曾是 Docker Desktop 实验特性的一部分，[后来被弃用](https://github.com/mutagen-io/mutagen/issues/235)，之后又被 Mutagen 作者做成了 [Docker Desktop 扩展](https://mutagen.io/documentation/docker-desktop-extension#license-and-pricing)。

最后值得一提的，是它也被 [DDEV 项目](https://ddev.readthedocs.io/en/latest/users/install/performance/)支持并集成。

**DDEV** 是一个管理 **PHP 项目**本地开发环境的工具（它从 Drupal 起步 ❤️），后来扩展到更多框架。无论你用什么操作系统，它都是用 Docker 管理 PHP 项目的、最**开箱即用**和**电池齐全**的选择。

**那么，如果我们不想再装其他活动部件呢？能不能把 GUI 编辑器也跑成 Docker 容器，从而访问这些文件？**

在 Linux 上[你可以很容易地这么做](https://github.com/89luca89/distrobox)，但在 macOS 上运行 Linux GUI 应用并没有可比的简单方案；除非你安装 [XQuartz](https://www.xquartz.org/)（macOS 上的 Xorg）并[做点小技巧](https://gist.github.com/sorny/969fe55d85c9b0035b0109a31cbcb088)。

在这一点上微软做了件很酷的事；他们为 Windows 实现了一个 Wayland 合成器，能够原生运行 Linux GUI 应用：[WSLg](https://github.com/microsoft/wslg)

无论如何，这都不是使用编辑器的实用方式，它总会非常受限、与操作系统集成很差。

最好的方案应该是：有一个 IDE 既能在本地系统上运行，又能同时使用 Docker 容器，两全其美。

我们要发明它吗？幸运的是不用，因为已经有人做出来了，我说的就是 [Development Containers](https://containers.dev/)

#### Development Containers

> 一份[开放规范](https://containers.dev/implementors/spec/)，用于为容器补充开发专用的内容与设置。

Development Container（简称 Dev Container）让你可以把容器用作完整的开发环境。它可用于运行应用、隔离处理代码库所需的工具/库/运行时，也便于持续集成与测试。Dev containers 可以在本地或远程运行，也可以在私有云或公有云中运行。

这里不用再多说什么；其意图与规范对目标的表述非常直接清晰。

微软[创建了这个项目](https://github.com/devcontainers/spec)，规范以 [CC4](https://creativecommons.org/licenses/by/4.0/legalcode) 许可证发布。

在[这里](https://github.com/devcontainers/spec/blob/main/docs/specs/supporting-tools.md)你可以找到一份*「支持工具」*列表，目前编辑器与云服务部分几乎「全是微软」；当然包括 Visual Studio Code 和 GitHub Codespaces。

不过，尽管这个领域还有不少竞争者和有说服力的标准，这个项目正在慢慢获得关注。

云厂商和面向开发者的初创公司都在设想一个由云端开发环境构成的世界，这有优点也有缺点。我会在另一篇文章里讨论这个话题。

目前最主要的竞争者是：

- Gitpod
- GCP Cloud Workstations
- AWS Cloud9
- Docker Development Environment

#### 它怎么工作

你需要在项目根目录创建一个 `.devcontainer/devcontainer.json` 文件，支持它的编辑器（也就是 VSCode）就会执行它。

*图（原文配图）：在容器内开发*

你可以在[这里](https://code.visualstudio.com/docs/devcontainers/tutorial)找到一份非常好的快速上手，它几乎涵盖了所有方面，包括与 Docker Compose 一起使用。

还有一份[很好的指南](https://code.visualstudio.com/remote/advancedcontainers/improve-performance)，讲如何用它配合 Volumes（而不是只用 bind mounts）来提升 macOS 上的性能——这一点我们前面已经讨论过。

为了让它（至少对我来说）易于理解，我创建了一个 PoC 项目把各个环节串起来；项目在这里：<https://github.com/paolomainardi/docker-backstage-devcontainers>，它是一个空的 [Backstage](https://backstage.io/) 应用，用来测试完整的开发工作流，使用 VSCode Dev Containers 集成。

总的来说，这个理念非常好；而且由于它是开放标准，很容易被其他厂商采纳，目前也已经有一些在进行中的努力：

1. [Gitpod](https://github.com/gitpod-io/gitpod/issues/7721)
2. [Jetbrains](https://youtrack.jetbrains.com/issue/IDEA-202267)
3. nVIM

总结一下我很喜欢的几个关键点：

1. 一切都是基于容器的。
2. 我可以定义自定义的 VSCode 扩展：我可以在团队成员之间定义共享的开发环境。
3. 得益于 [Development containers 的 features](https://github.com/devcontainers/features)，我可以在容器内使用 Docker 与 Docker-compose。
4. SSH 开箱即用（前提是 ssh-agent 已在运行）。
5. 我可以在本地或云端复用完全相同的配置。

## 结论

这篇文章的初衷是快速解释如何提升 Docker 在 macOS 上的性能，但同时我觉得有必要把那些理解并最大化利用你系统所必需的基础概念一个不落地讲清。

这里的大问题是：**为什么不干脆用 Linux？**

这**不是**一个**无足轻重的问题**；我把 Linux 作为我的[日常主力系统](https://github.com/paolomainardi/archlinux-ansible-provisioner)（这篇文章就是在 Linux 上写的），我认为它是你能用的最好的开发环境。

但**硬件生态**必须纳入考量，尤其是 **Apple Silicon** 机器已经上市；它们在**性能、续航和服务**方面都非常出色。

那为什么不**两全其美**呢？今天的机器已经足够强大，可以无缝地同时运行两者。还有一些更有创意的组合方式，比如 **Michal Hashimoto** 做的[把 macOS 与 NixOS 融合](https://github.com/mitchellh/nixos-config)，很可爱。

用什么、什么对你的工作流更好，就用什么，以及，为什么不呢，用**今天让你开心的那个**。

这也是给未来的自己的一份礼物；下次我得向别人解释 Docker 在 Linux 上以及之外是怎么工作的，我会把这篇当作通用参考。

感谢你读到这里；如果你发现有什么错误，或想进一步讨论某些话题，欢迎联系我。

> 💡 **译注**：为什么瓶颈偏偏是「文件系统」而不是 CPU？容器内的计算、网络转发都在虚拟机里完成，开销有限；但只要代码和数据在宿主机上，**每一次 `open`/`stat`/`readdir` 都要跨一次 VM 边界**。`npm install` 这类操作的特征是「文件多、文件小、元数据操作密集」——一次安装要访问几万到几十万个文件，于是每次跨界的几十微秒被放大成几十秒。这也解释了为什么把 `node_modules` 换成 volume 会有奇效：那次安装的所有文件操作从此都留在 VM 内部，一次跨界都不用。

## 总结

- **先认清瓶颈在哪一层**：不是 Docker 慢，是「虚拟机 + 文件系统共享」这个组合对海量小文件不友好。理解这一点，所有优化手段的取舍就都能自己推导出来。
- **bind mount 与 volume 是两种语义，不是两种速度档位**：前者要「宿主机可见」，后者要「快」，两者在 macOS 上不可兼得——Dev Containers、Mutagen、命名卷 + 同步工具都是在两者之间找平衡点。
- **VirtioFS 是当前默认答案**：无论 Docker Desktop、Rancher Desktop 还是 Colima，都在往这个方向收敛；但要注意它仍相对年轻，回归问题需要留出排查时间。
- **DX 才是真正的约束**：性能数字看起来差距很大，但真正的痛点在于「IDE 看不到文件」。选型时先定 DX 底线（谁能看见代码、改完是否即时生效），再在剩下的候选里挑最快的。
- **Dev Containers 把问题变成了配置问题**：`devcontainer.json` 让「环境在容器里、编辑器在宿主机」成为一种标准化组合，也让团队共享开发环境成为可能。
- **别把 benchmark 当结论**：原文表格中 macOS 的「Bind Mount + Volume」反而是最慢的 21.05s，与作者的定性叙述并不完全一致——这类场景高度依赖具体工作负载与小文件分布，自己的项目要自己测。
