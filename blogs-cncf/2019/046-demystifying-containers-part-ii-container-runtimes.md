# 揭开容器的面纱（二）：容器运行时

> 原文标题：Demystifying containers – part II: container runtimes
> 原文链接：https://www.cncf.io/blog/2019/07/15/demystifying-containers-part-ii-container-runtimes/
> 发布日期：2019-07-15
> 原文作者：Sascha Grunert

---

## 核心要点

- 容器运行时分成两层：底层运行时（runc）只负责按 OCI Runtime Specification 建 namespace、跑进程；上层运行时（CRI-O、containerd）负责镜像、生命周期、与编排系统对接。
- OCI Runtime Specification 的输入就是一个 `config.json`：进程参数、环境变量、uid/gid、挂载点、要建的 namespace 全在其中，`runc spec` 即可生成一份可跑的模板。
- runc 的容器状态机是 `created → running → paused → stopped` 四态；`created` 状态下主进程还没跑起来，进程列表里只有 `runc init`，这正是「先建环境、再跑负载」的分界点。
- `runc init` 与真正的业务进程是两回事：`created` 时 `runc ps` 只看到 `runc init`，`start` 之后它消失、只剩 `/bin/bash`——这就是容器里 PID 1 的来历。
- Kubernetes 的沙箱抽象（PodSandbox）解决的是「一个 Pod 多个容器」的层级映射问题：CRI-O 先起一个只跑 `/pause` 的沙箱容器，业务容器再挂进同一个网络命名空间，全程不需要 kubelet 之外的任何 Kubernetes 组件。

## 导读

上一篇讲清了内核提供了哪些隔离原语，这一篇回答下一个问题：这些原语是怎么被组装成「跑一个容器」这个动作的？作者从 2008 年 LXC、Google 的 LMCTFY、2013 年 Docker 与 libcontainer 一路讲到 OCI 与 runc 的诞生，然后分别用 runc 和 CRI-O 各跑一遍完整流程。读完之后你能明确区分底层运行时与高层运行时各自的责任边界，看懂 `config.json` 到底描述了什么，以及为什么 Kubernetes 要在容器之上再造一层 PodSandbox。文章最后还演示了只用 CRI-O 就跑起一个 Kubernetes 工作负载——不启动 Kubernetes。

---

## 第二部分：容器运行时

第二篇（及对应演讲）主要聚焦容器运行时。我们会从它们的历史起源讲起，再深入到两个具体项目：runc 和 CRI-O。先通过底层运行时 runc 打牢「运行时在底层如何工作」的基础，然后用更上层的运行时 CRI-O 跑 Kubernetes 原生工作负载——完全不用启动 Kubernetes。

## 引言

在本系列的[上一篇](https://www.suse.com/c/demystifying-containers-part-i-kernel-space)中，我们讨论了 Linux 内核 namespace 及相关内容，为容器及其基本隔离技术打下基础。现在我们想深入回答一个问题：「到底怎么把容器跑起来？」这个过程中我们不会被 Kubernetes 的特性细节或安全话题淹没——那些留给后续的博客和演讲。

## 什么是容器运行时？

应用以及它们必要或不必要的用例，在 UNIX 世界里一直是争论不休的话题。主流的 [UNIX 哲学](https://en.wikipedia.org/wiki/Unix_philosophy)提倡极简主义和模块化：软件的各个部件应当在完整系统中良好地拼合。遵循这些哲学思想的绝佳例子有 [UNIX 管道](https://en.wikipedia.org/wiki/Pipeline_(Unix))，以及 [vim](https://www.vim.org/) 这样的文本编辑器。这些工具把一件专门的事做到最好，并因此极为成功。另一边，也有 [systemd](https://en.wikipedia.org/wiki/Systemd) 或 [cmake](https://cmake.org/) 这样的项目，不走同一条路，而是随时间实现越来越丰富的功能集。于是对于「初始化系统该长什么样」「构建系统该做什么」这类问题，我们就有多种视角和意见。当这些多意见的视角与历史事件混在一起，回答一个简单问题可能就需要超出必要的解释。

*那么，欢迎来到容器的世界！*

很多应用都能运行容器，而每个应用对于「容器运行时该做什么、该支持什么」都会有略微不同的意见。例如 systemd 能通过 [systemd-nspawn](https://www.freedesktop.org/software/systemd/man/systemd-nspawn.html) 运行容器，[NixOS](https://nixos.org/) 也集成了[容器管理](https://nixos.org/nixos/manual/#ch-containers)。更别提其他现存的容器运行时，比如 [CRI-O](https://cri-o.io/)、[Kata Containers](https://katacontainers.io/)、[Firecracker](https://firecracker-microvm.github.io/)、[gVisor](https://github.com/google/gvisor)、[containerd](https://containerd.io/)、[LXC](https://linuxcontainers.org/)、[runc](https://github.com/opencontainers/runc)、[Nabla Containers](https://nabla-containers.github.io/) 等等。其中很多现在已属于 [云原生计算基金会（CNCF）](https://www.cncf.io/)及其[庞大的全景图](https://landscape.cncf.io/)，于是有人会问：*「为什么会有这么多容器运行时？」*

按照本系列的惯例，我们应该从历史开头讲起。

## 一段简史

2008 年 cgroups 发明之后，一个叫 *Linux Containers*（LXC）的项目开始出现，它本该彻底改变容器世界。LXC 把 cgroup 与 namespace 技术结合起来，为运行应用提供隔离环境。你可能知道我们有时活在平行世界里——Google 在 2007 年就启动了自己的容器化项目，名叫 *Let Me Contain That For You*（[LMCTFY](https://github.com/google/lmctfy)），它工作的层次大体与 LXC 相同。借助 LMCTFY，Google 试图提供稳定、由 API 驱动的配置方式，让用户不必理解 cgroups 及其内部细节。

回头看 2013 年，会发现有一个叫 *Docker* 的工具，它构建在已有的 LXC 栈之上。Docker 的一项发明是让用户能够把容器打包成镜像，从而在机器之间搬移。Docker 是第一批把容器做成标准软件单元的——正如他们在[「标准容器宣言」](https://github.com/moby/moby/blob/0db56e6c519b19ec16c6fbd12e3cee7dfa6018c5/README.md)里所说。

几年后他们开始做 [libcontainer](https://github.com/docker/libcontainer)，一种 [Go](https://golang.org/) 原生的、用于创建和管理容器的方式。LMCTFY 也在那段时间被放弃，其核心概念与主要优点被移植进了 libcontainer 和 Docker。

现在回到 2015 年，Kubernetes 等项目发布了 1.0。那段时间发生了很多事：CNCF 作为 [Linux Foundation](https://www.linuxfoundation.org/) 的一部分成立，目标是推广容器；[Open Container Initiative（OCI）](https://www.opencontainers.org/)也在 2015 年成立，作为围绕容器生态的开放治理结构。

它们的主要目标是围绕容器格式与运行时建立开放的行业标准。此时容器在普及度上已与经典虚拟机（VM）并驾齐驱，于是需要一份关于「容器应如何运行」的规范，这就产生了 [OCI Runtime Specification](https://github.com/opencontainers/runtime-spec)。运行时开发者从此可以有一个定义良好的 API 来开发自己的容器运行时。同期 libcontainer 项目被捐赠给 OCI，而一个叫 runc 的新工具也随之诞生。有了 runc，就可以直接与 libcontainer 交互、解释 OCI Runtime Specification，并据此运行容器。

到今天，runc 已是容器生态中最流行的项目之一，被大量其他项目使用，例如 containerd（Docker 在用）、CRI-O 和 [podman](https://podman.io/)。其他项目也采纳了 OCI Runtime Specification。例如 Kata Containers 让构建和运行安全容器成为可能：它包含轻量虚拟机，用起来和跑起来都像容器，但通过硬件虚拟化技术提供更强的工作负载隔离，作为第二层防御。

让我们进一步深入 OCI Runtime Specification，更好地理解容器运行时在底层如何工作。

## 运行容器

### runc

OCI Runtime Specification 提供了容器的配置、执行环境与整体生命周期的信息。配置主要是一个 [JSON](https://www.json.org/) 文件，包含在 Linux、Windows 或虚拟机（VM）等不同目标平台上创建容器所需的全部信息。

用 runc 可以轻松生成一份示例规范：

```
> runc spec
> cat config.json
{
  "ociVersion": "1.0.0",
  "process": {
    "terminal": true,
    "user": { "uid": 0, "gid": 0 },
    "args": ["sh"],
    "env": [
      "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
      "TERM=xterm"
    ],
    "cwd": "/",
    "capabilities": {
      "bounding": ["CAP_AUDIT_WRITE", "CAP_KILL", "CAP_NET_BIND_SERVICE"],
      [...]
    },
    "rlimits": [ { "type": "RLIMIT_NOFILE", "hard": 1024, "soft": 1024 } ],
    "noNewPrivileges": true
  },
  "root": { "path": "rootfs", "readonly": true },
  "hostname": "runc",
  "mounts": [
    {
      "destination": "/proc",
      "type": "proc",
      "source": "proc"
    },
    [...]
  ],
  "linux": {
    "resources": { "devices": [ { "allow": false, "access": "rwm" } ] },
    "namespaces": [
      { "type": "pid" },
      { "type": "network" },
      { "type": "ipc" },
      { "type": "uts" },
      { "type": "mount" }
    ],
    "maskedPaths": [
      "/proc/kcore",
      [...]
    ],
    "readonlyPaths": [
      "/proc/asound",
      [...]
    ]
  }
}
```

这个文件主要包含 runc 启动容器所需的全部信息。例如关于运行进程的属性、定义的环境变量、用户与组 ID、需要的挂载点，以及要创建的 Linux namespace。但要真正开始运行容器，还缺一样东西：一个合适的根文件系统（rootfs）。上一篇博客里我们已经讲过如何从已有的容器镜像中获取它：

```
> skopeo copy docker://opensuse/tumbleweed:latest oci:tumbleweed:latest
[output removed] 
> sudo umoci unpack --image tumbleweed:latest bundle 
[output removed]
```

有意思的是，解包后的容器镜像里已经包含运行该 bundle 所需的 Runtime Specification：

```
> sudo chown -R $(id -u) bundle
> cat bundle/config.json

{
  "ociVersion": "1.0.0",
  "process": {
    "terminal": true,
    "user": { "uid": 0, "gid": 0 },
    "args": ["/bin/bash"],
    "env": [
      "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
      "TERM=xterm",
      "HOME=/root"
    ],
    "cwd": "/",
    "capabilities": { [...] },
    "rlimits": [...]
  },
  "root": { "path": "rootfs" },
  "hostname": "mrsdalloway",
  "mounts": [...],
  "annotations": {
    "org.opencontainers.image.title": "openSUSE Tumbleweed Base Container",
    "org.opencontainers.image.url": "https://www.opensuse.org/",
    "org.opencontainers.image.vendor": "openSUSE Project",
    "org.opencontainers.image.version": "20190517.6.190",
    [...]
  },
  "linux": {
    "resources": { "devices": [ { "allow": false, "access": "rwm" } ] },
    "namespaces": [
      { "type": "pid" },
      { "type": "network" },
      { "type": "ipc" },
      { "type": "uts" },
      { "type": "mount" }
    ]
  }
}
```

相比我们运行 `runc spec` 时看到的常规字段，这里多了一些 `annotations`。它们可用于给容器添加任意元数据，上层运行时可以利用这些元数据向规范中追加额外信息。

> 💡 **译注**：`config.json` 是 OCI 规范里唯一真正的「契约」——镜像、运行时、编排系统三方的交界都在这个文件上。`annotations` 字段是关键设计：它允许上层（例如 Kubernetes、CRI-O、podman）塞入自己需要的元数据，而不必修改规范本身。这也解释了为什么同一个 rootfs 可以被不同运行时以不同方式启动，而镜像格式不需要为每个运行时打补丁。

现在用 runc 从这个 bundle 创建一个新容器。在真正调用 runc 之前，先要准备好一个接收端终端，以便与容器交互。为此可以用 runc 仓库里附带的 [recvtty](https://github.com/opencontainers/runc/blob/master/contrib/cmd/recvtty/recvtty.go) 工具：

```
> go get github.com/opencontainers/runc/contrib/cmd/recvtty
> recvtty tty.sock
```

在另一个终端里，我们指定 bundle 与终端 socket，调用 `runc create`：

```
> sudo runc create -b bundle --console-socket $(pwd)/tty.sock container
```

没有更多输出，发生了什么？看起来我们创建了一个处于 `created` 状态的新容器：

```
> sudo runc list
ID          PID         STATUS      BUNDLE      CREATED                          OWNER
container   29772       created     /bundle     2019-05-21T08:35:51.382141418Z   root
```

容器似乎没有在运行，那里面在跑什么？

```
> sudo runc ps container
UID        PID  PPID  C STIME TTY          TIME CMD
root     29772     1  0 10:35 ?        00:00:00 runc init
```

`runc init` 命令会建立包含所有必要 namespace 的全新环境，并启动一个新的初始进程。主进程 `/bin/bash` 此时还没有在容器内运行，但我们仍然可以在容器内执行其他进程：

```
> sudo runc exec -t container echo "Hello, world!"
> Hello, world!
```

容器的 `created` 状态为「先配置网络」这类操作提供了很好的窗口。要真正在容器里做事，必须把它转入 `running` 状态，这可以通过 `runc start` 完成：

```
> sudo runc start container
```

在运行 `recvtty` 进程的那个终端里，现在应该会弹出一个新的 bash 会话：

```
mrsdalloway:/ $
mrsdalloway:/ $ ps aux
ps aux
USER       PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND
root         1  0.0  0.0   5156  4504 pts/0    Ss   10:28   0:00 /bin/bash
root        29  0.0  0.0   6528  3372 pts/0    R+   10:32   0:00 ps aux
```

漂亮，容器跑起来了。现在可以用 `runc` 检查容器状态：

```
> sudo runc list
ID          PID         STATUS      BUNDLE      CREATED                          OWNER
container   4985        running     /bundle     2019-05-20T12:14:14.232015447Z   root
```

```
> sudo runc ps container
UID        PID  PPID  C STIME TTY          TIME CMD
root      6521  6511  0 14:25 pts/0    00:00:00 /bin/bash
```

`runc init` 进程已经消失，现在容器里只剩真正的 `/bin/bash` 进程。我们还可以对容器做一些基本的生命周期管理：

```
> sudo runc pause container
```

此时在 `recvtty` 会话里应该无法再从运行中的容器获得任何输出。要恢复容器，只需调用：

```
> sudo runc resume container
```

之前尝试输入的所有内容现在应该会出现在恢复后的容器终端里。如果我们需要更多容器信息，比如 CPU 与内存用量，可以通过 `runc events` API 获取：

```
> sudo runc events container
{...}
```

输出不太好读，我们格式化一下并裁掉一些字段：

```
{
  "type": "stats",
  "id": "container",
  "data": {
    "cpu": {
      "usage": {
        "total": 31442016,
        "percpu": [ 5133429, 5848165, 827530, ... ],
        "kernel": 20000000,
        "user": 0
      },
      "throttling": {}
    },
    "memory": {
      "usage": {
        "limit": 9223372036854771712,
        "usage": 1875968,
        "max": 6500352,
        "failcnt": 0
      },
      "swap": { "limit": 0, "failcnt": 0 },
      "kernel": {
        "limit": 9223372036854771712,
        "usage": 311296,
        "max": 901120,
        "failcnt": 0
      },
      "kernelTCP": { "limit": 9223372036854771712, "failcnt": 0 },
      "raw": {
        "active_anon": 1564672,
        [...]
      }
    },
    "pids": { "current": 1 },
    "blkio": {},
    "hugetlb": { "1GB": { "failcnt": 0 }, "2MB": { "failcnt": 0 } },
    "intel_rdt": {}
  }
}
```

可以看到，我们能够获取关于容器的详细运行时信息。

要停止容器，只需退出 `recvtty` 会话。之后可以用 `runc delete` 删除容器：

```
> sudo runc list
ID          PID         STATUS      BUNDLE      CREATED                         OWNER
container   0           stopped     /bundle     2019-05-21T10:28:32.765888075Z  root
> sudo runc delete container
> sudo runc list
ID          PID         STATUS      BUNDLE      CREATED     OWNER
```

处于 `stopped` 状态的容器不能再次运行，必须从全新状态重建。如前所述，解包出来的 bundle 除 rootfs 外还包含必要的 `config.json`，runc 用它来建立容器。例如我们可以通过下面这条命令修改容器的初始运行命令：

```
> cd bundle
> jq '.process.args = ["echo", "Hello, world!"]' config.json | sponge config.json
> sudo runc run container
> Hello, world!
```

通过编辑 rootfs 或 `config.json`，我们几乎拥有全部自由度。因此也可以把容器与宿主机之间的 PID namespace 隔离拆掉：

```
> jq '.process.args = ["ps", "a"] | del(.linux.namespaces[0])' config.json | sponge config.json
> sudo runc run container
16583 ?        S+     0:00 sudo runc run container
16584 ?        Sl+    0:00 runc run container
16594 pts/0    Rs+    0:00 ps a
[output truncated]
```

归根结底，runc 是相当底层的运行时，配置与使用不当会带来严重的安全隐患。确实，runc 原生支持 [seccomp](https://en.wikipedia.org/wiki/Seccomp)、[Security-Enhanced Linux（SELinux）](https://en.wikipedia.org/wiki/Security-Enhanced_Linux) 和 [AppArmor](https://en.wikipedia.org/wiki/AppArmor) 等安全增强特性，但这些特性应当由上层运行时来使用，以确保在生产中用法正确。还值得一提的是，可以通过 runc 以 rootless 模式运行容器，进一步加固部署安全。这些话题我们会在后续博客中讨论，目前这个深度已经足够。

只用 runc 运行容器的另一个缺点是，我们必须手动配置到宿主机的网络，才能访问互联网或其他容器。为此可以用 [Runtime Specification Hooks](https://github.com/opencontainers/runtime-spec/blob/master/config.md#posix-platform-hooks) 特性，在真正启动容器前建立默认网桥。

但为什么不把这件事也交给上层运行时呢？就这么办，继续往下。

### Kubernetes 容器运行时接口（CRI）

早在 2016 年，Kubernetes 项目就宣布实现[容器运行时接口（Container Runtime Interface，CRI）](https://kubernetes.io/blog/2016/12/container-runtime-interface-cri-in-kubernetes)，为容器运行时提供与 Kubernetes 协作的标准 API。这个接口让用户能轻松替换集群中的运行时。这个 API 怎么工作？每个 Kubernetes 集群的底座上都跑着一个叫 *kubelet* 的软件，它的主要职责是保持容器工作负载在运行且健康。kubelet 在启动时连接到一个 [gRPC](https://www.grpc.io/) 服务器，并期望那里提供一套预定义的 API。例如，API 的部分服务定义如下：

```
// Runtime service defines the public APIs for remote container runtimes
service RuntimeService {
    rpc CreateContainer (...) returns (...) {}
    rpc ListContainers  (...) returns (...) {}
    rpc RemoveContainer (...) returns (...) {}
    rpc StartContainer  (...) returns (...) {}
    rpc StopContainer   (...) returns (...) {}
```

这看起来和我们已经用 runc 做过的事差不多：管理容器生命周期。再往下看这个 API，会看到这些：

```
    rpc ListPodSandbox  (...) returns (...) {}
    rpc RemovePodSandbox(...) returns (...) {}
    rpc RunPodSandbox   (...) returns (...) {}
    rpc StopPodSandbox  (...) returns (...) {}
}
```

「sandbox」是什么意思？容器本身不就该是某种沙箱吗？是的，但在 Kubernetes 世界里，[Pod](https://kubernetes.io/docs/concepts/workloads/pods/pod) 可以由多个容器组成，而这个抽象的层级关系必须映射成一份简单的容器列表。正因如此，每个 Kubernetes Pod 的创建都从建立所谓的 *PodSandbox* 开始。Pod 内运行的每个容器都挂接到这个沙箱上，从而共享公共资源，例如网络接口。单靠 runc 并不开箱提供这类能力，所以我们必须使用上层运行时来达成目标。

> 💡 **译注**：为什么要多出 PodSandbox 这一层？因为 CRI 的 API 只有「容器」这一种原语，而 Kubernetes 的语义单位是 Pod。若不做映射，kubelet 就得自己负责「先把网络命名空间建好、再让 N 个容器加入」的编排逻辑，这会把 Kubernetes 的语义泄漏进每一个运行时实现。PodSandbox 把「共享命名空间」变成一个可以被运行时实现的普通容器（通常只跑一个 `/pause` 进程），于是任何实现了 CRI 的运行时都能正确承载 Pod。

下图把这条调用链画清楚：kubelet 只说 CRI 这一种语言，底下换成 runc、CRI-O、containerd 都不影响它；而「一个 Pod」在运行时侧是「一个 pause 沙箱 + N 个业务容器」的两级结构。

{{< figure src="/images/posts/cncf/046-demystifying-containers-part-ii-container-runtimes/01-flow.svg" caption="从左到右：kubelet 通过 gRPC 讲 CRI，CRI-O 把 RunPodSandbox 翻译成 runc 的一次 create，pause 进程占住网络与 IPC 命名空间，业务容器再通过 crictl create 挂进来。因此『共享网络、独立 PID』由运行时侧完成，kubelet 无需理解底层隔离细节。" >}}

### CRI-O

CRI-O 是一个上层容器运行时，专门为配合 Kubernetes CRI 而写。它的名字来自 Container Runtime Interface 与 Open Container Initiative 的组合。是不是很简单？CRI-O 的旅程始于 2016 年作为 Kubernetes 孵化器项目，当时叫 *Open Container Initiative Daemon*（OCID）。一年后的 2017 年发布了 1.0.0 版本，从那时起就跟随 Kubernetes 的发布周期。这意味着，例如 Kubernetes 1.15 版本可以安全地与 CRI-O 1.15 一起使用，依此类推。

CRI-O 的实现遵循主流 UNIX 哲学，在 Kubernetes 内运行生产级工作负载这件事上，倾向于是 Docker 或 containerd 的轻量替代品。它不是面向开发者、可以从命令行使用的工具。CRI-O 只有一个主要任务：满足 Kubernetes CRI。为达成这一点，它在后端利用 runc 做基础容器管理，前端由 gRPC 服务器提供 API，中间的一切由 CRI-O 自身或 [containers/storage](https://github.com/containers/storage)、[containers/image](https://github.com/containers/image) 等核心库完成。但这并不意味着我们不能拿它玩，试试看吧。

我准备了一个叫 [「crio-playground」](https://hub.docker.com/r/saschagrunert/crio-playground)的容器镜像，方便你高效上手 CRI-O。这个镜像包含所有必要工具、示例文件，以及一个在后台运行的 CRI-O 实例。要启动一个运行 crio-playground 的特权容器，只需执行：

```
> sudo podman run --privileged -h crio-playground -it saschagrunert/crio-playground
crio-playground:~ $
```

从现在起我们会用一个叫 [crictl](https://github.com/kubernetes-sigs/cri-tools) 的工具与 CRI-O 及其 Container Runtime Interface 实现对接。crictl 允许我们用 [YAML](https://yaml.org/) 表示 CRI API 请求并发送给 CRI-O。例如，我们可以用 playground 当前工作目录里的 `sandbox.yml` 创建一个新的 PodSandbox：

```
metadata:
  name: sandbox
  namespace: default
dns_config:
  servers:
    - 8.8.8.8
```

要在运行中的 crio-playground 容器里创建沙箱，现在执行：

```
crio-playground:~ $ crictl runp sandbox.yml
5f2b94f74b28c092021ad8eeae4903ada4b1ef306adf5eaa0e985672363d6336
```

把沙箱的标识符存到 `$POD_ID` 环境变量里，稍后使用：

```
crio-playground:~ $ export POD_ID=5f2b94f74b28c092021ad8eeae4903ada4b1ef306adf5eaa0e985672363d6336
```

现在运行 `crictl pods`，可以看到我们终于有了一个运行中的 PodSandbox：

```
crio-playground:~ $ crictl pods
POD ID              CREATED             STATE               NAME                NAMESPACE           ATTEMPT
5f2b94f74b28c       43 seconds ago      Ready               sandbox             default             0
```

但沙箱里面是什么？当然可以用 runc 进一步检查：

```
crio-playground:~ $ runc list
ID                                                                 PID         STATUS      BUNDLE                                                                                                             CREATED                          OWNER
5f2b94f74b28c092021ad8eeae4903ada4b1ef306adf5eaa0e985672363d6336   80          running     /run/containers/storage/vfs-containers/5f2b94f74b28c092021ad8eeae4903ada4b1ef306adf5eaa0e985672363d6336/userdata   2019-05-23T13:43:38.798531426Z   root
```

沙箱似乎在 `/run/containers` 下独立的一个 bundle 里运行。

```
crio-playground:~ $ runc ps $POD_ID
UID        PID  PPID  C STIME TTY          TIME CMD
root        80    68  0 13:43 ?        00:00:00 /pause
```

有意思的是，沙箱里只跑着一个叫 `pause` 的进程。正如[`pause` 的源码所示](https://github.com/kubernetes/kubernetes/blob/4665303/build/pause/pause.c)，这个进程的主要任务就是让环境保持运行并响应传入的信号。在沙箱里真正创建工作负载之前，我们得先预拉想要运行的镜像。一个简单例子是跑 Web 服务器，所以先拉一个 nginx 镜像：

```
crio-playground:~ $ crictl pull nginx:alpine
Image is up to date for docker.io/library/nginx@sha256:0fd68ec4b64b8dbb2bef1f1a5de9d47b658afd3635dc9c45bf0cbeac46e72101
```

现在像刚才写沙箱那样，用 YAML 写一个非常简单的容器定义：

```
metadata:
  name: container
image:
  image: nginx:alpine
```

然后启动这个容器。为此需要提供沙箱的哈希，以及沙箱和容器的 YAML 定义：

```
crio-playground:~ $ crictl create $POD_ID container.yml sandbox.yml
b205eb2c6abec3e7ade72e0cea09d827968a4c1089483cab06bdf0f4ee82ff0c
```

看起来成功了！把容器标识符也存到 `$CONTAINER_ID` 里，稍后复用：

```
crio-playground:~ $ export CONTAINER_ID=b205eb2c6abec3e7ade72e0cea09d827968a4c1089483cab06bdf0f4ee82ff0c
```

如果此时我们查看两个「运行中」容器的状态，同时记住 CRI API 的语义，你会预期什么？没错，容器应该处于 `created` 状态：

```
crio-playground:~ $ runc list
ID PID STATUS BUNDLE CREATED OWNER
5f2b94f74b28c092021ad8eeae4903ada4b1ef306adf5eaa0e985672363d6336 80 running /run/containers/storage/vfs-containers/5f2b94f74b28c092021ad8eeae4903ada4b1ef306adf5eaa0e985672363d6336/userdata 2019-05-23T13:43:38.798531426Z root
b205eb2c6abec3e7ade72e0cea09d827968a4c1089483cab06bdf0f4ee82ff0c 343 created /run/containers/storage/vfs-containers/b205eb2c6abec3e7ade72e0cea09d827968a4c1089483cab06bdf0f4ee82ff0c/userdata 2019-05-23T14:08:53.701174406Z root
```

而且，像之前的 runc 例子一样，容器停在 `runc init` 里等待：

```
crio-playground:~ $ runc ps $CONTAINER_ID
UID        PID  PPID  C STIME TTY          TIME CMD
root       343   331  0 14:08 ?        00:00:00 /usr/sbin/runc init
```

crictl 同样显示容器处于 `created`：

```
crio-playground:~ $ crictl ps -a
CONTAINER ID        IMAGE               CREATED             STATE               NAME                ATTEMPT             POD ID
b205eb2c6abec       nginx:alpine        13 minutes ago      Created             container           0                   5f2b94f74b28c
```

现在启动工作负载，让它进入 `running` 状态：

```
crio-playground:~ $ crictl start $CONTAINER_ID
b205eb2c6abec3e7ade72e0cea09d827968a4c1089483cab06bdf0f4ee82ff0c
```

这应该也会成功。验证一下所有进程是否正常运行：

```
crio-playground:~ $ crictl ps
CONTAINER ID        IMAGE               CREATED             STATE               NAME                ATTEMPT             POD ID
b205eb2c6abec       nginx:alpine        15 minutes ago      Running             container           0                   5f2b94f74b28c
```

容器里现在应该跑着一个 nginx Web 服务器：

```
crio-playground:~ $ runc ps $CONTAINER_ID
UID        PID  PPID  C STIME TTY          TIME CMD
root       343   331  0 14:08 ?        00:00:00 nginx: master process nginx -g daemon off;
100        466   343  0 14:24 ?        00:00:00 nginx: worker process
```

但现在怎么访问 Web 服务器的内容？我们没有为容器暴露任何端口或其他高级配置，所以它应该与宿主机相当隔离。答案在容器网络里。因为我们在 crio-playground 中使用了桥接网络配置，所以可以直接访问容器的网络地址。要拿到它，可以 `exec` 进容器并列出网络接口：

```
crio-playground:~ $ crictl exec $CONTAINER_ID ip addr
1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN qlen 1000
    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00
    inet 127.0.0.1/8 scope host lo
       valid_lft forever preferred_lft forever
    inet6 ::1/128 scope host
       valid_lft forever preferred_lft forever
3: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc noqueue state UP
    link/ether 16:04:8c:44:00:59 brd ff:ff:ff:ff:ff:ff
    inet 172.0.0.2/16 scope global eth0
       valid_lft forever preferred_lft forever
    inet6 fe80::1404:8cff:fe44:59/64 scope link
       valid_lft forever preferred_lft forever
```

现在只需查询 `eth0` 的 `inet` 地址：

```
crio-playground:~ $ curl 172.0.0.2
[output truncated]
```

好耶，成功了！我们成功地跑起了一个 Kubernetes 工作负载，却没有运行 Kubernetes！

关于 Network Plugin 或容器网络接口（CNI）的整体 Kubernetes 故事值得另写一篇博客，但那是另一个故事，我们就在这堆魔法里停下。

## 结论

关于揭开容器面纱的这部分系列博客就到这里。我们回顾了容器运行时的简史，也有机会用底层运行时 runc 和上层运行时 CRI-O 各跑了一遍容器。我由衷推荐你细读 OCI Runtime Specification，并在 crio-playground 环境里测试不同配置。将来谈到安全或网络等容器相关话题时，我们肯定还会再见到 CRI-O。此外，我们还将探索 [podman](https://github.com/containers/libpod)、[buildah](https://github.com/containers/buildah) 或 [skopeo](https://github.com/containers/skopeo) 等提供更高级容器管理方案的工具。真心希望你喜欢这篇阅读，并继续关注本系列后续的部分。你可以在互联网上任何能找到我的地方给我留言。敬请期待！

关于这个系列的所有必要资源都可以在 [GitHub](https://github.com/saschagrunert/demystifying-containers) 上找到。

## 总结

- 分清两层运行时的职责：底层（runc）只做「读 OCI 规范 → 建 namespace → exec 进程」，不碰镜像分发，也不碰网络；上层（CRI-O、containerd）负责镜像、沙箱、生命周期和编排对接。
- OCI Runtime Specification 的核心是一个 `config.json`，里面 `linux.namespaces` 数组决定了容器拿到哪些隔离——想验证「隔离由配置决定」这件事，删掉数组第一项再跑一次 `ps a` 即可。
- 容器状态机是真实的边界：`created` 状态下业务进程尚未 exec（只有 `runc init`），这是配置网络、注入卷的窗口；`stopped` 之后不可复用，只能重建。
- PodSandbox 是 CRI 与 Kubernetes 语义之间的适配层，用一个只跑 `pause` 的容器承载共享命名空间；不要把 `pause` 当成可有可无的空转进程，它退出就等于 Pod 内所有容器的网络环境消失。
- 直接用 runc 跑生产有两个硬伤：网络要自己用 Hooks 搭，安全特性（seccomp/SELinux/AppArmor）的用法要自己保证正确；这两件事正是上层运行时的存在理由。
