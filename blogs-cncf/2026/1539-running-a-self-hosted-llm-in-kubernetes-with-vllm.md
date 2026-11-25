# 用 vLLM 在 Kubernetes 里跑自托管 LLM

> 原文标题：Running a self-hosted LLM in Kubernetes with vLLM
> 原文链接：https://www.cncf.io/blog/2026/07/16/running-a-self-hosted-llm-in-kubernetes-with-vllm/
> 发布日期：2026-07-16
> 原文作者：Matt Kereczman（LINBIT）

---

## 核心要点

- 自托管 LLM 不是替代托管 API，而是互补选项：高请求量下的成本可预测性、对延迟的控制、以及为满足合同或监管要求而把数据留在域内。
- vLLM 的关键特性是暴露 OpenAI 兼容的 REST API，任何已经在调用 OpenAI SDK 的代码（LangChain、LlamaIndex、自研）只需改 URL 就能指向自托管实例——这也是混合架构能成立的前提。
- 实验配置：CPU-only 的 Kubernetes 集群 + LINSTOR（DRBD 之上的开源软件定义存储）提供双副本、thin-provisioned LVM 持久卷，模型选 `meta-llama/Llama-3.2-1B-Instruct`（约 2.5GB）。
- 把容器挂载点 `/root/.cache/huggingface` 用 PVC 兜住，模型只需从 Hugging Face 下载一次，pod 重启不再重下；副本由 DRBD 保证，卷本身不是单点。
- 一个实操坑：即使在纯 CPU 部署里，vLLM 的 `--gpu-memory-utilization` 仍控制内存预留强度，默认 92% 会导致启动失败，示例中调到 0.80 才够留出头部空间。
- 下一步方向：加 GPU 节点、用私有数据继续训练，或引入 llm-d 这类推理路由器，按成本/延迟/能力在本地部署与托管 API 之间分流。

## 导读

这是一篇带完整 YAML 的实验记录：在 Kubernetes 里用 vLLM 起一个自托管推理服务，模型权重放在 LINSTOR 提供的持久卷上。作者先讲清楚为什么会有团队选自托管（成本、延迟、数据驻留），再说明为什么 vLLM 适合做这件事（OpenAI 兼容 API 让混合架构可落地）。正文按「准备 → 部署 → 测试 → 暂停」四步走，每一步都给了可直接 `kubectl apply` 的清单，并标出两个真实踩过的坑：Hugging Face 的 gated 模型授权、以及纯 CPU 环境下内存预留参数导致的启动失败。读完你可以在自己的实验集群里复现一套最小可用的自托管推理栈。

---

在自有环境里跑大语言模型（LLM）工作负载，是团队在托管 API 服务之外会采用的几种模式之一。托管 API 服务很方便，也适合很多工作负载。自托管是一个互补选项，一些团队会出于这些原因选择它：在高请求量下成本更可预测、对延迟有更多控制、以及把数据驻留控制在某个范围内以满足合同或监管要求。混合做法（高流量或敏感工作负载跑本地开源模型，而那些能从中获益的任务走托管 API 调用）是一个务实的中间地带，把两者结合起来。本文记录了在 Kubernetes 实验环境中搭起这样一套自托管推理栈需要做哪些事。在这个例子里，我们选择用 vLLM 做推理，用 LINSTOR® 做持久存储。

## vLLM 背景

vLLM 是一个高性能的开源大语言模型推理引擎，设计目标是在集群环境中高效地服务大量并发请求。

对本文这个用例来说，vLLM 的一个重要特性是它暴露了 OpenAI 兼容的 REST API。任何已经在跟 OpenAI API 对话的东西（LangChain、LlamaIndex，或你自己调用 OpenAI SDK 的代码），只需要改一个 URL 就能指向自托管的 vLLM 实例。正是这个兼容性，让前面描述的混合架构成为一个可行的替代方案。

## 环境概览

本文的步骤使用一个 Kubernetes 集群，由 LINSTOR 通过 LINSTOR Container Storage Interface（CSI）驱动提供持久存储。Kubernetes 是整个栈的编排层，存储集成遵循云原生生态通用的标准 CSI。LINSTOR 是一个基于 DRBD® 构建的开源软件定义存储方案，提供跨节点的复制块存储。复制存储很适合存放大型模型权重文件——这些东西需要在 pod 重启和节点故障后依然存在。

本文使用的模型是 `meta-llama/Llama-3.2-1B-Instruct`，出自 Meta 的一个小而能干的模型，已经过微调以遵循用户指令。1B 参数让它足够轻，可以在 CPU 上运行（这对一个没有专用 GPU 节点的实验环境很重要），同时仍然足以用来验证这套环境。

## 前置条件

在 Kubernetes 里部署任何东西之前，你需要先拿到模型本身。Meta Llama 模型在 Hugging Face 上是 gated 的，意味着你必须先申请访问权限才能下载。

1. 在 [huggingface.co](https://huggingface.co/) 创建一个账号。
2. 打开 [Llama-3.2-1B-Instruct 模型页面](https://huggingface.co/meta-llama/Llama-3.2-1B-Instruct)，提交访问申请。
3. 审批通过后，进入 Hugging Face 账号设置，创建一个带 *read* 权限的 access token。
4. 把这个 token 放在手边，下一节会用到。

你还需要把 LINSTOR 部署进 Kubernetes，并有一个 StorageClass，供 Kubernetes 工作负载申请 `PersistentVolumeClaim`。开源项目 [Piraeus Operator](https://github.com/piraeusdatastore/piraeus-operator) 可以把 LINSTOR 与 LINSTOR CSI 驱动部署进 Kubernetes，并附有配置文档。下一节里，你将基于一个名为 linstor-csi-lvm-thin-r2 的 LINSTOR StorageClass 创建 PersistentVolumeClaim。

## 部署

这次部署由三类 Kubernetes 资源组成：用于存模型的 `PersistentVolumeClaim`、存放 Hugging Face token 的 Secret，以及运行推理服务器的 Deployment 和 Service。

### 创建 PVC 与 Secret

PVC 使用 `linstor-csi-lvm-thin-r2` 这个 storage class，它会供给一个 thin-provisioned 的 LVM 卷，并在集群内保持两个副本。这既提供了冗余，也保证磁盘空间的高效使用——当模型权重很容易占用几十 GB 时，这两点都很重要。

容器的 mountPath 是 `/root/.cache/huggingface`。这是 vLLM 容器缓存已下载模型权重的位置。把这个路径架在持久卷上，模型就只会从 Hugging Face 下载一次，之后 pod 重启会完全跳过下载，因为这些文件会留在 LINSTOR 提供的持久存储上。

{{< figure src="/images/posts/cncf/1539-running-a-self-hosted-llm-in-kubernetes-with-vllm/01-model-storage-path.svg"
    caption="权重只在第一次启动时从 Hugging Face 落到 LINSTOR 卷上，此后每次重启都直接读本地副本；卷本身由 DRBD 双副本保护，不因单个节点故障丢失。" >}}

执行下面的命令来创建 PVC 和 Hugging Face token secret：

```
cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: vllm-models
spec:
  storageClassName: linstor-csi-lvm-thin-r2
  accessModes:
    - ReadWriteOnce
  volumeMode: Filesystem
  resources:
    requests:
      storage: 50Gi
---
apiVersion: v1
kind: Secret
metadata:
  name: hf-token-secret
type: Opaque
stringData:
  token: "REPLACE_WITH_YOUR_TOKEN"
EOF
```

❗ **重要：** 在应用这份配置之前，把 `REPLACE_WITH_YOUR_TOKEN` 换成你真实的 Hugging Face access token；如果你的 StorageClass 名字不同，也一并改掉。

### 部署 vLLM

执行下面的命令来部署 vLLM 推理服务器及其 service，改编自 [vLLM 的 Kubernetes 部署文档](https://docs.vllm.ai/en/latest/deployment/k8s/#deployment-with-cpus)：

```
VLLM_IMAGE=public.ecr.aws/q9t5s3a7/vllm-cpu-release-repo:latest
cat <<EOF | kubectl apply -f -
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vllm-server
spec:
  replicas: 1
  selector:
    matchLabels:
      app.kubernetes.io/name: vllm
  template:
    metadata:
      labels:
        app.kubernetes.io/name: vllm
    spec:
      containers:
      - name: vllm
        image: $VLLM_IMAGE
        command: ["/bin/sh", "-c"]
        args: [
          "vllm serve meta-llama/Llama-3.2-1B-Instruct --gpu-memory-utilization 0.80"
        ]
        env:
        - name: HF_TOKEN
          valueFrom:
            secretKeyRef:
              name: hf-token-secret
              key: token
        ports:
          - containerPort: 8000
        volumeMounts:
          - name: llama-storage
            mountPath: /root/.cache/huggingface
      volumes:
      - name: llama-storage
        persistentVolumeClaim:
          claimName: vllm-models
---
apiVersion: v1
kind: Service
metadata:
  name: vllm-server
spec:
  selector:
    app.kubernetes.io/name: vllm
  ports:
  - protocol: TCP
    port: 8000
    targetPort: 8000
  type: ClusterIP
EOF
```

📝 **注意：** 即使是在纯 CPU 部署上，vLLM 也会用 `--gpu-memory-utilization` 这个 flag 来控制它为处理请求预留内存的激进程度。不加这个 flag 时，vLLM 默认按可用内存的 92% 预留，这在我的测试环境里会导致启动失败。设成 0.80 后，我的环境里才有足够的头部空间让引擎成功初始化。

> 💡 **译注**：这个参数名里的 "gpu" 容易误导。vLLM 的显存/内存预算逻辑是一套统一的「KV cache 预算」算法：它先算出权重占用多少，再把剩下的可用空间按这个比例分给 KV cache 与 CUDA graph 等运行时结构。所以在 CPU 后端上它照样生效，只是「可用内存」变成了容器能看到的系统内存——而容器里的可用内存还要扣掉 page cache、驱动开销和操作系统本身，因此默认的 92% 往往就是擦线失败。调低它不是因为模型变小了，而是给运行时留出不确定的开销。

### 观察日志

首次启动要花几分钟。vLLM 需要从 Hugging Face 下载模型权重（这个模型大约 2.5GB）并初始化引擎。执行下面的命令跟踪日志。

`kubectl logs -f deployment/vllm-server`

看到类似 INFO: Application startup complete 的输出之后，就可以开始测试了。

## 测试部署

在集群内部测试最简单的方式是部署一个一次性的 curl pod。执行下面的命令创建一个。

```
cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: curl-client
  namespace: default
spec:
  containers:
  - name: curl
    image: curlimages/curl:latest
    command: ["sleep", "infinity"]
  restartPolicy: Never
EOF
```

在 pod 里启动一个交互式 shell：

`kubectl exec -it curl-client -- sh`

然后用集群内的 DNS 名称向 vLLM service 发一个请求：

```
curl http://vllm-server.default.svc.cluster.local:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "meta-llama/Llama-3.2-1B-Instruct",
    "messages": [
      {"role": "user", "content": "What is the capital of France?"}
    ]
  }'
```

如果一切正常，你会拿到一个熟悉的 OpenAI 格式响应：

```
{
  "choices": [
    {
      "message": {
        "role": "assistant",
        "content": "The capital of France is Paris."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 15,
    "completion_tokens": 9,
    "total_tokens": 24
  }
}
```

测试结束后，删掉 curl pod：

`kubectl delete pod curl-client`

## 暂停部署

如果你在排查问题时需要暂停部署，又不想丢掉 PVC 或配置，把副本数缩到零：

`kubectl scale deployment vllm-server --replicas=0`

💡 **提示：** 把部署缩到零会保留 PVC 和缓存的模型权重。再把部署扩回去时，模型不需要重新下载。

用下面的命令把它重新拉起来：

`kubectl scale deployment vllm-server --replicas=1`

## 结论

这个实验环境演示了基本模式：一个自托管 LLM 跑在 Kubernetes 里，背后是 LINSTOR 管理的复制持久存储，通过标准的 OpenAI 兼容 API 对外提供访问。把模型权重缓存到 LINSTOR 卷上意味着 pod 重启很快，而 DRBD 提供的复制意味着这个卷不是单点故障。

接下来，你可以尝试给集群加入 GPU 节点以获得显著更好的性能，或者用自己的私有数据继续训练模型，让它更贴合你的具体用例。如果你正在朝混合 AI 的方向走，一个自然的下一步是叠一层推理路由器，按成本、延迟或能力要求在本地部署与托管 API 之间分发请求。[llm-d 项目](https://github.com/llm-d/llm-d)就是一个为 Kubernetes 设计的开源请求路由器，正适合这类场景。

{{< figure src="/images/posts/cncf/1539-running-a-self-hosted-llm-in-kubernetes-with-vllm/02-hybrid-routing.svg"
    caption="混合推理的分流位置：路由器按成本、延迟或能力判断每个请求该留在本地 vLLM 还是发给托管 API；本文搭好的是「本地 vLLM」这条腿。" >}}
这些后续步骤是值得进一步探索的方向，而不是本文实验覆盖的配置。

如果你对用 vLLM 或在 Kubernetes 中用 LINSTOR 运行任何容器化应用有疑问，或者想了解 LINBIT® 软件在你的环境中的其他用法，可以加入 [LINBIT Community Forum](https://forums.linbit.com/)。

---

## 总结

- **先算清楚为什么自托管**：成本可预测性、延迟控制、数据驻留三者里至少要占一条，否则托管 API 的免运维优势很难被抵消。
- **vLLM 的兼容层是整个方案的地基**：OpenAI 兼容 API 意味着应用侧只需换 base URL，这也是「本地跑敏感/高流量任务 + 托管跑其余」这种混合形态能低成本试错的原因。
- **权重必须持久化**：把 `/root/.cache/huggingface` 挂到 PVC 上，重启跳过下载；这在几十 GB 的模型上是分钟级与秒级的差别，也直接决定了滚动更新时的可用性。
- **两个坑都在「环境而非代码」里**：Hugging Face 的 gated 授权要先申请、token 要有 read 权限；纯 CPU 环境下 `--gpu-memory-utilization` 依然生效，默认 92% 会启动失败，0.80 是本文环境可用的起点。
- **缩容到 0 是排查时的正确姿势**：保留 PVC 与缓存权重，比 `kubectl delete` 后再等一次 2.5GB 下载划算得多。
- **这只是半套混合架构**：要让本地部署与托管 API 真正配合，还需要 llm-d 这类按成本/延迟/能力分流的推理路由器。
