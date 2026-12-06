# telegram-auto-connect

Pembaca Telegram **read-only** untuk akun sendiri, lewat Telegram API resmi
(Telethon / MTProto). Dibuat supaya Muse bisa membaca grup Telegram Dika
(mis. "Airdrop Finder") tanpa Dika harus membagikan tab Telegram Web manual
lewat Quetta setiap kali.

**Versi 1 ini hanya membaca.** Tidak ada fitur kirim pesan, tidak ada
balas chat, tidak ada join/leave grup. Kalau suatu saat butuh kirim pesan,
itu harus ditambahkan sebagai fitur terpisah dengan persetujuan eksplisit.

## Yang dibutuhkan

- Python 3.9+ (di VM/server, atau Termux di HP Android)
- Akun Telegram (akun Dika sendiri)
- `api_id` dan `api_hash` dari https://my.telegram.org (gratis, lihat
  langkah 1 di bawah)

## Setup (sekali saja)

### 1. Buat API app di Telegram

1. Buka https://my.telegram.org di browser, login dengan nomor HP Telegram.
2. Pilih **"API development tools"**.
3. Isi form singkat (App title bebas, mis. `telegram-auto-connect`,
   Platform: pilih yang mana saja).
4. Catat **api_id** (angka) dan **api_hash** (string) yang muncul.
   Ini kredensial API kamu — perlakukan seperti password.

### 2. Install

```bash
git clone https://github.com/Andikaaja-ui/telegram-auto-connect.git
cd telegram-auto-connect
python3 -m venv .venv
source .venv/bin/activate   # di Termux/HP: sama saja
pip install -r requirements.txt
```

### 3. Isi kredensial

```bash
cp .env.example .env
```

Buka `.env` dengan editor teks, isi:

```ini
TELEGRAM_API_ID=12345678
TELEGRAM_API_HASH=isi_api_hash_kamu_di_sini
```

Atau, tanpa file `.env`, set environment variable:

```bash
export TELEGRAM_API_ID=12345678
export TELEGRAM_API_HASH=isi_api_hash_kamu_di_sini
```

### 4. Login pertama

Jalankan perintah apa pun, mis.:

```bash
python3 tele_reader.py --list
```

Saat pertama kali, script akan minta:

1. **Nomor HP** Telegram (format `+62...`) — kalau sudah diisi di
   `TELEGRAM_PHONE` di `.env`, langkah ini dilewati.
2. **Kode login** — Telegram mengirim kode ke aplikasi Telegram di HP.
   Masukkan kode itu ke terminal. Jangan berikan kode ini ke siapa pun.
3. Kalau akun memakai **verifikasi 2 langkah**, masukkan password-nya
   (atau isi `TELEGRAM_2FA_PASSWORD` di `.env`).

Setelah berhasil, session tersimpan di:

```
~/.config/telegram-auto-connect/session.session
```

Login berikutnya **tidak perlu kode lagi** — session itu yang dipakai.
Kalau session hilang/rusak, ulangi login pertama dari awal.

## Cara pakai

```bash
# Daftar semua dialog/chat (grup, channel, DM)
python3 tele_reader.py --list

# Baca 20 pesan terbaru dari sebuah grup (nama / @username / id)
python3 tele_reader.py --read "Airdrop Finder"
python3 tele_reader.py --read "Airdrop Finder" --limit 50

# Cari pesan berisi kata tertentu di dalam grup
python3 tele_reader.py --search "Airdrop Finder" vAPI
python3 tele_reader.py --search "Airdrop Finder" Galileo --limit 10
```

Waktu pesan ditampilkan dalam **WIB**.

## Peringatan keamanan — baca dulu

- **File session = akses penuh ke akun Telegram.** Siapa pun yang
  memegang file `session.session` bisa membuka akun Telegram kamu tanpa
  password. Jangan pernah mengirim, membagikan, mengunggah, atau
  men-screenshot file itu. File ini disimpan di luar folder repo
  (`~/.config/telegram-auto-connect/`) dan dibuat dengan mode `0600`
  (hanya pemilik yang bisa baca).
- **Repo ini publik.** Jangan pernah menaruh `api_id`, `api_hash`, nomor
  HP, kode login, password 2FA, atau file session ke dalam repo.
  File `.env` dan `*.session` sudah masuk `.gitignore`, tapi tetap
  periksa dengan `git status` sebelum commit apa pun.
- **Peringatan login dari Telegram itu wajar.** Saat login pertama,
  Telegram akan memberi tahu ada login baru dari lokasi/perangkat baru
  (lokasi server tempat script jalan). Itu kamu sendiri. Kalau ada login
  yang tidak kamu kenali, segera cabut session-nya di aplikasi Telegram:
  Settings → Devices → terminate session yang mencurigakan, dan buat
  ulang `api_id`/`api_hash` bila perlu.
- Script ini **read-only**. Kalau ada yang memintamu menjalankan versi
  yang bisa mengirim pesan/transfer/klik tombol atas nama kamu, jangan
  jalankan sebelum membaca kodenya dan memahami apa yang dikirim.
- **Koneksi langsung (MTProto) diblokir?** Di sebagian jaringan (mis.
  server/VM yang memaksa semua trafik lewat proxy), koneksi TCP langsung
  ke server Telegram bisa di-reset. Script ini otomatis memakai proxy
  dari environment (`https_proxy`) kalau ada, atau set sendiri:
  `TELEGRAM_PROXY=http://user:pass@host:port` di `.env`. Butuh paket
  `python-socks` (sudah ada di `requirements.txt`). Nilai proxy tidak
  pernah ditulis ke file apa pun.

## Struktur file

| File | Isi |
|---|---|
| `tele_reader.py` | CLI read-only: `--list`, `--read`, `--search` |
| `config.py` | Baca kredensial dari env/`.env`, atur path & mode session |
| `requirements.txt` | `telethon` |
| `.env.example` | Contoh isi `.env` (tanpa nilai asli) |
| `.gitignore` | Menahan `.env`, `*.session`, cache Python, venv |
| `LICENSE` | MIT |

## Lisensi

MIT — lihat `LICENSE`.
