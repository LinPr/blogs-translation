# Kubernetes 上的 Airflow（一）：一种不同的 Operator

> 原文标题：Airflow on Kubernetes (Part 1): A Different Kind of Operator
> 原文链接：https://kubernetes.io/blog/2018/06/28/airflow-on-kubernetes-part-1-a-different-kind-of-operator/
> 发布日期：2018-06-28
> 原文作者：Daniel Imberman（Bloomberg LP）

---

## 核心要点

- Bloomberg 为 Apache Airflow 实现了 `KubernetesPodOperator`：DAG 里的一个任务不再受 Airflow worker 上已装依赖的限制，而是直接通过 Kubernetes API 启动任意 Pod。
- 它解决的是「同一个 Airflow 集群要同时跑依赖冲突的多套工作负载」这个问题——每个任务自带 Docker 镜像，环境、配置、依赖天然幂等隔离。
- 敏感信息交给 Kubernetes Secret 保管，Airflow worker 全程看不到 API key 与数据库口令，只请求「用这些 secret 建个 Pod」。
- Operator 在 Airflow 里的含义是**任务定义**（类似 `SparkSubmitOperator`），与 Kubernetes 里「Operator = CRD + 控制器」是完全不同的两个概念。
- 工作链路三步：Python client 发请求 → API Server 创建 Pod → Operator 只负责监控状态与收集日志。
- 截至发文该特性尚未正式发布，已合入 Airflow 1.10 分支（executor 处于实验状态），官方 helm chart 与 operator 仍在开发中。

## 导读

这篇文章回答一个很具体的问题：Airflow 的 DAG 写得再灵活，任务最终还是跑在 Airflow worker 这个「公共运行时」里，两拨团队依赖冲突时几乎无解。Bloomberg 的思路是把「运行环境」从 worker 里搬出去，交给 Kubernetes 的 Pod——Airflow 只负责编排与状态跟踪。文中给出了一个可直接跑的最小 DAG、一条 Jenkins → Docker 镜像 → Airflow 的发布流水线，以及手工部署测试环境的六步操作。系列的第二篇会讲 Kubernetes Executor。

---

## 引言

作为 Bloomberg [持续投入 Kubernetes 生态建设](https://www.techatbloomberg.com/blog/bloomberg-awarded-first-cncf-end-user-award-contributions-kubernetes/)的一部分，我们很高兴宣布 Kubernetes Airflow Operator：它让 [Apache Airflow](https://airflow.apache.org/)——一个流行的 workflow 编排框架——能够通过 Kubernetes API 原生地启动任意 Kubernetes Pod。

## 什么是 Airflow？

Apache Airflow 是 DevOps 中「Configuration As Code」哲学的一种落地。Airflow 允许用户用一个简单的 Python 对象 DAG（Directed Acyclic Graph，有向无环图）来启动多步流水线。你可以定义依赖关系、用代码构造复杂工作流，并在一个易读的 UI 里监控定时任务。

## 为什么要把 Airflow 放到 Kubernetes 上？

自诞生以来，Airflow 最大的优势就是灵活性。它为从 Spark、HBase 到各家云厂商服务的广泛集成提供了支持，也通过插件框架提供了简单的扩展能力。但这个项目有一个限制：在执行的那一刻，Airflow 用户被束缚在 Airflow worker 上已有的框架与客户端里。一个组织内可能有各式各样的 Airflow 工作流，从数据科学流水线到应用部署都有。这种用例差异会带来依赖管理问题，因为两个团队的工作流可能用到差异极大的库。

为了解决这个问题，我们利用 Kubernetes 让用户可以启动任意的 Kubernetes Pod 与配置。Airflow 用户现在可以完全掌控自己的运行时环境、资源与 secret，基本上把 Airflow 变成了一个「你想跑什么任务都行」的 workflow 编排器。

## Kubernetes Operator

在继续之前需要澄清：Airflow 中的 [Operator](https://airflow.apache.org/concepts.html#operators) 是一种**任务定义**。用户创建 DAG 时，会用 `SparkSubmitOperator` 或 `PythonOperator` 这样的 operator 去提交/监控一个 Spark 任务或一个 Python 函数。Airflow 内置了面向 Apache Spark、BigQuery、Hive、EMR 等框架的 operator，也提供了 Plugins 入口，让 DevOps 工程师开发自己的连接器。

Airflow 用户一直在寻找让部署与 ETL 流水线更易管理的方式。任何能解耦流水线步骤、同时增强监控的机会，都能减少未来的故障与救火。下面是 Airflow Kubernetes Operator 带来的收益：

- **部署灵活性更高：**
  Airflow 的插件 API 一直是工程师在 DAG 里试验新功能的福音。但不利的一面是，开发者每想创建一个新 operator，就得开发一个全新的插件。现在，任何能在 Docker 容器里跑起来的任务都可以通过同一个 operator 使用，不需要额外维护 Airflow 代码。
- **配置与依赖更灵活：**
  对于在静态 Airflow worker 内运行的 operator，依赖管理会变得相当困难。如果一个开发者想跑一个依赖 [SciPy](https://www.scipy.org) 的任务，再跑一个依赖 [NumPy](http://www.numpy.org) 的任务，他就必须在所有 Airflow worker 上同时维护这两个依赖，或者把任务卸载到外部机器上（而外部机器若以不受跟踪的方式发生变更，就会引入 bug）。自定义 Docker 镜像让用户可以确保任务的环境、配置与依赖完全幂等。
- **用 Kubernetes secret 提升安全性：**
  处理敏感数据是每位 DevOps 工程师的核心职责。Airflow 用户希望尽可能按「严格按需知晓」的原则隔离 API key、数据库口令与登录凭据。有了 Kubernetes operator，用户可以利用 Kubernetes 的 secret 机制存放所有敏感数据。这意味着 Airflow worker 永远不会接触到这些信息，它只需要请求「用所需的那些 secret 构建 Pod」。

## 架构

Kubernetes Operator 使用 [Kubernetes Python Client](https://github.com/kubernetes-client/Python) 生成请求，由 API Server 处理（1）。随后 Kubernetes 用你定义的 spec 启动 Pod（2）。镜像会加载所有必需的环境变量、secret 与依赖，执行单条命令。任务启动之后，operator 只需要监控健康状态、跟踪日志（3）。用户可以选择把日志收集到 scheduler 本地，或送到当前 Kubernetes 集群里的任意分布式日志服务。

{{< figure src="/images/posts/kubernetes/220-airflow-on-kubernetes-part-1-a-different-kind-of-operator/01-operator-flow.svg"
    caption="KubernetesPodOperator 的控制回路：Airflow 侧只发一次创建请求，之后退化为状态轮询与日志拉取，实际执行完全发生在 Pod 内。" >}}

## 使用 Kubernetes Operator

### 一个基础示例

下面这个 DAG 大概是展示 Kubernetes Operator 用法的最简示例。它会在 Kubernetes 上创建两个 Pod：一个带 Python 的 Linux 发行版，一个不带 Python 的基础 Ubuntu。带 Python 的 Pod 会正确执行请求，不带 Python 的那个会向用户报告失败。如果 Operator 正常工作，`passing-task` Pod 应该完成，而 `failing-task` Pod 会向 Airflow webserver 返回失败。

```python
from airflow import DAG
from datetime import datetime, timedelta
from airflow.contrib.operators.kubernetes_pod_operator import KubernetesPodOperator
from airflow.operators.dummy_operator import DummyOperator

default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'start_date': datetime.utcnow(),
    'email': ['airflow@example.com'],
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5)
}

dag = DAG(
    'kubernetes_sample', default_args=default_args, schedule_interval=timedelta(minutes=10))

start = DummyOperator(task_id='run_this_first', dag=dag)

passing = KubernetesPodOperator(namespace='default',
                          image="Python:3.6",
                          cmds=["Python","-c"],
                          arguments=["print('hello world')"],
                          labels={"foo": "bar"},
                          name="passing-test",
                          task_id="passing-task",
                          get_logs=True,
                          dag=dag
                          )

failing = KubernetesPodOperator(namespace='default',
                          image="ubuntu:1604",
                          cmds=["Python","-c"],
                          arguments=["print('hello world')"],
                          labels={"foo": "bar"},
                          name="fail",
                          task_id="failing-task",
                          get_logs=True,
                          dag=dag
                          )

passing.set_upstream(start)
failing.set_upstream(start)
```

> 💡 **译注**：注意这里的两个 operator 是「同一个类、仅镜像不同」——`KubernetesPodOperator` 本身不含任何框架特定逻辑，它只是一个「容器启动器」。这正是它和 `SparkSubmitOperator` 一类 operator 的本质区别：后者把 Spark 的提交参数写进了 Airflow 代码里，前者把「用什么镜像、跑什么命令」全部外化成数据。代价是失败诊断变难了——Pod 起不来时，你得同时看 Airflow 日志和 `kubectl describe pod`，而不是只看一个 Python traceback。

### 但这跟我的工作流有什么关系？

虽然这个例子只用了基础镜像，但 Docker 的魔力在于：同一个 DAG 可以适用于任意「镜像 + 命令」组合。下面是一条在生产环境中用 Airflow DAG 运行代码的推荐 CI/CD 流水线。

#### 1：在 GitHub 上提 PR

用 Travis 或 Jenkins 跑单元与集成测试，想办法让你最喜欢的队友来给你的代码提 PR，然后合并到 master 分支以触发自动化的 CI 构建。

#### 2：通过 Jenkins 走 CI/CD → 生成 Docker 镜像

[在 Jenkins 构建过程中生成 Docker 镜像并升版发布版本号](https://getintodevops.com/blog/building-your-first-docker-image-with-jenkins-2-guide-for-developers)。

#### 3：Airflow 启动任务

最后，把 DAG 更新到新的发布版本，就可以开跑了！

```python
production_task = KubernetesPodOperator(namespace='default',
                          # image="my-production-job:release-1.0.1", <-- old release
                          image="my-production-job:release-1.0.2",
                          cmds=["Python","-c"],
                          arguments=["print('hello world')"],
                          name="fail",
                          task_id="failing-task",
                          get_logs=True,
                          dag=dag
                          )
```

## 启动一个测试部署

由于 Kubernetes Operator 尚未正式发布，我们还没有发布官方的 [helm](https://helm.sh/) chart 或 operator（不过两者都在推进中）。下面我们给出一个基础部署的说明，并正在积极寻找敢于尝鲜的 beta 测试者来试用这个新特性。要试用这套系统，请按以下步骤操作：

### 第 1 步：把 kubeconfig 指向一个 Kubernetes 集群

### 第 2 步：克隆 Airflow 仓库

运行 `git clone https://github.com/apache/incubator-airflow.git` 克隆官方 Airflow 仓库。

### 第 3 步：运行

为了跑这个基础部署，我们借用了目前用于 Kubernetes Executor 的集成测试脚本（本系列下一篇文章会解释它）。要启动这个部署，运行以下三条命令：

```bash
sed -ie "s/KubernetesExecutor/LocalExecutor/g" scripts/ci/kubernetes/kube/configmaps.yaml
./scripts/ci/kubernetes/Docker/build.sh
./scripts/ci/kubernetes/kube/deploy.sh
```

在继续之前，我们先讨论一下这三条命令在做什么：

#### sed -ie "s/KubernetesExecutor/LocalExecutor/g" scripts/ci/kubernetes/kube/configmaps.yaml

Kubernetes Executor 是 Airflow 的另一个特性，它允许把任务作为幂等的 Pod 动态分配。我们把它切换成 LocalExecutor 的原因很简单：一次只引入一个特性。如果你更想试试 Kubernetes Executor，完全可以跳过这一步，我们会在后续文章中详细展开。

#### ./scripts/ci/kubernetes/Docker/build.sh

这个脚本会打包 Airflow master 源码，并基于 Airflow 发行版构建一个 Docker 容器。

#### ./scripts/ci/kubernetes/kube/deploy.sh

最后，我们在你的集群上创建一个完整的 Airflow 部署。这包括 Airflow 配置、一个 postgres 后端、webserver 与 scheduler，以及它们之间的所有必需服务。需要注意的是，提供的 role binding 是 cluster-admin；如果你在集群上没有这一级别的权限，可以在 `scripts/ci/kubernetes/kube/airflow.yaml` 里修改。

### 第 4 步：登录你的 webserver

现在 Airflow 实例已经跑起来了，我们来看看 UI！UI 在 Airflow Pod 的 8080 端口，所以直接运行：

```bash
WEB=$(kubectl get pods -o go-template --template '{{range .items}}{{.metadata.name}}{{"\n"}}{{end}}' | grep "airflow" | head -1)
kubectl port-forward $WEB 8080:8080
```

现在 Airflow UI 就在 http://localhost:8080 上了。登录时直接输入 `airflow`/`airflow`，你就能完全访问 Airflow web UI。

### 第 5 步：上传一个测试文档

要修改/新增你自己的 DAG，可以用 `kubectl cp` 把本地文件上传到 Airflow scheduler 的 DAG 目录。Airflow 随后会读取新 DAG 并自动加载进系统。下面这条命令会把任意本地文件上传到正确的目录：

`kubectl cp <local file> <namespace>/<pod>:/root/airflow/dags -c scheduler`

### 第 6 步：尽情享用！

## 那我什么时候能用上？

这个特性还处于早期阶段，我们希望它能在接下来几个月内正式广泛发布。

## 参与进来

这个特性只是把 Apache Airflow 与 Kubernetes 集成的一系列重大努力的开端。Kubernetes Operator 已经合入 [Airflow 的 1.10 发布分支](https://github.com/apache/incubator-airflow/tree/v1-10-test)（executor 处于实验模式），与之一起的还有一个完全 k8s 原生的 scheduler，叫做 Kubernetes Executor（将有专文介绍）。这些特性仍处于「早期采用者/贡献者能对它们的未来产生巨大影响」的阶段。

对于有兴趣加入这些努力的人，我建议看看以下几步：

- 加入 airflow-dev 邮件列表 [dev@airflow.apache.org](mailto:dev@airflow.apache.org)。
- 在 [Apache Airflow JIRA](https://issues.apache.org/jira/projects/AIRFLOW/issues/) 提 issue。
- 参加我们每周三太平洋时间上午 10 点的 SIG-BigData 会议。
- 在 kubernetes.slack.com 的 #sig-big-data 找到我们。

特别感谢 Apache Airflow 与 Kubernetes 社区，尤其是 Grant Nicholas、Ben Goldberg、Anirudh Ramanathan、Fokko Dreisprong 和 Bolke de Bruin，感谢你们在这些特性以及我们未来工作上的出色帮助。

---

## 总结

- **它把「运行时」从编排器里解耦出来**：Airflow 负责依赖、调度、重试、状态，Pod 负责真正执行。两件事分开之后，DAG 的复用不再受 worker 镜像的限制，同一个 DAG 换镜像即可换运行环境。
- **最大的实际收益是依赖隔离**：SciPy 与 NumPy 冲突这类问题在静态 worker 里只能靠「在每台机器上装齐」或「甩到外部机器」来解决，两种做法都会破坏可复现性；每任务一个镜像让环境变成不可变产物。
- **安全边界更干净**：secret 只被 Pod 引用，Airflow worker 从不持有明文，等于把凭据的可达面从「整个调度器进程」缩到「单个 Pod」。
- **别混淆两个 Operator**：Airflow 的 Operator 是任务模板，Kubernetes 的 Operator 是「CRD + 控制循环」。这篇文章讲的是前者，名字撞车纯属历史巧合。
- **代价要提前想清楚**：Pod 的启动与调度延迟远高于同进程内跑一个 Python 函数，秒级小任务反而更慢；此外每个任务都要拉镜像，镜像仓库会成为新的关键路径。这类工作负载适合「分钟级、重依赖、需隔离」的任务。
- 一句话概括：KubernetesPodOperator 把 Airflow 从「一个会跑任务的调度器」变成「一个会指挥集群的编排器」。

