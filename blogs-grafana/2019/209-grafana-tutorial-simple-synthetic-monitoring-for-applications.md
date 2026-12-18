# Grafana 教程：为应用做一套简单的合成监控

> 原文标题：Grafana tutorial: simple synthetic monitoring for applications
> 原文链接：https://grafana.com/blog/grafana-tutorial-simple-synthetic-monitoring-for-applications/
> 发布日期：2019-06-19

---

## 核心要点

- 合成监控（synthetic monitoring）不看机器指标，而是**从用户视角**把一次完整事务（登录、下单、鉴权）拆成多步，逐步测量耗时与成败。
- 每次 API 调用至少应产出五类指标：连接延迟、请求耗时、响应体积、HTTP 状态码、成功/失败状态。
- 一个 hosted Grafana 登录被拆成 **10 步 + 第 11 步校验**，其中第 6 步 `POST https://grafana.com/api/login` 耗时 **383ms**，第 10 步回跳耗时 **738ms**，是整条链路最慢的两处。
- 指标以 Graphite tagged 格式落到 hosted metrics（`hosted_grafana.step_NN.result|duration|status_code|content_size`），再用 `seriesByTag` 与 `sumSeries` 拼出「冷登录总耗时」和「热登录耗时」。
- 关键区别在于：数据库、Kafka、Cassandra、Kubernetes master 出问题都可能只是「降级」，只要用户还能完成任务，服务就算健康；合成指标正是用来判定这一点的。

## 导读

这篇文章回答的是一个经常被忽略的问题：从用户视角看，服务到底还算不算健康？容器、虚机、应用的 CPU、磁盘、内存指标单独拿出来都无法回答这个问题——CPU 高可能是好事，内存暴涨可能是正常现象。作者的做法是把 hosted Grafana 的登录流程拆成 10 个 HTTP 步骤，用 Python 脚本重放，并把每一步的耗时、状态码、响应体积写成时间序列，最后在 Grafana 上组合成「冷登录 / 热登录」总耗时面板。读完你能拿到的是一套可直接复用的合成监控方法：怎么找步骤、该记哪些指标、查询怎么写，以及为什么第 11 步一定要校验响应体而不只是看 200。

---

组织视角下，人们常常只关注一个服务跑得怎么样。但从**用户**的视角看，服务健康监控又是什么样子？

有很多指标可以反映容器、虚机或应用的整体健康状况，但单独看，它们都不能说明系统是否在正常运转。

这些指标（CPU、磁盘、内存）往往视野太窄，也可能是很差的指示器。CPU 高可能是好事，内存使用出现尖峰也可能是正常的。

合成指标（synthetic metrics）针对的是用户体验——无论是测量一次简单的 API 调用，还是走完「登录应用、查看 dashboard」这一整套流程。

在这个例子里我们用 hosted Grafana，因为整个流程是众所周知的。这样可以演示常见的步骤和所收集的指标，用来监控服务健康，并顺带看出瓶颈在哪里。

下面是最终完成的 dashboard：

## 什么是合成指标？

合成指标是为完成一次 API 调用或一笔事务所需的多阶段步骤的集合。

一次 API 调用的指标通常包括：

1. 连接 API 的时间（connect latency）
2. 请求的持续时间（response latency）
3. 响应负载的大小
4. 请求的结果码（200、204、400、500 等）
5. 请求的成功/失败状态

这是一个非常高层面的合成，可以作为更复杂 API 调用的模型。

沿着这个思路再往前一步：一次 API 调用可能需要在发起请求前先做认证。发起请求的用户可能持有一个有效的认证 token，但没有执行某些 API 调用的授权。

一个「只读」用户不会修改数据，但可以执行一些有用的查询。

## 为什么要用合成监控？

用户体验是服务提供的价值中最重要的部分。只要用户能按预期完成他们的任务，服务就是健康的。

从 SRE 的视角看，一个服务可以处于「降级」状态却仍然可用：

1. 数据库可能处于降级状态（集群三节点中有两个健康，但第三个离线）
2. Kafka 的复制可能没在工作，但在线的节点足够多，还能继续跑
3. Cassandra 的存储可能快满了（随着时间推移总会满，尤其是轮到你 on-call 的时候）
4. Kubernetes master 离线（这确实会发生，哪怕在最好的云上）

从用户体验看，只要服务还能用，上面这些问题都不重要。

## 用 hosted Grafana 做合成指标

我们会用一个非常基础的 Python 脚本走完登录 hosted Grafana 实例并校验会话所需的 10 个步骤。脚本生成的指标是 Graphite 格式，会被发送到开启了 tags 的 hosted metrics 实例。

同一个脚本可以改造成把数据发到 InfluxDB，或者提供一套能被 Prometheus 抓取的 metrics API。

### 时间序列数据库

Grafana 为 Graphite 和 Prometheus 都提供 [hosted metrics](https://grafana.com/cloud#features)。当前脚本生成的指标适用于开启了 [tags](https://graphite.readthedocs.io/en/latest/tags.html) 的 Graphite。

### 成功的 10 个步骤

整个过程有 10 个步骤，最后一步会解析结果并确认登录成功。

为了找出这些步骤，我们用 Chrome 开发者工具加 [Postman](https://www.getpostman.com/) 的组合来复现整个流程。

```
Step 1: Target: https://bkgann3.grafana.net
SYNTHETIC GET - STEP 1: https://bkgann3.grafana.net
SYNTHETIC GET - STEP 1: https://bkgann3.grafana.net  DURATION: 567ms
Step 2: Target: https://bkgann3.grafana.net/login
SYNTHETIC GET - STEP 2: https://bkgann3.grafana.net/login
SYNTHETIC GET - STEP 2: https://bkgann3.grafana.net/login  DURATION: 155ms
Step 3: Target: https://bkgann3.grafana.net/login/grafana_com
SYNTHETIC GET - STEP 3: https://bkgann3.grafana.net/login/grafana_com
SYNTHETIC GET - STEP 3: https://bkgann3.grafana.net/login/grafana_com  DURATION: 138ms
Step 4: Target: https://grafana.com/oauth2/authorize?access_type=online&client_id=4579dc0323c2042eb808&redirect_uri=https%3A%2F%2Fbkgann3.grafana.net%2Flogin%2Fgrafana_com&response_type=code&scope=user%3Aemail&state=PuaU_YRJSko1-yV1UtBCM_9rUMeVOMBjBmfCmG9DT7U%3D
SYNTHETIC GET - STEP 4: https://grafana.com/oauth2/authorize?access_type=online&client_id=4579dc0323c2042eb808&redirect_uri=https%3A%2F%2Fbkgann3.grafana.net%2Flogin%2Fgrafana_com&response_type=code&scope=user%3Aemail&state=PuaU_YRJSko1-yV1UtBCM_9rUMeVOMBjBmfCmG9DT7U%3D
SYNTHETIC GET - STEP 4: https://grafana.com/oauth2/authorize?access_type=online&client_id=4579dc0323c2042eb808&redirect_uri=https%3A%2F%2Fbkgann3.grafana.net%2Flogin%2Fgrafana_com&response_type=code&scope=user%3Aemail&state=PuaU_YRJSko1-yV1UtBCM_9rUMeVOMBjBmfCmG9DT7U%3D  DURATION: 158ms
Step 5: Target: https://grafana.com/auth/sign-in?to=%2Foauth2%2Fauthorize%3Faccess_type%3Donline%26amp%253Bclient_id%3D4579dc0323c2042eb808%26amp%253Bredirect_uri%3Dhttps%253A%252F%252Fbkgann3.grafana.net%252Flogin%252Fgrafana_com%26amp%253Bresponse_type%3Dcode%26amp%253Bscope%3Duser%253Aemail%26amp%253Bstate%3DPuaU_YRJSko1-yV1UtBCM_9rUMeVOMBjBmfCmG9DT7U%253D
SYNTHETIC GET - STEP 5: https://grafana.com/auth/sign-in?to=%2Foauth2%2Fauthorize%3Faccess_type%3Donline%26amp%253Bclient_id%3D4579dc0323c2042eb808%26amp%253Bredirect_uri%3Dhttps%253A%252F%252Fbkgann3.grafana.net%252Flogin%252Fgrafana_com%26amp%253Bresponse_type%3Dcode%26amp%253Bscope%3Duser%253Aemail%26amp%253Bstate%3DPuaU_YRJSko1-yV1UtBCM_9rUMeVOMBjBmfCmG9DT7U%253D
SYNTHETIC GET - STEP 5: https://grafana.com/auth/sign-in?to=%2Foauth2%2Fauthorize%3Faccess_type%3Donline%26amp%253Bclient_id%3D4579dc0323c2042eb808%26amp%253Bredirect_uri%3Dhttps%253A%252F%252Fbkgann3.grafana.net%252Flogin%252Fgrafana_com%26amp%253Bresponse_type%3Dcode%26amp%253Bscope%3Duser%253Aemail%26amp%253Bstate%3DPuaU_YRJSko1-yV1UtBCM_9rUMeVOMBjBmfCmG9DT7U%253D  DURATION: 174ms
Step 6: Target: https://grafana.com/api/login
SYNTHETIC POST - STEP 6: https://grafana.com/api/login DURATION: 383ms
Step 7: Target: https://grafana.com/api/oauth2/clients/4579dc0323c2042eb808
SYNTHETIC GET - STEP 7: https://grafana.com/api/oauth2/clients/4579dc0323c2042eb808
SYNTHETIC GET - STEP 7: https://grafana.com/api/oauth2/clients/4579dc0323c2042eb808  DURATION: 145ms
Step 8: Target: https://grafana.com/api/oauth2/grants?clientId=4579dc0323c2042eb808
SYNTHETIC GET - STEP 8: https://grafana.com/api/oauth2/grants?clientId=4579dc0323c2042eb808
SYNTHETIC GET - STEP 8: https://grafana.com/api/oauth2/grants?clientId=4579dc0323c2042eb808  DURATION: 146ms
{u'instanceId': 73788, u'name': u'bkgann3.grafana.net', u'links': [{u'href': u'/oauth2/clients/4579dc0323c2042eb808', u'rel': u'self'}, {u'href': u'/orgs/bkgann', u'rel': u'org'}], u'url': u'https://bkgann3.grafana.net', u'orgSlug': u'bkgann', u'id': u'4579dc0323c2042eb808', u'orgName': u'Brian Gann', u'orgId': 127614, u'updatedAt': u'2019-01-15T00:01:15.000Z', u'redirectUri': u'https://bkgann3.grafana.net/login/grafana_com', u'createdAt': u'2018-12-14T22:02:08.000Z', u'description': u''}
Step 9: Target: https://grafana.com/api/oauth2/authorize
SYNTHETIC POST - STEP 9: https://grafana.com/api/oauth2/authorize DURATION: 162ms
Step 10: Target: https://bkgann3.grafana.net/login/grafana_com?code=a5c9c606f8fbfa61367c3806899ae9ad70d430f5&state=PuaU_YRJSko1-yV1UtBCM_9rUMeVOMBjBmfCmG9DT7U%3D
SYNTHETIC GET - STEP 10: https://bkgann3.grafana.net/login/grafana_com?code=a5c9c606f8fbfa61367c3806899ae9ad70d430f5&state=PuaU_YRJSko1-yV1UtBCM_9rUMeVOMBjBmfCmG9DT7U%3D
SYNTHETIC GET - STEP 10: https://bkgann3.grafana.net/login/grafana_com?code=a5c9c606f8fbfa61367c3806899ae9ad70d430f5&state=PuaU_YRJSko1-yV1UtBCM_9rUMeVOMBjBmfCmG9DT7U%3D  DURATION: 738ms
Step 10: Target: https://bkgann3.grafana.net
SYNTHETIC GET - STEP 11: https://bkgann3.grafana.net
SYNTHETIC GET - STEP 11: https://bkgann3.grafana.net  DURATION: 162ms
YES!
```

下图把脚本、被重放的登录路径、产生的指标和消费方串起来——注意脚本产出的是原始时间序列，把它变成「能判断服务是否健康」的是后面那层查询与面板：

![合成监控的数据流：脚本按真实用户的登录路径逐步发请求，每一步固定产出 result / duration / status_code / content_size 四个指标，以 Graphite tagged 格式写入 hosted metrics，再在 Grafana 里用 seriesByTag 与 sumSeries 组合成可判断服务健康的面板。](/images/posts/grafana/209-grafana-tutorial-simple-synthetic-monitoring-for-applications/01-flow.svg)

### 生成的指标

脚本会生成以下指标：

| name | unit | description |
|:---|:---:|---|
| result | boolean | 0 表示失败，1 表示成功 |
| duration | milliseconds | 执行请求的耗时 |
| status_code | integer | HTTP 响应码 |
| content_size | bytes | 返回内容的大小 |

```
hosted_grafana.step_01.result;step=hosted_grafana.step_01;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=boolean 1 1560461215
hosted_grafana.step_01.duration;step=hosted_grafana.step_01;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=ms 567 1560461215
hosted_grafana.step_01.status_code;step=hosted_grafana.step_01;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=integer 302 1560461215
hosted_grafana.step_01.content_size;step=hosted_grafana.step_01;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=B 29 1560461215
hosted_grafana.step_02.result;step=hosted_grafana.step_02;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=boolean 1 1560461215
hosted_grafana.step_02.duration;step=hosted_grafana.step_02;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=ms 155 1560461215
hosted_grafana.step_02.status_code;step=hosted_grafana.step_02;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=integer 200 1560461215
hosted_grafana.step_02.content_size;step=hosted_grafana.step_02;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=B 30408 1560461215
hosted_grafana.step_03.result;step=hosted_grafana.step_03;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=boolean 1 1560461215
hosted_grafana.step_03.duration;step=hosted_grafana.step_03;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=ms 138 1560461215
hosted_grafana.step_03.status_code;step=hosted_grafana.step_03;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=integer 302 1560461215
hosted_grafana.step_03.content_size;step=hosted_grafana.step_03;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=B 289 1560461215
hosted_grafana.step_04.result;step=hosted_grafana.step_04;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=boolean 1 1560461215
hosted_grafana.step_04.duration;step=hosted_grafana.step_04;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=ms 158 1560461215
hosted_grafana.step_04.status_code;step=hosted_grafana.step_04;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=integer 302 1560461215
hosted_grafana.step_04.content_size;step=hosted_grafana.step_04;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=B 682 1560461215
hosted_grafana.step_05.result;step=hosted_grafana.step_05;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=boolean 1 1560461215
hosted_grafana.step_05.duration;step=hosted_grafana.step_05;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=ms 174 1560461215
hosted_grafana.step_05.status_code;step=hosted_grafana.step_05;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=integer 200 1560461215
hosted_grafana.step_05.content_size;step=hosted_grafana.step_05;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=B 30761 1560461215
hosted_grafana.step_06.result;step=hosted_grafana.step_06;runner=ares.local;request_method=POST;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=boolean 1 1560461215
hosted_grafana.step_06.duration;step=hosted_grafana.step_06;runner=ares.local;request_method=POST;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=ms 383 1560461215
hosted_grafana.step_06.status_code;step=hosted_grafana.step_06;runner=ares.local;request_method=POST;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=integer 200 1560461215
hosted_grafana.step_06.content_size;step=hosted_grafana.step_06;runner=ares.local;request_method=POST;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=B 5257 1560461215
hosted_grafana.step_07.result;step=hosted_grafana.step_07;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=boolean 1 1560461215
hosted_grafana.step_07.duration;step=hosted_grafana.step_07;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=ms 145 1560461215
hosted_grafana.step_07.status_code;step=hosted_grafana.step_07;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=integer 200 1560461215
hosted_grafana.step_07.content_size;step=hosted_grafana.step_07;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=B 538 1560461215
hosted_grafana.step_08.result;step=hosted_grafana.step_08;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=boolean 1 1560461215
hosted_grafana.step_08.duration;step=hosted_grafana.step_08;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=ms 146 1560461215
hosted_grafana.step_08.status_code;step=hosted_grafana.step_08;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=integer 200 1560461215
hosted_grafana.step_08.content_size;step=hosted_grafana.step_08;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=B 941 1560461215
hosted_grafana.step_09.result;step=hosted_grafana.step_09;runner=ares.local;request_method=POST;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=boolean 1 1560461215
hosted_grafana.step_09.duration;step=hosted_grafana.step_09;runner=ares.local;request_method=POST;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=ms 162 1560461215
hosted_grafana.step_09.status_code;step=hosted_grafana.step_09;runner=ares.local;request_method=POST;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=integer 200 1560461215
hosted_grafana.step_09.content_size;step=hosted_grafana.step_09;runner=ares.local;request_method=POST;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=B 430 1560461215
hosted_grafana.step_10.result;step=hosted_grafana.step_10;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=boolean 1 1560461215
hosted_grafana.step_10.duration;step=hosted_grafana.step_10;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=ms 738 1560461215
hosted_grafana.step_10.status_code;step=hosted_grafana.step_10;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=integer 302 1560461215
hosted_grafana.step_10.content_size;step=hosted_grafana.step_10;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=B 24 1560461215
hosted_grafana.step_11.result;step=hosted_grafana.step_11;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=boolean 1 1560461215
hosted_grafana.step_11.duration;step=hosted_grafana.step_11;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=ms 162 1560461215
hosted_grafana.step_11.status_code;step=hosted_grafana.step_11;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=integer 200 1560461215
hosted_grafana.step_11.content_size;step=hosted_grafana.step_11;runner=ares.local;request_method=GET;info=HostedGrafanaSynthetic;instance_name=bkgann3;org_id=4068;mtype=gauge;unit=B 40699 1560461215
```

## 基础 dashboard

用 SingleStat 面板加 Graph 面板的组合，就可以在 Grafana 里搭出一个 dashboard。

dashboard 的顶部显示 hosted Grafana 实例的整体健康状态：

下一段按合成操作的每个阶段显示 OK/CRIT：

最后一段用图形形式给出更多细节：

### 查询

这些 Graphite 查询非常基础。下面给出几个，更多细节见随文提供的 dashboard json。

第 1 步的结果

```
averageSeries(seriesByTag('name=hosted_grafana.step_01.result'))
```

第 1 步的耗时

```
alias(averageSeries(seriesByTag('name=hosted_grafana.step_01.duration')), 'duration')
```

登录耗时 - COLD（干净的浏览器，没有 cookie、session 等），即第 1 步到第 10 步耗时之和。

```
sumSeries(seriesByTag('name=~hosted_grafana.hosted_grafana.(step_0\d|step_10).duration'))
```

登录耗时 - HOT（cookie/session 等已缓存），即会话已存在时访问该实例所需的时间。

```
alias(sumSeries(seriesByTag('name=~hosted_grafana.step_10.duration')), 'duration')
```

## 深入拆解：怎么做出合成监控

下面是摸清 hosted Grafana 登录每一步时使用的一般流程。执行每一步的脚本用 Python 写，但很容易用其他语言实现。

**第 1 步**

从 Chrome 和 devtools 开始，打开 `preserve log`，访问目标地址，这里是 <https://bkgann3.grafana.net>。

在 dev tools 里你会看到响应是 302（重定向）。响应里还会带上 `redirect_url`。凭这两样东西，我们就能测试第 1 步：连接，检查是否返回 302（其他任何状态码都是错误），并取出 `redirect_url` 供下一步使用。

**第 2 步**

连接第 1 步拿到的 `redirect_url`，我们会被送到登录路径，这里是 <https://bkgann3.grafana.net/login>。这一步返回 200。其他任何状态码都是错误。

**第 3 步**

这一步需要在网页里稍稍挖掘一下。检查登录按钮，就能拿到下一个要请求的 url：<https://bkgann3.grafana.net/login/grafana_com>。

连接这个 url 会返回 302（重定向），以及另一个要访问的 url。

**第 4 步**

第 3 步的重定向指向用 OAuth 与 [grafana.com](https://grafana.com) 交互。这里我们又会拿到一个 302 重定向 url。

**第 5 步**

接下来我们把登录信息 POST 到 [https://grafana.com/api/login](https://grafana.com/api/login)，期望返回 200。

**第 6 步**

然后查询 client ID：[https://grafana.com/api/oauth2/clients/4579dc0323c2042eb808](https://grafana.com/api/oauth2/clients/4579dc0323c2042eb808)。这会返回 200，以及下一步要用的负载。

**第 7 步**

为了拿到 OAuth 的「grants」，我们接着查询 [https://grafana.com/api/oauth2/grants?clientId=4579dc0323c2042eb808](https://grafana.com/api/oauth2/grants?clientId=4579dc0323c2042eb808)。

响应是 200，并带上一个 session cookie。

**第 8 步**

接下来用这个 cookie 做授权，查询 [https://grafana.com/api/oauth2/authorize?access_type=online&client_id=4579dc0323c2042eb808](https://grafana.com/api/oauth2/authorize?access_type=online&client_id=4579dc0323c2042eb808)（查询串里还有更多内容；关键是拿到 200 响应和 session）。

**第 9 步**

现在用第 8 步得到的 code 和 session cookie 再次尝试登录：<https://bkgann3.grafana.net/login/grafana_com?code=X&state=Y>。

我们拿到一个 302 重定向和一个 url，正好回到我们出发的地方！

**第 10 步**

现在有了授权和有效的会话，我们可以连接并拿回 200 响应了。

**第 11 步**

第 11 步是解析第 10 步的响应体，寻找登录成功的字符串，这个很容易定位：

```
"isSignedIn": true
```

如果在响应体里看到这个字符串，就说明登录成功了。

## 收尾

在这个例子里，终端用户体验被测量出来，并对站点可靠性给出了真实反馈。

CPU、磁盘、内存这类细粒度指标当然也在采集，但只有 SRE 在寻找优化机会时才会用到。合成监控能提供线索，告诉你该从哪里开始看。

合成脚本可以从这个[仓库](https://github.com/briangann/grafana-synthetics)克隆。

用它来监控你自己使用 hosted Grafana 的体验，或者改造成适合你应用的版本！

> 💡 **译注**：为什么第 11 步必须解析响应体，而不能在第 10 步看到 302 就收工？因为 OAuth 登录链路上的 302 只表示「流程还在继续」，并不表示「登录成功」：第 1、3、4、10 步返回的都是 302，其中一个环节出错时照样可能返回 302 把你弹回登录页。所以作者在第 11 步去找响应体里的 `"isSignedIn": true`——这是唯一一个直接表达业务结果的信号。这个区分放到任何合成监控里都成立：状态码说明传输层是否成功，业务字段说明事务是否成功，两者必须都测，否则你会有大量「绿色但没人能用」的监控。另一个容易踩的坑是 `content_size`：第 2 步和第 5 步都返回 200，但内容分别是 30408 和 30761 字节，一旦页面改版或返回错误页，这个指标会先于其他指标出现异常。

## 总结

- 合成监控补的是「用户视角」这一层：机器指标只能说明资源状态，说明不了事务是否成功。
- 拆步骤的方法很朴素：Chrome devtools 打开 `preserve log`，配合 Postman 复现，逐步确认预期状态码和下一步的 url。
- 每一步固定产出四个指标足够：`result`、`duration`、`status_code`、`content_size`。四者组合既能判断成败，也能定位是哪一段变慢。
- 冷登录（第 1–10 步之和）与热登录（会话已存在）是两个截然不同的用户体验指标，必须分开看，否则平均值会掩盖问题。
- 最容易被忽略的是最后一步的业务校验：只看 HTTP 状态码会把「302 弹回登录页」误判为成功。
- 边界条件：脚本本身也会失效。页面结构、OAuth 端点、按钮位置一变，步骤就要重新摸一遍——这是合成监控的固有维护成本，不是实现缺陷。
