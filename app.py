"""
邮箱验证码接收系统 - Flask后端主应用
支持OAuth、转发、IMAP三种邮箱接入方式
"""
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
import sqlite3
import hashlib
import secrets
import imaplib
import email
import re
from datetime import datetime, timedelta
import os
import json
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(32))
CORS(app)

# 数据库配置
DATABASE = 'email_verification.db'

def get_db():
    """获取数据库连接"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """初始化数据库"""
    conn = get_db()
    cursor = conn.cursor()
    
    # 用户表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            email TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 邮箱账户表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS email_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            email_address TEXT NOT NULL,
            email_prefix TEXT NOT NULL,
            connection_type TEXT NOT NULL,
            imap_server TEXT,
            imap_port INTEGER,
            imap_username TEXT,
            imap_password TEXT,
            oauth_token TEXT,
            forward_address TEXT,
            status TEXT DEFAULT 'pending',
            last_check TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # 验证码记录表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS verification_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email_account_id INTEGER NOT NULL,
            code TEXT NOT NULL,
            source_email TEXT,
            subject TEXT,
            confidence TEXT DEFAULT 'medium',
            received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_used INTEGER DEFAULT 0,
            is_misidentified INTEGER DEFAULT 0,
            FOREIGN KEY (email_account_id) REFERENCES email_accounts (id)
        )
    ''')
    
    # 操作日志表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS operation_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            details TEXT,
            ip_address TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()

# 认证装饰器
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': '需要登录'}), 401
        return f(*args, **kwargs)
    return decorated_function

# 路由
@app.route('/')
def index():
    """首页，根据登录状态跳转"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login')
def login():
    """登录页"""
    return render_template('login.html')

@app.route('/api/login', methods=['POST'])
def api_login():
    """登录API"""
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': '用户名和密码不能为空'}), 400
    
    conn = get_db()
    cursor = conn.cursor()
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    cursor.execute(
        'SELECT id, username FROM users WHERE username = ? AND password_hash = ?',
        (username, password_hash)
    )
    user = cursor.fetchone()
    conn.close()
    
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        return jsonify({'success': True, 'message': '登录成功'})
    else:
        return jsonify({'error': '用户名或密码错误'}), 401

@app.route('/api/logout', methods=['POST'])
def api_logout():
    """登出API"""
    session.clear()
    return jsonify({'success': True})

@app.route('/api/register', methods=['POST'])
def api_register():
    """注册API"""
    data = request.json
    username = data.get('username')
    password = data.get('password')
    email = data.get('email', '')
    
    if not username or not password:
        return jsonify({'error': '用户名和密码不能为空'}), 400
    
    conn = get_db()
    cursor = conn.cursor()
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    try:
        cursor.execute(
            'INSERT INTO users (username, password_hash, email) VALUES (?, ?, ?)',
            (username, password_hash, email)
        )
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        
        session['user_id'] = user_id
        session['username'] = username
        return jsonify({'success': True, 'message': '注册成功'})
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'error': '用户名已存在'}), 400

@app.route('/dashboard')
def dashboard():
    """仪表盘"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html')

@app.route('/my-emails')
def my_emails():
    """邮箱管理页"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('my_emails.html')

@app.route('/receive-code')
def receive_code():
    """接收验证码主页面"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('receive_code.html')

# API路由
@app.route('/api/user/info')
@login_required
def api_user_info():
    """获取用户信息"""
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT id, username, email FROM users WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    
    cursor.execute('SELECT COUNT(*) as count FROM email_accounts WHERE user_id = ?', (user_id,))
    email_count = cursor.fetchone()['count']
    
    conn.close()
    
    return jsonify({
        'id': user['id'],
        'username': user['username'],
        'email': user['email'],
        'email_count': email_count
    })

@app.route('/api/emails', methods=['GET'])
@login_required
def api_get_emails():
    """获取邮箱列表"""
    user_id = session['user_id']
    search = request.args.get('search', '')
    
    conn = get_db()
    cursor = conn.cursor()
    
    if search and len(search) >= 2:
        cursor.execute('''
            SELECT * FROM email_accounts 
            WHERE user_id = ? AND email_prefix LIKE ?
            ORDER BY email_prefix
            LIMIT 10
        ''', (user_id, f'{search}%'))
    else:
        cursor.execute('''
            SELECT * FROM email_accounts 
            WHERE user_id = ?
            ORDER BY created_at DESC
        ''', (user_id,))
    
    emails = cursor.fetchall()
    conn.close()
    
    result = []
    for email_row in emails:
        result.append({
            'id': email_row['id'],
            'email_address': email_row['email_address'],
            'email_masked': mask_email(email_row['email_address']),
            'email_prefix': email_row['email_prefix'],
            'connection_type': email_row['connection_type'],
            'status': email_row['status'],
            'last_check': email_row['last_check'],
            'forward_address': email_row['forward_address']
        })
    
    return jsonify(result)

@app.route('/api/emails', methods=['POST'])
@login_required
def api_add_email():
    """添加邮箱"""
    user_id = session['user_id']
    data = request.json
    
    email_address = data.get('email_address')
    connection_type = data.get('connection_type')
    
    if not email_address or not connection_type:
        return jsonify({'error': '邮箱地址和连接类型不能为空'}), 400
    
    # 提取邮箱前缀（前两个字符）
    email_prefix = email_address[:2].lower()
    
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        if connection_type == 'imap':
            imap_server = data.get('imap_server')
            imap_port = data.get('imap_port', 993)
            imap_username = data.get('imap_username')
            imap_password = data.get('imap_password')
            
            cursor.execute('''
                INSERT INTO email_accounts 
                (user_id, email_address, email_prefix, connection_type, 
                 imap_server, imap_port, imap_username, imap_password, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending')
            ''', (user_id, email_address, email_prefix, connection_type,
                  imap_server, imap_port, imap_username, imap_password))
        elif connection_type == 'forward':
            forward_address = data.get('forward_address', f'in+{user_id}@yourdomain.com')
            cursor.execute('''
                INSERT INTO email_accounts 
                (user_id, email_address, email_prefix, connection_type, 
                 forward_address, status)
                VALUES (?, ?, ?, ?, ?, 'pending')
            ''', (user_id, email_address, email_prefix, connection_type, forward_address))
        elif connection_type == 'oauth':
            oauth_token = data.get('oauth_token', '')
            cursor.execute('''
                INSERT INTO email_accounts 
                (user_id, email_address, email_prefix, connection_type, 
                 oauth_token, status)
                VALUES (?, ?, ?, ?, ?, 'pending')
            ''', (user_id, email_address, email_prefix, connection_type, oauth_token))
        
        conn.commit()
        email_id = cursor.lastrowid
        
        # 记录操作日志
        cursor.execute('''
            INSERT INTO operation_logs (user_id, action, details)
            VALUES (?, ?, ?)
        ''', (user_id, 'add_email', f'添加邮箱: {mask_email(email_address)}'))
        conn.commit()
        
        conn.close()
        return jsonify({'success': True, 'id': email_id})
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 400

@app.route('/api/emails/<int:email_id>/test', methods=['POST'])
@login_required
def api_test_email(email_id):
    """测试邮箱连接"""
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM email_accounts WHERE id = ? AND user_id = ?', 
                   (email_id, user_id))
    email_account = cursor.fetchone()
    
    if not email_account:
        conn.close()
        return jsonify({'error': '邮箱不存在'}), 404
    
    # 测试连接逻辑
    if email_account['connection_type'] == 'imap':
        try:
            imap = imaplib.IMAP4_SSL(email_account['imap_server'], 
                                    email_account['imap_port'])
            imap.login(email_account['imap_username'], 
                      email_account['imap_password'])
            imap.select('INBOX')
            imap.close()
            imap.logout()
            
            # 更新状态
            cursor.execute('''
                UPDATE email_accounts 
                SET status = 'connected', last_check = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (email_id,))
            conn.commit()
            conn.close()
            
            return jsonify({'success': True, 'message': '连接成功'})
        except Exception as e:
            cursor.execute('''
                UPDATE email_accounts 
                SET status = 'failed', last_check = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (email_id,))
            conn.commit()
            conn.close()
            return jsonify({'error': f'连接失败: {str(e)}'}), 400
    
    conn.close()
    return jsonify({'error': '暂不支持此连接类型的测试'}), 400

@app.route('/api/emails/<int:email_id>/fetch', methods=['POST'])
@login_required
def api_fetch_codes(email_id):
    """抓取验证码"""
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM email_accounts WHERE id = ? AND user_id = ?', 
                   (email_id, user_id))
    email_account = cursor.fetchone()
    
    if not email_account:
        conn.close()
        return jsonify({'error': '邮箱不存在'}), 404
    
    if email_account['connection_type'] == 'imap':
        try:
            codes = fetch_verification_codes_imap(email_account)
            
            # 保存验证码
            for code_data in codes:
                cursor.execute('''
                    INSERT INTO verification_codes 
                    (email_account_id, code, source_email, subject, confidence)
                    VALUES (?, ?, ?, ?, ?)
                ''', (email_id, code_data['code'], code_data.get('from'),
                      code_data.get('subject'), code_data.get('confidence', 'medium')))
            
            # 更新最后检查时间
            cursor.execute('''
                UPDATE email_accounts 
                SET last_check = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (email_id,))
            conn.commit()
            
            # 记录操作日志
            cursor.execute('''
                INSERT INTO operation_logs (user_id, action, details)
                VALUES (?, ?, ?)
            ''', (user_id, 'fetch_codes', f'抓取验证码: {mask_email(email_account["email_address"])}'))
            conn.commit()
            
            conn.close()
            return jsonify({'success': True, 'count': len(codes), 'codes': codes})
        except Exception as e:
            conn.close()
            return jsonify({'error': f'抓取失败: {str(e)}'}), 400
    
    conn.close()
    return jsonify({'error': '暂不支持此连接类型的抓取'}), 400

@app.route('/api/codes', methods=['GET'])
@login_required
def api_get_codes():
    """获取验证码列表"""
    user_id = session['user_id']
    email_id = request.args.get('email_id')
    
    conn = get_db()
    cursor = conn.cursor()
    
    if email_id:
        # 验证邮箱属于当前用户
        cursor.execute('''
            SELECT id FROM email_accounts 
            WHERE id = ? AND user_id = ?
        ''', (email_id, user_id))
        if not cursor.fetchone():
            conn.close()
            return jsonify({'error': '无权访问'}), 403
        
        cursor.execute('''
            SELECT v.*, e.email_address 
            FROM verification_codes v
            JOIN email_accounts e ON v.email_account_id = e.id
            WHERE v.email_account_id = ? AND v.is_misidentified = 0
            ORDER BY v.received_at DESC
            LIMIT 50
        ''', (email_id,))
    else:
        cursor.execute('''
            SELECT v.*, e.email_address 
            FROM verification_codes v
            JOIN email_accounts e ON v.email_account_id = e.id
            WHERE e.user_id = ? AND v.is_misidentified = 0
            ORDER BY v.received_at DESC
            LIMIT 50
        ''', (user_id,))
    
    codes = cursor.fetchall()
    conn.close()
    
    result = []
    for code_row in codes:
        result.append({
            'id': code_row['id'],
            'code': code_row['code'],
            'email_masked': mask_email(code_row['email_address']),
            'subject': code_row['subject'],
            'confidence': code_row['confidence'],
            'received_at': code_row['received_at'],
            'is_used': bool(code_row['is_used'])
        })
    
    return jsonify(result)

@app.route('/api/codes/<int:code_id>/mark-used', methods=['POST'])
@login_required
def api_mark_code_used(code_id):
    """标记验证码为已使用"""
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    
    # 验证权限
    cursor.execute('''
        SELECT v.id FROM verification_codes v
        JOIN email_accounts e ON v.email_account_id = e.id
        WHERE v.id = ? AND e.user_id = ?
    ''', (code_id, user_id))
    
    if not cursor.fetchone():
        conn.close()
        return jsonify({'error': '无权访问'}), 403
    
    cursor.execute('''
        UPDATE verification_codes 
        SET is_used = 1
        WHERE id = ?
    ''', (code_id,))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/api/codes/<int:code_id>/mark-misidentified', methods=['POST'])
@login_required
def api_mark_code_misidentified(code_id):
    """标记验证码为误判"""
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    
    # 验证权限
    cursor.execute('''
        SELECT v.id FROM verification_codes v
        JOIN email_accounts e ON v.email_account_id = e.id
        WHERE v.id = ? AND e.user_id = ?
    ''', (code_id, user_id))
    
    if not cursor.fetchone():
        conn.close()
        return jsonify({'error': '无权访问'}), 403
    
    cursor.execute('''
        UPDATE verification_codes 
        SET is_misidentified = 1
        WHERE id = ?
    ''', (code_id,))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/api/emails/<int:email_id>', methods=['DELETE'])
@login_required
def api_delete_email(email_id):
    """删除邮箱"""
    user_id = session['user_id']
    conn = get_db()
    cursor = conn.cursor()
    
    # 验证权限
    cursor.execute('SELECT * FROM email_accounts WHERE id = ? AND user_id = ?', 
                   (email_id, user_id))
    email_account = cursor.fetchone()
    
    if not email_account:
        conn.close()
        return jsonify({'error': '邮箱不存在'}), 404
    
    # 记录操作日志
    cursor.execute('''
        INSERT INTO operation_logs (user_id, action, details)
        VALUES (?, ?, ?)
    ''', (user_id, 'delete_email', f'删除邮箱: {mask_email(email_account["email_address"])}'))
    
    # 删除邮箱（级联删除验证码）
    cursor.execute('DELETE FROM verification_codes WHERE email_account_id = ?', (email_id,))
    cursor.execute('DELETE FROM email_accounts WHERE id = ?', (email_id,))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': '邮箱已删除'})

# 辅助函数
def mask_email(email_address):
    """掩码邮箱地址"""
    if '@' not in email_address:
        return email_address
    
    local, domain = email_address.split('@', 1)
    if len(local) <= 2:
        return f'{local}****@{domain}'
    return f'{local[:2]}****@{domain}'

def extract_verification_code(text):
    """从文本中提取验证码"""
    # 匹配6位数字验证码
    patterns = [
        r'\b\d{6}\b',  # 6位数字
        r'\b\d{4}\b',  # 4位数字
        r'验证码[：:]\s*(\d{4,6})',  # 中文提示
        r'code[：:]\s*(\d{4,6})',  # 英文提示
        r'verification code[：:]\s*(\d{4,6})',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1) if match.groups() else match.group(0)
    
    return None

def fetch_verification_codes_imap(email_account):
    """通过IMAP抓取验证码"""
    codes = []
    
    try:
        imap = imaplib.IMAP4_SSL(email_account['imap_server'], 
                                email_account['imap_port'])
        imap.login(email_account['imap_username'], 
                  email_account['imap_password'])
        imap.select('INBOX')
        
        # 搜索最近24小时的邮件
        since_date = (datetime.now() - timedelta(days=1)).strftime('%d-%b-%Y')
        status, messages = imap.search(None, f'(SINCE {since_date})')
        
        if status == 'OK':
            email_ids = messages[0].split()
            # 只处理最近10封邮件
            for email_id in email_ids[-10:]:
                status, msg_data = imap.fetch(email_id, '(RFC822)')
                if status == 'OK':
                    email_body = msg_data[0][1]
                    msg = email.message_from_bytes(email_body)
                    
                    subject = msg['Subject']
                    from_addr = msg['From']
                    
                    # 获取邮件正文
                    body = ''
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == 'text/plain':
                                body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                                break
                    else:
                        body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
                    
                    # 提取验证码
                    code = extract_verification_code(body or subject)
                    if code:
                        codes.append({
                            'code': code,
                            'from': from_addr,
                            'subject': subject,
                            'confidence': 'high' if len(code) == 6 else 'medium'
                        })
        
        imap.close()
        imap.logout()
    except Exception as e:
        raise Exception(f'IMAP抓取失败: {str(e)}')
    
    return codes

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)

