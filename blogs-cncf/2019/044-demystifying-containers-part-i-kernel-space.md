# 揭开容器的面纱（一）：内核空间

> 原文标题：Demystifying containers – part I: Kernel Space
> 原文链接：https://www.cncf.io/blog/2019/06/24/demystifying-containers-part-i-kernel-space/
> 发布日期：2019-06-24
> 原文作者：Sascha Grunert

---

## 核心要点

- 容器不是「便宜的虚拟机」：它只是运行在单台主机上、被隔离的一组进程，边界由内核的 chroot、namespaces、cgroups 三类原语拼成，容器内没有自己的内核。
- chroot 只改根目录，进程视图、网络、PID 仍然完全共享——在 jail 里挂上 `/proc` 就能看到并杀掉宿主机的进程；如今的容器运行时已改用 `pivot_root(2)`。
- namespace 提供七种「视图隔离」：mnt、pid、net、ipc、uts、user、cgroup；其中 user namespace（Linux 3.8 / 2013）是「容器就绪」的最后一环，也是 rootless 容器的前提。
- namespace 可以任意组合：Kubernetes 的 Pod 本质就是「共享同一个 net namespace + 每个容器各自独立的 pid namespace」，而 `runc` 一次就能建出 mnt/uts/ipc/pid/net 五个 namespace。
- cgroup 管的是资源上限而非视图：给 `memory.limit_in_bytes` 写入 100 MB 后，那个不断扩张的 Rust 程序在涨到 90 MB 时被 OOM killer 杀掉，宿主机仍可用。

## 导读

这篇文章回答一个被产品宣传长期模糊的问题：容器到底是什么？作者的答案是「单机上一组被隔离的进程」，然后从 1979 年 UNIX V7 的 chroot 一路讲到 2016 年的 cgroup namespace，把每一层隔离原语都配了可以贴进终端跑一遍的命令。读完你能亲手用 `unshare`、`ip netns`、`nsenter` 造出 PID/网络/用户隔离，理解为什么 chroot 不够、为什么 pivot_root 取代了它，以及 runc 启动一个容器时究竟替你建了哪些 namespace。作为系列第一篇，它刻意不谈运行时和安全，只把内核这块地基打牢。

---

## 第一部分：内核空间

这一系列博客与配套演讲，希望从历史视角给你一个实用的容器观。我们会一层层拆开现代云架构：从 Linux 内核开始，一直走到自己动手写安全的云原生应用。

简单的例子加上历史背景，会带你从一个最小 Linux 环境起步，直至打造出能完美嵌入当下与未来编排世界的安全容器。最终，理解 Linux 内核特性、容器工具、运行时、软件定义网络以及像 Kubernetes 这样的编排软件是如何设计的、在底层如何工作，应该会容易得多。

第一篇（及对应演讲）聚焦 Linux 内核相关话题，为你建立深入理解容器所需的基础。我们会了解 UNIX 与 Linux 的历史，讨论 chroot、namespaces、cgroups 这类方案，并动手写自己的例子。此外，我们还会拆开一些容器，感受一下后续要讲的话题。

## 引言

今天谈到容器，多数人想到的是那只蓝色鲸鱼，或者蓝底上的白色舵轮。

先把这些念头放一边，问自己：容器到底是什么？翻 Kubernetes 的文档，只能找到[「为什么要用容器」](https://kubernetes.io/docs/concepts/overview/what-is-kubernetes/#why-containers)的解释，以及大量[指向 Docker 的引用](https://kubernetes.io/docs/concepts/containers/images/)。Docker 自己则把容器解释为[「一个标准的软件单元」](https://www.docker.com/resources/what-container)。这些说法给了大致轮廓，但没揭开底下的「魔法」。于是人们倾向于把容器想象成廉价的虚拟机（VM），这在技术上离真相很远。原因也简单：「container」这个词本身并不精确指代任何东西，编排生态里的「pod」同样如此。

如果把它剥到最简，容器只是运行在单台主机上、满足一组「共同特性」的隔离进程组。其中一些花哨特性直接内建在 Linux 内核里，而且几乎每一个都有不同的历史来源。

所以容器要成立，必须满足四条主要要求：

1. 不可谈判：必须运行在单台主机上。也就是说，两台计算机不能共同跑一个容器。
2. 很明确：它们是一组进程。你可能知道 Linux 进程活在一棵树里，所以容器必须有一个根进程。
3. 好：它们需要被隔离，无论隔离具体指什么。
4. 不太明确：它们必须满足「共同特性」。特性本身随时间变化，所以得先指出最常见的特性是什么。

单是这四条就足以让人困惑，画面仍不清晰。那我们就从历史开头讲起，保持简单。

## chroot

几乎每个 UNIX 操作系统都能改变当前运行进程（及其子进程）的根目录。这源自 chroot 在 UNIX Version 7（1979 年发布）中的首次出现，之后它继续走进大名鼎鼎的 BSD（Berkeley Software Distribution）。在今天的 Linux 上，你可以把它当作系统调用使用——[`chroot(2)`](http://man7.org/linux/man-pages/man2/chroot.2.html)，一个内核 API 函数调用——也可以使用对应的独立包装程序。chroot 也被称作「jail」，因为 1991 年有人用它做蜜罐，去监控一个安全黑客。所以 chroot 比 Linux 老得多，并且在 2000 年代初被（误）用于最初的「把应用跑成微服务」的尝试。如今 chroot 被广泛应用，例如不同发行版的构建服务里。BSD 的实现现在与 Linux 差别很大，这里我们只关注后者。

要跑一个自己的 chroot 环境需要什么？并不多，因为下面这样已经能工作：

```
> mkdir -p new-root/{bin,lib64}
> cp /bin/bash new-root/bin
> cp /lib64/{ld-linux-x86-64.so*,libc.so*,libdl.so.2,libreadline.so*,libtinfo.so*} new-root/lib64
> sudo chroot new-root
```

我们新建一个根目录，把一个 bash shell 及其依赖拷进去，然后运行 `chroot`。这个 jail 相当没用：手上只有一个 bash 和它的内建命令，比如 `cd` 和 `pwd`。

有人可能觉得，在 jail 里跑一个静态链接的二进制，效果就等于跑一个容器镜像。绝对不是，而且 jail 并不是真正的独立安全特性，它更像是容器世界的一个有益补充。

通过系统调用调用 chroot 时，当前工作目录不会被改变，因此相对路径仍可指向新根之外的文件。这个调用只改根路径，别的什么都不改。此外，后续的 chroot 调用不会叠加，而是覆盖当前 jail。只有具备 `CAP_SYS_CHROOT` 能力的特权进程才能调用 chroot。归根结底，root 用户可以用这样的程序轻松逃出 jail：

```c
#include <sys/stat.h>
#include <unistd.h>

int main(void) {
    mkdir(".out", 0755);
    chroot(".out");
    chdir("../../../../../");
    chroot(".");
    return execl("/bin/bash", "-i", NULL);
}
```

我们通过覆盖当前 jail 创建了一个新 jail，并把工作目录切到 chroot 环境之外的某个相对路径。再一次 chroot 就可能把我们带出 jail——启动一个新的交互式 bash shell 即可验证。

如今容器运行时已经不再使用 chroot，而是换成了 [`pivot_root(2)`](http://man7.org/linux/man-pages/man2/pivot_root.2.html)：它的好处是在调用时把旧挂载放进一个独立目录，之后可以卸载这些旧挂载，让文件系统对逃逸出来的进程完全不可见。

> 💡 **译注**：为什么一定要从 chroot 换成 pivot_root？因为 chroot 只修改「根目录指针」，进程对旧文件系统的引用（已打开的文件描述符、已挂载的目录）依然有效，逃逸只需要把工作目录切到旧根的相对路径再 chroot 一次。pivot_root 的做法是「换根 + 把旧根搬到 `/.oldroot` 之类的新目录」，之后调用方可以 `umount` 掉它，引用链被真正切断。这也是容器安全里「挂载命名空间必须和 pivot_root 配合」的原因——单独一个都不够。

要得到一个更有用的 jail，我们需要一个合适的根文件系统（rootfs），它包含所有二进制、库和必要的文件结构。但去哪找？从已存在的 Open Container Initiative（OCI）容器里剥一个出来如何——用 [`skopeo`](https://github.com/containers/skopeo) 和 [`umoci`](https://github.com/openSUSE/umoci) 两个工具就能轻松做到：

```
> skopeo copy docker://opensuse/tumbleweed:latest oci:tumbleweed:latest
[output removed]
> sudo umoci unpack --image tumbleweed:latest bundle
[output removed]
```

现在我们有了刚下载并解包的 rootfs，可以 chroot 进这个 jail：

```
> sudo chroot bundle/rootfs
#
```

看起来我们正运行在一个完整可用的环境里，对吧？但我们到底得到了什么？从进程视角看，我们可以偷看 jail 外面：

```
> mkdir /proc
> mount -t proc proc /proc
> ps aux
[output removed]
```

完全没有任何进程隔离。我们甚至可以杀死 jail 外面运行的程序，真是绝妙的隐喻！再看看网络设备：

```
> mkdir /sys
> mount -t sysfs sys /sys
> ls /sys/class/net
eth0 lo
```

同样没有网络隔离。缺失的隔离加上能逃出 jail 的能力，带来大量安全隐忧，因为 jail 有时被用在错误（本该由安全机制负责）的用途上。怎么解决？这就是 Linux namespaces 登场的地方。

## Linux namespaces

namespace 是 Linux 内核特性，2002 年随 Linux 2.4.19 引入。它的想法是把某些全局系统资源包进一层抽象，使 namespace 内的进程看起来拥有该资源的独立实例。内核的 namespace 抽象允许不同进程组拥有对系统的不同视图。

并非所有 namespace 从一开始就存在。我们今天理解的「容器就绪」所需的完整支持，是在 2013 年的内核 3.8 中随 *user* namespace 的引入而完成的。目前实现了七种不同的 namespace：*mnt、pid、net、ipc、uts、user* 和 *cgroup*。别担心，我们会逐一详谈。2016 年 9 月又提出了另外两种（*time* 和 *syslog*），尚未完全实现。在深入具体 namespace 之前，先看看 namespace 的 API。

### API

Linux 内核的 namespace API 由三个主要系统调用构成：

#### clone

[`clone(2)`](http://man7.org/linux/man-pages/man2/clone.2.html) API 函数创建一个新的子进程，方式类似 [`fork(2)`](http://man7.org/linux/man-pages/man2/fork.2.html)。与 `fork(2)` 不同，`clone(2)` 允许子进程与调用进程共享部分执行上下文，例如内存空间、文件描述符表和信号处理器表。你可以给 `clone(2)` 传不同的 namespace 标志，为子进程创建新的 namespace。

#### unshare

[`unshare(2)`](http://man7.org/linux/man-pages/man2/unshare.2.html) 允许一个进程脱离当前与他人共享的部分执行上下文。

#### setns

[`setns(2)`](http://man7.org/linux/man-pages/man2/setns.2.html) 把调用线程重新关联到给定的 namespace 文件描述符上。这个函数可用于加入一个已存在的 namespace。

#### proc

除了已有的系统调用，`proc` 文件系统还填充了额外的 namespace 相关文件。自 Linux 3.8 起，`/proc/$PID/ns` 中的每个文件都是一个「魔法」链接，可作为句柄，对它所引用的 namespace 执行操作（例如 `setns(2)`）。

```
> ls -Gg /proc/self/ns/
total 0
lrwxrwxrwx 1 0 Feb  6 18:32 cgroup -> 'cgroup:[4026531835]'
lrwxrwxrwx 1 0 Feb  6 18:32 ipc -> 'ipc:[4026531839]'
lrwxrwxrwx 1 0 Feb  6 18:32 mnt -> 'mnt:[4026531840]'
lrwxrwxrwx 1 0 Feb  6 18:32 net -> 'net:[4026532008]'
lrwxrwxrwx 1 0 Feb  6 18:32 pid -> 'pid:[4026531836]'
lrwxrwxrwx 1 0 Feb  6 18:32 pid_for_children -> 'pid:[4026531836]'
lrwxrwxrwx 1 0 Feb  6 18:32 user -> 'user:[4026531837]'
lrwxrwxrwx 1 0 Feb  6 18:32 uts -> 'uts:[4026531838]'
```

这让我们可以追踪某些进程处于哪些 namespace 中。除了编程方式，玩转 namespace 的另一种途径是使用 [`util-linux`](https://github.com/karelzak/util-linux) 包里的工具，其中为此前提到的系统调用提供了专门的包装程序。这个包里与 namespace 相关的好用工具是 `lsns`，它列出所有当前可访问 namespace 的有用信息，或针对指定的单个 namespace 显示信息。现在终于可以动手了。

### 可用的 namespace

#### 挂载（mnt）

我们要试的第一个是 mnt namespace，它是 2002 年最早实现的。当时（基本）没人认为以后会需要多个 namespace，所以把它的 clone 标志叫作了 `CLONE_NEWNS`。这导致它与其他 namespace 的 clone 标志存在一点不一致（我看到你在痛苦了！）。借助 mnt namespace，Linux 能够按进程组隔离一组挂载点。

mnt namespace 的一个绝佳用例是创建类似 jail 但更安全的环境。怎么创建？通过 API 函数调用或 `unshare` 命令行工具都很容易。可以这样做：

```
> sudo unshare -m
# mkdir mount-dir
# mount -n -o size=10m -t tmpfs tmpfs mount-dir
# df mount-dir
Filesystem     1K-blocks  Used Available Use% Mounted on
tmpfs              10240     0     10240   0% <PATH>/mount-dir
# touch mount-dir/{0,1,2}
```

看起来我们成功挂载了一个 tmpfs，而它在宿主机层面不可见：

```
> ls mount-dir
> grep mount-dir /proc/mounts
>
```

挂载点实际使用的内存位于一个叫虚拟文件系统（VFS）的抽象层中，它属于内核，是所有其他文件系统的基础。如果 namespace 被销毁，挂载占用的内存会不可恢复地丢失。挂载 namespace 抽象让我们能创建完整的虚拟环境，在其中即使没有 root 权限也是 root 用户。

在宿主机上，我们可以通过 `proc` 文件系统里的 `mountinfo` 文件看到这个挂载点：

```
> grep mount-dir /proc/$(pgrep -u root bash)/mountinfo
349 399 0:84 / /mount-dir rw,relatime - tmpfs tmpfs rw,size=1024k
```

在源码层面如何处理这些挂载点？程序往往会在对应的 `/proc/$PID/ns/mnt` 文件上保留一个文件句柄，它指向所用的 namespace。归根结底，挂载 namespace 的实现场景可能非常复杂，但它们赋予我们创建灵活容器文件系统树的能力。最后要提的是，挂载可以有不同的传播类型（shared、slave、private、unbindable），这在内核的 shared subtree [文档](https://www.kernel.org/doc/Documentation/filesystems/sharedsubtree.txt)里解释得最清楚。

#### UNIX 分时系统（uts）

UTS namespace 在 Linux 2.6.19（2006）引入，允许我们把 domain 名与主机名从当前宿主系统上解绑。试一下：

```
> sudo unshare -u
# hostname
nb
# hostname new-hostname
# hostname
new-hostname
```

再看系统层面，什么都没变，好耶：

```
> hostname
nb
```

UTS namespace 是容器化里又一个不错的补充，尤其是在涉及容器网络相关话题时。

#### 进程间通信（ipc）

IPC namespace 也随 Linux 2.6.19（2006）而来，用于隔离进程间通信（IPC）资源，具体包括 System V IPC 对象和 POSIX 消息队列。一个用例是把两个进程间的共享内存（SHM）分开，避免误用。这样，每个进程可以为共享内存段使用相同的标识符，却产生两块不同的区域。当 IPC namespace 被销毁时，其中的所有 IPC 对象也会自动销毁。

#### 进程 ID（pid）

PID namespace 在 Linux 2.6.24（2008）引入，给进程一套独立的进程标识符（PID）。这意味着处在不同 namespace 中的进程可以拥有相同的 PID。归根结底，一个进程有两个 PID：namespace 内的 PID，以及宿主机上 namespace 外的 PID。PID namespace 可以嵌套，因此新建的进程会从它所在的 namespace 一直到初始 PID namespace，每一层都有一个 PID。

在 PID namespace 中创建的第一个进程拿到编号 1，并获得与常规 init 进程完全相同的特殊待遇。例如，该 namespace 内的所有进程会被重新挂到 namespace 的 PID 1 上，而不是宿主机 PID 1。此外，终止这个进程会立即终止其 PID namespace 内的所有进程及其后代。我们来创建一个新的 PID namespace：

```
> sudo unshare -fp --mount-proc
# ps aux
USER       PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND
root         1  0.4  0.6  18688  6608 pts/0    S    23:15   0:00 -bash
root        39  0.0  0.1  35480  1768 pts/0    R+   23:15   0:00 ps aux
```

看起来隔离了，对吧？`--mount-proc` 标志用于从新 namespace 重新挂载 proc 文件系统。否则我们看不到与该 namespace 对应的 PID 子树。另一种选择是手动挂载 proc 文件系统：`mount -t proc proc /proc`，但这也会覆盖宿主机的挂载，之后还得重新挂回来。

#### 网络（net）

网络 namespace 在 Linux 2.6.29（2009）完成，可用于虚拟化网络栈。每个网络 namespace 在 `/proc/net` 内拥有自己的资源属性。此外，网络 namespace 在初次创建时只包含一个 loopback 接口。我们创建一个：

```
> sudo unshare -n
# ip l
1: lo: <LOOPBACK> mtu 65536 qdisc noop state DOWN mode DEFAULT group default qlen 1000
    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00
```

每个网络接口（物理或虚拟）在每个 namespace 中只出现一次。接口可以在 namespace 之间移动。每个 namespace 拥有自己的一套私有 IP 地址、自己的路由表、socket 列表、连接跟踪表、防火墙以及其他网络相关资源。

销毁网络 namespace 会销毁其中的所有虚拟接口，并把其中的物理接口移回初始网络 namespace。

网络 namespace 的一个可能用例是通过虚拟以太网（veth）接口对创建软件定义网络（SDN）。网络对的一端插到桥接接口上，另一端分配给目标容器。像 [flannel](https://github.com/coreos/flannel) 这样的 Pod 网络大体就是这么工作的。

看看怎么做。首先需要创建一个新的网络 namespace，用 `ip` 也可以：

```
> sudo ip netns add mynet
> sudo ip netns list
mynet
```

这样我们就创建了一个叫 `mynet` 的网络 namespace。当 `ip` 创建网络 namespace 时，它还会在 `/var/run/netns` 下为它创建绑定挂载，这使得即使其中没有进程运行，namespace 也能持久存在。

用 `ip netns exec`，我们可以进一步检查和操作自己的网络 namespace：

```
> sudo ip netns exec mynet ip l
1: lo: <LOOPBACK> mtu 65536 qdisc noop state DOWN mode DEFAULT group default qlen 1000
    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00
> sudo ip netns exec mynet ping 127.0.0.1
connect: Network is unreachable
```

网络看起来是 down 的，把它拉起来：

```
> sudo ip netns exec mynet ip link set dev lo up
> sudo ip netns exec mynet ping 127.0.0.1
PING 127.0.0.1 (127.0.0.1) 56(84) bytes of data.
64 bytes from 127.0.0.1: icmp_seq=1 ttl=64 time=0.016 ms
```

好耶！现在创建一对 veth，稍后让它们能够通信：

```
> sudo ip link add veth0 type veth peer name veth1
> sudo ip link show type veth
11: veth1@veth0: <BROADCAST,MULTICAST,M-DOWN> mtu 1500 qdisc noop state DOWN mode DEFAULT group default qlen 1000
    link/ether b2:d1:fc:31:9c:d3 brd ff:ff:ff:ff:ff:ff
12: veth0@veth1: <BROADCAST,MULTICAST,M-DOWN> mtu 1500 qdisc noop state DOWN mode DEFAULT group default qlen 1000
    link/ether ca:0f:37:18:76:52 brd ff:ff:ff:ff:ff:ff
```

两个接口已自动连通，也就是说发往 `veth0` 的包会被 `veth1` 收到，反之亦然。现在把 veth 对的一端关联到我们的网络 namespace：

```
> sudo ip link set veth1 netns mynet
> ip link show type veth
12: veth0@if11: <BROADCAST,MULTICAST> mtu 1500 qdisc noop state DOWN mode DEFAULT group default qlen 1000
    link/ether ca:0f:37:18:76:52 brd ff:ff:ff:ff:ff:ff link-netns mynet
```

我们的网络接口当然需要地址：

```
> sudo ip netns exec mynet ip addr add 172.2.0.1/24 dev veth1
> sudo ip netns exec mynet ip link set dev veth1 up
> sudo ip addr add 172.2.0.2/24 dev veth0
> sudo ip link set dev veth0 up
```

现在双向通信应该都可以了：

```
> ping -c1 172.2.0.1
PING 172.2.0.1 (172.2.0.1) 56(84) bytes of data.
64 bytes from 172.2.0.1: icmp_seq=1 ttl=64 time=0.036 ms

--- 172.2.0.1 ping statistics ---
1 packets transmitted, 1 received, 0% packet loss, time 0ms
rtt min/avg/max/mdev = 0.036/0.036/0.036/0.000 ms
> sudo ip netns exec mynet ping -c1 172.2.0.2
PING 172.2.0.2 (172.2.0.2) 56(84) bytes of data.
64 bytes from 172.2.0.2: icmp_seq=1 ttl=64 time=0.020 ms

--- 172.2.0.2 ping statistics ---
1 packets transmitted, 1 received, 0% packet loss, time 0ms
rtt min/avg/max/mdev = 0.020/0.020/0.020/0.000 m
```

能通了，但网络 namespace 里还上不了互联网。那需要一个网络桥接之类的设施，以及从 namespace 出去的默认路由。这个任务留给你，我们先进入下一个 namespace。

#### 用户 ID（user）

从 Linux 3.5（2012）起，用户和组 ID 的隔离终于可以通过 namespace 实现。Linux 3.8（2013）让创建 user namespace 不再需要真正的特权。user namespace 使得进程的用户与组 ID 在 namespace 内外可以不同。一个有意思的用例是：进程在 user namespace 外是普通的非特权用户 ID，而在内部拥有完全特权。

试一下：

```
> id -u
1000
> unshare -U
> whoami
nobody
```

namespace 创建之后，`/proc/$PID/{u,g}id_map` 文件会暴露该 PID 的用户与组 ID 映射。这些文件只能写入一次，用以定义映射。

一般来说，这些文件中的每一行包含两个 user namespace 之间一段连续用户 ID 的一对一映射，看起来像这样：

```
> cat /proc/$PID/uid_map
0 1000 1
```

上面的例子翻译过来是：从用户 ID 0 开始，namespace 映射到从 ID 1000 开始的一段范围。由于定义的长度是 `1`，所以只对 ID 为 `1000` 的用户生效。

如果此时进程尝试访问文件，它的用户与组 ID 会被映射到初始 user namespace 中以进行权限检查。当进程获取文件的用户与组 ID（通过 [`stat(2)`](http://man7.org/linux/man-pages/man2/fstat.2.html)）时，映射方向相反。

在（上面做过的）unshare 例子里，我们在写入合适的用户映射之前隐式调用了 [`getuid(2)`](http://man7.org/linux/man-pages/man2/getuid.2.html)，这会导致一个未映射的 ID。这个未映射 ID 会被自动转换成溢出用户 ID（65534，或 `/proc/sys/kernel/overflow{g,u}id` 中的值）。

`/proc/$PID/setgroups` 文件包含 `allow` 或 `deny`，用于启用或禁用在该 user namespace 内调用 [`setgroups(2)`](http://man7.org/linux/man-pages/man2/setgroups.2.html) 系统调用的权限。该文件是为了应对 user namespace 引入的一个安全问题：非特权进程本来可以创建一个新 namespace，在其中该用户拥有全部特权；这个原本非特权的用户就能通过 `setgroups(2)` 丢弃组，从而访问他此前无法访问的文件。

归根结底，user namespace 为容器世界带来了重要的安全增益，是运行 rootless 容器的必要条件。

> 💡 **译注**：rootless 容器之所以能成立，全靠 `uid_map` 这一层「内外 ID 不同」的翻译。容器里的 root（uid 0）在宿主机上其实是一个普通用户（比如 1000），即使容器内的进程逃逸，拿到的也只是宿主机的普通权限。代价是这条映射链非常敏感：映射写错、或者把 `setgroups` 保持 allow，就会给逃逸留出口子，这也是 runc 历史上几个提权 CVE 的共同成因。

#### 控制组（cgroup）

cgroups 于 2008 年随 Linux 2.6.24 作为专门的内核特性起步，主要目标是支持资源限制、优先级、统计与控制。2013 年随 version 2 开始了重大重构，而 cgroup namespace 则在 Linux 4.6（2016）加入，用于防止把宿主信息泄漏进 namespace。cgroups 的第二版也在那时发布，此后加入了不少重要特性。最近的例子之一是内存不足（OOM）killer，它增加了把整个 cgroup 作为单个单元杀掉的能力，以保证工作负载的整体完整性。

我们来玩一下 cgroups，创建一个新的。默认情况下，内核在 `/sys/fs/cgroup` 中暴露 cgroups。要创建新的 cgroup，只需在那个位置新建一个子目录：

```
> sudo mkdir /sys/fs/cgroup/memory/demo
> ls /sys/fs/cgroup/memory/demo
cgroup.clone_children
cgroup.event_control
cgroup.procs
memory.failcnt
memory.force_empty
memory.kmem.failcnt
memory.kmem.limit_in_bytes
memory.kmem.max_usage_in_bytes
memory.kmem.slabinfo
memory.kmem.tcp.failcnt
memory.kmem.tcp.limit_in_bytes
memory.kmem.tcp.max_usage_in_bytes
memory.kmem.tcp.usage_in_bytes
memory.kmem.usage_in_bytes
memory.limit_in_bytes
memory.max_usage_in_bytes
memory.move_charge_at_immigrate
memory.numa_stat
memory.oom_control
memory.pressure_level
memory.soft_limit_in_bytes
memory.stat
memory.swappiness
memory.usage_in_bytes
memory.use_hierarchy
notify_on_release
tasks
```

可以看到那里已经暴露了一些默认值。现在我们可以为该 cgroup 设置内存限制。同时关掉 swap，让示例实现能正常工作。

```
> sudo su
# echo 100000000 > /sys/fs/cgroup/memory/demo/memory.limit_in_bytes
# echo 0 > /sys/fs/cgroup/memory/demo/memory.swappiness
```

要把进程分配到 cgroup，可以把对应的 PID 写入 `cgroup.procs` 文件：

```
# echo $$ > /sys/fs/cgroup/memory/demo/cgroup.procs
```

现在可以执行一个示例应用，让它消耗超过允许的 100 MB 内存。我用的应用是 Rust 写的，长这样：

```rust
pub fn main() {
    let mut vec = vec![];
    loop {
        vec.extend_from_slice(&[1u8; 10_000_000]);
        println!("{}0 MB", vec.len() / 10_000_000);
    }
}
```

运行程序后，会看到该 PID 因设置的内存约束而被杀掉，于是我们的宿主机仍然可用：

```
# rustc memory.rs
# ./memory
10 MB
20 MB
30 MB
40 MB
50 MB
60 MB
70 MB
80 MB
90 MB
Killed
```

### 组合 namespace

namespace 也是可组合的！这才是它们真正的威力：可以拥有彼此隔离、却共享同一个网络接口的 pid namespace，Kubernetes Pod 就是这么做的。

为演示这一点，我们创建一个带隔离 PID 的新 namespace：

```
> sudo unshare -fp --mount-proc
# ps aux
USER       PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND
root         1  0.1  0.6  18688  6904 pts/0    S    23:36   0:00 -bash
root        39  0.0  0.1  35480  1836 pts/0    R+   23:36   0:00 ps aux
```

现在可以用 `setns(2)` 系统调用及其对应的包装程序 `nsenter` 来加入该 namespace。为此得先找出要加入哪个 namespace：

```
> export PID=$(pgrep -u root bash)
> sudo ls -l /proc/$PID/ns
```

现在通过 `nsenter` 加入就很简单了：

```
> sudo nsenter --pid=/proc/$PID/ns/pid unshare --mount-proc
# ps aux
root         1  0.1  0.0  10804  8840 pts/1    S+   14:25   0:00 -bash
root        48  3.9  0.0  10804  8796 pts/3    S    14:26   0:00 -bash
root        88  0.0  0.0   7700  3760 pts/3    R+   14:26   0:00 ps aux
```

可以看到我们已经是同一个 PID namespace 的成员了！用 `nsenter` 也能进入已在运行的容器，但这个话题后面再讲。

### 演示程序

一个小演示程序可以借助 namespace API 创建简单的隔离环境：

```c
#define _GNU_SOURCE
#include <errno.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/msg.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#define STACKSIZE (1024 * 1024)
static char stack[STACKSIZE];

void print_err(char const * const reason)
{
    fprintf(stderr, "Error %s: %s\n", reason, strerror(errno));
}

int exec(void * args)
{
    // Remount proc
    if (mount("proc", "/proc", "proc", 0, "") != 0) {
        print_err("mounting proc");
        return 1;
    }

    // Set a new hostname
    char const * const hostname = "new-hostname";
    if (sethostname(hostname, strlen(hostname)) != 0) {
        print_err("setting hostname");
        return 1;
    }

    // Create a message queue
    key_t key = {0};
    if (msgget(key, IPC_CREAT) == -1) {
        print_err("creating message queue");
        return 1;
    }

    // Execute the given command
    char ** const argv = args;
    if (execvp(argv[0], argv) != 0) {
        print_err("executing command");
        return 1;
    }

    return 0;
}

int main(int argc, char ** argv)
{
    // Provide some feedback about the usage
    if (argc < 2) {
        fprintf(stderr, "No command specified\n");
        return 1;
    }

    // Namespace flags
    const int flags = CLONE_NEWNET | CLONE_NEWUTS | CLONE_NEWNS | CLONE_NEWIPC |
                      CLONE_NEWPID | CLONE_NEWUSER | SIGCHLD;

    // Create a new child process
    pid_t pid = clone(exec, stack + STACKSIZE, flags, &argv[1]);

    if (pid < 0) {
        print_err("calling clone");
        return 1;
    }

    // Wait for the process to finish
    int status = 0;
    if (waitpid(pid, &status, 0) == -1) {
        print_err("waiting for pid");
        return 1;
    }

    // Return the exit code
    return WEXITSTATUS(status);
}
```

这个应用的目的是在不同 namespace 中启动一个新的子进程。传给可执行文件的每条命令都会转发给新的子进程；命令执行完毕，应用即终止。你可以这样测试和验证实现：

```
> gcc -o namespaces namespaces.c
> ./namespaces ip a
1: lo: <LOOPBACK> mtu 65536 qdisc noop state DOWN group default qlen 1000
    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00
> ./namespaces ps aux
USER       PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND
nobody       1  0.0  0.1  36524  1828 pts/0    R+   23:46   0:00 ps aux
> ./namespaces whoami
nobody
```

这确实不是一个能用的容器，但它应该能让你略微感受到容器运行时是如何利用 namespace 来管理容器的。欢迎把这个例子当作你自己玩 namespace API 的起点。

## 把它们拼起来

还记得我们在 chroot 一节里从镜像解包出来的 rootfs 吗？我们可以用像 [`runc`](https://github.com/opencontainers/runc) 这样的底层容器运行时，直接从该 rootfs 跑一个容器：

```
> sudo runc run -b bundle container
```

现在检查系统里的 namespace，会看到 `runc` 已经替我们创建了 mnt、uts、ipc、pid 和 net：

```
> sudo lsns | grep bash
4026532499 mnt         1  6409 root   /bin/bash
4026532500 uts         1  6409 root   /bin/bash
4026532504 ipc         1  6409 root   /bin/bash
4026532505 pid         1  6409 root   /bin/bash
4026532511 net         1  6409 root   /bin/bash
```

我就停在这里，后续的博客与演讲中我们会进一步了解容器运行时以及它们做了什么。

下图是这一篇的核心结论：一个「容器」并不是新造的内核对象，而是四类老原语叠加出的组合体，缺任何一层都不成立。

{{< figure src="/images/posts/cncf/044-demystifying-containers-part-i-kernel-space/01-layers.svg" caption="自下而上看：内核只有一套，cgroups 管「用多少」，namespaces 管「看到什么」，pivot_root 管「根在哪」，最上面才是镜像与进程。内核共享既是容器比虚拟机轻的原因，也是内核漏洞会成为跨租户风险的原因。" >}}

## 总结

- 判断一个「容器」是不是容器，看四条：单主机、有根进程、被隔离、满足共同特性；这四条没有一条要求独立内核，所以容器天生比 VM 轻，也天生共享内核风险。
- chroot 只是「改根指针」，不隔离进程视图、网络、PID，也不切断旧文件系统引用；现代运行时用 pivot_root + mount namespace 把旧根挪走再卸载，逃逸面才真正收窄。
- namespace 的七个成员各有明确分工，其中 user namespace 是分水岭：没有它就只能跑特权容器；有了它，容器内 uid 0 在宿主机上可以是普通用户。
- cgroup 与 namespace 常被混为一谈，但一个管「看得见什么」（视图），一个管「能用多少」（配额）；`memory.limit_in_bytes` 生效时进程是被 OOM killer 杀掉的，不是被「拒绝分配」。
- 组合是这套机制的关键：Pod 的语义（共享网络、独立 PID）不是 Kubernetes 发明的新原语，而是 namespace 组合方式的固定搭配；`lsns` 是验证组合结果最直接的工具。

