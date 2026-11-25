# 根因编年史：连接坍缩

> 原文标题：Root cause chronicles: connection collapse
> 原文链接：https://www.cncf.io/blog/2024/01/12/root-cause-chronicles-connection-collapse/
> 发布日期：2024-01-12

---

## 核心要点

- 一次 P90 延迟告警（1 秒涨到 9.28 秒）最终定位到 MySQL 连接池耗尽，整场事故约 30 分钟，期间 30% 的请求返回 5xx。
- 真正的原因不是流量突增（Istio 网关只有约 140 ops/sec），而是 Shipping 服务的 Spring DataSource 全部使用默认参数，空闲连接不回收，大量连接在 `sleep()` 状态挂了 1000 秒以上。
- RDS 使用 `default-mysql-5.7` 参数组，`max_connections` 取 `{DBInstanceClassMemory/12582880}` 的默认公式，团队既没有换算过这个数字，也没有为「连接数逼近上限」设任何告警。
- 排障被三处观测缺口拖慢：前端超时设得过长（本应更早看到 timeout 错误）、Kiali 因未把 RDS 声明为 External Service 而把它画成 `PassthroughCluster`、RDS 连接数没有阈值告警。
- 止血手段是 `mysql.rds_kill(processID)` 批量杀掉 shipping 用户的空闲连接，随后热修补齐 `spring.datasource.*` 连接池参数。
- 作者建议的长期做法是把每次「Incident → Resolution → RCA → Playbook」的闭环沉淀下来，并用 Incident Commander 角色管理现场。

## 导读

这是一个虚构但完全可信的凌晨三点值班故事：延迟从 1 秒爬到 9.28 秒，日志里却没有一行错误，只有 Kiali 图上多出一个 `PassthroughCluster`。作者按 SRE 视角一步步走完排查过程——看仪表盘、查发布、查集群变更、看服务拓扑、拉数据库指标——最后落到一个非常具体的配置项：Spring 的连接池默认值加上 RDS 的 `max_connections` 上限。文章的价值不在于「哪个参数该调」，而在于展示三类观测缺口如何叠加起来，把一次本可以 5 分钟定位的故障拖成 30 分钟。读完你会得到一份可以直接对照自查的清单：超时是否合理、外部依赖是否在拓扑里、关键资源有没有阈值告警。

---

## 场景铺陈

一个普通的周五傍晚，Robin 刚收尾手上的工作，祝同事周末愉快，然后睡下了。凌晨三点整，Robin 接到公司自动寻呼系统的电话：***“Shipping 服务 P90 延迟告警：9.28 秒。”***

Robin 是 Robot-Shop 的 SRE。Robot-Shop 是一家卖各类机器人零件与配件的电商公司，这条消息显然不预示着今晚能睡好。Robin 做好通宵鏖战的准备，打开了工作笔记本。

Robot-Shop 运行着一套足够复杂的云原生架构，以支撑其百万级客户的需求。

- 负载均衡器的流量经由一个专为流量入口优化的网关服务 **Web** 分发到其他各个服务。
- **User** 负责用户注册与会话。
- **Catalogue** 在 **MongoDB** 中维护库存。
- 客户可以通过 **Ratings** 服务的 API 查看在售商品的评分。
- 客户挑中商品后加入 **Cart**，该服务由 **Redis** 缓存支撑，临时保存客户的选择。
- 客户通过 **Payment** 服务付款后，已购商品会被投递到 **RabbitMQ** 通道。
- 这些消息由 **Dispatch** 服务消费并准备发货。**Shipping** 使用 **MySQL** 作为数据存储，**Ratings** 同样如此。

下图是这套服务的拓扑与各自的存储依赖：

{{< figure src="/images/posts/cncf/668-root-cause-chronicles-connection-collapse/02-architecture.svg"
    caption="Robot-Shop 的服务拓扑：Shipping 与 Ratings 共用 MySQL 这一类依赖，所以 RDS 一侧的连接耗尽会同时打到两个服务。" >}}

## 黑暗中的故障排查

***“好，先看延迟仪表盘。”*** Robin 点开 PagerDuty 告警在 Slack 通知里附带的 Grafana 仪表盘链接，打开 **Shipping 服务**的延迟曲线。

***“怎么会从 1 秒涨到 9.28 秒，只用了四五分钟？是流量突增吗？”*** Robin 决定先看仪表盘上的 **Gateway ops/sec** 面板。数值大约 **140 ops/sec**。Robin 知道这个数据来自他们的 **Istio gateway**，是可信的。对 Robot-Shop 的集群而言，这个量级完全在承受范围内——尽管 Robot-Shop 的请求量确实在稳步上升。

其他服务都没有任何异常迹象，只有 **Shipping**。Robin 判断这是一次局部故障，决定去看 shipping 的日志。日志来自 **Loki**，对应的面板恰好就放在延迟面板下方，展示所选时间窗内所有服务的日志。***日志里什么都没有，*** 也 ***没有任何连接超时或事务失败的错误。*** 到目前为止唯一出问题的只有延迟，还没有请求失败，只是被拖得非常慢。Robin 记下一笔：***这些 API 的前端超时需要调整。我们本来应该早就收到一大片请求超时错误作为额外信号。***

***是不是昨天有开发提交了未经批准的变更？*** 通常任何紧急热修都会在周末前通知支持团队。Robin 决定查一下 ArgoCD 仪表盘，看 shipping 或其他服务有没有变更。***那里也没有，过去两天没有任何新功能发布。***

***基础设施团队是不是动过底层 Kubernetes 集群？有版本升级吗？*** 基础设施团队使用 ***Atlantis*** 通过 Terraform 模块管控和部署集群更新。**最后一次变更来自上一周。**

日志里没有错误，唯一的信号是部分服务降级，Robin 到这里已经无法再推进。***会不会是别的什么原因？是 shipping 依赖的上游或下游服务？还是某个数据存储？*** Robin 打开 **Kiali 服务图**——它基于 Istio 的 mesh 展示服务拓扑——来看依赖关系。

Robin 看到 **Shipping** 已经开始抛出最初的 **5xx 错误**，而且 **Shipping 和 Ratings** 都在与一个标记为 ***PassthroughCluster*** 的东西通信。支持团队不维护这些平台，也没有运行时或代码库的访问权限。***“到这一步我得把相关的人拉进来了，升级给我团队里权限更高的同事，”*** Robin 想。

## 相关方集结

*距离第一份报告已经过去 5 分钟，客户开始受影响了。*

Robin 的团队负责人 Blake 加入了通话，同时把负责 Shipping 服务的后端工程师作为 SME 拉了进来。负责 **Shipping** 的产品经理已经收到客户支持团队升级过来的第一批投诉；他正在 Slack 的 ***#live-incidents*** 频道里看着这场通话，于是也加入进来。**P90** 延迟告警现在正刷屏生产告警频道——该指标已经涨到 ***约 4.39 分钟，且 30% 的请求收到 5xx 响应。***

现在团队手上有多个信号汇聚到同一个问题。Blake 又翻了一遍 ***shipping 日志***，看到 ***MySQL 连接相关的错误***。就在这时，**Ratings** 服务也开始抛 5xx 错误——问题正在叠加。

产品经理（PM）说，客户支持团队反馈越来越多用户感到不满：他们看不到已付款订单的物流状态，而这些订单本该当天送达。刚登录的用户看不到商品评分，只能反复刷新页面看信息有没有出来。

“如果客户没法快速做出购买决策，他们就会去我们的竞争对手那里，”PM 告诉团队。

Blake 盯着 **Kiali** 上的 ***PassthroughCluster 节点***，突然明白了：这是 RDS 实例。**平台团队忘了把 RDS 作为 External Service 加进他们的 Istio 配置。** 这是一次无心的疏漏，而今天它可能让 Robot-Shop 损失可观的收入。

**“我认为 MySQL 出于某种原因无法处理新连接了，”Blake 说。** 他们打开 MySQL 指标仪表盘，看数据库连接数。这个数字曾大幅上升，然后走平。**“为什么这里没有告警阈值？看起来我们已经把 MySQL 连接池打满了！”**

为了验证假设，Blake 查看了 RDS 实例的参数组。它使用的是 `default-mysql-5.7` 参数组，`max_connections` 被设为：

`{DBInstanceClassMemory/12582880}`

但这个数字到底意味着多少？Blake 决定不浪费时间去看 RDS 实例类型再手工换算，而是用 mysql-cli 登录 RDS 实例执行：

```
#mysql> SHOW VARIABLES LIKE "max_connections";
```

接着 Blake 执行：

```
#mysql> SHOW processlist;
```

*“我需要知道确切的数量，”* Blake 想，于是执行：

```
#mysql> SELECT COUNT(host) FROM information_schema.processlist;
```

结果超过了 `max_connections` 的值。假设被验证了：Blake 看到 ***大量连接处于 `sleep()` 状态超过约 1000 秒，而它们全部由 shipping 用户创建。***

> 💡 **译注**：为什么「连接数超过 `max_connections` 还能跑」？`max_connections` 限制的是**新建**连接，已经建立的连接不会被踢掉。所以故障形态不是「一下子全挂」，而是「老连接都在睡、新连接排不上队」，表现为延迟先飙升、然后才开始出 5xx——这也是这次排障前期只有延迟没有错误的原因。

“我想我们找到了，”Blake 说，***“Shipping 没有正确处理与数据库的连接超时，它不刷新自己闲置的连接池。”*** 后端工程师打开 shipping 的 Java JDBC 数据源代码，说它在 max-idle、max-wait 以及其他各种 Spring 数据源配置上全部使用了默认值。“**这些都得改，”** 他们说。

“那需要不少时间，”PM 回应，“而我们现在就得缓解这次事故。不能让客户不满意。”

Blake 知道 RDS 有一个存储过程可以杀掉空闲/异常进程。

```
mysql#> CALL mysql.rds_kill(processID)
```

Blake 先试了一次，然后让 Robin 快速写一个 bash 脚本杀掉所有空闲进程。

```
#!/bin/bash 
# MySQL connection details 
MYSQL_USER="<user>" 
MYSQL_PASSWORD="<passwd>" 
MYSQL_HOST="<rds-name>.<id>.<region>.rds.amazonaws.com" 
# Get process list IDs 
PROCESS_IDS=$(MYSQL_PWD="$MYSQL_PASSWORD" mysql -h "$MYSQL_HOST" -u "$MYSQL_USER" -N -s -e "SELECT ID FROM INFORMATION_SCHEMA.PROCESSLIST WHERE USER='shipping'") 
for ID in $PROCESS_IDS; do 
MYSQL_PWD="$MYSQL_PASSWORD" mysql -h "$MYSQL_HOST" -u "$MYSQL_USER" -e "CALL mysql.rds_kill($ID)" echo "Terminated connection with ID $ID for user 'shipping'" 
done
```

团队立即运行了这个脚本，连接池瞬间被释放，所有人都松了一口气。“***但这撑不了多久，我们需要针对 Shipping 的 DataSource 处理做一次热修***”，Blake 说。后端工程师表示正在处理，很快就提交了一个补丁，为以下参数补上更合理的默认值：

```
spring.datasource.max-active 
spring.datasource.max-age 
spring.datasource.max-idle 
spring.datasource.max-lifetime 
spring.datasource.max-open-prepared-statements 
spring.datasource.max-wait 
spring.datasource.maximum-pool-size 
spring.datasource.min-evictable-idle-time-millis 
spring.datasource.min-idle
```

团队批准并部署了这次热修，一场约 30 分钟的事故终于被控制住。

下图把这个闭环串起来——连接池参数取默认值，是它把一次「连接不复用」放大成了全局 5xx：

{{< figure src="/images/posts/cncf/668-root-cause-chronicles-connection-collapse/01-failure-chain.svg"
    caption="连接坍缩的放大闭环：空闲连接不回收 → 连接数打满 → 新连接被拒；前端超时过长让这个循环在早期完全没有外部信号。" >}}

## 关键收获

此类事故可能发生在任何架构足够复杂的组织里，只要它同时涉及时用不同语言、不同框架编写的微服务，以及数据存储、队列、缓存和云原生组件。对端到端架构缺乏理解、信息孤岛，只会拉长缓解时间。

在这次 RCA 中，团队发现自己在多个方面都需要改进。

- 前端代码的超时设得过长，允许 API 响应出现很大的延迟。
- L1 工程师对整体架构没有端到端的理解。
- Kiali 上的服务网格仪表盘没有正确显示 External Service，造成困惑。
- RDS MySQL 的数据库指标仪表盘没有提前告警，因为没有设置 `max_connection`（告警）或 `high_number_of_connections`（警告）阈值。
- 数据库连接代码是按「连接池参数的理性默认值已经够用」这个假设写的，而这个假设被证明是错的。

来自同事、管理层以及受影响团队成员的「尽快解决」压力，只会加剧事故管理中的混乱，带来更多人为错误。通过设立 Incident Commander 角色来协调此类事故，在全世界许多组织中都被证明能带来更可控的结果。Incident Commander 在一场在线事故中承担资源管理、计划与沟通的职责，有效减少冲突与噪音。

当多个相关方都受到事故影响时，处置需要按业务优先级排序：先做立即止血，再让客户体验回到正常水平，最后才聚焦长期预防。跨相关方协调这些优先级，是 Incident Commander 最重要的职能之一。

排查复杂架构至今仍是一件有挑战的工作。不过，借助 [Blameless RCA Framework](https://handbook.gitlab.com/handbook/customer-success/professional-services-engineering/workflows/internal/root-cause-analysis/) 加上周期性的指标复盘，团队可以专注于增量但持续的可观测性改进。团队也可以把每一次成功的处置转成未来的 playbook，供 L1 SRE 和支持团队使用，确保类似错误能被正确处理。

围绕 **Incident -> Resolution -> RCA -> Playbook Creation** 这条清晰反馈回路持续投入，最终能消除系统里大部分未知的未知，让团队可以把精力放在产品研发上，而不是消耗在混乱的事故处理中。

## 结语

希望你们喜欢这个虚构但复杂度真实的排障故事。在 InfraCloud 服务的各类客户中，我们见过这类以及更复杂的事故。这个[场景可以用我们的开源仓库复现](https://github.com/infracloudio/sre-stack/tree/main/scenarios/scenario-02)。我们正在往这个仓库里加入更多可复现的生产故障及其后续处置方案。

也欢迎跟我们聊聊你自己凌晨三点的事故。如果有任何问题，可以通过 [Twitter](https://twitter.com/hashfyre) 和 [LinkedIn](https://in.linkedin.com/in/joybhattacherjee) 联系我。

## 参考资料

- [Ending a session or query – Amazon Relational Database Service](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/mysql-stored-proc-ending.html)
- [Blameless Root Cause Analyses – The GitLab Handbook](https://handbook.gitlab.com/handbook/customer-success/professional-services-engineering/workflows/internal/root-cause-analysis/)
- [Configuring a Tomcat Connection Pool in Spring Boot – Baeldung](https://www.baeldung.com/spring-boot-tomcat-connection-pool)
- [Controlling Database Connections: Spring Framework](https://docs.spring.io/spring-framework/reference/data-access/jdbc/connections.html)
- [Istio / Accessing External Services](https://istio.io/latest/docs/tasks/traffic-management/egress/egress-control/)
- [Monitoring Blocked and Passthrough External Service Traffic](https://istio.io/v1.12/blog/2019/monitoring-external-service-traffic/)
- [Quotas and constraints for Amazon RDS – Amazon Relational Database Service](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_Limits.html#RDS_Limits.MaxConnections)
- [The role of the incident commander – Atlassian](https://www.atlassian.com/incident-management/incident-response/incident-commander#2-why-do-teams-need-an-incident-commander)

## 总结

- 延迟告警先于错误出现，通常意味着资源正在被「占满」而不是「打挂」：连接池、线程池、文件描述符耗尽都会呈现这个形态。先怀疑池子，再怀疑流量。
- 连接池参数不能依赖框架默认值。Spring DataSource 的 max-idle / max-wait / max-lifetime 决定连接会不会回收，而数据库侧的 `max_connections` 只限制新建——两者不匹配时，故障会以「慢」而不是「错」的形式出现。
- 观测缺口比技术缺口更常见：前端超时过长掩盖了早期信号，未注册的 External Service 让 RDS 在 Kiali 上变成 `PassthroughCluster`，连接数没有阈值告警导致没人第一时间收到通知。这三处都值得在事后逐条补上。
- 止血与根治要分开执行：先用 `rds_kill` 杀掉空闲连接把服务救回来，再排期修参数。PM 的优先级判断在这里是对的。
- 把每次事故沉淀成 Incident → Resolution → RCA → Playbook 的闭环，是减少「未知的未知」最直接的办法；再配一个 Incident Commander 角色管理现场的资源、计划与沟通。
