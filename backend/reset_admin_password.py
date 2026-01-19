import sys
sys.path.append('.')
from app.models.database import SessionLocal
from app.models.models import User
from passlib.context import CryptContext
from datetime import datetime

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

db = SessionLocal()
try:
    # 查找admin用户
    admin = db.query(User).filter(User.username == "admin").first()
    
    if admin:
        print(f"找到admin用户 (ID: {admin.id})")
        
        # 重置密码为 admin123
        new_password = "admin123"
        hashed_password = pwd_context.hash(new_password)
        admin.hashed_password = hashed_password
        
        db.commit()
        print(f"密码已重置为: {new_password}")
        print(f"新的密码哈希: {hashed_password[:60]}...")
        
        # 验证密码
        if pwd_context.verify(new_password, hashed_password):
            print("✓ 密码验证成功")
        else:
            print("✗ 密码验证失败")
    else:
        print("未找到admin用户，创建新用户...")
        
        admin = User(
            username="admin",
            email="admin@example.com",
            hashed_password=pwd_context.hash("admin123"),
            full_name="系统管理员",
            is_active=True,
            is_superuser=True,
            created_at=datetime.utcnow()
        )
        db.add(admin)
        db.commit()
        print("✓ 创建admin用户成功")
        print("用户名: admin")
        print("密码: admin123")
        
except Exception as e:
    print(f"错误: {e}")
    db.rollback()
finally:
    db.close()
