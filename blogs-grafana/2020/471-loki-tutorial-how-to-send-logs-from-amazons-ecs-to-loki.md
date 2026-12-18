# Loki 教程：如何把 Amazon ECS 的日志送到 Loki

> 原文标题：Loki tutorial: How to send logs from Amazon’s ECS to Loki
> 原文链接：https://grafana.com/blog/loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki/
> 发布日期：2020-08-07

---

## 核心要点

- ECS 侧不需要改应用代码：任务定义里加一个 `log_router` sidecar（`grafana/fluent-bit-plugin-loki`），业务容器把 `logDriver` 设成 `awsfirelens`，日志就经 Fluent Bit 的 Loki 插件推到 Loki。
- `firelensConfiguration.options` 里 `enable-ecs-log-metadata: "true"` 是关键开关，它把 `container_name`、`ecs_task_definition`、`source`、`ecs_cluster` 等 ECS 元数据变成 Loki 的标签，查询时才能按 workload 过滤。
- `logConfiguration.options` 会被原样翻译成 Fluent Bit 的 `[OUTPUT]` 段，所以 `Name` / `Url` / `Labels` / `LabelKeys` / `RemoveKeys` / `LineFormat` 都是 Fluent Bit 插件参数，而不是 AWS 专有配置。
- 前置条件里有两条容易漏：IAM 角色 `ecsTaskExecutionRole` 需挂 `AmazonECSTaskExecutionRolePolicy`，Fargate 必须 `assignPublicIp=ENABLED` 才能拉取外部镜像。
- 起服务后查询 `{job="firelens"}` 即可看到日志；用 `LabelKeys` 保留 `ecs_task_arn`、`container_id` 这类高基数键会撑爆索引，文章示范里正是把它们放进 `RemoveKeys`。

## 导读

这篇教程回答的是「Fargate 上的容器日志，怎么不写一行代码就汇到 Loki」。路径是 AWS 原生的日志路由机制 FireLens：任务定义里多跑一个 Fluent Bit 容器，业务容器把 stdout 交给 `awsfirelens` 驱动，再由 Fluent Bit 的 Loki 插件推给 Loki。读完你会拿到可以直接 `aws ecs register-task-definition` 的两段 JSON、知道哪些字段必须替换（URL 凭证、`executionRoleArn`、subnet 与 security group），也会明白标签设计为什么决定了后面 LogQL 好不好用。

---

Elastic Container Service（[ECS](https://aws.amazon.com/ecs/)）是 Amazon 提供的全托管容器编排服务。配合 [Fargate](https://aws.amazon.com/fargate/)——Amazon 面向容器的无服务器计算引擎——你可以在不自行准备计算资源的情况下运行容器工作负载。

但这些工作负载的所有日志和元数据，要怎么集中起来统一查询呢？这就要请出 Loki，Grafana Labs 的日志聚合系统，它已经被证明可以[提升性能](https://grafana.com/blog/2020/06/08/how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x/?pg=loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki&plcmt=in-text)、[降低成本](https://grafana.com/blog/2019/11/19/how-loki-helped-paytm-insider-save-75-of-logging-and-monitoring-costs/?pg=loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki&plcmt=in-text)。

本教程会教你如何利用 [FireLens](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/using_firelens.html) 这个 AWS 日志路由器，把日志和工作负载元数据转发到一个 [Loki](https://grafana.com/oss/loki/?isource=blog&pg=loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki&plcmt=in-text) 实例。

最终效果是：你可以用 [Grafana](https://grafana.com/grafana/?isource=blog&pg=loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki&plcmt=in-text) 在[一个地方查询所有日志](https://github.com/grafana/loki/pull/2331)。

如果你用的是 [Promtail agent](https://grafana.com/docs/loki/latest/clients/promtail?pg=loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki&plcmt=in-text)，可以看我之前的两篇教程：如何在 [AWS EC2](https://grafana.com/blog/2020/07/13/loki-tutorial-how-to-set-up-promtail-on-aws-ec2-to-find-and-analyze-your-logs/?pg=loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki&plcmt=in-text) 实例上、以及如何在 [AWS EKS](https://grafana.com/blog/2020/07/21/loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana/?pg=loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki&plcmt=in-text) 上部署 Promtail。

本文会涵盖：- [前置条件](#前置条件) - [创建 ECS 集群](#创建-ecs-集群) - [编写任务定义](#编写任务定义) - [运行服务](#运行服务)

## 前置条件

开始之前你需要：- [AWS CLI](https://aws.amazon.com/cli/) 已配置好（执行 `aws configure`）。- 一个已经配好 Loki 数据源的 Grafana 实例。- VPC 中一个可以从互联网路由到的子网。（如果需要创建，按[这些步骤](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-subnets-commands-example.html)操作。）- 为容器准备一个自选的安全组。（如果需要创建，按[这些步骤](https://docs.aws.amazon.com/cli/latest/userguide/cli-services-ec2-sg.html)操作。）

为简化起见，我们会使用 Grafana Cloud 的 Loki 与 Grafana 实例（可以领取 [Grafana Cloud Loki](https://grafana.com/products/cloud/?pg=blog&cta=loki-ECS-tutorial&plcmt=in-text) 的 30 天免费试用），不过如果你跑的是自己部署的开源版 Loki 和 Grafana，所有步骤同样适用。

## 创建 ECS 集群

要用 ECS 运行容器，你需要一个 [ECS 集群](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/clusters.html)。我们这里用 [Fargate](https://aws.amazon.com/fargate) 集群，但如果你更偏好 EC2 集群，下面给出的步骤依然适用。

用 awscli 创建集群：

```
aws ecs create-cluster --cluster-name ecs-firelens-cluster
```

我们还需要一个[用于运行容器的 IAM 角色](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html)，所以先新建一个，并授权 [ECS](https://aws.amazon.com/ecs/) 来担任这个角色。

> 你的 AWS 账号里可能已经有 `ecsTaskExecutionRole` 这个角色了。如果是这样，可以跳过这一步。

```
curl https://raw.githubusercontent.com/grafana/loki/master/docs/aws/ecs/ecs-role.json > ecs-role.json
aws iam create-role --role-name ecsTaskExecutionRole  --assume-role-policy-document file://ecs-role.json

{
    "Role": {
        "Path": "/",
        "RoleName": "ecsTaskExecutionRole",
        "RoleId": "AROA5FW5RZWLXFPU656SQ",
        "Arn": "arn:aws:iam::0000000000:role/ecsTaskExecutionRole",
        "CreateDate": "2020-07-09T14:51:49+00:00",
        "AssumeRolePolicyDocument": {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {
                        "Service": [
                            "ecs-tasks.amazonaws.com"
                        ]
                    },
                    "Action": "sts:AssumeRole"
                }
            ]
        }
    }
}
```

记下这个新角色的 [ARN](https://docs.aws.amazon.com/general/latest/gr/aws-arns-and-namespaces.html)，后面创建 ECS 任务时要用。

最后，把 [ECS 任务执行策略](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definitions.html)（`AmazonECSTaskExecutionRolePolicy`）附加到刚创建的角色上。这样我们才能用 [FireLens](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/using_firelens.html) 来管理日志：

```
aws iam attach-role-policy --role-name ecsTaskExecutionRole --policy-arn "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
```

## 编写任务定义

Amazon [FireLens](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/using_firelens.html) 是一个日志路由器（通常是 `fluentd` 或 `fluentbit`），它和你的应用容器跑在同一个任务定义里，负责把它们的日志路由到 Loki。

这个例子里我们使用 [fluentbit](https://fluentbit.io/)（已安装 [Loki 插件](https://github.com/grafana/loki/tree/master/cmd/fluent-bit)），如果你更偏好 [fluentd](https://www.fluentd.org/)，记得去看[相关文档](https://github.com/grafana/loki/tree/master/cmd/fluentd)。

> 我们推荐使用 [fluentbit](https://fluentbit.io/)，因为它比 [fluentd](https://www.fluentd.org/) 占用资源更少。

我们的[任务定义](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definitions.html)由两个容器组成：[FireLens](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/using_firelens.html) 日志路由器，负责把日志送到 Loki（`log_router`），以及一个用来产生日志的示例应用（`sample-app`）。

先把任务定义下载下来，我们逐个看最重要的部分。

```
curl https://raw.githubusercontent.com/grafana/loki/master/docs/aws/ecs/ecs-task.json > ecs-task.json
```

```
 {
    "essential": true,
    "image": "grafana/fluent-bit-plugin-loki:1.5.0-amd64",
    "name": "log_router",
    "firelensConfiguration": {
        "type": "fluentbit",
        "options": {
            "enable-ecs-log-metadata": "true"
        }
    },
    "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
            "awslogs-group": "firelens-container",
            "awslogs-region": "us-east-2",
            "awslogs-create-group": "true",
            "awslogs-stream-prefix": "firelens"
        }
    },
    "memoryReservation": 50
},
```

`log_router` 容器的镜像就是 [fluentbit Loki docker 镜像](https://hub.docker.com/r/grafana/fluent-bit-plugin-loki)，里面预装了 Loki 插件。可以看到，`firelensConfiguration` 的 type 设为 `fluentbit`，我们还加了 `options` 来启用 ECS 日志元数据。这在用 Loki 的 [LogQL](https://grafana.com/docs/loki/latest/logql?pg=loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki&plcmt=in-text) 标签匹配器查询日志时很有用。

> `logConfiguration` 主要是为了调试 fluentbit 容器用的，测试和配置结束后完全可以删掉这部分。

```
{
	"command": [
		"/bin/sh -c \"while true; do sleep 15 ;echo hello_world; done\""
	],
	"entryPoint": ["sh", "-c"],
	"essential": true,
	"image": "alpine:3.12",
	"logConfiguration": {
		"logDriver": "awsfirelens",
		"options": {
			"Name": "grafana-loki",
			"Url": "https://<userid>:<grafancloud apikey>@logs-prod-us-central1.grafana.net/loki/api/v1/push",
			"Labels": "{job=\"firelens\"}",
			"RemoveKeys": "container_id,ecs_task_arn",
			"LabelKeys": "container_name,ecs_task_definition,source,ecs_cluster",
			"LineFormat": "key_value"
		}
	},
	"name": "sample-app"
}
```

第二个容器是我们的 `sample-app`，一个简单的 [alpine](https://hub.docker.com/_/alpin) 容器，往 stdout 打印欢迎信息。为了把这些日志送到 Loki，我们把它的日志驱动配置成 `awsfirelens`。

接下来请把 `Url` 属性换成本人的 [GrafanaCloud](https://grafana.com/auth/sign-up/create-user?isource=blog&pg=loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki&plcmt=in-text) 凭证。可以在[账号](https://grafana.com/?pg=loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki&plcmt=in-text)的 Loki 实例页面里找到它们。如果你跑的是自己的 Loki 实例，则整体替换这个 URL（例如 `http://my-loki.com:3100/loki/api/v1/push`）。

`logConfiguration` 里所有的 `options` 都会被自动翻译成 [fluentbit 的 output 配置](https://fluentbit.io/documentation/0.14/output)。比如上面的 options 会产生这样一段 fluent bit `OUTPUT` 配置：

```
[OUTPUT]
    Name loki
    Match awsfirelens*
    Url https://<userid>:<grafancloud apikey>@logs-prod-us-central1.grafana.net/loki/api/v1/push
    Labels {job="firelens"}
    RemoveKeys container_id,ecs_task_arn
    LabelKeys container_name,ecs_task_definition,source,ecs_cluster
    LineFormat key_value
```

这段 `OUTPUT` 配置会把日志转发到 [GrafanaCloud](https://grafana.com/auth/sign-up/create-user?isource=blog&pg=loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki&plcmt=in-text) 的 Loki。想深入了解这些选项，一定要读 [Loki output 的文档](https://github.com/grafana/loki/tree/master/cmd/fluent-bit)。我们保留了 `container_name`、`ecs_task_definition`、`source` 和 `ecs_cluster` 这几个有意思也有用的标签，你也可以通过 `Labels` 选项静态地再加一些。

> 如果你想在一个任务里跑多个容器，它们都需要各自的 `logConfiguration` 段。这正好给了你按容器加不同标签的机会。

```
{
    "containerDefinitions": [
     ...
    ],
    "cpu": "256",
    "executionRoleArn": "arn:aws:iam::00000000:role/ecsTaskExecutionRole",
    "family": "loki-fargate-task-definition",
    "memory": "512",
    "networkMode": "awsvpc",
    "requiresCompatibilities": [
        "FARGATE"
    ]
}
```

最后，你需要把 `executionRoleArn` 换成本文[第一节](#创建-ecs-集群)里创建的那个角色的 [ARN](https://docs.aws.amazon.com/general/latest/gr/aws-arns-and-namespaces.html)。

任务定义编辑完成后，执行下面的命令创建任务：

```
aws ecs register-task-definition --region us-east-2 --cli-input-json  file://ecs-task.json
```

接下来创建并启动一个服务。

## 运行服务

要运行服务，你需要提供任务定义名 `loki-fargate-task-definition:1`，它由任务 family 加任务修订号 `:1` 组合而成。你还需要自己的子网和安全组。把下面命令里的 `subnet-306ca97d` 和 `sg-02c489bbdeffdca1d` 替换成你自己的，然后启动服务：

```
aws ecs create-service --cluster ecs-firelens-cluster \
--service-name firelens-loki-fargate \
--task-definition loki-fargate-task-definition:1 \
--desired-count 1 --region us-east-2 --launch-type "FARGATE" \
--network-configuration "awsvpcConfiguration={subnets=[subnet-306ca97d],securityGroups=[sg-02c489bbdeffdca1d],assignPublicIp=ENABLED}"
```

> 一定要启用公网 IP（`assignPublicIp`），否则 ECS 连不上互联网，也就无法拉取外部 docker 镜像。

![ECS 任务内的日志路径：业务容器把 stdout 交给 awsfirelens 驱动，同一任务里的 log_router 用 Fluent Bit 的 Loki 插件把日志 push 到 Loki，Grafana 再从 Loki 数据源查询。](/images/posts/grafana/471-loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki/01-flow.svg)

现在可以打开 ECS 控制台了，应该能看到任务正在运行。接着打开 Grafana，用 Loki 数据源进入 Explore 查看任务日志。输入查询 `{job="firelens"}`，你就应该看到 `sample-app` 的日志，如下所示。

> 💡 **译注**：这里能只用 `{job="firelens"}` 一个静态标签就查到所有日志，是因为 Fluent Bit 的 Loki 插件会把 ECS 元数据作为「结构化元数据」附加在每条日志上，并向 Loki 声明为 label 的键才建索引。所以 `LabelKeys` 与 `RemoveKeys` 的分工是：前者把有价值的维度提升为标签（可过滤、可聚合），后者把 `container_id`、`ecs_task_arn` 这类每次部署都变的高基数键直接丢弃。如果不丢，Loki 的索引会随着部署次数线性膨胀——这正是 Loki 只索引标签、不索引日志正文的设计代价所在：标签设计错了，存储和查询都会一起变差。

用 `Log Labels` 下拉框，你可以借助 ECS 元数据发现自己的工作负载，展开某条日志也能看到这些元数据。

就是这样！记得去看看 [LogQL](https://grafana.com/docs/loki/latest/logql?pg=loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki&plcmt=in-text)，了解一下 Loki 这套强大的查询语言。

## 总结

- **FireLens 把「采集」变成了编排问题**：不需要在镜像里塞 agent，也不需要宿主机挂载，任务定义里多一个容器就完成了日志采集，这是 Fargate 这种无宿主机访问权限环境下唯一干净的做法。
- **标签设计决定后续成本**：`LabelKeys` 里的维度要能支撑你的查询习惯，`RemoveKeys` 里要坚决丢掉 `container_id`、`ecs_task_arn` 这类高基数键，否则 Loki 索引膨胀、查询变慢。
- **`enable-ecs-log-metadata` 必须开**：不开就拿不到 `ecs_cluster`、`ecs_task_definition` 这些元数据，LogQL 只能按你自己硬编码的 `Labels` 过滤，多环境场景会立刻不够用。
- **两个容易卡住的前置条件**：`ecsTaskExecutionRole` 缺 `AmazonECSTaskExecutionRolePolicy` 时 FireLens 起不来；Fargate 不开 `assignPublicIp` 则拉不到 `grafana/fluent-bit-plugin-loki` 镜像。
- **自建 Loki 只需换 URL**：把 `Url` 换成 `http://<host>:3100/loki/api/v1/push` 即可，其余配置与 Grafana Cloud 完全一致，迁移成本很低。
- 一句话：在 ECS 上接 Loki，改的是任务定义里的两个 JSON 段，不是应用代码。
