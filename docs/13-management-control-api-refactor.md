# 13. Management Control / Management API 重构实施与验收



> 状态：**以功能主线为优先的实施与验收文档**
> 基线：`feature/management-api`，`b8ba47cc7568aee31fc2587354b5bc14d9773c9a`（v0.31.13）  







---

## 1. 目标、完成定义与不可协商项

### 1.1 唯一架构结果

最终调用方向必须是：

```text

                      ├─> Management Identity + Authorization
Management API Adapter┘                 │
                                        v
                           Shared Management Control
                                        │
           ┌───────────────┬────────────┼───────────────┐
           v               v            v               v
         OAuth          Channels     API Keys      Settings / Runtime
                                        │
                                        v
                                  Logs / Stats
```

两个 Adapter 只负责各自的传输、输入解析、输出渲染和交互状态；业务校验、配置变更、跨模块级联、运行时动作和查询编排只允许存在于 Shared Management Control 或现有业务模块中。

本轮是 **API only**：不交付 Web UI，但 Management API 必须用 typed schema、稳定 operation 和可发现元数据表达完整管理能力，便于后续 Web 直接作为普通客户端使用，不需要再开私有捷径。

### 1.2 本轮 Done

只有同时满足下列条件才算完成：

1. `/api/management/v1` 下第 4～12 节列出的 Management API 已完整实现，可由 OpenAPI 发现，并由实际应用组合根挂载全部领域 router；仅生成 schema、只在测试 app 挂载或存在不可达 endpoint 均不算完成；



5. 第 15 节 API 清单的每个 operationId 均有可达性、schema/control 接线及与其语义相关的成功、校验和关键副作用测试；
6. 完整测试套件不低于已知基线 `2524 passed`，且本轮新增功能门禁全部通过；不得把尚未执行的最终验收写成已完成事实；
7. 每个新增源码文件不超过 1000 行，按领域维护性拆分；依赖门禁未发现 Adapter 直连业务模块或反向依赖；
8. 实施、开发服务和测试均使用隔离副本、临时配置/数据库及 fake/专用凭据，不触碰生产 `/opt/src-space/sparrow`、生产进程或生产数据。



### 1.3 明确不做

- 不开发 Web UI，也不加入前端框架、静态资源构建或页面模板。
- 不改变 `/v1/messages`、OpenAI/Responses、images、xAI video 等下游推理接口。
- 不把 `src/auth.py::validate()` 复用为管理鉴权。它验证的是推理侧 Bearer/`x-api-key`，返回 key 名称和模型权限，与管理身份是两个安全域。
- 不提供通用的 `GET/PUT config.json` API；管理 API 只能暴露本文件列出的、经过类型校验且已脱敏的资源。

- 不为本轮引入消息总线、插件框架、通用工作流引擎、Web UI 专属 BFF、新角色体系或通用安全扫描框架。Session/approval/operation 所需状态只按当前功能的最小职责实现，不演变成第二套业务配置、渠道或 OAuth 数据库。

---

## 2. 源码基线与已确认语义

本文以以下源码为基线：



- 业务模块：`oauth_manager.py`、`channel/registry.py`、`model_mapping.py`、`model_metadata.py`、`load_balancing.py`、`proxy/manager.py`、`log_db.py`、`media_db.py`、`state_db.py`、`state_store.py`、`updater.py`、`provider_usage.py`、`network.py`、`network_monitor.py`、`status_monitor.py`、`translation.py`、`cooldown.py`、`affinity.py`、`apikey_limiter.py` 等；
- 服务和推理鉴权：`server.py`、`src/auth.py`；


实施时不得破坏以下已确认事实：

- `states.py` 是按 `chat_id` 的单状态槽，新状态覆盖旧状态，默认 TTL 为 600 秒；


- OAuth 覆盖确认使用 nonce、`secrets.compare_digest` 和 `states.pop_state()`；日志留存计划使用服务端 8 字符 code，TTL 600 秒；

- 渠道手工测试存在必须冻结的基线矛盾：已存在渠道的页面声明“本次测试不会修改冷却状态”，但当前共用 helper 在测试成功时实际调用 `cooldown.clear()`；已存在渠道失败路径不记录新错误，向导初始探测失败则会 `record_error()`。本重构同时保留原文案和这些实际副作用，不得顺手修复；
- 渠道删除必须走 `channel.registry` 的级联：冻结上限转移、scorer 清理、cooldown 清理、服务端与 client affinity 清理、registry rebuild、孤儿 provider-usage cache 清理；



---

## 3. 包边界、文件所有权与依赖规则

### 3.1 目标包布局

实现必须使用下列职责边界；可以在同一目录内按规模继续拆分，但不得合并成一个巨型 service/router：

```text
src/management_auth/
  principal.py          # ManagementPrincipal、认证来源与管理员身份
  policy.py             # 统一 authorize(principal, action)



src/management_control/
  context.py            # ManagementContext、actor、request/operation id

  operations.py         # 有界异步操作状态与查询
  overview.py
  oauth.py
  channels.py
  api_keys.py
  stats.py
  logs.py
  media.py
  mapping.py
  load_balancing.py
  proxies.py
  system_settings.py
  network.py
  translation.py
  status_alerts.py
  updates.py
  media_settings.py

src/management_api/
  router.py             # 只聚合子 router
  dependencies.py       # session -> ManagementPrincipal/Context
  error_mapping.py      # ManagementError -> HTTP
  schemas/              # 纯 Pydantic 输入/输出；按领域拆分
  routers/              # 每领域一个或多个 router


  ...                    # 保留现有 transport、状态机、文案、按钮和 callback
```

`server.py` 仅负责初始化/关闭 management auth、挂载总 router，以及把生命周期依赖传入组合根；不得放领域 endpoint 或管理业务逻辑。

### 3.2 允许依赖

| 调用方 | 允许依赖 | 禁止依赖 |
|---|---|---|








### 3.3 共享控制层不是 UI helper

控制层输入/输出必须是 typed command/query DTO 或稳定字典模型：

- 输入包含 `ManagementContext`，由 Adapter 提供 actor；
- 输出只含机器字段、枚举、时间、数量、资源标识和脱敏状态；

- 不返回 FastAPI `Response`、status code 或 cookie；
- 不把供应商异常文本原样作为公共错误码；
- 所有 mutation 在控制层再次执行统一管理授权，Adapter 的前置检查不是授权边界。



### 3.4 跨模块副作用的唯一所有者

下列动作只能由对应 control 用例编排，不得在两个 Adapter 内复制：

| 动作 | 必须保留的编排 |
|---|---|
| 删除/改名渠道 | 调用 registry 权威接口并完成 cooldown、scorer、affinity、provider usage 等现有级联 |
| 渠道探测 | 根据 `existing_diagnostic` 与 `pre_save` 两个固定用例复现基线副作用：前者成功仍按当前 helper 清 cooldown、失败不新增错误；后者成功清 cooldown、失败 record_error。调用方不能传任意开关改变基线 |
| 删除/重置/换值 API Key | config 原子更新后同步 `apikey_limiter.forget_key()` 或相应 runtime reset |
| OAuth 新增/覆盖/删除 | exact identity 检查、nonce/plan 语义、账号 registry rebuild、cooldown/affinity/额度状态处理保持现状 |

| 留存 | `scan -> server-side plan -> commit`，commit 只调用 `log_db.apply_retention_plan(..., activate_policy=True)` |
| 网络配置 | test -> result -> normal/force commit；保存后仍执行现有网络重建/缓存处理 |
| 更新 | check -> backup/pull/stage -> explicit restart -> health/rollback，不允许 API 绕过 stage |
| 模型映射 | 全局映射的一层解析语义、legacy ingress 清理、默认模型与 metadata binding 语义不变 |

---

## 4. 统一管理身份、授权与 Session

### 4.1 Principal 与本轮授权边界

`ManagementPrincipal` 至少包含：

```text
subjectId, authMethod, issuedAt, sessionId?
```

本轮只需要表达“已认证的管理者”这一授权事实，不新增产品角色层级、细粒度 capability 矩阵或治理机制。`management_auth` 统一判断 principal 是否可执行管理动作；Control 对 mutation 和受保护读取再次调用 `authorize(principal, action)`，不得把授权散落为 Adapter 内的 `if admin`。



### 4.2 固定管理密钥换 Session

```http
POST /api/management/v1/auth/sessions
Content-Type: application/json

{"grantType":"managementKey","managementKey":"<writeOnly>"}
```

成功返回 session 摘要和一次性可交付的 session credential；失败统一为 `AUTHENTICATION_FAILED`，不回显提交值或具体匹配细节。固定管理密钥只用于换取 Session，不得作为领域 API 的长期直接凭据，也不得复用下游推理 API Key。程序化客户端使用 OpenAPI 声明的 `Authorization: Bearer <management-session>` 传递 Session；未来 Web UI 的传输选择不在本轮决定。

按用户给出的认证方向，Session 默认 3 天滑动有效：有效期内有访问则续期；家、公司、手机等多个 Session 可以并存，不要求唯一登录。token 具体格式、持久化和更严格的绝对期限属于实现或后续加固细节，不扩张本轮功能范围。



协议入口为：








### 4.4 Session 路由

| method/path | operationId | 语义 |
|---|---|---|
| `POST /auth/sessions` | `createManagementSession` | 两种 grant 换 session |
| `GET /auth/session` | `getCurrentManagementSession` | 当前 subject、method 和 session 摘要 |
| `DELETE /auth/session` | `revokeCurrentManagementSession` | 当前 session 失效 |



### 4.5 本轮必要的基础安全边界

以下条款是本轮门禁，边界以已声明的结构化 API 为限：

- 除第 4.2～4.4 节创建、交换或查询 Session 所需的认证引导路由外，第 6～12 节所有领域 operation 均须有效 Management Session；领域 router 使用同一认证依赖，Control 使用同一管理 principal；

- request schema 中语义明确的 secret 字段标记 `writeOnly`；创建、生成或轮换 secret 时可按 operation 合同返回一次，后续普通 GET 不主动回显；
- 不提供 raw config dump；已知 URL credential 字段以 URL 结构解析并遮蔽 userinfo，不靠扫描任意文本猜测秘密；



### 4.6 后续安全加固候选（不阻断本轮）

以下事项可在用户另行确定威胁模型、部署方式和兼容策略后开展，但**不属于本轮 Done、逐 operation 测试矩阵或 Gate**：更严格的 session/challenge replay 防护和绝对过期策略、认证限速、CSRF/Origin、cookie policy、TLS 与 network exposure；对任意自由文本、任意 nested object、转义 JSON 中 token/key/secret/credential 变体的穷举扫描；Camel/Pascal/ALL_CAPS/concatenated suffix 分类；把普通 Bearer/Basic 文案启发式判为 credential；为 generic `key` 建 schema-depth marker/exception；递归遍历异常 `__cause__`/`__context__`。

本轮不得为这些候选引入通用秘密分类器、递归异常审计系统、额外角色/策略框架，也不得用无休止的相邻安全 probe 阻断功能验收。发现明确违反第 4.5 或 5.3 节的已知结构化泄露仍应修复；这不等于扩大到任意文本推断。

---

## 5. Management API 通用合同

### 5.1 基础约定

- 基础路径固定为 `/api/management/v1`；破坏性变更必须新增版本，不得静默改变 v1。
- JSON 字段使用 `camelCase`，UTF-8；时间为 RFC 3339 UTC，持续时间字段显式带 `Seconds`/`Milliseconds`。


- 排序必须用已声明 enum；未知 filter/sort/field 返回 422，不得静默忽略。
- 所有资源 GET 返回 `revision`（不透明字符串）。客户端可在 mutation 上发送 `If-Match`；不匹配返回 `REVISION_CONFLICT`。高风险 commit、reorder 和 secret rotation 必须要求 `If-Match` 或 plan token。
- 成功响应使用 `{"data":...,"meta":{"requestId":"..."}}`；`204` 无 body。列表分页信息并入 `meta`。
- 创建返回 201；同步动作返回 200；长动作返回 202 和 `Operation`；删除成功返回 204。

### 5.2 错误合同

```json
{
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "human-readable summary",
    "fields": [{"path":"models[0]","code":"UNKNOWN_MODEL","message":"..."}],
    "retryable": false,
    "requestId": "...",
    "operationId": null
  }
}
```

稳定映射：

| HTTP | code |
|---|---|
| 400 | `INVALID_REQUEST`, `CONFIRMATION_REQUIRED`, `INVALID_OPERATION_STATE` |
| 401 | `SESSION_REQUIRED`, `SESSION_EXPIRED`, `AUTHENTICATION_FAILED` |
| 403 | `CAPABILITY_DENIED` |
| 404 | `RESOURCE_NOT_FOUND`, `OPERATION_NOT_FOUND` |
| 409 | `RESOURCE_CONFLICT`, `IDENTITY_CONFLICT`, `REVISION_CONFLICT`, `STATE_CONFLICT` |
| 422 | `VALIDATION_FAILED`, `UNSUPPORTED_VALUE` |
| 429 | `OPERATION_ALREADY_RUNNING` |
| 502 | `UPSTREAM_ERROR` |
| 503 | `SERVICE_NOT_READY`, `DEPENDENCY_UNAVAILABLE` |
| 504 | `UPSTREAM_TIMEOUT` |



### 5.3 已知秘密字段与公共输出


- 下游 API Key 的新值只在 create/generate/rotate 成功响应中返回一次；之后只能看到名称、前缀提示和状态。其他 secret 若 operation 明确承担创建或轮换，也遵循“一次返回、后续 GET 不主动回显”。一次性交付的响应字段不得标为 `writeOnly`；该标记只用于请求秘密字段，响应继续禁止缓存。
- 不提供 config dump，不回显提交的 credential，不把已知 secret 放入公共 Operation result 或错误对象。
- 已知可携带 credential 的 URL 字段必须结构化解析并遮蔽 userinfo 后再输出；不能通过字符串替换声称完成 URL 遮蔽。
- 公共错误和 Operation 只承载稳定 code、结构化字段及面向调用方的摘要，不主动复制 raw exception 或 credential。这里不要求扫描任意业务文本、转义 JSON、任意嵌套键或递归异常链；此类增强按第 4.6 节处理。
- 日志 body 属于受保护业务数据，不是 credential API；须有有效 Management Session，并沿用现有解密/不可读加密内容的展示语义。不得用通用 credential 猜测器改变原始业务日志的功能语义。

### 5.4 异步 Operation



```json
{
  "id":"op_...", "kind":"oauth.usage.refresh", "status":"queued|running|succeeded|failed|cancelled",
  "progress":{"current":1,"total":4,"messageCode":"..."},
  "createdAt":"...", "startedAt":null, "finishedAt":null,
  "result":null, "error":null, "cancellable":false
}
```

路由：

- `GET /operations/{operationId}` (`getManagementOperation`)
- `DELETE /operations/{operationId}` (`cancelManagementOperation`，仅 `cancellable=true`)





### 5.5 可发现性

`GET /meta` (`getManagementMetadata`) 返回 API 版本、应用版本、支持的功能摘要、枚举和文档链接；`GET /capabilities` (`getManagementCapabilities`) 返回按领域组织的 provider/preset/protocol/mode/action schema。这里的 capabilities 是客户端可发现的产品能力，不是本轮新增角色体系。每个 route 必须有唯一 `operationId`、tag、request/response schema、enum和已知敏感字段标记。禁止用 `dict[str, Any]` 作为对外主 schema 来逃避合同。

- `/meta.data.features[]` 为 `{id, actionCount}`，`enums[]` 为 `{name, values}`。
- 两个发现响应均以 `supportedCapabilities` 表达产品 capability vocabulary，以 `principalCapabilities` 表达当前 principal grants。
- `/capabilities.data.domains[]` 保留 v1 `actions: list[str]`，值为真实 operationId；加法字段 `actionDetails[]: {operationId, method, path}` 与其一一对应。另含 `domain`、`providers[]`、`presets[]`（`providerId/presetId`）、`protocols[]`、`modes[]`、`features[]`。旧 `capabilities` 字段保留为当前 principal grants 的 deprecated 别名；授权读取顶层 `principalCapabilities`，产品支持读取 `supportedCapabilities`。旧枚举名称 `authMethod`、`operationStatus` 保留为真实 schema 枚举的镜像别名。
- domain/action/enum 来自实际挂载的 Management OpenAPI；Channel catalog 复用 `ChannelControl.get_catalog()`。发现数据不等于 provider 已配置、健康或可联网，也不替代 Control 根据具体请求执行的最终授权。

---

## 6. 总览、状态与运行时 API

| method/path | operationId | 必须返回/行为 |
|---|---|---|
| `GET /overview` | `getManagementOverview` | version、uptime、监听摘要、渠道/OAuth/API Key 数、quota hot count、当日/累计统计摘要、活动告警；不含秘密 |
| `GET /runtime/status` | `getRuntimeStatus` | channel health、problem channels、按 family 最快渠道、quota warnings、并发/队列、cooldown/affinity 摘要、数据库状态 |
| `GET /runtime/background-jobs` | `listBackgroundJobs` | WAL checkpoint、pending cleanup、affinity cleanup、OAuth refresh/quota monitor、cooldown probe、provider usage 等 last/next/status/error 摘要 |
| `GET /runtime/cooldowns` | `listCooldowns` | active entries 和冻结/永久状态 |
| `GET /runtime/concurrency` | `getConcurrencySnapshot` | channel 与 API Key limiter totals/snapshot |



---

## 7. OAuth API 与控制层合同

### 7.1 控制层用例

`OAuthControl` 必须覆盖：账号 list/detail/order、exact identity 检查、各 provider 的登录/导入/手工 credential、显式覆盖、删除、enable/maxConcurrent、token refresh、usage refresh、quota reset、runtime error/cooldown/affinity 清理、模型同步、单个/批量模型禁用、Cursor max-context default、无效账号清理、quota monitor 和显示偏好。OAuth 备用模型于 2026-09-16 完整退役，不属于现行控制层用例。

控制层必须复用 `oauth_manager` 的权威接口（如 `find_exact_identity`、`add_account_if_identity_absent`、`replace_exact_identity`、`force_refresh`、`fetch_usage[_snapshot]`、`set_enabled`、`reset_quota`、`set_account_model_disabled`、`set_cursor_max_context_default`），不得由 Adapter 直接编辑 `oauthAccounts`。

### 7.2 账号、登录与导入路由

| method/path | operationId | 说明 |
|---|---|---|
| `GET /oauth/accounts` | `listOAuthAccounts` | filter=`all|available|quota|invalid`，provider、enabled、sort/page；返回完整稳定 accountId，不返 token |
| `POST /oauth/accounts` | `createOAuthAccount` | 手工/JSON/refresh-token credential union；exact identity 冲突返回 409 和可创建 replace plan 的摘要 |
| `GET /oauth/accounts/{accountId}` | `getOAuthAccount` | identity 摘要、状态、usage windows、local stats、model counts、runtime errors |
| `PATCH /oauth/accounts/{accountId}` | `updateOAuthAccount` | 仅 displayName/enabled/maxConcurrent 等已声明字段；credential 另走专用动作 |
| `DELETE /oauth/accounts/{accountId}` | `deleteOAuthAccount` | 要求 delete plan/If-Match；执行现有 registry/runtime 级联 |
| `PUT /oauth/account-order` | `reorderOAuthAccounts` | 完整 ID 排列；集合不一致返回 conflict |
| `POST /oauth/login-flows` | `startOAuthLoginFlow` | provider=`claude|cursor|openai|xai|antigravity`；返回 flowId、authUrl/instruction、expiresAt |
| `POST /oauth/login-flows/{flowId}/complete` | `completeOAuthLoginFlow` | 提交 code/state 或 provider 规定完成信号；结果为 created/conflict/Operation |
| `POST /oauth/imports/preview` | `previewOAuthImport` | 格式=`openai|cpa|sub2api`，解析候选、错误和 identity 冲突，不写状态 |
| `POST /oauth/imports/{importId}/commit` | `commitOAuthImport` | keep/overwrite 决策逐项显式；一次性 plan，返回结果/Operation |

| `POST /oauth/invalid-accounts/delete-plan` | `planInvalidOAuthAccountDeletion` | all 或显式 accountIds |
| `POST /oauth/invalid-accounts/delete` | `deleteInvalidOAuthAccounts` | plan token 一次性 commit |





### 7.3 账号动作与模型

| method/path | operationId | 说明 |
|---|---|---|
| `POST /oauth/accounts/{id}/actions/refresh-token` | `refreshOAuthToken` | 异步或同步结果；遵守节流/错误分类 |
| `POST /oauth/accounts/{id}/actions/refresh-usage` | `refreshOAuthUsage` | 返回 Operation；部分数据成功仍落权威 cache |
| `POST /oauth/actions/refresh-usage` | `refreshAllOAuthUsage` | 账号集合快照、每轮每账号至多一次 |
| `POST /oauth/accounts/{id}/actions/reset-quota-plan` | `planOAuthQuotaReset` | 返回额度/credit 影响摘要和 plan token |
| `POST /oauth/accounts/{id}/actions/reset-quota` | `resetOAuthQuota` | 一次性 commit；不支持者返回 `UNSUPPORTED_VALUE` |
| `POST /oauth/accounts/{id}/actions/clear-errors` | `clearOAuthAccountErrors` | 清理该账号 runtime error/cooldown 的现有范围 |
| `POST /oauth/accounts/{id}/actions/clear-affinity` | `clearOAuthAccountAffinity` | 同时保持 server/client affinity 现有语义 |
| `POST /oauth/actions/clear-errors` | `clearAllOAuthErrors` | 全局显式 destructive action |

| `PATCH /oauth/accounts/{id}/models` | `updateOAuthAccountModels` | body 为显式 modelIds + disabled；支持批量，全有或全无 |
| `PATCH /oauth/accounts/{id}/models/settings` | `updateOAuthAccountModelSettings` | Cursor `maxContextDefault` 等账号级模型设置 |
| `POST /oauth/accounts/{id}/models/actions/sync` | `syncOAuthAccountModels` | 返回 Operation |

### 7.4 OAuth 设置

| method/path | operationId | 字段/语义 |
|---|---|---|
| `GET/PATCH /oauth/settings` | `getOAuthSettings` / `updateOAuthSettings` | `quotaMonitor.enabled/intervalSeconds/thresholdPercent`、`cchMode=disabled|dynamic` |


provider usage 仅允许已注册的 `providerId + providerPresetId` adapter；不得从任意 URL 动态调用。现有 13 个 preset 及 persistent retry-after/孤儿清理语义保持不变。

---

## 8. Channels 与 API Keys

### 8.1 ChannelControl

| method/path | operationId | 说明 |
|---|---|---|
| `GET /channels` | `listChannels` | filter/sort/page，health、enabled、protocol、provider、model 数、usage 摘要 |
| `POST /channels` | `createChannel` | preset/manual union：name、baseUrl、apiKey(writeOnly)、protocol、models、maxConcurrent、compatibility |
| `GET /channels/{channelId}` | `getChannel` | 脱敏 detail、model/status/month stats/provider usage |
| `PATCH /channels/{channelId}` | `updateChannel` | name/url/key/models/protocol/maxConcurrent/cc/omitTemperature/omitThinking；使用既有 validator 和原子级联 |
| `DELETE /channels/{channelId}` | `deleteChannel` | plan/If-Match；只能走 registry delete cascade |
| `PUT /channels/order` | `reorderChannels` | 只排 API channel；完整集合校验 |
| `GET /channel-catalog` | `getChannelCatalog` | provider/preset/protocol/features schema，不含凭据 |
| `POST /channel-model-discoveries` | `discoverChannelModels` | draft URL/key/protocol 或已有 channel；返回 Operation |
| `POST /channel-drafts/probes` | `probeChannelDraft` | **pre-save 语义**：沿用向导 initial probe 对 cooldown/error 的现有影响 |
| `POST /channels/{id}/diagnostic-probes` | `probeExistingChannel` | 严格复现基线矛盾：成功路径会清对应 cooldown，失败路径不新增错误，affinity 不变；API 文档不得虚称 observe-only |
| `POST /channels/{id}/actions/refresh-usage` | `refreshChannelProviderUsage` | 只对受支持 preset；返回 Operation |

| `POST /channels/actions/clear-errors` | `clearAllChannelErrors` | 全局显式动作 |
| `POST /channels/{id}/actions/clear-affinity` | `clearChannelAffinity` | server/client 两套均按现有语义清理 |
| `POST /channels/actions/clear-affinity` | `clearAllChannelAffinity` | 全局显式动作 |
| `GET/PATCH /channels/{id}/compatibility` | `getChannelCompatibility` / `updateChannelCompatibility` | feature mode、all-model/per-model override；保留 `auto|force` 等权威 enum |

create/update 的模型发现与保存是两步：发现结果不能自动持久化；客户端必须提交最终模型集合。URL protocol suffix 的 detect/adopt/force、base-only 修改及 API path 校验复用 `channel.url_utils`，不能在 router 重写。

### 8.2 ApiKeyControl

这里管理的是**下游推理 API Key**，不是 Management Session credential。

| method/path | operationId | 说明 |
|---|---|---|
| `GET /api-keys` | `listApiKeys` | name/order/enabled/source、permissions、media permissions、limit 摘要、month stats；value 仅 masked |
| `POST /api-keys` | `createApiKey` | mode=`generated|custom`，name；生成/自定义值只在响应中出现一次 |
| `GET /api-keys/{keyId}` | `getApiKey` | detail、limiter snapshot、allowedModels、model stats |
| `PATCH /api-keys/{keyId}` | `updateApiKey` | name（若既有支持）、enabled、allowImages、allowVideos、allowedModels、limit override |
| `DELETE /api-keys/{keyId}` | `deleteApiKey` | delete plan/If-Match；删除后 forget limiter state |
| `POST /api-keys/{keyId}/actions/generate-replacement-plan` | `planApiKeyRegeneration` | 预览影响，不返回新值 |
| `POST /api-keys/{keyId}/actions/generate-replacement` | `regenerateApiKey` | 一次性 commit，新值只返一次，旧值立即失效，runtime state 清理 |
| `PUT /api-keys/{keyId}/secret` | `replaceApiKeySecret` | custom secret(writeOnly)，同样清 runtime state |

| `POST /api-keys/{keyId}/actions/reset-limiter` | `resetApiKeyLimiter` | 清该 key 在途之外的可清运行状态；不得伪造取消真实请求 |
| `GET /api-keys/{keyId}/stats` | `getApiKeyStats` | `log_db.apikey_model_stats` 对应数据 |



---

## 9. Stats、请求日志、媒体日志与留存

### 9.1 StatsControl

| method/path | operationId | 说明 |
|---|---|---|
| `GET /stats/summary` | `getStatsSummary` | period=`today|3d|7d|month|lifetime`，总体、family、tokens、cost、cache、latency、TPS |
| `GET /stats/breakdown` | `getStatsBreakdown` | dimension=`channel|model|apiKey`，period、sort/page |
| `GET /stats/models/{modelId}` | `getModelStats` | channel/model drilldown |
| `GET /stats/recent-calls` | `listRecentCalls` | 只读摘要，不代替日志 detail |




### 9.2 LogsControl

| method/path | operationId | 说明 |
|---|---|---|
| `GET /logs` | `listRequestLogs` | status、apiKey、model、channel、protocol、query、time range、sort/page；返回 retry-chain 和计费摘要 |
| `GET /logs/filter-options` | `getRequestLogFilterOptions` | 可选 key/model/channel/status 枚举与 counts |
| `GET /logs/{logId}` | `getRequestLog` | stages/attempts、usage、latency、billing、error、request/response body availability |
| `GET /logs/{logId}/body` | `getRequestLogBody` | kind=`request|response`，结构化 items、kind counts、search/sort/page；需有效 Management Session |
| `GET /logs/{logId}/body/items/{itemId}` | `getRequestLogBodyItem` | full item；沿用不可读 encrypted payload 的安全处理 |
| `GET /logs/{logId}/raw-body` | `getRequestLogRawBody` | 显式 body-read；只返回已允许的 request/response raw，不返回系统 credential |



### 9.3 MediaControl

| method/path | operationId | 说明 |
|---|---|---|
| `GET /media-logs` | `listMediaLogs` | status/provider/model/action=`generate|edit|extend`/time/page，含 progress、dimensions、cost/traffic 摘要 |
| `GET /media-logs/{mediaLogId}` | `getMediaLog` | job、paths、account、upstream request、timing、错误 detail |
| `GET /media-logs/{mediaLogId}/artifacts` | `listMediaArtifacts` | 可下载 artifact metadata |
| `GET /media-logs/{mediaLogId}/artifacts/{artifactId}` | `downloadMediaArtifact` | 鉴权流式下载缓存媒体；不存在/过期返回稳定错误 |



### 9.4 RetentionControl

| method/path | operationId | 说明 |
|---|---|---|
| `GET /logs/retention` | `getLogRetentionSettings` | days/forever、`logStoreBodies`、当前数据量/策略摘要 |
| `PATCH /logs/retention` | `updateLogRetentionSettings` | 修改 policy 或 forever；仅修改策略，不隐式删除历史 |
| `POST /logs/retention/plans` | `createLogRetentionPlan` | scan 后返回 affected rows/files/bytes、planId、expiresAt；不删除 |
| `POST /logs/retention/plans/{planId}/commit` | `commitLogRetentionPlan` | 一次性、actor/revision 绑定；调用权威 apply，返回 Operation |
| `DELETE /logs/retention/plans/{planId}` | `cancelLogRetentionPlan` | 取消未执行 plan |



---

## 10. 模型映射、Metadata 与负载均衡

### 10.1 MappingControl

模型映射的运行时事实固定为：有效 ingress 为 `anthropic`、`openai-chat`、`openai-responses`；新管理面写 `global`，读取兼容 legacy；只解析一层；global 写同 alias 时清理 legacy 副本；默认模型在映射前应用。

| method/path | operationId | 说明 |
|---|---|---|
| `GET /model-mappings` | `listModelMappings` | global 合并视图，返回 alias/real/sourceLine；filter/page |
| `PUT /model-mappings/{alias}` | `putModelMapping` | body.realModel；alias != real；复用 set_mapping(global) |
| `DELETE /model-mappings/{alias}` | `deleteModelMapping` | 同时清同名 legacy，复用 remove_mapping(global) |
| `GET/PUT/DELETE /ingress-default-models/{ingress}` | `get/put/deleteIngressDefaultModel` | ingress 三枚举；真实模型校验 |
| `GET /models/inventory` | `listModelInventory` | 可用模型、family/provider/channel/account 来源 |
| `GET /model-metadata` | `listModelMetadata` | effective source、limits、pricing、long context、bindings |
| `GET /model-metadata/{modelId}` | `getModelMetadata` | detail 和 raw/effective 差异，不暴露 credential |
| `PUT /model-metadata/{modelId}/binding` | `putModelMetadataBinding` | scope=`global|oauth|api` 及 provider/account/channel 选择 |
| `DELETE /model-metadata/{modelId}/binding` | `deleteModelMetadataBinding` | 删除明确 binding |
| `POST /model-metadata/actions/sync` | `syncModelMetadata` | 全量/范围同步，单飞锁，返回 Operation |
| `GET /model-catalog` | `searchModelCatalog` | provider/query/page，供未来 Web UI 选择 |
| `GET/PUT/DELETE /compression-model` | `get/put/deleteCompressionModel` | compact rescue 模型设置/清空 |



### 10.2 LoadBalancingControl

| method/path | operationId | 说明 |
|---|---|---|
| `GET/PATCH /load-balancing` | `getLoadBalancing` / `updateLoadBalancingMode` | mode=`smart|order|priority` |
| `GET/PUT /load-balancing/channel-order` | `get/replaceChannelOrder` | unified channel order，完整集合校验 |
| `GET/PUT/DELETE /load-balancing/model-orders/{modelId}` | `get/replace/deleteModelChannelOrder` | per-model priority；删除恢复 effective default |
| `PUT /load-balancing/model-orders` | `bulkReplaceModelChannelOrders` | 显式 modelIds + order，原子批量 |
| `POST /affinity/actions/clear` | `clearAllAffinity` | 全部 server/client affinity |
| `POST /affinity/families/{family}/actions/clear` | `clearFamilyAffinity` | 保留 legacy family 清理范围 |



---

## 11. 系统设置、代理与网络

### 11.1 显式 typed 设置资源

所有设置均为 `GET` + sparse `PATCH`，返回 effective 值和 revision；router 不得接受未声明字段。

| path | operationId 前缀 | 必须覆盖的字段 |
|---|---|---|
| `/settings/retry` | `RetrySettings` | `transient.enabled/maxExtraAttempts(1..5)/backoffSeconds(1..5项,0..60)`；errors=`openaiServerOverloaded/openaiServerError/claudeOverloaded/xaiUnavailable`；recovery=`oauthRefresh/invalidEncryptedContent/claudeContext1mFallback` |
| `/settings/timeouts` | `TimeoutSettings` | `connect/firstByte/idle/total`，正整数 |
| `/settings/error-cooldown` | `ErrorCooldownSettings` | `errorWindows`、`oauthGraceCount(0..100)`、`ladderMinIntervalSeconds(0..3600)`、`permanentMinAgeSeconds(0..86400)` |
| `/settings/scoring` | `ScoringSettings` | `emaAlpha(0..1)`、`recentWindow(1..1000)`、`errorPenaltyFactor(0..100)`、`explorationRate(0..1)` |
| `/settings/affinity` | `AffinitySettings` | `ttlMinutes(1..1440)` |
| `/settings/cch` | `CchSettings` | mode=`disabled|dynamic` |
| `/settings/concurrency` | `ConcurrencySettings` | `enabled`、`queueWaitSeconds>=0`、`defaultMaxConcurrent>=0` |
| `/settings/api-key-concurrency` | `ApiKeyConcurrencySettings` | `enabled`、`defaultMaxConcurrent>=0`、`defaultMaxQueue>=0`、`defaultQueueWaitSeconds>=0` |
| `/settings/quota-monitor` | `QuotaMonitorSettings` | `enabled`、`intervalSeconds`、`thresholdPercent`，与 OAuth 设置为同一 control，不复制 |
| `/settings/notifications` | `NotificationSettings` | 总开关及既有 event flags；未知 event 拒绝 |
| `/settings/openai-websocket` | `OpenAiWebSocketSettings` | `responsesUpstreamWsForOAuth`；修改时继续清理旧 transport 字段 |



### 11.2 ContentBlacklistControl

| method/path | operationId | 说明 |
|---|---|---|
| `GET /content-blacklist` | `getContentBlacklist` | `default` 与 `byChannel`，保序 |

| `DELETE /content-blacklist/default/{term}` | `deleteDefaultBlacklistTerm` | percent-encoded term |
| `POST /content-blacklist/channels/{channelId}` | `addChannelBlacklistTerm` | channel 必须存在 |
| `DELETE /content-blacklist/channels/{channelId}/{term}` | `deleteChannelBlacklistTerm` | 删除后清空空列表的现有语义 |

### 11.3 ProxyControl

| method/path | operationId | 说明 |
|---|---|---|
| `GET/POST /proxies` | `list/createProxies` | proxy CRUD，URL credential writeOnly，返回 masked URL、type、runtime stats |
| `GET/PATCH/DELETE /proxies/{proxyId}` | `get/update/deleteProxy` | 名称/URL；删除前返回引用冲突或 plan |
| `POST /proxies/{proxyId}/actions/test` | `testProxy` | 返回 Operation；latency/traffic/error 结构化 |
| `GET/POST /proxy-groups` | `list/createProxyGroups` | group 与有序 members |
| `GET/PATCH/DELETE /proxy-groups/{groupId}` | `get/update/deleteProxyGroup` | rename/members/clear；引用校验 |
| `POST /proxy-groups/{groupId}/actions/test` | `testProxyGroup` | 按成员顺序测试/故障转移摘要 |
| `GET/PATCH /proxy-routing` | `get/updateProxyRouting` | `default`、`directFallback`、function/account/channel/model 规则；target 必须为 direct/proxy/group |



### 11.4 NetworkControl

| method/path | operationId | 说明 |
|---|---|---|
| `GET /network` | `getNetworkSettings` | DNS servers/cache TTL、legacy SOCKS5 脱敏状态、proxy/group/routing 摘要 |
| `POST /network/dns/tests` | `testDnsSettings` | parse + test，返回一次性 result/plan；不保存 |
| `POST /network/dns/commits` | `commitDnsSettings` | test plan + `force`；失败且 force=false 禁止保存 |
| `POST /network/dns/actions/sync-system` | `syncSystemDns` | 立即同步，返回最终 servers |
| `GET /network/dns/cache` | `listDnsCache` | host/IP/剩余 TTL，API 分页 |
| `DELETE /network/dns/cache` | `clearDnsCache` | 清全部缓存 |
| `POST /network/socks5/tests` | `testSocks5Settings` | normalize + async test，URL writeOnly |
| `POST /network/socks5/commits` | `commitSocks5Settings` | plan + force，保存并启用 |
| `PATCH /network/socks5` | `updateSocks5State` | 仅 enabled；无 URL 时启用返回 validation error |
| `GET/PATCH /network/monitor` | `get/updateNetworkMonitor` | enabled、interval、dns/socks5、core targets、channels 全局/逐项 |
| `GET /network/monitor/checks` | `listNetworkChecks` | state_db 历史检查 |
| `POST /network/monitor/actions/run` | `runNetworkMonitor` | 返回 Operation |



---

## 12. Translation、状态告警、更新、Images/xAI

### 12.1 TranslationControl

`GET/PATCH /translation` 的 schema 必须显式覆盖：

- `enabled`、`model`、`fallbackModel`、`targetLanguage`；
- `timeoutSeconds`、`maxHistoryMessages`、`cacheTtlDays`、`cachePreloadCount`；
- `failureAlertThreshold`、`memoryCacheMaxMb`、`memoryCacheTtlSeconds`；
- `translateSystemMessages`；
- `scope.models[]`、`scope.channels[]`（空数组表示全部）；
- `modelOverrides[model].body`，拒绝 `_parrot_` 前缀键；
- 自定义 prompt 及 reset-to-default。

附加路由：

| method/path | operationId |
|---|---|
| `GET/PATCH /translation` | `getTranslationSettings` / `updateTranslationSettings` |
| `GET /translation/cache` | `getTranslationCacheStats` |
| `DELETE /translation/cache` | `clearTranslationCache` |
| `POST /translation/actions/test` | `testTranslation`（Operation） |
| `GET /translation/languages` | `listTranslationLanguages` |



### 12.2 StatusAlertControl

| method/path | operationId | 说明 |
|---|---|---|
| `GET/PATCH /status-alerts/settings` | `get/updateStatusAlertSettings` | enabled、intervalSeconds、targets=`claude|openai|cloudflare`、minImpact=`none|minor|major|critical` |
| `GET /status-alerts/incidents` | `listStatusIncidents` | active/history/muted filter |
| `POST /status-alerts/actions/refresh` | `refreshStatusAlerts` | 返回 Operation |
| `POST /status-alerts/incidents/{id}/actions/mute` | `muteStatusIncident` | 与现有 notification event 关系不变 |
| `DELETE /status-alerts/incidents/{id}/mute` | `unmuteStatusIncident` | 解除 muted |

### 12.3 UpdateControl

| method/path | operationId | 说明 |
|---|---|---|
| `GET/PATCH /updates/settings` | `get/updateSettings` | enabled、includePrerelease、autoUpdate、intervalSeconds、ignoredVersions |
| `POST /updates/actions/check` | `checkForUpdates` | 返回当前/候选/changelog；不隐式更新 |
| `PUT/DELETE /updates/ignored-versions/{version}` | `ignore/unignoreUpdateVersion` | 显式管理 ignoredVersions |
| `GET /updates/backups` | `listUpdateBackups` | 已有 backup metadata |
| `GET /updates/failure-log` | `getUpdateFailureLog` | 脱敏 failure log |
| `POST /updates/{version}/actions/stage` | `stageUpdate` | backup -> pull -> staged，返回 Operation |
| `POST /updates/staged/actions/restart` | `activateStagedUpdate` | 显式 plan/If-Match；重启后 health/rollback |
| `DELETE /updates/staged` | `cancelStagedUpdate` | 取消可取消的 staged 状态 |

不得提供绕过 backup/stage/health rollback 的“一步 shell command”接口。服务重启导致当前 session/operation 中断时，客户端通过 health 和新 session 恢复，不能返回虚假成功。

### 12.4 Image 与 xAI media settings

| method/path | operationId | 字段/行为 |
|---|---|---|
| `GET/PATCH /images/settings` | `get/updateImageSettings` | enabled、cacheEnabled、mainModel、toolModel、cachePath、cacheRetentionDays、cacheMaxBytes |
| `GET/PATCH /images/accounts/{accountId}` | `get/updateImageAccountState` | 账号 image enable 状态；不返 token |
| `GET/PATCH /xai/media-settings` | `get/updateXaiMediaSettings` | imageModels、videoModels、jobTtlSeconds、requestTimeoutSeconds |

路径、容量和 retention 使用现有 validator；API 不允许任意读取 cachePath 文件。缓存内容下载只经 media artifact 路由。

2026-09-16 产品修订取消 AG 图片支持，以下五个管理 operation 退役，不再出现在 OpenAPI、`/meta`、`/capabilities` 或能力 crosswalk；既有账户、历史数据不因路由退役而删除：

| 退役 method/path | operationId |
|---|---|
| `GET /antigravity/media-settings` | `getAntigravityMediaSettings` |
| `PATCH /antigravity/media-settings` | `updateAntigravityMediaSettings` |
| `POST /antigravity/media-models/image` | `addAntigravityMediaModel` |
| `PATCH /antigravity/media-models/image/{modelId}` | `renameAntigravityMediaModel` |
| `DELETE /antigravity/media-models/image/{modelId}` | `removeAntigravityMediaModel` |

### 12.5 SearchControl（2026-09-16 新增）

所有路径均位于 `/api/management/v1`，域 tag 为 `management-search`；使用既有 Management Session，不是推理搜索业务端点。

| method/path | operationId | 基本能力 / 行为 |
|---|---|---|
| `GET /search` | `getSearchSettings` | `management.read`；脱敏有效配置与 revision |
| `PATCH /search` | `updateSearchSettings` | `management.write`；普通 function/hosted 独立三态及默认参数 |
| `POST /search/backends` | `createSearchBackend` | `management.write`；新增固定身份来源 |
| `PATCH /search/backends/{backendId}` | `updateSearchBackend` | `management.write`；稀疏修改来源 |
| `DELETE /search/backends/{backendId}` | `deleteSearchBackend` | `management.write`；必填 If-Match，成功 204，仅删除该来源配置 |
| `GET /search/backends/{backendId}/accounts` | `getSearchBackendAccounts` | `management.read`；完整公共账户身份及人类标签，无 token |
| `PUT /search/priority` | `updateSearchPriority` | `management.write`；完整 ID 顺序列表，不改变来源身份 |
| `POST /search/test` | `testSearchBackend` | `management.write`；用户主动单来源测试，返回 202 Operation，不跨来源 failover |
| `GET /search/logs` | `listSearchLogs` | `management.read`；专用搜索日志的近期真实上游调用，`period=today|month`、可选 `sourceId`、`limit`（≤200）与 `offset` |
| `GET /search/stats` | `getSearchStats` | `management.read`；按来源聚合的调用次数/成功率/平均耗时/Token/已结算费用，`period` 与可选 `sourceId` |

- 查询参数白名单按路由声明：既有 8 个端点仍不接受任何查询参数，新增的两个只读日志端点各自声明 `period`/`sourceId`/`limit`/`offset`，未声明的参数按 `extra_forbidden` 拒绝。
- 搜索调用记账与费用：`local_web_log` 是请求的子表（随请求清理），已停止写入；搜索日志改为独立顶层表 `search_call_log`，**每次真实上游调用一行**（含跨来源/跨 Key 重试），带来源、凭据类型与序号、账户键、模型、耗时、结果数，以及按 `normalize_response_billing` + `estimate_cost` 得到的 Token 结算（xAI 优先真实 `cost_in_usd_ticks`）。没有 usage 的响应保持 `unpriced`，不伪造零费用。搜索消耗汇入独立「搜索统计」，不改动 `累计统计`/账户自然月/渠道统计的既有口径。

- 新增/修改来源携带 `apiKeys`、`addApiKeys` 或 `removeKeyIndices` 时，还必须有 `management.secrets.write`；密钥只写不回显。模型仅 OAuth 来源可设非空值。
- 配置变更支持 If-Match；删除要求 If-Match；测试支持 Idempotency-Key。`allowDisabledAccounts` 默认 false，仅允许手动停用账户参与搜索，不改变普通对话状态或绕过认证/配额失效。
- 生产发现从已挂载 OpenAPI 动态生成：search 的 10 个 action/method/path、七种 backend type 和三态 schema enum 可发现；“可发现”不代表来源探活成功。无需复制维护另一套生产发现清单。
- 纳入图片/视频独立管理、退役 OAuth 备用模型并新增搜索日志/统计后，操作总数为 **232 = 235 − 3**，独立路径数为 **171 = 173 − 2**；router 为 **23 = foundation + 22 个有序领域 router**。严格集合以 `production-operation-ids.txt` 为准；搜索的 method/path/基本能力/条件密钥能力映射见 `search-operation-manifest.tsv`。

- 此次批准的旧系统菜单 golden 变化仅为“🔎 搜索工具 / srch:show”一行，插在重试/返回主菜单行之前；仅更新五个相关 case 的当前覆盖层，保持冻结 v0.31.13 源轨迹、其他菜单正文、按钮、状态及副作用不变。

---

### 12.6 图片/视频独立管理（2026-09-16）

新增 `GET/PATCH /videos/settings`、`GET /media/{kind}/sources`、`PATCH /media/{kind}/sources/{sourceId}`，`kind` 为 `image` 或 `video`。读取需 READ；修改需 WRITE 和 `If-Match`，来源身份/代次变化拒绝旧版本写入。





### 13.1 Strangler 原则





- `bot.py` polling、update 解析、命令/callback dispatch、启动时 delete/set command 顺序；

- `states.py` 的 chat 状态和 TTL；
- 所有正文模板、emoji、NBSP、按钮排列、callback 字符串、short-code；

- 交互草稿，例如排序中的选择、picker 页码、日志 filter draft、向导当前步骤。

必须下沉到 Control 的内容：

- 对 config/state/runtime 的领域读写；
- 业务 validator 和 exact identity/引用检查；
- 跨模块级联、探测副作用策略、retention/update/network 两阶段操作；
- 供两个 Adapter 共用的统计查询、日志结构解析和业务 DTO；
- 对 `oauth_manager`、`registry`、`cooldown`、`affinity`、`log_db`、`updater` 等业务模块的调用。

### 13.2 禁止的“等价改写”

以下即使肉眼显示近似，也属于失败：

- `\n`、空格、NBSP (`"\u00a0"`) 数量变化；HTML tag/escape/parse mode 变化；
- emoji、custom emoji、按钮文字、按钮行列、URL button 变化；
- callback prefix、参数顺序、page 编号、noop/back callback 变化；
- `sendMessage` 改 `editMessageText`，或相反；answer callback 的文字、alert 标志、调用次序变化；
- 错误由 edit 变 send、确认由单步变双步、state pop 时机变化；
- provider 网络等待进入 polling thread；统计查询绕过 scheduler；
- 为“修 bug”而改变已有渠道诊断探测的真实副作用：当前成功会 clear cooldown、失败不 record_error，尽管页面文案声称不修改冷却；
- 修正既有命令 `startswith`/dispatch 顺序等历史行为。若发现 bug，另立变更，不得夹带在本重构中。

---





### 14.1 核心、命令、主菜单










### 14.2 OAuth 及相关设置












### 14.3 Channels 与 API Keys











### 14.4 Stats、logs、media










### 14.5 Settings、mapping、routing 和运维



















### 14.6 基线轨迹格式

后续实施必须在改菜单前，从基准 commit 生成并提交：

```text
```



比较规则：

1. `sendMessage/editMessageText/answerCallbackQuery/deleteMessage/sendPhoto/sendVideo/sendDocument/setMyCommands/deleteMyCommands` 方法序列相同；
2. payload 的 UTF-8 字符串、字段存在性、布尔值、inline keyboard 行列及每个 callback_data 相同；
3. state action/data/pop 时机相同；
4. config/state/runtime 副作用相同；


现有 recorded-payload 测试是起点，不是“完整”证明；必须用 dispatch callback/state pattern 集合与 manifest 覆盖集合做双向相等检查，防止新旧分支漏测。

---

## 15. Management API 完整性验收清单

### 15.1 operation 集合门禁

OpenAPI 中 `/api/management/v1` 的 operationId 集合必须与第 4～12 节表格的集合完全相等；允许按 HTTP 限制把写成 `GET/PATCH` 的表格行展开成两个明确 operationId，但必须在实现的 expected manifest 中列明。不得出现：

- 缺失 operation；
- 无 schema 的 catch-all endpoint；
- 绕过 session 的领域 endpoint；
- router 直接 import 业务模块；
- 返回 config raw 或敏感值的 debug endpoint。

建议固定：

```text
src/tests/fixtures/management_api/production-operation-ids.txt
```

测试从 `/openapi.json` 提取实际集合与其逐行比较。`v1-operation-ids.txt` 仅是 P0/foundation 的 9-operation 基础清单，不是完整生产 operation 清单。

### 15.2 operation 功能测试与横切门禁

每个 operationId 至少验证与自身语义相关的最小功能闭环：

1. route 在实际应用组合中可达，happy path 的 status、response schema 和字段类型正确；
2. request schema 拒绝该 operation 已声明的非法 enum、范围或未知字段；资源型 operation 覆盖适用的 missing/conflict，而不是为不适用的分支凑矩阵；
3. Adapter 调用预期的 Control 用例且传入当前 principal/context；查询结果正确，mutation 的 config/state/runtime 权威副作用和业务级联正确；
4. 长动作按合同返回 Operation 并可到达终态；列表 operation 覆盖其已声明的 filter/sort/page。



### 15.3 领域级 parity

对 OAuth、channel、API key、mapping、LB、proxy、retention、network、translation、status、update 各选至少一个读和一个写 fixture：


- 路径 B：从相同初始快照调用 Management API；
- 比较最终 config/state/runtime/业务 DTO；




---

## 16. 多 Agent 实施包与合并顺序

所有 Agent 从同一基线/集成分支开始；一个文件同一时段只有一个 owner。领域 Agent 不编辑 `server.py`、顶层 router 聚合器、统一错误表或其他领域菜单，避免冲突。

| 包 | 独占范围 | 交付/门禁 | 明确不做 |
|---|---|---|---|
| **P0 合同与组合根** | `management_auth/*`、control context/errors/operations、API common/deps/error/schema base、`server.py`、router 聚合、依赖检查 | session 两 grant、OpenAPI/error/operation、组合根测试；给领域提供稳定接口 | 领域 endpoint/菜单迁移 |









合并顺序：P0 -> P1/P2/P3/P4/P5/P7 可在各自独立 worktree 并行 -> 合并并验收 P4 -> P6 -> P8。每包必须 rebase 到最新集成分支并重新生成**比较结果**（不得重写 baseline fixture）。P6 因独占 `system_menu.py` 且接入 retention control，明确依赖 P4，不得与 P4 并行。顶层 router、新公共 schema、共享测试 fixture 和统一错误表只由 P0 owner 或集成 owner修改；领域 Agent 只提交自己的 router/schema/tests，如需公共变更提交接口请求而不是直接编辑共享文件。

### 16.1 每包审查清单

- [ ] 所有新 `.py` 源码文件 `<= 1000` 行；接近上限时按资源拆分，不创建 `utils2.py` 式垃圾桶。

- [ ] mutation 只有一个权威实现，旧菜单直写已删除或有带到期包的临时 allow-list。
- [ ] 已知 secret 字段、一次返回、URL 结构化遮蔽及公共错误/Operation 满足第 4.5、5.3 节；不以第 4.6 节候选阻断。

- [ ] API expected operation、schema、Session 接线、Control 调用和业务副作用测试齐全。
- [ ] 未修改真实 config，测试使用 `tmp_path`、fake account/credential/transport。

---

## 17. 分阶段门禁与最终验收命令合同

### Gate A：冻结基线


- 固定 clock/random/network，生成第 14.6 节 manifest；
- 记录当前全套 `2524 passed` 是已知输入，最终仍需在目标分支重跑，不能只引用该数字。

### Gate B：结构、组合根与基础认证边界


- 新源码文件行数检查，所有新增 `.py` 文件不超过 1000 行且按领域拆分；

- 集中验证所有领域 route 使用有效 Management Session，两个 grant 只换 Session，推理 API Key 不被接受；
- 检查已声明 secret 的 `writeOnly`、一次返回/后续 GET、无 raw config dump、已知 URL credential 结构化遮蔽，以及公共错误/Operation 不主动包含 raw exception 或 credential。

第 4.6 节的 replay/绝对过期/rate limit/CSRF/Origin/cookie/TLS/network exposure 与通用文本/异常链扫描明确不在 Gate B 中，不得恢复为本轮阻断项。

### Gate C：领域功能

- 第 15.1 节 OpenAPI operation set 精确匹配；
- 所有 route schema 和 control integration tests；
- 每个领域 parity；
- 特别验证 channel delete cascade、两种 probe、OAuth identity overwrite、retention、network force、update stage/rollback。



- 第 14 节每个 case 有测试；callback/state pattern 与 manifest 双向覆盖；
- baseline 与目标分支的 transport trace 逐字节相同；

- 新的 `mauth:` 带外批准测试单独运行，并证明未改变任何既有入口的 trace。

### Gate E：全量与运行环境

所有实现、开发服务、smoke 和测试均只在隔离 worktree/开发副本中进行，使用临时配置、临时数据库及 fake/专用凭据；不得读取或写入生产 `/opt/src-space/sparrow`，不得连接、重启或改变生产进程与生产数据。



最终验收报告必须逐项列出：

```text
Gate / checklist ID | PASS/FAIL | test/path | decisive evidence
```



---

## 18. 生命周期、性能与兼容约束


- 原后台节奏保持：WAL/pending/affinity cleanup 300s、OAuth refresh/quota 60s、cooldown probe 30s；不得为 Management API 再启动一套重复 worker。

- `config.update`、state DB、SQLite WAL 和现有 lifecycle lock 仍是权威并发边界；Control 组合它们，不绕开锁。
- 除新增命名空间明确、可回填默认值的 `management` 配置外，Management API 不迁移、重命名或改写现有 config schema；API DTO 与 config storage schema 分离。
- Management API 新增失败不得影响推理 API 可用性；管理 router/session store 初始化失败应明确记录并 fail closed，而非阻止核心代理启动，除非损坏共享状态会导致不安全写入。


---

## 19. 权威语义冲突的处理

实现中若发现本文 endpoint 与源码能力不一致，按以下顺序处理：


2. 若只是 DTO/HTTP 表达差异，在不改变本文件可观察结果的前提下由领域 control 适配；

4. 不得用通用 config endpoint、router 直连业务、复制菜单逻辑或放宽测试来“完成”清单；
5. 只有经主控更新本文规范后，才允许改变公开 v1 合同或零变化标准。
