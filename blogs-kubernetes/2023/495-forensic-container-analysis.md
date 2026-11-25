# 容器取证分析：从 checkpoint 归档里挖出进程状态与内存

> 原文标题：Forensic container analysis
> 原文链接：https://kubernetes.io/blog/2023/03/10/forensic-container-analysis/
> 发布日期：2023-03-10
> 原文作者：Adrian Reber (Red Hat)

---

## 核心要点

- checkpoint 归档就是一个普通 tar 包，用 `tar xf` 拆开后，`crit`、`grep` 这类普通工具即可逐项分析。
- `checkpointctl show --print-stats` 一条命令就能给出容器名、runtime、归档大小，以及 CRIU 的冻结时间、内存 dump 时间与页数（示例：冻结 100809 us、扫描 7800 页、写入 2198 页）。
- `rootfs-diff.tar` 只包含相对**基础镜像**变动过的文件，所以体积极小（示例 3.0 KiB），却足以还原攻击者在容器内落地的所有东西。
- `checkpoint/` 目录里的 CRIU 镜像记录的是**容器 PID namespace 视角**的 PID（1/7/8），还原后宿主机侧 PID 会变，比对时要靠 `/proc/<PID>/comm`。
- 内存页是明文落盘的：`grep -ao` 就能直接从 `pages-*.img` 里搜出写进内存的密钥（示例中的 `RANDOM_1432_KEY`）。
- 能读到 checkpoint 归档的人，等于拿到了容器进程内存里的一切——这一点决定了归档本身必须按敏感数据对待。

## 导读

上一篇讲的是怎么把容器 checkpoint 下来，这一篇补上后半段：拿到那个 tar 包之后，究竟怎么把它读成一份可用的取证证据。作者用一个自建的 counter 镜像做了完整演示——容器里造一个文件、往内存塞一个「密钥」、触发一次 checkpoint，然后依次用 `checkpointctl`、`tar`、`crit`、`grep`、`gdb` 五件工具层层往下剥，每一步都停在「能回答什么问题」上。读完之后你会知道：想快速判断这是不是你要找的容器，看第一张表；想知道容器里改过哪些文件，看 `rootfs-diff.tar`；想知道进程当时在干什么、内存里有什么，就进 `checkpoint/` 和 `pages-*.img`。这个特性在 2023 年仍是 alpha，文章本身也是一次「将来大概能这么用」的预览。

---

在上一篇文章[《Kubernetes 中的取证式容器 checkpoint》](https://kubernetes.io/blog/2022/12/05/forensic-container-checkpointing-alpha/)中，我介绍了 Kubernetes 里的 checkpoint 能力、它该怎么配置、又能怎么用。这个特性的名字叫「取证式容器 checkpoint」，但那次我并没有展开讲：Kubernetes 创建出来的 checkpoint 到底该怎么分析。这篇文章就来补这一段。

checkpoint 在 Kubernetes 里仍然是一个 alpha 特性，本文想提供的是「这个特性将来可能怎么用」的一次预览。

## 准备工作

如何配置 Kubernetes 以及底层的 CRI 实现来启用 checkpoint 支持，细节都写在上一篇[《Kubernetes 中的取证式容器 checkpoint》](https://kubernetes.io/blog/2022/12/05/forensic-container-checkpointing-alpha/)里了。

作为示例，我准备了一个容器镜像（`quay.io/adrianreber/counter:blog`），本文要把它 checkpoint 下来再做分析。这个容器允许我在容器内创建文件，也允许我把信息存进内存，稍后好在 checkpoint 里把这些东西找回来。

要跑这个容器得先有个 Pod，示例用的是下面这份清单：

```
apiVersion: v1
kind: Pod
metadata:
  name: counters
spec:
  containers:
  - name: counter
    image: quay.io/adrianreber/counter:blog
```

这样就会在名为 `counters` 的 Pod 里跑起一个名为 `counter` 的容器。

容器跑起来之后，我对它做了下面这些操作：

```
$ kubectl get pod counters --template '{{.status.podIP}}'
10.88.0.25
$ curl 10.88.0.25:8088/create?test-file
$ curl 10.88.0.25:8088/secret?RANDOM_1432_KEY
$ curl 10.88.0.25:8088
```

第一次访问会在容器里创建一个名为 `test-file`、内容也是 `test-file` 的文件；第二次访问把我的「机密信息」（`RANDOM_1432_KEY`）写到容器内存的某个位置；最后一次访问只是往内部日志文件里追加一行。

能开始分析之前的最后一步，是让 Kubernetes 去创建 checkpoint。如上一篇文章所述，这只需要访问 kubelet 的 `checkpoint` API 端点。

对于一个位于 `default` 命名空间、Pod 名为 `counters`、容器名为 `counter` 的容器，kubelet 的 API 端点地址是：

```
# 在该 Pod 所在节点上执行
curl -X POST "https://localhost:10250/checkpoint/default/counters/counter"
```

为完整起见，还需要下面这些 `curl` 命令行选项，让 `curl` 接受 kubelet 的自签名证书，并取得调用 kubelet `checkpoint` API 的授权：

```
--insecure --cert /var/run/kubernetes/client-admin.crt --key /var/run/kubernetes/client-admin.key
```

checkpoint 完成后，归档会出现在 `/var/lib/kubelet/checkpoints/checkpoint-<pod-name>_<namespace-name>-<container-name>-<timestamp>.tar`。

下文分析这个归档时，我统一把它称作 `checkpoint.tar`。

{{< figure src="/images/posts/kubernetes/495-forensic-container-analysis/01-checkpoint-create.svg"
    caption="checkpoint 的生成链路：一次对 kubelet 的 POST 请求，CRI 实现调用 CRIU 冻结容器进程并把内存页与内核对象写入磁盘，最后打包成 tar 归档。" >}}

## 用 `checkpointctl` 做归档级分析

想先对那个被 checkpoint 的容器有个初步印象，我用的是工具 [checkpointctl](https://github.com/checkpoint-restore/checkpointctl)：

```
$ checkpointctl show checkpoint.tar --print-stats
+-----------+----------------------------------+--------------+---------+---------------------+--------+------------+------------+-------------------+
| CONTAINER |              IMAGE               |      ID      | RUNTIME |       CREATED       | ENGINE |     IP     | CHKPT SIZE | ROOT FS DIFF SIZE |
+-----------+----------------------------------+--------------+---------+---------------------+--------+------------+------------+-------------------+
| counter   | quay.io/adrianreber/counter:blog | 059a219a22e5 | runc    | 2023-03-02T06:06:49 | CRI-O  | 10.88.0.23 | 8.6 MiB    | 3.0 KiB           |
+-----------+----------------------------------+--------------+---------+---------------------+--------+------------+------------+-------------------+
CRIU dump statistics
+---------------+-------------+--------------+---------------+---------------+---------------+
| FREEZING TIME | FROZEN TIME | MEMDUMP TIME | MEMWRITE TIME | PAGES SCANNED | PAGES WRITTEN |
+---------------+-------------+--------------+---------------+---------------+---------------+
| 100809 us     | 119627 us   | 11602 us     | 7379 us       |          7800 |          2198 |
+---------------+-------------+--------------+---------------+---------------+---------------+
```

这张表已经给出了归档里不少信息：容器名、容器 runtime 与容器引擎。它还列出了 checkpoint 的大小（`CHKPT SIZE`），这部分主要是归档中包含的内存页大小；此外还有容器内所有被修改文件的大小（`ROOT FS DIFF SIZE`）。

额外的参数 `--print-stats` 会解码归档里的信息，输出第二张表（*CRIU dump statistics*）。这些数据是创建 checkpoint 过程中采集的，能看出 CRIU 冻结并 dump 容器内进程花了多少时间、期间扫描和写入了多少个内存页。

## 继续往下挖

借 `checkpointctl` 能拿到归档的高层信息。想再深入，就得先把归档解开。checkpoint 归档是个 *tar* 包，用 `tar xf checkpoint.tar` 解开即可。

解开之后会得到下面这些文件和目录：

- `bind.mounts` —— 这个文件记录 bind mount 的信息，restore 时用来把外部文件和目录挂到正确位置
- `checkpoint/` —— 这个目录放的是 CRIU 创建的实际 checkpoint
- `config.dump` 与 `spec.dump` —— 这两个文件记录容器元数据，restore 时要用
- `dump.log` —— 这个文件是 CRIU 在创建 checkpoint 期间产生的调试输出
- `stats-dump` —— 这个文件里的数据就是 `checkpointctl --print-stats` 用来展示 dump 统计的来源
- `rootfs-diff.tar` —— 这个文件包含容器文件系统上所有被修改过的文件

{{< figure src="/images/posts/kubernetes/495-forensic-container-analysis/02-analysis-views.svg"
    caption="同一个归档的五种看法：checkpointctl 给概览，rootfs-diff.tar 给文件系统变更，crit 给进程与命名空间状态，pages-*.img 给明文内存，gdb 给到寄存器级别。" >}}

### 文件系统变化 —— `rootfs-diff.tar`

分析容器 checkpoint 的第一步，是看看容器里有哪些文件变了。看 `rootfs-diff.tar` 就能知道：

```
$ tar xvf rootfs-diff.tar
home/counter/logfile
home/counter/test-file
```

现在可以逐个研究容器里变动过的文件：

```
$ cat home/counter/logfile
10.88.0.1 - - [02/Mar/2023 06:07:29] "GET /create?test-file HTTP/1.1" 200 -
10.88.0.1 - - [02/Mar/2023 06:07:40] "GET /secret?RANDOM_1432_KEY HTTP/1.1" 200 -
10.88.0.1 - - [02/Mar/2023 06:07:43] "GET / HTTP/1.1" 200 -
$ cat home/counter/test-file
test-file
```

跟这个容器所基于的镜像（`quay.io/adrianreber/counter:blog`）相比，可以看到 `logfile` 里记录了所有对容器所提供服务的访问，而 `test-file` 也如预期被创建了出来。

有了 `rootfs-diff.tar`，就能检视容器相对基础镜像新增或修改过的所有文件。

### 分析被 checkpoint 的进程 —— `checkpoint/`

`checkpoint/` 目录里是 CRIU 在 checkpoint 容器进程过程中生成的数据，由一系列[镜像文件](https://criu.org/Images)组成，可以用随 CRIU 一起分发的工具 [CRIT](https://criu.org/CRIT) 来解析。

先看一下容器内部有哪些进程：

```
$ crit show checkpoint/pstree.img | jq .entries[].pid
1
7
8
```

这个输出说明容器 PID namespace 内有三个进程，PID 分别是 1、7、8。

这只是容器 PID namespace **内部**的视角。restore 时，被还原的正是这几个 PID；而从容器 PID namespace 外部看，restore 之后 PID 会变。

下一步，看看这三个进程更具体的信息：

```
$ crit show checkpoint/core-1.img | jq .entries[0].tc.comm
"bash"
$ crit show checkpoint/core-7.img | jq .entries[0].tc.comm
"counter.py"
$ crit show checkpoint/core-8.img | jq .entries[0].tc.comm
"tee"
```

也就是说，容器里的三个进程分别是 `bash`、`counter.py`（一个 Python 解释器）和 `tee`。想看这些进程之间的父子关系，`checkpoint/pstree.img` 里还有更多数据可以分析。

把目前收集到的信息和仍在运行的容器对一下：

```
$ crictl inspect --output go-template --template "{{(index .info.pid)}}" 059a219a22e56
722520
$ ps auxf | grep -A 2 722520
fedora    722520  \_ bash -c /home/counter/counter.py 2>&1 | tee /home/counter/logfile
fedora    722541      \_ /usr/bin/python3 /home/counter/counter.py
fedora    722542      \_ /usr/bin/coreutils --coreutils-prog-shebang=tee /usr/bin/tee /home/counter/logfile
$ cat /proc/722520/comm
bash
$ cat /proc/722541/comm
counter.py
$ cat /proc/722542/comm
tee
```

在这段输出里，我先取出容器内第一个进程的 PID，然后到容器实际运行的宿主机上找这个 PID 及其子进程。看到的三个进程里，第一个是 `bash`，它就是容器 PID namespace 内的 PID 1。再看 `/proc/<PID>/comm`，得到的值与 checkpoint 镜像里完全一致。

要记住一点：checkpoint 记录的是**容器 PID namespace 内部**的视角，因为还原进程时正是这些信息在起作用。

最后再举一个 `crit` 能告诉我们什么的例子——UTS namespace 的信息：

```
$ crit show checkpoint/utsns-12.img
{
    "magic": "UTSNS",
    "entries": [
        {
            "nodename": "counters",
            "domainname": "(none)"
        }
    ]
}
```

这说明 UTS namespace 里的 hostname 是 `counters`。

CRIU 在 checkpoint 期间采集的每一类资源，在 `checkpoint/` 目录下都有对应的镜像文件，都能用 `crit` 解析。

> 💡 **译注**：为什么 PID 要按「容器内视角」记录？因为 checkpoint 的目标是**能还原**，而不是「记录此刻宿主机上发生了什么」。CRIU 冻结进程时保存的是进程的全部内核态与用户态状态——寄存器、内存映射、打开的文件描述符、namespace、cgroup 归属。还原时它需要一个自洽的进程图：PID 1 必须还是 PID 1，父子关系必须原样重建。所以归档里存的是 namespace 内的相对编号，宿主机上的绝对 PID 在 restore 后由内核重新分配。这也解释了为什么交叉比对要靠 `/proc/<PID>/comm` 这类**内容**而非编号——编号在两个视角之间根本不通用。

#### 查看内存页

除了能用 CRIT 解码的 CRIU 元信息，归档里还有 CRIU 直接写到磁盘的原始内存页文件：

```
$ ls  checkpoint/pages-*
checkpoint/pages-1.img  checkpoint/pages-2.img  checkpoint/pages-3.img
```

我最初使用容器时，把一个随机密钥（`RANDOM_1432_KEY`）写到了内存的某个位置。来试试能不能找到它：

```
$ grep -ao RANDOM_1432_KEY checkpoint/pages-*
checkpoint/pages-2.img:RANDOM_1432_KEY
```

果然，数据就在那儿。这样一来，查看容器内进程所有内存页的内容就变得很容易；但同时也要记住：**任何能访问 checkpoint 归档的人，都能访问容器进程内存里存过的全部信息**。

#### 用 gdb 继续分析

分析 checkpoint 镜像还有另一种方式：`gdb`。CRIU 仓库里有个 [coredump](https://github.com/checkpoint-restore/criu/tree/criu-dev/coredump) 脚本，可以把 checkpoint 转换成 coredump 文件：

```
$ /home/criu/coredump/coredump-python3
$ ls -al core*
core.1  core.7  core.8
```

运行 `coredump-python3` 脚本会把 checkpoint 镜像转换成 coredump 文件，容器里每个进程对应一个。用 `gdb` 就能查看进程细节：

```
$ echo info registers | gdb --core checkpoint/core.1 -q

[New LWP 1]

Core was generated by `bash -c /home/counter/counter.py 2>&1 | tee /home/counter/logfile'.

#0  0x00007fefba110198 in ?? ()
(gdb)
rax            0x3d                61
rbx            0x8                 8
rcx            0x7fefba11019a      140667595587994
rdx            0x0                 0
rsi            0x7fffed9c1110      140737179816208
rdi            0xffffffff          4294967295
rbp            0x1                 0x1
rsp            0x7fffed9c10e8      0x7fffed9c10e8
r8             0x1                 1
r9             0x0                 0
r10            0x0                 0
r11            0x246               582
r12            0x0                 0
r13            0x7fffed9c1170      140737179816304
r14            0x0                 0
r15            0x0                 0
rip            0x7fefba110198      0x7fefba110198
eflags         0x246               [ PF ZF IF ]
cs             0x33                51
ss             0x2b                43
ds             0x0                 0
es             0x0                 0
fs             0x0                 0
gs             0x0                 0
```

这个例子里，我能看到 checkpoint 那一刻所有寄存器的值，也能看到容器 PID 1 进程的完整命令行：`bash -c /home/counter/counter.py 2>&1 | tee /home/counter/logfile`。

## 小结

借助容器 checkpoint，可以在不停止容器、容器自身也毫无察觉的情况下，为一个运行中的容器创建 checkpoint。在 Kubernetes 里对一个容器做 checkpoint，产出的是一个 checkpoint 归档；用 `checkpointctl`、`tar`、`crit`、`gdb` 等不同工具就能分析这个归档。哪怕只用 `grep` 这样的简单工具，也能在归档里找到信息。

本文展示的这些分析方式只是个起点。按你的需求不同，可以针对特定方向挖得深得多；但这篇文章希望能给你一个「如何开始分析 checkpoint」的入门。

## 如何参与

你可以通过下面这些渠道联系 SIG Node：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- Slack：[#sig-security](https://kubernetes.slack.com/messages/sig-security)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)

---

## 总结

- **归档先分层看，再往下挖**：`checkpointctl show` 回答「这是什么容器」，`rootfs-diff.tar` 回答「它改了什么」，`checkpoint/` + `crit` 回答「进程当时是什么状态」，`pages-*.img` 回答「内存里有什么」，`gdb` 回答「寄存器级别在做什么」。这五层从粗到细，成本也从低到高。
- **`rootfs-diff.tar` 是性价比最高的一步**：它相对基础镜像做差集，所以体积极小（示例只有 3.0 KiB），却完整覆盖了容器运行期落地的所有文件——恶意脚本、下载的工具、被改写的配置都在这里。
- **内存是明文的**：`grep -ao` 能从 `pages-*.img` 直接捞到密钥。这意味着 checkpoint 归档在本体上是**敏感凭据容器**，采集、传输、留存都必须按处理内存 dump 的标准来，不能让开发随手 dump 到共享存储上。
- **两个 PID 视角别搞混**：归档记录的是容器 PID namespace 内的编号，restore 后宿主机侧 PID 会重新分配；跨视角比对要靠 `/proc/<PID>/comm` 或命令行这类内容特征。
- **功能状态要记住**：本文写于 2023 年 3 月，checkpoint 在 Kubernetes 中仍是 alpha，需要显式开启特性门控并只开放 kubelet 的 `checkpoint` 端点权限。文中所有操作都是预览性质的，不是可以直接照搬到生产的流程。
