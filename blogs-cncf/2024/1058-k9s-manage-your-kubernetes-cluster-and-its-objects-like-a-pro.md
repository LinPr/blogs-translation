# k9s：像专业人士一样管理你的 Kubernetes 集群及其对象

> 原文标题：k9s – manage your Kubernetes cluster and it's objects like a pro!
> 原文链接：https://www.cncf.io/blog/2024/12/06/k9s-manage-your-kubernetes-cluster-and-its-objects-like-a-pro/
> 发布日期：2024-12-06
> 原文作者：Sunny Bhambhani

---

## 核心要点

- k9s 是一个**终端界面（TUI）**的 Kubernetes 管理工具，用单个可执行文件就能遍历、监视、操作集群里的所有对象，包括 CRD。
- 导航逻辑接近 `vi` / `vim`：按 `:` 输入对象名（支持 `deploy`、`svc` 这类缩写），按 `0` 一次看到所有命名空间的 Pod。
- 高频操作全部收敛成单键：`ctrl+d` 删除、`s` 进容器 shell、`d` describe、`y` 看 YAML、`l` 看日志、`shift+f` 端口转发、`f` 查看已有端口转发、`z` 清理 Completed/Error 状态的 Pod。
- `xray` 用树状结构呈现对象之间的关联，`pulses` 提供集群健康看板（GREEN/HEALTHY、YELLOW/UNHEALTHY）。
- `pulses` 依赖 **metrics-server**：没装的时候看板只会显示空白，这是本文作者踩过的坑，也是上手时最常见的“为什么它不工作”。
- 安装极简：从 GitHub Release 下 `.deb`，`sudo apt install ./k9s_linux_amd64.deb`，二进制落在 `/usr/bin/k9s`（示例版本 v0.32.7）。

## 导读

k9s 不是又一个 kubectl 包装器，它把“看一眼集群现在什么状态、然后顺手做点什么”这个循环压缩到了几次按键里。这篇文章是一份典型的上手实录：先给特性清单，再走一遍安装，然后用一连串具体按键演示日常操作——看 Pod、进 shell、翻日志、端口转发、清理已完成的 Pod——最后落到 xray 与 pulses 两个进阶视图。它值得读的地方在于按键密度：如果你每天要 `kubectl get` 十几次，这篇文章能让其中大部分变成一次按键。注意 pulses 那一段，作者明确写了 metrics-server 不装就没有数据，这是新手最常卡住的地方。

---

**引言**  
k9s 是一个基于终端的 GUI，用来管理任意 Kubernetes（k8s）集群。用这一个工具，我们就能管理、遍历、监视我们所有的 Kubernetes 对象。

关于 k9s 的更多信息可以在这里找到：<https://k9scli.io/>

我们会稍微深入 k9s 一下，看看它如何在日常工作中帮到我们、如何上手等等。

**特性**  
在进入“它如何帮到我们、能为我们做什么”的示例之前，先看看它的一些特性。它的特性非常多，但我们只聚焦那些在日常活动中能帮到我们的：

- 以“直升机视角”展示所有 Kubernetes 对象。
- 可以轻松地从一个命名空间切到另一个命名空间。
- 用 `pulses` 监视 / 观察 Kubernetes 对象的状态。
- 用 `xrays` 获得 `tree` 那样的结构，从而识别对象之间的关联关系。
- 直接从 CLI 管理对象：删除、编辑、重启这类操作只差一次按键。
- 有趣的是，用一次按键你就能拿到 Pod 的 shell 访问权限。
- 无需真的记住 Pod 名字就能查看任意 Pod 的日志——选中 Pod，日志只差一次按键。
- 清理所有处于 completed / error 状态的 Pod。
- ……还有很多。

下图示意 k9s 与集群的关系：

{{< figure src="/images/posts/cncf/1058-k9s-manage-your-kubernetes-cluster-and-its-objects-like-a-pro/01-k9s-path.svg"
    caption="k9s 是 apiserver 的一个交互式客户端：选定 context 后通过 watch 保持视图实时，你能看到什么、能做什么最终都由 RBAC 决定。" >}}

**安装**  

- 它的安装非常直接，几乎所有平台都有对应版本。
- 更多细节参考 <https://k9scli.io/topics/install/>。
- 我们会在 Ubuntu 上做这件事。

下载最新版本的 k9s 二进制包，如有需要你可以用同样的 URL / 版本，或者获取最新发布的版本并相应地更新下面的 URL。

最新版本请参考：<https://github.com/derailed/k9s/releases>

```
$ wget https://github.com/derailed/k9s/releases/download/v0.32.7/k9s_linux_amd64.deb
```

用 apt 包管理器安装它。

```
$ sudo apt install ./k9s_linux_amd64.deb
```

完成后，k9s 二进制会被安装在这里：`/usr/bin/k9s`。

**操作指南**  

**启动 k9s**

```
$ k9s
```

k9s 启动后，你会看到一个漂亮的界面，上面有很多选项。

[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2F87t67zev3sc44poetl0g.png)

- 按 `0` 查看所有命名空间中的所有 Pod。

**在 Kubernetes 对象之间导航**  
导航非常简单，多少有点像 `vi` 或 `vim`。

- 例如，如果你想查看 deployments，就按 `:`，光标会跳到一处文本输入区，你可以在那里输入感兴趣的对象，比如本例中的 deployments。
- 短形式也同样被接受，例如 deployment 可以写 `deploy`，service 可以写 `svc`，等等。
- 它同样支持 CRD 🙂

[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2Fsbafx2ouy13s02h1a1zk.png)

**Pod 管理**  

- 按 `:` 并输入 pods，它会显示所选命名空间中的所有 Pod；如果你想看**所有命名空间的 Pod，就按 `0`**。

[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2Fs4qdyvbrg2v0k51jdi4i.png)

- 有些时候我们得**即时删除 Pod**。选中 Pod 按 `ctrl+d`，就搞定了。

[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2Fgz8qqw4ls8bsslxrcz63.png)

- 有些时候你**需要登录到某个 Pod**。选中 Pod 按 `s`，就搞定了。想退出的话，按 `ctrl+d` 或输入 `exit`。

[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2Fjougf9ja81y1tc8s63er.png)

- 想**看 Pod 的详情（describe）**，按 `d`。

[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2Fq550ybix1w77jlgfkfdg.png)

- 想拿到 Kubernetes 对象的 YAML 输出，选中该对象按 `y`。

[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2Fntqmcug89ovtm58559wi.png)

- 想看某个 Pod 的日志，选中该 Pod 按 `l`。

[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2Fkdlnbgnqx5sb8wr6k4ox.png)

- 你甚至可以在同一个界面里做端口转发，是不是很酷 :) 只需按 `shift+f`；如果你想看当前是否已存在端口转发，按 `f`。

[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2Frvbhsdcrysrq0qizkwqt.png)
[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2Fy0m6jq8ee7ql4d4l0i61.png)

- 清理 / 打扫 Pod：例如在下面的截图中可以看到有 2 个 Pod 处于 `Completed` 状态，我们想清理它们。

[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2Ftu6dfjbfo1hcuclqqwrn.png)

只需按 `z`，系统会问你“确定吗”，输入 “Yes Please!”，就完成了。

[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2Fnox4xwih44tw3zq3yxrx.png)

**XRAY**  
Xray 能很好地展示 k8s 对象之间的关联细节，它基本上提供的是一种 `tree` 状结构。

[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2Fl4djaywt649akums1i4z.png)

**Pulses**  
Pulses 提供了一个很棒的仪表盘，用来查看集群里究竟在发生什么、都有哪些对象、对象的健康状况等等。

注意：请确保集群里已安装并运行 metrics-server，否则你看不到正确的结果。在笔者的环境里它没装，所以只显示空白结果。

[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2Fs8wcch0wl97dbwqa6c91.png)

安装 metrics-server 之后再启动 `pulses`，它就会显示一个很棒的仪表盘。

[](https://media2.dev.to/dynamic/image/width=800%2Cheight=%2Cfit=scale-down%2Cgravity=auto%2Cformat=auto/https%3A%2F%2Fdev-to-uploads.s3.amazonaws.com%2Fuploads%2Farticles%2F1cx0wkk46i3s38kgs1o8.png)

- 它最棒的地方在于能显示集群的当前状态。
- 它甚至能显示哪些对象是健康的、哪些是不健康的。
- 图例：GREEN/HEALTHY 与 YELLOW/UNHEALTHY。

> 💡 **译注**：为什么这类 TUI 工具在 Kubernetes 场景里特别有价值？因为 Kubernetes 的日常操作是“先看再改”的短循环——看一眼 Pod 状态、翻一下日志、顺手重启一个 Deployment。每一次循环里，`kubectl` 命令的输入成本都远大于决策成本，而 k9s 把输入成本压到接近零，等于把这个循环的摩擦去掉了。它不改变你能做什么，只改变你愿意多频繁地去看。

参考：

- <https://k9scli.io/>
- <https://github.com/derailed/k9s>

欢迎补充你的想法，学习愉快 🙂

---

## 总结

- **k9s 的收益来自按键密度，而不是功能数量。** 它做的事 kubectl 都能做，但把“选对象 → 看详情 → 进容器 → 看日志”这条链路从多条命令压到几个单键，收益在重复操作上累积。
- **它是一个纯客户端，权限边界不变。** 你能在 k9s 里看到的对象、能执行的操作，仍然完全由 kubeconfig 里的身份和 RBAC 决定；不要把它当成绕开权限的旁路。
- **`:` 加缩写是最值得先练的习惯。** 支持 `deploy`、`svc` 这类短形式，也支持 CRD，等于把 kubectl 的 `get` 补全成了交互式跳转。
- **`xray` 与 `pulses` 是两种不同的“理解集群”视角。** 前者回答“这个对象和谁有关系”（树状关联），后者回答“整个集群现在健不健康”（状态看板），用途不要混。
- **pulses 空白基本等于 metrics-server 没装。** 这是文中作者亲历的坑，也是新环境里最常见的“功能不可用”原因，装好 metrics-server 即可恢复。
- 一句话：k9s 用 TUI 把 kubectl 的查询-操作循环变成了肌肉记忆，代价是必须先配好 kubeconfig 与 metrics-server 这两项前置条件。
