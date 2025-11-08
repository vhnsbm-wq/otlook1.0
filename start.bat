@echo off
REM Windows启动脚本

REM 检查Python
python --version

REM 安装依赖
pip install -r requirements.txt

REM 初始化数据库
python -c "from app import init_db; init_db()"

REM 启动应用
python app.py

pause

