# Market Backend

[Русский README](README.ru.md)

## 📌 Project Overview

This backend is part of a diploma project developed for  
**Rybinsk Multidisciplinary College**.

It works together with the WPF client application:

📎 Client repository: https://github.com/Nlko973/Market

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

## Ubuntu deploy through git + SSH

Backend should be deployed as a clean git project named `market-backend`.
On the server, keep it in `/opt/market-backend`, not in a generic `backend` folder.
Runtime files are intentionally ignored: `.env`, `.venv`, `data/`, SQLite DB files,
Python caches and logs.

### First deploy

```bash
sudo apt update
sudo apt install -y git python3 python3-venv
sudo mkdir -p /opt/market-backend
sudo chown "$USER":"$USER" /opt/market-backend
git clone <market-backend-repo-url> /opt/market-backend
cd /opt/market-backend
bash deploy/install_service.sh
```

If you clone the whole workspace instead of a backend-only repository, still keep
the server folder named `market-backend`:

```bash
git clone <workspace-repo-url> /opt/market-backend
cd /opt/market-backend/backend
bash deploy/install_service.sh
```

The installer creates `.env` from `.env.example`, generates a non-default
`secretKey`, installs dependencies into `.venv`, creates `data/`, and registers
the `market-backend` systemd service.

### Update deploy

```bash
cd /opt/market-backend
git pull
bash deploy/install_service.sh
```

### Useful commands

```bash
sudo systemctl status market-backend --no-pager
sudo journalctl -u market-backend -f
curl http://127.0.0.1:8000/health
```

## Security

- Passwords: Argon2 hash
- Sensitive text fields: Fernet encryption
- Registration/password reset code TTL: 10 minutes
- New code invalidates previous unused code
- Used code becomes invalid immediately
- Captcha required before code sending
