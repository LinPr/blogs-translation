# 用开源工具 Tackle Container Advisor 为你的应用组合找到最佳容器化路径

> 原文标题：Finding the best containerization approach for your application portfolio with open source tool Tackle Container Advisor
> 原文链接：https://www.cncf.io/blog/2022/01/17/finding-the-best-containerization-approach-for-your-application-portfolio-with-open-source-tool-tackle-container-advisor/
> 发布日期：2022-01-17
> 原文作者：Raju Pavuluri

---

## 核心要点

- TCA（Tackle Container Advisor）把「判断一个应用能不能上容器」拆成评估与规划两步：先从不规范的描述里抽出标准化实体与版本，再拿实体去 DockerHub、OpenShift、Operator 三个目录里找候选镜像。
- 支撑这套判断的是一张知识图谱，记的是「某个软件版本能否跑在某个 OS 上、有没有现成镜像」这类事实，因此调研结果可复用、可增量更新，不必每个应用从零查一遍。
- 推荐结果带置信度分数，示例应用在 DockerHub 目录下为 83%、OpenShift 目录下为 93%，差距来自镜像是否已自带 Python / C 这类运行时。
- 目标是「成千上万个应用」而不是几个：开发者对着 API 用 curl 或 Swagger 页面调，外层用一个简单的 Python 包装器就能并发批量跑。
- 部署成本极低：`git clone` 之后执行 `sh run.sh`，就会构建出 `aca_backend_api` 镜像并启动容器，API 通过 `http://localhost:8000` 暴露。

## 导读

这篇文章回答的是「企业里几万个应用，怎么快速判断哪个能容器化、能的话镜像从哪来」。作者的结论是：靠人肉梳理描述不现实，应该把这件事做成「描述 → 标准化实体 → 镜像」的两阶段自动化流程，中间用一个知识图谱承载软件与镜像的对应关系。文章给了完整的操作路径——从一条 `sh run.sh` 起服务，到用 Swagger 页面调用评估与规划接口，再到三种镜像目录下置信度的差异。读完你能判断这类工具适合接在现代化改造流程的哪个环节，也能看懂置信度分数差异背后的原因。

---

**应用现代化（Application Modernization）**

应用现代化牵涉的面很广——从应用改造、数据现代化，一直到业务转型。

像本文讨论的 TCA 这类 AI 驱动的工具，目标是通过自动化让「上云」这件事变轻松。

**容器化的角色**

容器化评估与规划，是整个现代化旅程中最重要、可能也是最该先做的一步。容器化的应用提供了一种一致、安全、与操作系统无关且可移植的方式，在云上运行可伸缩的应用，因此在现代化旅程中是一项赢面很大的选择。

**Tackle Container Advisor（TCA）**

TCA 属于 Konveyor（<https://www.konveyor.io>）项目社区的一部分。Konveyor 的目标是帮助人们把应用现代化并迁移到混合云，专注于构建面向容器与 Kubernetes 采纳的工具。

**为什么需要 TCA**

作为工程师或开发者，想到容器化时，我们通常想到的是几个应用、一些中间件、一个数据库和一门语言——然后去找有没有现成的容器镜像能满足需求。这要花时间调研：搞清楚软件的不同版本及其相互依赖关系、它们能不能跑在某个特定的 OS 上，等等。现在想象一家企业：这类应用可能有几万个，而且它们的描述往往不遵循任何标准。

比如，看看这样的应用描述：

- **应用 1**：cobol  java javascript:  : , , unix/mainframe, unix/mainframe: unknown , db2    oracle 10g    oracle 8i    vsam    other – db2 v9, , ibm-db2-v9, oracle-oracledb-10g, oracle-oracle db-8i
- **应用 2**：mq client 7.5  rightfax client 10  sql server 2008 connect direct 4.5, 4.6 & connect direct file agent  tws zcentric 8.4, , windows, windows: no, sqlserver
- **应用 3**：openedge:  : tomcat 3/4/5/6/7, , hp unix / rhel / win desktop, hp unix / rhel / win desktop: yes, openedge

如果让人工把企业里所有这类应用过一遍、找出潜在的容器化候选、再把它们映射到可用的容器镜像，可能要花好几个月。

TCA 就是来解决这个问题的。简而言之，TCA 提供了自动化能力，把应用映射到不同目录（DockerHub、Openshift）里的容器镜像。

**一个例子**

考虑一个描述如下的应用：

**应用 1**：cobol  java javascript:  : , , red hat linux , db2    oracle 10g    oracle 8i    vsam    other – db2 v9, , ibm-db2-v9, oracle-oracledb-10g, oracle-oracle db-8i, sql, jekins, mongodb, mysql

TCA 会评估这段描述，并在不同目录里给出候选容器镜像，例如：

DockerHub：

1. DB2：<https://hub.docker.com/r/ibmcom/db2>
2. Oracle Database：https://hub.docker.com/\_/oracle-database-enterprise-edition
3. MongoDB：<https://hub.docker.com/_/mongo>
4. MySQL：<https://hub.docker.com/_/mysql>
5. Jenkins：<https://hub.docker.com/_/jenkins/>

Openshift：

1. DB2：<https://catalog.redhat.com/software/applications/detail/823403>
2. Oracle Database：<https://catalog.redhat.com/software/applications/detail/837443>
3. MongoDB：https://catalog.redhat.com/software/containers/rh-marketplace/mongodb-enterprise-advanced-ibm-bundle/5f84ce93ecb524508951386d
4. MySQL：<https://catalog.redhat.com/software/containers/rhel8/mysql-80/5ba0ad4cdd19c70b45cbf48c>
5. Jenkins：<https://catalog.redhat.com/software/containers/openshift3/jenkins-2-rhel7/581d2f4500e5d05639b6517b>

Operators：

1. MongoDB：quay.io/mongodb/mongodb-enterprise-operator:1.12.0
2. MySQL：grds/mysql-operator:1.0.0
3. Jenkins：virtuslab/jenkins-operator:v0.3.0

更进一步，它还能判断出一些别的东西，比如：

1. VSAM 是未知项（Unknown）
2. SQL 是一个通用实体（General entity）

这样我们就能对「哪些能容器化、哪些不能」有一个整体图景；而那些能容器化的，我们还能知道镜像从哪来。这大幅缩短了现代化咨询所需的时间与人力，也提高了建议的准确度。

**TCA 是怎么工作的**

这套工具的核心是一张**知识图谱（Knowledge Graph）**——它包含实体、类型和关系。本质上，所有「某款软件能不能跑在某个特定 OS 上、有没有对应的镜像可用」的信息，都在里面。

容器推荐分两步完成。第一步是**容器化评估（Containerization Assessment）**：把给定的应用描述清洗、标准化，并从知识图谱里匹配出实体及（在适用时）版本。第二步是**容器化规划（Containerization Planning）**：在这里生成容器推荐——拿第一步的评估输出，去和容器镜像信息做匹配；在需要的时候，还会给出「在镜像之上额外安装某些软件」的建议。镜像推荐会附带一个基于匹配准确度的置信度分数。

下图是这两步的关系：

{{< figure src="/images/posts/cncf/176-finding-the-best-containerization-approach-for-your-application-portfolio-with-open-source-tool-tackle-container-advisor/01-flow.svg" caption="TCA 的两步流程：评估阶段把脏描述规范成带版本的实体，规划阶段再去镜像目录里找候选并打置信度分数。" >}}

> 💡 **译注**：为什么非要用「知识图谱」而不是一堆正则表达式？因为这里要回答的是三类存在多对多关系的问题——软件有哪些版本、这些版本依赖什么、它们各自能跑在哪些 OS 上并且对应哪个镜像。用表结构存，一条依赖变更就要改一堆行；用图谱存，节点和边各自演进，「DB2 v9 跑在 RHEL 上、镜像在 DockerHub」这样的三元组可以独立增删，匹配时按路径查即可。这也解释了后文说的「知识库需要定期更新」——图谱是资产，维护成本主要在数据而不是代码。

**TCA 从哪获取**

TCA 是一个开源工具，托管在 Konveyor 的 GitHub 组织下，你可以把它克隆到本地：

*git clone* [*https://github.com/konveyor/tackle-container-advisor.git*](https://github.com/konveyor/tackle-container-advisor.git)

**运行 TCA**

运行 TCA 的最简单方式，就是在终端里敲一条命令：

*sh run.sh*

它会替你干完所有粗活：构建一个 `aca_backend_api` 的 Docker 镜像并把它跑起来。当然前提是你得装好 Docker 并让它处于运行状态。

终端上的输出大致如下。

*（原文此处配了一张终端输出截图）*

你可以查看正在运行的 Docker 容器：

*docker ps|grep aca*

如你所见，Tackle Container Advisor 的 API 现在已经在 <http://localhost:8000> 上就绪，可以直接使用了。

**试用 TCA**

用这个 API 有几种方式：你可以继续待在终端里用 ***curl***，也可以用浏览器来测试。为了方便，这里我们用浏览器。打开你惯用的浏览器，访问 <http://localhost:8000>，就能看到 TCA 的 API 页面。

先创建一个 API key 吧。点击右侧的 “Authorize” 按钮，在弹出的对话框里给 apikey 随便填一个值。

**检查健康状况**

好习惯是先确认工具在跑且健康。点击 “health\_check” 这个 API，再点 “Try it out” 按钮。这个接口没有需要填的参数，直接点 Execute 就行。你会看到工具运行正常，结果里显示 “success” 消息。

**容器化评估**

第一步，测试容器化评估。点击 “containerization-assessment” 这个 API，再点 “Try it out” 按钮，会看到一个装着该 API 请求体的方框。凡是显示 `string` 的地方都可以填值。测试时，name、description、component name 可以随便给。假设我们的 OS 是 RHEL，应用里用了 Java、C 和 Python 三种语言，中间件是 websphere application server（WAS），数据库用 db2，另外还用了 redis、mq、Jenkins 和 angularJS。把这些值填进去。

点击 “Execute” 按钮，就会得到下面的结果。我们的输入被评估过，并以标准化格式返回。注意：由于我们没有给出软件的版本号，凡适用之处，返回的都是最新版本号。

*（原文此处配了一张评估结果截图）*

另一种方式是在终端里用 curl，传入这样一个请求体：

*（原文此处给出了 curl 请求体示例，staging 版本未保留）*

然后得到这样的响应：

*（原文此处给出了对应的响应示例，staging 版本未保留）*

现在换点花活：我们故意引入一些拼写错误，并给 db2 指定一个版本号。

*（原文此处配了一张截图，展示版本号被采纳与拼写错误被捕获）*

你会看到 db2 的版本号被采纳了，而拼写错误被抓了出来，并显示为 “unknown technologies detected” 错误。

**容器化规划**

接下来是规划阶段。点击 “containerization-planning” 这个 API 和 “Try it out” 按钮。记住，我们前面已经做过评估，手上有一份标准化格式的、经过校验的评估输出。现在把它复制粘贴到这个请求体窗口里。

这里容器目录有三个选择。先试默认的 Dockerhub 目录，保持选中，点 Execute。

Dockerhub：

可以看到结果里从 dockerhub 目录匹配到了一批容器镜像，覆盖 WAS、DB2、Redis、MQ 和 Jenkins，并且给出了它们的位置。甚至还建议我们在镜像上自行安装 C、Python 和 JavaScript，因为它们不会随镜像预装。这里的建议是「容器化」，置信度分数为 83%。

Openshift：

选择 Openshift 作为目录时，会得到类似的建议，只是镜像位置不同。这一次置信度分数更高，为 93%。而且我们要做的工作更少，因为这些镜像已经自带 Python 和 C。

Operator：

选择 “Operator” 作为目录时，会给出可用的 Redis 和 Jenkins operator 引用。不过建议变成了 “Partially Containerize”（部分容器化）——原因也写明了：WAS 和 DB2 的可行性未知。

**扩展到支撑大量应用**

写一个简单的 Python 包装器（或类似的东西），就能把这个 API 的用法扩展到同时为几万个应用提供建议。可以看到，用 TCA 作为容器化咨询工具，时间、人力以及评估错误都显著减少。

**给高级用户**

现有的知识库是经过大量调研建立起来的。但软件生态与容器领域一直在变，知识库应当定期更新以满足当下需求。视客户需求而定，也可能需要上传一份全新的知识库。

如何更新现有知识库、以及如何用新知识库运行 TCA，仓库文档里已有完整说明——<https://github.com/konveyor/tackle-container-advisor#readme>

如果感兴趣，可以看我们[团队向 Konveyor 社区做的完整演示](https://youtu.be/VapEooROERw)。

---

## 总结

- **适用边界是「先筛后改」，不是「自动改造」**：TCA 给的是候选镜像与置信度，回答「能不能容器化、镜像从哪来」，不负责把应用真正搬进容器。它适合放在现代化咨询的最前端做批量筛选，后续的改造、验证仍要人做。
- **输入质量决定输出上限，但它对脏输入有容错**：企业里的应用描述往往把语言、中间件、数据库、OS 混在一行、还带拼写错误，TCA 会把这类文本标准化后抽实体；拼错的词会以 “unknown technologies detected” 报出来，而不是静默丢弃——所以看到这个错误别当成工具故障，那是它要你回头修数据。
- **置信度分数差异来自目录，不来自应用本身**：同一个应用在 DockerHub 下 83%、在 OpenShift 下 93%，原因是 OpenShift 的镜像已经自带 Python 和 C，需要额外安装的软件更少。选目录时要看的不是分数高低，而是镜像里到底预装了什么。
- **Operator 目录天然只能给出部分结论**：没有对应 Operator 的组件（比如示例里的 WAS、DB2）会让整体建议退化为 “Partially Containerize”。这个降级是有信息量的——它告诉你哪一块需要单独设计运维方式。
- **规模化靠外层，不靠工具本身**：一个 Python 包装器并发调用即可覆盖几万个应用，但要留意知识库的时效性；镜像空间在变，知识库不更新，置信度分数就会失真。

> 一句话概括：TCA 把「几万个应用能不能容器化」从人工调研变成一次带置信度的批量查询，代价是要维护一张会过期的知识图谱。
