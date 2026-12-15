```bash
.
├── app.py                        # Entry point (FastAPI, mount static, gắn api_v1 & web)
├── scan.py                       # Script/logic scan hiện có của bạn
├── api/
│   ├── __init__.py
│   └── v1/
│       ├── __init__.py
│       ├── router.py             # Gom các router của v1
│       └── endpoints/
│           ├── __init__.py
│           └── auth.py           # /api/v1/auth/login, /logout, /me
├── configs/
│   ├── __init__.py
│   ├── configs.py                # Biến cấu hình (SECRET_KEY, port, env...)
│   └── version.py                # Phiên bản ứng dụng
├── core/
│   ├── __init__.py
│   └── security.py               # Tạo/verify JWT & lấy user từ Header/Cookie
├── services/
│   ├── __init__.py
│   └── auth_service.py           # Xử lý xác thực tài khoản
├── web/
│   ├── __init__.py
│   └── routes.py                 # Route trả về HTML (/, /login, /dashboard)
├── templates/
│   ├── login.html                # Giao diện đăng nhập
│   └── dashboard.html            # Giao diện quản trị sau đăng nhập
├── static/
│   └── css/
│       └── style.css             # CSS dùng chung
├── utils/
│   ├── __init__.py
│   └── general.py                # Hàm tiện ích chung
├── tests/
│   └── test_auth.py              # Unit test cho API & Web
├── dockerfile
├── flake.nix
├── flake.lock
├── requirements.txt
└── readme.md
```