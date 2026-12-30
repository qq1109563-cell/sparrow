# Ubuntu Linux 验证流程

这套流程面向全新的 Ubuntu 服务器。它只做本地启动、管理 API、Web UI 和路由层自检，不登录真实账号，不执行 OAuth，不向 OpenAI、WorkBuddy、CodeBuddy 或其他上游发送请求。

## 一条命令

先把本文件和脚本安全地放到服务器上的临时目录。私有仓库会由 Git 按正常方式提示凭证，脚本不会保存凭证。进入脚本所在目录后只需执行一条命令。

```bash
bash ./validate-linux.sh
```

脚本默认使用当前目录下的 `sparrow-validation` 和 `sparrow-validation-data`。重复执行会复用有效工作树和仓库外数据目录。可用环境变量调整位置和端口。

```bash
SPARROW_ROOT=/srv/sparrow SPARROW_DATA_DIR=/var/lib/sparrow-validation \
SPARROW_PORT=22123 bash ./validate-linux.sh
```

脚本使用 `set -Eeuo pipefail`，任何失败都会停止并报告服务日志。它不会删除目录，也不会覆盖非 Git 目录。

## 步骤、期望和定位

### 1. 克隆、venv、依赖

执行私有仓库克隆，创建 `venv/`，安装 `requirements.txt`、`requirements-dev.txt` 和 `tzdata`。期望 pip 成功，`venv/bin/python` 存在。失败时检查 Python、pip、编译工具和网络，不要把凭证写入命令行或配置文件。

### 2. 仓库外数据与 managementKey

`ANTHROPIC_PROXY_DATA_DIR` 和 `ANTHROPIC_PROXY_CONFIG` 指向仓库外目录。脚本从 `config.example.json` 生成本地配置，监听 `127.0.0.1`，清空 `channels`、`oauthAccounts`、`apiKeys`，关闭价格自动更新、版本检查、状态监视和网络监视，并把数据库和日志放到该目录。没有可用渠道，所以后续不会产生上游流量。

配置故意省略 `management.managementKey`。服务首次启动时会按配置规范生成 `pmk_` 开头的密钥并写回配置文件。脚本从这个私有文件读取密钥，用于本地会话交换。显式空字符串或过短值不会被静默修复，管理平面会拒绝启动。

期望数据目录为 `0700`，配置文件为 `0600`。失败时检查权限和 `config.example.json`。

### 3. 测试

```bash
venv/bin/python src/tests/isolated_pytest.py -q
```

期望 pytest 退出码为 0，输出 `passed`，无 `failed` 或 `errors`。隔离入口会创建临时测试根并设置 `PARROT_TEST_NO_NETWORK=1`。失败时区分收集错误、断言失败和 Linux 权限/依赖问题，保留原始输出定位。

### 4. 启动与管理 API

服务日志为 `$SPARROW_DATA_DIR/validate-server.log`。脚本交换 managementKey 会话，然后检查 `/api/management/v1/auth/session`、`/meta`、`/capabilities`、`/overview`、`/runtime/status` 和 `/channels`。这些端点应返回 2xx。失败时查看日志、密钥长度、管理状态数据库创建情况。

### 5. Web UI 静态资源

脚本请求 `/ui/`，从 HTML 找到一个 `/ui/assets/...` 文件并再次请求。HTML 和资源都应返回 2xx。失败时检查 `src/webui/index.html` 和构建产物。

### 6. GPT/OpenAI 与 WorkBuddy/CodeBuddy 回归

脚本在本地 Python 进程中检查 `openai-chat`、`openai-responses` factory，并实例化一个本地 OpenAI API 渠道和一个 `workbuddy` OAuth 渠道，验证协议和模型路由。使用 `copilot.tencent.com` 作为保留的本地 realm 字符串。它不写账户、不保存 token、不调用上游构造方法、不发 HTTP 请求。`LOCAL_CHANNEL_ROUTING_OK` 只证明配置和路由装配，不能证明真实 OAuth、签名、TLS、额度或上游行为。

## 没有覆盖

没有真实账号登录、OAuth、上游推理、计费、额度、风控、DNS 质量或浏览器人工验收。最终服务器验收仍需在用户提供的 Linux 主机上完成。

