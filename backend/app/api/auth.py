"""
认证相关API
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from app.models.database import get_db
from app.models.models import User
from app.schemas.schemas import Token, UserCreate, UserResponse
from app.security.auth import (
    verify_password,
    get_password_hash,
    create_access_token,
    get_current_user,
    ACCESS_TOKEN_EXPIRE_MINUTES
)
from app.services.audit_service import create_audit_log
from fastapi import Request

router = APIRouter(tags=["认证"])


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
    request: Request = None
):
    """用户登录"""
    # 使用原始SQL查询避免JSON字段解析问题
    from sqlalchemy import text
    try:
        result = db.execute(
            text("SELECT id, username, email, hashed_password, full_name, role, is_active FROM users WHERE username = :username"),
            {"username": form_data.username}
        )
        row = result.fetchone()
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # 从查询结果构建用户信息
        user_id, username, email, hashed_password, full_name, role_str, is_active = row
        
        # 验证密码
        if not verify_password(form_data.password, hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        if not is_active:
            raise HTTPException(status_code=400, detail="用户已被禁用")
        
        # 创建访问令牌
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": username}, expires_delta=access_token_expires
        )
        
        # 记录登录日志（使用用户ID）
        try:
            create_audit_log(
                db=db,
                user_id=user_id,
                action="用户登录",
                resource_type="auth",
                request=request
            )
        except:
            pass  # 如果日志记录失败，不影响登录
        
        return {"access_token": access_token, "token_type": "bearer"}
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"登录过程中出错: {e}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="服务器内部错误，请检查数据库",
        )


@router.post("/register", response_model=UserResponse)
async def register(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """用户注册（仅管理员）"""
    # 检查当前用户是否为管理员
    from app.models.models import UserRole
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="仅管理员可创建用户")
    
    # 检查用户名和邮箱是否已存在
    existing_user = db.query(User).filter(
        (User.username == user_data.username) | (User.email == user_data.email)
    ).first()
    
    if existing_user:
        raise HTTPException(status_code=400, detail="用户名或邮箱已存在")
    
    # 创建新用户
    hashed_password = get_password_hash(user_data.password)
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=user_data.full_name,
        role=user_data.role,
        department=user_data.department,
        responsible_areas=user_data.responsible_areas or []
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # 记录操作日志
    create_audit_log(
        db=db,
        user_id=current_user.id,
        action="创建用户",
        resource_type="user",
        resource_id=new_user.id
    )
    
    return new_user


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """获取当前用户信息"""
    return current_user
