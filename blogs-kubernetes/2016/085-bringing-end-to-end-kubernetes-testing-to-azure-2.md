# 把 Kubernetes 端到端测试带到 Azure（第二部分）

> 原文标题：Bringing End-to-End Kubernetes Testing to Azure (Part 2)
> 原文链接：https://kubernetes.io/blog/2016/07/bringing-end-to-end-kubernetes-testing-to-azure-2/
> 发布日期：2016-07-18
> 原文作者：Travis Newhouse（AppFormix）

---

## 核心要点

- Kubernetes 的 e2e 测试长期由 Google 托管在 GCE/GKE 上跑，submit-queue 的门禁检查只是其中一部分用例，覆盖面受限于平台数量。
- 联邦化测试（federated testing）的思路是让各方自建测试任务、把结果汇入统一的测试历史看板，从而扩大平台覆盖。
- Azure 的接入做法是在私有 Jenkins 里定义 nightly job：用 kube-up.sh 在 Azure 的 Ubuntu 虚机上部署集群、跑 e2e，再把结果按看板可消费的格式传到 GCS。
- 贡献一个联邦测试只需四步：建 GCS bucket、定义自动化任务、用脚本上传结果、给 test-infra 提 PR 把结果接入看板。
- 跑了数周就发现两个真实问题并提交了修复：OpenVPN 证书脚本因变量只在 cluster/ubuntu 初始化而破坏其他平台，以及 DaemonSet 单测里一个未使用的 import 让 golang 1.4 编译失败。

## 导读

这是「把 Kubernetes 端到端测试带到 Azure」系列的第二篇，第一篇讲怎么用「开发版发行脚本」把集群装起来，这一篇讲装起来之后怎么持续验证。文章的核心不只是 Azure 上的那条测试流水线，而是一套让外部组织能参与上游质量保障的协作机制：联邦测试。读完之后你会明白为什么 e2e 结果需要一个统一的看板、一个外部平台接入上游测试要跨过哪四道门槛，以及为什么「多平台跑同一套测试」本身就能把平台耦合的 bug 挤出来。

---

历史上，Kubernetes 的测试一直由 Google 托管，在 [Google Compute Engine](https://cloud.google.com/compute/)（GCE）和 [Google Container Engine](https://cloud.google.com/container-engine/)（GKE）上运行 e2e 测试。事实上，submit-queue 的门禁检查就是这些测试平台上所执行用例的一个子集。联邦化测试旨在扩大测试覆盖：让各个组织能够为多种平台托管测试任务，并把测试结果贡献出来，使 Kubernetes 项目整体受益。Google 的 Kubernetes 测试团队成员与 SIG-Testing 共同创建了一个 [Kubernetes 测试历史看板](http://storage.googleapis.com/kubernetes-test-history/static/index.html)，发布所有联邦测试任务的结果（包括 Google 自己托管的那些）。

本文介绍我们如何为 Azure 扩展 e2e 测试任务，并演示如何向 Kubernetes 项目贡献一个联邦测试。

**面向 AZURE 的端到端集成测试**

在成功实现[「开发版发行脚本」，用来自动化在 Azure 上部署 Kubernetes](https://kubernetes.io/blog/2016/06/bringing-end-to-end-testing-to-azure)之后，我们的下一个目标就是运行 e2e 集成测试，并把结果分享给 Kubernetes 社区。

我们在私有 Jenkins 服务器里定义了一个 nightly 任务，从而把「在 Azure 上执行 Kubernetes e2e 测试」这套流程自动化。图 2 展示了这个工作流：用 kube-up.sh 把 Kubernetes 部署到 Azure 上运行的 Ubuntu 虚拟机，然后执行 e2e 测试。测试完成后，任务把测试结果与日志上传到某个 Google Cloud Storage 目录，格式可以被[生成测试历史看板的脚本](https://github.com/kubernetes/test-infra/tree/master/jenkins/test-history)处理。我们的 Jenkins 任务使用 hack/jenkins/e2e-runner.sh 与 hack/jenkins/upload-to-gcs.sh 这两个脚本，按正确格式产出结果。

|  |
| 图 2 - nightly 测试任务的工作流 |

> 💡 **译注**：为什么 e2e 结果非要绕一次 Google Cloud Storage，而不是直接给看板发个 HTTP 请求？因为联邦测试的参与方散落各处、网络策略各不相同，一个公共可写的对象存储是最低公约数：上传方只需要写权限与固定的目录约定，消费方（test-infra 里的脚本）按同样约定批量读取，双方不需要同时在线，也不需要互相开放入站。代价是格式耦合——bucket 里的目录结构和文件内容必须严格符合看板脚本的预期，否则数据「上传成功」却永远不会出现在任何页面上。这也是为什么贡献流程把「提 PR 改 test-infra」单列成第四步：前三步只是把数据放进去，最后一步才让它被真正消费。

**如何贡献一个 E2E 测试**

在构建 Azure e2e 测试任务的整个过程中，我们一直与 [SIG-Testing](https://github.com/kubernetes/community/tree/master/sig-testing) 的成员协作，寻找把结果发布给 Kubernetes 社区的途径。这次协作的成果是一批文档，以及一条精简过的「贡献联邦测试结果」流程。贡献 e2e 测试结果可以归纳为四步。

1. 创建一个 [Google Cloud Storage](https://cloud.google.com/storage/) bucket，用于发布结果。
2. 定义一个运行 e2e 测试的自动化任务。只要设置几个环境变量，hack/jenkins/e2e-runner.sh 就会部署 Kubernetes 二进制并执行测试。
3. 用 hack/jenkins/upload-to-gcs.sh 上传结果。
4. 提一个 pull-request，修改 [kubernetes/test-infra](https://github.com/kubernetes/test-infra) 里的几个文件，把结果接入测试历史看板。

联邦测试文档更详细地描述了这些步骤。运行 e2e 测试与上传结果的脚本，简化了贡献新联邦测试任务的工作。至于搭建自动化测试任务、准备合适的 Kubernetes 部署环境的具体做法，则留给读者按自己的偏好决定。对使用 Jenkins 的组织来说，GCE 与 GKE 测试的 jenkins-job-builder 配置可以作为有用的示例。

{{< figure src="/images/posts/kubernetes/085-bringing-end-to-end-kubernetes-testing-to-azure-2/01-flow.svg" caption="nightly 任务是一条单向流水线：kube-up.sh 在 Azure 上把集群装起来，e2e 跑完后由 upload-to-gcs.sh 把结果推到一个公共 bucket，看板脚本再从这里读取——上传格式与看板消费格式必须严格对齐，否则数据进了桶也不会出现在看板上。" >}}

**回顾**

Azure 上的 e2e 测试已经跑了好几周。这期间我们在 Kubernetes 里发现了两个问题，Weixu Zhuang 立即发布了修复，并已合入 Kubernetes 的 master 分支。

第一个问题出现在我们想通过 SaltStack 在 Azure 的 Ubuntu 虚机上拉起 Kubernetes 集群的时候。有一个提交（07d7cfd3）修改了 OpenVPN 证书生成脚本，让它使用一个只由 cluster/ubuntu 下的脚本初始化的变量。证书生成脚本对参数是否存在的严格检查，导致其他使用该脚本的平台（例如我们为支持 Azure 所做的改动）失败。我们提交了一个[修复该问题的 pull-request](https://github.com/kubernetes/kubernetes/pull/21357)，用默认值初始化这个变量，让证书生成脚本在各平台类型上都更健壮。

第二个 [pull-request 清理了 DaemonSet 单元测试文件里一个未使用的 import](https://github.com/kubernetes/kubernetes/pull/22321)。这条 import 语句让单元测试在 golang 1.4 下报错失败。我们的 nightly Jenkins 任务帮我们发现了这个错误，我们随即推了修复。

**结论与后续工作**

为 Azure 增加 nightly e2e 测试任务，帮助定义了「向 Kubernetes 项目贡献联邦测试」的流程。在工作过程中，当我们的 Azure 测试任务识别出兼容性问题时，我们也立即看到了把测试覆盖扩展到更多平台的好处。

我们要感谢 Aaron Crickenberger、Erick Fejta、Joe Finney 和 Ryan Hutchinson，感谢他们帮助我们把这个 Azure e2e 测试的结果整合进 Kubernetes 测试历史。如果你想参与测试工作、帮助 Kubernetes 做出稳定高质量的版本，欢迎加入 [Kubernetes 测试 SIG（sig-testing）](https://github.com/kubernetes/community/tree/master/sig-testing)。

## 总结

- 联邦测试的价值在于「平台多样性即测试维度」：同一套 e2e 用例换个平台跑，暴露出来的是平台耦合缺陷，而不是功能缺陷。
- 接入成本被刻意压低到四步，关键在于脚本（e2e-runner.sh、upload-to-gcs.sh）把「跑测试」和「按看板格式上报」都封装好了，贡献者只需要提供存储桶与调度。
- 最容易踩的坑是上传格式：结果必须符合 test-infra 里看板脚本的预期，否则数据传上去了也不会被消费。
- 这篇文章本身就是一个 bug 报告：证书脚本依赖某个平台专属脚本初始化的变量，是典型的「隐式全局依赖」缺陷；跨平台测试正是发现这类问题的最经济手段。
- 对今天的读者，具体路径（hack/jenkins/*、图 2 里的私有 Jenkins）已过时，但「让外部平台持续跑上游测试并汇入统一看板」这个模式，后来演化成了各云厂商的 conformance 与 CI 体系。
