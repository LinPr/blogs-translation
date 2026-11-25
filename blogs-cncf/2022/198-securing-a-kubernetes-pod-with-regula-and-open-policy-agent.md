# 用 Regula 与 Open Policy Agent 加固一个 Kubernetes Pod

> 原文标题：Securing a Kubernetes pod with Regula and Open Policy Agent
> 原文链接：https://www.cncf.io/blog/2022/03/24/securing-a-kubernetes-pod-with-regula-and-open-policy-agent/
> 发布日期：2022-03-24
> 原文作者：Becki Lee

---

## 核心要点

- Regula v1.5.0 起支持 Kubernetes YAML：同一套策略引擎可以同时检查 Terraform、CloudFormation 与 Kubernetes manifest。
- 一个最朴素的 BusyBox Pod 被扫出 6 个违规，全部属 CIS Kubernetes Benchmark v1.6.1 的 5.x 控制项，等级都是 Medium。
- 6 个违规靠 5 处改动就能清零：`automountServiceAccountToken: false`、`runAsUser: 1001`、`capabilities.drop: ["ALL"]`、seccomp 注解、以及 pod/container 两级的 `securityContext`。
- 其中「默认 capabilities」与「NET_RAW」是两条规则、一个修法——`drop: ["ALL"]` 同时满足 5.2.7 与 5.2.9。
- CIS v1.6.1 要求的 `docker/default` seccomp profile 早在 Kubernetes 1.11 就被弃用，实际应写 `runtime/default`。
- 修复后的 manifest 再跑一次 `regula run`，输出 `No problems found.`。

## 导读

这篇来自 Fugue 团队的客座文章，回答一个很具体的问题：一个「看起来没问题」的 Kubernetes Pod，按 CIS 基准能踩出多少个坑，以及每个坑各自对应哪条控制项、该怎么改。作者 Becki Lee 没有停留在罗列规则，而是把「违规描述 → CIS 控制项编号 → 为什么危险 → 改哪几行 YAML」四段式走了一遍，最后用同一个命令复扫，得到干净结果。读完你能拿到一份可直接套用的 Pod 加固模板，以及一个容易被忽略的版本细节：CIS 文档推荐的 seccomp profile 名字已经过时了。

---

Fugue 最近给 [Regula](https://regula.dev/) 加上了 Kubernetes 支持。Regula 是我们开源的策略引擎，用来检查基础设施即代码。它原本就能扫描 Terraform 与 CloudFormation 文件里的安全与合规问题，现在也能检查 Kubernetes YAML manifest 了。

这篇博客会演示如何对一个 Kubernetes manifest 运行 Regula，找出不安全的 Pod，然后把它加固。附带的彩蛋是：manifest 的最终版本会符合 [CIS Kubernetes Benchmark v1.6.1](https://www.cisecurity.org/benchmark/kubernetes/)——一套加固 Kubernetes 环境的建议清单。

准备好了吗？开始。

## 上手

先装 Regula。Homebrew 用户可以执行：

```
brew tap fugue/regula
brew install regula
```

你也可以改用[对应平台的预编译二进制](https://regula.dev/getting-started.html#prebuilt-binary-all-platforms)，或者[用 Docker 运行 Regula](https://regula.dev/usage.html#running-regula-with-docker)。

写这篇文章时，我们用的是 Regula v1.5.0。

接着打开我们的 [GitHub gist](https://gist.github.com/becki-at-luminal/3cd094095fed29d81264817d7a97bd60)，点 Download ZIP，然后解压。里面有两个文件：

- [pod.yaml](https://gist.github.com/becki-at-luminal/3cd094095fed29d81264817d7a97bd60#file-pod-yaml)：一份不合规、不安全的 Kubernetes manifest
- [pod-compliant.yaml](https://gist.github.com/becki-at-luminal/3cd094095fed29d81264817d7a97bd60#file-pod-compliant-yaml)：同一份 manifest 的合规、加固版本

下面讲每处修复时，你可以跟着手动改 `pod.yaml`，也可以直接对照加固后的 `pod-compliant.yaml`。

## 先看看这份 manifest

我们的 [manifest](https://gist.github.com/becki-at-luminal/3cd094095fed29d81264817d7a97bd60#file-pod-yaml) 声明了一个名为 hello 的简单 [pod](https://kubernetes.io/docs/concepts/workloads/pods/)，里面只有一个同样名为 hello 的 [BusyBox](https://hub.docker.com/_/busybox) 容器：

```
apiVersion: v1
kind: Pod
metadata:
  name: hello
spec:
  containers:
    - name: hello
      image: busybox
      command: ['sh', '-c', 'echo "Hello, Kubernetes!" && sleep 3600']
```

它*看起来*并不危险，对吧？还是跑一下 Regula 确认。

## 运行 Regula

在终端里 cd 到下载文件所在的目录。我们对 [pod.yaml](https://gist.github.com/becki-at-luminal/3cd094095fed29d81264817d7a97bd60#file-pod-yaml) 运行 Regula，加上 `--format compact` 省点篇幅：

```
regula run pod.yaml --format compact
```

输出令人一惊：这个 Pod 远没有它本可以做到的那么安全。Regula 找出了 6 个问题。

（原文此处给出完整的终端输出，此处从略；每条违规一行文本，含规则描述与等级 `[Medium]`，逐条正文见下文。）

不过别担心，这些问题全都能修。下面逐条看，逐个处理。

## 逐条修复违规

### Service account token

**违规：**"Service account 'automountServiceAccountToken' should be set to 'false' [Medium]"

**CIS Kubernetes v1.6.1 控制项：**5.1.6，"Ensure that Service Account Tokens are only mounted where necessary"（确保 Service Account Token 只在必要处挂载）

**为什么重要：**[Service account token](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#service-account-tokens) 用于让集群内进程向 Kubernetes API server 认证请求。默认情况下，service account token 会自动挂载到所有 Pod 里。一旦攻击者攻破其中任意一个 Pod，就可能拿它的 service account token 发起提权攻击，进而控制整个集群。

所以，如果一个工作负载不需要和 API server 通信，最好避免自动挂载 service account token。这也符合[最小权限](https://en.wikipedia.org/wiki/Principle_of_least_privilege)安全原则。

**怎么修：**在 pod spec 里把 `automountServiceAccountToken` 设为 `false`：

```
spec:
  automountServiceAccountToken: false
```

参见 `pod-compliant.yaml` 的[第 10 行](https://gist.github.com/becki-at-luminal/3cd094095fed29d81264817d7a97bd60#file-pod-compliant-yaml-L10)。

### Root 用户

**违规：**"Pods should not run containers as the root user [Medium]"

**CIS Kubernetes v1.6.1 控制项：**5.2.6，"Minimize the admission of root containers"（尽量减少以 root 运行的容器被准入）

**为什么重要：**没必要却以 root 运行，几乎在任何场景下都是坏主意。容器以 root 运行时，一旦发生容器逃逸，攻击者就能拿到宿主系统的 root 权限。

**怎么修：**在 pod spec 里把 runAsUser 设为任意非零用户 ID——0 就是 root：

```
spec:
  securityContext:
    runAsUser: 1001
```

参见 `pod-compliant.yaml` 的[第 8-9 行](https://gist.github.com/becki-at-luminal/3cd094095fed29d81264817d7a97bd60#file-pod-compliant-yaml-L8-L9)。

你需要确保这里指定的用户在 Docker 镜像里真实存在。常见的做法是在 Dockerfile 里用 Linux 的 useradd 命令创建非 root 用户，再通过 [USER 指令](https://docs.docker.com/engine/reference/builder/#user)指定用户 ID。

### Linux capabilities

接下来两条违规关系紧密，在我们的例子里可以用同一个办法解决。

**违规：**"Pods should not run containers with the NET\_RAW capability [Medium]"

**CIS Kubernetes v1.6.1 控制项：**5.2.7，"Minimize the admission of containers with the NET\_RAW capability"

**违规：**"Pods should not run containers with default capabilities assigned [Medium]"

**CIS Kubernetes v1.6.1 控制项：**5.2.9，"Minimize the admission of containers with capabilities assigned"

**为什么重要：**Linux 容器启动时会拿到一组默认 capabilities，它们把特定的 root 特权授予进程。其中 NET\_RAW 尤其危险，攻击者可以用它嗅探网络流量，或用伪造源地址的方式生成 IP 流量。

很多服务并不需要全部默认 capabilities，所以比较好的做法是先把它们全部丢掉，再按需加回必需的几项。这个例子里我们没加回任何一项，需要时你可以用 `add: ["FOO"]` 加回。

**怎么修：**给容器设置 securityContext，并用 `drop: ["ALL"]` 指定 capabilities，一次性解决两条违规（如果只想修 5.2.7，也可以只写 `drop: ["NET\_RAW"]`）：

```
spec:
  containers:
    - name: hello
      securityContext:
        capabilities:
          drop: ["ALL"]
```

参见 `pod-compliant.yaml` 的[第 15-17 行](https://gist.github.com/becki-at-luminal/3cd094095fed29d81264817d7a97bd60#file-pod-compliant-yaml-L15-L17)。

> 💡 **译注**：capabilities 是 Linux 把 root 特权切碎后的一颗颗「能力位」。丢掉 NET_RAW 之所以关键，是因为它能绕过 TCP/IP 栈自己造包——在容器里就等于给了一条伪造源地址、做 ARP 欺骗的通道。而 `drop: ["ALL"]` 后再 `add` 回来的写法，收益在于它把「默认允许」翻转成「默认禁止」：新版本内核悄悄新增的 capability 不会自动落到你的容器里。

### Seccomp profile

**违规：**"Pod seccomp profile should be set to 'docker/default' [Medium]"

**CIS Kubernetes v1.6.1 控制项：**5.7.2，"Ensure that the seccomp profile is set to docker/default in your pod definitions"

**为什么重要：**在 Linux 上，Secure Computing Mode（`seccomp`）限制进程可以调用哪些系统调用（syscall）。Docker 这类容器运行时通常提供一个默认的 [seccomp profile](https://kubernetes.io/docs/concepts/policy/pod-security-policy/#seccomp)，它会禁掉一批 syscall，从而提升安全性。

需要注意的是，`docker/default` profile 在 [Kubernetes 1.11 中已被弃用](https://kubernetes.io/docs/concepts/policy/pod-security-policy/#seccomp)。所以尽管 CIS Kubernetes v1.6.1 是那么写的，实际更应该用 `runtime/default`。

**怎么修：**具体做法取决于你的 Kubernetes 版本，但在 v1.19 之前的版本里，可以在 pod metadata 里通过 `seccomp.security.alpha.kubernetes.io/pod` [注解](https://kubernetes.io/docs/tutorials/clusters/seccomp/#create-pod-that-uses-the-container-runtime-default-seccomp-profile)实现：

```
metadata:
  annotations:
    seccomp.security.alpha.kubernetes.io/pod: "runtime/default"
```

参见 pod-compliant.yaml 的[第 5-6 行](https://gist.github.com/becki-at-luminal/3cd094095fed29d81264817d7a97bd60#file-pod-compliant-yaml-L5-L6)。

### Security context

**违规：**"Pods and containers should apply a security context [Medium]"

**CIS Kubernetes v1.6.1 控制项：**5.7.3，"Apply Security Context to Your Pods and Containers"

**为什么重要：**pod 或容器的 [security context](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/) 定义了访问控制、Linux capabilities、特权等一整套安全设置。把你这个具体用例真正相关的那些参数设好，是明智之举。

**怎么修：**security context 可以设在 pod 级，也可以设在容器级。如果两级都定义了同一项设置，容器级设置会[覆盖 pod 级设置](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/#set-the-security-context-for-a-container)。

前面我们已经为了禁止以 root 运行而在 pod 级设了 `securityContext`，又为了丢掉全部 capabilities 在容器级设了 `securityContext`，所以这条违规已经顺带修掉了。

参见 `pod-compliant.yaml` 的[第 8-9 行](https://gist.github.com/becki-at-luminal/3cd094095fed29d81264817d7a97bd60#file-pod-compliant-yaml-L8-L9)与[第 15-17 行](https://gist.github.com/becki-at-luminal/3cd094095fed29d81264817d7a97bd60#file-pod-compliant-yaml-L15-L17)。

六条违规与五处改动之间的对应关系如下图所示——注意 capabilities 那条是「两条规则、一个修法」，而 security context 那条是被前两处改动**顺带**满足的。

{{< figure src="/images/posts/cncf/198-securing-a-kubernetes-pod-with-regula-and-open-policy-agent/01-violation-map.svg"
    caption="6 条 Regula 违规到 5 处 manifest 改动的映射：drop ALL 同时覆盖 NET_RAW 与默认 capabilities，两处 securityContext 又共同满足 5.7.3。" >}}

## 再跑一次 Regula

6 条违规都修完了，来看看 Regula 对加固后的 Pod 怎么说。下面是更新后的 manifest，我们已经顺手给你备好了——[pod-compliant.yaml](https://gist.github.com/becki-at-luminal/3cd094095fed29d81264817d7a97bd60#file-pod-compliant-yaml)：

```
apiVersion: v1
kind: Pod
metadata:
  name: hello
  annotations:
    seccomp.security.alpha.kubernetes.io/pod: "runtime/default" 
spec:
  securityContext:
    runAsUser: 1001
  automountServiceAccountToken: false
  containers:
    - name: hello
      image: busybox
      command: ['sh', '-c', 'echo "Hello, Kubernetes!" && sleep 3600']
      securityContext:
        capabilities:
          drop: ["ALL"]
```

如果你一路都在改 `pod.yaml`，跑之前那条命令：

`regula run pod.yaml --format compact`

如果你没改 `pod.yaml`（完全理解！），那就对加固后的 manifest 跑：

`regula run pod-compliant.yaml --format compact`

输出是这样的：

`No problems found. Nailed it.`

哒哒——Regula 在不安全 Pod 上找出的问题，我们全部修完了。干得漂亮！

## 接下来

现在你已经学会用 Regula 加固 Kubernetes manifest，可以接着读一些[Kubernetes 安全最佳实践](https://kubernetes.io/docs/tasks/administer-cluster/securing-a-cluster/)。

想深入了解 Regula，去 [regula.dev](https://regula.dev/)。那里有全部 [Kubernetes 规则](https://regula.dev/rules.html#kubernetes)的清单，也能学到如何[豁免某条规则结果](https://regula.dev/configuration.html#waiving-rule-results)，或者在规则与你的组织无关时[整体禁用某条规则](https://regula.dev/configuration.html#disabling-rules)。

另外，Fugue 能让你把同一套策略同时施加到基础设施即代码和运行时资源上，从而覆盖整个开发生命周期。想了解更多，看 [Fugue Platform](https://www.fugue.co/fugue-platform)，看它如何帮你在云上跑得更快——又不越界。

---

## 总结

- **「看起来没问题」是最危险的信号。** 六行 YAML 的 hello-world Pod 踩了 6 条 CIS 控制项，全部是 Medium，但它们不会让 Pod 启动失败，也不会让任何测试报错——只有静态策略扫描能发现。
- **修法与规则不是一对一。** `drop: ["ALL"]` 一次顶两条（5.2.7 与 5.2.9），而 `runAsUser` + `drop` 两处 `securityContext` 又顺带满足了 5.7.3。按规则逐条改会做出冗余配置，按「安全语义」成组改才对。
- **CIS 文档也会过时。** v1.6.1 仍要求 `docker/default` seccomp profile，而它在 Kubernetes 1.11 就被弃用；照抄基准文本会写下无效注解。这类地方必须以 Kubernetes 自身文档为准。
- **`runAsUser` 不是写了就生效。** 用户 ID 必须在镜像里真实存在，通常要在 Dockerfile 里 useradd 后用 `USER` 指令指定；写一个镜像里不存在的 1001，容器可能直接起不来或落到意外的权限上。
- **适用边界：** 这是开发期的 manifest 静态检查，不替代运行时的准入控制。要防止绕过流水线直接 `kubectl apply`，需要在集群侧再挂一层策略（例如 OPA Gatekeeper、Kyverno）。
- 一句话：把 Pod 安全基线当成 lint 规则跑进 CI，比事后在集群里补丁便宜得多。
