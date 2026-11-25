# 在边缘设备上玩转 seccomp profile

> 原文标题：Having fun with seccomp profiles on the edge
> 原文链接：https://kubernetes.io/blog/2023/05/18/seccomp-profiles-edge/
> 发布日期：2023-05-18
> 原文作者：Sascha Grunert

---

## 核心要点

- Security Profiles Operator（SPO）v0.8.0 随附新的命令行工具 `spoc`，可在任意能跑 eBPF 的 Linux 上录制、回放 seccomp profile，不依赖 Kubernetes。
- `spoc record` 用 `sys_enter` tracepoint 观测进程的全部系统调用，以 mount namespace 归属进程，只观察不干预。
- 录制结果会自动补上一批 base syscalls（OCI runtime 起容器所必需），可用 `--no-base-syscalls` 关闭、`--base-syscalls` 定制。
- 输出默认是 `SeccompProfile` CRD（YAML），加 `--type raw-seccomp` 可输出 raw JSON，`--output-file`/`-o` 改路径。
- `spoc run` 应用 profile 后试跑二进制；默认的 `SCMP_ACT_ERRNO` 只报 `operation not permitted`，改成 `SCMP_ACT_LOG` 才能由 log enricher 指出被拦的是哪个 syscall。
- 审计日志模式在生产环境既有明显性能开销，也有安全风险，只适合调试。

## 导读

写 seccomp profile 最难受的地方是：你手里有一份允许列表，却不知道某个应用到底还需不需要它没列出的那些系统调用。SPO 的录制能力本来是给集群里的大规模 CI 用的，v0.8.0 把它拆成一个独立二进制 `spoc`，于是这件事在单机上就能做——录制、试跑、看哪个 syscall 被拦、再改回去，形成一个小闭环。这篇文章用一个只调用 `uname(2)` 的 Go 程序把整条流程走了一遍，顺带暴露了两个容易被忽略的细节：Go runtime 会让一个「空」程序产生十几个 syscall，而 ERRNO 与 LOG 两种默认动作给出的反馈质量差得极远。

---

[Security Profiles Operator（SPO）](https://github.com/kubernetes-sigs/security-profiles-operator)是一个功能丰富的 Kubernetes [operator](https://kubernetes.io/docs/concepts/extend-kubernetes/operator)，让管理 seccomp、SELinux 和 AppArmor profile 变得前所未有地简单。从头录制这些 profile 是该 operator 的核心特性之一，通常涉及与大型 CI/CD 系统的集成。能够在边缘场景下测试该 operator 的录制能力，是 SPO 近期的开发工作之一，它让折腾 seccomp profile 变得令人愉快地简单。

## 用 `spoc record` 录制 seccomp profile

Security Profiles Operator 的 [v0.8.0](https://github.com/kubernetes-sigs/security-profiles-operator/releases/v0.8.0) 版本带来了一个名为 `spoc` 的新命令行界面——一个小巧的辅助工具，用于录制和回放 seccomp profile，此外还有若干本文不涉及的其他功能。

录制 seccomp profile 需要执行一个二进制，它可以是一个只调用 [`uname(2)`](https://man7.org/linux/man-pages/man2/uname.2.html) 的简单 golang 应用：

```
package main

import (
	"syscall"
)

func main() {
	utsname := syscall.Utsname{}
	if err := syscall.Uname(&utsname); err != nil {
		panic(err)
	}
}
```

从这个代码构建二进制可以这样做：

```
> go build -o main main.go
> ldd ./main
        not a dynamic executable
```

现在可以从 [GitHub 下载 `spoc` 的最新二进制](https://github.com/kubernetes-sigs/security-profiles-operator/releases/download/v0.8.0/spoc.amd64)，并在 Linux 上用它运行该应用：

```
> sudo ./spoc record ./main
10:08:25.591945 Loading bpf module
10:08:25.591958 Using system btf file
libbpf: loading object 'recorder.bpf.o' from buffer
…
libbpf: prog 'sys_enter': relo #3: patched insn #22 (ALU/ALU64) imm 16 -> 16
10:08:25.610767 Getting bpf program sys_enter
10:08:25.610778 Attaching bpf tracepoint
10:08:25.611574 Getting syscalls map
10:08:25.611582 Getting pid_mntns map
10:08:25.613097 Module successfully loaded
10:08:25.613311 Processing events
10:08:25.613693 Running command with PID: 336007
10:08:25.613835 Received event: pid: 336007, mntns: 4026531841
10:08:25.613951 No container ID found for PID (pid=336007, mntns=4026531841, err=unable to find container ID in cgroup path)
10:08:25.614856 Processing recorded data
10:08:25.614975 Found process mntns 4026531841 in bpf map
10:08:25.615110 Got syscalls: read, close, mmap, rt_sigaction, rt_sigprocmask, madvise, nanosleep, clone, uname, sigaltstack, arch_prctl, gettid, futex, sched_getaffinity, exit_group, openat
10:08:25.615195 Adding base syscalls: access, brk, capget, capset, chdir, chmod, chown, close_range, dup2, dup3, epoll_create1, epoll_ctl, epoll_pwait, execve, faccessat2, fchdir, fchmodat, fchown, fchownat, fcntl, fstat, fstatfs, getdents64, getegid, geteuid, getgid, getpid, getppid, getuid, ioctl, keyctl, lseek, mkdirat, mknodat, mount, mprotect, munmap, newfstatat, openat2, pipe2, pivot_root, prctl, pread64, pselect6, readlink, readlinkat, rt_sigreturn, sched_yield, seccomp, set_robust_list, set_tid_address, setgid, setgroups, sethostname, setns, setresgid, setresuid, setsid, setuid, statfs, statx, symlinkat, tgkill, umask, umount2, unlinkat, unshare, write
10:08:25.616293 Wrote seccomp profile to: /tmp/profile.yaml
10:08:25.616298 Unloading bpf module
```

我必须用 root 执行 `spoc`，因为它内部会复用 Security Profiles Operator 自身的代码来运行一个 [eBPF](https://ebpf.io) 程序。可以看到 bpf 模块成功加载，`spoc` 把所需的 tracepoint 挂了上去。然后它会通过[挂载命名空间](https://man7.org/linux/man-pages/man7/mount_namespaces.7.html)来跟踪目标应用，处理录制到的系统调用数据。eBPF 程序的本性是它们能看到内核的完整上下文，这意味着 `spoc` 跟踪系统里的所有系统调用，但不会干涉它们的执行。

日志显示 `spoc` 找到了 `read`、`close`、`mmap` 等系统调用，其中包含 `uname`。除 `uname` 之外的所有系统调用都来自 golang runtime 及其垃圾回收——光是这些，就已经给像我们示例中这样的基础应用增加了开销。从 `Adding base syscalls: …` 这行日志还可以看出，`spoc` 往最终生成的 profile 里加了一批 base syscalls。这些是 OCI runtime（如 [runc](https://github.com/opencontainers/runc) 或 [crun](https://github.com/containers/crun)）用来运行容器所必需的。这意味着 `spoc` 录制出的 seccomp profile 可以直接被容器化使用。这个行为可以通过 `--no-base-syscalls`/`-n` 在 `spoc` 中关闭，或用 `--base-syscalls`/`-b` 命令行参数定制。在使用了 crun 和 runc 之外的 OCI runtime 时，或者我只是想录出应用自己的 seccomp profile 再与另一份 [base profile](https://github.com/kubernetes-sigs/security-profiles-operator/blob/35ebdda/installation-usage.md#base-syscalls-for-a-container-runtime) 叠加时，这个开关都很有用。

下图展示录制阶段的数据流：

{{< figure src="/images/posts/kubernetes/517-seccomp-profiles-edge/01-record.svg"
    caption="spoc record 用 sys_enter tracepoint 做全局观测，再按 mount namespace 把事件归到目标进程，最后补上 OCI runtime 必需的 base syscalls 并落盘。" >}}

生成的 profile 现在位于 `/tmp/profile.yaml`，默认位置可以用 `--output-file value`/`-o` 参数修改：

```
> cat /tmp/profile.yaml
```

```
apiVersion: security-profiles-operator.x-k8s.io/v1beta1
kind: SeccompProfile
metadata:
  creationTimestamp: null
  name: main
spec:
  architectures:
    - SCMP_ARCH_X86_64
  defaultAction: SCMP_ACT_ERRNO
  syscalls:
    - action: SCMP_ACT_ALLOW
      names:
        - access
        - arch_prctl
        - brk
        - …
        - uname
        - …
status: {}
```

这个 seccomp profile 自定义资源定义（CRD）可以直接配合 Security Profiles Operator 使用，以便在 Kubernetes 中管理它。`spoc` 也能产出 raw seccomp profile（JSON 格式），使用 `--type`/`-t` 的 `raw-seccomp` 即可：

```
> sudo ./spoc record --type raw-seccomp ./main
…
52.628827 Wrote seccomp profile to: /tmp/profile.json
```

```
> jq . /tmp/profile.json
```

```
{
  "defaultAction": "SCMP_ACT_ERRNO",
  "architectures": ["SCMP_ARCH_X86_64"],
  "syscalls": [
    {
      "names": ["access", "…", "write"],
      "action": "SCMP_ACT_ALLOW"
    }
  ]
}
```

`spoc record` 让我们可以在任何能在内核里运行 eBPF 代码的 Linux 系统上，直接从二进制调用中录制复杂的 seccomp profile。但它还能做更多：改一改 seccomp profile，再用 `spoc run` 测试它怎么样？

## 用 `spoc run` 运行 seccomp profile

`spoc` 也能带着已应用的 seccomp profile 运行二进制，这让测试对它的任何修改都变得简单。要做到这点，只需运行：

```
> sudo ./spoc run ./main
10:29:58.153263 Reading file /tmp/profile.yaml
10:29:58.153311 Assuming YAML profile
10:29:58.154138 Setting up seccomp
10:29:58.154178 Load seccomp profile
10:29:58.154189 Starting audit log enricher
10:29:58.154224 Enricher reading from file /var/log/audit/audit.log
10:29:58.155356 Running command with PID: 437880
>
```

看起来应用成功退出了，这在预期之内，因为我还没修改之前录制的 profile。我也可以用 `--profile`/`-p` 参数指定 profile 的自定义位置，但这里没必要，因为我没有改动 record 的默认输出位置。`spoc` 会自动判断 seccomp profile 是 raw（JSON）还是 CRD（YAML）形式，然后把它应用到进程上。

Security Profiles Operator 支持[日志增强器（log enricher）特性](https://github.com/kubernetes-sigs/security-profiles-operator/blob/35ebdda/installation-usage.md#using-the-log-enricher)，它通过解析审计日志来提供额外的 seccomp 相关信息。`spoc run` 以同样的方式使用这个增强器，从而在调试 seccomp profile 时给终端用户提供更多数据。

现在我得修改 profile，才能在输出里看到有价值的东西。比如，我可以移除被允许的 `uname` 系统调用：

```
> jq 'del(.syscalls[0].names[] | select(. == "uname"))' /tmp/profile.json > /tmp/no-uname-profile.json
```

然后用新 profile `/tmp/no-uname-profile.json` 再试一次运行：

```
> sudo ./spoc run -p /tmp/no-uname-profile.json ./main
10:39:12.707798 Reading file /tmp/no-uname-profile.json
10:39:12.707892 Setting up seccomp
10:39:12.707920 Load seccomp profile
10:39:12.707982 Starting audit log enricher
10:39:12.707998 Enricher reading from file /var/log/audit/audit.log
10:39:12.709164 Running command with PID: 480512
panic: operation not permitted

goroutine 1 [running]:
main.main()
        /path/to/main.go:10 +0x85
10:39:12.713035 Unable to run: launch runner: wait for command: exit status 2
```

很好，这符合预期！应用的 seccomp profile 挡住了 `uname` 系统调用，于是产生了一个 "operation not permitted" 错误。这个错误相当笼统，没有提供任何关于「被 seccomp 挡住了什么」的线索。如果单个系统调用被 seccomp 禁止，应用的行为通常极难预测。它可能像我们这个简单示例一样终止，但也可能导致奇怪的错误行为、应用根本不停止。

如果我现在把这个 profile 的默认 seccomp 动作从 `SCMP_ACT_ERRNO` 改成 `SCMP_ACT_LOG`，像这样：

```
> jq '.defaultAction = "SCMP_ACT_LOG"' /tmp/no-uname-profile.json > /tmp/no-uname-profile-log.json
```

那么在使用 `spoc run` 时，日志增强器就会提示我们 `uname` 系统调用被挡住了：

```
> sudo ./spoc run -p /tmp/no-uname-profile-log.json ./main
10:48:07.470126 Reading file /tmp/no-uname-profile-log.json
10:48:07.470234 Setting up seccomp
10:48:07.470245 Load seccomp profile
10:48:07.470302 Starting audit log enricher
10:48:07.470339 Enricher reading from file /var/log/audit/audit.log
10:48:07.470889 Running command with PID: 522268
10:48:07.472007 Seccomp: uname (63)
```

应用不再终止了，但 seccomp 会把这个行为记录到 `/var/log/audit/audit.log`，而 `spoc` 会解析数据，直接把它关联到我们的程序上。向审计子系统生成日志消息会带来很大的性能开销，在生产系统中应当谨慎对待。在生产环境以审计模式运行不受信任的应用时，它还会带来安全风险。

下图把这个调试流程收成一个闭环：

{{< figure src="/images/posts/kubernetes/517-seccomp-profiles-edge/02-run-loop.svg"
    caption="ERRNO 与 LOG 两种默认动作的差别：前者只告诉你「不允许」，后者把被拦的 syscall 名字写进审计日志，再由 log enricher 读出，于是「改哪里」变成可推导的。" >}}

> 💡 **译注**：为什么默认动作选 ERRNO 还是冒烟测试里的 LOG 决定了调试体验？seccomp 的默认动作对未在允许列表中的系统调用生效，`SCMP_ACT_ERRNO` 让它直接返回 EPERM——应用只能看到「没权限」，而这个错误在 Go 里会被翻译成一个泛化的 panic，与真正的权限问题、文件系统问题混在一起难以区分。`SCMP_ACT_LOG` 则让调用照常放行（或按规则继续），只往审计子系统写一条记录；代价是每次命中都要落一条审计事件，这既是性能负担，也意味着「本该被拒绝的调用真的被执行了」，所以只适合在受控环境里做诊断。

这个 demo 应该能让你感受到如何用应用来调试 seccomp profile 的问题，大概就是借助我们这个闪亮的新辅助工具——它由 Security Profiles Operator 的特性驱动。`spoc` 是一个灵活且可移植的二进制，适用于资源受限的边缘场景，甚至是 Kubernetes 本身无法以完整能力提供的地方。

感谢阅读这篇博客！如果你有兴趣了解更多、提供反馈或寻求帮助，欢迎通过 [Slack（#security-profiles-operator）](https://kubernetes.slack.com/messages/security-profiles-operator)或[邮件列表](https://groups.google.com/forum/#!forum/kubernetes-dev)直接联系我们。

---

## 总结

- **`spoc` 把 seccomp 录制从集群里搬到了单机**：只需一个能在内核跑 eBPF 的 Linux 与 root 权限，不必先有 Kubernetes 集群，这正是「边缘」的含义。
- **录出来的 profile 是实测集合，不是最小集合**：Go runtime、GC、OCI runtime 都会贡献系统调用，`uname` 之类的业务调用往往只占很小一部分；先接受这个事实，再决定哪些能裁。
- **base syscalls 是「能不能起容器」的分界线**：自动补上的那批 syscall 供 runc/crun 使用，裁 profile 时不要把它们当成业务冗余删掉；用非主流 OCI runtime 时要用 `--base-syscalls` 换掉这份清单。
- **调试靠 LOG 而不是 ERRNO**：ERRNO 只给出 `operation not permitted`，需要靠二分删减 syscall 去猜；`SCMP_ACT_LOG` 加上 log enricher 直接把名字打出来，但审计开销与安全风险决定了它只能用于诊断。
- **两种输出对应两种消费方**：CRD（YAML）交给 SPO 在集群里管理，raw JSON 可以直接喂给容器运行时的 `seccomp` 配置字段，按下游需要选 `--type`。
