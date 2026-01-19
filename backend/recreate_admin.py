import sys
sys.path.append('.')
from app.models.database import SessionLocal, engine, Base
from app.models.models import User
from passlib.context import CryptContext
from datetime import datetime
from sqlalchemy import text

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

db = SessionLocal()
try:
    print("=== 重建admin用户 ===")
    
    # 1. 删除所有现有用户（清空表）
    print("1. 清空用户表...")
    db.execute(text('DELETE FROM users'))
    db.commit()
    print("   用户表已清空")
    
    # 2. 查看表结构
    print("\n2. 查看users表结构...")
    result = db.execute(text('PRAGMA table_info(users)'))
    columns_info = result.fetchall()
    for col in columns_info:
        print(f"   列 {col[1]}: 类型={col[2]}, 是否可为空={col[3]}, 默认值={col[4]}")
    
    # 3. 获取所有列名
    result = db.execute(text('SELECT * FROM users LIMIT 0'))
    column_names = [col[0] for col in result.cursor.description]
    print(f"\n   所有列名: {column_names}")
    
    # 4. 创建admin用户
    print("\n3. 创建admin用户...")
    
    # 基本数据
    user_data = {
        'username': 'admin',
        'email': 'admin@example.com',
        'hashed_password': pwd_context.hash('admin123'),
        'full_name': '系统管理员',
        'created_at': datetime.utcnow()
    }
    
    # 根据实际列名过滤数据
    filtered_data = {k: v for k, v in user_data.items() if k in column_names}
    print(f"   使用的字段: {list(filtered_data.keys())}")
    
    # 插入数据
    if 'id' in column_names:
        # 如果有自增ID，让数据库自动生成
        filtered_data.pop('id', None)
    
    columns = ', '.join(filtered_data.keys())
    placeholders = ', '.join([':' + key for key in filtered_data.keys()])
    
    insert_sql = f'INSERT INTO users ({columns}) VALUES ({placeholders})'
    db.execute(text(insert_sql), filtered_data)
    db.commit()
    
    print("   ✓ admin用户创建成功")
    print(f"   用户名: admin")
    print(f"   密码: admin123")
    
    # 5. 验证创建
    print("\n4. 验证创建的用户...")
    admin = db.query(User).filter(User.username == 'admin').first()
    if admin:
        print(f"   找到用户: {admin.username} (ID: {admin.id})")
        print(f"   邮箱: {admin.email}")
        print(f"   密码哈希前30位: {admin.hashed_password[:30]}...")
        
        # 验证密码
        if pwd_context.verify('admin123', admin.hashed_password):
            print("   ✓ 密码验证成功")
        else:
            print("   ✗ 密码验证失败")
    else:
        print("   ✗ 未找到创建的admin用户")
    
except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()
    db.rollback()
finally:
    db.close()
