# Hugging Face 借助 Dragonfly 加速模型与数据集的分发

> 原文标题：Hugging Face accelerates distribution of models and datasets based on Dragonfly
> 原文链接：https://www.cncf.io/blog/2023/11/16/hugging-face-accelerates-distribution-of-models-and-datasets-based-on-dragonfly/
> 发布日期：2023-11-16
> 原文作者：Gaius（Dragonfly Maintainer）

---

## 核心要点

- **问题**：模型与数据集动辄数 GB，多个节点同时从 Hugging Face Hub 下载时，存储端带宽会被打满，下载速度随之塌陷。
- **解法**：Dragonfly 用 P2P 把「N 个客户端各自回源」变成「一个 peer 回源、其余 peer 互传」，绕开存储带宽上限。
- **接入成本极低**：给 `requests.Session` 挂一个 `DragonflyAdapter`、把 `proxies` 指向 `127.0.0.1:65001`，`hf_hub_download` 与 `snapshot_download` 无需改一行调用代码。
- **关键配置**：`dfdaemon.config.proxy.registryMirror.url` 指向 `https://cdn-lfs.huggingface.co`；只有 LFS 协议的大文件走 P2P。
- **实测**：单机命中缓存时下载瓶颈在磁盘；作者强调多机 P2P 部署会更快，测试结论看的是相对比例而非绝对耗时。

## 导读

这是一篇动手向的项目教程，回答的是「模型分发为什么慢、以及怎么用 Dragonfly 让它变快」。文章先用两张图对比了有无 Dragonfly 时的流量形态：没有它，集群里每个节点都直连 Hugging Face Hub；有了它，每个集群只有一个 peer 回源，其余节点从邻居取块。随后给出完整的落地路径——kind 集群、Helm 安装、`dfdaemon` 的 registry mirror 配置、Python 侧的 `DragonflyAdapter`，最后用 `peer task done` 日志验证流量确实走了 P2P。读完之后你能判断的是：这套方案在你的集群里能不能跑起来、改动量有多大、性能收益的量级在哪。

---

这份文档会带你体验如何在 Hugging Face 场景下使用 Dragonfly。下载数据集或模型时，文件体积很大，同时又有大量服务在下载同一批文件，存储的带宽会达到上限，下载随之变慢。

Dragonfly 可以通过 P2P 技术消除存储的带宽限制，从而加速文件下载。

没有 Dragonfly 时，每个节点都直连 Hugging Face Hub：

![没有 Dragonfly 时：各节点直接向 Hugging Face Hub 拉取](https://www.cncf.io/wp-content/uploads/2023/11/image-36.png)

引入 Dragonfly 之后，每个集群由一个 peer 回源，其余 peer 在网络内互相分发：

![有 Dragonfly 时：Cluster A / Cluster B 各自通过 peer 网络取块，仅需少量回源](https://www.cncf.io/wp-content/uploads/2023/11/image-37.jpg)

## 前置条件

| Name | Version | Document |
| --- | --- | --- |
| Kubernetes cluster | 1.20+ | [kubernetes.io](https://kubernetes.io/) |
| Helm | 3.8.0+ | [helm.sh](https://helm.sh/) |

**注意：** 如果没有可用的 Kubernetes 集群用于测试，推荐使用 [Kind](https://kind.sigs.k8s.io/)。

## 安装 Dragonfly

基于 Kubernetes 集群的详细安装文档，请参考 [quick-start-kubernetes](https://d7y.io/docs/next/getting-started/quick-start/kubernetes/)。

### 搭建 Kubernetes 集群

创建 kind 多节点集群的配置文件 `kind-config.yaml`，内容如下：

```
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
  - role: worker
    extraPortMappings:
      - containerPort: 30950
        hostPort: 65001
  - role: worker
```

用该配置文件创建 kind 多节点集群：

```
kind create cluster --config kind-config.yaml
```

把 kubectl 的上下文切换到 kind 集群：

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

### 基于 Helm Chart 创建 Dragonfly 集群

创建 Helm Chart 配置文件 `charts-config.yaml`，把 `dfdaemon.config.proxy.registryMirror.url` 设置为 Hugging Face Hub 的 LFS 服务器地址，内容如下：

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

dfdaemon:
  metrics:
    enable: true
  hostNetwork: true
  config:
    verbose: true
    pprofPort: 18066
    proxy:
      defaultFilter: 'Expires&Key-Pair-Id&Policy&Signature'
      security:
        insecure: true
      tcpListen:
        listen: 0.0.0.0
        port: 65001
      registryMirror:
        # When enable, using header "X-Dragonfly-Registry" for remote instead of url.
        dynamic: true
        # URL for the registry mirror.
        url: https://cdn-lfs.huggingface.co
        # Whether to ignore https certificate errors.
        insecure: true
        # Optional certificates if the remote server uses self-signed certificates.
        certs: []
        # Whether to request the remote registry directly.
        direct: false
        # Whether to use proxies to decide if dragonfly should be used.
        useProxies: true
      proxies:
        - regx: repos.*
          useHTTPS: true

manager:
  replicas: 1
  metrics:
    enable: true
  config:
    verbose: true
    pprofPort: 18066
```

用该配置文件创建 Dragonfly 集群：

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

创建 peer service 配置文件 `peer-service-config.yaml`，内容如下：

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
  selector:
    app: dragonfly
    component: dfdaemon
    release: dragonfly
```

用该配置文件创建 peer service：

```
kubectl apply -f peer-service-config.yaml
```

## 用 Hub Python Library 下载文件，并通过 Dragonfly 分发流量

[Hub Python Library](https://huggingface.co/docs/huggingface_hub/index) 中任何使用 Requests 库下载文件的 API，只要把 `DragonflyAdapter` 设置到 requests 的 Session 上，就能把下载流量放进 P2P 网络分发。

整个链路只有一处需要改代码：给它一个挂好代理的 Session。下图把「一次 `hf_hub_download` 到底经过了几层」拆开来看：

{{< figure src="/images/posts/cncf/604-hugging-face-accelerates-distribution-of-models-and-datasets-based-on-dragonfly/01-dragonfly-path.svg"
    caption="一次 LFS 下载经过的五层：适配器只做协议改写与代理挂载，切片、peer 选择与回源判断都在 dfdaemon / scheduler 侧完成。" >}}

> 💡 **译注**：为什么一个轻量的 `HTTPAdapter` 就能把流量导进 P2P 网络？关键在于 Dragonfly 的 `dfdaemon` 实现的是**普通 HTTP 代理**，而不是 TLS 中间人。LFS 下载原本走 `https://cdn-lfs.huggingface.co`，代理无法解密或改写信道内的内容，所以 Python 侧必须先把 scheme 换成 `http://`——请求从加密连接降级为明文 HTTP，代理才能看到完整的 URL 与 `Range` 头，进而把「一个 2.62 GB 的大文件」切成可被 peer 交换的 piece。也正因为把加密省掉了，`security.insecure` 与 `certs` 这些信任配置才需要谨慎对待：P2P 网络上传输的是未经 TLS 保护的模型权重，跨不可信网络部署时应当补上内部 TLS 或网络隔离。

### 用 Dragonfly 下载单个文件

可以用 [hf_hub_download](https://huggingface.co/docs/huggingface_hub/v0.17.1/en/package_reference/file_download#huggingface_hub.hf_hub_download) 下载单个文件，并通过 Dragonfly peer 分发流量。

创建 `hf_hub_download_dragonfly.py` 文件。用 `DragonflyAdapter` 把 LFS 协议的文件下载请求转发到 Dragonfly HTTP proxy，从而借助 P2P 网络分发文件，内容如下：

```
import requests
from requests.adapters import HTTPAdapter
from urllib.parse import urlparse
from huggingface_hub import hf_hub_download
from huggingface_hub import configure_http_backend

class DragonflyAdapter(HTTPAdapter):
    def get_connection(self, url, proxies=None):
        # Change the schema of the LFS request to download large files from https:// to http://,
        # so that Dragonfly HTTP proxy can be used.
        if url.startswith('https://cdn-lfs.huggingface.co'):
            url = url.replace('https://', 'http://')
        return super().get_connection(url, proxies)

    def add_headers(self, request, **kwargs):
        super().add_headers(request, **kwargs)

        # If there are multiple different LFS repositories, you can override the
        # default repository address by adding X-Dragonfly-Registry header.
        if request.url.find('example.com') != -1:
            request.headers["X-Dragonfly-Registry"] = 'https://example.com'

# Create a factory function that returns a new Session.
def backend_factory() -> requests.Session:
    session = requests.Session()
    session.mount('http://', DragonflyAdapter())
    session.mount('https://', DragonflyAdapter())
    session.proxies = {'http': 'http://127.0.0.1:65001'}
    return session

# Set it as the default session factory
configure_http_backend(backend_factory=backend_factory)

hf_hub_download(repo_id="tiiuae/falcon-rw-1b", filename="pytorch_model.bin")
```

用 Dragonfly 下载 LFS 协议的单个文件：

```
$ python3 hf_hub_download_dragonfly.py
(…)YkNX13a46FCg__&Key-Pair-Id=KVTP0A1DKRTAX: 100%|████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 2.62G/2.62G [00:52<00:00, 49.8MB/s]
```

#### 验证单文件下载确实走了 Dragonfly

执行命令：

```
# find pods
kubectl -n dragonfly-system get pod -l component=dfdaemon
# find logs
pod_name=dfdaemon-xxxxx
kubectl -n dragonfly-system exec -it ${pod_name} -- grep "peer task done" /var/log/dragonfly/daemon/core.log
```

输出示例：

```
peer task done, cost: 28349ms   {"peer": "89.116.64.101-77008-a95a6918-a52b-47f5-9b18-cec6ada03daf", "task": "2fe93348699e07ab67823170925f6be579a3fbc803ff3d33bf9278a60b08d901", "component": "PeerTask", "trace": "b34ed802b7afc0f4acd94b2cedf3fa2a"}
```

### 用 Dragonfly 下载仓库快照

可以用 [snapshot_download](https://huggingface.co/docs/huggingface_hub/v0.17.1/en/package_reference/file_download#huggingface_hub.snapshot_download) 下载仓库快照，并通过 Dragonfly peer 分发流量。

创建 `snapshot_download_dragonfly.py` 文件。用 `DragonflyAdapter` 把 LFS 协议的文件下载请求转发到 Dragonfly HTTP proxy，从而借助 P2P 网络分发文件；只有 LFS 协议的文件会经 Dragonfly P2P 网络分发。内容如下：

```
import requests
from requests.adapters import HTTPAdapter
from urllib.parse import urlparse
from huggingface_hub import snapshot_download
from huggingface_hub import configure_http_backend

class DragonflyAdapter(HTTPAdapter):
    def get_connection(self, url, proxies=None):
        # Change the schema of the LFS request to download large files from https:// to http://,
        # so that Dragonfly HTTP proxy can be used.
        if url.startswith('https://cdn-lfs.huggingface.co'):
            url = url.replace('https://', 'http://')
        return super().get_connection(url, proxies)

    def add_headers(self, request, **kwargs):
        super().add_headers(request, **kwargs)

        # If there are multiple different LFS repositories, you can override the
        # default repository address by adding X-Dragonfly-Registry header.
        if request.url.find('example.com') != -1:
            request.headers["X-Dragonfly-Registry"] = 'https://example.com'

# Create a factory function that returns a new Session.
def backend_factory() -> requests.Session:
    session = requests.Session()
    session.mount('http://', DragonflyAdapter())
    session.mount('https://', DragonflyAdapter())
    session.proxies = {'http': 'http://127.0.0.1:65001'}
    return session

# Set it as the default session factory
configure_http_backend(backend_factory=backend_factory)

snapshot_download(repo_id="tiiuae/falcon-rw-1b")
```

用 Dragonfly 下载仓库快照：

```
$ python3 snapshot_download_dragonfly.py
(…)03165eb22f0a867d4e6a64d34fce19/README.md: 100%|████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 7.60k/7.60k [00:00<00:00, 374kB/s]
(…)7d4e6a64d34fce19/configuration_falcon.py: 100%|████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 6.70k/6.70k [00:00<00:00, 762kB/s]
(…)f0a867d4e6a64d34fce19/modeling_falcon.py: 100%|████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 56.9k/56.9k [00:00<00:00, 5.35MB/s]
(…)3165eb22f0a867d4e6a64d34fce19/merges.txt: 100%|██████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 456k/456k [00:00<00:00, 9.07MB/s]
(…)867d4e6a64d34fce19/tokenizer_config.json: 100%|██████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 234/234 [00:00<00:00, 106kB/s]
(…)eb22f0a867d4e6a64d34fce19/tokenizer.json: 100%|████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 2.11M/2.11M [00:00<00:00, 27.7MB/s]
(…)3165eb22f0a867d4e6a64d34fce19/vocab.json: 100%|█████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 798k/798k [00:00<00:00, 19.7MB/s]
(…)7d4e6a64d34fce19/special_tokens_map.json: 100%|██████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 99.0/99.0 [00:00<00:00, 45.3kB/s]
(…)67d4e6a64d34fce19/generation_config.json: 100%|████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 115/115 [00:00<00:00, 5.02kB/s]
(…)165eb22f0a867d4e6a64d34fce19/config.json: 100%|████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 1.05k/1.05k [00:00<00:00, 75.9kB/s]
(…)eb22f0a867d4e6a64d34fce19/.gitattributes: 100%|█████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 1.48k/1.48k [00:00<00:00, 171kB/s]
(…)t-oSSW23tawg__&Key-Pair-Id=KVTP0A1DKRTAX: 100%|████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 2.62G/2.62G [00:50<00:00, 52.1MB/s]
Fetching 12 files: 100%|████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 12/12 [00:50<00:00,  4.23s/it]
```

#### 验证仓库快照下载确实走了 Dragonfly

执行命令：

```
# find pods
kubectl -n dragonfly-system get pod -l component=dfdaemon
# find logs
pod_name=dfdaemon-xxxxx
kubectl -n dragonfly-system exec -it ${pod_name} -- grep "peer task done" /var/log/dragonfly/daemon/core.log
```

输出示例：

```
peer task done, cost: 28349ms   {"peer": "89.116.64.101-77008-a95a6918-a52b-47f5-9b18-cec6ada03daf", "task": "2fe93348699e07ab67823170925f6be579a3fbc803ff3d33bf9278a60b08d901", "component": "PeerTask", "trace": "b34ed802b7afc0f4acd94b2cedf3fa2a"}
```

## 性能测试

这里测试的是 Hugging Face Python Library 与 Dragonfly P2P 集成之后，`hf_hub_download` API 在单机上下载文件的性能。由于机器自身网络环境的影响，实际下载耗时并不重要，**不同场景下下载耗时相对增加的比例**才是关键。

- **Hugging Face Python Library**：直接用 `hf_hub_download` API 下载模型。
- **Hugging Face Python Library + Dragonfly 冷启动**：通过 Dragonfly P2P 网络下载模型，且没有缓存命中。
- **命中 Dragonfly 远端 peer 缓存**：通过 Dragonfly P2P 网络下载模型，且命中远端 peer 的缓存。
- **命中 Dragonfly 本地 peer 缓存**：通过 Dragonfly P2P 网络下载模型，且命中本地 peer 的缓存。
- **命中 Hugging Face 缓存**：通过 Dragonfly P2P 网络下载模型，且命中 Hugging Face 本地缓存。

测试结果表明，Hugging Face Python Library 与 Dragonfly P2P 集成之后可以有效缩短文件下载时间。需要注意的是，这次测试是单机测试，也就是说在缓存命中的情况下，性能瓶颈在磁盘上。如果把 Dragonfly 部署到多台机器上做 P2P 下载，模型下载速度会更快。

![不同缓存场景下各模型的下载耗时对比](https://www.cncf.io/wp-content/uploads/2023/11/image-37-768x330.png)

## 相关链接

### Dragonfly 社区

- Website: <https://d7y.io/>
- Github Repo: <https://github.com/dragonflyoss/Dragonfly2>
- Slack Channel: [#dragonfly](https://cloud-native.slack.com/messages/dragonfly/) on [CNCF Slack](https://slack.cncf.io/)
- Discussion Group: [dragonfly-discuss@googlegroups.com](mailto:dragonfly-discuss@googlegroups.com)
- Twitter: [@dragonfly_oss](https://twitter.com/dragonfly_oss)

### Hugging Face

- Website: <https://huggingface.co/>
- Github Repo: <https://github.com/huggingface/huggingface_hub>
- Document: <https://huggingface.co/docs>
- Hub Python Library: <https://huggingface.co/docs/huggingface_hub/index>

---

## 总结

- **Dragonfly 解决的是「带宽」而不是「算力」**：它不加速模型加载或推理，只把同一份大文件从 N 次回源变成一次回源加 N−1 次局域网互传，收益随下载方数量线性增长——这也是为什么作者反复强调单机测试只反映比例、不代表上限。
- **改动面在客户端极小、在基础设施不小**：Python 侧只有约 20 行适配器代码，但集群侧需要 scheduler、manager、seed peer、`dfdaemon` 一整套组件，以及一个能从节点访问到的 65001 代理端口。
- **只有 LFS 流量走 P2P**：`proxies` 里的 `regx: repos.*` 与 `cdn-lfs` 前缀决定了分流边界，小文件（config、tokenizer）依旧直连，不要指望它们在 P2P 里获得收益。
- **验证要看 `peer task done`**：下载快不等于走了 P2P，缓存命中也会快；只有 `dfdaemon` 日志里出现 `peer task done` 与对应的 `task` 哈希，才能确认流量确实经过 peer 网络。
- **安全边界要自己补**：为了让代理能处理请求，方案把 HTTPS 降级为 HTTP 并关闭了证书校验，适合可信内网；跨边界部署必须自己加回传输层加密。
