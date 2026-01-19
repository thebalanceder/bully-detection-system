#!/bin/bash
echo "=== 前端配置检查 ==="

cd /mnt/c/Users/小张/data/bullying_prevention_system/frontend/src

echo "1. 检查API配置:"
cat services/api.js

echo -e "\n2. 检查AuthContext主要逻辑:"
grep -n -A5 -B5 "localStorage\|setItem\|getItem" context/AuthContext.js

echo -e "\n3. 检查路由配置:"
grep -n "path\|element\|Route" components/ProtectedRoute.js

echo -e "\n4. 检查package.json依赖:"
grep -A10 "dependencies" ../package.json

echo -e "\n5. 浏览器测试（手动执行）:"
echo "在浏览器控制台中执行以下代码："
echo "
// 测试登录
fetch('http://localhost:8000/api/auth/login', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({username: 'admin', password: 'admin123'})
})
.then(r => r.json())
.then(data => {
  console.log('Token:', data.access_token);
  localStorage.setItem('token', data.access_token);
  
  // 测试获取用户信息
  return fetch('http://localhost:8000/api/auth/me', {
    headers: {'Authorization': 'Bearer ' + data.access_token}
  });
})
.then(r => r.json())
.then(user => console.log('User:', user));
"
