import sys
sys.path.append('.')
from app.models.database import SessionLocal
from app.models.models import User
from passlib.context import CryptContext
from datetime import datetime

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

db = SessionLocal()
try:
    # 检查是否已存在admin用户
    admin = db.query(User).filter(User.username == "admin").first()
    
    if admin:
        print(f"admin用户已存在 (ID: {admin.id})")
        print(f"用户名: {admin.username}")
        print(f"邮箱: {admin.email}")
        print(f"密码哈希: {admin.hashed_password[:60]}...")
    else:
        print("创建admin用户...")
        
        # 简单创建用户，使用模型的基本字段
        admin = User(
            username="admin",
            email="admin@example.com",
            hashed_password=pwd_context.hash("admin123"),
            full_name="系统管理员",
            created_at=datetime.utcnow()
        )
        
        # 尝试设置is_active（如果有这个字段）
        if hasattr(admin, 'is_active'):
            admin.is_active = True
        
        db.add(admin)
        db.commit()
        
        print("✓ 创建成功")
        print("用户名: admin")
        print("密码: admin123")
        
except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()
    db.rollback()
finally:
    db.close()
