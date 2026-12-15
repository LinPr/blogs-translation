# 用 ClickHouse Cloud 与 Terraform 做 CI/CD

> 原文标题：Using ClickHouse Cloud and Terraform for CI/CD
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-terraform-for-continuous-integration-and-continuous-delivery-deployment-ci-cd
> 发布日期：2023-07-13
> 原文作者：Dale McDiarmid

---

## 核心要点

- ClickHouse 上线了官方 **Terraform provider**（`ClickHouse/clickhouse`，文中版本 `0.0.2`），让 ClickHouse Cloud 服务的开通、销毁、配置变更都能用 HCL 声明式管理。
- 这篇是个实战案例：把 `clickhouse-go` 客户端测试从「一个所有 client 共用的常开生产服务」改成「每次测试运行自建一个 ephemeral 服务，跑完就销毁」。
- 旧架构的痛点有五个：单点故障、资源冲突、资源膨胀与测试复杂度、成本低效、可观测性复杂；其中最刚性的一条是「ClickHouse 不是为 1 万张表设计的」。
- 新流程在 GitHub Actions 里只需五个关键步骤：`hashicorp/setup-terraform` 装 CLI、`terraform init` 装 provider、`terraform apply` 建服务、从 `output` 取 host、最后 `if: always()` 执行 `terraform destroy`。
- 有一个容易被忽略的细节：开发层（development tier）服务只有两个节点，所以 `CLICKHOUSE_QUORUM_INSERT` 要从 3 降到 2，否则需要「数据在所有节点可见」的测试会失败。

## 导读

这篇文章回答的是「怎么给一个需要真实 ClickHouse 实例的测试套件做隔离和降本」，而它的答案恰好也是 Terraform 在 SaaS 场景里的典型用法：把「基础设施的申请与释放」变成测试代码的一部分。作者先补齐两个背景（Terraform 是什么、认证怎么配），再完整走一遍 provider 的声明与 `terraform apply` 的实际输出，最后把旧工作流和新工作流的 YAML 并排放出来，逐条解释每个 step 在做什么。读完你能直接照搬这套模式到自己的 CI 里——尤其是那几个不显眼但会咬人的点：secrets 怎么传、服务名怎么保证唯一、quorum 设置为什么必须跟着节点数改。

---

## 引言

在 ClickHouse，我们向往以 API 优先的方式开发 ClickHouse Cloud。用户在界面上能执行的每一个动作，也应该能通过脚本语言完成，从而可供其他系统利用。这意味着我们最近发布的 Cloud API 也是一个有契约的产品（通过 swagger），规定了它的行为方式，用户可以依赖这个契约。我们的既有用户非常期待这个 API 的发布，以解决自动开通与回收、定时扩缩容、灵活配置管理等需求；同时它也让我们得以开始集成工具链：从 Terraform 开始。

本文探讨我们新的 [Terraform provider](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs)，以及如何用它来满足一个常见需求：为那些需要针对 ClickHouse 实例做测试的系统提供 CI/CD。作为示例，我们看看如何把 go 客户端的测试从一个单体 ClickHouse Cloud 服务迁移出来，改用 Terraform 在测试期间临时开通一个 ephemeral 服务。这不仅让我们降低成本，还把测试在不同客户端、不同调用之间隔离开。我们希望别人也能从这个模式中受益，为他们的测试基础设施带来成本节约与简化。

## Terraform

Terraform 是 HashiCorp 创建的开源基础设施即代码软件工具，允许用户用一门叫做 HashiCorp Configuration Language（HCL）的声明式配置语言（也可以选择 JSON）来定义基础设施。

> 基础设施即代码，是通过机器可读的定义文件而非物理硬件配置或交互式配置工具来管理和开通计算资源的过程。这种做法作为管理云计算资源的方式，已被几乎普遍接受。Terraform 作为以声明式方式实现这一过程的工具，获得了广泛的用户基础与采纳。

为了与 Terraform 集成、让用户能开通 ClickHouse Cloud 服务，必须实现一个 [provider 插件](https://developer.hashicorp.com/terraform/language/providers)，最好还能通过 [HashiCorp registry](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs) 提供。

## 认证

由于 ClickHouse provider 依赖 ClickHouse API，开通和管理服务需要一个认证密钥。用户可以通过 ClickHouse Cloud 界面创建一个 token 及其 secret。这个简单过程如下所示：

![创建 API key 的过程](/uploads/create_api_key_0f1c1acf18.gif)

用户还应记录下自己的 organization id，如图所示。

## 使用 provider

创建好 token 与 secret 之后，用户可以创建一个 `.tf` 文件并声明使用该 provider。为了不把凭据放进主文件，`token_key`、`token_secret` 和 `organization_id` 被替换成 [Terraform 变量](https://developer.hashicorp.com/terraform/language/values/variables)。这些变量又可以放在 `secret.tfvars` 文件里指定，而这个文件不应该提交到版本控制。

**main.tf**
```yaml
terraform {
 required_providers {
   clickhouse = {
     source = "ClickHouse/clickhouse"
     version = "0.0.2"
   }
 }
}

variable "organization_id" {
  type = string
}

variable "token_key" {
  type = string
}

variable "token_secret" {
  type = string
}

provider clickhouse {
  environment 	= "production"
  organization_id = var.organization_id
  token_key   	= var.token_key
  token_secret	= var.token_secret
}
```

**secret.tfvars**
```yaml
token_key = "<token_key>"
token_secret = "<token_secret>"
organization_id = "<organization_id>"
```

假设用户已经[安装 Terraform](https://developer.hashicorp.com/terraform/tutorials/aws-get-started/install-cli)，provider 可以通过 `terraform init` 安装。

```bash
terraform init

Initializing the backend...

Initializing provider plugins...
- Finding clickhouse/clickhouse versions matching "0.0.2"...
- Installing clickhouse/clickhouse v0.0.2...
- Installed clickhouse/clickhouse v0.0.2 (self-signed, key ID D7089EE5C6A92ED1)

Partner and community providers are signed by their developers.
If you'd like to know more about provider signing, you can read about it here:
https://www.terraform.io/docs/cli/plugins/signing.html

Terraform has created a lock file .terraform.lock.hcl to record the provider
selections it made above. Include this file in your version control repository
so that Terraform can guarantee to make the same selections by default when
you run "terraform init" in the future.

Terraform has been successfully initialized!
```

provider 配置好之后，我们就可以通过在文件里加几行 HCL 来部署一个 ClickHouse Cloud 服务。

```yaml
variable "service_password" {
  type = string
}

resource "clickhouse_service" "service" {
  name       	= "example-service"
  cloud_provider = "aws"
  region     	= "us-east-2"
  tier       	= "development"
  idle_scaling   = true
  password  = var.service_password
  ip_access = [
	{
    	source  	= "0.0.0.0/0"
    	description = "Anywhere"
	}
  ]
}

output "CLICKHOUSE_HOST" {
  value = clickhouse_service.service.endpoints.0.host
}
```

这里我们指定了想要的云厂商、区域和层级。层级可以是 development 或 production。development 层代表 ClickHouse Cloud 的入门档位，适合较小的工作负载和起步项目。在上面的例子里我们启用了 idling，这样服务在闲置时不产生费用。

> `idle_scaling` 启用是 development 层实例唯一合法的值，也就是说它不能被禁用。provider 的未来版本会对这项设置做校验。

我们还必须指定服务名、可以访问该服务的 IP 地址列表（例子里是任何地方），以及服务的密码。密码同样被抽成变量放进 secrets 文件。

我们的 output 声明把服务端点捕获到一个 `CLICKHOUSE_HOST` 输出变量里，确保服务就绪后取连接信息很简单。完整的示例 main.tf 文件可以在[这里](https://pastila.nl/?025ef1fd/d369943908f299267b8b8d488c230380)找到。

开通这个服务只需要一条命令 `terraform apply`，加上 `-var-file` 选项传入我们的 secrets。

```bash
terraform apply -var-file=secrets.tfvars

Terraform used the selected providers to generate the following execution plan. Resource actions are indicated with the following symbols:
  + create

Terraform will perform the following actions:

# clickhouse_service.service will be created
  + resource "clickhouse_service" "service" {
   	+ cloud_provider = "aws"
   	+ endpoints  	= (known after apply)
   	+ id         	= (known after apply)
   	+ idle_scaling   = true
   	+ ip_access  	= [
       	+ {
           	+ description = "Anywhere"
           	+ source  	= "0.0.0.0/0"
         	},
     	]
   	+ last_updated   = (known after apply)
   	+ name       	= "example-service"
   	+ password   	= (sensitive value)
   	+ region     	= "us-east-2"
   	+ tier       	= "development"
	}

Plan: 1 to add, 0 to change, 0 to destroy.

Do you want to perform these actions?
  Terraform will perform the actions described above.
  Only 'yes' will be accepted to approve.

  Enter a value: yes

clickhouse_service.service: Creating...
clickhouse_service.service: Still creating... [10s elapsed]
clickhouse_service.service: Still creating... [20s elapsed]
clickhouse_service.service: Still creating... [30s elapsed]
clickhouse_service.service: Still creating... [40s elapsed]
clickhouse_service.service: Still creating... [50s elapsed]
clickhouse_service.service: Still creating... [1m0s elapsed]
clickhouse_service.service: Still creating... [1m10s elapsed]
clickhouse_service.service: Creation complete after 1m12s [id=fd72178b-931e-4571-a0d8-6fb1302cfd4f]

Apply complete! Resources: 1 added, 0 changed, 0 destroyed.

Outputs:

CLICKHOUSE_HOST = "gx75qb62bi.us-east-2.aws.clickhouse.cloud"
```

如上所示，Terraform 在开通服务之前会先基于定义构造一份 plan。得益于我们之前的 output 配置，分配给服务的 hostname 也被打印出来了。可以用 `terraform destroy` 删除上述服务。

> 为了让 Terraform 对一组资源应用变更，它需要一种获取当前状态的手段，包括已开通的资源及其配置。这些信息记录在「state」里，包含资源的完整描述。这使得资源可以随时间被修改，每条命令都能判断该采取什么动作。在我们的简单案例里，这个 state 存在执行上述命令的本地文件夹里。不过 state 管理是一个[复杂得多的话题](https://developer.hashicorp.com/terraform/language/state)，有若干适用于真实环境的方式，包括使用 [HashiCorp 的云服务](https://developer.hashicorp.com/terraform/language/state/remote)。当预期不止一个人或系统在任何时刻操作 state、从而需要并发控制时，这一点尤其重要。

## CI/CD —— 一个实战例子

### 把 Terraform 加进 GitHub Actions

针对 ClickHouse Cloud 做测试，是为用户提供高质量客户端的必要环节。在 Terraform provider 可用之前，我们的 ClickHouse 客户端是针对 ClickHouse Cloud 里的单一服务做测试的，测试由 [GitHub Actions](https://github.com/features/actions) 编排。这个实例在我们的多个客户端之间共享，每当有 PR 或提交打到仓库，各客户端就各自创建自己的数据库和表。这虽然够用，但存在一些局限：

* **单点故障**。这个服务上的任何问题（比如区域可用性）都会导致所有测试失败。
* **资源冲突**。虽然通过确保所有资源（如表）都遵循「client 名 + 时间戳」的命名约定来避免，但这有后果（见下文）。
* **资源膨胀与测试复杂度**。要保证测试能并发运行，就意味着特定测试用到的表、数据库和用户都得唯一以避免冲突——这需要在各客户端间维护一致的样板代码。再考虑到客户端需要[相当多的测试](https://github.com/ClickHouse/clickhouse-go/tree/main/tests)来保证对 ClickHouse 特性的覆盖，这意味着可能创建数以百计的表。还需要进一步的测试编排来确保每个客户端完成后移除这些表以避免表爆炸——不出意料的话，ClickHouse 并不是为 1 万张表设计的！
* **成本低效**——虽然上述测试的查询负载不算大，但我们的服务实际上是常开的，而且由于大量并发 DDL 操作，可能承受很高的 ZooKeeper 负载。这意味着我们用的是生产级服务。此外，我们的测试还得对「服务可能自行关闭」这种情况具备韧性。
* **可观测性复杂**——客户端多、并发跑的测试多，用 server 日志排查测试失败就变得更复杂。

Terraform provider 承诺为这些问题提供一个简单解法：每个客户端在测试开始时创建一个服务、跑完自己的测试套件、完成后销毁服务。我们的测试服务因此变成 ephemeral 的。

![github_actions_architectures.png](https://clickhouse.com/uploads/github_actions_architectures_80aab4421c.png)

{{< figure src="/images/posts/clickhouse/blog-0249-clickhouse-cloud-terraform-for-continuous-integration-and-continuous-delivery-de/01-flow.svg" caption="临时服务的生命周期：每次触发都完整走一遍 init → apply → test → destroy，服务只在测试期间存在。" >}}

{{< figure src="/images/posts/clickhouse/blog-0249-clickhouse-cloud-terraform-for-continuous-integration-and-continuous-delivery-de/02-compare.svg" caption="两种测试基础设施形态的对比：共享常开服务 vs 每次运行独占的临时服务。" >}}

这种做法有若干优势：

* **测试隔离**——虽然测试仍然会受 ClickHouse Cloud 在某个区域不可用的影响，但它们已对服务层面的问题变得有韧性，例如某个客户端触发了 ClickHouse 的 bug 导致服务级故障，或某个客户端测试做了服务级配置变更。我们各客户端的测试立即被隔离了。
* **没有资源膨胀、测试更简单**——我们的服务只在测试运行期间存在。客户端开发者现在只需要考虑自己测试并发所导致的资源冲突。他们还可以对整个服务做配置变更，这可能让测试变简单。
* **成本低效（已解决）**——可以创建更小（dev 层）的服务，且只存在几分钟（多数情况下不到 10 分钟），把成本压到最低。
* **可观测性简单**——虽然测试完成后我们会销毁服务，但 service id 会被记录到日志。需要时可以用它从我们的可观测性系统里取回 server 日志。

### 现有工作流

对第一个客户端，我们选了 [Clickhouse Go](https://github.com/ClickHouse/clickhouse-go)，配套简单的 GitHub [Actions](https://github.com/ClickHouse/clickhouse-go/blob/f476287762b28be1de5f7996a775c882c1aa0dd5/.github/workflows/run-tests.yml#L1)，并把大量测试复杂度封装在代码的测试套件里。

> GitHub Actions 提供一个基于 workflow 的简单 CI/CD 平台。由于与 GitHub 深度集成，用户只需在 `.github/workflow` 目录下的 yml 文件里以声明式方式创建 workflow，每个文件包含要运行的 job。这些 job 由 step 组成，可以配置为[按计划或针对特定事件](https://docs.github.com/en/actions/using-workflows/events-that-trigger-workflows)（比如 PR）运行。

现有的 Cloud 测试包含一个针对上述单体服务运行的 job。测试套件本来就支持通过环境变量 `CLICKHOUSE_HOST` 和 `CLICKHOUSE_PASSWORD` 指定要在哪个 ClickHouse 实例上执行测试。这些变量通过 GitHub secrets 填充。这还要求把环境变量 `CLICKHOUSE_USE_DOCKER` 设为 false，以禁用现有的基于 docker 的测试。

除了这些特定改动，cloud 测试与基于 docker 的单节点测试类似——用一个 matrix 针对不同 go 版本测试客户端，并在测试运行前 checkout 代码、安装 go。

```yaml
integration-tests-cloud:
  runs-on: ubuntu-latest
  strategy:
	max-parallel: 1
	fail-fast: true
	matrix:
  	go:
    	- "1.19"
    	- "1.20"
  steps:
	- uses: actions/checkout@main

	- name: Install Go ${{ matrix.go }}
  	uses: actions/setup-go@v2.1.5
  	with:
    	stable: false
    	go-version: ${{ matrix.go }}

	- name: Run tests
  	env:
    	CLICKHOUSE_HOST: ${{ secrets.INTEGRATIONS_TEAM_TESTS_CLOUD_HOST }}
    	CLICKHOUSE_PASSWORD: ${{ secrets.INTEGRATIONS_TEAM_TESTS_CLOUD_PASSWORD }}
    	CLICKHOUSE_USE_DOCKER: false
    	CLICKHOUSE_USE_SSL: true
  	run: |
    	CLICKHOUSE_DIAL_TIMEOUT=20 CLICKHOUSE_TEST_TIMEOUT=600s CLICKHOUSE_QUORUM_INSERT=3 make test
```

### 新的工作流

在迁移工作流之前，我们需要一个简单的 ClickHouse 服务 Terraform 资源定义。下面这份基于前面的同一个例子，在 development 层创建服务，但引入了 `organization_id`、`token_key`、`token_secret`、`service_name`、`service_password` 这几个变量。我们还输出 service id 以便后续调试，并允许服务从任何地方访问——ephemeral 的特性意味着安全风险很低。下面这份 `main.tf` 文件存放在 [clickhouse-go 客户端的根目录](https://github.com/ClickHouse/clickhouse-go/blob/main/main.tf)。

```yaml
terraform {
  required_providers {
	clickhouse = {
  	source = "ClickHouse/clickhouse"
  	version = "0.0.2"
	}
  }
}

variable "organization_id" {
  type = string
}

variable "token_key" {
  type = string
}

variable "token_secret" {
  type = string
}

variable "service_name" {
  type = string
}

variable "service_password" {
  type = string
}

provider clickhouse {
  environment 	= "production"
  organization_id = var.organization_id
  token_key   	= var.token_key
  token_secret	= var.token_secret
}

resource "clickhouse_service" "service" {
  name       	= var.service_name
  cloud_provider = "aws"
  region     	= "us-east-2"
  tier       	= "development"
  idle_scaling   = true
  password  = var.service_password

  ip_access = [
	{
    	source  	= "0.0.0.0/0"
    	description = "Anywhere"
	}
  ]
}

output "CLICKHOUSE_HOST" {
  value = clickhouse_service.service.endpoints.0.host
}

output "SERVICE_ID" {
  value = clickhouse_service.service.id
}
```

Terraform 支持通过以 `TF_VAR_` 为前缀的环境变量指定变量值。例如，要填充 organization id，我们只需设置 `TF_VAR_organization_id`。

与我们之前的工作流类似，这些环境变量的值可以用 [GitHub 加密 secrets](https://docs.github.com/en/actions/security-guides/encrypted-secrets)填充。在我们的例子里，我们在组织层面创建它们，这样可以在同一个 ClickHouse Cloud 账号下创建的所有客户端和服务之间共享，便于统一管理。

![repo_secrets.png](https://clickhouse.com/uploads/repo_secrets_7d10bed607.png)

注意：我们这里没有给服务名准备值。除了它本身不敏感，我们还希望确保它在每次测试运行中唯一，这样能识别出服务的来源和创建时间。

为了让 Terraform 在 runner 上可用，我们使用 [`hashicorp/setup-terraform`](https://github.com/hashicorp/setup-terraform) action。它把 Terraform 安装到 GitHub Actions 的 CLI runner 上，并暴露其 CLI，让我们可以像在终端里一样调用。

我们最终的工作流如下：

```yaml
integration-tests-cloud:
  runs-on: ubuntu-latest
  defaults:
	run:
  	shell: bash
  strategy:
	max-parallel: 1
	fail-fast: true
	matrix:
  	go:
    	- "1.19"
    	- "1.20"
  steps:
	- name: Check Out Code
  	uses: actions/checkout@v3

	- name: Setup Terraform
  	uses: hashicorp/setup-terraform@v2.0.3
  	with:
    	terraform_version: 1.3.4
    	terraform_wrapper: false

	- name: Terraform Init
  	id: init
  	run: terraform init

	- name: Terraform Validate
  	id: validate
  	run: terraform validate -no-color

	- name: Set Service Name
  	run: echo "TF_VAR_service_name=go_client_tests_$(date +'%Y_%m_%d_%H_%M_%S')" >> $GITHUB_ENV

	- name: Terraform Apply
  	id: apply
  	run: terraform apply -no-color -auto-approve
  	env:
    	TF_VAR_organization_id: ${{ secrets.INTEGRATIONS_TEAM_TESTS_ORGANIZATION_ID }}
    	TF_VAR_token_key:  ${{ secrets.INTEGRATIONS_TEAM_TESTS_TOKEN_KEY }}
    	TF_VAR_token_secret:  ${{ secrets.INTEGRATIONS_TEAM_TESTS_TOKEN_SECRET }}
    	TF_VAR_service_password: ${{ secrets.INTEGRATIONS_TEAM_TESTS_CLOUD_PASSWORD }}

	- name: Set Host
  	run: echo "CLICKHOUSE_HOST=$(terraform output -raw CLICKHOUSE_HOST)" >> $GITHUB_ENV

	- name: Service Id
  	run: terraform output -raw SERVICE_ID

	- name: Install Go ${{ matrix.go }}
  	uses: actions/setup-go@v2.1.5
  	with:
    	stable: false
    	go-version: ${{ matrix.go }}

	- name: Run tests
  	env:
    	CLICKHOUSE_PASSWORD: ${{ secrets.INTEGRATIONS_TEAM_TESTS_CLOUD_PASSWORD }}
    	CLICKHOUSE_USE_DOCKER: false
    	CLICKHOUSE_USE_SSL: true
  	run: |
    	CLICKHOUSE_DIAL_TIMEOUT=20 CLICKHOUSE_TEST_TIMEOUT=600s CLICKHOUSE_QUORUM_INSERT=2 make test

	- name: Cleanup
  	if: always()
  	run: terraform destroy -no-color -auto-approve
  	env:
    	TF_VAR_organization_id: ${{ secrets.INTEGRATIONS_TEAM_TESTS_ORGANIZATION_ID }}
    	TF_VAR_token_key:  ${{ secrets.INTEGRATIONS_TEAM_TESTS_TOKEN_KEY }}
    	TF_VAR_token_secret:  ${{ secrets.INTEGRATIONS_TEAM_TESTS_TOKEN_SECRET }}
    	TF_VAR_service_password: ${{ secrets.INTEGRATIONS_TEAM_TESTS_CLOUD_PASSWORD }}
```

总的来说，这个工作流由以下步骤组成：

1. 通过 `uses: actions/checkout@v3` 把现有代码 checkout 到 runner 上。
2. 通过 `uses: hashicorp/setup-terraform@v2.0.3` 在 runner 上安装 Terraform。
3. 调用 `terraform init` 安装 ClickHouse provider。
4. 通过 `terraform validate` 命令校验所 checkout 代码根目录下的 Terraform 资源定义文件。
5. 把环境变量 `TF_VAR_service_name` 设为一个以 `go_client_tests_` 为前缀的日期字符串。这确保我们的服务在不同客户端和不同测试运行之间名字唯一，并有助于调试。
6. 运行 `terraform apply`，用指定密码创建一个 Cloud 服务，organization id、token 和 key 通过环境变量传入。
7. 把 `CLICKHOUSE_HOST` 环境变量设为上一步 apply 输出的值。
8. 捕获 service id 用于调试。
9. 根据当前 matrix 版本安装 go。
10. 运行测试——注意 `CLICKHOUSE_HOST` 已在上面设置好。细心的读者会注意到，我们像之前的工作流一样给 `make test` 传了环境变量以提高超时时间。不过我们把 `CLICKHOUSE_QUORUM_INSERT` 降到了 `2`。这是必需的，因为有些测试需要在查询前让数据在所有节点上可见。我们之前的单体服务有三个节点，而更小的 development 层服务只有两个。
11. 无论工作流成功与否（`if: always()`），都通过 `terraform destroy` 命令销毁服务。

这些改动现在已经上线！每当有 PR 或提交打到仓库，变更都会在一个 ephemeral 的 ClickHouse Cloud 集群上被测试！

![git_actions.png](https://clickhouse.com/uploads/git_actions_a428225503.png)

> 目前，这些测试不会为从 fork 发起的 PR 运行，只对分支运行（这需要 ClickHouse 组织成员身份）。这是 `pull_request` 事件下 GitHub 的[标准策略](https://securitylab.github.com/research/github-actions-preventing-pwn-requests/)，因为它可能导致 secrets 泄露。我们计划在后续增强中解决这一点。

## 结论

本文中，我们使用 ClickHouse Cloud 新的 Terraform provider，在 GitHub Actions 里构建了一个 CI/CD 工作流，为测试开通 ephemeral 集群。我们用这个做法降低了用 ClickHouse Cloud 做客户端测试的成本与复杂度。

> 💡 **译注**：为什么这里必须把 `CLICKHOUSE_QUORUM_INSERT` 从 3 改成 2，而不是「顺便调一下」？这个变量在 clickhouse-go 的测试里控制「写入后要求多少个副本可见才算成功」。它其实是把「测试到底在验证什么」这件事参数化了：验证复制语义的用例需要看到全部副本，验证查询逻辑的用例只需要看到足够多的副本。所以节点数从 3 降到 2 时，如果不改这个值，写入会一直等一个不存在的第三个副本，测试不是失败而是超时——这类问题的排查成本远高于普通的断言失败，也是「用 dev 层服务替代生产服务」时最容易漏掉的一处。

## 总结

- **这套模式的核心不是 Terraform，而是「基础设施的生命周期 = 测试的生命周期」**。一旦服务能在测试开始时创建、结束时销毁，资源冲突、命名约定、表数量膨胀这些问题会一起消失，因为每个测试运行都有独立的世界。
- **`if: always()` 是整个工作流里最关键的一行**。没有它，测试失败时服务不会被销毁，CI 就会悄悄积累一堆持续计费的孤儿服务——这比测试本身失败更贵。
- **变量名有约定，用对了能省一半代码**：`TF_VAR_` 前缀让 GitHub Actions 的 `env:` 块直接喂给 Terraform，不需要额外的 `-var` 参数或 tfvars 文件，secrets 也不会出现在命令行里。
- **服务名必须唯一且可追溯**：用 `go_client_tests_$(date +'%Y_%m_%d_%H_%M_%s')` 这类带时间戳的命名，既避免并发冲突，又能在账单或日志里反推出是哪次测试创建的。
- **换基础设施规格时必须同步检查测试假设**：development 层两个节点 vs 生产层三个节点，直接影响 quorum 类变量的取值。这类隐含耦合是迁移 CI 环境时最容易踩的坑。
- **安全边界要说清楚**：`ip_access` 开到 `0.0.0.0/0` 在 ephemeral 服务上可接受，但 fork 来的 PR 不能拿到 secrets —— 这需要 GitHub 侧的策略配合，不是 Terraform 能解决的。
