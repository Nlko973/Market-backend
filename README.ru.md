# Market Backend

[English README](README.md)

## 📌 О проекте

Серверная часть дипломного проекта для  
**Рыбинского многопрофильного колледжа**.

Работает вместе с клиентским приложением на WPF:

📎 Репозиторий клиента: https://github.com/Nlko973/Market

## Локальный запуск

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

## Развёртывание на Ubuntu через Git и SSH

Серверную часть следует развёртывать как отдельный Git-проект с именем `market-backend`.
На сервере храните его в `/opt/market-backend`, а не в общей папке `backend`.
Файлы, создаваемые или используемые при запуске, намеренно исключены из Git:
`.env`, `.venv`, `data/`, базы SQLite, кеши Python и журналы.

### Первое развёртывание

```bash
sudo apt update
sudo apt install -y git python3 python3-venv
sudo mkdir -p /opt/market-backend
sudo chown "$USER":"$USER" /opt/market-backend
git clone <market-backend-repo-url> /opt/market-backend
cd /opt/market-backend
bash deploy/install_service.sh
```

Если вы клонируете всё рабочее пространство вместо отдельного репозитория серверной части, сохраните название серверной папки `market-backend`:

```bash
git clone <workspace-repo-url> /opt/market-backend
cd /opt/market-backend/backend
bash deploy/install_service.sh
```

Установщик создаёт `.env` из `.env.example`, генерирует нестандартный `secretKey`, устанавливает зависимости в `.venv`, создаёт `data/` и регистрирует службу systemd `market-backend`.

### Обновление развёрнутого приложения

```bash
cd /opt/market-backend
git pull
bash deploy/install_service.sh
```

### Полезные команды

```bash
sudo systemctl status market-backend --no-pager
sudo journalctl -u market-backend -f
curl http://127.0.0.1:8000/health
```

## Безопасность

- Пароли хешируются с помощью Argon2.
- Конфиденциальные текстовые поля шифруются с помощью Fernet.
- Код регистрации или сброса пароля действует 10 минут.
- Новый код аннулирует предыдущий неиспользованный код.
- Использованный код сразу становится недействительным.
- Перед отправкой кода требуется пройти CAPTCHA.
