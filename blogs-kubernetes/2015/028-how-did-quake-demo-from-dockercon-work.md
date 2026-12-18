# DockerCon 上的 Quake 演示是怎么跑起来的？

> 原文标题：How did the Quake demo from DockerCon Work?
> 原文链接：https://kubernetes.io/blog/2015/07/how-did-quake-demo-from-dockercon-work/
> 发布日期：2015-07-00
> 原文作者：Saied Kazemi（Google）

---

## 核心要点

- Docker 当时已经支持 start/stop/restart/kill/pause/unpause，但缺少原生的容器 Checkpoint 与 Restore（C/R）能力。
- 2014 年 4 月起借助 CRIU（Checkpoint Restore In Userspace）实现外部 C/R，靠三个补丁解决 bind mount、AUFS 路径、cgroups 三类失败。
- 外部 C/R 的三个硬伤：容器状态显示为 Exited、`logs`/`kill` 等 Docker 命令对恢复后的容器失效、恢复出的进程树挂在 `/etc/init` 而不是 Docker daemon 下。
- 阶段二的解法是把 `checkpoint()` 与 `restore()` 加进 libcontainer，并给 CRIU 增加 `--inherit-fd`，让 daemon 把标准输入输出管道「传」给被恢复的容器。
- 2015 年 5 月 libcontainer 的 criu 分支合入 master，DockerCon15 上用 runC 演示了跨机器迁移：把跑着 Quake 的容器 checkpoint 后在另一台机器恢复，即视频第 23:00 处的片段。

## 导读

这篇回答一个具体问题：DockerCon 2015 上「把正在打 Quake 的容器搬到另一台机器继续打」是怎么实现的？答案是 CRIU 加一系列很难看的补丁。作者按两个阶段复盘：先外部调用 CRIU 证明可行性，再加进 libcontainer 让它变成 Docker 的原生命令。中间那些坑——bind mount 的位置、AUFS 的符号链接、daemon 退出时删 cgroups、恢复后管道断了——都不是抽象问题，而是能让 restore 直接失败的硬障碍。读完你会理解「容器可迁移」为什么在 2015 年是个难题，以及为什么这个能力最终没有成为日常操作。

---

2015 年 7 月 2 日，星期四

2013 年发布后不久，Docker 就成了一套非常流行的 Linux 开源容器管理工具。Docker 提供了丰富的命令来控制容器的执行，比如 start、stop、restart、kill、pause 和 unpause。但当时仍然缺少的，是直接通过 Docker 原生地对容器做 Checkpoint 和 Restore（C/R）的能力。

我们一直在与上游和社区开发者积极合作，为 Docker 添加原生 C/R 支持，并希望 checkpoint 和 restore 命令能在 Docker 1.8 中引入。在写这篇文章时，已经可以外部地对容器做 C/R，因为这项功能最近已经合入 libcontainer。

外部容器 C/R 在 DockerCon 2015 上做了演示：

容器 C/R 带来了很多好处，包括：

- 停止并重启 Docker daemon（例如为了升级）时，不必杀掉正在运行的容器再从头重启，也就不会丢掉容器被停止时已经完成的工作
- 重启系统时不必从头重启容器，好处同上
- 加快启动较慢的应用的启动速度
- 对容器内运行的进程做「取证式调试」（forensic debugging）：检查它们的 checkpoint 镜像（打开的文件、内存段等）
- 通过把容器恢复到另一台机器上来实现迁移

CRIU

从零实现 C/R 是一项大工程，也是一项令人生畏的任务。幸运的是，有一个用 C 写成的强大开源工具，已经在生产环境中用于对 Linux 里的整棵进程树做 checkpoint 和 restore。这个工具叫 CRIU，即 Checkpoint Restore In Userspace（<http://criu.org>）。CRIU 的工作方式是：

- 冻结正在运行的应用。
- 把整棵进程树的地址空间和状态 checkpoint 到一组「镜像」（image）文件中。
- 从 checkpoint 镜像文件恢复进程树。
- 从应用被冻结的那个点继续运行。

2014 年 4 月，我们决定验证一件事：CRIU 能否对 Docker 容器做 checkpoint 和 restore，从而支持容器迁移。

下图示意容器 C/R 的两段链路——先把运行中的进程树冻结、转成镜像落盘，再从镜像把进程树重建到目标机器上：

![C/R 的本质是把「运行中的进程」序列化成磁盘上的镜像再反序列化：源端 freeze 后 dump 出 image 文件，目标端 restore 并 resume，中间跨机器传输镜像即完成迁移。](/images/posts/kubernetes/028-how-did-quake-demo-from-dockercon-work/01-checkpoint-restore.svg)

#### 阶段 1 - 外部 C/R

这项工作第一阶段直接调用 CRIU，dump 容器内运行的进程树，并逐个定位 checkpoint 或 restore 失败的原因。导致 CRIU 失败的问题相当多，下面三个属于比较棘手的。

#### 外部 Bind Mount

Docker 会把 `/etc/{hostname,hosts,resolv.conf}` 设置为挂载目标，而源文件位于容器 mount namespace 之外。

为此给 CRIU 增加了 `--ext-mount-map` 命令行选项，用来指定外部 bind mount 的路径。举例来说，假设是默认的 Docker 配置，容器 mount namespace 里的 `/etc/hostname` 是从 `/var/lib/docker/containers/<container-id>/hostname` 这个源 bind mount 过来的。做 checkpoint 时，我们告诉 CRIU 把 `/etc/hostname` 的「映射」记录为（比如说）`etc_hostname`；做 restore 时，我们告诉 CRIU：之前记录为 `etc_hostname` 的那个文件，应该从外部 bind mount `/var/lib/docker/containers/<container-id>/hostname` 映射回来。

#### AUFS 路径名

Docker 最初把 AUFS 作为首选文件系统，它至今仍被广泛使用（现在的首选文件系统是 OverlayFS）。由于一个 bug，`/proc/<pid>/map_files` 的 AUFS 符号链接路径指向了 AUFS 的各个分支内部，而不是相对于容器根目录的路径名。这个问题已经在 AUFS 源码中修复，但还没有进入所有发行版。CRIU 看到同一个文件既出现在它的物理位置（分支里），又出现在逻辑位置（mount namespace 根目录下）时就会困惑。

原本只在 restore 期间使用的 `--root` 命令行选项被泛化了，使其在 checkpoint 时也能理解 mount namespace 的根，并自动「修正」暴露出来的 AUFS 路径名。

#### Cgroups

checkpoint 之后，Docker daemon 会删掉容器的 cgroups 子目录（因为容器已经「退出」了）。这会导致 restore 失败。

为此给 CRIU 增加了 `--manage-cgroups` 命令行选项，用于在 dump 和 restore 进程的 cgroups 时一并处理它们的属性。

下面是一个简单容器对应的 CRIU 命令行：

```
$ docker run -d busybox:latest /bin/sh -c 'i=0; while true; do echo $i >> /foo; i=$(expr $i + 1); sleep 3; done'  

$ docker ps  
CONTAINER ID  IMAGE           COMMAND           CREATED        STATUS  
168aefb8881b  busybox:latest  "/bin/sh -c 'i=0; 6 seconds ago  Up 4 seconds  

$ sudo criu dump -o dump.log -v4 -t 17810 \  
        -D /tmp/img/<container_id> \  
        --root /var/lib/docker/aufs/mnt/<container_id> \  
        --ext-mount-map /etc/resolv.conf:/etc/resolv.conf \  
        --ext-mount-map /etc/hosts:/etc/hosts \  
        --ext-mount-map /etc/hostname:/etc/hostname \  
        --ext-mount-map /.dockerinit:/.dockerinit \  
        --manage-cgroups \  
        --evasive-devices  

$ docker ps -a  
CONTAINER ID  IMAGE           COMMAND           CREATED        STATUS  
168aefb8881b  busybox:latest  "/bin/sh -c 'i=0; 6 minutes ago  Exited (-1) 4 minutes ago  

$ sudo mount -t aufs -o br=\  
/var/lib/docker/aufs/diff/<container_id>:\  
/var/lib/docker/aufs/diff/<container_id>-init:\  
/var/lib/docker/aufs/diff/a9eb172552348a9a49180694790b33a1097f546456d041b6e82e4d7716ddb721:\  
/var/lib/docker/aufs/diff/120e218dd395ec314e7b6249f39d2853911b3d6def6ea164ae05722649f34b16:\  
/var/lib/docker/aufs/diff/42eed7f1bf2ac3f1610c5e616d2ab1ee9c7290234240388d6297bc0f32c34229:\  
/var/lib/docker/aufs/diff/511136ea3c5a64f264b78b5433614aec563103b4d4702f3ba7d4d2698e22c158:\  
none /var/lib/docker/aufs/mnt/<container_id>  

$ sudo criu restore -o restore.log -v4 -d  
        -D /tmp/img/<container_id> \  
        --root /var/lib/docker/aufs/mnt/<container_id> \  
        --ext-mount-map /etc/resolv.conf:/var/lib/docker/containers/<container_id>/resolv.conf \  
        --ext-mount-map /etc/hosts:/var/lib/docker/containers/<container_id>/hosts \  
        --ext-mount-map /etc/hostname:/var/lib/docker/containers/<container_id>/hostname \  
        --ext-mount-map /.dockerinit:/var/lib/docker/init/dockerinit-1.0.0 \  
        --manage-cgroups \  
        --evasive-devices  

$ ps -ef | grep /bin/sh  
root     18580     1  0 12:38 ?        00:00:00 /bin/sh -c i=0; while true; do echo $i >> /foo; i=$(expr $i + 1); sleep 3; done  

$ docker ps -a  
CONTAINER ID  IMAGE           COMMAND           CREATED        STATUS  
168aefb8881b  busybox:latest  "/bin/sh -c 'i=0; 7 minutes ago  Exited (-1) 5 minutes ago  

docker_cr.sh
```

由于 CRIU 的命令行参数太长，CRIU 源码树里提供了一个名为 `docker_cr.sh` 的辅助脚本简化流程。所以对上面那个容器，只需要这样对容器做 C/R（详见 <http://criu.org/Docker>）：

```
$ sudo docker_cr.sh -c 4397   
dump successful  

$ sudo docker_cr.sh -r 4397  
restore successful
```

阶段 1 结束时，已经可以用 CRIU v1.3，对使用 VFS、AUFS 或 UnionFS 存储驱动的 Docker 1.0 容器做外部 checkpoint 和 restore。

#### 阶段 2 - 原生 C/R

外部 C/R 虽然成功验证了容器 C/R 的概念，但有下面这些局限：

1. 被 checkpoint 的容器状态会显示为 "Exited"。
2. `logs`、`kill` 这类 Docker 命令在恢复后的容器上无法工作。
3. 恢复出来的进程树的父进程是 `/etc/init`，而不是 Docker daemon。

因此，第二阶段的工作集中在给 Docker 加上原生的 checkpoint 和 restore 命令。

#### libcontainer、nsinit

Libcontainer 是 Docker 的原生执行驱动，它提供一组 API 来创建和管理容器。添加原生支持的第一步，是给 libcontainer 引入两个方法 `checkpoint()` 和 `restore()`，并给 nsinit 加上对应的 checkpoint 与 restore 子命令。nsinit 是一个用于测试和调试 libcontainer 的简单工具。

#### docker checkpoint、docker restore

有了 libcontainer 里的 C/R 支持，下一步就是给 Docker 本身加上 checkpoint 和 restore 子命令。这一步的一大挑战是重建容器与 daemon 之间的「管道接线」。当 daemon 最初启动容器时，它会在自己（父）与容器的标准输入、标准输出、标准错误文件描述符（子）之间建立各自的管道。`docker logs` 之所以能显示容器的输出，靠的就是这个。

容器被 checkpoint 后退出时，它与 daemon 之间的管道就被删掉了。容器 restore 时，真正的父进程是 CRIU。因此，要在子进程（容器）与一个并不相关的进程（Docker daemon）之间建立管道，绝非一点点挑战。

为了解决这个问题，给 CRIU 增加了 `--inherit-fd` 命令行选项。借助这个选项，Docker daemon 告诉 CRIU：让被恢复的容器「继承」从 daemon 传给 CRIU 的某些文件描述符。

原生 C/R 的第一个版本在 2014 年 10 月的 Linux Plumbers Conference（LPC）上做了演示（<http://linuxplumbersconf.org/2014/ocw/proposals/1899>）。

LPC 上的演示用的是不需要网络连接的简单容器。恢复网络连接的支持在 2015 年初完成，并在下面这个 2 分钟的[视频片段](https://www.youtube.com/watch?v=HFt9v6yqsXo)中做了展示。

#### 容器 C/R 的当前状态

2015 年 5 月，libcontainer 的 criu 分支合入了 master。使用新引入的轻量级 [runC](https://blog.docker.com/2015/06/runc/) 容器运行时，容器迁移在 DockerCon15 上做了演示。在这段视频（第 23:00 分钟处）里，一个正在运行 Quake 的容器被 checkpoint 并在另一台机器上 restore，实际实现了容器迁移。（译注：原文此处指向视频的链接已缺失，DockerCon15 的 Quake 迁移演示即本次演示。）

在写这篇文章时，GitHub 上有两个仓库在 Docker 中支持原生 C/R：

- [Docker 1.5](https://github.com/SaiedKazemi/docker/tree/cr)（旧 libcontainer，相对稳定）
- [Docker 1.7](https://github.com/boucher/docker/tree/cr-combined)（更新，稳定性较差）

把 C/R 功能合入 Docker 的工作正在进行中。你可以用上面任一仓库来试验 Docker C/R。如果你使用 OverlayFS，或者你的容器负载用到 AIO，请注意下面几点：

#### OverlayFS

当 OverlayFS 支持被正式合入 Linux 内核 3.18 之后，它成了首选存储驱动（取代 AUFS）。但 3.18 里的 OverlayFS 有下面这些问题：

- `/proc/<pid>/fdinfo/<fd>` 里含有 `mnt_id`，而 `/proc/<pid>/mountinfo` 里没有
- `/proc/<pid>/fd/<fd>` 没有包含所打开文件的绝对路径

这两个问题都已在这个[补丁](https://lkml.org/lkml/2015/3/20/372)中修复，但补丁当时还没有合入上游。

#### AIO

如果你使用的内核早于 3.19，且容器用到 AIO，那么你需要 3.19 里的以下内核补丁：

- [torvalds: bd9b51e7](https://git.kernel.org/?p=linux/kernel/git/torvalds/linux-2.6.git;a=commit;h=bd9b51e7)，作者 Al Viro
- [torvalds: e4a0d3e72](https://git.kernel.org/?p=linux/kernel/git/torvalds/linux-2.6.git;a=commit;h=e4a0d3e72)，作者 Pavel Emelyanov

> 💡 **译注**：为什么「恢复后管道断了」是个根本性问题，而不是小 bug？因为容器的 stdout/stderr 不属于容器本身，而是 daemon 在 `docker run` 时创建的 pipe 对端；容器被冻结、dump 之后原来的 pipe 就消失了，恢复时内核里重现的是「写 fd」的事实，但没有另一端的读者。`--inherit-fd` 的做法是把 daemon 新申请的 fd 注入到 CRIU 恢复出来的进程里，等于在父子进程之间重新接线，这也是后来 CRI 类实现（如 Podman 的 checkpoint）必须处理的核心机制。

- [←上一篇](https://kubernetes.io/blog/2015/07/kubernetes-10-launch-party-at-oscon/)
- [下一篇→](https://kubernetes.io/blog/2015/07/announcing-first-kubernetes-enterprise/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **C/R 的难点不在 dump 内存，而在还原环境**。bind mount 的源路径、AUFS 的符号链接、cgroups 目录、标准流管道，这四样都在容器之外，CRIU 单靠自己无法正确复原，必须由 Docker 逐个喂进去。
- **外部实现 → 原生实现的分界线是「谁来当父进程」**。外部 C/R 时恢复出的进程树挂在 init 下，Docker 的日志、kill 全部失效；只有让 daemon 通过 `--inherit-fd` 重新接管 fd，C/R 才算是 Docker 的能力。
- **存储驱动的演进会反复打断 C/R**。AUFS 的路径问题刚修完，OverlayFS 在 3.18 又带来 `mnt_id` 与绝对路径缺失的问题，说明这类功能强依赖内核与文件系统的具体实现细节。
- **演示可迁移 ≠ 生产可迁移**。LPC 首演用的容器不联网，网络连接恢复直到 2015 年初才补上；跨机器迁移还得保证镜像层与外部挂载在目标机同样存在。
- **这篇是 Kubernetes 博客里的「旁支」**。它讲的是容器运行时能力而非编排，但它解释的正是后来 Pod 迁移、节点排水等能力所依赖的底座。

