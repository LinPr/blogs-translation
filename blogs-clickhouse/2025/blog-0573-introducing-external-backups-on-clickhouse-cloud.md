# 正式发布 ClickHouse Cloud 外部备份

> 原文标题：Introducing external backups on ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/introducing-external-backups-on-clickhouse-cloud
> 发布日期：2025-10-14
> 原文作者：Aashish Kohli & Garrett Thomas

---

## 核心要点

- ClickHouse Cloud 上线**外部备份**：把 service 的备份导出到你自己的云存储（AWS S3、GCP、Azure 均可），让你真正「持有」备份。
- 支持四种此前做不到的用法：无限期保留、搬到冷存储、跨区域存放做多区域保护、以及用掉自己的云额度。
- 只支持**同云厂商内跨区域**导出，跨云备份（如 AWS service → GCP bucket）暂不支持；跨区域会产生[数据传输费用](https://clickhouse.com/docs/cloud/manage/network-data-transfer)。
- 与内部默认备份的两处关键差异：外部备份**不被平台 lifecycle 管理**（不会被自动删除），且**全部为全量备份**（增量被禁用）。
- 因此外部备份**最高频率为每天一次**，且**删除责任完全落在用户身上**，需要自己用 bucket TTL 策略或脚本清理，否则会无限累积并产生存储成本。
- 恢复不走控制台一键还原，而是由 UI 生成一条模板化的 SQL 命令、由你自己在目标 service 上执行——好处是权限或路径配错时能直接从 ClickHouse 的报错里看到原因。

## 导读

这篇文章回答的是一个信任问题：当数据库是别人的 SaaS，用户凭什么把自己的数据交出去。ClickHouse 的答案是让备份可以「走出去」——导出到用户自己的 S3 bucket，从此平台既管不着也删不掉。代价随之而来：生命周期管理、增量链、备份频率、删除责任全部反转。文中给了完整的 AWS 落地步骤（IAM role 与 trust policy、权限策略、控制台配置、恢复流程），也明确解释了为什么这些取舍是刻意的——尤其是「全量而非增量」背后的安全考虑，以及为什么恢复要交回给用户执行。

---

作为一家 SaaS 数据库公司，我们非常清楚用户需要给予我们多少信任，因为数据损坏或丢失对一家企业可能是灾难性的。正因这份分量，我们完全理解用户为什么希望拥有并掌控自己的数据。因此，我们宣布**外部备份**。在这个功能里，用户可以把 ClickHouse Cloud service 的备份导出到自己的云存储。这使用户能够：

* 对自己的备份拥有完整主权。
* 无限期保留备份。
* 把备份迁移到冷存储。
* 把备份存放在不同区域，以支撑多区域数据保护策略。
* 用上自己手上可能已有的云额度。

本文中，我们将演示如何配置外部备份、如何把外部备份恢复到 ClickHouse Cloud、说明我们所做各项技术决策的理由，最后预告 ClickHouse Cloud 外部备份的下一步。该功能在 ClickHouse Cloud 支持的所有 CSP（AWS、GCP、Azure）上可用。只要目标区域与 ClickHouse Cloud service 在**同一云厂商**内，备份就可以导出到任意区域，也就是说跨云备份不受支持。导出到不同区域会产生[数据传输费用](https://clickhouse.com/docs/cloud/manage/network-data-transfer)。

本文聚焦 AWS，并假设你已经有可用于导出备份的 S3 bucket。


### 配置外部备份


#### 权限

第一步是创建角色与权限策略，让 ClickHouse service 有权限向外部 S3 bucket 写备份。


1. AWS 使用基于角色的认证，所以你需要创建一个 ClickHouse Cloud service 可以 assume 的 IAM role。之后我们再给这个 role 授予写入 bucket 的权限。


i. 在 ClickHouse Cloud service 的设置页面的 Network security information 下获取 ARN。它看起来类似这样：

![Image 1.png](https://cms.clickhouse-dev.com:1337/uploads/Image_1_ee15d840fc.png)

ii. 按下述内容创建 trust policy，把其中的 role ARN 替换为你自己的 service：

```
{
	"Version": "2012-10-17",
	"Statement": [
		{
			"Sid": "backup service",
			"Effect": "Allow",
			"Principal": {
				"AWS":  "arn:aws:iam::463754717262:role/CH-S3-bordeaux-ar-90-ue2-29-Role"
			},
			"Action": "sts:AssumeRole"
		},
	]
}
```


2. 我们还需要给这个 role 授予把备份导出到 S3 bucket 所需的权限。做法是为该 role 创建一条 permissions policy，JSON 内容类似下面这样，并把每一个 resource 字段都替换成你的 bucket ARN。

```
{
	"Version": "2012-10-17",
	"Statement": [
		{
			"Action": [
				"s3:GetBucketLocation",
				"s3:ListBucket"
			],
			"Resource": [
				"arn:aws:s3:::backup-bucket"
			],
			"Effect": "Allow"
		},
		{
			"Action": [
				"s3:Get*",
				"s3:List*",
				"s3:PutObject"
			],
			"Resource": [
				"arn:aws:s3:::backup-bucket/*"
			],
			"Effect": "Allow"
		},
		{
			"Action": [
				"s3:DeleteObject"
			],
			"Resource": [
                "arn:aws:s3:::backup-bucket/*/.lock"
             ],
			"Effect": "Allow"
		},
	]
}
```

到这里，ClickHouse Cloud service 已经可以 assume 这个新 role，并拥有全部必要权限。接下来只需要在 ClickHouse Cloud 里配置并启用外部备份。

{{< figure src="/images/posts/clickhouse/blog-0573-introducing-external-backups-on-clickhouse-cloud/01-flow.svg" caption="外部备份的写入路径：service 用 sts:AssumeRole 借用用户的 IAM role，再以 s3:PutObject 写入用户自己的 bucket——数据一旦落地，就脱离了 ClickHouse Cloud 的生命周期管理。" >}}

#### ClickHouse Cloud 配置

在 ClickHouse Cloud 控制台上，你需要配置外部 bucket。


1. 在 Settings 页面点击「Set up external backup」

![Image 2.png](https://cms.clickhouse-dev.com:1337/uploads/Image_2_75696b2c9e.png)

2. 在随后的页面里，填入你刚刚创建的 AWS IAM Role ARN 以及按下述格式书写的 S3 bucket URL

![Image 3...png](https://cms.clickhouse-dev.com:1337/uploads/Image_3_7c0b7df0fb.png)


就这些，第一次外部备份会在一小时内开始！

默认情况下，备份之后会每天执行一次（如[此处](https://clickhouse.com/docs/cloud/manage/backups/overview#default-backup-policy)所述）。不过为了提供更多控制，我们也支持[可配置](https://clickhouse.com/docs/cloud/manage/backups/configurable-backups)备份到你自己云账号的方式，以设定自定义时间表。你可以为导出到外部 bucket 的备份设置开始时间与频率（最高频率就是每天一次）。

到此为止，外部备份看起来可能和 ClickHouse Cloud 内部的默认备份相当相似。不过有两处重要区别，让外部备份与众不同：

第一处关键差异在生命周期管理。ClickHouse Cloud 的备份会被自动 lifecycle（即当定义好的 TTL 已过、且有足够数量的较新备份时被删除）；而外部备份一旦写入外部存储位置（例如 S3 bucket），就不再由 ClickHouse Cloud 管理。这个决定的原因是：

1. 备份写入外部存储之后，ClickHouse Cloud 无法确定它在哪（例如它可能被移到冷存储以节省成本），以及
2. 外部备份可以按你想要的任何时长、任何条件保存。自己管理备份的生命周期，才能最大程度自由地实现你想要的保留逻辑。

ClickHouse Cloud 不再管理备份生命周期，意味着这份责任完全落到你（用户）身上。如果备份没有被手工或程序化删除，它们会无限期存在下去，可能带来不必要的存储成本与杂乱。为应对这一点，我们鼓励用户自动化备份删除，例如使用 bucket TTL 策略（可以在一段设定时间后自动移除云存储中的对象），或者用自定义脚本。

第二处主要差异是**增量备份被禁用**，也就是说所有外部备份都是**全量备份**。这确实需要更多计算与存储，但更安全。增量备份依赖备份链中**所有先前的备份**。只要其中一个被删除或损坏，其后所有备份都将无法恢复。备份是抵御数据丢失与损坏的最后一道防线，所以我们决定稳妥行事，采用全量备份。不过代价是：全量备份完成时间更长，在大型 service 上常常要跑好几个小时。正因如此，允许的最高外部备份频率是**每天一次**。允许更频繁的全量备份可能导致备份进程并发，从而给系统造成压力。写入默认 bucket 的备份仍然使用增量备份，并按标准时间表继续。

{{< figure src="/images/posts/clickhouse/blog-0573-introducing-external-backups-on-clickhouse-cloud/02-compare.svg" caption="两种备份的取舍：默认备份由平台管生命周期、用增量链换频率；外部备份用「全量 + 每天一次」换恢复确定性与数据主权，运维责任一并转移给用户。" >}}

> 💡 **译注**：为什么「全量备份 + 平台不再管理生命周期」这两条必须绑在一起看？增量链的本质是「一份基准 + 一串差分」，它的正确性依赖链上每一环都还在、且完好；而外部存储的所有权交给用户后，用户完全可能为了省钱把中间某个备份搬去冷存储或删掉——ClickHouse 既不知道也拦不住。一旦链断了，后续所有增量都变成废数据，而这通常要到真正需要恢复的那一刻才会暴露。用全量换掉增量，等于把「恢复是否成功」从「取决于过去几个月没人动过那些文件」变成「只取决于这一个文件还在不在」。代价是 nightly 窗口变长、频率上限被压到每天一次，这是用运维成本换恢复确定性。

### 恢复备份

为了恢复备份，我们把备份命令做成模板，让你自己执行。

这种做法有以下好处：

* 恢复到原位置与新位置是同一套流程。例如，如果备份已经被移到另一个 bucket 做冷存储，你只需要在命令里改几个字符就行。
* 能把权限或备份位置配置错误反馈给用户。这些信息会通过 ClickHouse 的错误消息传达。例如，如果权限配置有误，他们可能会看到这样的错误消息：

![Image 3...png](https://cms.clickhouse-dev.com:1337/uploads/Image_3_7c0b7df0fb.png)


又或者路径不对时，他们可能看到这样的错误消息：

![image 4...png](https://cms.clickhouse-dev.com:1337/uploads/image_4_7f31632823.png)

这样一来，你就能立刻清楚错误因何而起、也知道如何补救，希望能减少修复时间，甚至免去升级工单。


#### 恢复流程


1. 新建一个用于恢复备份的 service。
2. 把新建 service 的 ARN（在 ClickHouse Cloud 控制台的 service 设置页获取）加入该 IAM role 的 trust policy——与上面「权限」一节里的第二步相同。这是必需的，以便新 service 能访问该 S3 bucket。
3. 在 UI 的备份列表上方点击「Access or restore a backup」链接，获取恢复该备份的 SQL 命令。命令看起来类似这样：

![image 5....png](https://cms.clickhouse-dev.com:1337/uploads/image_5_2c93eca274.png)


   你可以在下拉框中选择想要恢复的备份，从而拿到针对该备份的恢复命令。如果你已经把备份移到云存储中的其他位置，就需要自己定制这条命令。


4. 在新建的 service 的 SQL 控制台里执行恢复命令，以恢复该备份。


### 展望：跨云备份支持

我们很高兴地宣布，跨云备份能力已经在我们的路线图上。它将让你把运行在某家云厂商（例如 AWS）上的 ClickHouse Cloud service 备份到另一家厂商（例如 GCP 或 Azure）的存储上，从而开启多云数据保护策略，并释放不同云之间的潜在经济收益（例如更便宜的存储，或已有的云额度）。

如果你需要这项能力，我们很希望听到你的声音——请联系我们的支持团队，说明你的需求，帮助我们为这个功能的开发排优先级。


### 结语

外部备份是让 ClickHouse Cloud 用户对其数据拥有主权的重要一步。通过允许你把备份导出到自己的云存储，你对自己的备份保有控制权。你可以实现自定义保留策略、利用已有的云额度、使用冷存储来优化成本，并把备份存放在不同区域以增强安全性。

外部备份现已在 ClickHouse Cloud 支持的所有 CSP（AWS、GCP、Azure）上可用。我们鼓励你探索这个功能，利用它为你数据带来的更强控制力与灵活性。若有疑问或需要实施支持，请随时联系我们的支持团队！

## 总结

- **外部备份的核心是把所有权交回去**：备份写到用户自己的 bucket，可无限期保留、可搬冷存储、可跨区域、可用自己的云额度——这是对「数据信任」这类顾虑的直接回应。
- **代价一：生命周期没人管了**。平台不删除外部备份，因此必须自己用 bucket TTL 策略或脚本清理，否则备份会无限累积、账单悄悄上涨。
- **代价二：只有全量备份，最高每天一次**。全量的理由是增量链只要断一环，其后所有备份都不可恢复——备份是最后一道防线，不值得赌；频率上限则来自全量耗时长，避免备份进程并发压垮系统。
- **恢复设计成「平台给模板、用户来执行」**：同一套流程既能恢复到原位置也能恢复到新 bucket，而且 IAM 权限或路径配错时，ClickHouse 的报错能直接告诉你原因，省掉一轮工单往返。
- **适用边界**：只能导出到与 service 同厂商的区域，跨区域有流量费用，跨云仍在路线图上——如果你的多区域策略跨越厂商，现在还不能一步到位。
- **容易踩的坑**：恢复前记得把**新** service 的 ARN 加进同一个 IAM role 的 trust policy，否则新 service 根本读不到那个 bucket。
