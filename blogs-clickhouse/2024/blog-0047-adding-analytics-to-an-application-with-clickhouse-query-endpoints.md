# 用 ClickHouse Cloud Query Endpoints 在 10 分钟内给应用加上分析功能

> 原文标题：Adding Analytics to an Application in under 10 minutes with ClickHouse Cloud Query Endpoints
> 原文链接：https://clickhouse.com/blog/adding-analytics-to-an-application-with-clickhouse-query-endpoints
> 发布日期：2024-09-24
> 原文作者：Dale McDiarmid

---

## 核心要点

- ClickHouse Cloud 的 **API endpoints**（beta 期发布）把任意 SQL 查询变成一个带参数的 HTTP 端点，参数由 SQL 里的 `{name:Type}` 自动检测成 POST 字段。
- 它真正解决的是**关注点分离**：改查询不必改代码、不必重新部署，也不需要让别的团队直接连库写 SQL。
- 演示用的是 ClickPy（PyPI 下载统计看板），叠加 GitHub events 数据集（2024 年 6 月时约 **77.5 亿**条事件、每小时更新）来补上 star / issue / PR / watch 四个指标。
- 端点侧用 `Share -> API Endpoint` 创建，配一个只读角色、按 IP 计量的 quota，以及 CORS 允许域名列表。
- 用 `curl` 一次 `POST` 就能取数，返回格式由 URL 里的 `format` 参数决定，可选 ClickHouse 支持的 **70 多种**输出格式。
- 端点里用 `repo_id` 而不是仓库名做过滤键，因为仓库名会变；官方反复强调：浏览器侧暴露凭据要谨慎，至少限死只读角色 + quota + CORS。

## 导读

这篇文章讲一个很具体的工程问题：分析型 SQL 散落在应用代码里，改一句查询就得改代码、重新部署，还得把数据库凭据发给不拥有这张表的团队。ClickHouse Cloud 的 Query Endpoint 把 SQL 挪到服务端托管，前端只传参数。作者用 ClickPy 加 GitHub 统计功能做示范，从建表、写查询、点几下生成端点，到 `curl` 验证和 React 组件接线，全流程在 10 分钟内。读完你既知道这套机制怎么用，也知道它在生产里必须配哪三样保护措施。

## 简介

ClickHouse 的开发节奏常让新来者惊喜，我们的 [launch week](https://clickhouse.com/launch-week/may-2024) 宣布了一批让 ClickHouse 比以前更易用的功能。作为一个喜欢在 ClickHouse 之上构建分析应用的人，其中一项新功能——[API endpoints](https://clickhouse.com/docs/en/get-started/query-endpoints)——尤其吸引我。实际试过之后我发现，很多演示代码现在可以显著简化，同时新功能的开发也变快了。

> API endpoints 在 beta 期发布，它允许你暴露一个安全的 HTTP 端点，该端点接收参数，并用参数填充并执行一条预定义的 SQL 查询。

API endpoints 不只是让接口变简单——它们带来了[关注点分离](https://en.wikipedia.org/wiki/Separation_of_concerns)。除了让更新应用查询变得更容易（不必修改代码或重新部署），它还让团队可以轻松地对外提供分析能力，而不需要写 SQL，也不需要直接与由其他团队拥有的 ClickHouse 数据库交互。

为了演示这一点，我们更新了一个演示应用 [ClickPy](https://clickpy.clickhouse.com/)，在几分钟内加上了新的 GitHub 分析。我们希望这里的经验能用到你自己的 ClickHouse 应用上，让加新功能显著更容易。

配合这篇博客，我们还提供了一本小 cookbook，其中包含本文所加可视化的独立代码。

{{< figure src="/images/posts/clickhouse/blog-0047-adding-analytics-to-an-application-with-clickhouse-query-endpoints/01-flow.svg" caption="Query Endpoint 的位置：前端只带参数发起 HTTP 调用，SQL、角色、配额与 CORS 都留在 ClickHouse Cloud 一侧，因此改查询不用重新部署应用。" >}}

## ClickPy 是什么？

今年早些时候，我们宣布了 [ClickPy](https://clickpy.clickhouse.com/)——一个简单的实时看板，让用户查看 Python 包的下载统计。这个应用由 PyPI 数据驱动，**每一次** Python 包下载都对应一行！每次你运行 `pip install`，我们就往 ClickHouse 里写一行。

![clickpy.png](https://cms.clickhouse-dev.com:1337/uploads/clickpy_04b1db8a52.png)

> 这个数据集现在已经[超过一万亿行](https://clickhouse.com/blog/clickhouse-1-trillion-row-challenge)，每天新增约 12 亿行，是「用 ClickHouse 做大数据的分析」这件事的完美范例。

应用本身很简单，基于 React、NextJs 和 [Apache ECharts](https://echarts.apache.org/en/index.html)。真正的秘密武器——正如我们在[开源仓库](https://github.com/ClickHouse/clickpy)里记录的——是用 ClickHouse 物化视图在写入时就计算聚合值，从而保证查询以毫秒级响应，用户获得流畅顺手的体验。

原文此处嵌入了一段 YouTube 演示视频：[ClickPy 演示](https://www.youtube.com/watch?v=QUigKP7iy7Y)。

## 加一个新的数据集

许多 Python 包是开源的，因此往往有自己的 GitHub 仓库。PyPi 数据通过 `projects` 表里的 `homepage` 和 `project_urls` 列捕获了这一点——例如官方 ClickHouse Python 客户端 `clickhouse-connect`，以及 `boto3` 库。

```sql
SELECT
	name,
	argMax(home_page, upload_time) AS home_page,
	argMax(project_urls, upload_time) AS project_urls
FROM pypi.projects
WHERE name IN ('clickhouse-connect', 'boto3')
GROUP BY name
FORMAT Vertical

Row 1:
──────
name:     	boto3
home_page:	https://github.com/boto/boto3
project_urls: ['Documentation, https://boto3.amazonaws.com/v1/documentation/api/latest/index.html','Source, https://github.com/boto/boto3']

Row 2:
──────
name:     	clickhouse-connect
home_page:	https://github.com/ClickHouse/clickhouse-connect
project_urls: []

2 rows in set. Elapsed: 0.018 sec. Processed 27.48 thousand rows, 2.94 MB (1.57 million rows/s., 167.52 MB/s.)
Peak memory usage: 26.51 MiB.
```

用户常用来试验 ClickHouse 的另一个热门数据集是 [GitHub events](https://docs.github.com/en/rest/activity/events?apiVersion=2022-11-28)。它捕获 GitHub 上每一次 star、issue、pull request、comment 和 fork 事件，截至 2024 年 6 月约有 **77.5 亿**条事件。它由 GitHub 提供并每小时更新，看起来正好和我们的 PyPi 数据集互补。

```sql
CREATE TABLE github.github_events
(
	`file_time` DateTime,
	`event_type` Enum8('CommitCommentEvent' = 1, 'CreateEvent' = 2, 'DeleteEvent' = 3, 'ForkEvent' = 4, 'GollumEvent' = 5, 'IssueCommentEvent' = 6, 'IssuesEvent' = 7, 'MemberEvent' = 8, 'PublicEvent' = 9, 'PullRequestEvent' = 10, 'PullRequestReviewCommentEvent' = 11, 'PushEvent' = 12, 'ReleaseEvent' = 13, 'SponsorshipEvent' = 14, 'WatchEvent' = 15, 'GistEvent' = 16, 'FollowEvent' = 17, 'DownloadEvent' = 18, 'PullRequestReviewEvent' = 19, 'ForkApplyEvent' = 20, 'Event' = 21, 'TeamAddEvent' = 22),
	`actor_login` LowCardinality(String),
	`repo_name` LowCardinality(String),
	`repo_id` LowCardinality(String),
	`created_at` DateTime,
	`updated_at` DateTime,
	`action` Enum8('none' = 0, 'created' = 1, 'added' = 2, 'edited' = 3, 'deleted' = 4, 'opened' = 5, 'closed' = 6, 'reopened' = 7, 'assigned' = 8, 'unassigned' = 9, 'labeled' = 10, 'unlabeled' = 11, 'review_requested' = 12, 'review_request_removed' = 13, 'synchronize' = 14, 'started' = 15, 'published' = 16, 'update' = 17, 'create' = 18, 'fork' = 19, 'merged' = 20),
	`number` UInt32,
	… // columns omitted for brevity
)
ENGINE = MergeTree
ORDER BY (repo_id, event_type, created_at)
```

完整 schema，以及这个数据集的加载方法和一些示例查询，可以在[这里](https://ghe.clickhouse.tech/)找到。我们用一个[简单脚本](https://pastila.nl/?00ab4c18/d0acecfb9cbf62b51afb3afcd342f428#wgzLmxVIj2YhwmT1uguvsQ==)每小时执行一次，把 GitHub 新发布的事件加载进来。我们的脚本与文档中的说明不同之处在于，它还额外抽取了 `repo.id`，因为我们要计算的统计需要它。我们的 schema 也修改了 `ORDER BY` 键，把 `repo_name` 放在第一位，因为 ClickPy 会强制用它做过滤。

这里的目的一开始就很明确：如果用户正在查看的包托管在 GitHub 上，就在 ClickPy 主分析页上加一些简单指标。更具体地说，是 star、watch、issue 和 PR 的数量。

![simple_stats.png](https://cms.clickhouse-dev.com:1337/uploads/simple_stats_71a61046f4.png)

目前我们先保持简单。我们计划用这些数据进一步丰富 ClickPy，加入更有吸引力的可视化。敬请期待。

## 更干净的做法

此前 ClickPy 里每个可视化都由一条 SQL 查询驱动。大多数可视化的函数长得像下面这样：

```javascript
export async function getDownloadsOverTime({package_name, version, period, min_date, max_date, country_code, type}) {
	const columns = ['project', 'date']
	if (version) {  columns.push('version') }
	if (country_code) { columns.push('country_code') }
	if (type) { columns.push('type')}
	const table = findOptimalTable(columns)
	return query('getDownloadsOverTime',
       `SELECT
    	  toStartOf${period}(date)::Date32 AS x,
    	  sum(count) AS y
	FROM ${PYPI_DATABASE}.${table}
	WHERE (date >= {min_date:String}::Date32) AND (date < {max_date:String}::Date32) AND (project = {package_name:String})
	AND ${version ? `version={version:String}`: '1=1'} AND ${country_code ? `country_code={country_code:String}`: '1=1'} AND ${type ? `type={type:String}`: '1=1'} GROUP BY x
	ORDER BY x ASC`,
       {
    	  package_name: package_name,
    	  version: version,
    	  min_date: min_date,
    	  max_date: max_date,
    	  country_code: country_code,
    	  type: type,
	})
}
```

上面这段驱动「每日下载量」折线图，在服务端执行。它看起来有点乱，而且导致[需要维护的查询文件越来越大](https://github.com/ClickHouse/clickpy/blob/30ca7806174dfcc2f902f9f439bb44a086b01bb0/src/utils/clickhouse.js#L134)。

理想情况下，这应该只是一次只带参数的简单 HTTP 调用，把所有 SQL 逻辑集中到一个独立的 API 层去维护。

## 引入 API endpoints

在 ClickHouse Cloud 里，任何 SQL 查询都能通过几次简单点击变成 API 端点，SQL 参数会被自动检测并转成 POST 参数。

假设我们所有统计都封装在一个端点里。计算 star、issue、watch 和 PR 数量的查询是：

```javascript
SET param_min_date = '2011-01-01'
SET param_max_date = '2024-06-06'
SET param_project_name = 'clickhouse-connect'

WITH
   (
    	SELECT regexpExtract(arrayFilter(l -> (l LIKE '%https://github.com/%'), arrayConcat(project_urls, [home_page]))[1], '.*https://github.com/(.*)')
    	FROM pypi.projects
    	WHERE name = {package_name:String} AND length(arrayFilter(l -> (l LIKE '%https://github.com/%'), arrayConcat(project_urls, [home_page]))) >= 1
    	ORDER BY upload_time DESC
    	LIMIT 1
   ) AS repo,
   id AS (
   	SELECT repo_id
   	FROM github.github_events
   	WHERE (repo_name = repo) LIMIT 1
   )
SELECT
   uniqExactIf(actor_login, (event_type = 'WatchEvent') AND (action = 'started')) AS stars,
   uniqExactIf(number, event_type = 'IssuesEvent') AS issues,
   uniqExactIf(actor_login, event_type = 'ForkEvent') AS forks,
   uniqExactIf(number, event_type = 'PullRequestEvent') AS prs
FROM github.github_events
WHERE (repo_id IN id) AND (created_at > {min_date:Date32}) AND (created_at <= {max_date:Date32})
```

上面这段接受 3 个参数，对应界面上的筛选器：感兴趣的仓库名（字符串），以及日期范围的最小值与最大值。第一个 CTE 判断 `homepage` 或 `project_urls` 里是否有以 `https://github.com` 开头的链接，从而判断该项目是否有关联的 GitHub 仓库。然后从 GitHub 项目路径构造出仓库名，并用它确定仓库 id。

使用仓库 id 对后续查询很重要，因为仓库名可能变化。我们的统计从主表 `github.github_events` 计算，使用条件聚合。

在 [ClickHouse Cloud](https://clickhouse.com/cloud) 里，这些参数会被自动检测，并以文本框形式提供给用户填写：

![query_in_cloud.png](https://cms.clickhouse-dev.com:1337/uploads/query_in_cloud_db9e275838.png)

要把这条查询变成一个端点，我们只需点击 `Share -> API Endpoint`，给它起个名字保存，并创建一个带「Query Endpoints」权限的 API token。务必确保该端点使用只读角色：

[![create_api_endpoint](https://cms.clickhouse-dev.com:1337/uploads/create_api_endpoint_0d3994f6fc.gif)](https://cms.clickhouse-dev.com:1337/uploads/create_api_endpoint_0d3994f6fc.gif)

> 注意我们如何把「Play role」与端点关联。这个角色确保该端点只能用于在所需表上响应查询，同时施加按[IP 地址计量](https://clickhouse.com/docs/en/operations/quotas)的配额，从而限制单个用户能发起的请求数。对于希望从浏览器调用端点的用户，还可以配置带允许域名列表的 CORS 头。默认的「Read only」角色提供了更简单的上手方式。

这样我们就得到了一个 HTTP 端点，现在可以用 curl 执行它，响应以 JSON 返回：

```bash
curl -H "Content-Type: application/json" -X 'POST' -s --user '<key_id>:<key_secret>' 'https://console-api.clickhouse.cloud/.api/query-endpoints/9001b12a-88d0-4b14-acc3-37cc28d7e5f4/run?format=JSONEachRow' --data-raw '{"queryVariables":{"project_name":"boto3","min_date":"2011-01-01","max_date":"2024-06-06"}}'

{"stars":"47739","issues":"3009","forks":"11550","prs":"1657"}
```

眼尖的读者会注意到我们传了 URL 参数 `"format":"JSONEachRow"` 来控制输出格式。用户可以在这里指定 ClickHouse 支持的[70 多种输出格式](https://clickhouse.com/docs/en/interfaces/formats#jsoneachrow)中的任意一种。例如，用 `CSVWithNames`：

```bash
curl -H "Content-Type: application/json" -X 'POST' -s --user '<key_id>:<key_secret>' 'https://console-api.clickhouse.cloud/.api/query-endpoints/9001b12a-88d0-4b14-acc3-37cc28d7e5f4/run?format=CSVWithNames' --data-raw '{"queryVariables":{"project_name":"boto3","min_date":"2011-01-01","max_date":"2024-06-06"}}'

"stars","issues","forks","prs"
47739,3009,11550,1657
```

> 💡 **译注**：这里值得停下来想一下「端点」到底省掉了什么。传统做法里，SQL 字符串和业务参数必须在同一处拼装，于是应用既要懂 schema，又要持有数据库凭据，改一个过滤条件就触发一次发布。端点把 SQL 变成服务端的**配置**：参数名由 `{name:Type}` 声明，端点自己带上角色和 quota，应用侧只剩「发参数、收结果」。代价是这条 SQL 需要单独维护和测试，且端点语义偏向固定的分析查询——需要复杂动态拼 SQL 的场景，它并不能替代真正的 API 层。

## 拼装起来

到此我们只剩两件事：构建可视化，以及把上面的 API 端点接进去。

组件的 React 代码相当简单，最相关的片段如下。更好奇的读者可以在[这里](https://github.com/ClickHouse/clickpy/blob/main/src/components/GithubStats.jsx)找到完整代码。

```javascript
// main panel containing stats
export default async function GithubStats({ repo_name, min_date, max_date }) {
  const stats = await getGithubStats(repo_name, min_date, max_date);
  return stats.length > 0 ? (
   <div className="flex h-full gap-4 flex-row flex-wrap xl:flex-nowrap">
    <div className="flex gap-4 w-full sm:flex-row flex-col">
      <SimpleStat value={stats[0]} subtitle={"# Github stars"} logo={"/stars.svg"} />
      <SimpleStat value={stats[1]} subtitle={"# Pull requests"} logo={"/prs.svg"} />
    </div>
    <div className="flex gap-4 w-full sm:flex-row flex-col">
      <SimpleStat value={stats[2]} subtitle={"# Issues"} logo={"/issues.svg"}/>
      <SimpleStat value={stats[3]} subtitle={"# Forks"} logo={"/fork.svg"} />
    </div>
   </div>
  ) : null;
}

// a single state component
export default function SimpleStat({ value, subtitle, logo }) {
 return (
   <div className="min-w-[250px] rounded-lg bg-slate-850 flex gap-4 p-4 h-24  w-full min-w-72 border border-slate-700">
     <div className="items-center flex grow">
       <Image
         width={16}
         height={16}
         className="h-16 w-16 min-w-16 min-h-16 bg-neutral-850 rounded-lg"
         src={logo}
         alt={subtitle}
      />
       <div className="ml-2 mr-4">
         <p className="text-xl mr-2 font-bold">{value}</p>
         <p className="text-slate-200">{subtitle}</p>
       </div>
     </div>
   </div>
 );
}
```

这段代码调用 `getGithubStats`，后者再调用通用函数 `runAPIEndpoint`，把端点和参数传进去：

```javascript
export async function runAPIEndpoint(endpoint, params) {
	const data = {
    	queryVariables: params,
    	format: 'JSONEachRow'
  	};
  	const response = await fetch(endpoint, {
    	method: 'POST',
    	headers: {
      	'Content-Type': 'application/json',
      	'Authorization': `Basic ${btoa(`${process.env.API_KEY_ID}:${process.env.API_KEY_SECRET}`)}`
    	},
    	body: JSON.stringify(data)
  	})
  	return response.json()
}

export async function getGithubStats(package_name, min_date, max_date) {
	return runAPIEndpoint(process.env.GITHUB_STATS_API, {
    	  package_name: package_name,
    	  min_date: min_date,
    	  max_date: max_date
	})
}
```

这样就成了！

![clickpy_with_new_stats.png](https://cms.clickhouse-dev.com:1337/uploads/clickpy_with_new_stats_0ef111ed47.png)

## 一个完整示例

虽然 ClickPy 的源码在 Github 上可以拿到，但用户可能想用更简单的例子做试验。为此我们准备了一个精简版应用，用户可以输入一个 Python 包名，然后渲染出 Github 统计。为了同时渲染包的若干信息与 Github 统计，我们的查询会从 `projects` 表返回若干列：

```sql
SET param_package_name='boto3'

WITH
  (
        SELECT version
        FROM pypi.projects
        WHERE name = {package_name:String}
        ORDER BY arrayMap(x -> toUInt8OrDefault(x, 0), splitByChar('.', version)) DESC
        LIMIT 1
  ) AS max_version,
  project_details AS (
     SELECT
        name,
        max_version,
        summary,
        author,
        author_email,
        license,
        home_page,
        trim(TRAILING '/' FROM regexpExtract(arrayFilter(l -> (l LIKE '%https://github.com/%'), arrayConcat(project_urls, [home_page]))[1], '.*https://github.com/(.*)')) AS github
     FROM pypi.projects
     WHERE (name = {package_name:String})
     ORDER BY upload_time DESC
     LIMIT 1
  ),
  id AS (
      SELECT repo_id
      FROM github.repo_name_to_id
      WHERE repo_name IN (SELECT github FROM project_details) LIMIT 1
  ),
  stats AS (
     SELECT
        uniqExactIf(actor_login, (event_type = 'WatchEvent') AND (action = 'started')) AS stars,
        uniqExactIf(number, event_type = 'IssuesEvent') AS issues,
        uniqExactIf(actor_login, event_type = 'ForkEvent') AS forks,
        uniqExactIf(number, event_type = 'PullRequestEvent') AS prs
     FROM github.github_events_v2
     WHERE (repo_id IN id)
  )
 SELECT * FROM project_details, stats FORMAT Vertical

Row 1:
──────
name:     	requests
max_version:  2.32.3
summary:  	Python HTTP for Humans.
author:   	Kenneth Reitz
author_email: me@kennethreitz.org
license:  	Apache-2.0
home_page:	https://requests.readthedocs.io
github:   	psf/requests
stars:    	22032
issues:   	1733
forks:    	5150
prs:      	1026

1 row in set. Elapsed: 0.472 sec. Processed 195.71 million rows, 394.59 MB (414.49 million rows/s., 835.71 MB/s.)
Peak memory usage: 723.12 MiB.
```

这样我们就能渲染出几个很简单的统计：

![requests_example.png](https://cms.clickhouse-dev.com:1337/uploads/requests_example_ce3034134a.png)

```bash
curl -H "Content-Type: application/json" -X 'POST' -s --user 'MdhWYPEpXaqiwGMjbXWT:4b1dKbabyQTvuKUWOnI08oXVbUD4tkaxKKjEwz7ORG' 'https://console-api.clickhouse.cloud/.api/query-endpoints/297797b1-c5b0-4741-9f5b-3d6456a9860d/run?format=JSONEachRow' --data-raw '{"queryVariables":{"package_name":"requests"}}'
```

这个应用的源码可以在[这里](https://github.com/ClickHouse/gitstats_demo)找到。

## 推荐用法

上面的例子把端点调用放在服务端执行，是为了让示例保持简单。用户确实可以把 API 凭据安全地暴露到客户端，但这需要谨慎操作。具体来说：

1. 确保端点使用的 API token 只被赋予「Query Endpoint」权限，避免泄露拥有更大权限（例如可以创建服务）的凭据。
2. 至少确保赋予了只读角色。如果端点用于内部项目，这可能就够了。对于外部项目，我们建议创建一个专用角色，并像前面例子那样[确保配置了配额](https://clickhouse.com/docs/en/operations/quotas)。这些配额可以按 IP 计量，从而让管理员限制单个用户单位时间内的查询数——本质上就是限流。例如我们演示应用的公开端点使用 `endpoint_role` 和如下 quota：

```sql
CREATE QUOTA endpoint_quota KEYED BY ip_address FOR INTERVAL 1 hour MAX queries = 100, result_rows = 1, read_rows = 3000000000000, execution_time = 6000 TO endpoint_role*
```

带完整权限的角色示例可以在[这里](https://pastila.nl/?002ccf51/917e9d67da452079cd08e9e8b65afe5f#ojEQ0evgldNjSzkT8jk9ZA==)找到。

3. 创建端点时配置 CORS 的「Allowed Domains」，把它限制在托管你应用的域名上。

## 结论

虽然我们是拿一个已有应用来演示端点，并在几分钟内加上了新功能，但用户也可以用同样的特性快速做原型、构建自己的应用。我们还提供了一个简单示例，让用户可以照着把 GitHub 统计可视化重建成一个应用。

## 总结

- **端点解决的是「SQL 住在哪里」**：把查询从应用代码搬到服务端托管，参数变成 `POST` 字段，改过滤条件不需要重新部署。
- **参数是声明式的**：SQL 里写 `{package_name:String}`、`{min_date:Date32}`，Cloud 自动识别并在界面上生成输入框，不需要自己解析请求体。
- **安全靠三件套而不是自觉**：专用 API token（只给 Query Endpoint 权限）+ 只读或专用角色 + 按 IP 计量的 quota，外部项目还应配置 CORS 允许域名。
- **格式自由度很高**：`format` 参数可选 70 多种输出格式，前端要 JSON 还是 CSV 不用改端点。
- **容易踩的坑**：用仓库**名**做过滤键会因为改名而漏数，本文特意绕一层取 `repo_id`；把 key/secret 放进浏览器时要明白，quota 是最后一道闸门。
- 一句话概括：端点把「分析查询」从代码资产变成配置资产，省掉的是发布流程，换来的是必须单独维护的一份 SQL。
