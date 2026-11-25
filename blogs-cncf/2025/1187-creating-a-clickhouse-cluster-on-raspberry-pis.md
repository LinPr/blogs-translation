# 在树莓派上搭一个 ClickHouse 集群

> 原文标题：Creating a ClickHouse Cluster on a Raspberry Pi
> 原文链接：https://www.cncf.io/blog/2025/04/18/creating-a-clickhouse-cluster-on-raspberry-pis/
> 发布日期：2025-04-18

---

## 核心要点

- 用 **3 块 Raspberry Pi 5（8GB）+ Geekworm X1001 PCIe-to-M.2 HAT + NVMe SSD** 就能搭出接近生产形态的高可用实验环境，峰值功耗只有 **约 30–60W**。
- 选 Pi 5 的决定性理由是 **PCIe 口**：配上 M.2 HAT 才能用 NVMe，速度远高于 MicroSD；系统盘先用 SD 卡刷好，再用 `dd` 整盘克隆到 NVMe。
- K3s 安装时加 `--flannel-backend none` 关掉默认 CNI，改用 **Cilium 1.16.5** 并开启 `kubeProxyReplacement`，同时打开 `l2announcements` 让 LoadBalancer 能从路由器 DHCP 池里拿 External IP。
- ClickHouse 用 **Altinity Operator + Helm chart** 部署：`keeper.enabled=true` 启 3 个 Keeper 副本替代 ZooKeeper，`clickhouse.replicasCount=2` 起 2 个数据副本。
- 验证闭环靠四条 SQL：查 `system.zookeeper`、建 `ReplicatedMergeTree` 表、插 10 行数据、用 `clusterAllReplicas()` 确认各副本数据一致。
- 几个必踩的坑：Pi 5 的 USB-C 供电不符合标准 PD 规范容易报欠压、必须手动开 cgroup、克隆后要扩文件系统。

## 导读

这是一篇动手教程，作者是云原生应用开发者出身，几乎没碰过裸机和本地网络，所以整篇的写法是「把自己踩过的每一步都记下来」。目标不是教你 ClickHouse 调优，而是搭一个能反复折腾、随时删掉重来的 Kubernetes + ClickHouse 实验台：三块 Pi 5 组成 K3s 集群，Cilium 提供网络与 LoadBalancer，Keeper 管协调，ClickHouse 做双副本。链路完整、命令可直接复制、坑位都标了出来，适合当作周末项目从头走一遍。读完你能拿到的不只是一个跑起来的 ClickHouse，而是「从刷系统盘到副本一致性验证」这条完整路径上的每一个决策点。

---

想找一个不用开云端 VM 就能动手玩 Kubernetes 和 ClickHouse® 的办法？这篇文章里，我们用几块 Raspberry Pi 5 搭一个家用实验集群，模拟一套高可用部署。无论你是想拓宽裸机与网络技能的云原生开发者，还是单纯喜欢把 Pi 硬件压到极限的折腾党，这个项目都能让你在自己家里以低成本获得实用的 Kubernetes 经验，而且过程挺有意思。我们会覆盖从准备 Pi、安装 K3s，到用 Altinity Operator for ClickHouse 拉起一个复制版 ClickHouse 集群的完整流程。

## 为什么要做这件事？

除了它本身足够「极客」之外，还有一些实用理由：

- 我本人是云原生应用开发者出身。也就是说，我很少接触裸机或本地部署的网络。搭这个集群是学习这些概念的绝佳方式——这些概念在我使用云服务时基本看不到。
- 手边随时有一个可实验的 Kubernetes 集群也很方便，不用等新的 AWS VM 开通。有了 vCluster 这类工具，用它快速测试 Helm chart 之类的任务就更有吸引力了。

## 总览

1. 硬件
2. 准备树莓派
3. 安装 K3s
   1. 安装控制面
   2. 连接 K3s
   3. 安装 Cilium
   4. 加入工作节点
4. 安装 ClickHouse
   1. 安装 Altinity Operator
   2. 用 Helm 创建 ClickHouse 集群

## 硬件

本教程使用三块 Raspberry Pi 5（8GB）型号。你当然也可以用其他 ARM 或 x86 的 SoC、迷你主机——K3s 作为轻量 Kubernetes 发行版兼容性很广。我们特意选 Raspberry Pi 5，是因为它有 PCIe 口。配上兼容的 HAT，就能以相对较高的速度使用 NVMe 盘——比 MicroSD 卡快得多。

**物料清单：**

- 3× Raspberry Pi 5（8GB 型号）
- 3× Geekworm X1001 PCIe-to-M.2 HAT
- 3× 官方 Raspberry Pi 5 主动散热器
- 300W USB-C 电源\*
- 1× MicroSD 卡（8GB–32GB）\*\*
- **可选**：Micro-HDMI 转 HDMI 适配器、显示器、USB 键盘、鼠标

Raspberry Pi 5 的供电与标准 USB-C 规范略有出入。如果你用普通的 USB-C 电源，它可能会报欠压。尽管这个集群峰值功耗只有约 30–60W，我还是用了 300W 电源——因为在我能找到的电源里，只有它能在多个口上同时提供超过 15W 的功率。当可靠性很关键时，官方 Raspberry Pi 电源是个好选择。

\*\* 我们只是用 MicroSD 卡把操作系统刷到每块 NVMe 盘上。卡越大，复制镜像耗时越长，所以如果你能找到 8GB 的卡，那是最理想的。

## 关于内存的一点说明

我们用的是 8GB 型号，但如果你手上有更新的 16GB 版本，内存当然是越多越好。想在 4GB 或更少内存上跑多节点 K3s 加 ClickHouse 会比较吃力，不过经过一些调优也能做到。

## 第 1 步：准备树莓派

首先，我们把 Raspberry Pi 5 配置成从 NVMe 盘启动，而不是从标准 microSD 卡启动。这样能获得更好的性能与可靠性。

1. **在 SD 卡上安装 Raspbian Lite**
   - 从 Raspberry Pi 官网获取最新的 Raspbian（Lite）镜像。
   - 用你顺手的工具把它刷到 microSD 卡上（例如 balenaEtcher、Raspberry Pi Imager，或 Linux 上的 `dd`）。
   - 推荐使用 Raspberry Pi Imager，因为它可以方便地创建预置了用户名、密码和/或 SSH 公钥的可启动镜像。
   - 如果使用 Raspberry Pi Imager，记得在 `Services` 标签页下也启用 SSH。
2. **启动 Pi**
   - 把刷好的 SD 卡插入 Pi。
   - 接上电源，等它启动完成。
   - 如果你接了显示器和键盘，可以直接登录。否则可以在本地网络里找到 Pi 的 IP 地址后 SSH 进去（通常查一下路由器管理面板里的客户端列表就能找到）。
3. **把磁盘镜像复制到 NVMe**
   - 我们用 `dd` 把 SD 卡的文件系统克隆到已接上的 NVMe 盘。

这条命令要小心——它是破坏性的。执行前务必核对源设备（`/dev/mmcblk0` 或 `/dev/mmcblk0pX`）和目标设备（`/dev/nvme0nX`）。基本形式如下：

```
sudo dd if=/dev/mmcblk0 of=/dev/nvme0n1 bs=32M
```

- 这会花上一段时间，取决于 SD 卡容量和盘的速度。卡越大越慢，所以约 8GB 的 SD 卡最合适。
4. **关机、拔掉 SD 卡、重新启动**
   - `dd` 完成后，关闭 Pi、取出 SD 卡，再给 Pi 上电。
   - 此时 Pi 应该会从 NVMe 盘启动。
5. **修改 Pi 的主机名**
   - 给每块 Pi 分配唯一主机名，方便区分。可以通过 `sudo raspi-config`，或直接编辑 `/etc/hostname` 与 `/etc/hosts` 来做。
   - 例如命名为 `pi1`、`pi2`、`pi3`。
6. **扩展文件系统**

从 SD 卡克隆到 NVMe 之后，会有一部分磁盘空间没被用上。用 `raspi-config` 把根文件系统扩展到 NVMe 的全部可用空间：

```
sudo raspi-config --expand-rootfs
```

7. **启用 cgroup**

Kubernetes 需要开启特定的 cgroup 设置。编辑：

```
/boot/firmware/cmdline.txt（或根据你的发行版，/boot/cmdline.txt）
```

加上：

```
cgroup_enable=cpuset cgroup_memory=1 cgroup_enable=memory
```

- 确保它和其他参数在同一行，只用空格分隔。
8. **更新 Pi 固件**

这一步会让新的 cgroup 设置生效：

```
sudo rpi-update
```

9. **重启 Pi**
   - 一次 `sudo reboot` 就能应用所有更改。
   - 对集群里每块 Pi（`pi1`、`pi2`、`pi3`）重复这些步骤。

## 第 2 步：安装 K3s

Pi 准备好之后，我们安装一个极简的 Kubernetes 发行版：来自 Rancher 的 K3s [LINK]。我们把一块 Pi 作为控制面节点，其余作为工作节点。

1. **在 pi1 上安装控制面节点**

SSH 进入 pi1 并运行：

```
curl -sfL https://get.k3s.io | INSTALL_K3S_EXEC="server" sh -s - --flannel-backend none
```

- 这里我们禁用了 Flannel（`--flannel-backend none`），因为后面要使用 Cilium CNI。
2. **把 pi2 和 pi3 配置为工作节点**

在 pi1 上从以下路径取得 K3S token：

```
/var/lib/rancher/k3s/server/node-token
```

SSH 进入 pi2（pi3 同理）并运行：

```
curl -sfL https://get.k3s.io | K3S_URL=https://pi1:6443 K3S_TOKEN=[YOUR_TOKEN] sh -s -
```

- 把 `[YOUR_TOKEN]` 替换成你从 pi1 拿到的实际 token。这条命令告诉工作节点如何加入 pi1 控制面。
3. **复制 k3s.yaml 并设置为 kubeconfig**

在你的本地机器上执行：

```
scp user@pi1:/etc/rancher/k3s/k3s.yaml ./k3s.yaml
```

你需要编辑该文件，把 `https://127.0.0.1:6443` 替换为 `https://pi1:6443`，然后把它临时设为 kubeconfig（如果你愿意，也可以合并进默认的 kubeconfig 文件）：

```
export KUBECONFIG=./k3s.yaml
```

- 现在你就可以在本地机器上用 `kubectl` 命令管理这个集群了。
4. **安装 Cilium 作为 CNI**

我们安装 [Cilium](https://cilium.io/)，用它的网络与负载均衡能力。这里启用 L2 announcements，这样后面创建的 LoadBalancer Service 就能从路由器的 DHCP 池里申请 External IP：

```
helm upgrade cilium cilium/cilium --version 1.16.5 \
  --namespace kube-system \
  --reuse-values \
  --set l2announcements.enabled=true \
  --set k8sClientRateLimit.qps=30 \
  --set k8sClientRateLimit.burst=60 \
  --set kubeProxyReplacement=true \
  --set k8sServiceHost=pi1 \
  --set k8sServicePort=6443
```

- 确保你已安装 Helm，并且 helm CLI 指向正确的集群（`KUBECONFIG=./k3s.yaml`）。

下图是整个集群的最终形态：

{{< figure src="/images/posts/cncf/1187-creating-a-clickhouse-cluster-on-raspberry-pis/01-topology.svg"
    caption="三块 Pi 5 的最终拓扑：pi1 兼作控制面，三个节点各跑一个 Keeper 副本，ClickHouse 部署 2 个数据副本；Cilium 负责 Pod 网络、替代 kube-proxy，并通过 L2 宣告为 LoadBalancer Service 分配 External IP。" >}}

## 第 3 步：安装 Altinity Operator

Kubernetes 就绪之后，该安装 Altinity Operator for ClickHouse 了。这个 operator 让 ClickHouse 部署变得非常轻松。

```
kubectl apply -f https://raw.githubusercontent.com/Altinity/clickhouse-operator/master/deploy/operator/clickhouse-operator-install-bundle.yaml
```

就这样！执行完成后，operator 就已经准备好管理你集群里的 ClickHouse 实例了。

> 💡 **译注**：为什么这里要用 operator 而不是直接跑一个 ClickHouse 的 StatefulSet？因为复制版 ClickHouse 需要三类彼此耦合的配置：`remote_servers` 里每个集群的拓扑、`macros` 里本节点属于哪个 shard/replica、以及 Keeper 的连接信息。手写的话，每改一次副本数就要重新生成 N 份 ConfigMap 并逐个滚动重启，而且极易出现某份配置的 `replica` 编号重复。Operator 的价值就在于把这些「跨 Pod 的一致性」收进一个 CRD 里声明，由 controller 负责生成与收敛——所以本教程只需要 `--set clickhouse.replicasCount=2`。

## 第 4 步：创建一个复制版 ClickHouse 集群

现在我们用 Altinity 的 Helm chart 创建一个简单的复制版 ClickHouse 部署。

**添加 Altinity Helm 仓库并安装**

```
helm repo add altinity https://helm.altinity.com
helm install clickhouse-dev --create-namespace --namespace clickhouse altinity/clickhouse \
  --set keeper.enabled=true \
  --set clickhouse.replicasCount=2
```

- 我们启用了 ClickHouse Keeper（`keeper.enabled=true`），由它接管原本由 Zookeeper 负责的协调任务。
- 我们把 `replicasCount=2` 设成一个小的复制部署。想加更多副本就按需调整。默认情况下，3 个 Keeper 副本各自需要一个独立节点。你可以通过设置 `clickhouse.antiAffinity = true` 来强制 ClickHouse 实例落在不同节点上。

**测试查询**

安装完成后，可以跑几条查询确认集群健康：

**检查 Zookeeper 状态（通过 Keeper）：**

```
SELECT * FROM system.zookeeper WHERE path = '/'
```

**创建一张复制表：**

```
CREATE TABLE IF NOT EXISTS test_rep ON CLUSTER `{cluster}`
(
  `number` UInt32,
  `created_at` DateTime DEFAULT now()
)
ENGINE = ReplicatedMergeTree
ORDER BY number;
```

**插入一些测试数据：**

```
INSERT INTO test_rep (number)
SELECT number
FROM system.numbers
LIMIT 10;
```

**验证跨节点复制：**

```
SELECT hostName(), *
FROM clusterAllReplicas('{cluster}', default.test_rep)
ORDER BY 1 ASC, 2 ASC;
```

- 你应该能从每个副本看到相同的数据，以及各自的 `hostName`。

就是这样！你现在拥有了一个可用的 Kubernetes 家用实验环境，运行着复制版 ClickHouse。恭喜你一路走到这里——尽情享受本地高可用环境带来的全部好处，外加一份「这是在 Raspberry Pi 5 上做到的」额外满足感。

## 总结

- **硬件的选择逻辑是 PCIe**：Pi 5 的 PCIe 口 + M.2 HAT 才让 NVMe 成为可能，这是整条链路性能的起点；没有它，MicroSD 的随机写会成为 ClickHouse 写入的瓶颈。
- **「先用 SD 启动、再 dd 克隆到 NVMe」是通用套路**：好处是只需要在一张卡上做一次系统配置（用户名、SSH key、WiFi），坏处是克隆后必须 `expand-rootfs`，否则剩余空间用不上。
- **两处容易漏的必做项**：`cmdline.txt` 里加 cgroup 参数（不改 K3s 起不来），以及 `k3s.yaml` 里的 `127.0.0.1` 要换成 `pi1`（不改本地 kubectl 连不上）。
- **网络层的取舍**：禁用 Flannel + 装 Cilium 不只是换个 CNI，还顺带用 `kubeProxyReplacement` 替掉了 kube-proxy，并用 L2 announcements 让裸机环境里的 LoadBalancer 能真的分到 IP——这在只有三层网络的家庭环境里是关键。
- **Keeper 与副本数是两件事**：3 个 Keeper 副本要 3 个节点（默认带反亲和），而 ClickHouse 数据副本数可以独立设为 2。副本数少于节点数时，务必开 `clickhouse.antiAffinity` 避免两个副本挤到同一台机器，否则那台机器一挂就等于没有副本。
- **一句话**：这套配置不是生产方案，但它把生产里最难在本地复现的东西——多节点调度、CNI 与 LoadBalancer、分布式一致性协调、副本复制——全部压缩进了 60W 的功耗预算里。
