# TorchServe 借助 Dragonfly 加速模型分发

> 原文标题：TorchServe accelerates the distribution of models based on Dragonfly
> 原文链接：https://www.cncf.io/blog/2023/12/06/torchserve-accelerates-the-distribution-of-models-based-on-dragonfly/
> 发布日期：2023-12-06
> 原文作者：Congwang Li

---

## 核心要点

- **要解的是带宽瓶颈，不是磁盘**：模型文件动辄数百 MB 到数 GB，几十个 Pod 同时启动时都直连对象存储，出口带宽被打满、下载变慢；Dragonfly 用 P2P 把压力摊到集群内部。
- **接入方式是插件而非改造 TorchServe**：`dragonfly-endpoint` 插件把 TorchServe 的模型下载请求转发进 Dragonfly P2P 网络，模型仍存放在 S3 / OSS / GCS / ABS。
- **端到端五个步骤**：转发下载请求 → Peer 向 Scheduler 注册任务 → 返回候选父节点 → Peer 从父节点下载 → TorchServe 注册模型。
- **最小验证环境**：Kubernetes 1.20+、Helm 3.8.0+、TorchServe 0.4.0+，用 kind 起三节点集群再 `helm install dragonfly` 即可；dfdaemon 的 HTTP 代理默认监听 **65001**。
- **插件有两条安装路径**：二进制方式需要 Java 11 环境下 `gradle shadowJar` 产出 jar 放进 `plugins-path`；容器方式直接拉 `dragonflyoss/dragonfly-endpoint` 镜像并挂载配置。
- **性能结论是比值不是绝对值**：单机测试下缓存命中受限于磁盘，但相比直连对象存储，走 P2P 能有效缩短下载时间；多机部署后收益更大。

## 导读

推理服务真正难的不是算子，而是「几十个副本同时冷启动时模型怎么下来」。这篇实操文档把 TorchServe 与 Dragonfly 的集成从头走了一遍：先用 kind 起一个三节点集群并部署 Dragonfly，再把 65001 端口上的 HTTP 代理暴露出来，接着写一份 `config.json` 让插件知道该往哪个对象存储取文件，最后分别用二进制和容器两种方式把插件装进 TorchServe，并通过注册模型、拉起 worker、发一次推理请求来验证链路。文中还给出了四组下载场景的对比结论。照着做能跑通，但真正值得记住的是「为什么快」和「`filter` 为什么必须写对」。

---

本文会带你体验如何把 Dragonfly 与 [TorchServe](https://github.com/pytorch/serve) 一起使用。下载模型时文件体积很大，而且同时有多个服务在下载文件，存储的带宽会达到上限，下载随之变慢。

Dragonfly 可以通过 P2P 技术消除存储的带宽限制，从而加速文件下载。

## 架构

[Dragonfly Endpoint](https://github.com/dragonflyoss/dragonfly-endpoint) 插件把 TorchServe 的模型下载请求转发到 Dragonfly P2P 网络。

模型下载的步骤如下：

1. TorchServe 发出模型下载请求，请求被转发到 Dragonfly Peer。
2. Dragonfly Peer 向 Dragonfly Scheduler 注册任务。
3. 向 Dragonfly Peer 返回候选父节点。
4. Dragonfly Peer 从候选父节点下载模型。
5. 下载完成后，TorchServe 注册该模型。

{{< figure src="/images/posts/cncf/628-torchserve-accelerates-the-distribution-of-models-based-on-dragonfly/01-download-path.svg"
    caption="模型下载链路：dragonfly-endpoint 插件接管 TorchServe 的下载请求，Peer 向 Scheduler 注册任务并取得候选父节点，模型只在首次请求时回源对象存储。" >}}

## 安装

把 Dragonfly Endpoint 集成进 TorchServe 之后，下载流量会经过 Dragonfly，从 S3、OSS、GCS 和 ABS 拉取存储的模型，并在 TorchServe 中注册模型。Dragonfly Endpoint 插件位于 [dragonfly-endpoint](https://github.com/dragonflyoss/dragonfly-endpoint) 仓库。

### 前置条件

| 名称 | 版本 | 文档 |
| --- | --- | --- |
| Kubernetes 集群 | 1.20+ | [kubernetes.io](https://kubernetes.io/) |
| Helm | 3.8.0+ | [helm.sh](https://helm.sh/) |
| TorchServe | 0.4.0+ | [pytorch.org/serve/](https://pytorch.org/serve/) |

**注意：** 如果没有可用的 Kubernetes 集群做测试，推荐使用 [Kind](https://kind.sigs.k8s.io/)。

### Dragonfly Kubernetes 集群搭建

详细安装文档请参考 [quick-start-kubernetes](https://d7y.io/zh/docs/getting-started/quick-start/kubernetes/)。

#### 准备 Kubernetes 集群

创建 kind 多节点集群配置文件 kind-config.yaml，配置内容如下：

```
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
  - role: worker
  - role: worker
```

使用该配置文件创建 kind 多节点集群：

```
kind create cluster --config kind-config.yaml
```

把 kubectl 的上下文切换到 kind 集群：

```
kubectl config use-context kind-kind
```

#### Kind 加载 dragonfly 镜像

拉取 dragonfly 最新镜像：

```
docker pull dragonflyoss/scheduler:latest
docker pull dragonflyoss/manager:latest
docker pull dragonflyoss/dfdaemon:latest
```

Kind 集群加载 dragonfly 最新镜像：

```
kind load docker-image dragonflyoss/scheduler:latest
kind load docker-image dragonflyoss/manager:latest
kind load docker-image dragonflyoss/dfdaemon:latest
```

#### 基于 helm charts 创建 dragonfly 集群

创建 helm charts 配置文件 charts-config.yaml，把 `dfdaemon.config.agents.regx` 设置为匹配对象存储的下载路径，配置内容如下：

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
  hostNetwork: true
  metrics:
    enable: true
  config:
    verbose: true
    pprofPort: 18066
    proxy:
      defaultFilter: "Expires&Signature&ns"
      security:
        insecure: true
        cacert: ""
        cert: ""
        key: ""
      tcpListen:
        namespace: ""
        port: 65001
      registryMirror:
        url: https://index.docker.io
        insecure: true
        certs: []
        direct: false
      proxies:
      - regx: blobs/sha256.*
      - regx: .*amazonaws.*

manager:
  replicas: 1
  metrics:
    enable: true
  config:
    verbose: true
    pprofPort: 18066

jaeger:
  enable: true
```

使用该配置文件创建 dragonfly 集群：

```
$ helm repo add dragonfly https://dragonflyoss.github.io/helm-charts/
$ helm install --wait --create-namespace --namespace dragonfly-system dragonfly dragonfly/dragonfly -f charts-config.yaml
LAST DEPLOYED: Mon Sep  4 10:24:55 2023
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

检查 dragonfly 是否部署成功：

```
$ kubectl get po -n dragonfly-system
NAME                                 READY   STATUS    RESTARTS      AGE
dragonfly-dfdaemon-7r2cn             1/1     Running   0          3m31s
dragonfly-dfdaemon-fktl4             1/1     Running   0          3m31s
dragonfly-jaeger-c7947b579-2xk44     1/1     Running   0          3m31s
dragonfly-manager-5d4f444c6c-wq8d8   1/1     Running   0          3m31s
dragonfly-mysql-0                    1/1     Running   0          3m31s
dragonfly-redis-master-0             1/1     Running   0          3m31s
dragonfly-redis-replicas-0           1/1     Running   0          3m31s
dragonfly-redis-replicas-1           1/1     Running   0          3m5s
dragonfly-redis-replicas-2           1/1     Running   0          2m44s
dragonfly-scheduler-0                1/1     Running   0          3m31s
dragonfly-seed-peer-0                1/1     Running   0          3m31s
```

#### 暴露 Proxy 服务端口

创建 dfstore.yaml 配置，暴露 Dragonfly Peer 的 HTTP 代理监听的端口。默认端口是 65001，把 targetPort 设为 65001。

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

创建 service：

```
kubectl --namespace dragonfly-system apply -f dfstore.yaml
```

把请求转发到 Dragonfly Peer 的 HTTP 代理：

```
kubectl --namespace dragonfly-system port-forward service/dfstore 65001:65001
```

## 安装 Dragonfly Endpoint 插件

### 为 Dragonfly Endpoint 配置设置环境变量

创建 config.json 配置，并把 `DRAGONFLY_ENDPOINT_CONFIG` 环境变量设置为 config.json 的文件路径。

```
export DRAGONFLY_ENDPOINT_CONFIG=/etc/dragonfly-endpoint/config.json
```

默认配置路径是：

- linux：/etc/dragonfly-endpoint/config.json
- darwin：~/.dragonfly-endpoint/config.json

### Dragonfly Endpoint 配置

创建 config.json 配置，为 S3 配置 Dragonfly Endpoint，配置如下：

```
{
"addr": "http://127.0.0.1:65001",
"header": {
},
"filter": [
"X-Amz-Algorithm",
"X-Amz-Credential",
    "X-Amz-Date",
  "X-Amz-Expires",
  "X-Amz-SignedHeaders",
  "X-Amz-Signature"
],
"object_storage": {
"type": "s3",
"bucket_name": "your_s3_bucket_name",
"region": "your_s3_access_key",
"access_key": "your_s3_access_key",
"secret_key": "your_s3_access_key"
}
}
```

- addr：Dragonfly Peer 的 HTTP 代理地址。
- header：向请求中添加请求头。
- filter：用于生成唯一任务，并过滤掉 URL 中多余的查询参数。
- object_storage：对象存储配置，type 可以是 s3、oss、abs、gcs，详情参考对象存储配置。

在配置的 filter 中，使用不同对象存储时要设置不同的值：

| 类型 | 取值 |
| --- | --- |
| OSS | "Expires&Signature&ns" |
| S3 | "X-Amz-Algorithm&X-Amz-Credential&X-Amz-Date&X-Amz-Expires&X-Amz-SignedHeaders&X-Amz-Signature" |
| OBS | "X-Amz-Algorithm&X-Amz-Credential&X-Amz-Date&X-Obs-Date&X-Amz-Expires&X-Amz-SignedHeaders&X-Amz-Signature" |

> 💡 **译注**：`filter` 这一段是整个插件最容易踩的坑，原因在于预签名 URL。对象存储返回的签名 URL 每次都不一样（`X-Amz-Date`、`X-Amz-Signature` 都在变），而 Dragonfly 判断「这是不是同一个任务、能不能命中缓存」靠的是 URL 指纹。如果不把这些签名参数过滤掉，同一个模型文件在每次请求里都会被算成一个全新任务，P2P 缓存永远不命中，等于退化成了普通的直连下载——插件装好了却一点也没加速。所以 filter 必须与该对象存储实际携带的参数严格对应。

#### 对象存储配置

除 S3 之外，Dragonfly Endpoint 插件还支持 OSS、GCS 和 ABS。不同对象存储的配置如下：

OSS（Object Storage Service）

```
{
  "addr": "http://127.0.0.1:65001",
  "header": {},
  "filter": ["Expires", "Signature"],
  "object_storage": {
    "type": "oss",
    "bucket_name": "your_oss_bucket_name",
    "endpoint": "your_oss_endpoint",
    "access_key_id": "your_oss_access_key_id",
    "access_key_secret": "your_oss_access_key_secret"
  }
}
```

GCS（Google Cloud Storage）

```
{
  "addr": "http://127.0.0.1:65001",
  "header": {},
  "object_storage": {
    "type": "gcs",
    "bucket_name": "your_gcs_bucket_name",
    "project_id": "your_gcs_project_id",
    "service_account_path": "your_gcs_service_account_path"
  }
}
```

ABS（Azure Blob Storage）

```
{
  "addr": "http://127.0.0.1:65001",
  "header": {},
  "object_storage": {
    "type": "abs",
    "account_name": "your_abs_account_name",
    "account_key": "your_abs_account_key",
    "container_name": "your_abs_container_name"
  }
}
```

## TorchServe 集成 Dragonfly Endpoint 插件

详细安装文档请参考 [TorchServe 文档](https://pytorch.org/serve/)。

{{< figure src="/images/posts/cncf/628-torchserve-accelerates-the-distribution-of-models-based-on-dragonfly/02-install-options.svg"
    caption="两条安装路径的差异：二进制方式要自己用 Java 11 编出插件 jar 并挂进 plugins-path，容器方式则直接用已打包插件的官方镜像挂载配置。" >}}

### 二进制安装

#### 前置条件

| 名称 | 版本 | 文档 |
| --- | --- | --- |
| Python | 3.8.0+ | <https://www.python.org/> |
| TorchServe | 0.4.0+ | [pytorch.org/serve/](https://pytorch.org/serve/) |
| Java | 11 | <https://openjdk.org/projects/jdk/11/> |

安装 TorchServe 依赖与 torch-model-archiver：

```
python ./ts_scripts/install_dependencies.py
conda install torchserve torch-model-archiver torch-workflow-archiver -c pytorch
```

克隆 TorchServe 仓库：

```
git clone https://github.com/pytorch/serve.git
cd serve
```

创建 [model-store](https://pytorch.org/serve/getting_started.html?highlight=model+store) 目录用于存放模型：

```
mkdir model-store
chmod 777 model-store
```

创建 [plugins-path](https://github.com/pytorch/serve/tree/master/plugins/docs) 目录用于存放插件的二进制文件：

```
mkdir plugins-path
```

#### 打包 Dragonfly Endpoint 插件

克隆 dragonfly-endpoint 仓库：

```
git clone https://github.com/dragonflyoss/dragonfly-endpoint.git
```

构建 dragonfly-endpoint 项目，在 build/libs 目录下生成文件：

```
cd ./dragonfly-endpoint
gradle shadowJar
```

**注意：** 受 TorchServe 的 JVM 限制，Gradle 使用的最佳 Java 版本是 11，更高的版本会导致插件解析失败。

把 Jar 文件移动到 plugins-path 目录：

```
mv build/libs/dragonfly_endpoint-1.0-all.jar  <your plugins-path>
```

准备插件配置 config.json，并使用 S3 作为对象存储：

```
{
"addr": "http://127.0.0.1:65001",
"header": {
},
"filter": [
"X-Amz-Algorithm",
"X-Amz-Credential",
    "X-Amz-Date",
  "X-Amz-Expires",
  "X-Amz-SignedHeaders",
  "X-Amz-Signature"
],
"object_storage": {
"type": "s3",
"bucket_name": "your_s3_bucket_name",
"region": "your_s3_access_key",
"access_key": "your_s3_access_key",
"secret_key": "your_s3_access_key"
}
}
```

为配置设置环境变量：

```
export DRAGONFLY_ENDPOINT_CONFIG=/etc/dragonfly-endpoint/config.json
```

`--model-store` 指定前面创建好的存放模型的目录，`--plugins-path` 指定前面创建好的存放插件的目录。带上 Dragonfly Endpoint 插件启动 TorchServe：

```
torchserve --start --model-store <path-to-model-store-file> --plugins-path=<path-to-plugin-jars>
```

#### 验证

准备模型。从 [Model ZOO](https://pytorch.org/serve/model_zoo.html#) 下载一个模型，或者参考 [Torch Model archiver for TorchServe](https://github.com/pytorch/serve/tree/master/model-archiver) 打包一个模型。这里用 squeezenet1_1_scripted.mar 模型来验证：

```
wget https://torchserve.pytorch.org/mar_files/squeezenet1_1_scripted.mar
```

把模型上传到对象存储。上传模型到 S3 的详细说明请参考 [S3](https://aws.amazon.com/s3/?nc1=h_ls)。

```
# Download the command line tool
pip install awscli
# Configure the key as prompted
aws configure
# Upload file
aws s3 cp < local file path > s3://< bucket name >/< Target path >
```

TorchServe 插件名为 dragonfly，插件 API 的细节请参考 [TorchServe Register API](https://pytorch.org/serve/management_api.html#register-a-model)。不支持 url 参数，改为使用 file_name 参数，即要下载的模型文件名。

下载模型：

```
curl -X POST  "http://localhost:8081/dragonfly/models?file_name=squeezenet1_1.mar"
```

验证模型下载成功：

```
{
"Status": "Model "squeezenet1_1" Version: 1.0 registered with 0 initial workers. Use scale workers API to add workers for the model."
}
```

为推理添加模型 worker：

```
curl -v -X PUT "http://localhost:8081/models/squeezenet1_1?min_worker=1"
```

检查 worker 数量是否增加：

```
* About to connect() to localhost port 8081 (#0)
*   Trying ::1...
* Connected to localhost (::1) port 8081 (#0)
> PUT /models/squeezenet1_1?min_worker=1 HTTP/1.1
> User-Agent: curl/7.29.0
> Host: localhost:8081
> Accept: */*
>
< HTTP/1.1 202 Accepted
< content-type: application/json
< x-request-id: 66761b5a-54a7-4626-9aa4-12041e0e4e63
< Pragma: no-cache
< Cache-Control: no-cache; no-store, must-revalidate, private
< Expires: Thu, 01 Jan 1970 00:00:00 UTC
< content-length: 47
< connection: keep-alive
<
{
  "status": "Processing worker updates..."
}
* Connection #0 to host localhost left intact
```

调用推理 API：

```
# Prepare pictures that require reasoning.
curl -O  https://raw.githubusercontent.com/pytorch/serve/master/docs/images/kitten_small.jpg
curl -O  https://raw.githubusercontent.com/pytorch/serve/master/docs/images/dogs-before.jpg

# Call inference API.
curl http://localhost:8080/predictions/squeezenet1_1 -T kitten_small.jpg -T dogs-before.jpg
```

检查响应是否成功：

```
{
  "lynx": 0.5455784201622009,
  "tabby": 0.2794168293476105,
  "Egyptian_cat": 0.10391931980848312,
  "tiger_cat": 0.062633216381073,
  "leopard": 0.005019133910536766
}
```

### 用 Docker 安装 TorchServe

#### Docker 配置

拉取带插件的 dragonflyoss/dragonfly-endpoint 镜像。下面是 TorchServe CPU 版本的示例，可参考 [Dockerfile](https://github.com/dragonflyoss/dragonfly-endpoint/blob/main/images/Dockerfile)。

```
docker pull dragonflyoss/dragonfly-endpoint
```

创建 [model-store](https://pytorch.org/serve/getting_started.html?highlight=model+store) 目录用于存放模型文件：

```
mkdir model-store
chmod 777 model-store
```

准备插件配置 config.json，并使用 S3 作为对象存储：

```
{
"addr": "http://127.0.0.1:65001",
"header": {
},
"filter": [
"X-Amz-Algorithm",
"X-Amz-Credential",
    "X-Amz-Date",
  "X-Amz-Expires",
  "X-Amz-SignedHeaders",
  "X-Amz-Signature"
],
"object_storage": {
"type": "s3",
"bucket_name": "your_s3_bucket_name",
"region": "your_s3_access_key",
"access_key": "your_s3_access_key",
"secret_key": "your_s3_access_key"
}
}
```

为配置设置环境变量：

```
export DRAGONFLY_ENDPOINT_CONFIG=/etc/dragonfly-endpoint/config.json
```

挂载 model-store 与 dragonfly-endpoint 配置目录，运行容器：

```
# 使用环境变量的配置路径
sudo docker run --rm -it --network host -v $(pwd)/model-store:/home/model-server/model-store  -v ${DRAGONFLY_ENDPOINT_CONFIG}:${DRAGONFLY_ENDPOINT_CONFIG} dragonflyoss/dragonfly-endpoint:latest
```

#### 验证

准备模型。从 [Model ZOO](https://pytorch.org/serve/model_zoo.html#) 下载一个模型，或者参考 [Torch Model archiver for TorchServe](https://github.com/pytorch/serve/tree/master/model-archiver) 打包一个模型。这里用 squeezenet1_1_scripted.mar 模型来验证：

```
wget https://torchserve.pytorch.org/mar_files/squeezenet1_1_scripted.mar
```

把模型上传到对象存储。上传模型到 S3 的详细说明请参考 [S3](https://aws.amazon.com/s3/?nc1=h_ls)。

```
# Download the command line tool
pip install awscli
# Configure the key as prompted
aws configure
# Upload file
aws s3 cp < local file path > s3://< bucket name >/< Target path >
```

TorchServe 插件名为 dragonfly，插件 API 的细节请参考 [TorchServe Register API](https://pytorch.org/serve/management_api.html#register-a-model)。不支持 url 参数，改为使用 file_name 参数，即要下载的模型文件名。

下载模型：

```
curl -X POST  "http://localhost:8081/dragonfly/models?file_name=squeezenet1_1.mar"
```

验证模型下载成功：

```
{
"Status": "Model "squeezenet1_1" Version: 1.0 registered with 0 initial workers. Use scale workers API to add workers for the model."
}
```

为推理添加模型 worker：

```
curl -v -X PUT "http://localhost:8081/models/squeezenet1_1?min_worker=1"
```

检查 worker 数量是否增加：

```
* About to connect() to localhost port 8081 (#0)
*   Trying ::1...
* Connected to localhost (::1) port 8081 (#0)
> PUT /models/squeezenet1_1?min_worker=1 HTTP/1.1
> User-Agent: curl/7.29.0
> Host: localhost:8081
> Accept: */*
>
< HTTP/1.1 202 Accepted
< content-type: application/json
< x-request-id: 66761b5a-54a7-4626-9aa4-12041e0e4e63
< Pragma: no-cache
< Cache-Control: no-cache; no-store, must-revalidate, private
< Expires: Thu, 01 Jan 1970 00:00:00 UTC
< content-length: 47
< connection: keep-alive
<
{
  "status": "Processing worker updates..."
}
* Connection #0 to host localhost left intact
```

调用推理 API：

```
# Prepare pictures that require reasoning.
curl -O  https://raw.githubusercontent.com/pytorch/serve/master/docs/images/kitten_small.jpg
curl -O  https://raw.githubusercontent.com/pytorch/serve/master/docs/images/dogs-before.jpg

# Call inference API.
curl http://localhost:8080/predictions/squeezenet1_1 -T kitten_small.jpg -T dogs-before.jpg
```

检查响应是否成功：

```
{
  "lynx": 0.5455784201622009,
  "tabby": 0.2794168293476105,
  "Egyptian_cat": 0.10391931980848312,
  "tiger_cat": 0.062633216381073,
  "leopard": 0.005019133910536766
}
```

## 性能测试

测试集成 Dragonfly P2P 之后，通过 TorchServe API 在单机上做模型下载的性能。受机器自身网络环境的影响，实际下载时间并不重要，但不同场景下下载时间增长的比值非常重要。

- TorchServe API：使用对象存储提供的签名 URL 直接下载模型。
- TorchServe API & Dragonfly 冷启动：通过 Dragonfly P2P 网络下载模型，且没有缓存命中。
- 命中远端 Peer：通过 Dragonfly P2P 网络下载模型，并命中远端 peer 的缓存。
- 命中本地 Peer：通过 Dragonfly P2P 网络下载模型，并命中本地 peer 的缓存。

测试结果表明，TorchServe 与 Dragonfly 的集成能有效缩短文件下载时间。需要注意，这次测试是单机测试，这意味着在缓存命中的情况下，性能受限于磁盘。如果把 Dragonfly 部署到多台机器上做 P2P 下载，模型下载速度会更快。

## 链接

### Dragonfly 社区

- 网站：<https://d7y.io/>
- GitHub 仓库：<https://github.com/dragonflyoss/Dragonfly2>
- Slack 频道：[CNCF Slack](https://slack.cncf.io/) 上的 [#dragonfly](https://cloud-native.slack.com/messages/dragonfly/)
- 讨论组：[dragonfly-discuss@googlegroups.com](mailto:dragonfly-discuss@googlegroups.com)
- Twitter：[@dragonfly_oss](https://twitter.com/dragonfly_oss)

### PyTorch

- 网站：<https://pytorch.org/>
- GitHub 仓库：<https://github.com/pytorch/pytorch>
- TorchServe 文档：<https://pytorch.org/serve/>
- TorchServe GitHub 仓库：<https://github.com/pytorch/serve>

---

## 总结

- **收益来自「回源只发生一次」**：Dragonfly 并没有让对象存储变快，而是把 N 个副本的重复下载合并成一次回源加集群内横向分发；副本数越多、模型越大，收益越明显。
- **插件是刻意的设计选择**：不动 TorchServe 的核心代码，用 `--plugins-path` 挂一个 jar 就接入 P2P；代价是必须照顾 TorchServe 的 JVM 限制（Java 11）和一份独立的 `config.json`。
- **`filter` 决定插件是否真的生效**：预签名 URL 的参数每次都变，不过滤就会退化成直连下载。装完插件后如果速度没变化，第一个该检查的就是这里，以及 `addr` 是否指向正确的 65001 代理。
- **单机测试不能当容量结论**：缓存命中受磁盘限制，单机测出来的只是「省了回源时间」，多机 P2P 才是真正的带宽摊薄。
- **落地前要算的账**：Dragonfly 自身要跑 scheduler、manager、dfdaemon、seed peer 一整套组件（示例里还带 MySQL、Redis、Jaeger），小集群里这套开销可能超过省下的带宽——它更适合模型大、副本多、启动风暴明显的推理集群。
