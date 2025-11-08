# 宝塔面板部署指南

## 前置要求

1. 已安装宝塔面板（Linux）
2. 已安装Python项目管理器（或手动安装Python 3.7+）
3. 已安装Nginx（用于反向代理）

## 部署步骤

### 1. 上传项目文件

将项目文件上传到服务器，建议路径：`/www/wwwroot/email-verification/`

可以使用以下方式上传：
- 宝塔面板文件管理器
- FTP工具
- Git克隆

### 2. 安装Python依赖

在项目目录下执行：

```bash
cd /www/wwwroot/email-verification
pip3 install -r requirements.txt
```

或者使用宝塔面板的终端执行。

### 3. 创建Python项目

#### 方法一：使用Python项目管理器（推荐）

1. 登录宝塔面板
2. 进入「软件商店」→ 搜索「Python项目管理器」→ 安装
3. 进入「Python项目管理器」
4. 点击「添加Python项目」
5. 填写项目信息：
   - **项目名称**：`email-verification`
   - **项目路径**：`/www/wwwroot/email-verification`
   - **Python版本**：选择Python 3.7或更高版本
   - **启动方式**：`python`
   - **启动文件**：`app.py`
   - **端口**：`5000`（或自定义，确保端口未被占用）
   - **绑定域名**：留空（稍后配置反向代理）

6. 点击「提交」
7. 在项目列表中点击「启动」按钮

#### 方法二：使用PM2（推荐用于生产环境）

1. 安装PM2：
```bash
npm install -g pm2
```

2. 启动项目：
```bash
cd /www/wwwroot/email-verification
pm2 start app.py --name email-verification --interpreter python3
```

3. 设置开机自启：
```bash
pm2 save
pm2 startup
```

### 4. 创建网站并配置反向代理

1. 在宝塔面板中点击「网站」→「添加站点」
2. 填写域名（例如：`email.yourdomain.com`）
3. 选择「纯静态」或「PHP项目」（不重要，因为我们使用反向代理）
4. 点击「提交」

5. 进入网站设置 → 「反向代理」
6. 点击「添加反向代理」
7. 填写配置：
   - **代理名称**：`email-api`
   - **目标URL**：`http://127.0.0.1:5000`
   - **发送域名**：`127.0.0.1`
   - **缓存**：关闭
   - 其他保持默认

8. 点击「提交」

### 5. 配置SSL证书（推荐）

1. 进入网站设置 → 「SSL」
2. 选择「Let's Encrypt」免费证书
3. 勾选「强制HTTPS」
4. 点击「申请」

### 6. 配置防火墙

确保以下端口已开放：
- 80（HTTP）
- 443（HTTPS）
- 5000（Python应用端口，仅内网访问）

在宝塔面板「安全」中配置防火墙规则。

### 7. 测试访问

1. 访问您的域名：`https://email.yourdomain.com`
2. 应该能看到登录页面
3. 注册一个账号测试功能

## 常见问题

### Q: 项目启动失败？

A: 检查以下几点：
1. Python版本是否正确（需要3.7+）
2. 依赖是否安装完整：`pip3 install -r requirements.txt`
3. 端口是否被占用：`netstat -tlnp | grep 5000`
4. 查看日志：在Python项目管理器中查看日志，或使用 `pm2 logs email-verification`

### Q: 反向代理502错误？

A: 
1. 确保Python应用正在运行
2. 检查目标URL是否正确：`http://127.0.0.1:5000`
3. 检查Nginx错误日志：`/www/server/nginx/logs/error.log`

### Q: 如何查看应用日志？

A: 
- 如果使用Python项目管理器：在项目列表中点击「日志」
- 如果使用PM2：`pm2 logs email-verification`
- Flask日志：查看项目目录下的日志文件

### Q: 如何更新项目？

A: 
1. 停止应用
2. 备份数据库：`cp email_verification.db email_verification.db.bak`
3. 更新代码文件
4. 安装新依赖：`pip3 install -r requirements.txt`
5. 重启应用

### Q: 如何设置开机自启？

A: 
- 如果使用PM2：`pm2 save && pm2 startup`
- 如果使用Python项目管理器：在宝塔面板「计划任务」中添加启动任务

## 性能优化建议

1. **使用PM2管理进程**：提供进程守护和自动重启
2. **配置Nginx缓存**：对于静态资源可以启用缓存
3. **使用Gunicorn**：生产环境建议使用Gunicorn替代Flask内置服务器
4. **数据库优化**：如果数据量大，考虑迁移到MySQL
5. **启用HTTPS**：保护数据传输安全

## 使用Gunicorn（可选，推荐生产环境）

1. 安装Gunicorn：
```bash
pip3 install gunicorn
```

2. 修改启动命令：
```bash
gunicorn -w 4 -b 127.0.0.1:5000 app:app
```

3. 在Python项目管理器或PM2中使用上述命令启动。

## 安全建议

1. 修改默认的SECRET_KEY（在app.py中）
2. 定期备份数据库
3. 启用HTTPS
4. 限制访问IP（如果需要）
5. 定期更新依赖包

## 备份建议

定期备份以下内容：
- 数据库文件：`email_verification.db`
- 项目代码
- 配置文件

可以使用宝塔面板的「计划任务」设置自动备份。

