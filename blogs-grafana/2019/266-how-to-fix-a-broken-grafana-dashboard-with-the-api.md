# 如何用 API 修复一个坏掉的 Grafana 仪表盘

> 原文标题：How to Fix a Broken Grafana Dashboard with the API
> 原文链接：https://grafana.com/blog/how-to-fix-a-broken-grafana-dashboard-with-the-api/
> 发布日期：2019-09-24

---

## 核心要点

- 触发场景极罕见但真实：一个自引用变量（query 里引用 `${broken}`，而这个变量自身就是 `broken`）会让仪表盘加载时无限等待，UI 完全不可用。
- 一旦卡在这个状态，界面上没有任何入口能删掉那个变量——这正是必须绕到 API 的原因。
- 方案一：`GET /api/dashboards/uid/<uid>` 导出整个 dashboard JSON，用 `jq .dashboard` 存盘，删掉坏掉的 templating 项以及 `uid`/`name`/`version`，再走 Dashboard → Manage → Import 导入为新仪表盘。
- 方案二（更省事）：拿到 `dashboard.id` 后 `GET /api/dashboards/id/<id>/versions` 列出历史，再 `POST /api/dashboards/id/<id>/restore` 带 `{"version":N}` 回滚到出问题之前。
- 版本列表里真正表示「第几版」的字段是 `parentVersion`，不是 `version`；直接拿 `version` 去 restore 会回滚到错误的位置。
- 恢复路径之外，这套 API 还能用来跨实例复制仪表盘、导出使用情况元数据。

## 导读

这篇文章解决一个很具体的死锁：你把仪表盘改坏了，而坏法恰好让它加载不出来，于是「进去删掉坏东西」这条路被自己堵死了。作者给出两条逃生通道，一条是导出 JSON、手工摘掉坏变量再导入，另一条是利用 Grafana 内置的版本历史直接回滚。前者的坑在于必须清理 `uid`/`version` 等字段否则导入会覆盖或冲突，后者的坑在于版本号字段命名有歧义。读完你能拿到一组可直接粘贴的 `curl + jq` 命令，以及一个更重要的习惯：动手改结构之前先确认版本历史是干净的。

---

最近我们遇到一个问题：某个客户的仪表盘坏到加载时就卡住。这种问题非常罕见，这次的具体情形是客户创建了[一个引用了自己的变量](https://github.com/grafana/grafana/issues/18105)。仪表盘一旦这样坏掉，就没有任何界面能让你进去把那个变量删掉。这篇文章讲的不是它是怎么坏的，而是我们怎么把错误解决掉的。

那么，一个人怎么把花了好几个小时才调得*刚刚好*的仪表盘救回来？我们来看几种脱离这个窘境的不同办法。

## 问题

先创建一个带可用变量的简单仪表盘。

我还对这个仪表盘做了几处编辑，这样就能看到版本管理是怎么工作的。后面再细说。

现在我们通过添加一个自引用变量把这个仪表盘弄坏。

现在加载这个仪表盘，我们只看到这个界面，上面转着一条 "Services" 错误信息。

## 方案一：使用 API

要修好它，我们首先得用 API。这里所有命令都在普通的 Linux 终端里运行，使用 BASH 以及 CURL、JQ 命令。第一件要做的事是创建一个 API key 来和 API 交互。在 [Grafana](https://grafana.com/grafana?pg=how-to-fix-a-broken-grafana-dashboard-with-the-api&plcmt=in-text) 里导航到 Configuration -> API Key。

点 "Add API Key"，创建一个 Admin 级别的 key。运行它给出的 **curl** 命令确认一切正常。如果你把输出通过 jq 处理，应该能看到详细描述该仪表盘的 JSON。

```
~> curl -H "Authorization: Bearer eyabcdevfgabcdefghabcdevfgabcdefghabcdevfgabcdefghabcdevfgabcdefghabcdevfgabcdefghabcdevfgabcdefgh0==" http://cat-g1.local:3000/api/dashboards/home  |jq
{
  "meta": {
    "isHome": true,
    "canSave": false,
    "canEdit": true,
    "canAdmin": false,
    "canStar": false,
    "slug": "",
    "url": "",
    "expires": "0001-01-01T00:00:00Z",
    "created": "0001-01-01T00:00:00Z",
[snip]
    "timezone": "browser",
    "title": "Home",
    "version": 0
  }
}
```

我们来拆解这条 curl 命令：

1. authorization 头里必需的前导部分
2. 你刚生成的 API key（显然这里已经做过混淆处理）
3. 我的测试 Grafana 服务器的 URL
4. API 调用的 URL。这些都有[文档](https://grafana.com/docs/http_api/?pg=how-to-fix-a-broken-grafana-dashboard-with-the-api&plcmt=in-text)
5. 传给该 API 调用的参数
6. 把输出通过 jq 处理，这样就能拿到彩色格式化等等

如果你要从命令行做大量 API 调用，写一个小 shell 脚本来跑 CURL 可能会很有用。

这条命令的输出实际上就是描述你 home 仪表盘的 JSON，所以我们离想要的东西已经很近了。

我们真正想调的是 `/api/dashboards/uid/[hash]`，其中 `[hash]` 是你要加载的仪表盘在 URL 里看到的唯一 ID。所以，用 jq 拆解这个 JSON，我们很容易就能看出问题在哪。

```
~> curl -s -H "Authorization: Bearer ey...X0=" http://cat-g1.local:3000/api/dashboards/uid/zwXQsOdZz  |jq .dashboard.templating
{
  "list": [
    {
    "allValue": null,
    "current": {
        "tags": [],
        "text": "All",
        "value": [
        "$__all"
        ]
    },
    "datasource": "Prometheus",
    "definition": "label_values(node_load1,job)",
    "hide": 0,
    "includeAll": false,
    "label": null,
    "multi": false,
    "name": "node",
    "options": [],
    "query": "label_values(node_load1,job)",
    "refresh": 1,
    "regex": "",
    "skipUrlSync": false,
    "sort": 0,
    "tagValuesQuery": "",
    "tags": [],
    "tagsQuery": "",
    "type": "query",
    "useTags": false
    },
    {
    "allValue": null,
    "current": {
        "isNone": true,
        "text": "None",
        "value": ""
    },
    "datasource": "-- Grafana --",
    "definition": "SELECT ${broken:csv}",
    "hide": 0,
    "includeAll": false,
    "label": null,
    "multi": false,
    "name": "broken",
    "options": [],
    "query": "SELECT ${broken:csv}",
    "refresh": 1,
    "regex": "",
    "skipUrlSync": false,
    "sort": 0,
    "tagValuesQuery": "",
    "tags": [],
    "tagsQuery": "",
    "type": "query",
    "useTags": false
    }
  ]
}
```

有了它，我们就可以把整个 dashboard 段 dump 到文件里，编辑这个文件删掉坏掉的变量，然后把它作为新仪表盘导入。

```
~> curl -s -H "Authorization: Bearer ey...X0=" http://cat-g1.local:3000/api/dashboards/uid/zwXQsOdZz  |jq .dashboard > broken.json
```

编辑 `broken.json`，删掉以下几部分：\* 坏掉的 template 段 \* UUID、name 和 version。

确保它仍然是合法的 JSON（比如不要有尾随逗号）。

在 Grafana 里导航到 Dashboards-> Manage-> Import，把你的 broken 文件内容粘贴到那里的文本框，点 "Load"。如果你的 JSON 合法，你应该能拿回原来的仪表盘，只是少了那个坏变量。

![仪表盘卡死后 UI 已无入口可走，只能从外部用 API 把 dashboard JSON 取出来：改完再导入会生成一个新仪表盘，而基于 id 的 restore 则是在原地回滚到历史版本。](/images/posts/grafana/266-how-to-fix-a-broken-grafana-dashboard-with-the-api/01-compare.svg)

## 方案二：使用版本管理

也可以用内置的仪表盘版本管理来修这个问题。

取出你坏掉的仪表盘的 ID。

```
~> curl -s -H "Authorization: Bearer ey...X0=" http://cat-g1.local:3000/api/dashboards/uid/zwXQsOdZz  |jq .dashboard.id
4
```

取出这个坏仪表盘的版本列表。

```
~> curl -s -H "Authorization: ey...X0=" http://cat-g1.local:3000/api/dashboards/id/4/versions|jq
[
    {
    "id": 56,
    "dashboardId": 4,
    "parentVersion": 7,
    "restoredFrom": 0,
    "version": 8,
    "created": "2019-08-14T14:05:45+01:00",
    "createdBy": "admin",
    "message": "broken"
  },
[snip]  {
    "id": 49,
    "dashboardId": 4,
    "parentVersion": 0,
    "restoredFrom": 0,
    "version": 1,
    "created": "2019-08-14T12:52:22+01:00",
    "createdBy": "admin",
    "message": "Initial save"
  }
]
```

这里你能看到这个仪表盘版本的全部历史。如果你想看某个具体版本的 JSON，那就去看吧。仪表盘版本 ID 实际上是叫 `parentVersion`。

```
~> curl -s -H "Authorization: Bearer ey...X0=" http://cat-g1.local:3000/api/dashboards/id/4/versions/8 |jq
  "id": 56,
  "dashboardId": 4,
  "parentVersion": 7,
  "restoredFrom": 0,
  "version": 8,
  "created": "2019-08-14T14:05:45+01:00",
[snip]
   "uid": "zwXQsOdZz",
    "version": 8
  },
  "createdBy": "admin"
}
```

我们可以看两个仪表盘版本之间的差异，但输出是设计给前端消费的，所以帮助不大。

不过，我们可以让后端把它恢复成我们弄坏之前的那个版本。

```
~> curl -s -H "Content-Type: application/json" -H  "Authorization: Bearer ey...X0=" http://cat-g1.local:3000/api/dashboards/id/4/restore -d '{"version":7}'
{"id":4,"slug":"cpu_test_query","status":"success","uid":"zwXQsOdZz","url":"/d/zwXQsOdZz/cpu_test_query","version":10}
```

> 💡 **译注**：为什么版本回滚这条路的坑在于字段名？因为 Go 的 `encoding/json` 是大小写不敏感但严格按字段名匹配的，而 Grafana 那段时间的版本结构体里同时存在 `version`（这条版本记录的序号）和 `parentVersion`（它基于的仪表盘版本号），两者并不总是相等——恢复过一次之后就会分叉。`/restore` 接口吃的是**仪表盘版本号**，所以照着 `version` 字段填，表面上成功了，实际落到的可能是另一个版本。判断依据是：`message` 为 "broken" 的那条记录的 `parentVersion`，才是你要回滚到的目标。

## 结论

用 API 并不只是"想自动化一切的开发者型玩家"的专属。除了在泥坑里把自己挖出来时很有用，熟悉一下怎么和 API 交互还能帮你发现管理和操作 Grafana 系统的新方式——从把一个系统里的仪表盘复制到另一个系统，到生成关于你 Grafana 使用情况的元数据。

## 总结

- 这类事故的本质是「配置能让自身界面失效」：仪表盘 JSON 是数据，加载它的 UI 依赖它有效，所以坏数据会把唯一的修复入口一起吃掉，必须留一条外部通道（API）。
- 方案一改动的是内容、方案二改动的是指针：导出再导入会生成新仪表盘（历史丢失），restore 则在原地把版本号往前推（新产生一条记录），按需选择。
- 导入前务必清掉 `uid`、`id`、`version`，否则要么与原有对象冲突，要么被当成覆盖写入——这一步比删掉坏变量更容易被忽略。
- `parentVersion` 才是 `/restore` 要的版本号，`version` 只是记录序号，两者在回滚过一次后会分叉。
- 预防比修复便宜：改结构前先确认版本历史与 `message` 标注可用，等于给自己预留了第二条逃生通道。

