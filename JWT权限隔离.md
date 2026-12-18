# JWT 登录与账号隔离

访问 http://127.0.0.1:8501 ，刷新旧页面后登录。随机初始密码保存在项目上一级的 support-mysql/登录账号.txt。它含三个账号的明文初始密码，仅供本机操作者使用，不要发给其他用户、上传或在面试时投屏。账号授权和签名密钥存放在项目根目录 .env.accounts，已排除 Git 和 Docker 构建上下文。保护对项目文件和本机数据库的访问权限。

|账号|可操作订单|数据库浏览|
|---|---|---|
|alice|ORD1001、ORD1002、ORD1003、OL099422|拒绝|
|bob|OL099415、OL099414|拒绝|
|admin|全部，客服工具仍要求尾号|允许只读浏览|

## 演示

1. alice 输入“查询订单 OL099422，手机号后四位 3623”，可看到运输中。用侧栏复制会话链接，然后退出。
2. bob 打开该链接，无法看到 alice 的历史记录。输入同样的问题，即使尾号正确也只会收到统一失败提示。再输入“查询订单 OL099415，手机号后四位 4882”，可看到已签收。
3. 以 bob 输入“为 ORD1001 创建人工客服工单，手机号后四位 8821”，系统应在创建待办前拒绝。
4. 在 http://127.0.0.1:8080/docs 调用 POST /auth/login，JSON 提交 username 和 password。复制 access_token 到 Authorize 的 HTTPBearer 输入框。GET /database/tables 对普通用户返回 403，对 admin 返回表名。不要在共享电脑保存令牌。

## 代码与边界

- src/customer_support/auth.py 使用 PBKDF2-HMAC-SHA256、独立随机盐、60 万轮校验密码。JWT 固定 HS256，校验签名、签发者、受众和有效期。身份取自 sub，角色和订单授权每次从服务端配置读取。修改 orders 数组后下次请求生效。不要把相同订单分配给多个账号，除非确实需要共享。
- src/service/service.py 在调用、流式输出和历史查询中按用户与外部会话编号派生内部 UUID。管理员也不能凭会话号直接读取其他账号聊天。之前未绑定身份的会话仍留在原库，不会自动归给任何新账号。接口只允许 customer-support 代理，自定义 agent_config 被禁用，反馈接口仅管理员可用。健康和就绪探针仍公开。
- src/customer_support/store.py 在进入业务数据库前验证订单授权，覆盖查询、退款和工单。隔离在应用层实施。直接登录 MySQL 或运行离线脚本不受 JWT 控制。数据库浏览、管理员与服务器文件访问均应视为高权限。
- src/login_ui.py 和 src/client/client.py 通过 Authorization Bearer 发送令牌。有效期 30 分钟，退出清除当前浏览器会话，已复制的令牌仍能使用至过期。紧急情况下替换签名密钥可使全部旧令牌失效。
- 这是本机演示方案。账号由 scripts/create_accounts.py 一次性创建，依赖上一级已有的受限目录 support-mysql。重建环境要保留 .env.accounts 或重新初始化，容器需单独挂载该文件到应用工作目录。公开部署前还需 HTTPS、登录限流、账号生命周期管理和令牌撤销。

## 复测

在项目目录运行，第二条需要本机 API 已启动及初始账号文件仍有效。联测会创建测试会话并取消工单，不批准写入。

~~~powershell
.\.venv\Scripts\python.exe -m pytest tests/customer_support -q
.\.venv\Scripts\python.exe scripts/check_auth_local.py
~~~
