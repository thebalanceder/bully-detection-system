"""
数据加密和脱敏
"""
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import base64
import os
from dotenv import load_dotenv
import cv2
import numpy as np
from PIL import Image
from io import BytesIO

load_dotenv()

ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", "your-32-byte-encryption-key-here-12345678")


def get_encryption_key(password: bytes) -> bytes:
    """从密码派生加密密钥"""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=b'bullying_prevention_salt',
        iterations=100000,
        backend=default_backend()
    )
    key = base64.urlsafe_b64encode(kdf.derive(password))
    return key


# 初始化加密器
_encryption_key_bytes = ENCRYPTION_KEY.encode()[:32].ljust(32, b'0')
_fernet_key = base64.urlsafe_b64encode(_encryption_key_bytes)
cipher = Fernet(_fernet_key)


def encrypt_data(data: str) -> str:
    """加密字符串数据"""
    return cipher.encrypt(data.encode()).decode()


def decrypt_data(encrypted_data: str) -> str:
    """解密字符串数据"""
    return cipher.decrypt(encrypted_data.encode()).decode()


def encrypt_file(file_path: str, output_path: str) -> None:
    """加密文件"""
    with open(file_path, 'rb') as f:
        data = f.read()
    encrypted_data = cipher.encrypt(data)
    with open(output_path, 'wb') as f:
        f.write(encrypted_data)


def decrypt_file(encrypted_file_path: str, output_path: str) -> None:
    """解密文件"""
    with open(encrypted_file_path, 'rb') as f:
        encrypted_data = f.read()
    decrypted_data = cipher.decrypt(encrypted_data)
    with open(output_path, 'wb') as f:
        f.write(decrypted_data)


def blur_faces_in_video(video_path: str, output_path: str, allowed_faces: list = None):
    """对视频中非相关人员面部进行模糊处理"""
    cap = cv2.VideoCapture(video_path)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    # 加载人脸检测模型（简化版，实际应使用更准确的模型）
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)
        
        for (x, y, w, h) in faces:
            # 这里应该实现人脸识别逻辑，判断是否为相关人员
            # 简化处理：对所有检测到的人脸进行模糊
            roi = frame[y:y+h, x:x+w]
            blurred_roi = cv2.GaussianBlur(roi, (99, 99), 30)
            frame[y:y+h, x:x+w] = blurred_roi
        
        out.write(frame)
    
    cap.release()
    out.release()


def blur_faces_in_image(image_path: str, output_path: str, allowed_faces: list = None):
    """对图片中非相关人员面部进行模糊处理"""
    img = cv2.imread(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    faces = face_cascade.detectMultiScale(gray, 1.1, 4)
    
    for (x, y, w, h) in faces:
        roi = img[y:y+h, x:x+w]
        blurred_roi = cv2.GaussianBlur(roi, (99, 99), 30)
        img[y:y+h, x:x+w] = blurred_roi
    
    cv2.imwrite(output_path, img)


def mask_sensitive_info(text: str, mask_char: str = '*') -> str:
    """脱敏敏感信息"""
    # 脱敏学号、身份证号等
    # 简化实现
    if len(text) > 4:
        return text[:2] + mask_char * (len(text) - 4) + text[-2:]
    return mask_char * len(text)

