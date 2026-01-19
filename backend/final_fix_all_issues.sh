#!/bin/bash
echo "=== 修复所有问题 ==="

cd /mnt/c/Users/小张/data/bullying_prevention_system/backend

echo "1. 修复安全模块导入..."
cat > app/security/__init__.py << 'INIT_EOF'
# 安全包初始化
from .auth import (
    verify_password,
    get_password_hash,
    create_access_token,
    get_current_user,
    RoleChecker,
    check_resource_access,
    oauth2_scheme,
    SECRET_KEY,
    ALGORITHM,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    pwd_context
)

__all__ = [
    "verify_password",
    "get_password_hash",
    "create_access_token",
    "get_current_user",
    "RoleChecker",
    "check_resource_access",
    "oauth2_scheme",
    "SECRET_KEY",
    "ALGORITHM",
    "ACCESS_TOKEN_EXPIRE_MINUTES",
    "pwd_context"
]
INIT_EOF

echo "2. 修复数据库用户角色..."
python3 -c "
import sys
sys.path.append('.')
from app.models.database import SessionLocal
from sqlalchemy import text

db = SessionLocal()
try:
    # 检查并修复用户角色
    result = db.execute(text('SELECT id, username, role FROM users'))
    users = result.fetchall()
    
    for user in users:
        if user[2] and user[2] != user[2].upper():
            new_role = user[2].upper()
            print(f'修复用户 {user[1]} 的角色: {user[2]} -> {new_role}')
            db.execute(
                text('UPDATE users SET role = :new_role WHERE id = :id'),
                {'new_role': new_role, 'id': user[0]}
            )
    
    db.commit()
    print('用户角色修复完成')
    
except Exception as e:
    print(f'错误: {e}')
    db.rollback()
finally:
    db.close()
"

echo -e "\n3. 测试导入..."
python3 -c "
try:
    from app.security import verify_password, create_access_token
    print('  ✓ 安全模块导入成功')
except ImportError as e:
    print(f'  ✗ 导入失败: {e}')
"

echo -e "\n4. 重启后端服务..."
echo "请按 Ctrl+C 停止当前后端，然后运行: python main.py"
echo -e "\n5. 测试登录..."
echo "运行以下命令测试:"
echo "curl -X POST \"http://localhost:8000/api/auth/login\" \\"
echo "  -H \"Content-Type: application/x-www-form-urlencoded\" \\"
echo "  -d \"username=admin&password=admin123\""
