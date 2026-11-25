# Dragonfly 集成 Nydus：镜像加速实践

> 原文标题：Dragonfly integrates nydus for image acceleration practice
> 原文链接：https://www.cncf.io/blog/2022/11/21/dragonfly-integrates-nydus-for-image-acceleration-practice/
> 发布日期：2022-11-21

---

## 核心要点

- Dragonfly 完成与 Nydus 镜像格式的集成，容器可以「按需下载」镜像层，不必等整个镜像拉完才能启动。
- 前提条件：Kubernetes 1.20+、Helm 3.8.0+、containerd v1.4.3+、nerdctl 0.22+；测试环境推荐用 Kind。
- 关键接线只有两处：containerd 的 `[proxy_plugins.nydus]` 指向 nydus snapshotter socket，nydusd 的 `mirrors` 指向 dfdaemon 的 `127.0.0.1:65001`，并用 `X-Dragonfly-Registry` header 回填源站地址。
- 压测把场景分成 6 档：OCIv1 直拉、Nydus 冷启动、Nydus + Dragonfly 冷启动，以及命中远端 peer 缓存、本地 peer 缓存、Nydus 本地缓存三种热路径。
- 冷启动阶段 `nydus` 与 `nydus + dragonfly` 耗时基本持平；只要命中 Dragonfly 缓存，就全面优于只用 Nydus。
- 真正的收益在规模侧：大集群按需拉取会放大 range 请求数，Dragonfly 能把同一任务的回源下载压到只发生一次。

## 导读

这是一篇偏实操的集成说明：先讲清楚 Nydus 解决了什么问题（按需下载、不必等全量镜像），再讲 Dragonfly 补上了什么（P2P 传输、减少回源流量），然后用 Kind 集群把整条链路一步步装起来。代码块占了全文大半，踩坑点集中在两处配置：containerd 的 nydus snapshotter 插件注册，以及 nydusd 的 mirror 后端指向自己节点上的 dfdaemon。如果你正被「大镜像 + 大集群 + 源站被打爆」困扰，这篇是可直接照抄的验证路径。

---

## 介绍与定义

[Dragonfly](https://d7y.io/) 自 2017 年开源以来，被大量互联网公司选中并投入生产使用；2018 年 10 月进入 CNCF，成为国内第三个进入 CNCF Sandbox 的项目。2020 年 4 月，CNCF TOC 投票通过 Dragonfly 成为 CNCF Incubating 项目。Dragonfly 通过生产实践打磨出了下一个版本，它吸收了 Dragonfly 1.x 的优点，并针对已知问题做了大量优化。

[Nydus](https://nydus.dev/) 对 OCIv1 镜像格式做了优化，设计了一套全新的、基于镜像的文件系统，使容器能够按需下载镜像，不再需要先下载完整镜像才能启动容器。在最新版本中，Dragonfly 完成了与 Nydus 的集成，让容器可以一边启动一边按需拉取镜像，从而减少下载量。传输过程中还可以使用 Dragonfly 的 P2P 传输方式，降低回源流量并提升速度。

下图示意集成后一次镜像拉取要经过的组件：

{{< figure src="/images/posts/cncf/272-dragonfly-integrates-nydus-for-image-acceleration-practice/01-pull-path.svg" caption="Nydus mirror 模式下的镜像拉取链路：containerd 经 nydus snapshotter 交给 nydusd，nydusd 再把 blob 请求转给本机 dfdaemon，最终由 Dragonfly 调度 P2P 或回源 registry。" >}}

## 快速开始

### 前提条件

| 名称 | 版本 | 文档 |
| --- | --- | --- |
| Kubernetes cluster | 1.20+ | [kubernetes.io](https://kubernetes.io/) |
| Helm | 3.8.0+ | [helm.sh](https://helm.sh/) |
| Containerd | v1.4.3+ | [containerd.io](https://containerd.io/) |
| Nerdctl | 0.22+ | [containerd/nerdctl](https://github.com/containerd/nerdctl) |

**注意：** 如果手头没有可用于测试的 Kubernetes 集群，推荐使用 [Kind](https://kind.sigs.k8s.io/)。

### 安装 Dragonfly

基于 Kubernetes 集群的详细安装文档请参考 [quick-start-kubernetes](https://d7y.io/docs/getting-started/quick-start/kubernetes/)。

### 搭建 Kubernetes 集群

创建 Kind 多节点集群配置文件 `kind-config.yaml`，配置内容如下：

```
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
  - role: worker
    extraPortMappings:
      - containerPort: 30950
        hostPort: 65001
      - containerPort: 30951
        hostPort: 40901
  - role: worker
```

使用该配置文件创建 Kind 多节点集群：

```
kind create cluster --config kind-config.yaml
```

把 kubectl 的 context 切换到 Kind 集群：

```
kubectl config use-context kind-kind
```

### Kind 加载 Dragonfly 镜像

拉取 Dragonfly 最新镜像：

```
docker pull dragonflyoss/scheduler:latest
docker pull dragonflyoss/manager:latest
docker pull dragonflyoss/dfdaemon:latest
```

Kind 集群加载 Dragonfly 最新镜像：

```
kind load docker-image dragonflyoss/scheduler:latest
kind load docker-image dragonflyoss/manager:latest
kind load docker-image dragonflyoss/dfdaemon:latest
```

### 基于 Helm charts 创建 Dragonfly 集群

创建 Helm charts 配置文件 `charts-config.yaml` 并开启预取，配置内容如下：

```
scheduler:
  replicas: 1
  metrics:
    enable: true
  config:
    verbose: true
    pprofPort: 18066

seedPeer:
  replicas: 1
  metrics:
    enable: true
  config:
    verbose: true
    pprofPort: 18066
    download:
      prefetch: true

dfdaemon:
  hostNetwork: true
  config:
    verbose: true
    pprofPort: 18066
    metrics: :8000
    download:
      prefetch: true
    proxy:
      defaultFilter: 'Expires&Signature&ns'
      security:
        insecure: true
      tcpListen:
        listen: 0.0.0.0
        port: 65001
      registryMirror:
        dynamic: true
        url: https://index.docker.io
      proxies:
        - regx: blobs/sha256.*

manager:
  replicas: 1
  metrics:
    enable: true
  config:
    verbose: true
    pprofPort: 18066
```

使用该配置文件创建 Dragonfly 集群：

```
$ helm repo add dragonfly https://dragonflyoss.github.io/helm-charts/
$ helm install --wait --create-namespace --namespace dragonfly-system dragonfly dragonfly/dragonfly -f charts-config.yaml
NAME: dragonfly
LAST DEPLOYED: Wed Oct 19 04:23:22 2022
NAMESPACE: dragonfly-system
STATUS: deployed
REVISION: 1
TEST SUITE: None
NOTES:
1. Get the scheduler address by running these commands:
  export SCHEDULER_POD_NAME=$(kubectl get pods --namespace dragonfly-system -l "app=dragonfly,release=dragonfly,component=scheduler" -o jsonpath={.items[0].metadata.name})
  export SCHEDULER_CONTAINER_PORT=$(kubectl get pod --namespace dragonfly-system $SCHEDULER_POD_NAME -o jsonpath="{.spec.containers[0].ports[0].containerPort}")
  kubectl --namespace dragonfly-system port-forward $SCHEDULER_POD_NAME 8002:$SCHEDULER_CONTAINER_PORT
  echo "Visit http://127.0.0.1:8002 to use your scheduler"

2. Get the dfdaemon port by running these commands:
  export DFDAEMON_POD_NAME=$(kubectl get pods --namespace dragonfly-system -l "app=dragonfly,release=dragonfly,component=dfdaemon" -o jsonpath={.items[0].metadata.name})
  export DFDAEMON_CONTAINER_PORT=$(kubectl get pod --namespace dragonfly-system $DFDAEMON_POD_NAME -o jsonpath="{.spec.containers[0].ports[0].containerPort}")
  You can use $DFDAEMON_CONTAINER_PORT as a proxy port in Node.

3. Configure runtime to use dragonfly:
  https://d7y.io/docs/getting-started/quick-start/kubernetes/
```

检查 Dragonfly 是否部署成功：

```
$ kubectl get po -n dragonfly-system
NAME                                 READY   STATUS    RESTARTS       AGE
dragonfly-dfdaemon-rhnr6             1/1     Running   4 (101s ago)   3m27s
dragonfly-dfdaemon-s6sv5             1/1     Running   5 (111s ago)   3m27s
dragonfly-manager-67f97d7986-8dgn8   1/1     Running   0              3m27s
dragonfly-mysql-0                    1/1     Running   0              3m27s
dragonfly-redis-master-0             1/1     Running   0              3m27s
dragonfly-redis-replicas-0           1/1     Running   1 (115s ago)   3m27s
dragonfly-redis-replicas-1           1/1     Running   0              95s
dragonfly-redis-replicas-2           1/1     Running   0              70s
dragonfly-scheduler-0                1/1     Running   0              3m27s
dragonfly-seed-peer-0                1/1     Running   2 (95s ago)    3m27s
```

创建 peer service 配置文件 `peer-service-config.yaml`，配置内容如下：

```
apiVersion: v1
kind: Service
metadata:
  name: peer
  namespace: dragonfly-system
spec:
  type: NodePort
  ports:
    - name: http-65001
      nodePort: 30950
      port: 65001
    - name: http-40901
      nodePort: 30951
      port: 40901
  selector:
    app: dragonfly
    component: dfdaemon
    release: dragonfly
```

使用该配置文件创建 peer service：

```
kubectl apply -f peer-service-config.yaml
```

### 为 containerd 安装 Nydus

基于 containerd 环境的详细 Nydus 安装文档请参考 [nydus-setup-for-containerd-environment](https://github.com/dragonflyoss/image-service/blob/master/docs/containerd-env-setup.md#nydus-setup-for-containerd-environment)。示例中使用 Systemd 管理 `nydus-snapshotter` 服务。

#### 安装 Nydus 工具

下载 `containerd-nydus-grpc` 二进制，请参考 [nydus-snapshotter/releases](https://github.com/containerd/nydus-snapshotter/releases/latest)：

```
NYDUS_SNAPSHOTTER_VERSION=0.3.3
wget https://github.com/containerd/nydus-snapshotter/releases/download/v$NYDUS_SNAPSHOTTER_VERSION/nydus-snapshotter-v$NYDUS_SNAPSHOTTER_VERSION-x86_64.tgz
tar zxvf nydus-snapshotter-v$NYDUS_SNAPSHOTTER_VERSION-x86_64.tgz
```

安装 `containerd-nydus-grpc` 工具：

```
sudo cp nydus-snapshotter/containerd-nydus-grpc /usr/local/bin/
```

下载 `nydus-image`、`nydusd` 与 `nydusify` 二进制，请参考 [dragonflyoss/image-service](https://github.com/dragonflyoss/image-service/releases/latest)：

```
NYDUS_VERSION=2.1.1
wget https://github.com/dragonflyoss/image-service/releases/download/v$NYDUS_VERSION/nydus-static-v$NYDUS_VERSION-linux-amd64.tgz
tar zxvf nydus-static-v$NYDUS_VERSION-linux-amd64.tgz
```

安装 `nydus-image`、`nydusd` 与 `nydusify` 工具：

```
sudo cp nydus-static/nydus-image nydus-static/nydusd nydus-static/nydusify /usr/local/bin/
```

#### 为 containerd 安装 Nydus snapshotter 插件

配置 containerd 使用 `nydus-snapshotter` 插件，请参考 [configure-and-start-containerd](https://github.com/dragonflyoss/image-service/blob/master/docs/containerd-env-setup.md#configure-and-start-containerd)。

`127.0.0.1:65001` 是 Dragonfly peer 的代理地址，`X-Dragonfly-Registry` header 是源站 registry 的地址，供 Dragonfly 下载镜像时使用。

修改 `/etc/containerd/config.toml` 中的 containerd 配置：

```
[proxy_plugins]
  [proxy_plugins.nydus]
    type = "snapshot"
    address = "/run/containerd-nydus/containerd-nydus-grpc.sock"

[plugins.cri]
  [plugins.cri.containerd]
    snapshotter = "nydus"
    disable_snapshot_annotations = false
```

重启 containerd 服务：

```
sudo systemctl restart containerd
```

检查 containerd 是否用上了 `nydus-snapshotter` 插件：

```
$ ctr -a /run/containerd/containerd.sock plugin ls | grep nydus
io.containerd.snapshotter.v1          nydus                    -              ok
```

#### Systemd 启动 Nydus snapshotter 服务

基于 Nydus mirror 模式的详细配置文档请参考 [enable-mirrors-for-storage-backend](https://github.com/dragonflyoss/image-service/blob/master/docs/nydusd.md#enable-mirrors-for-storage-backend)。

创建 nydusd 配置文件 `nydusd-config.json`，配置内容如下：

```
{
  "device": {
    "backend": {
      "type": "registry",
      "config": {
        "mirrors": [
          {
            "host": "http://127.0.0.1:65001",
            "auth_through": false,
            "headers": {
              "X-Dragonfly-Registry": "https://index.docker.io"
            },
            "ping_url": "http://127.0.0.1:40901/server/ping"
          }
        ],
        "scheme": "https",
        "skip_verify": false,
        "timeout": 10,
        "connect_timeout": 10,
        "retry_limit": 2
      }
    },
    "cache": {
      "type": "blobcache",
      "config": {
        "work_dir": "/var/lib/nydus/cache/"
      }
    }
  },
  "mode": "direct",
  "digest_validate": false,
  "iostats_files": false,
  "enable_xattr": true,
  "fs_prefetch": {
    "enable": true,
    "threads_count": 10,
    "merging_size": 131072,
    "bandwidth_rate": 1048576
  }
}
```

把配置文件复制到 `/etc/nydus/config.json`：

```
sudo mkdir /etc/nydus && cp nydusd-config.json /etc/nydus/config.json
```

创建 nydus snapshotter 的 systemd 配置文件 `nydus-snapshotter.service`，配置内容如下：

```
[Unit]
Description=nydus snapshotter
After=network.target
Before=containerd.service

[Service]
Type=simple
Environment=HOME=/root
ExecStart=/usr/local/bin/containerd-nydus-grpc --config-path /etc/nydus/config.json
Restart=always
RestartSec=1
KillMode=process
OOMScoreAdjust=-999
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

把配置文件复制到 `/etc/systemd/system/`：

```
sudo cp nydus-snapshotter.service /etc/systemd/system/
```

Systemd 启动 nydus snapshotter 服务：

```
$ sudo systemctl enable nydus-snapshotter
$ sudo systemctl start nydus-snapshotter
$ sudo systemctl status nydus-snapshotter
● nydus-snapshotter.service - nydus snapshotter
     Loaded: loaded (/etc/systemd/system/nydus-snapshotter.service; enabled; vendor preset: enabled)
     Active: active (running) since Wed 2022-10-19 08:01:00 UTC; 2s ago
   Main PID: 2853636 (containerd-nydu)
      Tasks: 9 (limit: 37574)
     Memory: 4.6M
        CPU: 20ms
     CGroup: /system.slice/nydus-snapshotter.service
             └─2853636 /usr/local/bin/containerd-nydus-grpc --config-path /etc/nydus/config.json

Oct 19 08:01:00 kvm-gaius-0 systemd[1]: Started nydus snapshotter.
Oct 19 08:01:00 kvm-gaius-0 containerd-nydus-grpc[2853636]: time="2022-10-19T08:01:00.493700269Z" level=info msg="gc goroutine start..."
Oct 19 08:01:00 kvm-gaius-0 containerd-nydus-grpc[2853636]: time="2022-10-19T08:01:00.493947264Z" level=info msg="found 0 daemons running"
```

#### 把镜像转换成 Nydus 格式

把 `python:3.9.15` 镜像转换成 Nydus 格式，也可以直接使用已经转换好的 `dragonflyoss/python:3.9.15-nydus` 镜像跳过这一步。转换工具可以用 [nydusify](https://github.com/dragonflyoss/image-service/blob/master/docs/nydusify.md) 和 [acceld](https://github.com/goharbor/acceleration-service)。

登录 Dockerhub：

```
docker login
```

把 `python:3.9.15` 镜像转换成 Nydus 格式，其中 `DOCKERHUB_REPO_NAME` 环境变量需要设成用户的镜像仓库：

```
DOCKERHUB_REPO_NAME=dragonflyoss
sudo nydusify convert --nydus-image /usr/local/bin/nydus-image --source python:3.9.15 --target $DOCKERHUB_REPO_NAME/python:3.9.15-nydus
```

#### 用 nerdctl 试用 Nydus

用 nerdctl 运行 `python:3.9.15-nydus`：

```
sudo nerdctl --snapshotter nydus run --rm -it $DOCKERHUB_REPO_NAME/python:3.9.15-nydus
```

确认 Nydus 是通过 Dragonfly 的 mirror 模式下载的：

```
$ grep mirrors /var/lib/containerd-nydus/logs/**/*log
[2022-10-19 10:16:13.276548 +00:00] INFO [storage/src/backend/connection.rs:271] backend config: ConnectionConfig { proxy: ProxyConfig { url: "", ping_url: "", fallback: false, check_interval: 5, use_http: false }, mirrors: [MirrorConfig { host: "http://127.0.0.1:65001", headers: {"X-Dragonfly-Registry": "https://index.docker.io"}, auth_through: false }], skip_verify: false, timeout: 10, connect_timeout: 10, retry_limit: 2 }
```

> 💡 **译注**：为什么这里要「mirror」而不是「proxy」？Nydus 的 mirror 模式下，nydusd 把 blob 的 range 请求原样转发给配置的 mirror host，由对方决定从哪取数据；而 proxy 模式是走 HTTP 代理语义。也就是说，Dragonfly 的 dfdaemon 对 nydusd 来说伪装成了一个 registry，它才可能在相同的 URL 下把请求改道到 P2P 网络。这也解释了为什么需要 `X-Dragonfly-Registry` 这个 header：dfdaemon 靠它才知道真正的源站在哪。

## 性能测试

测试 `nydus mirror` 模式与 `dragonfly P2P` 集成之后单机镜像下载的性能。测试用不同语言镜像的运行版本命令，例如运行 `python` 镜像使用的启动命令是 `python -V`。测试在同一台机器上完成。受机器自身网络环境影响，实际下载时间并不重要，但不同场景下下载时间的**增长比例**很重要。

- OCIv1：用 containerd 直接拉取镜像。
- Nydus Cold Boot：用 containerd 经 nydus-snapshotter 拉取镜像，且不命中任何缓存。
- Nydus & Dragonfly Cold Boot：用 containerd 经 nydus-snapshotter 拉取镜像，基于 nydus mirror 模式把流量转到 Dragonfly P2P，且不命中任何缓存。
- Hit Dragonfly Remote Peer Cache：用 containerd 经 nydus-snapshotter 拉取镜像，基于 nydus mirror 模式把流量转到 Dragonfly P2P，并命中远端 peer 缓存。
- Hit Dragonfly Local Peer Cache：用 containerd 经 nydus-snapshotter 拉取镜像，基于 nydus mirror 模式把流量转到 Dragonfly P2P，并命中本地 peer 缓存。
- Hit Nydus Cache：用 containerd 经 nydus-snapshotter 拉取镜像，基于 nydus mirror 模式把流量转到 Dragonfly P2P，并命中 Nydus 本地缓存。

这些场景在链路上依次退到更「便宜」的数据源：

{{< figure src="/images/posts/cncf/272-dragonfly-integrates-nydus-for-image-acceleration-practice/02-cache-layers.svg" caption="缓存回退层级：从 Nydus 本地缓存、Dragonfly 本地/远端 peer 缓存，一路退到 seed peer 与源站 registry；越往下代价越高。" >}}

测试结果表明，`nydus mirror` 模式与 `dragonfly P2P` 集成后，用 `nydus` 下载镜像相比 `OCIv1` 模式能有效缩短镜像下载时间。`nydus` 冷启动与 `nydus & dragonfly` 冷启动基本接近。只要命中 `dragonfly` 缓存，效果都优于只用 `nydus`。最关键的一点是：如果一个非常大的 `kubernetes` 集群用 `nydus` 拉取镜像，每个镜像层的下载都会按需产生大量 range 请求，导致源站 registry 的 `QPS` 过高、registry 的 `QPS` 相对偏高。Dragonfly 能有效减少回源 registry 的请求数和下载流量。最理想的情况下，`dragonfly` 可以让同一个任务只回源下载一次。

## 相关链接

### Dragonfly 社区

- 网站：<https://d7y.io/>
- GitHub 仓库：<https://github.com/dragonflyoss/Dragonfly2>
- Slack 频道：[CNCF Slack](https://slack.cncf.io/) 上的 [#dragonfly](https://cloud-native.slack.com/messages/dragonfly/)
- 讨论组：[dragonfly-discuss@googlegroups.com](mailto:dragonfly-discuss@googlegroups.com)
- Twitter：[@dragonfly\_oss](https://twitter.com/dragonfly_oss)

### Nydus 社区

- 网站：<https://nydus.dev/>
- GitHub 仓库：<https://github.com/dragonflyoss/image-service>
- Slack 频道：[#nydus](https://join.slack.com/t/nydusimageservice/shared_invite/zt-pz4qvl4y-WIh4itPNILGhPS8JqdFm_w)

---

## 总结

- **两处配置定成败**：containerd 侧的 `[proxy_plugins.nydus]` 决定 CRI 走不走 nydus snapshotter；nydusd 侧的 `mirrors` 决定 blob 请求去不去 dfdaemon。少一处，链路就退回全量拉取。
- **冷启动不是卖点，稳态才是**：文中明确说 `nydus` 与 `nydus + dragonfly` 冷启动基本持平；Dragonfly 的价值在批量、重复拉取时摊薄回源成本，而不是让首次拉取变快。
- **真正被解决的是源站压力**：按需下载会把一次镜像拉取拆成海量 range 请求，大集群下 registry 的 QPS 会被放大；P2P 把「每节点回源」变成「每个 blob 回源一次」。
- **缓存分层决定了预期**：本地 Nydus 缓存 > 本地 peer 缓存 > 远端 peer 缓存 > 回源，性能结论必须标明命中了哪一层，否则数字无法比较。
- **适用边界**：适合大镜像 + 节点数多 + 网络带宽成为瓶颈的场景；节点少、镜像小的时候，多引入 nydus snapshotter 与 dfdaemon 两跳反而增加复杂度。
