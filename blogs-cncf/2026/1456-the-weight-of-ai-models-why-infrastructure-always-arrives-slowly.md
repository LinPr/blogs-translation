# AI 模型的重量：为什么基础设施总是姗姗来迟

> 原文标题：The weight of AI models: Why infrastructure always arrives slowly
> 原文链接：https://www.cncf.io/blog/2026/03/27/the-weight-of-ai-models-why-infrastructure-always-arrives-slowly/
> 发布日期：2026-03-27
> 原文作者：Wenbo Qi（Dragonfly/ModelPack 维护者）、Chenyu Zhang（Harbor/ModelPack 维护者）、Feynman Zhou（ORAS 维护者、CNCF Ambassador）

---

## 核心要点

- 单个模型 checkpoint 从几十 GB 到数 TB 不等：量化后的 LLaMA-3 70B 约 140 GB，前沿多模态模型可轻松超过 1 TB。
- 现有三条路——Git LFS（Hugging Face Hub）、对象存储、分布式文件系统——都缺结构化元数据，也缺真正的版本管理，生产环境里模型分发仍靠临时脚本和手工拷贝。
- 解法是把模型权重当作一等 OCI Artifact：`modctl` 打包、Harbor 存储与治理、Dragonfly 做 P2P 分发、OCI Volume 或 Model CSI Driver 挂载进推理容器。
- Harbor 提供六项能力：不可变 Tag + SHA256 摘要、RBAC、Tag 保留策略、Cosign/Notation 签名校验、跨集群复制、全量审计日志。
- OCI Volumes 在 Kubernetes 1.31 为 alpha（需开 `ImageVolume` feature gate），1.33 转 beta 默认启用，1.36 计划 GA；500 节点同时下载 1 TB 模型的场景下，Dragonfly 能把每个节点的带宽用到 **70%–80%**。
- 待办方向包括模型感知的预热调度、Dragonfly 走 InfiniBand/RoCE 加速、权重懒加载、containerd 大层解压优化，以及针对权重内嵌恶意载荷的深度扫描。

## 导读

AI 落地最快的瓶颈往往不是算力，而是「模型这个几 TB 的二进制大文件怎么可靠地送到 GPU 节点上」。文章把模型权重和容器镜像放在同一张流程图里对照：代码走 Git → CI → Registry → Kubernetes，而模型却常常走「脚本下载 → 手工拷贝 → 共享文件系统」。作者的方案是把模型变成 OCI Artifact，让版本、签名、RBAC、P2P 分发这些已经成熟的基础设施直接复用。读完你会清楚这套链路每一环由哪个项目承担，以及它与 Kubernetes 原生 OCI Volume 的版本节奏对应关系。

---

随着 AI 在各行业加速落地，组织正撞上一个关键瓶颈——它通常被忽视，直到变成真正的障碍：如何在大规模下可靠地管理并分发大模型权重文件。模型的权重是连接训练流水线与推理流水线的核心产物，然而围绕这个产物的基础设施，往往是被事后补上的。

本文讨论在企业规模下管理 AI 模型产物的运维难题，并介绍一种云原生方案：把软件交付的最佳实践——版本化、不可变、GitOps——带进大模型文件的世界。

## 没人讨论、直到它搞垮生产环境的缺口

**云原生缺口**：现有的大多数 ML 模型存储方案，在设计时并没有考虑 Kubernetes 原生的交付方式，这就导致软件产物与模型产物的管理方式之间出现了一道关键缺口。在 CNCF 生态内，ModelPack、ORAS、Harbor 和 Dragonfly 等项目正在探索互补的方式来管理与分发大体积产物。

今天，企业在 Kubernetes 上运行 AI 基础设施，但模型产物的管理却明显落后。软件容器从 OCI registry 拉取，具备完整的版本管理、安全扫描与回滚支持。相比之下，模型权重常常通过临时脚本下载、在存储桶之间手工拷贝，或者经由不安全的共享文件系统分发。这道缺口在规模化时会制造部署脆弱性、安全风险与运维开销。

## 当你的模型比整个应用还重

现代基础模型一点也不小。单个模型 checkpoint 的体量可以从几十 GB 到数 TB。作为参照：量化后的 LLaMA-3 70B 约重 140 GB，而前沿多模态模型可以轻松超过 1 TB。这些不是你能用标准 Git 做版本控制的文件——它们需要专门的存储策略、高效的传输协议和细致的访问控制。

核心挑战是：**规模化存储、分发速度、可复现性**。团队需要保存多个模型版本、把它们快速分发到跨区域的 GPU 推理节点，并保证任何一次部署都能追溯到某个精确、不可变的产物。

## 三条可行路径，以及为什么哪一条都不够

|  | **Git LFS（Hugging Face Hub）** | **对象存储（S3、MinIO）** | **分布式文件系统（NFS、CephFS）** |
| --- | --- | --- | --- |
| **优点** | 原生版本控制（分支、Tag、commit、历史）。 | 云厂商的标准产品；vLLM/SGLang 等引擎原生支持。 | POSIX 兼容，集成成本低。 |
| **缺点** | 协议对云原生环境适配差；继承了 Git 传输上的低效，对大文件分发缺乏优化。 | 缺结构化元数据，版本管理能力弱。 | 缺结构化元数据，版本管理能力弱；分布式文件系统运维复杂度高。 |

# 重新思考交付流水线：模型值得比一个 shell 脚本更好的方式

这里描述的方法把 AI 模型权重当作一等 OCI（Open Container Initiative）产物，把它们打包进与应用镜像相同的容器 registry 中。这样一来，模型交付就能复用整套容器工具链：安全扫描、签名的 provenance、GitOps 驱动的部署，以及 Kubernetes 原生的拉取。

## 如果像交付代码那样交付模型会怎样？

在云原生时代，开发者早已为软件交付建立起成熟高效的范式。

**软件交付：**

1. **开发**：开发者把代码提交到 Git 仓库，通过分支管理代码变更，并在关键里程碑用 Tag 定义版本。
2. **构建**：CI/CD 流水线编译与测试，把产物打包成不可变的 Container Image。
3. **管理与分发**：镜像存放在 Container Registry 中。供应链安全（扫描/签名）、RBAC 与 P2P 分发保证交付安全。
4. **部署**：DevOps 工程师用声明式 Kubernetes YAML 定义期望状态，容器的生命周期由 Kubernetes 管理。

**云原生 AI 模型交付：**

1. **开发**：算法工程师把权重与配置推送到 Hugging Face Hub，把它当作 Git 仓库使用。
2. **构建**：CI/CD 流水线把权重、运行时配置与元数据打包成不可变的 Model Artifact。
3. **管理与分发**：Model Artifact 由 Artifact Registry 管理，复用既有的容器基础设施与工具链。
4. **部署**：工程师使用 Kubernetes OCI Volumes 或 Model CSI Driver，通过声明式语义把模型以 Volume 形式挂载进推理容器，从而把 AI 模型与推理引擎（vLLM、SGLang 等）解耦。

把**软件交付范式**与**供应链**思维应用到模型生命周期管理上，我们构建出了一个细粒度、高效的系统，解决了生产环境中管理与分发 AI 模型的难题。

> 💡 **译注**：为什么不另造一套模型分发协议？因为 OCI registry 已经沉淀了三样东西：内容寻址（digest 寻址天然支持去重与校验）、分层存储（可只替换变化的层），以及围绕它的 CDN/P2P/扫描/签名生态。模型权重复用这套基础设施，代价只是写一个 media type，收益是直接拿到签名、复制、RBAC 和 P2P 缓存；自建协议则要把这些从头再做一遍。

## 走一遍流水线：四步构建故事

### 构建

`modctl` 是一个把 AI 模型打包成 OCI 产物的 CLI 工具。它把版本化、存储、分发与部署标准化，保证与云原生生态的集成。

**步骤 1：自动生成 Modelfile**

在模型目录下执行以下命令生成定义文件。

```
$ modctl modelfile generate .
```

**步骤 2：定制 Modelfile**

你也可以自定义 Modelfile 的内容。

```
# 模型名（字符串），如 llama3-8b-instruct、gpt2-xl、qwen2-vl-72b-instruct 等
NAME qwen2.5-0.5b

# 模型架构（字符串），如 transformer、cnn、rnn 等
ARCH transformer

# 模型家族（字符串），如 llama3、gpt2、qwen2 等
FAMILY qwen2

# 模型格式（字符串），如 onnx、tensorflow、pytorch 等
FORMAT safetensors

# 指定模型配置文件，支持 glob 路径模式
CONFIG config.json

# 指定模型配置文件，支持 glob 路径模式
CONFIG generation_config.json

# 模型权重，支持 glob 路径模式
MODEL *.safetensors

# 指定代码，支持 glob 路径模式
CODE *.py
```

**步骤 3：登录 Artifact Registry（Harbor）**

```
$ modctl login -u username -p password harbor.registry.com
```

**步骤 4：构建 OCI 产物**

```
$ modctl build -t harbor.registry.com/models/qwen2.5-0.5b:v1 -f Modelfile .
```

构建完成后会生成 Model Manifest。ARCH、FAMILY、FORMAT 等描述性信息存放在 media type 为 `application/vnd.cncf.model.config.v1+json` 的文件中。

```
{
    "schemaVersion": 2,
    "mediaType": "application/vnd.oci.image.manifest.v1+json",
    "artifactType": "application/vnd.cncf.model.manifest.v1+json",
    "config": {
        "mediaType": "application/vnd.cncf.model.config.v1+json",
        "digest": "sha256:d5815835051dd97d800a03f641ed8162877920e734d3d705b698912602b8c763",
        "size": 301
    },
    "layers": [
        {
            "mediaType": "application/vnd.cncf.model.weight.v1.raw",
            "digest": "sha256:3f907c1a03bf20f20355fe449e18ff3f9de2e49570ffb536f1a32f20c7179808",
            "size": 4294967296
        },
        {
            "mediaType": "application/vnd.cncf.model.weight.v1.raw",
            "digest": "sha256:6d923539c5c208de77146335584252c0b1b81e35c122dd696fe6e04ed03d7411",
            "size": 5018536960
        },
        {
            "mediaType": "application/vnd.cncf.model.weight.config.v1.raw",
            "digest": "sha256:a5378e569c625f7643952fcab30c74f2a84ece52335c292e630f740ac4694146",
            "size": 106
        },
        {
            "mediaType": "application/vnd.cncf.model.weight.code.v1.raw",
            "digest": "sha256:15da0921e8d8f25871e95b8b1fac958fc9caf453bad6f48c881b3d76785b9f9d",
            "size": 394
        },
        {
            "mediaType": "application/vnd.cncf.model.doc.v1.raw",
            "digest": "sha256:5e236ec37438b02c01c83d134203a646cb354766ac294e533a308dd8caa3a11e",
            "size": 23040
        }
    ]
}
```

**步骤 5：推送**

```
$ modctl push harbor.registry.com/models/qwen2.5-0.5b:v1
```

下图是这四段流程在项目上的落地形态：

{{< figure src="/images/posts/cncf/1456-the-weight-of-ai-models-why-infrastructure-always-arrives-slowly/01-pipeline.svg"
    caption="模型交付流水线：Hugging Face Hub 上的权重经 modctl 打成不可变 OCI Artifact，存进 Harbor 并由 Dragonfly 分发，最后以 Volume 形式挂载给 vLLM 等推理引擎。" >}}

### 管理

当前的 AI 基础设施工作流高度关注模型分发性能，却常常忽略模型管理标准。实验阶段手工拷贝没问题，但在大规模生产中，缺少统一的版本管理、元数据规范与生命周期管理是糟糕的实践。作为标准的云原生 Artifact Registry，Harbor 非常适合做模型存储——它把模型当作推理产物来管理。

Harbor 通过以下方式标准化 AI 模型管理：

1. **版本管理**：模型是带有不可变 Tag 与 SHA256 Digest 的 OCI 产物，这保证了推理环境的确定性。同时它以可视化方式呈现模型的基本属性、参数配置、展示信息与文件列表，既降低了版本不明的风险，也实现了模型的完全透明。

2. **RBAC**：细粒度访问控制。可以控制谁能 PUSH（例如算法工程师）、谁只能 PULL（例如推理服务）、谁拥有管理权限。

3. **生命周期管理**：Tag 保留策略自动清理非发布版本，同时锁定在用版本，在存储成本与稳定性之间取得平衡。

4. **供应链安全**：与 Cosign/Notation 集成做签名。Harbor 在分发前强制校验签名，从而阻止模型投毒攻击。

5. **复制**：在中心 registry 与边缘 registry、或主备集群之间做自动化增量同步。

6. **审计**：对所有产物操作（pull/push/delete）做完整日志记录，满足安全合规与可追溯性要求。

### 交付

直接从源站下载 TB 级模型权重会引入带宽瓶颈。我们使用 Dragonfly 做基于 P2P 的分发，并与 Harbor 集成做预热。

#### Dragonfly 基于 P2P 的分发

在大规模分发场景下，Dragonfly 基于 P2P 技术做了深度优化。以 500 个节点下载同一个 1 TB 模型为例，系统把不同层的初始下载任务分散到各个节点上，最大化下行带宽利用率并避免单点拥塞。结合二级的带宽感知调度算法，它会动态调整下载路径以消除网络热点和长尾延迟。对单个模型权重，Dragonfly 会把它拆成多个分片，从源站并发获取。这实现了流式下载，让用户不必等待完整文件即可共享模型。该方案已在高性能 AI 集群中得到验证，能把每个节点的带宽用到 **70%–80%**，提升模型部署效率。

下图示意 Dragonfly 在这条链路上的分发形态——Harbor 作为源，节点之间互相共享分片：

{{< figure src="/images/posts/cncf/1456-the-weight-of-ai-models-why-infrastructure-always-arrives-slowly/02-p2p.svg"
    caption="Dragonfly 的 P2P 分发：源站只需把分片送到一部分节点，节点之间再互相回源，带宽随节点数近似线性放大，而不是把源站打满。" >}}

#### 预热

对延迟敏感的推理服务，Harbor 会在服务扩容之前触发 Dragonfly 把数据分发并缓存到目标节点。实例启动时模型从本地磁盘加载，实现零网络延迟。

#### 部署

部署的重点是把模型（数据）与推理引擎（计算）解耦。借助 Kubernetes 的声明式原语，引擎以 Container 形式运行，模型以 Volume 形式挂载。这种原生做法不仅让同一节点上的多个 Pod 共享复用同一个模型、节省磁盘空间，还能利用 Harbor 与 Dragonfly 的预热与 P2P 能力消除拉取大模型权重的延迟，显著提升启动速度。

**OCI Volumes（Kubernetes 1.31+）**

通过 CRI-O/containerd 原生支持把 OCI 产物挂载为 Volume。该特性在 Kubernetes 1.31 作为 **alpha** 引入（需要启用 `ImageVolume` feature gate），在 Kubernetes 1.33 升级为 **beta**（默认启用，无需配置 feature gate）。CRI-O 专门针对 LLM 场景做了增强：它以不压缩的方式存储层，从而避免挂载时产生解压开销，在挂载大模型文件时性能更好。

**步骤 1：编写 YAML**

```
apiVersion: v1
kind: Pod
metadata:
  name: vllm-cpu-inference
  labels:
    app: vllm
spec:
  containers:
  - name: vllm
    image: openeuler/vllm-cpu:latest
    command:
    - "python3"
    - "-m"
    - "vllm.entrypoints.openai.api_server"
    args:
    - "--model"
    - "/models"
    - "--dtype"
    - "float32"
    - "--host"
    - "0.0.0.0"
    - "--port"
    - "8000"
    - "--max-model-len"
    - "1024"
    - "--disable-log-requests"
    env:
    - name: VLLM_CPU_KVCACHE_SPACE
      value: "1"
    - name: VLLM_WORKER_MULTIPROC_METHOD
      value: "spawn"
    resources:
      requests:
        memory: "2Gi"
        cpu: "1"
      limits:
        memory: "16Gi"
        cpu: "8"
    volumeMounts:
    - name: model-volume
      mountPath: /models
      readOnly: true
    ports:
    - containerPort: 8000
      protocol: TCP
      name: http
    livenessProbe:
      httpGet:
        path: /health
        port: 8000
      initialDelaySeconds: 60
      periodSeconds: 10
      timeoutSeconds: 5
    readinessProbe:
      httpGet:
        path: /health
        port: 8000
      initialDelaySeconds: 30
      periodSeconds: 5
  volumes:
  - name: model-volume
    image:
      reference: ghcr.io/chlins/qwen2.5-0.5b:v1
      pullPolicy: IfNotPresent
---
apiVersion: v1
kind: Service
metadata:
  name: vllm-service
spec:
  selector:
    app: vllm
  ports:
  - port: 8000
    targetPort: 8000
    protocol: TCP
    name: http
  type: ClusterIP
```

**步骤 2：部署推理工作负载**

**步骤 3：调用推理工作负载**

**Model CSI Driver**

为了兼容 Kubernetes 1.31 及更早版本，我们提供 Model CSI Driver 作为过渡方案，以 Volume 形式挂载并部署模型。鉴于 OCI Volumes 计划在 Kubernetes 1.36 转 **GA**，长期来看建议迁移到原生 OCI Volumes。

**步骤 1：编写 YAML**

```
apiVersion: v1
kind: Pod
metadata:
  name: vllm-cpu-inference
  labels:
    app: vllm
spec:
  containers:
  - name: vllm
    image: openeuler/vllm-cpu:latest
    command:
    - "python3"
    - "-m"
    - "vllm.entrypoints.openai.api_server"
    args:
    - "--model"
    - "/models"
    - "--dtype"
    - "float32"
    - "--host"
    - "0.0.0.0"
    - "--port"
    - "8000"
    - "--max-model-len"
    - "1024"
    - "--disable-log-requests"
    env:
    - name: VLLM_CPU_KVCACHE_SPACE
      value: "1"
    - name: VLLM_WORKER_MULTIPROC_METHOD
      value: "spawn"
    resources:
      requests:
        memory: "2Gi"
        cpu: "1"
      limits:
        memory: "16Gi"
        cpu: "8"
    volumeMounts:
    - name: model-volume
      mountPath: /models
      readOnly: true
    ports:
    - containerPort: 8000
      protocol: TCP
      name: http
    livenessProbe:
      httpGet:
        path: /health
        port: 8000
      initialDelaySeconds: 60
      periodSeconds: 10
      timeoutSeconds: 5
    readinessProbe:
      httpGet:
        path: /health
        port: 8000
      initialDelaySeconds: 30
      periodSeconds: 5
  volumes:
  - name: model-volume
    csi:
      driver: model.csi.modelpack.org
      volumeAttributes:
        model.csi.modelpack.org/reference: ghcr.io/chlins/qwen2.5-0.5b:v1
---
apiVersion: v1
kind: Service
metadata:
  name: vllm-service
spec:
  selector:
    app: vllm
  ports:
  - port: 8000
    targetPort: 8000
    protocol: TCP
    name: http
  type: ClusterIP
```

**步骤 2：部署推理工作负载**

**步骤 3：调用推理工作负载**

# 未来

- **增强预热**：支持把模型预热到指定节点，并查询各节点的缓存分布，从而实现模型感知的 Pod 调度。
- **Dragonfly RDMA 加速**：让 Dragonfly 使用 InfiniBand 或 RoCE 提升分发速度。
- **懒加载**：实现模型权重的按需下载，降低启动延迟。
- **containerd 优化**：改进 OCI Volumes 的实现，降低大层的解压开销。
- **模型安全扫描**：引入专门针对模型权重的深度扫描能力，检测内嵌的恶意载荷。

# 协作项目

- Kubernetes：<https://github.com/kubernetes/kubernetes>
- Harbor：<https://github.com/goharbor/harbor>
- Dragonfly：<https://github.com/dragonflyoss/dragonfly>
- CRI-O：<https://github.com/cri-o/cri-o>
- containerd：<https://github.com/containerd/containerd>
- modctl：<https://github.com/modelpack/modctl>
- Model CSI Driver：<https://github.com/modelpack/model-csi-driver>
- Model Spec：<https://github.com/modelpack/model-spec>
- ORAS：<https://github.com/oras-project/oras>

# 参考资料

- Kubernetes – Read Only Volumes Based On OCI Artifacts：<https://kubernetes.io/blog/2024/08/16/kubernetes-1-31-image-volume-source/>
- Harbor – AI Model Processor：<https://github.com/goharbor/community/blob/main/proposals/new/AI-model-processor.md>
- Dragonfly – Load-Aware Scheduling Algorithm：<https://d7y.io/docs/next/operations/deployment/applications/scheduler/#bandwidth-aware-scheduling-algorithm>
- CRI-O – Add OCI Volume/Image Source Support：<https://github.com/cri-o/cri-o/pull/8317>
- containerd – Add OCI/Image Volume Source support：<https://github.com/containerd/containerd/pull/10579>

## 总结

- **问题不在模型，而在模型周围**：权重是少数还没被「软件供应链」覆盖的交付物——它有几个 TB，却常常走 `curl` 加 `scp`；缺的不是存储，而是元数据、版本、签名和一条可审计的分发链路。
- **OCI Artifact 是这套方案的支点**：一旦模型有了 digest、manifest 和 media type，签名、复制、RBAC、P2P 缓存全都变成「已有现成实现」的问题，不必为模型单造一套协议。
- **分发与挂载是两个独立优化点**：Dragonfly 解决「怎么把 1 TB 送到 500 个节点」，靠分片并发与节点间共享把每节点带宽推到 70%–80%；OCI Volume 解决「送到之后怎么挂」，靠不解压直接挂载省掉启动开销。
- **版本节奏要提前对齐**：OCI Volumes 走 1.31 alpha → 1.33 beta → 1.36 计划 GA 的路径；低于 1.31 的集群只能用 Model CSI Driver 过渡，不要把它做成长期依赖。
- **安全边界在 registry，不在推理引擎**：模型是二进制 blob，读不出源码，只能在分发环节做准入——签名校验挡住投毒、不可变 Tag 挡住版本漂移；等模型跑起来再发现异常，代价就是一次生产事故。
