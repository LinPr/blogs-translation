# 我走进 Kubernetes 历史的这段奇妙旅程

> 原文标题：My exciting journey into Kubernetes’ history
> 原文链接：https://kubernetes.io/blog/2020/05/my-exciting-journey-into-kubernetes-history/
> 发布日期：2020-05-28
> 原文作者：Sascha Grunert（SUSE Software Solutions）

---

## 核心要点

- 作者用 GitHub issues API 导出了约 **91,000** 条 issue 与 PR（原始 JSON 约 **650 MiB**），首次全量拉取耗时约 **8 小时**——因为 API 有速率限制。
- 数据经 `xz(1)` 压缩成约 **25 MiB** 的 tarball 纳入仓库，并用「上次更新时间戳」做增量拉取，把日常更新压到分钟级。
- 建模只用了 release note 作为输入：约 **7,000** 条带 release note 的 PR，其中约 **5,000** 条带 `kind/` 标签，最终做 `kind/bug` 与否的二分类。
- 模型是 tf-idf（51,772 维、(1,2)-gram 词袋）喂两层 64 unit 的 MLP，68 个 epoch 后训练准确率约 92.6%、验证准确率约 77.3%——过拟合明显，但够用于打标签。
- 整条流水线跑在 Kubeflow Pipelines 上，由 Prow 在 PR 事件时触发；master 分支上才补跑 `commit-changes` 与 `rollout`（50% 流量的金丝雀发布），另有 24 小时周期任务兜底更新数据。
- 最终形态是一个 Prow 外部插件：新 PR 出现时调用 kfserving 的预测接口，自动打/去 `kind/bug` 标签，预测错误还能在下一轮训练中被人工纠正回收。

## 导读

这是一篇把「数据科学」真正跑进 Kubernetes 的实践记录：从被速率限制折磨的 8 小时全量抓取，到用 release note 当训练语料、用两层 MLP 做二分类，再到用 Kubeflow Pipelines + Prow + kfserving 把训练、验证、发布、打标签全部自动化。它最有价值的地方不是模型本身（验证准确率 77%，谈不上惊艳），而是那套工程骨架：增量数据同步、用 CI 守住模型精度不退化、用金丝雀发布兜住线上风险。如果你正打算把机器学习工作负载搬上 Kubernetes，这篇文章给的是一个可以照着抄的最小闭环。

---

*编者按：Sascha 是 [SIG Release](https://github.com/kubernetes/sig-release) 的成员，同时也在做许多其他与容器运行时相关的课题。欢迎在 Twitter 上联系他 [@saschagrunert](https://twitter.com/saschagrunert)。*

---

> 一个用 Kubeflow、TensorFlow、Prow 和全自动 CI/CD 流水线，对 90,000 个 GitHub issue 与 pull request 做数据科学的故事。

## 引言

在数据科学领域里工作，选择正确的步骤从来不是一颗银弹。大多数数据科学家可能都有自己的一套工作流，它可能自动化程度高，也可能低，取决于其所处的工作领域。当你想在大规模上自动化工作流时，使用 [Kubernetes](https://kubernetes.io) 会带来巨大的提升。在这篇博文里，我想带你走一遍我的旅程：一边做数据科学，一边把整个工作流集成进 Kubernetes。

我过去几个月所做研究的目标，是从 [Kubernetes 仓库](https://github.com/kubernetes/kubernetes)里那成千上万个 GitHub issue 和 pull request（PR）中找出有用的信息。我最终得到的是一个完全自动化、运行在 Kubernetes 中的持续集成（CI）与持续部署（CD）数据科学工作流，由 [Kubeflow](https://www.kubeflow.org) 和 [Prow](https://github.com/kubernetes/test-infra/tree/master/prow) 驱动。你可能对这两个项目都不熟，但我们会讲到我能详细解释它们各自在做什么的地方。我这项工作的源代码在 [kubernetes-analysis GitHub 仓库](https://github.com/kubernetes-analysis/kubernetes-analysis)中，里面包含了所有与源码相关的内容以及原始数据。但我说到的这些数据要怎么获取呢？故事就是从这里开始的。

## 获取数据

我实验的基础是纯 [JSON](https://en.wikipedia.org/wiki/JSON) 格式的原始 GitHub API 数据。所需数据可以通过 [GitHub issues 端点](https://developer.github.com/v3/issues)获取，它会在 [REST](https://en.wikipedia.org/wiki/Representational_state_transfer) API 中返回所有 pull request 以及普通 issue。第一轮迭代中，我导出了大约 **91,000** 条 issue 与 pull request，形成一个约 **650 MiB** 的巨大数据块。这花了我大约 **8 小时**的数据拉取时间，因为 GitHub API 当然是有[速率限制](https://developer.github.com/apps/building-github-apps/understanding-rate-limits-for-github-apps/)的。为了能把这些数据放进 GitHub 仓库，我选择用 [`xz(1)`](https://linux.die.net/man/1/xz) 压缩。结果是一个大约 [25 MiB 的 tarball](https://github.com/kubernetes-analysis/kubernetes-analysis/blob/master/data/api.tar.xz)，放进仓库刚刚好。

我必须找到一种办法来定期更新数据集，因为 Kubernetes 的 issue 和 pull request 会随着时间被用户更新，也会有新的被创建出来。为了在不必一遍遍等 8 小时的前提下实现持续更新，我现在只拉取[上次更新](https://github.com/kubernetes-analysis/kubernetes-analysis/blob/master/.update)与当前时刻之间的增量 GitHub API 数据。这样，一个持续集成任务就能定期更新数据，而我可以继续用最新可用的数据集做研究。

从工具角度看，我写了一个[一体化 Python 可执行文件](https://github.com/kubernetes-analysis/kubernetes-analysis/blob/master/main)，它允许我们通过专门的子命令，在数据科学实验过程中分别触发不同步骤。例如，要运行整个数据集的导出，可以这样调用：

```
> export GITHUB_TOKEN=<MY-SECRET-TOKEN>
> ./main export
INFO | Getting GITHUB_TOKEN from environment variable
INFO | Dumping all issues
INFO | Pulling 90929 items
INFO | 1: Unit test coverage in Kubelet is lousy. (~30%)
INFO | 2: Better error messages if go isn't installed, or if gcloud is old.
INFO | 3: Need real cluster integration tests
INFO | 4: kubelet should know which containers it is managing
… [just wait 8 hours] …
```

要在仓库中记录的上次时间戳之后更新数据，可以运行：

```
> ./main export --update-api
INFO | Getting GITHUB_TOKEN from environment variable
INFO | Retrieving issues and PRs
INFO | Updating API
INFO | Got update timestamp: 2020-05-09T10:57:40.854151
INFO | 90786: Automated cherry pick of #90749: fix: azure disk dangling attach issue
INFO | 90674: Switch core master base images from debian to distroless
INFO | 90086: Handling error returned by request.Request.ParseForm()
INFO | 90544: configurable weight on the CPU and memory
INFO | 87746: Support compiling Kubelet w/o docker/docker
INFO | Using already extracted data from data/data.pickle
INFO | Loading pickle dataset
INFO | Parsed 34380 issues and 55832 pull requests (90212 items)
INFO | Updating data
INFO | Updating issue 90786 (updated at 2020-05-09T10:59:43Z)
INFO | Updating issue 90674 (updated at 2020-05-09T10:58:27Z)
INFO | Updating issue 90086 (updated at 2020-05-09T10:58:26Z)
INFO | Updating issue 90544 (updated at 2020-05-09T10:57:51Z)
INFO | Updating issue 87746 (updated at 2020-05-09T11:01:51Z)
INFO | Saving data
```

这让我们对项目实际运转的速度有了个概念：在一个周六中午（欧洲时间），5 个 issue 与 pull request 在字面意义上的 5 分钟内被更新了！

有意思的是，Kubernetes 的创始人之一 [Joe Beda](https://github.com/jbeda) 创建的第一个 GitHub issue 就是[提到单元测试覆盖率太低](https://github.com/kubernetes/kubernetes/issues/1)。那个 issue 除了标题之外没有任何进一步描述，也没有像我们在较新的 issue 与 pull request 中见到的那样打上更丰富的标签。但现在我们得进一步挖掘导出的数据，才能用它做点有用的事。

## 探索数据

在开始创建并训练机器学习模型之前，我们必须先了解数据的结构，以及我们总体上想达成什么。

为了更好地感受数据量，我们来看看 Kubernetes 仓库里随着时间创建了多少 issue 与 pull request：

```
> ./main analyze --created
INFO | Using already extracted data from data/data.pickle
INFO | Loading pickle dataset
INFO | Parsed 34380 issues and 55832 pull requests (90212 items)
```

Python 的 [matplotlib](https://matplotlib.org) 模块应该会弹出一张图，大致长这样：

好吧，这看起来不算多壮观，但它让我们对项目在过去 6 年里的成长有了印象。要更好地了解项目的开发速度，我们可以看 *created-vs-closed* 这个指标。意思是：在我们的时间轴上，如果某个 issue 或 pull request 被创建，y 轴加一；如果被关闭，y 轴减一。现在图表长这样：

```
> ./main analyze --created-vs-closed
```

2018 年初，Kubernetes 项目通过了不起的 [fejta-bot](https://github.com/fejta-bot) 引入了更强的生命周期管理。它会在 issue 和 pull request 长时间无人处理后自动关闭它们。这导致了大量 issue 被关闭，而 pull request 被关闭的数量则没有同等幅度。例如，如果我们只看 pull request 的 *created-vs-closed* 指标：

```
> ./main analyze --created-vs-closed --pull-requests
```

整体影响就没那么明显了。我们能看到的是，PR 图里越来越多的峰说明项目在随时间加速。通常来说，蜡烛图（candlestick chart）是展示这类波动性信息的更好选择。我还想指出，项目的发展在 2020 年初看起来略有放缓。

在每次分析迭代里都解析原始 JSON 并不是 Python 里最快的做法。因此我决定把更重要的信息——例如内容、标题和创建时间——解析进专门的 [issue](https://github.com/kubernetes-analysis/kubernetes-analysis/blob/master/src/issue.py) 和 [PR 类](https://github.com/kubernetes-analysis/kubernetes-analysis/blob/master/src/pull_request.py)中。这些数据也会以 [pickle](https://docs.python.org/3/library/pickle.html) 序列化进仓库，从而让整体启动更快，不再依赖那个 JSON 数据块。

在我的分析里，pull request 大体上与 issue 相同，区别在于它包含一条 release note。

Kubernetes 中的 release note 写在 PR 描述里的一个独立 `release-note` 块中，像这样：

````
```release-note
I changed something extremely important and you should note that.
```
````

这些 release note 会在发布创建过程中被[专门的发布工程工具如 `krel`](https://github.com/kubernetes/release#tools)解析，并成为各个 [CHANGELOG.md](https://github.com/kubernetes/kubernetes/tree/master/CHANGELOG) 文件以及 [Release Notes 网站](https://relnotes.k8s.io)的一部分。这看起来像是有很多魔法，但最终整体 release note 的质量要高得多，因为它们容易编辑，而且 PR 审查者能确保我们只记录真正的面向用户的变化，别的都不写。

做数据科学时，输入数据的质量是一个关键方面。我决定聚焦 release note，因为与 issue 和 PR 里的普通描述相比，它们似乎总体质量最高。除此之外，它们容易解析，我们也不需要剥掉[各种 issue 模板](https://github.com/kubernetes/kubernetes/tree/master/.github/ISSUE_TEMPLATE)和 [PR 模板](https://github.com/kubernetes/kubernetes/blob/master/.github/PULL_REQUEST_TEMPLATE.md)产生的文本噪声。

### 标签，标签，还是标签

Kubernetes 中的 issue 和 pull request 在其生命周期里会被打上不同的标签。它们通常通过一个斜杠（`/`）分组。例如，我们有 `kind/bug` 和 `kind/api-change`，或者 `sig/node` 和 `sig/network`。要理解存在哪些标签组、它们在仓库中如何分布，一个简单的办法是把它们画成柱状图：

```
> ./main analyze --labels-by-group
```

看起来 `sig/`、`kind/` 和 `area/` 标签相当常见。像 `size/` 这样的东西暂时可以忽略，因为这些标签是根据 pull request 的代码改动量自动打上的。我们说过想把 release note 作为输入数据，这意味着我们得看看 PR 上标签的分布。也就是说，pull request 上排名前 25 的标签是：

```
> ./main analyze --labels-by-name --pull-requests
```

同样，`lgtm`（looks good to me）这类标签可以忽略，因为现在每个要合并的 PR 都必须看起来没问题。包含 release note 的 pull request 会自动被打上 `release-note` 标签，这让后续过滤更容易。这并不意味着每个带该标签的 PR 都真的包含 release note 块。标签可能是手工打上的，而 release note 块的解析并不是从项目一开始就有的。这意味着我们一方面可能会丢失相当一部分输入数据；另一方面，我们可以专注于尽可能高的数据质量，因为「把标签打对」本身需要项目和贡献者具备一定成熟度。

从标签组的视角看，我选择聚焦 `kind/` 标签。这些标签必须由 PR 作者手动打上，在相当数量的 pull request 上都存在，而且也与面向用户的变化相关。除此之外，每个 pull request 都必须做 `kind/` 选择，因为它是 PR 模板的一部分。

好，那么如果只聚焦带 release note 的 pull request，这些标签的分布是怎样的？

```
> ./main analyze --release-notes-stats
```

有趣的是，我们总共大约有 7,000 个包含 release note 的 pull request，但其中只有约 5,000 个打了 `kind/` 标签。标签分布并不均匀，其中三分之一被标记为 `kind/bug`。这就引出了我数据科学旅程中的下一个决定：我会构建一个二分类器，为了简单起见，它只能区分 bug（通过 `kind/bug`）与非 bug（未打该标签）。

现在的主要目标是：基于我们从社区已有的历史数据，判断新进来的 release note 是否与 bug 相关。

在做这件事之前，我建议你也玩玩 `./main analyze -h` 子命令，探索一下最新的数据集。你也可以查看我在分析仓库里提供的所有[持续更新的资产](https://github.com/kubernetes-analysis/kubernetes-analysis/tree/master/assets)。例如，这些是 Kubernetes 仓库里排名前 25 的 PR 创建者：

## 构建机器学习模型

现在我们对数据集有了概念，可以开始构建第一个机器学习模型了。在真正构建模型之前，我们必须对所有从 PR 中提取出来的 release note 做预处理，否则模型无法理解我们的输入。

### 先做一点自然语言处理（NLP）

一开始，我们得为要训练的内容定义一个词表。我决定从 Python 的 scikit-learn 机器学习库中选用 [TfidfVectorizer](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html)。这个向量化器能接收我们的输入文本，并从中构建出一个巨大的词表。这就是我们所谓的[词袋（bag-of-words）](https://en.wikipedia.org/wiki/Bag-of-words_model)，其 n-gram 范围被设为 `(1, 2)`（unigram 与 bigram）。实践上这意味着我们总是把第一个词和下一个词作为一个词表条目（bigram），同时也把单个词作为词表条目（unigram）。TfidfVectorizer 能够跳过出现次数过多的词（`max_df`），并要求达到最小出现次数（`min_df`）才把词加入词表。我一开始决定不改这些值，只是因为我的直觉是：release note 是每个项目独有的东西。

像 `min_df`、`max_df` 以及 n-gram 范围这类参数，可以看作我们的一部分超参数。这些参数必须在机器学习模型构建完成后的一个专门步骤里优化。这个步骤叫超参数调优，基本意思是我们用不同参数训练多次，比较模型的准确率，然后选出准确率最好的参数。

训练期间，向量化器会生成一个 `data/features.json`，其中包含整个词表。这让我们能很好地理解这样的词表长什么样：

```
[
  …
  "hostname",
  "hostname address",
  "hostname and",
  "hostname as",
  "hostname being",
  "hostname bug",
  …
]
```

这会在整体词袋中产生大约 50,000 个条目，相当多。以往在不同数据集之间的分析表明，考虑这么多特征其实并不必要。一些通用数据集的说法是，整体词表 20,000 个就够了，再多了也不会再影响准确率。为此我们可以使用 [SelectKBest](https://scikit-learn.org/stable/modules/generated/sklearn.feature_selection.SelectKBest.html) 特征选择器来裁剪词表、只保留最优特征。不过，我最终还是决定保留前 50,000 个，以免对模型准确率产生负面影响。我们的数据量相对较少（大约 7,000 个样本），每个样本的词数也少（约 15 个），这已经让我怀疑我们的数据到底够不够。

向量化器不仅能创建词袋，还能把特征编码成[词频–逆文档频率（tf-idf）](https://en.wikipedia.org/wiki/Tf%e2%80%93idf)格式。向量化器的名字正来源于此，而编码的输出是机器学习模型可以直接消费的。向量化过程的全部细节可以在[源码](https://github.com/kubernetes-analysis/kubernetes-analysis/blob/f419ff4a3462bafc0cb067aa6973dc7280409699/src/nlp.py#L193-L235)中找到。

### 创建多层感知机（MLP）模型

我决定选择一个基于 MLP 的简单模型，借助流行的 [TensorFlow](https://www.tensorflow.org/api_docs/python/tf/keras) 框架构建。因为我们的输入数据并不多，所以只用了两个隐藏层，于是模型大体长这样：

创建模型时还需要考虑[许多其他](https://github.com/kubernetes-analysis/kubernetes-analysis/blob/f419ff4a3462bafc0cb067aa6973dc7280409699/src/nlp.py#L95-L100)超参数。这里我不会详细讨论它们，但它们也需要结合我们想要的类别数（本例中只有两个）一起优化。

{{< figure src="/images/posts/kubernetes/333-my-exciting-journey-into-kubernetes-history/02-mlp.svg"
    caption="模型结构：51,772 维的 tf-idf 词袋输入，两层各 64 个 unit 的隐藏层，最后用一个 sigmoid 单元输出「是 kind/bug」的概率。" >}}

### 训练模型

在开始实际训练之前，我们必须把输入数据切分成训练集和验证集。我选择了约 80% 的数据用于训练、20% 用于验证。我们还需要打乱输入数据，以确保模型不受排序问题影响。训练过程的技术细节可以在 [GitHub 源码](https://github.com/kubernetes-analysis/kubernetes-analysis/blob/f419ff4a3462bafc0cb067aa6973dc7280409699/src/nlp.py#L91-L170)中找到。那么现在，我们终于可以开始训练了：

```
> ./main train
INFO | Using already extracted data from data/data.pickle
INFO | Loading pickle dataset
INFO | Parsed 34380 issues and 55832 pull requests (90212 items)
INFO | Training for label 'kind/bug'
INFO | 6980 items selected
INFO | Using 5584 training and 1395 testing texts
INFO | Number of classes: 2
INFO | Vocabulary len: 51772
INFO | Wrote features to file data/features.json
INFO | Using units: 1
INFO | Using activation function: sigmoid
INFO | Created model with 2 layers and 64 units
INFO | Compiling model
INFO | Starting training
Train on 5584 samples, validate on 1395 samples
Epoch 1/1000
5584/5584 - 3s - loss: 0.6895 - acc: 0.6789 - val_loss: 0.6856 - val_acc: 0.6860
Epoch 2/1000
5584/5584 - 2s - loss: 0.6822 - acc: 0.6827 - val_loss: 0.6782 - val_acc: 0.6860
Epoch 3/1000
…
Epoch 68/1000
5584/5584 - 2s - loss: 0.2587 - acc: 0.9257 - val_loss: 0.4847 - val_acc: 0.7728
INFO | Confusion matrix:
[[920  32]
 [291 152]]
INFO | Confusion matrix normalized:
[[0.966 0.034]
 [0.657 0.343]]
INFO | Saving model to file data/model.h5
INFO | Validation accuracy: 0.7727598547935486, loss: 0.48470408514836355
```

[混淆矩阵](https://en.wikipedia.org/wiki/Confusion_matrix)的输出说明我们的训练准确率相当好，但验证准确率本可以再高一点。现在我们可以开始超参数调优，看看能否进一步优化模型输出。这个实验我留给你，提示是 `./main train --tune` 这个 flag。

我们保存了模型（`data/model.h5`）、向量化器（`data/vectorizer.pickle`）和特征选择器（`data/selector.pickle`）到磁盘上，以便之后用于预测，而无需再做额外的训练步骤。

### 第一次预测

现在我们可以从磁盘加载模型，并对一些输入文本做预测来测试它：

```
> ./main predict --test
INFO | Testing positive text:

        Fix concurrent map access panic
        Don't watch .mount cgroups to reduce number of inotify watches
        Fix NVML initialization race condition
        Fix brtfs disk metrics when using a subdirectory of a subvolume

INFO | Got prediction result: 0.9940581321716309
INFO | Matched expected positive prediction result
INFO | Testing negative text:

        action required
        1. Currently, if users were to explicitly specify CacheSize of 0 for
           KMS provider, they would end-up with a provider that caches up to
           1000 keys. This PR changes this behavior.
           Post this PR, when users supply 0 for CacheSize this will result in
           a validation error.
        2. CacheSize type was changed from int32 to *int32. This allows
           defaulting logic to differentiate between cases where users
           explicitly supplied 0 vs. not supplied any value.
        3. KMS Provider's endpoint (path to Unix socket) is now validated when
           the EncryptionConfiguration files is loaded. This used to be handled
           by the GRPCService.

INFO | Got prediction result: 0.1251964420080185
INFO | Matched expected negative prediction result
```

这两个测试都是已经存在的真实例子。我们也可以试试完全不同的东西，比如我几分钟前看到的这条随机推文：

```
./main predict "My dudes, if you can understand SYN-ACK, you can understand consent"
INFO  | Got prediction result: 0.1251964420080185
ERROR | Result is lower than selected threshold 0.6
```

看起来它没有被分类成 release note 里的 bug，这似乎是正常工作的。选一个好阈值也不容易，但至少应该高于 50%。

> 💡 **译注**：这里 0.7728 的验证准确率背后藏着一个很典型的信号——训练准确率 0.9257 对应验证 0.7728，还有混淆矩阵里 `[0.657 0.343]` 这一行，说明「非 bug 类」有 65.7% 被正确识别、34.3% 被误判。这是典型的过拟合：7,000 个样本、每个样本约 15 个词，却要拟合 51,772 维的词表。作者保留 50,000 维而不用 SelectKBest 其实是在赌「特征多不会更差」，代价就是泛化能力。生产环境里这类小样本 NLP 分类器，更稳的做法通常是降维（或直接用推荐好的 20,000 维）+ 更强正则，而不是靠堆 epoch。

## 自动化一切

下一步是找到某种自动化方式，用新数据持续更新模型。如果我改动了仓库里的任何源码，我希望能在不必自己机器上跑训练的前提下，拿到模型测试结果的反馈。我想利用 Kubernetes 集群里的 GPU 训练得更快，并在 PR 合并时自动更新数据集。

借助 [Kubeflow pipelines](https://www.kubeflow.org/docs/pipelines/overview/pipelines-overview)，我们可以满足其中大部分需求。我构建的流水线长这样：

首先，我们检出 PR 的源代码，它会作为输出 artifact 传给所有其他步骤。然后增量更新 API 与内部数据，接着在一个始终最新的数据集上运行训练。训练之后的预测测试会验证我们的改动没有把模型带坏。

我们还在流水线里构建了一个容器镜像。[这个容器镜像](https://github.com/kubernetes-analysis/kubernetes-analysis/blob/master/Dockerfile-deploy)会把先前构建好的模型、向量化器和选择器复制进容器，并运行 `./main serve`。这样做时，我们会启动一个 [kfserving](https://www.kubeflow.org/docs/components/serving/kfserving) Web 服务器，可用于预测。想自己试一下吗？只要发一个像下面这样的 JSON POST 请求，对端点做预测即可：

```
> curl https://kfserving.k8s.saschagrunert.de/v1/models/kubernetes-analysis:predict \
    -d '{"text": "my test text"}'
{"result": 0.1251964420080185}
```

[自定义的 kfserving](https://github.com/kubernetes-analysis/kubernetes-analysis/blob/master/src/kfserver.py)实现相当直白，而部署在底层利用了 [Knative Serving](https://knative.dev/docs/serving) 和一个 [Istio](https://istio.io) ingress gateway，来把流量正确地路由进集群并提供正确的服务集合。

`commit-changes` 与 `rollout` 步骤只在流水线运行于 `master` 分支时才执行。这些步骤确保我们始终在 master 分支上以及 kfserving 部署里都有最新的数据集。[rollout 步骤](https://github.com/kubernetes-analysis/kubernetes-analysis/blob/f419ff4a3462bafc0cb067aa6973dc7280409699/src/rollout.py#L30-L51)会创建一个新的金丝雀部署，它一开始只接收 50% 的入站流量。金丝雀部署成功后，它会被提升为服务新的主实例。这是确保部署按预期工作、并允许在金丝雀发布之后追加测试的好办法。

但如何在创建 pull request 时触发 Kubeflow pipeline 呢？Kubeflow 目前还没有这个特性。所以我决定使用 [Prow](https://github.com/kubernetes/test-infra/tree/master/prow)，这个 Kubernetes 的测试基础设施项目来做 CI/CD。

首先，一个[24 小时周期任务](https://github.com/kubernetes-analysis/kubernetes-analysis/blob/f419ff4a3462bafc0cb067aa6973dc7280409699/ci/config.yaml#L45-L61)确保仓库里的数据至少每天更新一次。然后，如果我们创建了一个 pull request，Prow 会运行整条 Kubeflow pipeline，但不提交也不发布任何变更。如果我们通过 Prow 合并了该 pull request，另一个任务会在 master 上运行，更新数据以及部署。是不是很利落？

{{< figure src="/images/posts/kubernetes/333-my-exciting-journey-into-kubernetes-history/01-pipeline.svg"
    caption="Kubeflow pipeline 的六个步骤：PR 上只跑前五步做回归验证，只有 master 分支才补跑 commit-changes 与 rollout。" >}}

## 自动为新 PR 打标签

预测 API 用来测试很不错，但现在我们需要一个真实世界的用例。Prow 支持外部插件，可用于对任何 GitHub 事件采取行动。我写了[一个插件](https://github.com/kubernetes-analysis/kubernetes-analysis/tree/master/pkg)，它用 kfserving API 对新 pull request 做预测。这意味着如果现在我们在 kubernetes-analysis 仓库里创建一个新的 pull request，就会看到下面这样：

---

好，那我们基于已有数据集里一个真实的 bug 来改一下 release note：

---

机器人会编辑自己的评论，以大约 90% 的概率预测它为 `kind/bug`，并自动打上正确的标签！现在，如果我们把它改回某条不同的——显然是错误的——release note：

---

机器人替我们干活：去掉标签，并告诉我们它做了什么！最后，如果我把 release note 改成 `None`：

---

机器人删掉了评论，这很不错，减少了 PR 上的文本噪声。我演示的所有这些东西都运行在单个 Kubernetes 集群里，这样其实完全不需要把 kfserving API 暴露给公网。这带来了一种间接的 API 速率限制，因为唯一可能的用法只能通过 Prow 机器人用户进行。

如果你想自己试试，欢迎在 `kubernetes-analysis` 里开一个[新的测试 issue](https://github.com/kubernetes-analysis/kubernetes-analysis/issues/new?&template=release-notes-test.md)。这能工作是因为我也为 issue 启用了该插件，而不只是 pull request。

于是，我们有了一个运行中的 CI 机器人，它能基于机器学习模型对新 release note 分类。如果这个机器人跑在官方的 Kubernetes 仓库里，那么错误的标签预测可以被我们手动纠正。这样一来，下一轮训练迭代就会吸收这些纠正，得到一个随时间持续改进的模型。全都完全自动化！

## 总结

感谢你读到这里！这就是我穿过 Kubernetes GitHub 仓库的一小段数据科学旅程。还有很多别的东西可以优化，例如引入更多类别（而不只是 `kind/bug` 或什么都没有），或者用 Kubeflow 的 [Katib](https://www.kubeflow.org/docs/components/hyperparameter-tuning/hyperparameter) 做自动超参数调优。如果你有任何问题或建议，随时联系我。后会有期！

---

## 总结

- **数据获取是整个流程里最贵的一步。** 全量抓取 91,000 条记录要 8 小时（受 API 速率限制），所以工程上的关键设计是「把上次更新时间戳提交进仓库，只拉 delta」——这一步把日常更新从 8 小时压到分钟级，也让 CI 可以周期性地跑。
- **选 release note 当语料是有意的取舍。** 它比其他描述质量高、有 `release-note` 标签可过滤、且无需剥离 issue/PR 模板的噪声；代价是只覆盖约 7,000 条 PR，其中只有约 5,000 条带 `kind/` 标签，样本量偏小。
- **模型很朴素，管线很讲究。** 两层 64 unit 的 MLP + 51,772 维 tf-idf，验证准确率约 77%，谈不上好；但 Kubeflow Pipelines 把「训练 → 预测回归测试 → 构建镜像 → 金丝雀发布」串成了一条每次 PR 都会跑的链路，让模型质量不会悄悄退化。
- **触发层用 Prow 补上了 Kubeflow 的空白。** Kubeflow 本身不监听 GitHub 事件，Prow 的外部插件机制正好补位：PR 事件触发 pipeline，master 分支才允许提交数据与发布，24 小时周期任务保证数据滞后不超过一天。
- **闭环的价值在于「可纠正」。** 机器人打错标签时，人类可以手动改回，下一轮训练就会吸收这个纠正。这比一开始就追求更高准确率更重要——它把标注成本转化成了模型迭代的燃料。
- **边界要说清：** 这是一个单集群内部的自用工具，kfserving 不需要暴露公网，间接的限制就是「只有 Prow 机器人用户能调用」；真要跑在官方仓库上，还得考虑误判率对 43,000 名贡献者的干扰成本。
