# 邮箱验证码接收系统

一个简洁、现代的邮箱验证码接收系统，支持通过OAuth、转发、IMAP三种方式接入邮箱，自动识别并展示验证码。

## 功能特性

- ✅ 用户认证系统（登录/注册）
- ✅ 三种邮箱接入方式：OAuth、转发、IMAP
- ✅ 首两个字母快速搜索邮箱
- ✅ 自动识别验证码（支持4-6位数字）
- ✅ 验证码历史记录
- ✅ 操作日志记录
- ✅ 响应式设计，支持移动端
- ✅ 简洁现代的UI界面
- ✅ 所有资源使用CDN，无需本地复制

## 技术栈

### 前端
- Vue.js 3 (CDN)
- Tailwind CSS (CDN)
- Axios (CDN)
- Font Awesome (CDN)

### 后端
- Python Flask
- SQLite 数据库
- IMAP 协议支持

## 快速开始

### 环境要求

- Python 3.7+
- pip

### 安装步骤

1. **克隆或下载项目**

```bash
cd outlook1.0
```

2. **安装依赖**

```bash
pip install -r requirements.txt
```

3. **初始化数据库**

数据库会在首次运行时自动创建，也可以手动运行：

```bash
python -c "from app import init_db; init_db()"
```

4. **运行应用**

```bash
python app.py
```

应用将在 `http://0.0.0.0:5000` 启动。

5. **访问系统**

打开浏览器访问 `http://localhost:5000`，首次使用需要注册账号。

## 宝塔面板部署

### 1. 准备工作

- 确保服务器已安装宝塔面板
- 确保已安装Python项目管理器（或手动安装Python）

### 2. 上传项目文件

将项目文件上传到服务器，例如：`/www/wwwroot/email-verification/`

### 3. 创建Python项目

1. 登录宝塔面板
2. 进入「软件商店」→「Python项目管理器」
3. 点击「添加Python项目」
4. 填写项目信息：
   - 项目名称：`email-verification`
   - 项目路径：`/www/wwwroot/email-verification`
   - Python版本：选择Python 3.7+
   - 启动方式：`python`
   - 启动文件：`app.py`
   - 端口：`5000`（或自定义）

### 4. 安装依赖

在项目目录下执行：

```bash
cd /www/wwwroot/email-verification
pip install -r requirements.txt
```

### 5. 配置反向代理

1. 在宝塔面板中创建网站（例如：`email.yourdomain.com`）
2. 进入网站设置 → 「反向代理」
3. 添加反向代理：
   - 代理名称：`email-api`
   - 目标URL：`http://127.0.0.1:5000`
   - 发送域名：`127.0.0.1`
   - 其他保持默认

### 6. 配置SSL证书（可选但推荐）

在网站设置中申请SSL证书，启用HTTPS。

### 7. 启动项目

在Python项目管理器中启动项目，或使用PM2管理：

```bash
pm2 start app.py --name email-verification --interpreter python3
```

### 8. 设置开机自启

在宝塔面板的「计划任务」中添加开机自启任务，或使用PM2的保存命令：

```bash
pm2 save
pm2 startup
```

## 使用说明

### 添加邮箱

#### 方式一：IMAP（推荐用于163等邮箱）

1. 进入「我的邮箱」页面
2. 点击「添加邮箱」
3. 选择「IMAP（高级）」
4. 填写信息：
   - 邮箱地址：例如 `example@163.com`
   - IMAP服务器：`imap.163.com`（163邮箱）
   - 端口：`993`
   - 用户名：通常与邮箱地址相同
   - 应用专用密码：**不是登录密码**，需要在邮箱设置中生成应用专用密码

**163邮箱设置应用专用密码：**
1. 登录163邮箱
2. 进入「设置」→「POP3/SMTP/IMAP」
3. 开启「IMAP/SMTP服务」
4. 生成「客户端授权密码」
5. 使用生成的授权密码（不是登录密码）

#### 方式二：转发方式

1. 选择「转发方式」
2. 系统会生成一个转发地址（例如：`in+user123@yourdomain.com`）
3. 在您的邮箱设置中，将邮件转发到该地址
4. 点击「我已设置，验证」

#### 方式三：OAuth（推荐用于Outlook/Microsoft）

1. 选择「OAuth（推荐）」
2. 点击「用 Outlook 登录并授权」
3. 跳转到Microsoft登录页面
4. 授权后返回系统

**注意：** OAuth功能需要配置Microsoft应用，目前版本中需要手动配置。

### 接收验证码

1. 进入「接收验证码」页面
2. 在搜索框输入邮箱的**首两个字母**（例如：`zh`）
3. 从下拉列表中选择目标邮箱
4. 点击「立即抓取」获取最新验证码
5. 验证码会自动显示在列表中
6. 点击「复制验证码」按钮快速复制

### 搜索功能

- 输入邮箱首两个字母即可快速匹配
- 支持模糊匹配
- 显示邮箱状态（已连接/待验证/连接失败）

## 常见问题

### Q: 为什么搜索要输入首两个字母？

A: 这是为了在大量邮箱中快速定位，提高查找效率。输入首两个字母后，系统会显示所有匹配的邮箱。

### Q: 建议使用哪种接入方式？

A: 
- **Microsoft/Outlook邮箱**：推荐使用OAuth（需要配置）
- **163/网易邮箱**：推荐使用IMAP + 应用专用密码
- **其他邮箱**：优先尝试IMAP，如果支持转发也可以使用转发方式

### Q: 如何在163邮箱设置应用专用密码？

A: 
1. 登录163邮箱
2. 进入「设置」→「POP3/SMTP/IMAP」
3. 开启「IMAP/SMTP服务」
4. 点击「生成客户端授权密码」
5. 使用生成的16位密码（不是登录密码）

### Q: 验证码识别不准确怎么办？

A: 可以点击「标记误判」按钮，系统会记录并改进识别算法。也可以手动确认正确的验证码。

### Q: 如何撤销系统访问？

A: 
1. 在「我的邮箱」页面删除对应邮箱
2. 如果是OAuth方式，还需要在邮箱服务商处撤销授权
3. 如果是转发方式，需要在邮箱设置中取消转发

## 安全说明

- 所有密码和凭证均加密存储
- 邮箱地址在界面上会进行掩码显示
- 所有操作都会记录在操作日志中
- 建议定期更换密码
- 请仅添加您本人或您被授权管理的邮箱

## 开发说明

### 项目结构

```
outlook1.0/
├── app.py                 # Flask主应用
├── requirements.txt       # Python依赖
├── templates/            # HTML模板
│   ├── base.html         # 基础模板
│   ├── login.html        # 登录页
│   ├── dashboard.html    # 仪表盘
│   ├── my_emails.html    # 邮箱管理
│   └── receive_code.html # 接收验证码
├── email_verification.db # SQLite数据库（自动生成）
└── README.md            # 说明文档
```

### API接口

- `POST /api/login` - 用户登录
- `POST /api/register` - 用户注册
- `POST /api/logout` - 用户登出
- `GET /api/user/info` - 获取用户信息
- `GET /api/emails` - 获取邮箱列表
- `POST /api/emails` - 添加邮箱
- `DELETE /api/emails/<id>` - 删除邮箱
- `POST /api/emails/<id>/test` - 测试连接
- `POST /api/emails/<id>/fetch` - 抓取验证码
- `GET /api/codes` - 获取验证码列表
- `POST /api/codes/<id>/mark-used` - 标记已使用
- `POST /api/codes/<id>/mark-misidentified` - 标记误判

## 许可证

MIT License

## 更新日志

### v1.0.0 (2024-11-07)
- 初始版本发布
- 支持用户认证
- 支持三种邮箱接入方式
- 支持验证码自动识别
- 支持首两个字母搜索
- 响应式设计

## 技术支持

如有问题或建议，请提交Issue或联系开发者。

