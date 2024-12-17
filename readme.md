## Cara Menjalankan Backend

### Step 1: Go to Backend

Masuk ke direktori backend dari proyek Anda:

```bash
cd backend
```

### Step 2: Mengaktifkan virtual environment

```bash
venv\Scripts\activate
```

### Step 3: Install Dependecies

```bash
pip install -r requirements.txt
```

### Step 4: Update API Endpoints in api.js

```bash
const API_URL = 'http://<ip address>:8000';
const WS_BASE_URL = 'ws://<ip address>:8000';
```

### Step 5: Run the server backend

```bash
uvicorn main:app --host 0.0.0.0
```

## Cara Menjalankan Backend dengan Ngrok

### Step 1: Run the server backend

```bash
uvicorn main:app --host 127.0.0.1 --port 8000
```

### Step 2: Command Ngrok

```bash
ngrok http 8000
```
