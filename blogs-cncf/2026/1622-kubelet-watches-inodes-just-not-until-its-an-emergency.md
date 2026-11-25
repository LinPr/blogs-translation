# Kubelet 会看 inode，只是要等到火烧眉毛才看

> 原文标题：Kubelet watches inodes. Just not until it’s an emergency.
> 原文链接：https://www.cncf.io/blog/2026/10/05/kubelet-watches-inodes-just-not-until-its-an-emergency/
> 发布日期：2026-10-05
> 原文作者：Onkar Raghunath Shelke（SRE）

---

## 核心要点

- kubelet 默认的 5 个硬驱逐信号里，`nodefs.inodesFree` 和 `imagefs.inodesFree` 都只设在**剩 5%**（即已用 95%），这是唯一的 inode 干预点，而它靠驱逐 Pod 生效。
- image GC 只看字节：85% 触发、80% 停止，从不看文件数——所以「文件多、字节少」的负载没有任何提前干预。
- ext4 的 inode 数量在 `mkfs` 时定死（默认 `-i 16384`，即每 16 KiB 一个 inode），**此后永不改变**；全用 1 字节小文件填充时，磁盘用到 25% 就会耗尽 inode（若按 `-i 8192` 则是 50%）。
- 复现实验：64 MiB 镜像、4000 个 1 字节文件 → inode 已用 97.9%，块只用了 32.6%；加到 4200 个文件，`mkfs.ext4` 直接报 `Could not allocate inode`。
- 事故根因是镜像而非集群：单阶段构建把 `node_modules` 打进产物，其中 `@mui/icons-material` 单个目录就有 21,553 个文件，整镜像超 4 万文件；overlayfs snapshotter 对每个不同 digest 的层都独立解包，不共享。
- 修复分两头：多阶段 Dockerfile 把 4 万文件降到几十个；监控上补一条 80% 的平坦阈值（配 `for: 30m`），因为上游的 `NodeFilesystemFilesFillingUp` 基于 `predict_linear`，增长一旦停滞就会沉默。

## 导读

一次 NodeFilesystemFilesFillingUp 告警，磁盘用了 83%、inode 用了 67%，看起来磁盘才是更危险的那个——但告警恰恰来自 inode。这篇文章解释了这个反直觉现象：告警是基于 `predict_linear` 的**趋势**告警，敲的是斜率而不是水位；而 kubelet 里唯一会干预 inode 的机制是硬驱逐。作者从 kubelet 的默认阈值讲到 ext4 的 inode 分配算术，再把镜头拉回真实节点，一路追到 containerd 的 snapshot 目录，最后落在镜像构建方式上。文中所有实验都能在两秒内本地复现，不需要 root。

---

某台工作节点报出 `NodeFilesystemFilesFillingUp` 告警，按趋势它快要耗尽 inode 了。你先去看磁盘，因为所有人第一反应都是看磁盘：用了 83%，103G 已用、22G 可用。然后你再看 inode：用了 67%，11M 已用、5.3M 可用。

磁盘是两者中更满的那个，而报警的是 inode 表。这并不矛盾。`NodeFilesystemFilesFillingUp` 是基于 `predict_linear` 的轨迹型告警，它盯的是斜率不是水位。67% 本身没有问题，有问题的是它涨得多快，以及一个事实：kubelet 里唯一会出手干预的机制，恰恰是驱逐 Pod 的那个。

先说明两点。我已经没有那套集群的访问权限了，所以贴不出原始的 `df`、`du`、`tune2fs` 输出。凡是数字来自事故记录的我会说明，凡是我用算术反推的我会把算式写出来。后面那些 ext4 演示，你两秒钟就能自己跑一遍。

如果你想边读边对比自己的节点：

`df -h / && df -i /`

## kubelet 到底盯什么

kubelet 防止镜像撑爆节点的手段是镜像垃圾回收（image GC）。一旦镜像文件系统超过 `imageGCHighThresholdPercent`（默认 85），它就按从旧到新的顺序删除未使用的镜像，直到用量降到 `imageGCLowThresholdPercent`（默认 80）。

这两个都是**字节**的百分比。image GC 从不看文件数。

不过 kubelet 对 inode 并非完全无感，这一点值得说准确，因为这个细节会改变结论。在 Linux 上，默认的硬驱逐信号集有五个（`pkg/kubelet/eviction/defaults_linux.go`，这里引用的是 tag `v1.37.0`）：

```go
var DefaultEvictionHard = map[string]string{
	"memory.available":   "100Mi",
	"nodefs.available":   "10%",
	"nodefs.inodesFree":  "5%",
	"imagefs.available":  "15%",
	"imagefs.inodesFree": "5%",
}
```

两个文件系统都有 inode 阈值，都在剩 5%。这是一个 Linux 专属文件。它旁边那两个更短：`defaults_windows.go` 和 `defaults_others.go` 各只有三个信号，`memory.available`、`nodefs.available`、`imagefs.available`，完全没有 inode 阈值。在 Linux 上，覆盖是有的。请对照你实际运行的版本核实，因为这些文件确实会变。

所以 kubelet 会对 inode 出手。问题是什么时候。剩 5% 意味着已用 95%，而这是硬驱逐的底线：到了这个点，kubelet 会回收能回收的，并开始驱逐 Pod 来保住节点。而那个在一切着火之前悄悄在后台运行的机制——镜像垃圾回收——在 85% 触发、80% 停止，而这两个都是字节。

数一数盯每种资源的机制数量。字节有两个：85% 的后台 image GC，加 nodefs 剩 10% 或 imagefs 剩 15% 的硬驱逐。inode 只有一个，而且就是驱逐底线。**inode 没有任何提前触发点**，所以当你 inode 紧张时，第一件会发生的事，同时也是最能造成破坏的那件事。

{{< figure src="/images/posts/cncf/1622-kubelet-watches-inodes-just-not-until-its-an-emergency/01-two-mechanisms.svg"
    caption="同一块盘上，kubelet 用两套完全不同的计量方式：字节有后台 GC 兜底、留了提前量，inode 只有硬驱逐这一道底线。" >}}

## 为什么小文件会撞上磁盘撞不到的那堵墙

先问一个问题再看数字。把文件系统塞满 1 字节的文件，到你耗尽 inode 的时候，磁盘用了百分之多少？猜一下。

ext4 在创建文件系统时就决定了 inode 数量，这个数字之后永不改变。它来自 `inode_ratio`：每 N 字节容量一个 inode。发行版自带的 `/etc/mke2fs.conf` 用的是 16384。而任何非空文件至少占一个 4 KiB 块，不管它多小。

在一个临时镜像文件上就能看到这个比例，不需要 root：

```console
$ truncate -s 1G img && mkfs.ext4 -q -F -i 16384 img
$ tune2fs -l img | grep -E '^(Inode count|Block count|Block size):'
Inode count:              65536
Block count:              262144
Block size:               4096
```

262,144 块 × 4,096 字节 ÷ 16,384 = 65,536 个 inode。如果每个文件占一个块，那么 65,536 个 inode 在 256 MiB 之后就用完了。那是磁盘的 25%。如果你猜得更高——大多数人都会猜高。

> 💡 **译注**：为什么这条算术这么重要？因为「磁盘还剩 75%」在人类直觉里等于「很安全」，而在 inode 视角下已经等于「没有余量」。kubelet 的每一道阈值都是百分比，而百分比的分母是字节。当负载的「文件数 / 字节数」比值远高于文件系统的 `inode_ratio` 时，字节阈值就天然失效——阈值没变，只是它度量的东西和你要保护的东西不是同一个。

### 看着它失败

你不必信任这套算术。`mkfs.ext4 -d` 可以直接从一个目录构建文件系统，所以你能在不挂载、不需要 root 的情况下把一堆小文件塞进镜像：

```bash
mkdir files
for i in $(seq 1 4000); do printf x > files/f$i; done
truncate -s 64M img
mkfs.ext4 -q -F -i 16384 -d files img
dumpe2fs -h img 2>/dev/null | grep -E '^(Inode count|Free inodes|Block count|Free blocks):'
```

```
Inode count:              4096
Block count:              16384
Free blocks:              11040
Free inodes:              84
```

inode 用了 97.9%，块只用了 32.6%。而文件本身只贡献了这 32.6 个点里的 24.4 个：4000 个文件各占一个 4 KiB 块，共 15.6 MiB，15.6 MiB 占 64 MiB 的 24.4%。余下的 8.2 个点是日志和文件系统元数据。

再加 200 个文件，就彻底不是理论问题了：

```console
$ for i in $(seq 4001 4200); do printf x > files/f$i; done
$ truncate -s 64M img2 && mkfs.ext4 -q -F -i 16384 -d files img2
mkfs.ext4: Could not allocate inode in ext2 filesystem while populating file system
```

是的，它写的是 ext2。那是底层库的错误字符串，不是笔误。刚才那个成功的镜像还剩 84 个 inode，块却还剩三分之二。大约在第 4085 个文件附近，inode 耗尽，从此空闲块多不多都不重要了。在 e2fsprogs 1.47.2 上，整个序列跑完不到两秒。

## 反推节点的 mkfs 参数

回到真实节点。这部分是算术而不是抓包，因为我没法在那套集群上重跑任何东西。

11M 已用加 5.3M 空闲，大约是 1630 万个 inode。文件系统大致 124–133 GiB——从 103G 已用加 22G 可用推算，并考虑 ext4 的保留块。按默认的每 inode 16,384 字节，这个大小的文件系统只能拿到 810–870 万个 inode。而这台已经有 1100 万个 in use，比默认比例能分配的上限还多。所以它格式化时用的不是 16384。

用容量除以 inode 数，得到大约每 inode 7,500–9,000 字节，与 8192 吻合。按这个比例，「全小文件」场景在磁盘用到 50% 时就会耗尽 inode，而不是 25%。我无法直接确认，但算术把它约束在 8192 左右，而在你自己的节点上，对根设备跑一条 `tune2fs -l` 就能确定。

真实节点从来不会全是小文件。层里的 blob 和日志都很大，这也是为什么这台机器磁盘数字更高。但 image GC 在等 85%，而文件数按自己的节奏往上涨，kubelet 里没有任何东西会把两者放一起比较。

> 💡 **译注**：这里有个容易误判的地方——很多人在设计容量规划时只看「我最能扛多少 GB 数据」，但镜像层的膨胀方式是「同一份依赖树 × 保留的镜像版本数」。前者是线性增长，后者是乘法：镜像从 4 万文件涨到 5 万、同时节点上多留一个版本，inode 占用就是 10 万级的跳变，而不是缓慢爬坡。

## 找出那几百万个文件

知道 inode 在流失，并不告诉你它们去了哪里。这条命令可以：

`du --inodes -xS /var | sort -rh | head -n 20`

两个参数都很关键。`-x` 让 `du` 停在文件系统边界上，不会跑进 kubelet 在 `/var/lib/kubelet/pods` 下挂的 tmpfs 和 volume 里。`-S` 让每个目录单独计数，而不是把子目录汇总进来。不加 `-S`，`/var`、`/var/lib` 以及每一层父目录都会排到列表顶上，压过你真正在找的那个目录。

在这台节点上，榜首不是日志，也不是 Pod volume。是 containerd 的 snapshot 存储：`/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots/`，里面每个带编号的目录对应一个解包出来的镜像层。其中好几个 snapshot 里有同一个路径：`app/node_modules/@mui/icons-material`，每个 21,553 个文件。

那只是**一个镜像里的一个包目录**。整个镜像带了 4 万多个文件：光这个图标包就占了超过一半，剩下的来自依赖树的其它部分、应用源码和构建产物，全都打包在同一个镜像里。把 4 万乘以节点上还留着的每个版本，几百万 inode 就一点也不神秘了。

是**每个 snapshot** 21,553 个，不是所有 snapshot 加起来。containerd 的 content store 会按 digest 对压缩层去重，但 overlayfs snapshotter 把每个不同的层解包到自己的目录，彼此之间什么都不共享。两次构建如果往 digest 不同的层里放了内容完全相同的 `node_modules`，磁盘上就会留下两份完整的副本。

`node_modules` 是最著名的惯犯，但不是唯一的。任何打包了充满小文件的依赖树的镜像都是同样的行为——Python 的 virtualenv、vendored 的 PHP 包，或者一大堆 Ruby gem，都一样。

{{< figure src="/images/posts/cncf/1622-kubelet-watches-inodes-just-not-until-its-an-emergency/02-snapshot-duplication.svg"
    caption="文件数被逐级放大：单阶段构建把依赖树打进镜像，每个 digest 不同的层又在每个节点上独立解包成一份 snapshot，彼此不共享。" >}}

## 问题在镜像，不在集群

集群上没有任何东西配错。kubelet、containerd 和节点镜像全跑在默认配置上。

镜像用的是单阶段构建，所以构建需要的一切都进了最终交付物：源码、构建产物，以及全部 `node_modules`，包括开发依赖——因为 `npm install` 默认会把它们拉进来。这样的单阶段构建通常长这样：

```dockerfile
FROM node:20
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build
```

现在盯住那行 `COPY . .`，问一句：仓库里有 `.dockerignore` 吗？如果 `node_modules` 没被排除，`COPY . .` 就会把它再复制一份，塞进一个每次提交都会变的层里。这是把 snapshot 数量翻倍最快的方式，而且很容易漏掉，因为构建照样成功。

即使有 `.dockerignore`，一个没有热层缓存的 CI pipeline 每次都会重跑 `npm install`。即使 `package.json` 没变，这也会产生新的层 digest，因为层里的文件带着新的时间戳。每个新 digest 都会在拉取它的每台节点上变成一个新增的 snapshot。containerd 会保留这些 snapshot 直到镜像被删除，而 kubelet 只在 image GC 运行时才删除未使用的镜像——这又把你带回了那个 85% 的字节阈值。

它一直没被发现，因为大多数人盯的那个数字——磁盘用量——从来没越过线。

## 修掉它

第一个修复在构建里：多阶段 Dockerfile。一个阶段装依赖并构建，最终镜像只是一个瘦 web 服务器，只接收编译产物。

```dockerfile
FROM node:20 AS build
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/build /usr/share/nginx/html
```

这应该能把部署镜像从 4 万多个文件降到编译产物加基础镜像——对一个 React 构建来说，通常是几十个文件而不是几万个。我没有把两个镜像并排测过，所以请把它当作「预期形态」而不是 benchmark。如果你想验证，对每个镜像跑一次 `docker run --rm <image> find / -xdev -type f | wc -l`，就能拿到真实的前后对比。

> 💡 **译注**：注意这里改的不是「删代码」而是「换层次」——多阶段构建让最终镜像不再包含 `node_modules`、源码和构建工具。同一件事在字节维度上可能只省几 MB，在 inode 维度上却可能省下 99% 的条目。这就是为什么用「镜像大小」做验收指标会漏掉这类问题。

第二个修复是监控，这里该给上游记一功：告警本身干对了活。`NodeFilesystemFilesFillingUp` 随 `node_exporter` 的 mixin 一起发布，正是它在 67% 时抓住了这次问题。但它毕竟是预测，而预测在增长停顿一段时间后就会沉默。我会在旁边加一条平坦阈值，触发点要远早于 kubelet 的 95% 驱逐线：

```promql
1 - node_filesystem_files_free{mountpoint="/"}
  / node_filesystem_files{mountpoint="/"}
  > 0.80
```

给它配 `for: 30m`，这样滚动发布期间一波镜像拉取不会把谁叫起来。80% 这条线是拍脑袋定的，挑一个能让你在 95% 之前还来得及动作的值即可。你在上游找不到任何类似的东西绑在 image GC 上，而这个区别值得记住：image GC 的阈值是字节的百分比，kubelet 确实有的 inode 阈值属于驱逐。它们是两套独立的机制，只有一套会提前运行。

如果你用 Prometheus，这一条值得放上仪表盘。它按节点把 inode 使用率减去磁盘使用率，所以排在前面的任何节点都在以比字节更快的速度消耗 inode——而那些正是字节阈值会辜负你的节点：

```promql
sort_desc(
  (1 - node_filesystem_files_free{mountpoint="/"} / node_filesystem_files{mountpoint="/"})
  -
  (1 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"})
)
```

如果你的 `node_exporter` 用别的方式上报根文件系统，调整 `mountpoint` 标签即可。

两个修复都不会处理节点上已经存在的东西。旧 snapshot 会一直留到对应镜像被删除。`crictl rmi --prune` 会删掉所有当前没有容器在用的镜像，那些镜像下次被需要时会重新拉取。你也会看到有人建议在这类清理里用 `crictl rm --all`。它会清掉所有已停止的容器，并把最近重启过的任何东西的 `kubectl logs --previous` 一并带走。紧急情况下可以，我不会把它放进 cron。

如果这篇你只记一件事：**kubelet 的后台清理是按字节跑的，所以一个「文件多、字节少」的负载得不到任何提前干预**。最终确实会有东西触发，在 inode 剩 5% 时，而它的触发方式就是驱逐 Pod。那是紧急刹车，不是修复。

## 五分钟检查你自己的集群

**第一步。** 跑上面那条集群级查询，看任何为正的值。

**第二步。** 在最糟的节点上，找出占文件最多的目录：

`du --inodes -xS /var/lib/containerd | sort -rh | head -n 20`

**第三步。** 如果 `node_modules` 出现在 snapshot 存储下面，列出那台节点上的镜像：

`crictl images`

然后去看这些镜像是怎么构建的。

## 复现它

**inode 比例。** 不需要 root。

```bash
truncate -s 1G img16 && mkfs.ext4 -q -F -i 16384 img16
truncate -s 1G img8  && mkfs.ext4 -q -F -i 8192  img8
tune2fs -l img16 | grep -E '^(Inode count|Block count):'
tune2fs -l img8  | grep -E '^(Inode count|Block count):'
```

你会得到 65,536 和 131,072 个 inode，块数都是 262,144。

**磁盘还大把空闲时耗尽 inode。** 不需要 root。

```bash
mkdir files && for i in $(seq 1 4200); do printf x > files/f$i; done
truncate -s 64M img && mkfs.ext4 -q -F -i 16384 -d files img
```

这会以 `Could not allocate inode` 失败。把循环降到 4000 个文件，它就成功，剩 84 个空闲 inode 和三分之二的空闲块。

**节点上的 snapshot 复制。** 你需要一个 registry 和一个能部署的集群。

```bash
docker build --no-cache -t <registry>/app:v1 .
docker build --no-cache -t <registry>/app:v2 .
docker push <registry>/app:v1 && docker push <registry>/app:v2
# deploy v1, then v2, onto the same node, then on that node:
sudo du --inodes -xS /var/lib/containerd | sort -rh | head -n 20
```

你应该会看到两个 `node_modules/@mui/icons-material` 目录，文件数相同，位于两个不同的 snapshot ID 之下。

---

## 总结

- **两套计量方式，只有一套有提前量**：字节侧有 image GC（85%/80%）和硬驱逐（10%/15%）双重覆盖，inode 侧只有 95% 处的硬驱逐一条线，且它的执行手段就是驱逐 Pod。
- **inode 数量是格式化时定死的**：`-i 16384` 还是 `-i 8192` 直接决定「全小文件时磁盘用 25% 还是 50% 就崩」，事后无法调整，只能重建文件系统。
- **趋势告警会误导排查方向**：`NodeFilesystemFilesFillingUp` 看斜率不看水位，所以「磁盘 83% > inode 67%」而报的却是 inode，是正常现象而非误报。
- **根因通常在建镜像的那一步**：单阶段构建 + 缺少 `.dockerignore` + CI 无热缓存，三者叠加会让同一个依赖树在每个节点上被复制多份。
- **监控要补平坦阈值**：80% 配 `for: 30m` 是作者的判断值，目的只是给自己留出在 95% 之前动作的窗口；`image GC` 的阈值不能替代它，因为度量对象不同。
- **一句话**：只要你的负载「文件比字节多」，kubelet 的默认行为就是不管，直到它开始杀 Pod。
