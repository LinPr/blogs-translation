# Dragonfly 借助 Git LFS 加速大文件分发

> 原文标题：Dragonfly accelerates distribution of large files with Git LFS
> 原文链接：https://www.cncf.io/blog/2024/01/15/dragonfly-accelerates-distribution-of-large-files-with-git-lfs/
> 发布日期：2024-01-15

---

## 核心要点

- Git LFS 用小的指针文件替换仓库里的二进制大文件，但内容仍然存在对象存储上，**不解决「同一个文件被 N 个客户端各下载一次」带来的带宽上限**。
- Dragonfly 通过把 Git LFS 的 HTTP 下载请求代理到 dfdaemon 的 Peer Proxy（示例端口 65001），把流量导入 P2P 网络来消除这个带宽瓶颈。
- 关键配置是两处：`proxy.proxies.regx` 加上 `github-cloud.githubusercontent.com` 规则；`proxy.defaultFilter` 过滤 `X-Amz-*` 签名参数，否则同一个文件会因为签名不同而生成不同的 task id。
- 落地条件不高：Kubernetes 1.20+ 与 Helm 3.8+ 即可，用 kind 单机就能完整复现整条链路。
- 实测对比四组场景（原生 LFS / 冷启动 / 命中远端 peer 缓存 / 命中本地 peer 缓存），命中缓存可以显著降低下载耗时；单机测试时瓶颈会落到磁盘上，多机 P2P 会更快。

## 导读

Git LFS 解决了「Git 仓库不该装大文件」的问题，但没解决「同一个 5 MB 文件被一百个人各拉一次」的问题——那部分带宽依然由内容存储承担。这篇文章给出一条很直接的补丁：把 Git 的 HTTP 代理指向 Dragonfly 的 dfdaemon，让 LFS 的下载走进 P2P 网络。文中最有价值的细节是「为什么要过滤 `X-Amz-*` 查询参数」——带签名的下载 URL 每次都不一样，不归一化就没法生成稳定的任务标识，P2P 复用也就无从谈起。照着文中的 kind 配置跑一遍，你可以在一台机器上完整观察从回源到 peer 分发的全流程。

---

## 什么是 Git LFS？

[Git LFS（Large File Storage）](https://git-lfs.com/) 是 Git 的一个开源扩展，让用户能在 Git 仓库中更高效地处理大文件。Git 是一个主要为源码等文本文件设计的版本控制系统，处理音频、视频、数据集、图形等大型二进制文件时会变得低效。这些文件会显著增大仓库体积，让克隆和拉取操作变慢。

Git LFS 的应对方式是把这些大文件存放在独立服务器上，并在 Git 仓库中用小的占位文件（指针）替换它们。当用户克隆或拉取仓库时，Git LFS 按需从 LFS 服务器获取大文件，而不是在初次克隆时把所有大文件都下载下来。规范参见 [Git LFS Specification](https://github.com/git-lfs/git-lfs/blob/main/docs/spec.md)。该服务器基于 HTTP 协议实现，参见 [Git LFS API](https://github.com/git-lfs/git-lfs/tree/main/docs/api)。通常 Git LFS 的内容存储使用对象存储来存放大文件。

### Git LFS 的使用场景

#### 用 Git LFS 管理大文件

GitHub 和 GitLab 通常基于 Git LFS 管理大文件。

- GitHub 对 Git LFS 的使用参见 [About Git Large File Storage](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage)。
- GitLab 对 Git LFS 的使用参见 [Git Large File Storage](https://docs.gitlab.com/ee/topics/git/lfs/)。

#### 用 Git LFS 管理 AI 模型与数据集

AI 领域的模型与数据集大文件通常也基于 Git LFS 管理。[Hugging Face Hub](https://huggingface.co/) 与 [ModelScope Hub](https://modelscope.cn/) 都基于 Git LFS 管理模型与数据集。

- Hugging Face Hub 对 Git LFS 的使用参见 [Getting Started with Repositories](https://huggingface.co/docs/hub/repositories-getting-started)。
- ModelScope Hub 对 Git LFS 的使用参见 [Getting Started with ModelScope](https://modelscope.cn/docs/ModelScope%20Hub%E4%BD%BF%E7%94%A8%E6%96%87%E6%A1%A3)。

Hugging Face Hub 的 Python 库实现了对模型与数据集的 Git LFS 下载。它的分发加速同样基于 Dragonfly，参见 [Hugging Face accelerates distribution of models and datasets based on Dragonfly](https://www.cncf.io/blog/2023/11/16/hugging-face-accelerates-distribution-of-models-and-datasets-based-on-dragonfly/)。

## Dragonfly 消除 Git LFS 内容存储的带宽限制

本文会带你体验如何把 Dragonfly 与 Git LFS 配合使用。下载大文件时，文件体积大、同时下载的服务多，存储的带宽就会触顶，下载随之变慢。

Dragonfly 可以借助 P2P 技术消除存储的带宽限制，从而加速大文件下载。

下图对比了原生 Git LFS 链路与接入 Dragonfly 后的差别：

{{< figure src="/images/posts/cncf/670-dragonfly-accelerates-distribution-of-large-files-with-git-lfs/01-compare.svg"
    caption="原生 LFS 里每个客户端都是一次独立回源，带宽随下载人数线性增长；接入 Dragonfly 后同一对象只回源一次，其余流量在 peer 之间分发。" >}}

## Dragonfly 如何加速 Git LFS 下载

做法是把 Git LFS 的 HTTP 文件下载请求代理到 Dragonfly Peer Proxy，让文件下载流量进入 P2P 网络。以下操作以 GitHub LFS 为例。

### 获取 Git LFS 的内容存储地址

给 git clone 加上 `GIT_CURL_VERBOSE=1` 打印详细日志，从中拿到 Git LFS 内容存储的地址。

```
GIT_CURL_VERBOSE=1 git clone git@github.com:{YOUR-USERNAME}/{YOUR-REPOSITORY}.git
```

在日志里搜索 `trace git-lfs` 关键字，就能看到 Git LFS 下载文件的记录。注意日志中 `actions` 与 `download` 的内容。

```
15:31:04.848308 trace git-lfs: HTTP: {"objects":[{"oid":"c036cbb7553a909f8b8877d4461924307f27ecb66cff928eeeafd569c3887e29","size":5242880,"actions":{"download":{"href":"https://github-cloud.githubusercontent.com/alambic/media/376919987/c0/36/c036cbb7553a909f8b8877d4461924307f27ecb66cff928eeeafd569c3887e29?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Credential=REDACTED（原文公开示例值，已省略）%2F20231221%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20231221T073104Z&X-Amz-Expires=3600&X-Amz-Signature=4dc757dff0ac96eac3f0cd2eb29ca887035d3a6afba41cb10200ed0aa22812fa&15:31:04.848403 trace git-lfs: HTTP: X-Amz-SignedHeaders=host&actor_id=15955374&key_id=0&repo_id=392935134&token=1","expires_at":"2023-12-21T08:31:04Z","expires_in":3600}}}]}
```

下载 URL 可以在对象内的 `actions.download.href` 找到。你会发现 GitHub LFS 的内容实际上存放在 `github-cloud.githubusercontent.com`。查询参数中包括 `X-Amz-Algorithm`、`X-Amz-Credential`、`X-Amz-Date`、`X-Amz-Expires`、`X-Amz-Signature` 与 `X-Amz-SignedHeaders`。这些是 [AWS 认证请求参数](https://docs.aws.amazon.com/AmazonS3/latest/API/sigv4-query-string-auth.html)。这些查询参数的键稍后在配置 Dragonfly Peer Proxy 时会用到。

**关于 Git LFS 的关键信息：**

1. Git LFS 的内容存储地址是 `github-cloud.githubusercontent.com`。
2. 下载 URL 的查询参数包括 `X-Amz-Algorithm`、`X-Amz-Credential`、`X-Amz-Date`、`X-Amz-Expires`、`X-Amz-Signature` 与 `X-Amz-SignedHeaders`。

### 安装

#### 前置条件

| 名称 | 版本 | 文档 |
| --- | --- | --- |
| Kubernetes cluster | 1.20+ | [kubernetes.io](https://kubernetes.io/) |
| Helm | 3.8.0+ | [helm.sh](https://helm.sh/) |

**提示：** 如果没有可用于测试的 Kubernetes 集群，建议使用 [Kind](https://kind.sigs.k8s.io/)。

#### 安装 Dragonfly

基于 Kubernetes 集群的详细安装文档见 [quick-start-kubernetes](https://d7y.io/docs/next/getting-started/quick-start/kubernetes/)。

##### 准备 Kubernetes 集群

创建 kind 多节点集群配置文件 `kind-config.yaml`，内容如下：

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

##### 让 Kind 加载 Dragonfly 镜像

拉取 Dragonfly 最新镜像：

```
docker pull dragonflyoss/scheduler:latest  
docker pull dragonflyoss/manager:latest  
docker pull dragonflyoss/dfdaemon:latest
```

让 kind 集群加载 Dragonfly 最新镜像：

```
kind load docker-image dragonflyoss/scheduler:latest  
kind load docker-image dragonflyoss/manager:latest  
kind load docker-image dragonflyoss/dfdaemon:latest
```

##### 基于 helm charts 创建 Dragonfly 集群

创建 helm charts 配置文件 `charts-config.yaml`。在 `dfdaemon.config.proxy.proxies.regx` 中加入 `github-cloud.githubusercontent.com` 规则，把 Git LFS 内容存储的 HTTP 文件下载转发到 P2P 网络。并在 `dfdaemon.config.proxy.defaultFilter` 中加入 `X-Amz-Algorithm`、`X-Amz-Credential`、`X-Amz-Date`、`X-Amz-Expires`、`X-Amz-Signature` 与 `X-Amz-SignedHeaders` 参数，用于过滤查询参数。Dragonfly 依据 URL 生成唯一 task id，因此必须过滤查询参数才能生成唯一的 task id。配置内容如下：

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
      defaultFilter: "X-Amz-Algorithm&X-Amz-Credential&X-Amz-Date&X-Amz-Expires&X-Amz-Signature&X-Amz-SignedHeaders"  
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
      - regx: github-cloud.githubusercontent.com.*  
  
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
NAME: dragonfly  
LAST DEPLOYED: Thu Dec 21 17:24:37 2023  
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

确认 Dragonfly 部署成功：

```
$ kubectl get po -n dragonfly-system  
NAME                                 READY   STATUS    RESTARTS       AGE  
dragonfly-dfdaemon-cttxz             1/1     Running   4 (116s ago)   2m51s  
dragonfly-dfdaemon-k62vd             1/1     Running   4 (117s ago)   2m51s  
dragonfly-jaeger-84dbfd5b56-mxpfs    1/1     Running   0              2m51s  
dragonfly-manager-5c598d5754-fd9tf   1/1     Running   0              2m51s  
dragonfly-mysql-0                    1/1     Running   0              2m51s  
dragonfly-redis-master-0             1/1     Running   0              2m51s  
dragonfly-redis-replicas-0           1/1     Running   0              2m51s  
dragonfly-redis-replicas-1           1/1     Running   0              106s  
dragonfly-redis-replicas-2           1/1     Running   0              78s  
dragonfly-scheduler-0                1/1     Running   0              2m51s  
dragonfly-seed-peer-0                1/1     Running   1 (37s ago)    2m51s  
```

创建 peer 服务配置文件 `peer-service-config.yaml`，内容如下：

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

用该配置创建 peer 服务：

```
kubectl apply -f peer-service-config.yaml
```

### 让 Git LFS 通过 Dragonfly 下载大文件

通过 Git 配置把 Git LFS 的下载请求代理到 Dragonfly Peer Proxy（`http://127.0.0.1:65001`）。需要设置的 Git 配置包括 `http.proxy`、`lfs.transfer.enablehrefrewrite` 与 `url.{YOUR-LFS-CONTENT-STORAGE}.insteadOf` 三类属性。

```
git config --global http.proxy http://127.0.0.1:65001  
git config --global lfs.transfer.enablehrefrewrite true  
git config --global url.http://github-cloud.githubusercontent.com/.insteadOf https://github-cloud.githubusercontent.com/
```

通过 Dragonfly Peer Proxy 把 Git LFS 下载请求转发进 P2P 网络，然后克隆包含大文件的仓库。

```
git clone git@github.com:{YOUR-USERNAME}/{YOUR-REPOSITORY}.git
```

### 验证大文件确实经由 Dragonfly 下载

执行以下命令：

```
# find pods  
kubectl -n dragonfly-system get pod -l component=dfdaemon  
# find logs  
pod_name=dfdaemon-xxxxx  
kubectl -n dragonfly-system exec -it ${pod_name} -- grep "peer task done" /var/log/dragonfly/daemon/core.log
```

输出示例：

```
2023-12-21T16:55:20.495+0800INFOpeer/peertask_conductor.go:1326peer task done, cost: 2238ms{"peer": "30.54.146.131-15874-f6729352-950e-412f-b876-0e5c8e3232b1", "task": "70c644474b6c986e3af27d742d3602469e88f8956956817f9f67082c6967dc1a", "component": "PeerTask", "trace": "35c801b7dac36eeb0ea43a58d1c82e77"}
```

整条请求路径如下：

{{< figure src="/images/posts/cncf/670-dragonfly-accelerates-distribution-of-large-files-with-git-lfs/02-request-path.svg"
    caption="Git 的 http.proxy 把 LFS 下载交给 dfdaemon，dfdaemon 依据 regx 接管域名并把 URL 归一化成 task id，再由 P2P 网络决定是互相传输还是回源。" >}}

## 性能测试

测试 Git LFS 与 Dragonfly P2P 集成之后单机大文件下载的性能。受机器自身网络环境影响，实际的下载耗时并不重要，真正重要的是不同场景下下载耗时增长的比例。

- Git LFS：直接用 Git LFS 下载大文件。
- Git LFS & Dragonfly Cold Boot：经由 Dragonfly P2P 网络用 Git LFS 下载大文件，且没有缓存命中。
- Hit Dragonfly Remote Peer Cache：经由 Dragonfly P2P 网络用 Git LFS 下载大文件，命中远端 peer 缓存。
- Hit Dragonfly Remote Local Cache：经由 Dragonfly P2P 网络用 Git LFS 下载大文件，命中本地 peer 缓存。

测试结果表明，Git LFS 与 Dragonfly P2P 的集成能有效缩短文件下载时间。需要注意的是，这次测试是单机测试，也就是说在命中缓存的情况下，性能瓶颈落在磁盘上。如果把 Dragonfly 部署到多台机器上做 P2P 下载，大文件的下载速度会更快。

> 💡 **译注**：为什么一定要过滤 `X-Amz-*` 参数？Git LFS 的下载 URL 带 AWS SigV4 签名，同一文件在不同时间、不同用户手里拿到的 URL 中 `X-Amz-Date`、`X-Amz-Signature` 都不一样。Dragonfly 以 URL 生成 task id，如果原样使用，每次签名变化都会被视为一个全新任务，P2P 缓存永远命中不了——这既是缓存失效的原因，也是集群里任务数暴涨的原因。

## 链接

### Dragonfly 社区

- 网站：<https://d7y.io/>
- GitHub 仓库：<https://github.com/dragonflyoss/Dragonfly2>
- Slack 频道：[CNCF Slack](https://slack.cncf.io/) 上的 [#dragonfly](https://cloud-native.slack.com/messages/dragonfly/)
- 讨论组：[dragonfly-discuss@googlegroups.com](mailto:dragonfly-discuss@googlegroups.com)
- Twitter：[@dragonfly_oss](https://twitter.com/dragonfly_oss)

### Git LFS

- 网站：<https://git-lfs.com/>
- GitHub 仓库：<https://github.com/git-lfs/git-lfs>
- 文档：<https://github.com/git-lfs/git-lfs/tree/main/docs>

## 总结

- Git LFS 的优化目标是仓库体积与克隆体验，代价是把带宽压力转移到了内容存储；并发下载的人越多，这个瓶颈越明显，P2P 正好补上这一段。
- 接入方式极轻量：不改 Git 协议、不改 LFS 客户端，只配三条 `git config`（`http.proxy`、`lfs.transfer.enablehrefrewrite`、`url.*.insteadOf`），再加一条 dfdaemon 的 `proxies.regx` 规则。
- 最容易踩的坑是 task id 不稳定：带签名的下载 URL 必须用 `defaultFilter` 把 `X-Amz-*` 参数剥掉，否则缓存永不命中、任务数还会暴涨。
- 验证手段很直接：在 dfdaemon 日志里 `grep "peer task done"`，看得到 `cost` 与 `task` 字段就说明流量确实进了 P2P 网络。
- 单机测试会低估收益：缓存命中时瓶颈会落到本地磁盘，真正体现 P2P 优势的是多机部署下的跨节点分发。
