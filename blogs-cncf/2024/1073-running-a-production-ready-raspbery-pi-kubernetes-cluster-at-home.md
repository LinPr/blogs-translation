# 在家跑一套生产可用的 Raspberry Pi Kubernetes 集群

> 原文标题：Running a production-ready Raspbery Pi Kubernetes cluster at home
> 原文链接：https://www.cncf.io/blog/2024/12/27/running-a-production-ready-raspbery-pi-kubernetes-cluster-at-home/
> 发布日期：2024-12-27
> 原文作者：Gerald Venzl

---

## 核心要点

- 用 6 台闲置的 Raspberry Pi（Pi 4B 4GB / 4B 2GB / 4×Pi 3B+ 1GB）加一台 8 口千兆交换机，可以搭出 CNCF 认证的 K3s 集群，安装版本为 **v1.30.6+k3s1**。
- K3s 打成单个二进制、内存需求约为一半，且**允许把 `etcd` 换成外部数据源**——这是关键：etcd 写密集，SD 卡和 eMMC 扛不住这个 IO 负载。
- 官方 Raspberry Pi OS 镜像默认**没有开启 cgroup 的 memory 子系统**，必须在 `/boot/firmware/cmdline.txt` 追加 `cgroup_enable=memory` 并重启，否则 Kubernetes 起不来。
- 静态 IP 用 NetworkManager 的 `nmcli` 配置，控制面需要 `--datastore-endpoint` 指向外部 MariaDB，agent 节点用 `K3S_URL` + `K3S_TOKEN` 加入。
- `cgroup_enable=cpuset` 和 `cgroup_memory=1` 这两个老参数已经不再需要。
- 想从笔记本上用 `kubectl` 管集群，把 `/etc/rancher/k3s/k3s.yaml` 拷贝成 `~/.kube/config` 并改掉 `server` 字段即可。

## 导读

这是一篇纯操作的 homelab 指南：作者手边有几台被新机型替换下来的旧树莓派，与其让它们积灰，不如拼成一个能真正跑东西的 Kubernetes 集群。文章的价值不在「树莓派能跑 K8s」这个结论（早就有人做过），而在于把**真正会卡住你的几个坑**按顺序列清楚了：cgroup memory 没开、网卡 IP 会漂、etcd 会把 SD 卡写坏。每一步都给了可以直接照抄的命令和预期输出，包括失败时会看到的报错。如果你只想抄一份能用的配方，照着做即可；如果你想知道为什么这么配，文中的注释也交代了理由。

---

### 在本指南里，我会介绍如何用 K3s 运行一套生产可用的 Raspberry Pi Kubernetes 集群。

## 背景

如果你和我一样，手边大概躺着一堆（旧的）树莓派，因为它们被新机型替换而无所事事。那么，与其让它们积灰，为什么不搭一个自己的小 Kubernetes 集群、在上面部署点东西，或者干脆用它来学 Kubernetes 呢？

### 环境准备

#### 硬件

- 1 × Raspberry Pi Model 4 B，4 GB 内存
- 1 × Raspberry Pi Model 4 B，2 GB 内存
- 4 × Raspberry Pi Model 3 B+，1 GB 内存
- 1 × Netgear ProSafe 8 口千兆非网管交换机
- 1 × Corsair Flash Voyager GTX 256GB USB 3.1 Premium Flash Drive

注意：这套硬件是我手上现成的。它绝不是搭建你自己集群的推荐配置。如果你有更新、更强的树莓派型号，用它们大概率更好。

#### 软件

所有树莓派都运行 Raspberry Pi OS（带桌面）：

- 发布日期：2024 年 11 月 19 日
- 系统：64 位
- 内核版本：6.6
- Debian 版本：12（bookworm）

### 为什么选 K3s？

K3s 是一个轻量、经 CNCF 认证、完全合规的 Kubernetes 发行版。它以单个二进制交付，内存需求减半，支持其他数据存储，还有更多特性。正如[它的官网](https://docs.k3s.io/)所说，它：

> 非常适合：
>
> - 边缘
> - Homelab
> - 物联网（IoT）
> - 持续集成（CI）
> - 开发
> - 单板计算机（ARM）
> - 气隙环境
> - 嵌入式 K8s
> - 读一个 K8s 集群学博士不现实的情况
>
> – [K3s 文档](https://docs.k3s.io/)

K3s 用在树莓派上还有一个优势：它允许使用 `etcd` 之外的数据存储。这很关键，因为正如[官网所说](https://docs.k3s.io/installation/requirements#disks)，`etcd` 是写密集的，而 SD 卡通常扛不住这样的 IO 负载：

> > K3s 的性能取决于数据库的性能。为确保最佳速度，我们建议尽可能使用 SSD。
> >
> > 如果在 Raspberry Pi 或其他 ARM 设备上部署 K3s，建议使用外接 SSD。etcd 是写密集的；SD 卡和 eMMC 无法承受该 IO 负载。
> >
> > – [K3s 文档 – Requirements -> Hardware -> Disks](https://docs.k3s.io/installation/requirements#disks)

在我的场景里，我用的是一个跑在 [Corsair Flash Voyager GTX 256GB USB 3.1 Premium Flash Drive](https://www.corsair.com/us/en/p/data-storage/cmfvygtx3c-256gb/flash-voyager-gtx-usb-3-1-256gb-premium-flash-drive-cmfvygtx3c-256gb) 上的外部 MariaDB 数据库。作为对比，[SanDisk 256GB Extreme microSDXC UHS-I](https://www.amazon.com/SanDisk-Extreme-microSDXC-Memory-Adapter/dp/B09X7CRKRZ/ref=sr_1_1) 卡提供 130MB/s 写、190MB/s 读，而 Voyager GTX USB 3.1 的读写都是 440MB/s。不过它的价格是 microSD 卡的 2.5 倍。

> 💡 **译注**：这里换掉 `etcd` 不是为了性能，而是为了**寿命**。树莓派的根文件系统通常在一张 microSD 卡上，而 etcd 的 Raft 日志会持续小批量随机写，这种写模式正是消费级 SD 卡和 eMMC 最不擅长的——控制器没有磨损均衡，写放大又高，几个月就可能出现只读或坏块。把数据存储挪到 USB SSD 上，等于把「写坏就换一张卡」变成「写坏就换一个盘」，同时顺带解决了单点故障之外的 IO 瓶颈。

## 安装

### cgroups

Kubernetes 需要 Linux 内核的 `cgroups`（control groups）特性。可惜在最新的 Raspberry Pi OS 镜像里，这个特性的 memory 子系统默认没有启用。要确认是否启用，可以执行 `cat /proc/cgroups`，看 `memory` 那一行的 `enabled` 列是不是 `1`：

```
gvenzl@gvenzl-rbp-0:~ $ cat /proc/cgroups
#subsys_name    hierarchy    num_cgroups    enabled
cpuset                  0             58          1
cpu                     0             58          1
cpuacct                 0             58          1
blkio                   0             58          1
memory                  0             58          0
devices                 0             58          1
freezer                 0             58          1
net_cls                 0             58          1
perf_event              0             58          1
net_prio                0             58          1
pids                    0             58          1
```

如果你看到的是像上面输出里的 `0`，就需要启用 memory 子系统。做法是在 `/boot/firmware/cmdline.txt` 里追加 `cgroup_enable=memory`，然后重启系统。最快的方式是这几条命令（**注意**：`sudo reboot` 会重启你的树莓派）：

```
sudo sh -c 'echo " cgroup_enable=memory" >> /boot/firmware/cmd
```

**注意：**`cgroup_enable=cpuset` 和 `cgroup_memory=1` 已经不再需要了。

系统起来之后，再检查一次 `memory` 子系统的条目，现在应该显示 `1`：

```
gvenzl@gvenzl-rbp-0:~ $ cat /proc/cgroups
#subsys_name    hierarchy    num_cgroups    enabled
cpuset                  0             94          1
cpu                     0             94          1
cpuacct                 0             94          1
blkio                   0             94          1
memory                  0             94          1
devices                 0             94          1
freezer                 0             94          1
net_cls                 0             94          1
perf_event              0             94          1
net_prio                0             94          1
pids                    0             94          1
```

**在继续之前，请在每一台树莓派上重复上述步骤。**

### 配置静态 IP 地址

静态 IP 让集群管理和节点间通信都变简单：设备总是拿到同一个地址，节点身份容易识别，也不会因为 IP 变化而中断通信。最新的 Raspberry Pi OS 带有新的 NetworkManager 及其命令行工具。需要交互式文本界面时用 `nmtui`（network manager text user interface）；需要写脚本时用 `nmcli`（network manager command line interface）来给树莓派分配静态 IP。你应该能在以太网设备 `eth0` 上找到一个已预配置的 `Wired connection 1`。可以用 `nmcli con show` 确认：

```
gvenzl@gvenzl-rbp-0:~ $ nmcli con show
NAME                UUID                                  TYPE      DEVICE
preconfigured       999a68d9-b3e1-4437-bf86-1c9a5f775159  wifi      wlan0
lo                  db18dd9c-94fe-4fac-8c66-d6ddc3406900  loopback  lo
Wired connection 1  68f30a89-ef57-3ee9-8238-9310f0829f21  ethernet  eth0
```

要把以太网连接改成静态 IP，用 `sudo nmcli con mod`。其中的 `NN` 代表你想给这台树莓派用的数字。在我的例子里，各节点分别是 `10`、`11`、`12`、`13`、`14`、`15`：

```
sudo nmcli c mod "Wired connection 1" ipv4.addresses "192.168.0.NN/24" ipv4.method manual
```

如果你还想设置网关（用于访问外网/互联网）和 DNS 条目（用于域名解析），可以用下面这些命令：

```
sudo nmcli con mod "Wired connection 1" ipv4.gateway 192.168.0.1
sudo nmcli con mod "Wired connection 1" ipv4.dns "192.168.0.1, 1.1.1.1, 8.8.8.8"
```

**注意：**在我的场景里，出网走 WiFi 连接。以太网连接纯粹用于集群内部通信。

**在继续之前，请在每一台树莓派上重复上述步骤。**

### 安装 K3s

安装 K3s 最简单的方式是执行 `curl -sfL https://get.k3s.io | sh -`。但因为我用外部 MariaDB 数据库作为集群数据存储，情况略有不同：安装时不能走 `etcd`，而要连接到 MariaDB。这可以通过在安装时提供 `--datastore-endpoint` 参数或 `K3S_DATASTORE_ENDPOINT` 环境变量来实现。更多细节见 [K3s 文档中的 Cluster Datastore](https://docs.k3s.io/datastore?ext-db=MySQL+%2F+MariaDB)。

#### 为 Kubernetes 创建 MariaDB 数据库和用户

如果只给 `mysql://` 作为 datastore-endpoint，K3s 能够用 `root` 用户连接到 `/var/run/mysqld/mysqld.sock` 上的 MariaDB socket。这意味着数据库必须与控制面跑在同一台主机上，而且必须在 MariaDB 配置里为 `root` 启用 socket 连接。另一种做法是手动创建用户和数据库，我采用的就是这种。用户和数据库都叫 `kubernetes`。下面是需要的四条 SQL 语句：

```
CREATE DATABASE kubernetes;
CREATE USER 'kubernetes'@'<your IP address range>' IDENTIFIED BY '<your password>';
GRANT ALL PRIVILEGES ON kubernetes.* TO 'kubernetes'@'<your IP address range>';
FLUSH PRIVILEGES;
gvenzl@gvenzl-rbp-0:~ $ sudo mysql
Welcome to the MariaDB monitor.  Commands end with ; or \g.
Your MariaDB connection id is 36
Server version: 10.11.6-MariaDB-0+deb12u1 Debian 12
 
Copyright (c) 2000, 2018, Oracle, MariaDB Corporation Ab and others.
 
Type 'help;' or '\h' for help. Type '\c' to clear the current input statement.
 
MariaDB [(none)]> CREATE DATABASE kubernetes;
Query OK, 1 row affected (0.001 sec)
 
MariaDB [(none)]> CREATE USER 'kubernetes'@'192.168.10.%' IDENTIFIED BY '*********';
Query OK, 0 rows affected (0.005 sec)
 
MariaDB [(none)]> GRANT ALL PRIVILEGES ON kubernetes.* TO 'kubernetes'@'192.168.10.%';
Query OK, 0 rows affected (0.002 sec)
 
MariaDB [(none)]> FLUSH PRIVILEGES;
Query OK, 0 rows affected (0.002 sec)
 
MariaDB [(none)]> exit;
Bye
gvenzl@gvenzl-rbp-0:~ $
```

#### 在作为控制面的树莓派上运行 K3s 安装脚本

要开始安装 K3s，需要在上面的安装脚本基础上稍作变化，加上 `--datastore-endpoint` 参数：

```
curl -sfL https://get.k3s.io | sh -s - --datastore-endpoint mysql://<username>:<password>@tcp(<hostname>:3306)/<database-name>
```

在我的场景里是这样：

```
curl -sfL https://get.k3s.io | sh -s - --datastore-endpoint "mysql://kubernetes:*******@tcp(192.168.10.10:3306)/kubernetes"
gvenzl@gvenzl-rbp-0:~ $ curl -sfL https://get.k3s.io | sh -s - --datastore-endpoint "mysql://kubernetes:*********@tcp(192.168.10.10:3306)/kubernetes"
[INFO]  Finding release for channel stable
[INFO]  Using v1.30.6+k3s1 as release
[INFO]  Downloading hash https://github.com/k3s-io/k3s/releases/download/v1.30.6+k3s1/sha256sum-arm64.txt
[INFO]  Downloading binary https://github.com/k3s-io/k3s/releases/download/v1.30.6+k3s1/k3s-arm64
[INFO]  Verifying binary download
[INFO]  Installing k3s to /usr/local/bin/k3s
[INFO]  Finding available k3s-selinux versions
sh: 416: [: k3s-selinux-1.6-1.el9.noarch.rpm: unexpected operator
[INFO]  Creating /usr/local/bin/kubectl symlink to k3s
[INFO]  Creating /usr/local/bin/crictl symlink to k3s
[INFO]  Creating /usr/local/bin/ctr symlink to k3s
[INFO]  Creating killall script /usr/local/bin/k3s-killall.sh
[INFO]  Creating uninstall script /usr/local/bin/k3s-uninstall.sh
[INFO]  env: Creating environment file /etc/systemd/system/k3s.service.env
[INFO]  systemd: Creating service file /etc/systemd/system/k3s.service
[INFO]  systemd: Enabling k3s unit
Created symlink /etc/systemd/system/multi-user.target.wants/k3s.service → /etc/systemd/system/k3s.service.
[INFO]  Host iptables-save/iptables-restore tools not found
[INFO]  Host ip6tables-save/ip6tables-restore tools not found
[INFO]  systemd: Starting k3s
gvenzl@gvenzl-rbp-0:~ $
```

脚本跑完之后，用 `sudo kubectl get nodes` 验证控制面：

```
gvenzl@gvenzl-rbp-0:~ $ sudo kubectl get nodes
NAME           STATUS   ROLES                  AGE     VERSION
gvenzl-rbp-0   Ready    control-plane,master   2m48s   v1.30.6+k3s1
```

#### 向集群添加节点

要把其他 Pi 加入集群，首先需要从 `/var/lib/rancher/k3s/server/token` 文件里取出集群 token，agent 安装时需要它。可以用下面的命令：

```
sudo cat /var/lib/rancher/k3s/server/token
```

拿到一个类似这样的 token：

```
gvenzl@gvenzl-rbp-0:~ $ sudo cat /var/lib/rancher/k3s/server/token
K103bf5abb471fc2f7bcda85fa95a60c0f934a22a858c6ae943f4d7e0ee4091bc11::server:f3d376e3274a174a38b3b97d224aac6d
```

拿到 token 后，连到其他树莓派上执行下面的命令：

```
curl -sfL https://get.k3s.io | K3S_URL=https://<control plane node IP>:6443 K3S_TOKEN=<server token> sh -
```

例如：

```
curl -sfL https://get.k3s.io | K3S_URL=https://192.168.10.10:6443 K3S_TOKEN=K103bf5abb471fc2f7bcda85fa95a60c0f934a22a858c6ae943f4d7e0ee4091bc11::server:f3d376e3274a174a38b3b97d224aac6d sh -
gvenzl@gvenzl-rbp-1:~ $ curl -sfL https://get.k3s.io | K3S_URL=https://192.168.10.10:6443 K3S_TOKEN=K103bf5abb471fc2f7bcda85fa95a60c0f934a22a858c6ae943f4d7e0ee4091bc11::server:f3d376e3274a174a38b3b97d224aac6d sh -
[INFO]  Finding release for channel stable
[INFO]  Using v1.30.6+k3s1 as release
[INFO]  Downloading hash https://github.com/k3s-io/k3s/releases/download/v1.30.6+k3s1/sha256sum-arm64.txt
[INFO]  Downloading binary https://github.com/k3s-io/k3s/releases/download/v1.30.6+k3s1/k3s-arm64
[INFO]  Verifying binary download
[INFO]  Installing k3s to /usr/local/bin/k3s
[INFO]  Finding available k3s-selinux versions
sh: 416: [: k3s-selinux-1.6-1.el9.noarch.rpm: unexpected operator
[INFO]  Creating /usr/local/bin/kubectl symlink to k3s
[INFO]  Creating /usr/local/bin/crictl symlink to k3s
[INFO]  Creating /usr/local/bin/ctr symlink to k3s
[INFO]  Creating killall script /usr/local/bin/k3s-killall.sh
[INFO]  Creating uninstall script /usr/local/bin/k3s-agent-uninstall.sh
[INFO]  env: Creating environment file /etc/systemd/system/k3s-agent.service.env
[INFO]  systemd: Creating service file /etc/systemd/system/k3s-agent.service
[INFO]  systemd: Enabling k3s-agent unit
Created symlink /etc/systemd/system/multi-user.target.wants/k3s-agent.service → /etc/systemd/system/k3s-agent.service.
[INFO]  Host iptables-save/iptables-restore tools not found
[INFO]  Host ip6tables-save/ip6tables-restore tools not found
[INFO]  systemd: Starting k3s-agent
```

所有节点安装完成后，你的 K3s 集群就跑起来了。在控制面上再执行一次 `sudo kubectl get nodes` 验证：

```
gvenzl@gvenzl-rbp-0:~ $ sudo kubectl get nodes
NAME           STATUS   ROLES                  AGE     VERSION
gvenzl-rbp-0   Ready    control-plane,master   16m     v1.30.6+k3s1
gvenzl-rbp-1   Ready    <none>                 5m42s   v1.30.6+k3s1
gvenzl-rbp-2   Ready    <none>                 3m14s   v1.30.6+k3s1
gvenzl-rbp-3   Ready    <none>                 2m36s   v1.30.6+k3s1
gvenzl-rbp-4   Ready    <none>                 2m7s    v1.30.6+k3s1
gvenzl-rbp-5   Ready    <none>                 42s     v1.30.6+k3s1
gvenzl@gvenzl-rbp-0:~ $
```

恭喜，你现在有一个随时能开工的 K3s 集群了！

整套拓扑可以这样理解——控制面把状态写到外部 MariaDB，agent 节点注册到控制面，本地机器则通过一份 kubeconfig 接入：

{{< figure src="/images/posts/cncf/1073-running-a-production-ready-raspbery-pi-kubernetes-cluster-at-home/01-cluster-topology.svg"
    caption="六台树莓派组成的 K3s 集群：rbp-0 是控制面并接外部 MariaDB，rbp-1 到 rbp-5 以 agent 身份通过 6443 注册，MacBook 用拷贝出来的 kubeconfig 远程管理。" >}}

## 附加：从外部用 `kubectl` 访问集群

如果你想从本地的 MacBook 上用 `kubectl` 访问集群，需要把 `/etc/rancher/k3s/k3s.yaml` 文件拷贝到本地并命名为 `~/.kube/config`（`k3s.yaml` 文件必须叫 `config`），然后把 `server` 字段的值替换成 K3s server 的 IP 地址或名字。

`kubectl` 本身可以通过 Homebrew 安装：

```
gvenzl@gvenzl-mac ~ % brew install kubectl
==> Downloading https://ghcr.io/v2/homebrew/core/kubernetes-cli/manifests/1.31.3
Already downloaded: /Users/gvenzl/Library/Caches/Homebrew/downloads/f8fd19d10e239038f339af3c9b47978cb154932f089fbf6b7d67ea223df378de--kubernetes-cli-1.31.3.bottle_manifest.json
==> Fetching kubernetes-cli
==> Downloading https://ghcr.io/v2/homebrew/core/kubernetes-cli/blobs/sha256:fd154ae205719c58f90bdb2a51c63e428c3bf941013557908ccd322d7488fb67
Already downloaded: /Users/gvenzl/Library/Caches/Homebrew/downloads/ec1af5c100c16e5e4dc51cff36ce98eb1e257a312ce5a501fae7a07724e59bf9--kubernetes-cli--1.31.3.sonoma.bottle.tar.gz
==> Pouring kubernetes-cli--1.31.3.sonoma.bottle.tar.gz
==> Caveats
zsh completions have been installed to:
  /usr/local/share/zsh/site-functions
==> Summary
🍺  /usr/local/Cellar/kubernetes-cli/1.31.3: 237 files, 61.3MB
==> Running `brew cleanup kubernetes-cli`...
Disable this behaviour by setting HOMEBREW_NO_INSTALL_CLEANUP.
Hide these hints with HOMEBREW_NO_ENV_HINTS (see `man brew`).
```

接下来，创建 `~/.kube` 目录，并把 `k3s.yaml` 副本保存为 `config`：

```
gvenzl@gvenzl-mac ~ % mkdir ~/.kube
gvenzl@gvenzl-mac ~ % scp root@gvenzl-rbp-0:k3s.yaml ~/.kube/config
root@gvenzl-rbp-0's password:
k3s.yaml                               100% 2965   221.2KB/s   00:00
```

然后，把 `server` 参数替换成控制面节点的 IP 地址或主机名：

```
gvenzl@gvenzl-mac ~ % sed -i '' 's|server: .*|server: https://gvenzl-rbp-0:6443|g' ~/.kube/config
```

做完之后，你也可以在本地管理集群了：

```
gvenzl@gvenzl-mac ~ % kubectl get nodes
NAME           STATUS   ROLES                  AGE   VERSION
gvenzl-rbp-0   Ready    control-plane,master   39m   v1.30.6+k3s1
gvenzl-rbp-1   Ready    <none>                 28m   v1.30.6+k3s1
gvenzl-rbp-2   Ready    <none>                 25m   v1.30.6+k3s1
gvenzl-rbp-3   Ready    <none>                 25m   v1.30.6+k3s1
gvenzl-rbp-4   Ready    <none>                 24m   v1.30.6+k3s1
gvenzl-rbp-5   Ready    <none>                 23m   v1.30.6+k3s1
```

---

## 总结

- **先解决内核前提，再谈装什么。** `cat /proc/cgroups` 里 `memory` 的 `enabled` 必须是 `1`，这一步不做，后面所有 `kubectl` 都只会给你 `NotReady`。老教程里的 `cgroup_memory=1` 已经不需要了，多写反而容易误导。
- **数据存储决定集群寿命，而不是性能。** 消费级 SD 卡扛不住 etcd 的写模式，把 datastore 换成外部 MariaDB 或 USB SSD 是这套 homelab 能长期跑下去的前提。
- **静态 IP 是集群的隐形依赖。** 节点 IP 一变，证书 SAN、`K3S_URL`、kubeconfig 全部对不上；用 `nmcli` 在装 K3s 之前固定下来，能省掉后面大量重复排查。
- **控制面与 agent 是两条安装路径。** 控制面用 `--datastore-endpoint`（或 `K3S_DATASTORE_ENDPOINT`），agent 只用 `K3S_URL` + `K3S_TOKEN`，后者不要带 datastore 参数。
- **这套配置的边界在哪里。** 单控制面、共享的 USB 数据库、1GB 内存的老 Pi 3B+——它足以承载学习和轻量工作负载，但没有控制面高可用，不适合放真正不能停的服务。作者自己也说，这只是「手上有什么就用什么」。
