import sys
sys.path.append('.')
from app.models.database import SessionLocal
from app.models.models import User
from passlib.context import CryptContext
from datetime import datetime

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

db = SessionLocal()
try:
    # 首先检查用户是否已存在
    admin = db.query(User).filter(User.username == "admin").first()
    
    if admin:
        print(f"admin用户已存在 (ID: {admin.id})")
        
        # 更新密码
        admin.hashed_password = pwd_context.hash("admin123")
        db.commit()
        print("密码已更新为: admin123")
    else:
        print("创建新的admin用户...")
        
        # 根据模型结构创建用户，去掉不存在的字段
        # 查看模型有哪些字段
        print("User模型的字段:", [column.name for column in User.__table__.columns])
        
        # 创建用户，只使用模型中存在的字段
        admin_data = {
            "username": "admin",
            "email": "admin@example.com",
            "hashed_password": pwd_context.hash("admin123"),
            "full_name": "系统管理员",
            "is_active": True,  # 假设有这个字段
            "created_at": datetime.utcnow()
        }
        
        # 过滤掉模型中不存在的字段
        valid_columns = [column.name for column in User.__table__.columns]
        filtered_data = {k: v for k, v in admin_data.items() if k in valid_columns}
        
        admin = User(**filtered_data)
        db.add(admin)
        db.commit()
        
        print("✓ 创建admin用户成功")
        print("用户名: admin")
        print("密码: admin123")
        print("使用的字段:", list(filtered_data.keys()))
        
except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()
    db.rollback()
finally:
    db.close()
