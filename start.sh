#!/bin/bash
# 启动脚本

# 检查Python版本
python3 --version

# 安装依赖
pip3 install -r requirements.txt

# 初始化数据库
python3 -c "from app import init_db; init_db()"

# 启动应用
python3 app.py

