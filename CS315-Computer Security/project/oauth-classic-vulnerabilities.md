# OAuth 经典漏洞与攻击

## 1. Redirect URI 校验不足

**核心问题**：AS 没有把 `redirect_uri` 与预注册值做严格匹配，或错误支持通配符、任意子路径和不安全的 URL 解析。[1][10]

**攻击过程**：攻击者构造一个看起来合法的授权请求，将回调地址改成攻击者控制的站点，诱使受害者在 AS 完成授权。AS 随后把 code 或 token 重定向给攻击者；攻击者再尝试在合法 Client 中兑换或注入该凭据。[10]

常见变体包括：

- 注册了客户端域名下的 **open redirector**，先到合法域名再跳到攻击者域名；[3]
- 通过宽松的 host、path、query 或 wildcard 匹配绕过校验；[10]
- native app 使用自定义 URI scheme 时，被恶意应用抢先注册同一个 scheme。[5]

**影响**：authorization code 泄露、access token 泄露、OAuth 登录会话绑定到错误的用户，甚至导致账户接管。[10]

**防御**：

1. 预注册完整回调 URI；Web 客户端使用 HTTPS。[1][9]
2. AS 对运行时 `redirect_uri` 做精确字符串匹配；native app 的 loopback 回调只对端口作规范允许的例外。[1][5][9]
3. 禁止 Client 和 AS 暴露 open redirector。[3]
4. code 兑换时再次校验相同的 `redirect_uri`，并绑定 `client_id`。[1][9]

## 2. OAuth CSRF / Login CSRF

**核心问题**：Client 的回调端点只看到一个“有效的 code”，却没有确认这个回调是由本浏览器刚刚发起的授权事务产生的。[1][3]

**攻击过程**：攻击者先用自己的 AS 会话和自己的资源完成授权，拿到属于攻击者的 code；随后诱使受害者浏览器访问带有该 code 的合法回调地址。若 Client 没有检查 `state`，它会把攻击者的授权绑定到受害者的本地会话，这类攻击通常被称为 login CSRF 或 session swapping。[3][10][11]

对于 OAuth 登录，这可能表现为账户关联错误；对于数据同步，受害者可能在不知情的情况下把数据写入攻击者资源。

**防御**：

- Client 为每次授权生成高熵、一次性的 `state`，将其绑定到浏览器会话；回调时严格比较并立即失效。[1][3]
- `state` 若被用于携带业务状态，必须防篡改，不能当作受保护数据。[9]
- PKCE 可以提供强绑定，但不要因此忽略 `state`，除非已确认 AS 支持 PKCE 且部署满足 RFC 9700 的条件。[9]

## 3. 授权码拦截（Authorization Code Interception）

这是 RFC 7636 直接针对的经典攻击，尤其影响 native/public client。[4]

**攻击过程**：移动操作系统允许恶意应用注册与合法应用相同的自定义 URI scheme。合法应用发起授权，AS 通过浏览器返回 code；恶意应用拦截这个回调并把 code 兑换成 token。public client 中写入 APK/二进制的 `client_secret` 不能阻止该攻击，因为它不是秘密。[4][5]

Chen 等人对 149 款流行移动应用的实证研究表明，约六成 OAuth 实现存在缺陷，凸显了移动端实现这一普遍风险。[12]

Fett 等人还发现 307 重定向攻击：HTTP 307 会保留 POST 方法与请求体，若 Client 的 token 请求端点响应 307，Client 跟随重定向时会把携带 code 的请求体转发给攻击者，导致 code 泄露。[13]

**防御**：使用 Authorization Code + PKCE：

1. Client 生成一次性的 `code_verifier`。
2. 只把 `code_challenge = BASE64URL(SHA256(code_verifier))` 发给 AS。
3. code 返回后，Client 在 token 请求中提交 `code_verifier`。
4. AS 只有在校验通过后才签发 token。

新实现应使用 `S256`，不要回退到 `plain`。native app 还应优先使用系统浏览器，并采用声明式 HTTPS App Link/Universal Link 或 loopback 回调，而不是可被抢注册的自定义 scheme。[5][9]

## 4. 授权码注入（Authorization Code Injection）

授权码注入是同一类绑定缺陷的另一种表现：攻击者获得一个 code 后，将它替换进自己发起的合法 Client 会话中。Client 随后用自己的凭据兑换该 code，导致攻击者会话被绑定到受害者资源或身份。[3][13]

**防御**：以事务为单位绑定 code 与 Client 实例，优先使用 PKCE；AS 还应绑定 code、`client_id`、实际使用的 redirect URI，并执行一次性使用和短时过期。[1][4][9]

## 5. Mix-Up Attack

**适用场景**：一个 Client 同时支持多个 AS，其中至少一个 AS 可被攻击者控制或配置错误。

**攻击过程**：攻击者让 Client 以为自己正在使用恶意 AS，随后把浏览器转到诚实 AS。诚实 AS 返回的 code 被送回 Client，但 Client 仍按原来的恶意 AS 记录处理，可能把 code 发往攻击者控制的 token endpoint，造成 code/token 泄露。[13]

Fett 等人区分了 AS mix-up 与 IdP mix-up：后者针对 OpenID Connect 中多 IdP 的场景，网络攻击者可借此冒充任意受害者。[13]

**防御**：每个授权事务记录并绑定 issuer、authorization endpoint、token endpoint 的完整元数据；回调时校验返回的 `iss`（RFC 9207），或为不同 issuer 使用不同回调 URI。仅比较一个可被伪造或不完整的 URL 不足以构成可靠防御。[7][9][13]

## 6. Implicit Grant 的 token 泄露与 token substitution

Implicit Grant 把 access token 直接放到浏览器重定向 URI 的 fragment 中，没有经过 token endpoint 的 code 兑换和客户端认证。因此 token 可能从浏览器历史、脚本、错误的重定向、第三方资源或实现缺陷中泄露；而且纯 OAuth 流程很难证明这个 token 是为当前事务签发的。[1][9]

**经典问题**：攻击者可以把自己持有的 token 替换进授权响应。只要 Client 只检查匹配的 `state`，就可能接受攻击者 token，并把受害者操作绑定到攻击者资源或身份。[3][13]

**现行结论**：RFC 9700 建议不要使用 `response_type=token`；优先使用 Authorization Code Flow，将 token 从浏览器前端路径移到受 TLS 保护的 token endpoint 响应中，并配合 PKCE。[9] OAuth 不等于身份认证；需要登录时应使用 OpenID Connect，并校验 issuer、audience、nonce 等字段。[1]

## 7. Access/Refresh Token 泄露与重放

Bearer token 的特点是“持有即可使用”。因此攻击者只要从日志、URL query、Referer、浏览器历史、错误页面、第三方分析脚本、代理或被攻陷的 RS 获得 token，就可以在有效期内重放它。[2][3]

**防御**：

- 只通过 TLS 传输；使用 `Authorization: Bearer`，不要把 token 放在 URL query。[2][3]
- 回调页不加载第三方脚本，及时清理地址栏中的敏感参数，设置合适的 `Referrer-Policy`、`Cache-Control: no-store`。[3][9]
- 缩小 scope、有效期和 audience；RS 必须校验 token 是否确实发给自己，否则可能遭受 wrong-recipient 攻击。[3][13]
- 高风险场景使用 sender-constrained token，例如 mTLS（RFC 8705）或 DPoP（RFC 9449）。[6][8]

refresh token 通常寿命长、权限范围大，是比 access token 更有价值的目标。窃取后，攻击者可以持续换取新的 access token。因此，refresh token 也应采用轮换或发送者约束机制。[3][9]

**防御**：对 public client 使用 sender-constrained refresh token 或 refresh token rotation。轮换时每次刷新都签发新 refresh token，并立即使旧 token 失效；若旧 token 再次出现，AS 应将其视为重放并撤销对应授权链。refresh token 必须绑定 Client、scope 和资源服务器。[9]

## 参考文献

1. D. Hardt, [RFC 6749: The OAuth 2.0 Authorization Framework](https://www.rfc-editor.org/rfc/rfc6749), 2012。
2. M. Jones and D. Hardt, [RFC 6750: OAuth 2.0 Bearer Token Usage](https://www.rfc-editor.org/rfc/rfc6750), 2012。
3. T. Lodderstedt, M. McGloin, and P. Hunt, [RFC 6819: OAuth 2.0 Threat Model and Security Considerations](https://www.rfc-editor.org/rfc/rfc6819), 2013。
4. N. Sakimura, J. Bradley, and N. Agarwal, [RFC 7636: Proof Key for Code Exchange by OAuth Public Clients](https://www.rfc-editor.org/rfc/rfc7636), 2015。
5. D. Denniss and J. Bradley, [RFC 8252: OAuth 2.0 for Native Apps](https://www.rfc-editor.org/rfc/rfc8252), 2017。
6. B. Campbell, J. Bradley, N. Sakimura, and T. Lodderstedt, [RFC 8705: OAuth 2.0 Mutual-TLS Client Authentication and Certificate-Bound Access Tokens](https://www.rfc-editor.org/rfc/rfc8705), 2019。
7. K. Meyer zu Selhausen and D. Fett, [RFC 9207: OAuth 2.0 Authorization Server Issuer Identification](https://www.rfc-editor.org/rfc/rfc9207), 2022。
8. D. Fett et al., [RFC 9449: OAuth 2.0 Demonstrating Proof of Possession (DPoP)](https://www.rfc-editor.org/rfc/rfc9449), 2023。
9. T. Lodderstedt, J. Bradley, A. Labunets, and D. Fett, [RFC 9700: Best Current Practice for OAuth 2.0 Security](https://www.rfc-editor.org/rfc/rfc9700), 2025。

10. S.-T. Sun and K. Beznosov, “[The Devil is in the (Implementation) Details: An Empirical Analysis of OAuth SSO Systems](https://doi.org/10.1145/2382196.2382238)”, *CCS 2012*, pp. 378–390, 2012. DOI: `10.1145/2382196.2382238`。
11. C. Bansal, K. Bhargavan, A. Delignat-Lavaud, and S. Maffeis, “[Discovering Concrete Attacks on Website Authorization by Formal Analysis](https://doi.org/10.3233/JCS-140503)”, *Journal of Computer Security*, 22(4), pp. 601–657, 2014. DOI: `10.3233/JCS-140503`。
12. E. Chen, Y. Pei, S. Chen, Y. Tian, R. Kotcher, and P. Tague, “[OAuth Demystified for Mobile Application Developers](https://doi.org/10.1145/2660267.2660323)”, *CCS 2014*, pp. 892–903, 2014. DOI: `10.1145/2660267.2660323`。
13. D. Fett, R. Küsters, and G. Schmitz, “[A Comprehensive Formal Security Analysis of OAuth 2.0](https://arxiv.org/abs/1601.01229)”, *ACM CCS 2016*, pp. 1204–1215, 2016. DOI: `10.1145/2976749.2978385`。
