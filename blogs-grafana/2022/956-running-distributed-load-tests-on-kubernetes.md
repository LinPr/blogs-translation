# 在 Kubernetes 上运行分布式负载测试

> 原文标题：Running distributed load tests on Kubernetes
> 原文链接：https://grafana.com/blog/running-distributed-load-tests-on-kubernetes/
> 发布日期：2022-06-24

---

## 核心要点

- 用 k6 operator 把 `K6` 自定义资源翻译成一组 Kubernetes Job：`spec.parallelism: 4` 就会切出 4 个测试 Job，每个 Job 通过 execution segment 只跑总 VU 数的四分之一。
- 测试脚本以 `ConfigMap` 交付，且必须命名为 `test.js`；`K6` 自定义资源与这个 `ConfigMap` 必须处在同一个 namespace，否则 operator 找不到脚本。
- 单个 runner 的 pod 会先进入 paused 状态，等 starter 和 initializer 两个 Job 完成后才同时开跑——这是分布式压测「同时起跑」的关键机制。
- 默认**不做跨 runner 的指标聚合**，每个 runner 各自产出自己的 end-of-test summary；想汇总就得接监控后端（如 Grafana）、自己解析日志，或用 k6 Cloud output。
- 阈值同样不会在运行时跨 Job 聚合，多 runner 场景下的 `thresholds` 需要改用监控系统的告警，或走 v0.0.7+ 的 k6 Cloud output 来评估。
- 从 v0.0.7 起 k6 operator 支持 Cloud output（订阅功能），但 `parallelism` 上限是 20；不配 Cloud output 时，节点过载会直接变成压测瓶颈，可用 `separate` 属性规避。

## 导读

论坛里被问得最多的问题之一是：能不能在自己的基础设施上跑分布式 k6 测试？答案是能，靠 k6 operator 就行。这篇文章把整条路径走了一遍——部署 operator、把脚本塞进 `ConfigMap`、写 `K6` 自定义资源、观察 Job 与 pod 的起跑与结束，最后讲清楚「分布式」三个字背后的几个硬约束：指标不聚合、阈值不聚合、节点会成瓶颈。读完你会知道这套方案适合什么场景，以及为什么它并不能免费替你解决结果汇总问题。

---

论坛里我们经常被问到的一个问题，是怎么在你自己的基础设施上运行分布式的 Grafana k6 测试。虽然我们相信即使在单节点上也能跑大规模负载测试，但也理解确实有用户想做这类[负载测试](https://grafana.com/load-testing/?pg=running-distributed-load-tests-on-kubernetes&plcmt=in-text)。

想这么做的理由至少有两个：

- 你的其他一切都在 Kubernetes 里运行，希望 k6 也和你所有其他基础设施组件以同样的方式被执行。
- 出于安全或隐私原因，你想在私有网络内运行测试。

## 前置要求

要跟着这个[负载测试示例](https://grafana.com/load-testing/load-testing-examples/?pg=running-distributed-load-tests-on-kubernetes&plcmt=in-text)操作，你需要有一个 Kubernetes 集群的访问权限，并且有足够的权限来 apply 对象。

此外还需要：

- [Go](https://golang.org/doc/install)
- [Kustomize](https://github.com/kubernetes-sigs/kustomize/)
- [Kubectl](https://kubernetes.io/docs/tasks/tools/install-kubectl/)
- [Make](https://www.gnu.org/software/make/)

## Kubernetes operator 模式

[operator 模式](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/)是一种扩展 Kubernetes 的方式，让你可以用[自定义资源](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)来管理集群里运行的应用。这个模式的目标是把原本由人类运维执行的任​​务自动化，比如开通新的应用组件、变更配置，或者解决问题。

这一切通过自定义资源实现。就本文的范围而言，自定义资源可以类比成你提交给系统运维、要求对环境做变更的传统服务请求。

operator 会监听 k6 自定义资源对象的创建和变更。一旦检测到变化，它就通过修改集群状态来响应，按需拉起 k6 测试 Job。然后它会用 parallelism 参数，结合 [execution segments](https://grafana.com/docs/k6/latest/using-k6/k6-options/reference/?pg=running-distributed-load-tests-on-kubernetes&plcmt=in-text#execution-segment) 来算出如何在各个 Job 之间切分工作负载。

下图是一个 `K6` 自定义资源被 operator 展开成多个测试 Job 的过程：

![k6 operator 把一份 K6 自定义资源按 parallelism 展开成 N 个测试 Job，总 VU 数通过 execution segment 均分到各 Job。](/images/posts/grafana/956-running-distributed-load-tests-on-kubernetes/01-cr-to-jobs.svg)

每个测试 Job 只承担总 VU 数的一部分，起跑时再由 starter 统一放行，这样才能让压测流量真正同时打出去。

## 用 k6 operator 在 Kubernetes 集群里跑分布式负载测试

下面我们逐步走一遍部署、运行和清理 k6 operator 的全过程。

### 克隆仓库

开始之前，需要从 GitHub 克隆 operator 仓库并进入仓库根目录：

```
$ git clone https://github.com/grafana/k6-operator && cd k6-operator
```

### 部署 operator

部署 operator 用的就是下面这条命令，前提是 kubectl 已经配置好你想部署到的集群 context。

先确认你在用正确的 context：

```
kubectl config get-contexts

CURRENT   NAME     CLUSTER   AUTHINFO   NAMESPACE
*         harley   harley    harley
          jean     jean      jean
          ripley   ripley    ripley
```

然后用 make 部署 operator bundle。这一步还会 apply 运行 operator 所需的 roles、namespaces、bindings 和 services。

```
make deploy

/Users/simme/.go/bin/controller-gen "crd:trivialVersions=true" rbac:roleName=manager-role webhook paths="./..." output:crd:artifacts:config=config/crd/bases
cd config/manager && /Users/simme/.go/bin/kustomize edit set image controller=ghcr.io/k6io/operator:latest
/Users/simme/.go/bin/kustomize build config/default | kubectl apply -f -
namespace/k6-operator-system created
customresourcedefinition.apiextensions.k8s.io/k6s.k6.io created
serviceaccount/k6-operator-controller created
role.rbac.authorization.k8s.io/k6-operator-leader-election-role created
clusterrole.rbac.authorization.k8s.io/k6-operator-manager-role created
clusterrole.rbac.authorization.k8s.io/k6-operator-proxy-role created
clusterrole.rbac.authorization.k8s.io/k6-operator-metrics-reader created
rolebinding.rbac.authorization.k8s.io/k6-operator-leader-election-rolebinding created
clusterrolebinding.rbac.authorization.k8s.io/k6-operator-manager-rolebinding created
clusterrolebinding.rbac.authorization.k8s.io/k6-operator-proxy-rolebinding created
service/k6-operator-controller-manager-metrics-service created
deployment.apps/k6-operator-controller-manager created
```

### 编写测试脚本

部署完成之后，需要创建一个包含测试脚本的 config map。为了让 operator 能拾取到脚本，文件必须命名为 `test.js`。本文使用下面这个测试脚本：

```
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  stages: [
    { target: 200, duration: '30s' },
    { target: 0, duration: '30s' },
  ],
};

export default function () {
  const result = http.get('https://test-api.k6.io/public/crocodiles/');
  check(result, {
    'http response status code is 200': result.status === 200,
  });
}
```

继续之前，先在本地跑一遍脚本确认它能工作：

```
$ k6 run test.js
```

如果你从没写过 k6 测试，建议先读一遍[文档里的入门文章](https://grafana.com/docs/k6/latest/get-started/running-k6/?pg=running-distributed-load-tests-on-kubernetes&plcmt=in-text)，感受一下它是怎么运作的。

我们过一遍这个脚本，确保理解发生了什么：我们设置了两个阶段，每个阶段跑 30 秒。第一个阶段在 30 秒内线性爬升到 200 VUs。第二个阶段再用 30 秒降回 0。

在这个例子里，operator 会告诉每个测试 runner 只跑总 VU 数的一部分。比如脚本要求 40 VUs，而 `parallelism` 设为 4，那么每个测试 runner 各承担 10 VUs。

随后每个 VU 会在执行期间尽可能多地循环调用 default 函数。它会向我们配置的 URL 发一个 HTTP GET 请求，并确认返回 HTTP 状态码 200。在真实的测试里，我们大概会在这里加一个 sleep 来模拟用户的思考时间，但既然本文的目的是用尽可能高的吞吐量跑一个分布式测试，我就故意省略了。

### 部署测试脚本

脚本写好后，得把它部署到 Kubernetes 集群。我们用 `ConfigMap` 来完成这件事。map 的名字随你喜好，本演示用 `crocodile-stress-test`。

如果你想让集群里有多个可用的测试脚本，对每个脚本重复这个过程、给 map 不同的名字即可。

```
$ kubectl create configmap crocodile-stress-test --from-file /path/to/our/test.js

configmap/crocodile-stress-test created
```

> #### ⚠️ namespace 限制
>
> 要让它工作，k6 自定义资源和 config map 必须部署在同一个 namespace 里。

看一下结果：

```
$ kubectl describe configmap crocodile-stress-test

Name:         crocodile-stress-test
Namespace:    default
Labels:
Annotations:

Data
====
test.js:
----
import http from 'k6/http';
import { check } from 'k6';

export let options = {
  stages: [
    { target: 200, duration: '30s' },
    { target: 0, duration: '30s' },
  ],
};

export default function () {
  const result = http.get('https://test-api.k6.io/public/crocodiles/');
  check(result, {
    'http response status code is 200': result.status === 200,
  });
}

Events:
```

config map 里装着我们测试文件的内容，key 为 `test.js`。operator 之后会在 config map 里搜这个 key，并把它的内容当作测试脚本。

### 创建自定义资源（CR）

要与 operator 通信，我们用一个叫 `K6` 的自定义资源。自定义资源的行为和 Kubernetes 原生对象一样，同时完全可定制。在这里，自定义资源的数据包含 k6 operator 启动一次分布式负载测试所需的全部信息：

```
apiVersion: k6.io/v1alpha1
kind: K6
metadata:
  name: k6-sample
spec:
  parallelism: 4
  script:
    configMap:
      name: crocodile-stress-test
      file: test.js
```

要让 Kubernetes 知道该拿这个自定义资源怎么办，首先要指定用哪个 API 版本来解释它的内容，这里是 `k6.io/v1alpha1`。然后把 kind 设为 `K6`，并给资源起个名字。

作为自定义资源的 spec，我们可以用若干不同的属性。完整选项说明见 [README](https://github.com/grafana/k6-operator/blob/main/README.md)。这里点名几个：

#### Parallelism

配置 operator 应该拉起多少个 k6 测试 runner Job。

#### Script

包含我们 `script.js` 文件的 config map 名称。

#### Separate

operator 是否应允许多个 k6 Job 并发跑在同一个节点上。该属性默认值是 `false`，也就是允许每个节点跑多个 Job。在大规模负载测试中，可以用它来帮助管理每个节点上的资源，确保节点不会成为瓶颈。

#### Service account

你也可以使用自定义的 service account，可选择性地为 runner 和 starter 对象指定。

#### Runner

让你配置测试 runner pod 的选项，例如加资源限制、设置亲和性与反亲和性规则，或者使用自定义的 k6 镜像（比如带扩展的镜像）。

#### Starter

让你配置 starter pod 的选项，例如自定义的 k6 镜像，或者你想加的任何 labels/annotations。

#### Arguments

允许你给每个 k6 Job 传参数，就像从 CLI 传一样。例如 `--tag testId=crocodile-stress-test-1`、`--out out` 或 `--no-connection-reuse`。

### 部署自定义资源

现在我们用 kubectl 部署自定义资源，由此启动测试：

```
$ kubectl apply -f /path/to/our/k6/custom-resource.yml

k6.k6.io/k6-sample created
```

执行之后，k6 operator 会拾取变更并开始执行测试。整个过程大致如下图所示：

![一次分布式压测的启动时序：runner pod 先进入 paused，initializer 与 starter 完成后才统一放行，保证压测流量同时起跑。](/images/posts/grafana/956-running-distributed-load-tests-on-kubernetes/02-startup-timeline.svg)

这个先后顺序很重要：pod 不是一创建就压流量，而是集体等待 initializer 和 starter 放行。

确认一下一切符合预期：

```
$ kubectl get k6

NAME        AGE
k6-sample   2s

$ kubectl get jobs

NAME                COMPLETIONS   DURATION   AGE
k6-sample-1         0/1           12s        12s
k6-sample-2         0/1           12s        12s
k6-sample-3         0/1           12s        12s
k6-sample-4         0/1           12s        12s

$ kubectl get pods
NAME                      READY   STATUS      RESTARTS   AGE
k6-sample-3-s7hdk         1/1     Running     0          20s
k6-sample-4-thnpw         1/1     Running     0          20s
k6-sample-2-f9bbj         1/1     Running     0          20s
k6-sample-1-f7ktl         1/1     Running     0          20s
```

pod 已经创建出来，并进入 paused 状态，等 operator 确认它们都准备好执行测试。确认之后，operator 会再部署两个 Job：`k6-sample-starter` 和 `k6-sample-initializer`，它们负责确保所有 runner 在同一时刻开始执行，并为这次测试运行算出一组 sanity 限制。

等几秒再列一次 pod：

```
$ kubectl get pods

NAME                          READY   STATUS      RESTARTS   AGE
k6-sample-3-s7hdk             1/1     Running     0          76s
k6-sample-4-thnpw             1/1     Running     0          76s
k6-sample-2-f9bbj             1/1     Running     0          76s
k6-sample-1-f7ktl             1/1     Running     0          76s
k6-sample-initializer-29799   0/1     Completed   0          66s
k6-sample-starter-scw59       0/1     Completed   0          56s
```

好了！starter 和 initializer 都已完成，测试应该正在跑。为了确认，我们看其中一个 Job 的日志：

```
$ kubectl logs k6-sample-1-f7ktl

[...]

Run       [ 100% ] paused
default   [   0% ]

Run       [ 100% ] paused
default   [   0% ]

running (0m00.7s), 02/50 VUs, 0 complete and 0 interrupted iterations
default   [   1% ] 02/50 VUs  0m00.7s/1m00.0s

running (0m01.7s), 03/50 VUs, 13 complete and 0 interrupted iterations
default   [   3% ] 03/50 VUs  0m01.7s/1m00.0s

running (0m02.7s), 05/50 VUs, 41 complete and 0 interrupted iterations
default   [   4% ] 05/50 VUs  0m02.7s/1m00.0s

[...]
```

就这样，测试跑起来了！🎉 几分钟后，再列一次 Job，确认它们都已完成：

```
$ kubectl get jobs

NAME                    COMPLETIONS   DURATION   AGE
k6-sample-initializer   1/1           2s         6m12s
k6-sample-starter       1/1           8s         6m2s
k6-sample-3             1/1           96s        6m22s
k6-sample-2             1/1           96s        6m22s
k6-sample-1             1/1           97s        6m22s
k6-sample-4             1/1           97s        6m22s
```

> 💡 **译注**：initializer 和 starter 是两个只有几秒钟生命的辅助 Job。initializer 负责推导这次运行的规模边界（比如把 `parallelism` 换算成每个 runner 的 VU 份额并写入共享状态），starter 则盯着这些 runner pod 是否都 ready，然后在同一时刻发出「开跑」信号。如果没有这两个 Job，4 个 runner 会因为镜像拉取、调度延迟而错峰启动，压测的爬升曲线就会变成阶梯状，测出来的数字也就不能信了。

### 清理

要清理一次测试运行的痕迹，用部署时同一份 yaml 删除所有资源即可：

```
$ kubectl delete -f /path/to/our/k6/custom-resource.yml

k6.k6.io "k6-sample" deleted
```

这也会一并删掉 operator 创建的所有资源，如下所示：

```
$ kubectl get jobs
No resources found in default namespace.

$ kubectl get pods
No resources found in default namespace.
```

另一种做法是用 `cleanup: "post"` 选项，让 controller 自己清理资源。

### Cloud output

从 [v0.0.7](https://github.com/grafana/k6-operator/releases/tag/v0.0.7) 起，k6 operator 支持 Cloud output（订阅功能）。它是本地 [Cloud output](https://grafana.com/docs/k6/latest/results-output/real-time/cloud/?pg=running-distributed-load-tests-on-kubernetes&plcmt=in-text) 在 Kubernetes operator 场景下的分布式版本。

要用它，首先得部署 k6 Cloud token。做法是取消 [main](https://github.com/grafana/k6-operator/blob/a7c4a3f2ea7341f2ffaa9c28af70f82ebaf53c84/config/default/kustomization.yaml#L66-L75)[`kustomization.yaml`](https://github.com/grafana/k6-operator/blob/a7c4a3f2ea7341f2ffaa9c28af70f82ebaf53c84/config/default/kustomization.yaml#L66-L75) 里 Cloud output 部分的注释，并把你的 token 粘到 `token` 字段。获取 token 见 [Cloud app 的 settings](https://grafana.com/docs/grafana-cloud/k6/author-run/tokens-and-cli-authentication/?pg=running-distributed-load-tests-on-kubernetes&plcmt=in-text#get-a-grafana-stack-api-token)。完成后需要跑一次 `make deploy`，确保 token 被部署进集群：

```
$ make deploy
/Users/simme/.go/bin/controller-gen "crd:trivialVersions=true" rbac:roleName=manager-role webhook paths="./..." output:crd:artifacts:config=config/crd/bases
cd config/manager && /Users/simme/.go/bin/kustomize edit set image controller=ghcr.io/k6io/operator:latest
/Users/simme/.go/bin/kustomize build config/default | kubectl apply -f -
namespace/k6-operator-system unchanged
customresourcedefinition.apiextensions.k8s.io/k6s.k6.io configured
serviceaccount/k6-operator-controller unchanged
role.rbac.authorization.k8s.io/k6-operator-leader-election-role unchanged
clusterrole.rbac.authorization.k8s.io/k6-operator-manager-role configured
clusterrole.rbac.authorization.k8s.io/k6-operator-metrics-reader unchanged
clusterrole.rbac.authorization.k8s.io/k6-operator-proxy-role unchanged
rolebinding.rbac.authorization.k8s.io/k6-operator-leader-election-rolebinding unchanged
clusterrolebinding.rbac.authorization.k8s.io/k6-operator-manager-rolebinding unchanged
clusterrolebinding.rbac.authorization.k8s.io/k6-operator-proxy-rolebinding unchanged
secret/k6-operator-cloud-token-f295md8b95 configured
service/k6-operator-controller-manager-metrics-service unchanged
deployment.apps/k6-operator-controller-manager unchanged
```

注意出现了 `secret/k6-operator-cloud-token-f295md8b95` 这一行。

现在我们只要把 `--out cloud` 传给自定义资源定义：

```
apiVersion: k6.io/v1alpha1
kind: K6
metadata:
  name: k6-sample
spec:
  parallelism: 4
  arguments: --out cloud
  script:
    configMap:
      name: crocodile-stress-test
      file: test.js
```

就这样！测试开始后，每个 runner 会把指标发给 k6 Cloud，我们就能在 app 里看到它们：

必须注意，目前这个功能对 `parallelism` 有限制：不应超过 20。

> #### ⚠️ 删除 operator
>
> 如果你出于某种原因想彻底删掉 operator，在项目根目录跑 `make delete` 即可。
>
> 不过 operator 的设计思路是：让它一直留在集群里，只在需要时 apply 和 delete 真正跑测试用的 k6 自定义资源。

## 需要考虑的事项

operator 让跑分布式负载测试简单了很多，但它仍然带来几个需要提前知晓和规划的缺点或坑。比如缺少指标聚合。

我们会在后续文章里详细讲怎么为这些测试运行搭建监控与可视化，但眼下这份清单是你可以先考虑的：

### 默认不会自动聚合指标

用 operator 跑分布式 k6 测试所产生的指标默认不会被聚合，也就是说每个测试 runner 会各自产出自己的结果和 end-of-test summary。

**要把指标聚合起来一起分析，你需要：**

1. 部署某种监控或可视化软件（比如 [Grafana](https://grafana.com/?pg=running-distributed-load-tests-on-kubernetes&plcmt=in-text)），并配置 k6 自定义资源让 Job 把数据输出到那里。
2. 用 [Logstash](https://github.com/elastic/logstash)、[Fluentd](https://github.com/fluent/fluentd)、Splunk 或类似工具自己解析聚合日志。
3. 从 v0.0.7 起，也可以依赖上面说的 k6 Cloud output 来做聚合。

### 默认不会在运行时跨 Job 评估阈值

由于指标在运行时没有被聚合，你的阈值也不会基于第三方聚合结果来评估。一个解法是在监控或可视化软件里针对「通过的阈值」手工配置告警。

另一个解法是使用 operator v0.0.7+ 与 k6 Cloud output：这种情况下，k6 阈值可以交给 k6 Cloud 来评估。

### 节点过载可能成为瓶颈

你要确保 k6 Job 拿到了足够的 CPU 和内存资源，才能真正把测试打出去。只调 parallelism 可能不够。如果撞上这个问题，可以试试 `separate` 属性。

### 它会抬高总拥有成本

k6 operator 显著简化了在自己集群里跑分布式负载测试的流程。但自托管和数据存储仍然带来维护负担。如果你宁愿跳过这些、也跳过上面列出的其他缺点，直接开始做负载测试，那可以看看 [Grafana Cloud k6 方案](https://grafana.com/products/cloud/k6/?pg=running-distributed-load-tests-on-kubernetes&plcmt=in-text)。

## 延伸阅读

更多信息可以看这些资源：

- [GitHub 上的 k6 operator 项目](https://github.com/grafana/k6-operator)
- [用 Kubernetes 和 k6 做分布式负载测试（k6 Office Hours #72）](https://www.youtube.com/watch?v=5d5zxsGz8L4)（[demo](https://www.youtube.com/watch?v=5d5zxsGz8L4&t=860s) 与 [项目](https://github.com/javaducky/demo-k6-operator)）

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 Grafana k6 与性能测试最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

- **operator 的本质是「把 CR 翻译成 Job」**：`K6` 对象只是声明「跑多少并发、用哪个脚本」，真正的执行单元是 Job 和 pod，所以排障时要先看 Job 再看 pod。
- **同时起跑靠 starter/initializer**：单看 `kubectl get pods` 全是 Running 并不代表压测正确，要确认 starter 已经 Completed，否则各 runner 的爬升是错开的。
- **脚本交付有两条硬约束**：`ConfigMap` 的 key 必须是 `test.js`，且与 `K6` 资源同 namespace——这两点踩错的表现都是「测试不起来，但看不出原因」。
- **聚合是你要自己解决的部分**：多 runner 意味着多份 summary、多份阈值评估结果，Grafana（或 Cloud output）不是可选装饰，而是让结果可读的前提。
- **`parallelism` 不是越大越好**：节点资源不够时，加 Job 只会让瓶颈从 k6 转移到调度和网络；先用 `separate` 把 Job 摊开，再回头判断要不要加机器。
