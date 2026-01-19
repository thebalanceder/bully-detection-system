import sys
sys.path.append('.')
from app.models.database import SessionLocal, engine
from passlib.context import CryptContext
from datetime import datetime
from sqlalchemy import text

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

db = SessionLocal()
try:
    print("=== 最终创建admin用户 ===")
    
    # 1. 首先检查并删除所有现有用户
    print("1. 清空用户表...")
    result = db.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='users'"))
    if result.fetchone():
        db.execute(text("DELETE FROM users"))
        db.commit()
        print("   用户表已清空")
    else:
        print("   用户表不存在")
    
    # 2. 检查表结构
    print("\n2. 检查users表结构...")
    result = db.execute(text("PRAGMA table_info(users)"))
    columns = result.fetchall()
    
    if not columns:
        print("   无法获取表结构，可能需要创建表")
        # 创建表
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username VARCHAR(50) UNIQUE NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                hashed_password VARCHAR(255) NOT NULL,
                full_name VARCHAR(100),
                is_active BOOLEAN DEFAULT 1,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """))
        db.commit()
        print("   创建了users表")
        
        # 重新获取表结构
        result = db.execute(text("PRAGMA table_info(users)"))
        columns = result.fetchall()
    
    print("   表结构:")
    column_names = []
    for col in columns:
        col_name = col[1]
        col_type = col[2]
        col_notnull = col[3]
        column_names.append(col_name)
        print(f"     {col_name}: {col_type} {'NOT NULL' if col_notnull else 'NULLABLE'}")
    
    # 3. 创建admin用户数据
    print("\n3. 准备admin用户数据...")
    
    # 基本数据映射
    data_mapping = {
        'username': 'admin',
        'email': 'admin@example.com',
        'hashed_password': pwd_context.hash('admin123'),
        'full_name': '系统管理员',
        'is_active': 1,  # SQLite用1表示True
        'created_at': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    }
    
    # 只使用表中存在的列
    insert_data = {}
    for col_name in column_names:
        if col_name == 'id':
            continue  # 跳过自增ID
        if col_name in data_mapping:
            insert_data[col_name] = data_mapping[col_name]
        elif col_name.endswith('_at') or col_name == 'created_at' or col_name == 'updated_at':
            # 时间戳字段
            insert_data[col_name] = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
        elif col_name == 'role' or col_name == 'user_role':
            insert_data[col_name] = 'admin'
        else:
            # 其他字段设置默认值
            if 'is_' in col_name or col_name == 'active':
                insert_data[col_name] = 1
            elif col_name == 'department':
                insert_data[col_name] = '系统管理部'
            else:
                insert_data[col_name] = ''
    
    print(f"   要插入的数据:")
    for key, value in insert_data.items():
        print(f"     {key}: {value}")
    
    # 4. 插入数据
    print("\n4. 插入admin用户...")
    columns_str = ', '.join(insert_data.keys())
    placeholders = ', '.join([':' + key for key in insert_data.keys()])
    
    insert_sql = f"INSERT INTO users ({columns_str}) VALUES ({placeholders})"
    print(f"   SQL: {insert_sql}")
    
    db.execute(text(insert_sql), insert_data)
    db.commit()
    
    print("   ✓ admin用户创建成功！")
    
    # 5. 验证
    print("\n5. 验证创建的用户...")
    result = db.execute(text("SELECT * FROM users WHERE username = 'admin'"))
    user = result.fetchone()
    
    if user:
        user_dict = dict(zip(result.keys(), user))
        print(f"   找到用户: {user_dict.get('username')}")
        print(f"   ID: {user_dict.get('id')}")
        print(f"   邮箱: {user_dict.get('email')}")
        print(f"   密码哈希前50位: {str(user_dict.get('hashed_password', ''))[:50]}...")
        
        # 验证密码
        stored_hash = user_dict.get('hashed_password', '')
        if pwd_context.verify('admin123', stored_hash):
            print("   ✓ 密码验证成功: admin123")
        else:
            print("   ✗ 密码验证失败")
            print("   尝试重新设置密码...")
            
            # 更新密码
            new_hash = pwd_context.hash('admin123')
            db.execute(
                text("UPDATE users SET hashed_password = :hash WHERE username = 'admin'"),
                {'hash': new_hash}
            )
            db.commit()
            print("   ✓ 密码已重新设置为: admin123")
    else:
        print("   ✗ 未找到创建的admin用户")
    
    print("\n6. 查看所有用户...")
    result = db.execute(text("SELECT username, email, created_at FROM users"))
    all_users = result.fetchall()
    print(f"   总用户数: {len(all_users)}")
    for u in all_users:
        print(f"     {u[0]} ({u[1]}) - {u[2]}")
        
except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()
    db.rollback()
finally:
    db.close()
