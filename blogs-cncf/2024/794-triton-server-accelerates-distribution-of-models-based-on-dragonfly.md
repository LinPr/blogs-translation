# 基于 Dragonfly 加速 Triton Server 的模型分发

> 原文标题：Triton Server accelerates distribution of models based on Dragonfly
> 原文链接：https://www.cncf.io/blog/2024/04/15/triton-server-accelerates-distribution-of-models-based-on-dragonfly/
> 发布日期：2024-04-15
> 原文作者：Yufei Chen、Miao Hao、Min Huang（Dragonfly 项目）

---

## 核心要点

- 把 **Dragonfly Repository Agent** 插件装进 Triton Server 后，模型加载请求不再直连对象存储，而是走本地 `dfdaemon` 的 HTTP proxy（默认 `65001` 端口），由 Dragonfly 用 P2P 分发文件块。
- 效果是消除对象存储的**带宽瓶颈**：多副本同时启动、多个服务并发拉同一个模型时，回源流量不再随副本数线性增长。
- 关键配置只有两处：`config.pbtxt` 里声明 `model_repository_agents { agents { name: "dragonfly" } }`，以及 `dragonfly_config.json` 里按对象存储类型设置 `filter`，把签名参数从 URL 里剔除以生成稳定的任务 ID。
- `filter` 必须按存储类型区分：OSS 用 `Expires/Signature/ns`，S3 用 `X-Amz-*` 系列，OBS 还要额外加 `X-Obs-Date`——配错会导致同一文件被当成不同任务、P2P 缓存完全失效。
- 文中测试基于**单机**环境，命中缓存时性能受限于磁盘；多机部署 P2P 后下载会更快。

## 导读

这篇文章要解决的问题在模型服务场景里很常见：Triton Server 启动时要先把模型从 S3、OSS、GCS 或 ABS 拉到本地，而模型文件动辄几个 GB，多个推理服务同时启动就会把对象存储的带宽打满，下载变得极慢。作者的思路是复用 Dragonfly 的 P2P 分发能力——不是改 Triton 的代码，而是通过 Triton 官方的 Repository Agent 扩展点在加载阶段插入一层拦截，把下载请求改道到本机的 `dfdaemon` 代理。全文是一份可以直接照做的操作手册，从 kind 建集群、helm 装 Dragonfly、配好 `filter`、起 Triton 容器，到用 `image_client` 验证推理成功。真正需要留意的是 `filter` 那一节：它是这套方案能不能命中缓存的分水岭。

---

本文会带你体验如何在 [TritonServe](https://github.com/pytorch/serve) 中配合使用 Dragonfly。下载模型时文件体积很大，而同时有多个服务在下载文件，存储带宽会被打满，下载随之变慢。

Dragonfly 可以借助 P2P 技术消除存储的带宽限制，从而加速文件下载。

## 安装

通过把 Dragonfly Repository Agent 集成进 Triton，把下载流量导到 Dragonfly，以拉取存放在 S3、OSS、GCS 和 ABS 中的模型，并在 Triton 中注册这些模型。Dragonfly Repository Agent 位于 [dragonfly-repository-agent](https://github.com/dragonflyoss/dragonfly-repository-agent) 仓库。

下图标出一次模型加载请求的改道过程：

{{< figure src="/images/posts/cncf/794-triton-server-accelerates-distribution-of-models-based-on-dragonfly/01-load-path.svg"
    caption="模型加载请求的改道：Triton 的 Repository Agent 把对对象存储的下载交给本机 dfdaemon 的 HTTP proxy，再由 Dragonfly Scheduler 决定从哪些 peer 取块、只有缺失的块才回源。" >}}

### 前置条件

| 名称 | 版本 | 文档 |
| --- | --- | --- |
| Kubernetes 集群 | 1.20+ | [kubernetes.io](https://kubernetes.io/) |
| Helm | 3.8.0+ | [helm.sh](https://helm.sh/) |
| Triton Server | 23.08-py3 | [Triton Server](https://github.com/triton-inference-server/server) |

**注意：** 如果手边没有可用的 Kubernetes 集群用于测试，推荐使用 [Kind](https://kind.sigs.k8s.io/)。

### 搭建 Dragonfly Kubernetes 集群

详细安装文档请参考 [quick-start-kubernetes](https://d7y.io/zh/docs/getting-started/quick-start/kubernetes/)。

#### 准备 Kubernetes 集群

创建 kind 多节点集群配置文件 `kind-config.yaml`，内容如下：

```
kind: Cluster  
apiVersion: kind.x-k8s.io/v1alpha4  
nodes:  
  - role: control-plane  
  - role: worker  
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

#### Kind 加载 Dragonfly 镜像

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

#### 基于 Helm Chart 创建 Dragonfly 集群

创建 helm chart 配置文件 `charts-config.yaml`，把 `dfdaemon.config.agents.regx` 设置为匹配对象存储下载路径的规则。例如加上 `regx: .*models.*`，用于匹配来自对象存储 bucket `models` 的下载请求。配置内容如下：

```
scheduler:  
  image: dragonflyoss/scheduler  
  tag: latest  
  replicas: 1  
  metrics:  
    enable: true  
  config:  
    verbose: true  
    pprofPort: 18066  
  
seedPeer:  
  image: dragonflyoss/dfdaemon  
  tag: latest  
  replicas: 1  
  metrics:  
    enable: true  
  config:  
    verbose: true  
    pprofPort: 18066  
  
dfdaemon:  
  image: dragonflyoss/dfdaemon  
  tag: latest  
  metrics:  
    enable: true  
  config:  
    verbose: true  
    pprofPort: 18066  
    proxy:  
      defaultFilter: 'Expires&Signature&ns'  
      security:  
        insecure: true  
        cacert: ''  
        cert: ''  
        key: ''  
      tcpListen:  
        namespace: ''  
        port: 65001  
      registryMirror:  
        url: https://index.docker.io  
        insecure: true  
        certs: []  
        direct: false  
      proxies:  
        - regx: blobs/sha256.*  
        # Proxy all http downlowd requests of model bucket path.  
        - regx: .*models.*  
  
manager:  
  image: dragonflyoss/manager  
  tag: latest  
  replicas: 1  
  metrics:  
    enable: true  
  config:  
    verbose: true  
    pprofPort: 18066  
  
jaeger:  
  enable: true
```

用该配置文件创建 Dragonfly 集群：

```
$ helm repo add dragonfly https://dragonflyoss.github.io/helm-charts/  
$ helm install --wait --create-namespace --namespace dragonfly-system dragonfly dragonfly/dragonfly -f charts-config.yaml  
LAST DEPLOYED: Wed Nov 29 21:23:48 2023  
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
  
  
4. Get Jaeger query URL by running these commands:  
  export JAEGER_QUERY_PORT=$(kubectl --namespace dragonfly-system get services dragonfly-jaeger-query -o jsonpath="{.spec.ports[0].port}")  
  kubectl --namespace dragonfly-system port-forward service/dragonfly-jaeger-query 16686:$JAEGER_QUERY_PORT  
  echo "Visit http://127.0.0.1:16686/search?limit=20&lookback=1h&maxDuration&minDuration&service=dragonfly to query download events"
```

检查 Dragonfly 是否部署成功：

```
$ kubectl get pods -n dragonfly-system  
NAME                                 READY   STATUS    RESTARTS       AGE  
dragonfly-dfdaemon-8qcpd             1/1     Running   4 (118s ago)   2m45s  
dragonfly-dfdaemon-qhkn8             1/1     Running   4 (108s ago)   2m45s  
dragonfly-jaeger-6c44dc44b9-dfjfv    1/1     Running   0              2m45s  
dragonfly-manager-549cd546b9-ps5tf   1/1     Running   0              2m45s  
dragonfly-mysql-0                    1/1     Running   0              2m45s  
dragonfly-redis-master-0             1/1     Running   0              2m45s  
dragonfly-redis-replicas-0           1/1     Running   0              2m45s  
dragonfly-redis-replicas-1           1/1     Running   0              2m7s  
dragonfly-redis-replicas-2           1/1     Running   0              101s  
dragonfly-scheduler-0                1/1     Running   0              2m45s  
dragonfly-seed-peer-0                1/1     Running   1 (52s ago)    2m45s
```

#### 暴露代理服务端口

创建 `dfstore.yaml` 配置文件，暴露 Dragonfly Peer 的 HTTP 代理监听端口。默认端口是 `65001`，把 `targetPort` 也设为 `65001`。

```
kind: Service  
apiVersion: v1  
metadata:  
  name: dfstore  
spec:  
  selector:  
    app: dragonfly  
    component: dfdaemon  
    release: dragonfly  
  
  ports:  
    - protocol: TCP  
      port: 65001  
      targetPort: 65001  
  
  type: NodePort
```

创建 Service：

```
kubectl --namespace dragonfly-system apply -f dfstore.yaml
```

把请求转发到 Dragonfly Peer 的 HTTP 代理：

```
kubectl --namespace dragonfly-system port-forward service/dfstore 65001:65001
```

### 安装 Dragonfly Repository Agent

#### 设置 Dragonfly Repository Agent 配置

创建 `dragonfly_config.json` 配置文件，内容如下：

```
{  
  "proxy": "http://127.0.0.1:65001",  
"header": {  
},  
"filter": [  
  "X-Amz-Algorithm",  
  "X-Amz-Credential&X-Amz-Date",  
  "X-Amz-Expires",  
  "X-Amz-SignedHeaders",  
  "X-Amz-Signature"  
]  
}
```

- `proxy`：Dragonfly Peer HTTP 代理的地址。
- `header`：给请求添加的请求头。
- `filter`：用于生成唯一任务 ID，并过滤掉 URL 中不必要的查询参数。

在配置的 `filter` 中，使用不同对象存储时要设置不同的值：

| 类型 | 值 |
| --- | --- |
| OSS | `["Expires","Signature","ns"]` |
| S3 | `["X-Amz-Algorithm", "X-Amz-Credential", "X-Amz-Date", "X-Amz-Expires", "X-Amz-SignedHeaders", "X-Amz-Signature"]` |
| OBS | `["X-Amz-Algorithm", "X-Amz-Credential", "X-Amz-Date", "X-Obs-Date", "X-Amz-Expires", "X-Amz-SignedHeaders", "X-Amz-Signature"]` |

> 💡 **译注**：`filter` 为什么这么关键？对象存储的签名 URL 每次生成都不一样——即使指向同一个文件，`X-Amz-Signature`、`X-Amz-Date` 这些参数每次都变。Dragonfly 用 URL 计算任务 ID，如果不把这些随时间变化的参数滤掉，同一个模型文件每次加载都会被当成一个全新的下载任务，peer 之间永远无法互相复用缓存，P2P 就退化成了「每次都全量回源」。这也是为什么 `filter` 必须和实际使用的存储类型严格对应：漏掉一个参数，缓存命中率就可能归零。

#### 设置模型仓库配置

创建云存储凭据文件 `cloud_credential.json`，内容如下：

```
{  
  "gs": {  
    "": "PATH_TO_GOOGLE_APPLICATION_CREDENTIALS",  
    "gs://gcs-bucket-002": "PATH_TO_GOOGLE_APPLICATION_CREDENTIALS_2"  
  },  
  "s3": {  
    "": {  
      "secret_key": "AWS_SECRET_ACCESS_KEY",  
      "key_id": "AWS_ACCESS_KEY_ID",  
      "region": "AWS_DEFAULT_REGION",  
      "session_token": "",  
      "profile": ""  
    },  
    "s3://s3-bucket-002": {  
      "secret_key": "AWS_SECRET_ACCESS_KEY_2",  
      "key_id": "AWS_ACCESS_KEY_ID_2",  
      "region": "AWS_DEFAULT_REGION_2",  
      "session_token": "AWS_SESSION_TOKEN_2",  
      "profile": "AWS_PROFILE_2"  
    }  
  },  
  "as": {  
    "": {  
      "account_str": "AZURE_STORAGE_ACCOUNT",  
      "account_key": "AZURE_STORAGE_KEY"  
    },  
    "as://Account-002/Container": {  
      "account_str": "",  
      "account_key": ""  
    }  
  }  
}
```

为了让模型通过 Dragonfly 拉取，需要在模型配置文件 `config.pbtxt` 中加入以下代码：

```
model_repository_agents  
{  
  agents [  
    {  
      name: "dragonfly",  
    }  
  ]  
}
```

[densenet_onnx 示例](https://github.com/dragonflyoss/dragonfly-repository-agent/tree/main/examples/model_repository/densenet_onnx)中包含已修改的配置与模型文件。修改后的 `config.pbtxt` 如下：

```
name: "densenet_onnx"  
platform: "onnxruntime_onnx"  
max_batch_size : 0  
input [  
  {  
    name: "data_0"  
    data_type: TYPE_FP32  
    format: FORMAT_NCHW  
    dims: [ 3, 224, 224 ]  
    reshape { shape: [ 1, 3, 224, 224 ] }  
  }  
]  
output [  
  {  
    name: "fc6_1"  
    data_type: TYPE_FP32  
    dims: [ 1000 ]  
    reshape { shape: [ 1, 1000, 1, 1 ] }  
    label_filename: "densenet_labels.txt"  
  }  
]  
model_repository_agents  
{  
  agents [  
    {  
      name: "dragonfly",  
    }  
  ]  
}
```

### Triton Server 集成 Dragonfly Repository Agent 插件

#### 用 Docker 安装 Triton Server

拉取集成了 Dragonfly Repository Agent 插件的 `dragonflyoss/dragonfly-repository-agent` 镜像，参见 [Dockerfile](https://github.com/dragonflyoss/dragonfly-repository-agent/blob/main/Dockerfile)。

```
docker pull dragonflyoss/dragonfly-repository-agent:latest
```

运行容器并挂载配置目录：

```
docker run --network host --rm \  
  -v ${path-to-config-dir}:/home/triton/ \  
  dragonflyoss/dragonfly-repository-agent:latest tritonserver \  
  --model-repository=${model-repository-path}
```

- `path-to-config-dir`：`dragonfly_config.json` 与 `cloud_credential.json` 所在目录。
- `model-repository-path`：远程模型仓库的路径。

正确的输出如下：

```
=============================  
== Triton Inference Server ==  
=============================  
successfully loaded 'densenet_onnx'  
I1130 09:43:22.595672 1 server.cc:604]  
+------------------+------------------------------------------------------------------------+  
| Repository Agent | Path                                                                   |  
+------------------+------------------------------------------------------------------------+  
| dragonfly        | /opt/tritonserver/repoagents/dragonfly/libtritonrepoagent_dragonfly.so |  
+------------------+------------------------------------------------------------------------+  
  
I1130 09:43:22.596011 1 server.cc:631]  
+-------------+-----------------------------------------------------------------+---------------------------------------------------------------------------------------------------------------------------------------------------------------+  
| Backend     | Path                                                            | Config                                                                                                                                                        |  
+-------------+-----------------------------------------------------------------+---------------------------------------------------------------------------------------------------------------------------------------------------------------+  
| pytorch     | /opt/tritonserver/backends/pytorch/libtriton_pytorch.so         | {}                                                                                                                                                            |  
| onnxruntime | /opt/tritonserver/backends/onnxruntime/libtriton_onnxruntime.so | {"cmdline":{"auto-complete-config":"true","backend-directory":"/opt/tritonserver/backends","min-compute-capability":"6.000000","default-max-batch-size":"4"}} |  
+-------------+-----------------------------------------------------------------+---------------------------------------------------------------------------------------------------------------------------------------------------------------+  
  
I1130 09:43:22.596112 1 server.cc:674]  
+---------------+---------+--------+  
| Model         | Version | Status |  
+---------------+---------+--------+  
| densenet_onnx | 1       | READY  |  
+---------------+---------+--------+  
  
I1130 09:43:22.598318 1 metrics.cc:703] Collecting CPU metrics  
I1130 09:43:22.599373 1 tritonserver.cc:2435]  
+----------------------------------+-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------+  
| Option                           | Value                                                                                                                                                                                                           |  
+----------------------------------+-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------+  
| server_id                        | triton                                                                                                                                                                                                          |  
| server_version                   | 2.37.0                                                                                                                                                                                                          |  
| server_extensions                | classification sequence model_repository model_repository(unload_dependents) schedule_policy model_configuration system_shared_memory cuda_shared_memory binary_tensor_data parameters statistics trace logging |  
| model_repository_path[0]         | s3://192.168.36.128:9000/models                                                                                                                                                                                 |  
| model_control_mode               | MODE_NONE                                                                                                                                                                                                       |  
| strict_model_config              | 0                                                                                                                                                                                                               |  
| rate_limit                       | OFF                                                                                                                                                                                                             |  
| pinned_memory_pool_byte_size     | 268435456                                                                                                                                                                                                       |  
| min_supported_compute_capability | 6.0                                                                                                                                                                                                             |  
| strict_readiness                 | 1                                                                                                                                                                                                               |  
| exit_timeout                     | 30                                                                                                                                                                                                              |  
| cache_enabled                    | 0                                                                                                                                                                                                               |  
+----------------------------------+-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------+  
  
I1130 09:43:22.610334 1 grpc_server.cc:2451] Started GRPCInferenceService at 0.0.0.0:8001  
I1130 09:43:22.612623 1 http_server.cc:3558] Started HTTPService at 0.0.0.0:8000  
I1130 09:43:22.695843 1 http_server.cc:187] Started Metrics Service at 0.0.0.0:8002
```

执行以下命令查看 Dragonfly 日志：

```
kubectl exec -it -n dragonfly-system dragonfly-dfdaemon-<id> -- tail -f /var/log/dragonfly/daemon/core.log
```

确认已通过 Dragonfly 下载成功：

```
{  
"level":"info","ts":"2024-02-02 05:28:02.631",  
"caller":"peer/peertask_conductor.go:1349",  
"msg":"peer task done, cost: 352ms",  
"peer":"10.244.2.3-1-4398a429-d780-423a-a630-57d765f1ccfc",  
"task":"974aaf56d4877cc65888a4736340fb1d8fecc93eadf7507f531f9fae650f1b4d",  
"component":"PeerTask",  
"trace":"4cca9ce80dbf5a445d321cec593aee65"  
}
```

#### 验证

调用推理 API：

```
docker run -it --rm --net=host nvcr.io/nvidia/tritonserver:23.08-py3-sdk /workspace/install/bin/image_client -m densenet_onnx -c 3 -s INCEPTION /workspace/images/mug.jpg
```

确认响应成功：

```
Request 01  
Image '/workspace/images/mug.jpg':  
    15.349563 (504) = COFFEE MUG  
    13.227461 (968) = CUP  
    10.424893 (505) = COFFEEPOT
```

### 性能测试

测试集成 Dragonfly P2P 之后，用 Triton API 在单机上下载模型的性能。由于机器自身网络环境的影响，实际的下载时间并不重要，不同场景下下载速度的**比例**更有意义：

- **Triton API**：直接用对象存储提供的签名 URL 下载模型。
- **Triton API & Dragonfly 冷启动**：用 Triton Serve API 通过 Dragonfly P2P 网络下载模型，且没有缓存命中。
- **命中远端 peer**：用 Triton Serve API 通过 Dragonfly P2P 网络下载模型，命中远端 peer 的缓存。
- **命中本地 peer**：用 Triton Serve API 通过 Dragonfly P2P 网络下载模型，命中本地 peer 的缓存。

下图把这四种取数路径并列出来，它们是理解测试结果的坐标系：

{{< figure src="/images/posts/cncf/794-triton-server-accelerates-distribution-of-models-based-on-dragonfly/02-download-scenarios.svg"
    caption="四种下载场景：直连对象存储是基线，Dragonfly 冷启动仍需回源，真正拉开差距的是命中远端 peer 与命中本地 peer 这两条 P2P 路径。" >}}

测试结果表明，Triton 与 Dragonfly 的集成能有效缩短文件下载时间。要注意这次测试是单机测试，也就是说在缓存命中的情况下，性能瓶颈在磁盘上。如果把 Dragonfly 部署到多台机器上做 P2P 下载，模型的下载速度会更快。

## 相关链接

### Dragonfly 社区

- Website: <https://d7y.io/>
- Github Repo: <https://github.com/dragonflyoss/Dragonfly2>
- Dragonfly Repository Agent Github Repo: <https://github.com/dragonflyoss/dragonfly-repository-agent>
- Slack Channel: [#dragonfly](https://cloud-native.slack.com/messages/dragonfly/) on [CNCF Slack](https://slack.cncf.io/)
- Discussion Group: [dragonfly-discuss@googlegroups.com](mailto:dragonfly-discuss@googlegroups.com)
- Twitter: [@dragonfly_oss](https://twitter.com/dragonfly_oss)

### NVIDIA Triton Inference Server

- Website: <https://developer.nvidia.com/triton-inference-server>
- Github Repo: <https://github.com/triton-inference-server/server>

---

## 总结

- **扩展点是这件事成立的前提**：Triton 的 Repository Agent 机制允许在模型加载前后插入自定义逻辑，所以 Dragonfly 不需要改 Triton 源码，只需提供一个 `.so` 插件。
- **拦截的是下载 URL，不是推理路径**：`dfdaemon` 以 HTTP 代理身份工作，Triton 读到的仍是「一个 HTTP 文件」，P2P、分片、缓存都在代理后面完成。
- **`filter` 配错等于白装**：签名参数不清洗，任务 ID 每次都变，缓存永远命中不了——这是最容易踩且最难发现的坑。
- **单机测试只能看相对值**：命中缓存时瓶颈落到磁盘 IO，只有多机部署才能真正体现 P2P 的价值，评估收益时不要用单机数字外推。
- **模型分发只是 P2P 的一个用例**：同一套机制也用于容器镜像、数据集等大文件分发，模型场景的特殊之处只是文件更大、并发启动更集中。
- 一句话概括：**Dragonfly 把「N 个副本各拉一遍」变成「拉一遍再互相传」，节省的是对象存储出口带宽，而不是总下载时间。**
