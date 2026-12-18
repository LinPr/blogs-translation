# 时间序列数据的异常检测：技术与模型

> 原文标题：Anomaly Detection for Time Series Data: Techniques and Models
> 原文链接：https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-3/
> 发布日期：2023-11-29

---


## 核心要点

- 二值型：给出 {0, 1} 集合中的一个确定标签
- 概率型：给出 [0, 1] 区间内的概率分数，表示模型对预测的置信度或确定程度
- 在监督式异常检测中，我们使用的数据集中，实例已经按照明确定义的判别标准被预先标注为正常（is_anomaly=0）或异常（is_anomaly=1）
- 其余所有点都自动视为「正常」（is_anomaly=0）
- 半监督式异常检测技术的前提是：训练数据集只包含标注为「正常」（is_anomaly=0）的实例

## 导读

二值型：给出 {0, 1} 集合中的一个确定标签；概率型：给出 [0, 1] 区间内的概率分数，表示模型对预测的置信度或确定程度；在监督式异常检测中，我们使用的数据集中，实例已经按照明确定义的判别标准被预先标注为正常（is_anomaly=0）或异常（is_anomaly=1）。全文分 1 个小节展开。

---

欢迎来到《时间序列数据异常检测》手册第三章！

本系列博文旨在深入剖析异常检测与根因分析的基础知识，同时探讨数据的[时间序列特性](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#time-series)所带来的挑战，并把技术黑话拆解成易于理解的语言。

在本文**（第三章）**中，我们继续探索时间序列数据的异常检测，进入高级技术与模型应用的领域。我们将重点介绍概念框架与方法论（例如[时间序列预测](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#time-series-forecasting)、统计邻近度等），以及它们各自的优势、劣势，还有基于现有数据性质的适用性。

**博文系列导航**：

- [第一章：导论](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/)
- [第二章：异常类型](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-2/)
- 第三章：技术与模型（你在这里）
- 敬请期待下一章关于[异常检测](https://victoriametrics.com/tags/anomaly-detection/)的根因分析！

## 异常检测技术

异常检测方法通常可以划分为三大类，每类的区别在于所使用的训练数据类型以及所采用的具体技术：

- **[监督式方法](#supervised-anomaly-detection)**：依赖预先标注的数据集来训练模型，让模型基于学到的模式区分正常与异常实例。
- **[半监督式方法](#semi-supervised-anomaly-detection)**：只使用标注为正常的数据集来识别偏离，把异常检测变成「找出与所学常规显著不同之处」的过程。
- **[无监督式方法](#unsupervised-anomaly-detection)**：完全不依赖任何外部标注数据，仅依靠数据的内在性质，通过聚类、密度或其他统计方法来检测异常。

三类方法的差别，本质上是「标注信息有多少」的差别：

```
                 标注数据                    检测方式                 典型算法
        ┌──────────────────────┐   ┌──────────────────────┐   ┌───────────────────┐
        │ 正常 + 异常都标注     │──▶│ 学一个二分类边界      │──▶│ LogReg / RF / SVM │
        │ is_anomaly ∈ {0,1}   │   │ 输出 label 或 prob    │   └───────────────────┘
        └──────────────────────┘   └──────────────────────┘
                  ▲
                  │ 标注成本递减
                  ▼
        ┌──────────────────────┐   ┌──────────────────────┐   ┌───────────────────┐
        │ 只标注「正常」        │──▶│ 刻画正常区域的边界    │──▶│ LOF / One-Class   │
        │ is_anomaly = 0       │   │ 越界即异常(novelty)   │   │ SVM               │
        └──────────────────────┘   └──────────────────────┘   └───────────────────┘
                  ▲
                  │
                  ▼
        ┌──────────────────────┐   ┌──────────────────────┐   ┌───────────────────┐
        │ 完全不标注            │──▶│ ① 分布假设：离群点    │──▶│ IsolationForest / │
        │ 只有观测值            │   │ ② 预测假设：偏离预测  │   │ Prophet / ARIMA   │
        └──────────────────────┘   └──────────────────────┘   └───────────────────┘
```

> 💡 **译注**：**新颖性检测（novelty detection）** 与 **离群点检测（outlier detection）** 常被混用，但训练数据的含义不同：outlier detection 是在同一批含噪数据上找出「离群点」，训练集中已包含异常；novelty detection 则只在纯「正常」数据上拟合边界，再判断新来的样本是否越界。`scikit-learn` 中 LOF 用 `novelty=False/True` 切换这两种语义，选错模式会直接改变异常分数的含义。

在每一类中，我们都会探讨几个关键主题：

- **方法简介**：基本说明其运作方式以及所依赖的假设。
- **指南**：推荐的做法与有用的经验法则。
- **示例算法**：简单但有效的入门算法，特别适合希望从技术角度深入的人。
- **如何产出异常**：如何把模型的输出转换成异常分数，尤其是当模型本身并不自动提供此功能时。
- **适用领域**：说明每种方法通常最有效的领域，考虑数据复杂度以及对领域专家输入的依赖程度。该节包含一个可折叠子节，内有示例——点击即可展开。

### 监督式异常检测

在监督式异常检测中，我们使用的数据集中，实例已经按照明确定义的判别标准被预先标注为*正常*（`is_anomaly=0`）或*异常*（`is_anomaly=1`）。这一方法在这些标注数据集上训练模型，使模型能够通过比对已学到的数据模式，把**未见过的数据实例**归类为「正常」或「异常」。通常，这类任务被当作[不平衡](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#imbalanced-data)二分类问题处理，输出可以是：

- *二值型*：给出 `{0, 1}` 集合中的一个确定标签。
- *概率型*：给出 `[0, 1]` 区间内的概率分数，表示模型对预测的置信度或确定程度。

下面展示已标注异常（`is_anomaly=1`，**黑色**点）在示例数据上的样子。
其余所有点都自动视为「正常」（`is_anomaly=0`）

**指南**

- 当你拥有**高质量的标注数据集**，并且清楚**在业务语境中什么才算异常**时，采用这些技术与机器学习模型。
- 监督式学习**擅长处理已知类型的异常**，但可能无法有效识别**完全不同于既有模式的全新行为**。
- 请注意，这类数据集中正常实例与异常实例的分布往往[严重不平衡](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#imbalanced-data)。

**注意**：如果不定期重新训练，这些模型的**有效性与准确度可能随时间下降**。例如，一年前训练的模型当时只见过少量异常，面对当前的数据趋势可能表现不佳。

#### 示例算法

- **Logistic Regression**：二分类任务中简单而有效的模型。在 [`scikit-learn`](https://scikit-learn.org) 中可用 [`LogisticRegression`](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html) 实现。该模型特别适合决策边界为线性的数据集。
- **Random Forest**：通过组合多棵决策树来提升模型处理非线性关系复杂数据集的能力，性能稳健。可使用 [`scikit-learn`](https://scikit-learn.org) 中的 [`RandomForestClassifier`](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html) 实现。
- **Support Vector Machine（SVM）**：在高维空间中有效，特别适合正常与异常之间界限清晰分明的情形。SVM 可用 [`scikit-learn`](https://scikit-learn.org) 中的 [`SVC`](https://scikit-learn.org/stable/modules/generated/sklearn.svm.LinearSVC.html) 实现。

#### 如何产出异常

- **二分类**：当模型预测类别标签为 1（异常）时即判定为异常。例如使用 Logistic Regression，若 `model.predict(instance)` 返回 `1`，该实例即被分类为异常。
- **概率输出**：此时根据*第一类（异常）*概率的阈值来判定异常。例如使用 Logistic Regression，若 `model.predict_proba(instance)[1] > threshold`，该实例即被分类为异常。

#### 适用领域

在许多情况下，若没有深厚的领域知识或大量分析，异常并不会立刻显现。不过某些领域更适合预先标注异常：这些领域的异常通常定义明确、可观测，并且随时间保持一致，因此更容易识别和标注。

**示例（点击展开）**

- **金融市场分析**：在金融时间序列数据中，异常常可明确标注为股价的突然飙升或暴跌、异常交易量或不规则的市场波动。这些已标注实例使该领域非常适合用监督式模型在未来数据中检测相似模式。
- **能耗监测**：在能源领域，用电量的时间序列数据往往呈现清晰模式。能耗的意外激增或骤降（常由设备故障或外部因素导致）可以预先标注，用于训练有效模型。
- **医疗监护系统**：在心率或血压监测等医疗时间序列数据中，突然的尖峰或不规则模式往往提示某些医疗状况。这些异常可以依据既往患者数据明确标注，从而训练模型在实时监护中检测相似异常。
- **工业设备监测**：在制造业与工业场景中，设备传感器数据常遵循可预测的时间序列模式。过度振动、温度变化或噪声水平等偏离可以预先标注为异常，指示设备故障或维护需求。
- **Web 流量分析**：在 Web 分析场景中，网站流量的突然激增或骤降等时间序列异常，可能指示服务器故障或内容爆红等事件。这些异常易于标注，可用于训练更精确的监控模型。

### 半监督式异常检测

半监督式异常检测技术的前提是：训练数据集**只包含标注为「正常」**（`is_anomaly=0`）的实例。在这种设置下，若某个未见过的数据实例与训练数据学到的特征高度吻合，则判为正常；偏离这些特征则意味着异常。

这种方法常被称为[新颖性检测（novelty detection）](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#novelty-detection)。

下图用透明边界框标出「正常」数据的区域，其中的时间序列表现出预期行为。相比为前面讨论的纯监督式学习逐一标出大量单独异常点，标注这样连续、范围较大的区域通常更简单、更省时。

**指南**

- 当你的数据集质量高、且几乎只包含**非异常**数据点时，选择这些方法与机器学习模型。这可能需要领域专家参与，才能准确地把时间序列中的某些时段标注为「正常」。
- 然而，半监督式异常检测的效果取决于「正常」标注的准确性，并且**可能漏掉与正常模式微妙混合的异常**。
- 对于同时提供 [outlier](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#outlier-detection) 与 [novelty detection](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#novelty-detection) 两种模式的算法，建议在配置中切换到 `novelty` 模式。例如 `scikit-learn` 中的 [Local Outlier Factor（LOF）算法](https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.LocalOutlierFactor.html)配合 `novelty=True`。

**示例算法**

- **[Local Outlier Factor（LOF）](https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.LocalOutlierFactor.html)**：擅长检测数据中的局部偏离，在 `novelty=True` 模式下处理时间序列数据尤为有用。
- **[One-Class SVM](https://scikit-learn.org/stable/modules/generated/sklearn.svm.OneClassSVM.html)**：适合在高维空间中刻画「正常」数据分布，把偏离该学到的分布的点（即「离得很远」的点）识别为异常。

#### 适用领域

在半监督式异常检测中，数据收集通常比监督式方法更容易，因为主要工作是找出时间序列中数据以正常为主或完全正常的时段或区域，从而减少大量人工标注的需求。

**示例（点击展开）**

- **环境监测**：在天气或污染监测等领域，可以随时间收集大量「正常」数据，据此检测气候突变或污染激增等异常。
- **预测性维护**：在工业场景中，可用设备正常运行时的传感器数据训练模型，随后检测出预示潜在故障或维护需求的偏离。
- **医疗监护系统**：ECG 或血糖水平等连续监护数据通常包含长时间的正常模式，可据此检测指示医疗状况的异常。

#### 如何产出异常

在半监督式学习中，把模型预测转换为异常分数，需要量化数据点偏离既定「正常」模式的程度。偏离越大，异常分数越高，表示该实例越可能是异常。

有些模型让这件事更省心，会直接[返回预测标签](https://scikit-learn.org/stable/modules/generated/sklearn.svm.OneClassSVM.html#sklearn.svm.OneClassSVM.predict)（即 `{-1, 1}`），其中 `-1` 可直接作为异常标签。

### 无监督式异常检测

无监督式异常检测技术的前提是**不存在标注过的训练数据集**。这一方法特别适合标注数据*不切实际或不可能*的场景。

底层方法的核心假设通常是：

1. **异常显著少于正常数据**：这一假设支撑了许多把异常识别为「相对多数数据显著偏离」的算法。示例算法包括：

   - [Isolation Forest](https://docs.victoriametrics.com/anomaly-detection/components/models/index.html#isolation-forest-multivariate)
   - [Elliptic Envelope](https://scikit-learn.org/stable/modules/generated/sklearn.covariance.EllipticEnvelope.html#sklearn.covariance.EllipticEnvelope)
   - [Local Outlier Factor](https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.LocalOutlierFactor.html#sklearn.neighbors.LocalOutlierFactor) 的 `novelty=False` 模式
   - 以及其他算法。

   这类方法围绕正常点构造某种*置信区间（或可信区域）*。超出该区间的异常（**黑色**点）便能在无监督方式下被识别出来。

2. **对底层过程建模并预测未来行为**：这类方法通过分析过去来预测时间序列的未来值，并把显著偏离预测的点标记为异常。这种方法可以同时归类为：

   - [无监督学习](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#unsupervised-learning)：事先不知道任何目标（异常）。
   - [自监督学习](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#self-supervised-learning)：用数据本身（`y == X`）进行学习并推导预测。
   - [时间序列预测](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#time-series-forecasting)：基于过程的过去/当前值预测其未来值。

   下图展示预测出的未来（预期行为）与实际行为之间的偏离。偏离的幅度与异常分数的严重程度相关；偏离越大，异常分数越高。

**指南**

- 当没有干净和/或已标注的数据集时，选择这些技术与模型。此方法在标注不切实际的环境中表现出色，但可能难以处理**与正常数据高度相似的细微异常**。
- 视数据复杂度而定（例如是否存在[趋势](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#trend)或[季节性](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#seasonality)），你可以在 `1. 基于分布的算法`（如 Isolation Forest）与 `2. 时间序列预测`技术之间选择。此时异常分数被视为相对预测值的偏离，而预测值被当作「预期」的正常行为。

**时间序列示例算法**

- [Facebook 的 Prophet](https://docs.victoriametrics.com/anomaly-detection/components/models/index.html#prophet)：最适合处理具有强季节效应、变点与趋势的时间序列。
- [(S)ARIMA(X)](https://www.statsmodels.org/dev/generated/statsmodels.tsa.arima.model.ARIMA.html)：适合具有清晰、明确趋势的时间序列。
- [Holt-Winters 指数平滑](https://docs.victoriametrics.com/anomaly-detection/components/models/index.html#holt-winters)：有效刻画时间序列数据中较简单的季节性与趋势。
- 诸如 [LightGBM](https://lightgbm.readthedocs.io/en/stable/) 的机器学习算法，尤其是在配合时间序列专用特征时。
- [Z-score 或滚动分位数](https://docs.victoriametrics.com/anomaly-detection/components/models/index.html#z-score)等简单技术，在某些时间序列场景中效果出奇地好。

#### 适用领域

在难以定义或标注时间序列正常行为的领域，无监督式异常检测非常有效。这类领域包括：

**示例（点击展开）**

- **电网监测**：电网中能耗与发电的波动依赖众多变量，难以标注为正常或异常。无监督模型可以识别可能指示电网问题或低效的不寻常模式。
- **地震活动监测**：地震与火山活动数据是「正常模式难以定义」的典型时间序列。无监督技术可以检测出预示潜在地震事件的异常。
- **交通流分析**：城市交通与公共交通系统因时段、天气、活动等因素而呈现复杂的时间序列模式。无监督模型可以识别不规则的交通模式或中断。
- **供应链与库存管理**：在物流中，货物流动与库存水平构成难以人工标注的复杂时间序列。无监督模型可以检测出可能指示供应链中断或需求激增的不寻常模式。
- **天文数据分析**：天文观测数据（如恒星的光变曲线）是复杂的时间序列，其中的异常（如系外行星凌日或恒星耀斑）难以标注。无监督技术是识别这些稀有事件的关键。

**注意**：这些领域的共同特点是时间序列数据复杂多变，因此无监督式异常检测成为识别「相对错综复杂、常常难以预测的模式」之显著偏离的重要工具。

---

### 小结：异常检测没有放之四海皆准的方案

当我们穿行于异常检测的复杂世界时会发现，**不存在通用解法，在监控与可观测性领域尤其如此**：

- [时间序列数据](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#time-series)的复杂性要求我们**对所涉具体领域有深入而细致的理解**。
- 承认**时间与资源的局限**，对制定既务实又有效的策略至关重要。
- 可用的方法多种多样——**每种方法在特定任务与领域各有优势**——这让我们能够自信而精确地应对异常检测的挑战。

这样的思路使我们能够构建不仅有效、而且高效的方案，精准贴合数据的细微差异与实际运营需求。

---

想试试 [**VictoriaMetrics Anomaly Detection**](https://victoriametrics.com/products/enterprise/anomaly-detection) 如何增强你的监控吗？可在[此处](https://victoriametrics.com/products/enterprise/trial/)申请试用，如有问题欢迎[联系我们](https://victoriametrics.com/contact-us/)。

- [anomaly detection](https://victoriametrics.com/blog/tags/anomaly-detection/)
- [handbook](https://victoriametrics.com/blog/tags/handbook/)
- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [vmanomaly](https://victoriametrics.com/blog/tags/vmanomaly/)

---

## 总结

**关键结论**

- 二值型：给出 {0, 1} 集合中的一个确定标签
- 概率型：给出 [0, 1] 区间内的概率分数，表示模型对预测的置信度或确定程度
- 在监督式异常检测中，我们使用的数据集中，实例已经按照明确定义的判别标准被预先标注为正常（is_anomaly=0）或异常（is_anomaly=1）

**行文脉络**

- 异常检测技术

*（本段由正文结构与核心要点自动整理。）*
