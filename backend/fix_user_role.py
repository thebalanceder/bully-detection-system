import sys
sys.path.append('.')
from app.models.database import SessionLocal
from sqlalchemy import text

db = SessionLocal()
try:
    print("=== 修复用户角色 ===")
    
    # 查看当前所有用户的角色
    result = db.execute(text('SELECT id, username, role FROM users'))
    users = result.fetchall()
    
    if users:
        print('当前用户:')
        for user in users:
            print(f'  ID: {user[0]}, 用户名: {user[1]}, 角色: {user[2]}')
        
        # 修复admin用户的角色
        admin_found = False
        for user in users:
            if user[1] == 'admin' and user[2] != 'ADMIN':
                print(f"\n修复用户 {user[1]} 的角色: {user[2]} -> ADMIN")
                db.execute(
                    text("UPDATE users SET role = 'ADMIN' WHERE id = :id"),
                    {'id': user[0]}
                )
                admin_found = True
            elif user[1] == 'admin':
                print(f"\n用户 {user[1]} 的角色已经是 ADMIN，无需修改")
                admin_found = True
        
        if not admin_found:
            print("\n未找到admin用户")
    else:
        print('数据库中没有用户')
    
    db.commit()
    
    # 验证修复结果
    result = db.execute(text('SELECT username, role FROM users'))
    users = result.fetchall()
    print('\n修复后的用户角色:')
    for user in users:
        print(f'  {user[0]}: {user[1]}')
        
except Exception as e:
    print(f'错误: {e}')
    import traceback
    traceback.print_exc()
    db.rollback()
finally:
    db.close()
