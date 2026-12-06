#!/usr/bin/env python3
"""tele_reader.py — Pembaca Telegram read-only untuk akun sendiri.

Membaca dialog dan pesan Telegram (mis. grup "Airdrop Finder") lewat
Telegram API resmi (Telethon / MTProto), TANPA mengirim pesan apa pun.

Perintah:
    python3 tele_reader.py --list
    python3 tele_reader.py --read "Airdrop Finder" [--limit 20]
    python3 tele_reader.py --search "Airdrop Finder" vAPI [--limit 20]

Setup sekali saja (lihat README.md):
    1. Buat API app di https://my.telegram.org -> dapat api_id & api_hash.
    2. Isi file .env (lihat .env.example) atau set environment variable
       TELEGRAM_API_ID dan TELEGRAM_API_HASH.
    3. Jalankan perintah apa pun: login pertama akan minta nomor HP dan
       kode login yang dikirim Telegram ke aplikasi Telegram kamu.
       Session tersimpan di ~/.config/telegram-auto-connect/session.session
       (mode 0600) dan login berikutnya tidak perlu kode lagi.

Keamanan: file session = akses penuh ke akun Telegram. JANGAN pernah
di-commit, dibagikan, atau di-screenshot. Repo ini publik.
"""

import argparse
import asyncio
import os
import sys
from datetime import datetime, timezone

from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError
from telethon.tl.types import Channel, Chat, User

import config


def _fmt_time(dt):
    """Tampilkan waktu pesan dalam WIB (Asia/Jakarta, UTC+7)."""
    if dt is None:
        return "-"
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    wib = dt.astimezone(timezone.utc).timestamp() + 7 * 3600
    return datetime.fromtimestamp(wib, tz=timezone.utc).strftime("%d %b %Y %H:%M")


def _describe_entity(entity):
    """Nama tampilan untuk user/group/channel."""
    if isinstance(entity, User):
        name = " ".join(p for p in (entity.first_name, entity.last_name) if p)
        handle = f"@{entity.username}" if entity.username else ""
        return (name or "Tanpa nama"), handle, "user"
    if isinstance(entity, (Channel, Chat)):
        handle = f"@{entity.username}" if getattr(entity, "username", None) else ""
        kind = "channel" if isinstance(entity, Channel) else "grup"
        return entity.title or "Tanpa judul", handle, kind
    return str(entity), "", "?"


def _print_message(msg, show_chat=False):
    sender = ""
    if msg.sender:
        name, handle, _ = _describe_entity(msg.sender)
        sender = f"{name} {handle}".strip()
    elif msg.sender_id:
        sender = f"id:{msg.sender_id}"
    text = (msg.text or "").replace("\n", " ")
    if len(text) > 500:
        text = text[:500] + " [...]"
    if msg.media and not msg.text:
        text = f"[media: {type(msg.media).__name__}]"
    elif msg.media:
        text += f"  [media: {type(msg.media).__name__}]"
    chat = ""
    if show_chat and msg.chat:
        chat_name, _, _ = _describe_entity(msg.chat)
        chat = f" | {chat_name}"
    print(f"[{_fmt_time(msg.date)}]{chat} {sender}: {text}")


def _get_client():
    api_id, api_hash = config.get_api_credentials()
    session_path = config.get_session_path()
    client = TelegramClient(
        str(session_path), api_id, api_hash, proxy=config.get_proxy()
    )
    return client


async def _ensure_login(client):
    """Login interaktif (hanya saat pertama kali / session tidak valid).

    Nomor HP dibaca dari env TELEGRAM_PHONE, kalau tidak ada ditanya
    lewat input. Kode login dikirim Telegram ke aplikasi Telegram dan
    dimasukkan lewat input. Kalau akun memakai verifikasi 2 langkah,
    password dibaca dari env TELEGRAM_2FA_PASSWORD atau ditanya (getpass).
    """
    await client.connect()
    if await client.is_user_authorized():
        return
    print("Belum login. Login pertama ke akun Telegram kamu.")
    phone = os.environ.get("TELEGRAM_PHONE") or input("Nomor HP (format +62...): ").strip()
    await client.sign_in(phone=phone)
    code = input("Kode login dari aplikasi Telegram: ").strip()
    try:
        await client.sign_in(phone=phone, code=code)
    except SessionPasswordNeededError:
        import getpass

        password = os.environ.get("TELEGRAM_2FA_PASSWORD") or getpass.getpass(
            "Password verifikasi 2 langkah: "
        )
        await client.sign_in(password=password)
    config.secure_session_file()


async def cmd_list(client):
    dialogs = await client.get_dialogs(limit=200)
    print(f"{'ID':>15}  {'TIPE':<8} {'NAMA':<40} {'UNREAD':>6}")
    print("-" * 75)
    for d in dialogs:
        name, handle, kind = _describe_entity(d.entity)
        display = f"{name} {handle}".strip()
        print(f"{d.id:>15}  {kind:<8} {display[:40]:<40} {d.unread_count:>6}")
    print(f"\nTotal: {len(dialogs)} dialog.")


async def _resolve_chat(client, query):
    """Cari chat dari query: id angka, @username, judul persis, lalu substring.

    Mengembalikan entity. Kalau ada beberapa kandidat substring, tampilkan
    daftarnya dan minta query yang lebih spesifik.
    """
    dialogs = await client.get_dialogs(limit=200)
    q = query.strip()
    q_low = q.lower().lstrip("@")
    # 1. ID angka
    try:
        chat_id = int(q)
        for d in dialogs:
            if d.id == chat_id:
                return d.entity
    except ValueError:
        pass
    # 2. username / judul persis
    for d in dialogs:
        name, handle, _ = _describe_entity(d.entity)
        if handle.lstrip("@").lower() == q_low or name.lower() == q_low:
            return d.entity
    # 3. substring judul (harus unik)
    matches = []
    for d in dialogs:
        name, _, _ = _describe_entity(d.entity)
        if q_low in name.lower():
            matches.append(d.entity)
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        print(f"Ada {len(matches)} chat yang cocok dengan '{query}':")
        for m in matches:
            name, handle, kind = _describe_entity(m)
            print(f"  - {name} {handle} ({kind}, id {m.id})")
        print("Tulis nama yang lebih spesifik.")
        sys.exit(1)
    print(f"Chat '{query}' tidak ditemukan. Coba 'python3 tele_reader.py --list'.")
    sys.exit(1)


async def cmd_read(client, chat_query, limit):
    entity = await _resolve_chat(client, chat_query)
    name, handle, kind = _describe_entity(entity)
    print(f"=== {name} {handle} ({kind}) — {limit} pesan terbaru ===\n")
    async for msg in client.iter_messages(entity, limit=limit):
        _print_message(msg)


async def cmd_search(client, chat_query, keyword, limit):
    entity = await _resolve_chat(client, chat_query)
    name, handle, kind = _describe_entity(entity)
    print(f"=== Cari '{keyword}' di {name} {handle} ({kind}) ===\n")
    found = 0
    async for msg in client.iter_messages(entity, limit=200, search=keyword):
        _print_message(msg)
        found += 1
        if found >= limit:
            break
    if found == 0:
        print(f"Tidak ada pesan yang mengandung '{keyword}'.")
    else:
        print(f"\nDitemukan {found} pesan (maks {limit}).")


async def main():
    parser = argparse.ArgumentParser(
        description="Pembaca Telegram read-only (akun sendiri, tanpa kirim pesan)."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list", action="store_true", help="Daftar semua dialog/chat")
    group.add_argument("--read", metavar="CHAT", help="Baca pesan terbaru dari sebuah chat/grup")
    group.add_argument(
        "--search",
        nargs=2,
        metavar=("CHAT", "KATA"),
        help="Cari pesan berisi kata tertentu dalam sebuah chat/grup",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Jumlah pesan yang ditampilkan (default: 20)",
    )
    args = parser.parse_args()

    try:
        client = _get_client()
    except config.ConfigError as e:
        print(f"Error konfigurasi: {e}", file=sys.stderr)
        sys.exit(2)

    async with client:
        await _ensure_login(client)
        if args.list:
            await cmd_list(client)
        elif args.read:
            await cmd_read(client, args.read, args.limit)
        elif args.search:
            await cmd_search(client, args.search[0], args.search[1], args.limit)
        config.secure_session_file()


if __name__ == "__main__":
    asyncio.run(main())
