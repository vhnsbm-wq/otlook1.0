"""
WSGI入口文件，用于生产环境部署
"""
from app import app, init_db

# 初始化数据库
init_db()

if __name__ == "__main__":
    app.run()

