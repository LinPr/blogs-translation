# 宣布面向 AWS Glue 的 ClickHouse Connector

> 原文标题：Announcing the ClickHouse Connector for AWS Glue
> 原文链接：https://clickhouse.com/blog/clickhouse-connector-aws-glue
> 发布日期：2025-08-13
> 原文作者：Luke Gannon

---

## 核心要点

- 官方 **ClickHouse Connector for AWS Glue** 已上架 AWS Marketplace，可直接订阅后挂到 Glue 环境，省去自行安装、管理 Spark 连接器的麻烦。
- 连接器基于官方的 **ClickHouse Spark Connector**，因此可以在 Glue 的 notebook 或 ETL 脚本里直接用 **PySpark 或 Scala** 读写 ClickHouse。
- 版本要求：**ClickHouse Cloud 25.4+** 与 **AWS Glue 4**（内含 Spark 3.3、Scala 2、Python 3），Glue 版本高于或低于 4 都不受支持。
- 首个版本聚焦**批量写入**（batch write）这个生产环境里最常见的场景；读取通过 `spark.sql` 走 catalog 完成。
- 路由图：年内计划支持 Glue 的可视化无代码界面；后续会补 IAM 角色配 AWS Secret Manager、以及用 Glue crawler 自动发现数据源。

## 导读

AWS Glue 是 Amazon 的无服务器数据集成服务，内置的 ETL 引擎基于 Apache Spark。过去要在 Glue 里读 ClickHouse，得自己把 Spark 连接器的 jar 塞进作业依赖里，版本一错就报类找不到。这篇文章宣布官方连接器上架 Marketplace，并用一个完整示例走通了「建连接 → 配 IAM → 设作业参数 → 建表 → 写入 → 读回」的全流程。文中所有 Python 代码都是可直接粘贴进 Glue 脚本编辑器的，加上末尾关于批大小、Workflow 触发、CloudFormation 的调优建议，足够搭起一条能上生产的批量入仓管道。

---

## 现已在 AWS Marketplace 上架

AWS Glue 是 Amazon 的无服务器数据集成服务，可以从多个数据源与服务中抽取、转换、加载数据。今天我们宣布正式推出[面向 AWS Glue 的 ClickHouse Connector](https://clickhouse.com/docs/integrations/glue)，它使用 Glue 基于 Apache Spark 的无服务器 ETL 引擎。

新的 ClickHouse Connector for AWS Glue 构建在我们的原生 Spark 连接器之上，让你可以在 Glue 的 [notebook](https://docs.aws.amazon.com/glue/latest/dg/using-notebooks-overview.html) 或 [ETL 脚本](https://docs.aws.amazon.com/glue/latest/dg/edit-script.html)里使用 PySpark 或 Scala 作业。新连接器免去了安装和管理 ClickHouse Spark 连接器的复杂性。现在只需点几下，就能直接从 AWS Marketplace 安装它，并很快把它加入你的 Glue 环境。

该连接器今天即可从 [AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-eqvmuopqzdg7s) 获取。

在这篇博客里，我们将学习如何用 Python 在 AWS Glue 上构建可扩展、可用于生产的 Apache Spark 作业。

## 设置连接器

我们先从设置连接器开始。

### 前置条件

我们的连接器可配合 AWS Glue 的版本 4 使用。你首先要确认的是自己能访问以下版本，并且实际使用的就是下面这些版本：

* ClickHouse Cloud **25.4+**
* AWS Glue **4（Spark 3.3、Scala 2、Python 3）**

## 获取 ClickHouse 连接信息

接下来，我们收集 ClickHouse 服务的连接信息。你可以在 ClickHouse Cloud 里点击 `Connect` 按钮找到这些信息。

![0_awsglue.png](https://clickhouse.com/uploads/0_awsglue_4f41f0b02a.png)

请记下以下凭据，几步之后我们就会用到。

* Host
* Port
* Username
* Password

注意：建议在创建服务时就下载凭据留作后用；否则一旦丢了密码，就要用 `connect` 弹窗里的重置功能。

#### 通过 Marketplace 安装连接器

要安装连接器，请前往 [AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-eqvmuopqzdg7s) 搜索「ClickHouse Connector for AWS Glue」。订阅并添加到组织账号是免费的。

![1_awsglue.png](https://clickhouse.com/uploads/1_awsglue_eda96c0796.png)

订阅之后，通过搜索栏进入 Glue 控制台。

#### 创建连接

在左侧导航里找到 Data Connection 菜单项，我们就可以用 ClickHouse Connector for AWS Glue 创建一个连接。请记下这里的 class name，稍后配置 Spark、创建作业时我们会复用它。

![2_awsglue.png](https://clickhouse.com/uploads/2_awsglue_fe5b71e1b7.png)

ClickHouse Connector for AWS Glue 详情页

选定该 Connector 之后即可创建连接，需要提供名称与描述，之后可被多个作业复用。如果要通过 Glue 作业读取的数据需要 [VPC 连接](https://docs.aws.amazon.com/glue/latest/dg/getting-started-vpc-config.html)，或需经由特定 Security Group 访问，你也可以在这里配置网络选项。

![3_awsglue.png](https://clickhouse.com/uploads/3_awsglue_197c517f0d.png)

AWS Glue 的可配置网络设置

## 创建 AWS Glue 作业

回到导航里的 ETL Jobs，我们可以用脚本编辑器创建一个作业。目前还不支持可视化 UI，但我们计划补上这项支持，让你能用 Glue 的无代码界面创建作业。

![4_awsglue.png](https://clickhouse.com/uploads/4_awsglue_e7a939aef6.png)

Glue Studio 中创建作业的不同选项

我们的第一个目标是创建一个把测试数据写入 ClickHouse 的小作业，以验证连接、确认一切配置正确。脚本编辑器在浏览器里提供了接近 IDE 的体验，非常适合创建和编辑 Glue 作业。你还可以为 Glue 作业脚本设置版本控制以便协作与评审、把作业设为定时重复运行，以及直接从编辑器执行作业。

![5_awsglue.png](https://clickhouse.com/uploads/5_awsglue_26e2adf9f1.png)

AWS Glue 的 Script 标签页代码编辑器

在开始写脚本之前，我们先做一些设置，确保使用正确的 IAM 权限、选择正确的 AWS Glue 版本（它包含对应版本的 Apache Spark、Scala 与 Python），并配置一些可供 Spark 作业使用的参数。

### 角色的 IAM 权限

你需要参照 AWS 文档[创建一个 IAM 角色](https://docs.aws.amazon.com/glue/latest/dg/create-an-iam-role.html)，供 AWS Glue 在与其他 AWS 服务交互时扮演，例如临时写入 AWS S3 或读取数据源。请确保[配合 ClickHouse Connector for AWS Glue 使用的角色](https://docs.aws.amazon.com/glue/latest/dg/getting-started-min-privs-job.html#getting-started-min-privs-connectors)的 IAM 策略里也包含 `glue:GetJob` 与 `glue:GetJobs`。

![6_awsglue.png](https://clickhouse.com/uploads/6_awsglue_26182f7b01.png)

现在往下滚动，检查 Spark、Glue 与 Python 的环境版本。

#### AWS Glue 版本

需要注意，ClickHouse 连接器目前支持运行 Spark 3.3、Scala 2 与 Python 3。你需要把 Glue 版本配置为版本 4，因为它支持这些版本。

![7_awsglue.png](https://clickhouse.com/uploads/7_awsglue_38b7fc6679.png)

### 配置作业参数

我建议再设置一些可在代码中复用的参数。这一步不是必须的，你也可以直接用具体值替换下面脚本里的参数段，但这样做更容易让同一个作业跑在多个环境（如 dev 与生产）上。我建议创建以下可在运行时修改的作业参数：

* CLICKHOUSE_HOST
* CLICKHOUSE_PORT
* CLICKHOUSE_USERNAME
* CLICKHOUSE_PASSWORD

注意：参数需要通过 UI 提供，并且要带 `--` 前缀，脚本里才能取到并使用。

![8_awsglue.png](https://clickhouse.com/uploads/8_awsglue_cf1f66dee3.png)

在 Job Details 标签页下配置作业参数

回到 script 标签页，我们就可以开始构建脚本，为把数据导入 ClickHouse 做准备了。

### 配置 Spark 环境

我们需要做的第一件事是[注册 catalog](https://clickhouse.com/docs/integrations/apache-spark/spark-native-connector#register-the-catalog-required)，Spark catalog 会持有我们上面创建的作业参数。我们可以通过扩展 `getResolvedOptions` 方法取出所有在 UI 里设置的 `CLICKHOUSE_` 参数，再写入 Spark 配置，从而使用这些参数。

```python
## @params: [JOB_NAME, CLICKHOUSE_HOST, CLICKHOUSE_PORT, CLICKHOUSE_USERNAME, CLICKHOUSE_PASSWORD]
args = getResolvedOptions(sys.argv, [
    'JOB_NAME',
    'CLICKHOUSE_HOST',
    'CLICKHOUSE_PORT',
    'CLICKHOUSE_USERNAME',
    'CLICKHOUSE_PASSWORD',
])

spark.conf.set("spark.sql.catalog.clickhouse", "com.clickhouse.spark.ClickHouseCatalog")
#  Protocol and SSL config for ClickHouse Cloud
spark.conf.set("spark.sql.catalog.clickhouse.protocol", "https")
spark.conf.set("spark.sql.catalog.clickhouse.option.ssl", "true")
spark.conf.set("spark.sql.catalog.clickhouse.option.ssl_mode", "NONE")
#  Connection details
spark.conf.set("spark.sql.catalog.clickhouse.host",args["CLICKHOUSE_HOST"])
spark.conf.set("spark.sql.catalog.clickhouse.http_port", args["CLICKHOUSE_PORT"])
spark.conf.set("spark.sql.catalog.clickhouse.user", args["CLICKHOUSE_USERNAME"])
spark.conf.set("spark.sql.catalog.clickhouse.password", args["CLICKHOUSE_PASSWORD"])
#  Suggestion: consider making this a parameter
spark.conf.set("spark.sql.catalog.clickhouse.database", "default")
# spark.clickhouse.write.format default value is arrow
spark.conf.set("spark.clickhouse.write.format", "json")
#  spark.clickhouse.read.format default value is json
spark.conf.set("spark.clickhouse.read.format", "arrow")
```

从 Glue 作业参数解析值并设置 Spark 配置

{{< figure src="/images/posts/clickhouse/blog-0251-clickhouse-connector-aws-glue/01-flow.svg" caption="Glue 作业通过 catalog 把 Spark 的执行计划交给 ClickHouse Spark Connector，再由它以 HTTP(S) 写进 ClickHouse Cloud 的 MergeTree 表。" >}}

连接器配置好之后，我们就可以看看如何向 ClickHouse 写入和读取数据了。首先要做的，是在数据库里创建一张表。为了测试连接器，我们创建一张只包含员工及其标识的窄表。

### 管理数据库表

我们的连接器允许你用 Spark SQL 执行 DDL 操作（[Spark Connector 的 ANTLR 语法](https://github.com/ClickHouse/spark-clickhouse-connector/blob/main/clickhouse-core/src/main/antlr/com.clickhouse/ClickHouseSQL.g4)），这在[创建](https://spark.apache.org/docs/4.0.0/sql-ref-syntax-ddl-create-table-datasource.html)、[修改](https://spark.apache.org/docs/latest/sql-ref-syntax-ddl-alter-table.html)或[删除](https://spark.apache.org/docs/4.0.0/sql-ref-syntax-ddl-drop-table.html#content)表与视图时非常方便。本示例中我们只创建一张简单表，容纳一些数据，包含 `id` 与 `name`。

关于 ClickHouse 支持哪些数据类型，在编写 DDL 时可以查阅我们的[数据类型文档](https://clickhouse.com/docs/sql-reference/data-types)。

```python
logger.info("spark create tbl")
# use ClickHouse database
spark.sql(
    "USE clickhouse;"
)


# create table DDL in the database
spark.sql(
    """
    CREATE TABLE default.glue_job_example (
      id          BIGINT    NOT NULL COMMENT 'sort key',
      name       STRING
    ) USING ClickHouse
    TBLPROPERTIES (
      engine = 'MergeTree()',
      order_by = 'id'
    );
    """
)
```

用 Spark SQL 执行 DDL 操作

> **Note**
> 我们目前不支持在一次方法调用中发送多条语句，需要把它们拆成多次调用。

### 向 ClickHouse 写入数据

我们将从 `pyspark.sql` 导入 `Row` 来创建 DataFrame，并填入员工数据。从 DataFrame 向 ClickHouse 写入数据非常简单；最简单的做法是使用 Spark 3 随 `DataFrameWriteV2` API 引入的 `writeTo` 方法。

```python
from pyspark.sql import Row

# Create DataFrame
data = [
    Row(id=6, name="Mark"),
    Row(id=19, name="LAEG"),
    Row(id=50, name="Jim"),
    Row(id=71, name="Ian"),
    Row(id=12, name="APCJ"),
    Row(id=11, name="Peter"),
    Row(id=71, name="Eva"),
    Row(id=17, name="Jonny"),
    Row(id=40, name="Anthony"),
    Row(id=55, name="Petra"),
    Row(id=42, name="Nigel"),
    Row(id=48, name="BBC"),
]
df = spark.createDataFrame(data)

# Write DataFrame to ClickHouse
df.writeTo("clickhouse.default.glue_job_example")
    .append()
```

把一个 DataFrame 写入 ClickHouse 中的简单表

### 写入前聚合多个数据源

如果我们想先做些预处理，把两组数据合并成一张宽表再写进 ClickHouse，可以用 Spark 读取分散的数据源。下面是一个伪代码示例：取一个 DataFrame，从 S3 读取数据，生成汇总后再导入 ClickHouse。

```python
# Read from multiple sources
first_df = ...

# Maybe we need to read from another datasource like S3
second_df = spark.read.parquet("s3://.../")

# We can join and create aggregated summaries before ingesting the data into ClickHouse
combined_df = first_df
    .join(second_df, "column_to_join_on")
    .groupBy("column_to_group_by_1", "column_to_group_by_2")
    .agg(
        sum("column_to_sum").alias("sum_column_name"),
        count("column_to_count").alias("count_of_entries_column"),
        avg("column_to_average").alias("avg_column_name")
    )

# Write
df.writeTo("clickhouse.database_name.table_name")
  .append()
```

写入 ClickHouse 之前合并 DataFrame

### 从 ClickHouse 读取数据

你可以用 `spark.sql` 方法把 ClickHouse 的数据直接读入 DataFrame。这里我们只用一条简单的 select 查询，把上一步导入的全部数据读出来并打到日志里。

```python
# Read DataFrame from ClickHouse
df_read = spark.sql("""
    SELECT
        *
    FROM
        clickhouse.default.glue_job_example
""")

# Take the first 10 records from the dataframe
logger.info(str(df.take(10)))
```

从 ClickHouse 读取到 Spark DataFrame

#### 示例 Glue 作业的完整脚本

把整段脚本复制粘贴到你的 AWS Glue 作业里。别忘了按上文所示配置连接器、运行环境与变量！

```python
import sys
from awsglue.transforms import *
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from awsglue.context import GlueContext
from awsglue.job import Job
from pyspark.sql import Row

## @params: [JOB_NAME, CLICKHOUSE_PORT, CLICKHOUSE_USERNAME, CLICKHOUSE_PASSWORD]
args = getResolvedOptions(sys.argv, ['JOB_NAME',
    'CLICKHOUSE_HOST',
    'CLICKHOUSE_PORT',
    'CLICKHOUSE_USERNAME',
    'CLICKHOUSE_PASSWORD',
])

sc = SparkContext()
glueContext = GlueContext(sc)
logger = glueContext.get_logger()
spark = glueContext.spark_session
job = Job(glueContext)
job.init(args['JOB_NAME'], args)

logger.debug("setting spark conf")
spark.conf.set("spark.sql.catalog.clickhouse", "com.clickhouse.spark.ClickHouseCatalog")

#  Protocol and SSL config for ClickHouse Cloud
spark.conf.set("spark.sql.catalog.clickhouse.protocol", "https")
spark.conf.set("spark.sql.catalog.clickhouse.option.ssl", "true")
spark.conf.set("spark.sql.catalog.clickhouse.option.ssl_mode", "NONE")

#  Connection details
spark.conf.set("spark.sql.catalog.clickhouse.host",args["CLICKHOUSE_HOST"])
spark.conf.set("spark.sql.catalog.clickhouse.http_port", args["CLICKHOUSE_PORT"])
spark.conf.set("spark.sql.catalog.clickhouse.user", args["CLICKHOUSE_USERNAME"])
spark.conf.set("spark.sql.catalog.clickhouse.password", args["CLICKHOUSE_PASSWORD"])

#  Suggestion: consider making the database name a parameter for use in different environments
spark.conf.set("spark.sql.catalog.clickhouse.database", "default")
spark.conf.set("spark.clickhouse.write.format", "json")
#  spark.clickhouse.read.format default value is json
spark.conf.set("spark.clickhouse.read.format", "arrow")
logger.debug("spark conf set")

logger.debug("creating table in ClickHouse")
# use ClickHouse database
spark.sql(
    "USE clickhouse;"
)

# create table DDL in the database
spark.sql(
    """
    CREATE TABLE default.glue_job_example (
      id          BIGINT    NOT NULL COMMENT 'sort key',
      name       STRING
    ) USING ClickHouse
    TBLPROPERTIES (
      engine = 'MergeTree()',
      order_by = 'id'
    );
    """
)
logger.debug("table created in ClickHouse")

# Create the DataFrame
data = [
    Row(id=6, name="Mark"),
    Row(id=19, name="Luke"),
    Row(id=50, name="Jim"),
    Row(id=71, name="Ian"),
]
df = spark.createDataFrame(data)

# Write DataFrame to ClickHouse
df.writeTo("clickhouse.default.glue_job_example")
    .append()
logger.debug("data ingested into ClickHouse")

# Read DataFrame from ClickHouse
df_read = spark.sql("""
    SELECT
        *
    FROM
        clickhouse.default.glue_job_example
""")

logger.debug("data read from ClickHouse")
logger.debug(str(df.take(10)))

job.commit()
```

## 把你的 AWS Glue 管道推向生产

当然，上面的示例只是帮你起步；在 AWS Glue 里开发脚本时，始终要想想如何以可复用、可扩展的方式构建和管理生产负载的管道。下面几点值得考虑：

#### 调优你的 Glue 作业

评估并调整批大小与其中的数据类型，对性能至关重要。在 `.writeTo` 方法里，你可以加上选项来调优 `batchsize`、`socket_timeout` 与 `connection_timeout`。我建议把 [Spark Connector 的配置项](https://clickhouse.com/docs/integrations/apache-spark/spark-native-connector#configurations)整体过一遍，挑出最适合你的数据形态与用例的项来调优。

```python
# ClickHouse batch and connection settings
...
.option("batchsize", "100000")
.option("socket_timeout", "300000")
.option("connection_timeout", "10000")
...
```

#### 把 Glue 作业纳入 Glue Workflow

Glue 作业如何运行、何时运行，对数据管道至关重要。AWS Glue 提供了 [Glue Workflows](https://docs.aws.amazon.com/glue/latest/dg/workflows_overview.html)，让你配置触发器来启动 Glue 作业的执行。用 Glue workflow 触发作业有几种方式：

* 定时
* 按需（通过控制台、API 或 CLI）
* EventBridge 事件

下面我们可以在 Glue workflow 控制台里设置一个定时触发器，让作业每天早上 9 点运行。

![9_awsglue.png](https://clickhouse.com/uploads/9_awsglue_d7c0fc29aa.png)

在 Glue Workflows 中创建定时触发器

![10_awsglue.png](https://clickhouse.com/uploads/10_awsglue_cdfda9968c.png)

为不同环境编辑作业参数

我们可以自定义作业参数，让同一个作业往不同环境的、不同的表里写入不同量的数据。按上文「配置作业参数」一节操作，并修改脚本以增加额外参数即可。

![11_awsglue.png](https://clickhouse.com/uploads/11_awsglue_873352c7a3.png)

在 Glue Workflow 中为 Glue 作业添加参数

### 用 CloudFormation 以编程方式创建 Glue 作业

有许多好用的功能可以帮助管理和调度 AWS Glue 作业。例如，你可以用 [AWS CloudFormation](https://docs.aws.amazon.com/glue/latest/dg/populate-with-cloudformation-templates.html) 定义脚本、触发器等 ETL 对象，从而创建并管理可版本控制的配置。

下面是一个示例：为某个 AWS Glue 作业创建一个周一到周五每 10 分钟运行一次的 cron 作业。

```yaml

---
AWSTemplateFormatVersion: '2010-09-09'
# Sample CFN YAML to demonstrate creating a scheduled trigger
#
# Parameters section contains names that are substituted in the Resources section
# Parameters for CFN template
Parameters:
  # The existing Glue Job to be started by this trigger
  CFNJobName:
    Type: String
    Default: <NAME OF YOUR GLUE JOB>
  # The name of the trigger to be created
  CFNTriggerName:
    Type: String
    Default: <NAME OF YOUR TRIGGER>
#
# Sample CFN YAML to demonstrate creating a scheduled trigger for a job
#
Resources:
# Create trigger to run an existing job (CFNJobName) on a cron schedule.
  TriggerSample1CFN:
    Type: AWS::Glue::Trigger
    Properties:
      Name:
        Ref: CFNTriggerName
      Description: Trigger created with CloudFormation
      Type: SCHEDULED
      Actions:
        - JobName: !Ref CFNJobName
        # Arguments: JSON object
      # # Run the trigger every 10 minutes on Monday to Friday
      Schedule: cron(0/10 * ? * MON-FRI *)
```

一个[用 AWS CloudFormation 模板调度 Glue 作业](https://docs.aws.amazon.com/glue/latest/dg/populate-with-cloudformation-templates.html)的示例

## ClickHouse Connector for AWS Glue 的下一步

在首个版本里，我们聚焦于生产环境中最常见的用例——批量写入操作。往后我们会扩展功能、改进使用体验。

今年年底之前，我们计划支持 AWS Glue 的无代码可视化界面，让创建和管理数据流变得更简单。

连接器的路线图还包括：为 IAM 角色补上对 AWS Secret Manager 的支持，以及用 Glue catalog crawler 自动发现数据源。如果你希望增加某些特定功能，可以直接在 ClickHouse Cloud 里[提交集成需求](https://console.clickhouse.cloud/integrations)。

![12_awsglue.png](https://clickhouse.com/uploads/12_awsglue_a6298e4eeb.png)

ClickHouse Cloud 中的 Integrations 标签页，含「Request a new integration」

## 准备好开始了吗？

如果你也对在 AWS Glue 里使用 Spark 作业的潜力感到兴奋，[注册 ClickHouse Cloud](https://console.clickhouse.cloud/signUp) 即可获得 **300 美元试用额度**，用来在 AWS 上创建数据库服务。之后你可以在 [AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-eqvmuopqzdg7s) 上找到「ClickHouse Connector for AWS Glue」并免费订阅。

如果你有关于 Apache Spark 的反馈、功能请求或问题，可以在 [ClickHouse Connector for Apache 仓库](https://github.com/ClickHouse/spark-clickhouse-connector)里[提 issue](https://github.com/ClickHouse/spark-clickhouse-connector/issues)。也别忘了在 [ClickHouse Community Slack](https://clickhousedb.slack.com/join/shared_invite/zt-2nvsplppi-I7FnTTjR9zCLAbOZnyqb4g) 里和大家分享你的实验与用例！

> 💡 **译注**：连接器之所以能省掉「装 jar」这一步，关键在于 Glue 的 **custom connector** 机制——你订阅的是 AWS Marketplace 上的一个连接器产物，Glue 在启动作业时会把它自动挂到 Spark 的 classpath 上。也正因为依赖的是 Glue 托管的运行时，版本才被钉死在 Glue 4（Spark 3.3 / Scala 2 / Python 3）；想升级 Spark 版本时，得等 AWS 先升 Glue 的运行时，而不是自己换连接器版本。

---

## 总结

- **它解决的是依赖管理，不是能力缺失**：Spark 连接器本来就能连 ClickHouse，Marketplace 版本把「打包 jar、对齐版本」这件事托管给 AWS，作业依赖因此变成声明式的。
- **版本组合是硬约束**：ClickHouse Cloud 25.4+ 配 AWS Glue 4（Spark 3.3 / Scala 2 / Python 3）。Glue 5 或自建 Spark 3.5 上不能指望这个连接器，需要退回原生 Spark 连接器自行安装。
- **读写配置不对称**：写入默认用 `arrow` 格式（脚本里为演示改成了 `json`），读取默认是 `json`（脚本里改成了 `arrow`）。生产上若追求吞吐，保留 `arrow` 的双向配置更合理，`json` 更适合排查问题。
- **一次调用只能一条 DDL 语句**：这是原文明确标注的限制，建表 + 建索引这类脚本必须拆成多次 `spark.sql` 调用。
- **别在 `writeTo` 里用默认批大小**：`batchsize`、`socket_timeout`、`connection_timeout` 三个参数直接决定大批量导入的稳定性与速度，需要按数据形状实测。
