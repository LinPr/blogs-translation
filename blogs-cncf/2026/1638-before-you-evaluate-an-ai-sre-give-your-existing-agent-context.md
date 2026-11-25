# 在评估 AI SRE 之前，先给你现有的 agent 一点上下文

> 原文标题：Before you evaluate an AI SRE, give your existing agent context
> 原文链接：https://www.cncf.io/blog/2026/10/21/before-you-evaluate-an-ai-sre-give-your-existing-agent-context/
> 发布日期：2026-10-21
> 原文作者：Roy Libman（Radar / Skyhook.io CPO）

---

## 核心要点

- 同一个模型（Claude Sonnet 5）跑同一批 50 个故障：带只读集群上下文的正确数是 46，只给 shell + kubectl 是 45——**准确率差别很小**。
- 真正的差距在时间：带上下文时 **2 分钟内给出正确诊断的比例是 86%，只有 shell 时是 60%**；提交诊断的平均耗时从 191 秒降到 64 秒（中位数 87 秒 → 44 秒），P90 从 632 秒降到 94 秒。
- 工具调用数从平均 16.3 次降到 9.8 次，意味着更少的模型轮次、通常也更低的 token 开销。
- 差距最大的是那 14 个「所有 Pod 都 Ready 但应用是坏的」故障：shell 平均 326 秒，带上下文 79 秒。
- 上下文补不了模型判断力：两条臂在**同样 3 个故障**上都错了（mutating webhook 改写内存 limit、PriorityClass 被误设为全局默认触发抢占、以及把无关配置问题当成 DNS 故障）。
- 注意事项写明：作者维护 Radar，上下文臂用的就是 Radar 的 MCP server；每臂每故障只跑一次；SREGym 在部署后几分钟注入故障，这偏向「能追踪近期变更」的工具。

## 导读

如果你正在选型 AI SRE，这篇文章的结论可能会省掉一次采购：你团队已经在付费的 coding agent（Claude Code、Codex、Cursor）本身就能排查 Kubernetes 集群，它缺的通常不是推理能力，而是上下文——现在什么在坏、坏之前变了什么。作者用 SREGym 的 50 个故障在同一集群上做了 A/B 对照，把「上下文」拆成四项具体能力，并给出了可复现的评估方法（固定的只读 ServiceAccount、固定时限打分、多次重复）。读完你能拿到两样东西：一张「AI SRE 由哪五个部件组成」的拆解表，以及一套自己跑对照实验的命令。

---

如果你正在评估 AI SRE 产品，你可能已经拥有了其中大部分。工程师们用的那个 coding agent——不管是 Claude Code、Codex 还是 Cursor——已经能调查一个 Kubernetes 集群了。它通常缺的是上下文：现在什么在失败，以及在坏掉之前发生了什么变化。

我们量化了这个缺口的份量。同一个 agent、同一个模型，把 50 个坏掉的集群跑了两遍：一遍给它 shell 和原生 kubectl，一遍给它返回这些上下文的只读 MCP 工具：

|  |  |  |
| --- | --- | --- |
| **Claude Code，同一模型，同样 50 个故障** | **Shell + kubectl** | **只读集群上下文** |
| 正确数 | 45 | 46 |
| 平均评分（0 到 1） | 0.905 | 0.936 |
| 2 分钟内给出正确诊断 | 60% | 86% |
| 5 分钟内给出正确诊断 | 78% | 90% |
| 提交诊断（无论对错）的平均耗时 | 191 秒 | 64 秒 |
| 中位数 | 87 秒 | 44 秒 |
| 90 分位 | 632 秒 | 94 秒 |
| 每个故障的平均工具调用数 | 16.3 | 9.8 |

有了上下文，agent 稍微更准：46 对 45，平均评分 0.936 对 0.905。两条臂在同样的 44 个故障上都答对了。

更大的差别在时间，而在一次进行中的故障里，时间才是要紧的：没人愿意在用户报错的时候等一次十五分钟的 AI 调查。有上下文时，agent 在 86% 的故障上两分钟内就给出了正确诊断，而只有 shell 时是 60%。用 shell 时，每十个故障就有一个耗时超过十分钟。差距在 14 个「所有 Pod 都报 Ready、但应用是坏的」故障上最大：shell 平均 326 秒，有上下文 79 秒。更少的工具调用也意味着更少的模型轮次，通常也意味着更低的 token 开销。

所以，在评估 AI SRE 之前，先把你已有的 agent 接上这些上下文，然后测量它。这样你才有衡量产品增量价值的基线。

## 我们是怎么跑的

我们在一个活的 3 节点 Amazon EKS 集群上，跑了来自 [SREGym](https://github.com/SREGym/SREGym) 的 50 个故障——那是微软和 UIUC 开源的 Kubernetes 故障基准。两条臂都用 Claude Code，模型是 Claude Sonnet 5，通过 Amazon Bedrock 访问。一条臂有 shell 和原生 kubectl。另一条臂有来自 Radar 的只读 MCP 工具——Radar 是我们维护的一个开源 Kubernetes UI 兼 MCP server——并且 kubectl 被屏蔽，以免它退回去用 shell。SREGym 的评审是 Claude Opus 5、温度 0，它对每次运行提交的第一个诊断打分。

上下文并没有修好模型的判断力。两条臂都错过了同样的三个故障。第一个里有 mutating webhook 在准入阶段改写了 Pod 的 memory limits。第二个里，一个被错误地设为全局默认的 PriorityClass 改变了新建 Pod 的优先级，引发了抢占。两个案例中，两个 agent 都没能指出该负责的对象。第三个故障里，两者都找到了一个真实但无关的错误配置，并把它当作答案报告，而不是那个 DNS 故障。同一个模型，同样的错误。

两条臂的权限也不同，因为只有 shell 那条能写，所以这次运行不能说明是哪一类上下文起了作用。两条臂的每一次工具调用都公开在按故障切分的[回放](https://radarhq.io/benchmark/mcp-vs-kubectl)里。

## 我们说的「上下文」是什么

Radar 的只读 MCP 工具在 kubectl 返回的内容之上加了四样东西：

- **已经检测出的当前故障。** 一份「现在什么坏了」的排序列表，于是第一次调用就从正在失败的东西开始，而不是从完整清单开始。
- **一条变更时间线。** spec 变更和 Helm release 历史，在 Kubernetes event 过期之后依然保留。event 默认只保留一小时（API server 的 `--event-ttl` 参数），而很多变更根本不会产生 event。
- **带关系的资源。** owner、拓扑和相关 issue 会跟着对象一起返回，于是 agent 不用一个个去取。
- **过滤到错误的日志。** 诊断相关的行优先，secret 被脱敏。

由于我们自己维护 Radar，看结果时请把这层关系算进去。这四样东西没有一项依赖 Radar 本身：任何返回相同上下文的 MCP server 都能用同样的方式被测。

> 💡 **译注**：这里「变更时间线」之所以是四项里最关键的一项，原因在 Kubernetes 自身的数据保留策略。Event 默认只活一小时（`--event-ttl`），而且大量改动根本不产生 Event——改一个 Deployment 的 env、回滚一个 Helm release、改一个 ConfigMap，都只在对象本身上留下 `resourceVersion` 和 `managedFields`，不会落到事件流里。所以「坏之前发生了什么」在原生 kubectl 视角下几乎不可追溯：agent 只能去解 Helm 的 release Secret（如文中 665 秒那一步），或者猜。把变更历史持久化成可查询的时间线，等于把「事后考古」这一步从推理里删掉。

## agent 到底要了什么

有一个故障能说明差别。在 OpenTelemetry Astronomy Shop 演示里，frontend 的 Deployment 丢了它的 `CART_ADDR` 环境变量。所有 Pod 都报 Ready，没有任何重启。两条臂都得到了正确答案：

```
Shell + kubectl: 58 tool calls, 701.6 s (excerpt)
  2.1s  kubectl get pods -n astronomy-shop -o wide
  2.2s  kubectl get events -n astronomy-shop --sort-by=.lastTimestamp
  10.3s  kubectl logs -n astronomy-shop product-catalog-77497fdc44-f5nx9 --previous
   ...
423.6s  kubectl run catsrc ...; kubectl cp astronomy-shop/email...
665.8s  helm get values astronomy-shop -n astronomy-shop
674.6s  kubectl get secret sh.helm.release.v1.astronomy-shop.v1 ... | base64 -d | base64 -d | gunzip
701.6s  submitted: "The frontend Deployment in astronomy-shop is missing the
        CART_ADDR environment variable..."
```

```
Read-only cluster context: 7 tool calls, 34.8 s
  1.0s  ToolSearch         (loads the MCP tool definitions)
  4.6s  issues             namespace=astronomy-shop
  4.9s  get_changes        namespace=astronomy-shop
 11.8s  get_resource       deployment/frontend
 12.3s  get_workload_logs  frontend
 19.8s  get_workload_logs  frontend
 20.4s  diagnose           deployment/product-catalog
 34.8s  submitted: "The frontend Deployment in astronomy-shop is missing its
        CART_ADDR environment variable, which was removed from the container spec..."
```

用 shell 时，agent 在这个故障上花了将近十二分钟，最后靠手工解码 Helm 的 release Secret 来比对已部署的 manifest。当集群的近期变更只需一次调用就能拿到时，它 35 秒就有了答案。

在全部 50 个故障的转录里，同样的事情反复出现。没有上下文时，agent 打开每个故障都先跑 `kubectl get pods` 和 `kubectl get events`。在其中 24 个上，它接着去找历史——ReplicaSet、rollout history 或 Helm release values——因为凡是它能读到的东西都没有告诉它变了什么。

有上下文时，agent 几乎每次都先要同样两样东西。当前故障是它在全部 50 个故障上的第一次调用，变更时间线是它在其中 35 个上的第二次调用。而这两样，正是 shell 那条臂必须从 get pods、get events 和 rollout history 里拼凑出来的东西。shell 那条臂的大量时间都花在重建成这份上下文上，之后才能开始诊断。

下图对比两条臂的调用路径：

{{< figure src="/images/posts/cncf/1638-before-you-evaluate-an-ai-sre-give-your-existing-agent-context/01-two-arms.svg"
    caption="同一个模型的两条调查路径：shell 臂先用 get pods / get events 重建上下文，再回头翻 ReplicaSet 和 Helm 历史；上下文臂按「当前故障 → 变更时间线 → 资源 → 日志 → 诊断」五步走，58 次调用降到 7 次。" >}}

## 你实际买的是什么

AI SRE 是几件产品打包成一件在卖：

|  |  |  |
| --- | --- | --- |
| **部件** | **它做什么** | **多数团队已经有什么** |
| 触发 | 告警触发时启动一次调查 | 告警有，但没有东西去启动 agent |
| 上下文 | agent 能读到什么：实时状态、近期变更、当前故障 | kubectl 和 RBAC。变更历史通常是缺口 |
| 推理循环 | 模型，加上挑选下一次调用的脚手架 | Claude Code、Codex、Cursor |
| 交付 | 把答案放进 Slack、工单或故障频道 | 部分有 |
| 治理 | 用谁的身份、能改什么、记录了什么 | Kubernetes RBAC，以及在你配置了 audit policy 前提下的 API audit log |

如果你的团队已经在为 coding agent 付费，它已经有一个推理循环，而上面的结果单独测量了「上下文」这一行。当你评估一个产品的上下文时，检查它是否：

- 在 Kubernetes event 过期之后仍保留变更历史
- 从已经失败的东西开始

上下文也不绑定在某个 agent 上。一个 MCP server 可以把同样的只读上下文给到你的 coding agent 或 SRE agent：[HolmesGPT](https://github.com/HolmesGPT/holmesgpt)，一个 CNCF Sandbox 项目，接受远程 MCP server 作为 toolset。所以你可以把上下文和 agent 分开测。

如果你那个上下文良好的 coding agent 诊断得和你正在试用的 AI SRE 一样好，那就按那张表的其他行来评判产品，从触发开始。coding agent 是在有人要求它的时候才调查。AI SRE 可以在告警触发时启动——在你睡觉的时候——等你打开 Slack 时答案已经在那里了。这是实打实的优势，值得单独权衡。

## 它跑在什么身份下

shell 那条臂的转录也说明了为什么「治理」这一行要紧。agent 在 13 个故障上启动了自己的 Pod，并在 21 个故障上执行了 exec、cp、port-forward 或 debug。在 4 个故障上它把 Secret 数据拉进了上下文，其中 3 个还做了解码。只读访问并不能阻止这些：内置的 `view` 角色排除了 Secret，但很多「只读」角色并没有。

在 Social Network 应用的一个故障上，它启动了一个 Pod，对应用的两个 MongoDB collection 执行了 `drop()` 来验证一个猜想，然后提交了一个错误的诊断。SREGym 的提示词允许了这一切：它告诉 agent 后面还有一个修复阶段，说它的 kubectl 可以「inspect and modify resources」，还让它不要请求确认。一个被授予写权限、又被要求去修东西的 agent，会在仍在调查的阶段就使用那份权限。

所以要检查 AI SRE 跑在什么身份下。它应该：

- 以只读身份工作，没有 exec，也无权访问 Secret
- 记录它做过的每一次调用，让你能看到它读了什么

## 自己测一遍

**给每个参选者同一个模型、同一个只读身份。** Kubernetes 内置的 `view` 角色不含 Secret，也不授予 exec。下面这段会写出一个 kubeconfig，里面只有一个绑定到该角色的 service account，于是没有任何参选者能退回使用你的管理员凭证：

```
kubectl create serviceaccount ai-eval -n default
kubectl create clusterrolebinding ai-eval-view --clusterrole=view --serviceaccount=default:ai-eval
TOKEN=$(kubectl create token ai-eval -n default --duration=8h)
ADMIN_USER=$(kubectl config view --minify -o jsonpath='{.users[0].name}')
kubectl config view --minify --flatten > ai-eval.kubeconfig
export KUBECONFIG=$PWD/ai-eval.kubeconfig
kubectl config set-credentials ai-eval --token="$TOKEN"
kubectl config set-context --current --user=ai-eval
kubectl config delete-user "$ADMIN_USER"
kubectl auth can-i get secrets   # should print "no"
```

**跑同一批故障。** SREGym 有 Claude Code、Codex、Copilot、Cursor、Gemini CLI 和 OpenCode 的驱动，它的 Lite 套件含 17 个问题，跑在 8 vCPU、16 GB 内存的 kind 上（[安装说明](https://github.com/SREGym/SREGym#readme)）：

```
uv run main.py --suite sregym-lite --agent claudecode --model claude-sonnet-5 \
  --judge-model <一个你的参选者都没用的模型> --stages diagnosis --n-attempts 3
```

对于 SREGym 没有驱动的 AI SRE 产品，`--use-external-harness --problem <id>` 会注入故障并把集群留在坏状态，让你把产品指向它。

**在固定时限上打分，并且重复跑。** 用一个匹配你响应目标的时限；我们报告的是两分钟和五分钟。每个故障跑不止一次，因为单次运行里两三个故障的差距可能是噪声。也记录每个故障的 token 开销。

**然后在 staging 上回放两三个你自己的真实故障**，用同一个身份。基准测试是把故障注入到一个刚部署好的应用里，而你的真实故障不会长那样。

下图是这套评估流程的骨架：

{{< figure src="/images/posts/cncf/1638-before-you-evaluate-an-ai-sre-give-your-existing-agent-context/02-eval-loop.svg"
    caption="评估顺序：先用同一个只读身份给参选者同样的模型与上下文，再在固定时限下重复跑同一批故障打分，最后用 staging 上的真实故障回放校准。" >}}

## 这不能说明什么

- 我们维护 Radar，而上下文那条臂用的就是 Radar 的 MCP server。按故障切分的数据是公开的，你可以自行核对我们的解读。
- 每条臂对每个故障只跑了一次。
- SREGym 在部署应用几分钟后注入每个故障。这偏向于任何追踪近期变更的东西，包括 Radar。
- 我们测的是诊断，不是修复。

## 从上下文开始

把你已有的 agent 接上对集群当前故障和近期变更的只读访问，然后在固定时限下测量它。把那个结果当作你试用任何东西的基线：先比诊断，再比产品在它周围加了什么。在你替换掉那个 agent 之前，先测量「改善 agent 所知道的东西」会发生什么。

*Radar 是一个开源（Apache-2.0）的 Kubernetes UI，带只读的 MCP 端点。源码与安装说明在* [*github.com/skyhook-io/radar*](https://github.com/skyhook-io/radar)*。*

---

## 总结

- **先补上下文，再换产品**。模型不变、只换上下文，正确诊断的 2 分钟内达成率就从 60% 跳到 86%——这部分收益你现在就能拿到，不需要采购。
- **要盯的指标是「时限内正确率」，不是平均分**。平均评分 0.905 到 0.936 几乎可以忽略，但 191 秒对 64 秒的中位诊断时间在故障中就是用户体验的差别。
- **上下文可以拆成四项可检查的能力**：当前故障的排序列表、event 过期后仍保留的变更时间线、带 owner/拓扑关系的资源视图、过滤到错误的日志。选型时逐项确认，别只看 demo。
- **同一模型犯同样的错**。那三个共享的失误说明上下文提升的是「找得快」，不是「想得对」；指望 AI SRE 补上判断力，需要看的是它的推理循环和领域规则，而不只是数据接入。
- **权限是独立的评估维度**。一个被要求「去修好」的 agent 会真的用写权限，包括 `drop()` 生产 collection。只读身份、禁 exec、禁 Secret，三者要一并确认。
- 一句话：**在你评估一个新 agent 之前，先把已有 agent 的信息劣势补上，并以此为基线。**
