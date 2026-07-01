#!/usr/bin/env python3
"""
NEXA ULTRA BOT - NexDev Mods (c) 2025
البوت العربي المتكامل للمجموعات
"""
import asyncio, aiohttp, json, time, random, os
from datetime import datetime

TOKEN = "8833802715:AAHu06_s1sN3RQ8LuogfZOLNGQXkBcuXMBI"

db = {"users":{},"groups":{},"warns":{},"notes":{},"economy":{},"marriages":{},"rep":{},"levels":{},"filters":{},"reminders":{},"custom_cmds":{},"settings":{}}
admins_cache = {}

async def api(method, **data):
    try:
        async with aiohttp.ClientSession() as s:
            async with s.post(f"https://api.telegram.org/bot{TOKEN}/{method}", json=data) as r:
                return await r.json()
    except: return {}

async def send(chat, text, reply=None):
    data = {"chat_id": chat, "text": text, "parse_mode": "Markdown"}
    if reply: data["reply_to_message_id"] = reply
    await api("sendMessage", **data)

async def reply(msg, text): await send(msg["chat"]["id"], text, msg["message_id"])

async def process(msg):
    global admins_cache
    chat_id = msg["chat"]["id"]
    chat = str(chat_id)
    user_id = msg["from"]["id"]
    user = str(user_id)
    name = msg["from"].get("first_name", "?")
    text = msg.get("text", "")
    reply_msg = msg.get("reply_to_message")
    replied_user = reply_msg["from"]["id"] if reply_msg else 0
    is_group = chat.startswith("-")

    if is_group and (chat not in admins_cache or time.time() - admins_cache.get(chat+"_t", 0) > 300):
        try:
            r = await api("getChatAdministrators", chat_id=chat_id)
            admins_cache[chat] = {a["user"]["id"] for a in r.get("result", [])}
            admins_cache[chat+"_t"] = time.time()
        except: pass

    admin = is_group and user_id in admins_cache.get(chat, set())
    db["users"][user] = {"name": name, "last": time.time()}

    if is_group:
        db["groups"][chat] = db["groups"].get(chat, {"msgs": 0})
        db["groups"][chat]["msgs"] = db["groups"].get(chat, {"msgs": 0}) + 1
        key = f"{chat}_{user}"
        lvl = db["levels"].get(key, {"xp": 0, "lvl": 1})
        lvl["xp"] += random.randint(1, 5)
        if lvl["xp"] >= lvl["lvl"] * 100:
            lvl["xp"] = 0; lvl["lvl"] += 1
            await send(chat_id, f"🎉 {name} level {lvl['lvl']}!")
        db["levels"][key] = lvl

    if "new_chat_members" in msg:
        for m in msg["new_chat_members"]:
            w = db["settings"].get(chat, {}).get("welcome", "Welcome {name}!")
            await send(chat_id, w.replace("{name}", m.get("first_name", "new")))

    if is_group and chat in db["filters"]:
        for f, r in db["filters"][chat].items():
            if f.lower() in text.lower(): await send(chat_id, r)

    if text.startswith("#") and is_group:
        n = text[1:].split()[0]
        if chat in db["notes"] and n in db["notes"][chat]:
            await send(chat_id, db["notes"][chat][n])

    if chat in db["custom_cmds"] and text in db["custom_cmds"][chat]:
        await send(chat_id, db["custom_cmds"][chat][text])

    if text == "/start":
        await reply(msg, f"⚡ Welcome {name}!\nI am Nexa Ultra Bot.\n/help")
    elif text == "/help":
        await reply(msg, "/coins /rep /level /daily /topcoins /marry /divorce /roll /joke /id /ping /time /rules /admins")
    elif text == "/coins":
        await reply(msg, f"💰 {db['economy'].get(f'{chat}_{user}', 0)} coins")
    elif text == "/rep":
        await reply(msg, f"⭐ {db['rep'].get(f'{chat}_{user}', 0)} rep")
    elif text == "/level":
        l = db["levels"].get(f"{chat}_{user}", {"xp": 0, "lvl": 1})
        await reply(msg, f"📊 Level {l['lvl']} ({l['xp']}/{l['lvl']*100} XP)")
    elif text == "/daily":
        k = f"daily_{chat}_{user}"
        last = db.get(k, 0)
        if time.time() - last < 86400:
            rem = int(86400 - (time.time() - last))
            await reply(msg, f"⏰ {rem//3600}h {(rem%3600)//60}m")
        else:
            c = random.randint(50, 200)
            db["economy"][f"{chat}_{user}"] = db["economy"].get(f"{chat}_{user}", 0) + c
            db[k] = time.time()
            await reply(msg, f"🎁 +{c} coins!")
    elif text.startswith("/give") and replied_user:
        p = text.split()
        if len(p) > 1 and p[1].isdigit():
            a = int(p[1])
            if db["economy"].get(f"{chat}_{user}", 0) >= a:
                db["economy"][f"{chat}_{user}"] -= a
                db["economy"][f"{chat}_{str(replied_user)}"] = db["economy"].get(f"{chat}_{str(replied_user)}", 0) + a
                await reply(msg, f"✅ Sent {a}")
    elif text == "/topcoins":
        items = [(k, v) for k, v in db["economy"].items() if k.startswith(f"{chat}_")]
        items.sort(key=lambda x: x[1], reverse=True)
        t = "🏆 Top:\n"
        for i, (k, v) in enumerate(items[:10]):
            u = db["users"].get(k.split("_")[1], {}).get("name", "?")
            t += f"{i+1}. {u}: {v}\n"
        await reply(msg, t)
    elif text == "/toprep":
        items = [(k, v) for k, v in db["rep"].items() if k.startswith(f"{chat}_")]
        items.sort(key=lambda x: x[1], reverse=True)
        t = "⭐ Top:\n"
        for i, (k, v) in enumerate(items[:10]):
            u = db["users"].get(k.split("_")[1], {}).get("name", "?")
            t += f"{i+1}. {u}: {v}\n"
        await reply(msg, t)
    elif text.startswith("/marry") and replied_user:
        db["marriages"][f"{chat}_{user}"] = replied_user
        db["marriages"][f"{chat}_{str(replied_user)}"] = user_id
        await reply(msg, "💍 Married!")
    elif text == "/divorce":
        p = db["marriages"].get(f"{chat}_{user}")
        if p:
            del db["marriages"][f"{chat}_{user}"]
            del db["marriages"][f"{chat}_{str(p)}"]
            await reply(msg, "💔 Divorced!")
    elif text == "/couple":
        p = db["marriages"].get(f"{chat}_{user}")
        await reply(msg, f"💍 {db['users'].get(str(p),{}).get('name','?')}" if p else "💔 Single")
    elif text == "/roll":
        await reply(msg, f"🎲 {random.randint(1,6)}")
    elif text == "/joke":
        await reply(msg, random.choice(["Why fish scared? Shark!","I told AI: be funny. It crashed."]))
    elif text == "/fact":
        await reply(msg, random.choice(["First phone: 2kg","Google: 99K searches/sec"]))
    elif text == "/id":
        await reply(msg, f"🆔 {user_id}\n💬 {chat_id}")
    elif text == "/rules":
        await reply(msg, f"📜 {db['settings'].get(chat,{}).get('rules','No rules')}")
    elif text == "/notes":
        n = db["notes"].get(chat, {})
        await reply(msg, "\n".join([f"#{k}" for k in n]) if n else "No notes")
    elif text == "/admins" and is_group:
        a = admins_cache.get(chat, set())
        t = "🛡️ Admins:\n"
        for x in a: t += f"- {db['users'].get(str(x),{}).get('name',str(x))}\n"
        await reply(msg, t)
    elif text == "/ping":
        await reply(msg, "🏓 Pong!")
    elif text == "/time":
        await reply(msg, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))

    if text.startswith("/remind"):
        p = text[8:].split(" ", 1)
        if len(p) == 2 and p[0].isdigit():
            db["reminders"][f"{user}_{time.time()+int(p[0])}"] = {"chat": chat_id, "text": p[1]}
            await reply(msg, f"⏰ {p[0]}s")

    for k in list(db["reminders"].keys()):
        pts = k.split("_")
        if len(pts) == 2 and float(pts[1]) < time.time():
            await send(db["reminders"][k]["chat"], f"⏰ {db['reminders'][k]['text']}")
            del db["reminders"][k]

    if admin:
        if text.startswith("/ban") and replied_user:
            await api("banChatMember", chat_id=chat_id, user_id=replied_user)
            await reply(msg, "🚫 Banned")
        elif text.startswith("/kick") and replied_user:
            await api("banChatMember", chat_id=chat_id, user_id=replied_user)
            await asyncio.sleep(0.5)
            await api("unbanChatMember", chat_id=chat_id, user_id=replied_user)
            await reply(msg, "👢 Kicked")
        elif text.startswith("/mute") and replied_user:
            await api("restrictChatMember", chat_id=chat_id, user_id=replied_user, until_date=int(time.time())+3600, permissions={"can_send_messages": False})
            await reply(msg, "🔇 Muted 1h")
        elif text.startswith("/unmute") and replied_user:
            await api("restrictChatMember", chat_id=chat_id, user_id=replied_user, permissions={"can_send_messages": True})
            await reply(msg, "🔈 Unmuted")
        elif text.startswith("/pin") and reply_msg:
            await api("pinChatMessage", chat_id=chat_id, message_id=reply_msg["message_id"])
            await reply(msg, "📌 Pinned")
        elif text.startswith("/setwelcome"):
            db["settings"].setdefault(chat, {})["welcome"] = text[12:].strip()
            await reply(msg, "✅ Set")
        elif text.startswith("/setrules"):
            db["settings"].setdefault(chat, {})["rules"] = text[10:].strip()
            await reply(msg, "✅ Set")
        elif text.startswith("/addfilter"):
            p = text[10:].split("|", 1)
            if len(p) == 2: db["filters"].setdefault(chat, {})[p[0].strip()] = p[1].strip(); await reply(msg, "✅")
        elif text.startswith("/addnote"):
            p = text[9:].split(" ", 1)
            if len(p) == 2: db["notes"].setdefault(chat, {})[p[0]] = p[1]; await reply(msg, f"✅ #{p[0]}")
        elif text.startswith("/addcmd"):
            p = text[8:].split(" ", 1)
            if len(p) == 2: db["custom_cmds"].setdefault(chat, {})[p[0]] = p[1]; await reply(msg, f"✅ {p[0]}")
        elif text.startswith("/warn") and replied_user:
            db["warns"].setdefault(chat, {}).setdefault(str(replied_user), 0)
            db["warns"][chat][str(replied_user)] += 1
            w = db["warns"][chat][str(replied_user)]
            await reply(msg, f"⚠️ {w}/3")
            if w >= 3:
                await api("banChatMember", chat_id=chat_id, user_id=replied_user)
                await send(chat_id, "🚫 3 warns = ban")

async def main():
    offset = 0
    async with aiohttp.ClientSession() as s:
        while True:
            try:
                async with s.get(f"https://api.telegram.org/bot{TOKEN}/getUpdates", params={"offset": offset, "timeout": 30}) as r:
                    for u in (await r.json()).get("result", []):
                        if "message" in u: await process(u["message"])
                        offset = u["update_id"] + 1
            except: await asyncio.sleep(3)

if __name__ == "__main__":
    asyncio.run(main())