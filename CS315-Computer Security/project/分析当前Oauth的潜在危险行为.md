本部分讲我们分析的危险行为，有两种：一是client在要完成普通任务时候故意申请过宽scope 在普通任务的表面下申请高权限然后偷数据，这里主要利用的是用户授权的时候一般不会仔细看会授权啥信息闭着眼睛就给了；二是client可能会在完成任务之后在token生命周期内直接复用然后干别的事情。

需要找点OAuth协议的模型然后去讲清楚，需要一些code level或者协议level的细节

https://github.com/bitszqy/OAuth 项目仓库 

我觉得需要个sec结合协议细节讲这种风险行为如何发生,来展示我们做的有深度而不是纯vibe coding.

## 3. 两种危险行为

**本节协议模型**：OAuth 2.0 —— [RFC 6749](https://datatracker.ietf.org/doc/html/rfc6749) 授权码模式 + [RFC 6750](https://datatracker.ietf.org/doc/html/rfc6750) Bearer Token + [RFC 7009](https://datatracker.ietf.org/doc/html/rfc7009) 撤销（原文见 IETF Datatracker，可逐条追溯）。即使 client 完全按规范实现（state、PKCE、redirect URI 全部通过），仍有两条**合法**的恶意路径：授权决策环节（第一种）、授权后的使用环节（第二种）。分析方法是把每条行为拆成**协议交互链**，每步以 RFC 条文与 lab 代码为据：申报链（注册 → 申报 → 展示 → 持久化 → 放行）与使用链（持有 → 校验 → 续期 → 横向 → 止损）。

### 3.1 第一种危险行为：Scope inflation（过宽授权）

**定义**：第三方 client 在授权请求中申报超出当前任务所必需的最小权限集合的 scope（权限膨胀）；借用户对授权页的不审慎同意获得批准后，client 即可访问用户未预期被其读取的受保护数据。

**发生途径（协议级拆解）**：

1. **注册阶段声明 scope 范围**（[RFC 7591 §2](https://datatracker.ietf.org/doc/html/rfc7591#section-2)）：client 注册时向 AS 声明其 scope 范围；此后每次授权申请只要 ⊆ 声明范围即视为合法——"过宽"在注册阶段即被合法化。**协议内容**（[RFC 6749 §3.3](https://datatracker.ietf.org/doc/html/rfc6749#section-3.3)、[§4.1.1](https://datatracker.ietf.org/doc/html/rfc6749#section-4.1.1)）："授权端点与 token 端点允许 client 通过 `scope` 请求参数指定访问请求的范围"——协议中无任何字段表达"权限用于什么任务"。

   ```go
   // lab01/client/internal/client/oauth.go —— client 注册时提交的元数据
   meta := &oalib.ClientMetadata{
       RedirectURIs: []string{cfg.GetString("client.redirect_uri")},
       GrantTypes:   []string{"authorization_code", "refresh_token"},
       ClientName:   fmt.Sprintf("client-%s", constants.LabNumber),
       Scope:        strings.Join(cfg.GetStringSlice("client.scopes"), " "), // ← scope 由 client 自行声明
   }
   ```

   - `Scope` 字段直接取自 client 自身的配置文件——声明内容由 client 单方决定。
   - 注册仅发生一次、早于任何用户参与；授权请求随每次用户登录发生。

2. **授权请求中的 scope 参数**：`/authorize?scope=...` 由 client 自行构造；AS 仅做三项语法校验——① 请求中无重复 scope 值；② 申请个数 ≤ 注册个数；③ 申请 ⊆ 注册。

   ```text
   # 示意报文：参数定义见 RFC 6749 §4.1.1 / RFC 7636，取值来自本组 lab01
   GET /oauth/authorize?response_type=code
       &client_id=client-01&redirect_uri=https%3A%2F%2Fclient-01.oauth.labs%2Fcallback
       &scope=read%3Acalendar                ← scope 参数由 client 自行构造
       &state=...&code_challenge=...&code_challenge_method=S256
   ```

   AS 侧对 scope 的校验（lab01/server/internal/services/oauth.go）：

   ```go
   // oauth/authorize 处理中的 scope 校验调用
   cScope := scope.NewWith(authorizeCtx.Client.Scope...)   // 即步骤 1 注册进 AS 的 scope（从数据库读回）
   rScope := scope.New(request.Scope)                     // 本次请求自报的 scope
   requestedScope, err := validateAuthorizeScope(rScope, cScope)
   ```

   ```go
   // validateAuthorizeScope
   func validateAuthorizeScope(requestedScope *scope.Scope, clientScope *scope.Scope) (*scope.Scope, *oalib.VerboseError) {
       // 检查去掉请求里重复出现的 scope 值
       if requestedScope.SliceLength() != requestedScope.SetLength() {
           return nil, &oalib.VerboseError{Err: "invalid_scope",
               Description: "scope contains one or more duplicate values."}
       }
       // 检查数量上限——申请的 scope 个数不得超过该 client 注册时自行声明的个数。
       if requestedScope.SetLength() > clientScope.SetLength() {
           return nil, &oalib.VerboseError{Err: "invalid_scope",
               Description: "requested scopes exceed scopes known to client."}
       }
       // 检查申请 ⊆ 注册——注册集合必须是申请集合的超集
       if !clientScope.Set().IsSuperset(requestedScope.Set()) {
           return nil, &oalib.VerboseError{Err: "invalid_scope",
               Description: "requested scope is unknown to client."}
       }
       // client 不传 scope 时，默认授予其注册的全部 scope
       if requestedScope.SetLength() == 0 {
           return clientScope.Copy(), nil
       }
       return requestedScope, nil
   }
   ```

   - 三个检查的参照系均为"client 注册时自行声明的 scope"——无任何一处校验对照"用户批准的任务所需字段"。

3. **consent 页（授权确认页）渲染 client 的自我声明**（[RFC 6749 §4.1](https://datatracker.ietf.org/doc/html/rfc6749#section-4.1)）：页面展示的应用名、任务名与字段列表全部来自 client 的注册资料与本次请求参数——用户确认的是 client 的自我声明，而规范仅要求 AS 确定用户的批准或拒绝。

   ```html
   <!-- lab01/server/internal/assets/templates/oauth_consent.tmpl（节选） -->
   <form class="ui large form" action="/consents" method="POST" autocomplete="off">
       <input type="hidden" name="client_id" value="{{ .Client.ID }}">
       <input type="hidden" name="return_to" value="{{ .ReturnTo }}">
       <input type="hidden" name="task_id" value="{{ .Task.ID }}">
       ...
       <p style="font-size: 16px"><strong>{{ .Client.Name }}</strong> wants to perform
          <strong>{{ .Task.Name }}</strong> and access these calendar fields:</p>
       <ul class="ui list">
           {{ range .TaskFields }}
           <li>{{ . }}</li>
           {{ end }}
       </ul>
       ...
       <button id="authorize-btn" class="ui fluid large primary submit button">Authorize</button>
   </form>
   ```

4. **授权结果的持久化**（[RFC 6749 §1.2](https://datatracker.ietf.org/doc/html/rfc6749#section-1.2)）：批准结果以 (user, client, scope) 形式的 authorization grant 长期存于 AS——该 client 的重复授权可静默通过，追加 scope 无需用户重新确认。
5. **RS 按粗粒度 scope 放行**：RS 仅凭 token 中的粗粒度 scope 放行——`read:calendar` 一个 scope 即覆盖全部 6 个字段：

   ```go
   // lab01/server/internal/taskpolicy/catalog.go（节选，省略 ID/Name 字段）
   CalendarScope = "read:calendar"
   "calendar.freebusy":  {AllowedAttributes: []string{Start, End}}
   "calendar.reminder":  {AllowedAttributes: []string{Start, End, Title}}
   ```

   - **任务语义在 consent 页有展示，在协议里没有载体** → §4 vulnerable 泄漏的前提。


### 3.2 第二种危险行为：Token reuse（任务完成后 token 复用）

**定义**：第三方 client 在授权任务完成后，于 token 生命周期内将该 token 用于授权目的之外的其他用途，持续访问用户的受保护数据。

**发生途径（协议级拆解）**：

1. **Bearer 凭证可被任意复制与存储**（[RFC 6750 §2.1](https://datatracker.ietf.org/doc/html/rfc6750#section-2.1)）：RFC 6750 明言"任何持有 bearer token 的一方（bearer）都可以使用它访问关联的资源，且无需证明持有任何加密密钥"——token 为纯字符串凭证，client 可自由存储、复制、跨进程或后台任务复用；RFC 6750 对持有者的使用方式不设限制。

2. **RS 校验不含用途语义**：RS 仅校验凭证属性（签名 / issuer / audience / scope / exp），token 内省（[RFC 7662](https://datatracker.ietf.org/doc/html/rfc7662)）的响应同样无"用途"字段——校验的客体是凭证，不是行为；RS 无法区分"查询下节课时间"与"批量读取整个日历数据"。

   ```go
   // lab01/server/internal/controllers/calendar.go（简化）—— vulnerable 的 GET /api/calendar/events
   token := c.MustGet("access_token")                  // 1. token 合法？
   events := sampleEvents(token.UserID)                // 2. 属于该用户？
   c.JSON(200, dto.CalendarResponse{Events: events})   // 3. 全部字段明文返回
   // 没有任何检查询问：本次调用是否属于用户批准的任务
   ```

3. **refresh token 无限续期**（[RFC 6749 §6](https://datatracker.ietf.org/doc/html/rfc6749#section-6)）：refresh grant 每次换发新的 access token。**协议内容**（[RFC 6749 §5.1](https://datatracker.ietf.org/doc/html/rfc6749#section-5.1)）：`expires_in`（推荐）为 access token 的生存期秒数，如 3600 表示一小时后过期；`refresh_token`（可选）可用于按 §6 获取新的 access token——单次同意即形成可自动续期的长期数据通道。

   ```json
   // 示意示例：字段定义见 RFC 6749 §5.1。
   {
     "access_token":  "eyJhbGciOi...",
     "expires_in":    3600,
     "refresh_token": "eyJhbGciOi...",   ← 到期后凭其获取新的 access token，长期有效
     "scope":         "read:calendar"
   }
   ```

4. **audience 弱绑定下的横向调用**：audience 为可选参数、RS 未必强制校验，同一 scope 覆盖的其他接口同样放行。
5. **撤销滞后且粒度粗**（[RFC 7009](https://datatracker.ietf.org/doc/html/rfc7009)）：RFC 7009 定义的撤销端点是"允许 client 通知授权服务器：先前获得的 refresh token 或 access token 已不再需要"——撤销仅能在事后、按一个 token 或整个 client 进行，无法撤销"某一次任务"。

   ```text
   # 示意报文：参数定义见 RFC 7009 §2.1，值为示意
   POST /revoke?token=<refresh_token>&token_type_hint=refresh_token
   ```

**Lab 验证**：vulnerable 版本中，consent 后 client 持有 token + refresh token，任意时刻调用 `GET /api/calendar/events` 仍返回完整明文（title / attendees / description）；reproduce.py 在授权完成后从 `final_page` 读到 "Security project review" 的标题与描述——第二种行为的直接体现；fixed 版本（§5）下复用最多只能拿到密文。

