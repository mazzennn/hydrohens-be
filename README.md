# Hydrohens Backend

Backend API untuk **Hydrohens**, sistem monitoring kualitas air berbasis IoT. ESP32 mengirim data sensor (pH, TDS, kekeruhan, suhu) lewat WebSocket. Server menyimpannya ke MongoDB, menilai kelayakan air dengan **fuzzy logic**, lalu meneruskan hasilnya ke aplikasi mobile.

Aplikasi mobile ada di repo terpisah: [hydrohens-app](https://github.com/mazzennn/hydrohens-app).

## Fitur

- Registrasi, login, dan ganti password (JWT + bcrypt)
- WebSocket dua arah antara ESP32 dan aplikasi
- Penilaian kelayakan air dengan fuzzy logic (pH, TDS, kekeruhan)
- Keran pembuangan otomatis: kalau nilai fuzzy < 5, server mengirim perintah `open_valve` ke ESP32
- Kontrol switch dan selector dari aplikasi
- Laporan rata-rata, nilai tertinggi, dan nilai terendah per jam/hari, plus data untuk grafik
- Unduh riwayat data sebagai CSV
- Penghapusan otomatis data yang lebih lama dari 30 hari (setiap hari pukul 05:00)

## Teknologi

FastAPI · Uvicorn · MongoDB (pymongo) · scikit-fuzzy · python-jose · bcrypt · APScheduler

## Struktur

```
├── main.py               # Entry point FastAPI, CORS, router
├── websocket_manager.py  # Koneksi WebSocket & handler pesan
├── config/database.py    # Koneksi MongoDB, helper, scheduler
├── fuzzy/fuzzy_logic.py  # Aturan fuzzy kelayakan air
├── routes/
│   ├── route.py          # Endpoint REST
│   ├── auth.py           # JWT & password
│   └── report_data.py    # Perhitungan rata-rata laporan
├── models/ · schemas/    # Model Pydantic
└── Procfile              # Perintah start untuk deploy
```

## Menjalankan

Disarankan memakai **Python 3.11**. Beberapa versi paket di `requirements.txt` belum mendukung Python yang lebih baru.

### 1. Buat virtual environment

```bash
python -m venv venv
```

Aktifkan venv:

| OS | Perintah |
|---|---|
| Linux / macOS | `source venv/bin/activate` |
| Windows | `venv\Scripts\activate` |

### 2. Install dependency

```bash
pip install -r requirements.txt
```

### 3. Atur MongoDB

Ubah `MONGODB_URL` di `config/database.py` supaya mengarah ke MongoDB kamu (Atlas atau lokal). Untuk MongoDB lokal lewat Docker:

```bash
docker run -d --name hydrohens-mongo -p 27017:27017 mongo:7
```

```python
MONGODB_URL = "mongodb://localhost:27017"
```

> ⚠️ Jangan commit URL yang berisi username/password. Lebih aman simpan di file `.env` (sudah diabaikan oleh `.gitignore`).

### 4. Jalankan server

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Dokumentasi interaktif (Swagger) tersedia di http://localhost:8000/docs.

Supaya aplikasi di HP bisa terhubung, isi `API_URL` dan `WS_BASE_URL` di `api.js` (repo **hydrohens-app**) dengan IP komputer yang menjalankan server:

```js
const API_URL = 'http://<ip-komputer>:8000';
const WS_BASE_URL = 'ws://<ip-komputer>:8000';
```

### Akses dari luar jaringan (ngrok)

```bash
uvicorn main:app --host 127.0.0.1 --port 8000
```

```bash
ngrok http 8000
```

Lalu pakai URL dari ngrok di `api.js` (`https://…` untuk API, `wss://…` untuk WebSocket).

## Endpoint REST

| Method | Path | Keterangan |
|---|---|---|
| POST | `/user/register` | Daftar user baru |
| POST | `/user/login` | Login (form `username` = email, `password`), mengembalikan JWT |
| GET | `/users/me` | Profil user yang sedang login 🔒 |
| POST | `/change-password` | Ganti password 🔒 |
| GET | `/validate` · `/refresh-token` | Cek / perpanjang token 🔒 |
| GET | `/switch-status-2/{uid}` | Status switch |
| GET | `/selector/{uid}` | Selector terakhir |
| GET | `/latest-data-limit/{uid}?limit=200` | Data sensor terbaru |
| GET | `/get-data-date/{uid}?filter=day\|week\|month` | Data sensor dalam rentang waktu |
| GET | `/report-data-date/{uid}?filter=…` | Rata-rata, tertinggi, terendah per sensor |
| GET | `/report-data-graph/{uid}?filter=…` | Rata-rata per jam (day) atau per hari (week/month) |
| GET | `/download-data/{uid}?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD` | Unduh CSV |
| GET | `/test` | Cek koneksi |

🔒 = butuh header `Authorization: Bearer <token>`.

## WebSocket

```
ws://<host>:8000/ws/{uid}?source=esp32      # dari perangkat
ws://<host>:8000/ws/{uid}?source=aplikasi   # dari aplikasi
```

`uid` adalah id user di MongoDB. Format pesan (JSON):

```jsonc
// Data sensor dari ESP32
{ "type": "monitoring", "main_sensors": { "pH": 7.1, "TDS": 350, "turbidity": 2.4, "temperature": 27.5 } }

// Kontrol switch dari aplikasi
{ "type": "control", "switches": [{ "id": "switch1", "status": true }] }

// Mode Smart Drinker dari ESP32 (automatic / manual)
{ "type": "selector", "selector": "automatic" }
```

Untuk data `monitoring`, server menyimpan data ke MongoDB, menghitung nilai `quality` (0–10) dengan fuzzy logic, meneruskannya ke aplikasi, dan mengirim `{"action": "open_valve", "status": "true" | "false"}` ke ESP32.
