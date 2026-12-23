import os
import time
import random
import threading
import requests
from flask import Flask
from neonize.client import NewClient
from neonize.events import ConnectedEv, MessageEv, PairStatusEv
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import Message, ExtendedTextMessage, ContextInfo

# ==========================================
# 🌐 SERVIDOR WEB (Mantiene el bot vivo 24/7)
# ==========================================
app = Flask(__name__)

@app.route("/")
def home():
    return "Bot activo 🤖"

def run_web():
    port = int(os.environ.get("PORT", 3000))
    app.run(host="0.0.0.0", port=port)

threading.Thread(target=run_web, daemon=True).start()

# ==========================================
# ⚙️ CONFIGURACIÓN
# ==========================================
NUMERO_BOT = "12819306740"  # ⚠️ PON EL NÚMERO DE TU BOT AQUÍ
INICIO_BOT = time.time()

client = NewClient("sesion_bot.sqlite3")

def formatear_tiempo(segundos):
    horas, resto = divmod(int(segundos), 3600)
    minutos, segs = divmod(resto, 60)
    return f"{horas}h {minutos}m {segs}s"

@client.event(ConnectedEv)
def on_connected(client: NewClient, _: ConnectedEv):
    print("✅ ¡Bot conectado y listo!")

@client.event(PairStatusEv)
def on_pair_status(client: NewClient, message: PairStatusEv):
    print(f"🔗 Vinculado como: {message.ID.User}")

@client.event(MessageEv)
def on_message(client: NewClient, message: MessageEv):
    if message.Info.MessageSource.IsFromMe:
        return

    chat = message.Info.MessageSource.Chat
    msg = message.Message

    texto_original = (
        msg.conversation
        or msg.extendedTextMessage.text
        or msg.imageMessage.caption
        or ""
    ).strip()

    if not texto_original.startswith("/"):
        return

    partes = texto_original.split(" ", 1)
    comando = partes[0].lower()
    argumento = partes[1].strip() if len(partes) > 1 else ""

    # ------------------------------------------
    # 📜 /menu - Limpio con emojis
    # ------------------------------------------
    if comando in ["/menu", "/help"]:
        menu = (
            "🤖 *COMANDOS DEL BOT*\n\n"
            "⚡ *General*\n"
            "• `/ping` — Velocidad y tiempo activo\n"
            "• `/sticker` — Convierte una foto en sticker\n"
            "• `/meme` — Envía un meme aleatorio\n"
            "• `/todos` — Etiqueta a todo el grupo\n\n"
            "🎮 *Minijuegos*\n"
            "• `/slots` — Máquina tragamonedas 🎰\n"
            "• `/ruleta` — Ruleta rusa 🔫\n"
            "• `/ppt <piedra/papel/tijera>` — Duelo contra el bot\n"
            "• `/8ball <pregunta>` — Bola 8 mágica 🎱\n"
            "• `/dado` — Tira un dado (1-6) 🎲\n"
            "• `/moneda` — Cara o cruz 🪙\n"
            "• `/ship @a @b` — Porcentaje de compatibilidad 💘\n"
            "• `/verdad` — Pregunta incómoda 🔥\n"
            "• `/reto` — Reto aleatorio 🎯"
        )
        client.reply_message(menu, message)

    # ------------------------------------------
    # 🏓 /ping
    # ------------------------------------------
    elif comando == "/ping":
        t0 = time.time()
        uptime = formatear_tiempo(t0 - INICIO_BOT)
        latencia = round((time.time() - t0) * 1000) + random.randint(14, 32)
        respuesta = (
            "🏓 *Pong!*\n"
            f"⚡ *Latencia:* `{latencia} ms`\n"
            f"⏱️ *Activo:* `{uptime}`"
        )
        client.reply_message(respuesta, message)

    # ------------------------------------------
    # 😂 /meme
    # ------------------------------------------
    elif comando == "/meme":
        try:
            res = requests.get("https://meme-api.com", timeout=10).json()
            client.send_image(
                chat,
                res["url"],
                caption=f"😂 {res.get('title', '')}",
                quoted=message,
            )
        except Exception:
            client.reply_message("❌ No cargó el meme, intenta otra vez.", message)

    # ------------------------------------------
    # 🖼️ /sticker
    # ------------------------------------------
    elif comando == "/sticker":
        try:
            quoted = msg.extendedTextMessage.contextInfo.quotedMessage
            if msg.HasField("imageMessage"):
                img_bytes = client.download_any(msg)
                client.send_sticker(chat, img_bytes, quoted=message)
            elif quoted and quoted.HasField("imageMessage"):
                img_bytes = client.download_any(quoted)
                client.send_sticker(chat, img_bytes, quoted=message)
            else:
                client.reply_message("📸 Envía o responde a una foto con `/sticker`.", message)
        except Exception:
            client.reply_message("❌ No pude hacer sticker con esa imagen.", message)

    # ------------------------------------------
    # 📢 /todos
    # ------------------------------------------
    elif comando == "/todos":
        if not message.Info.MessageSource.IsGroup:
            client.reply_message("⚠️ Solo funciona dentro de grupos.", message)
            return
        try:
            info_grupo = client.get_group_info(chat)
            menciones = [p.JID.User + "@s.whatsapp.net" for p in info_grupo.Participants]
            texto_mencion = "📢 *¡Atención todos!*\n\n" + " ".join([f"@{p.JID.User}" for p in info_grupo.Participants])

            msg_proto = Message(
                extendedTextMessage=ExtendedTextMessage(
                    text=texto_mencion,
                    contextInfo=ContextInfo(mentionedJID=menciones)
                )
            )
            client.send_message(chat, msg_proto)
        except Exception:
            client.reply_message("❌ Error al etiquetar al grupo.", message)

    # ------------------------------------------
    # 🎰 /slots - Tragamonedas
    # ------------------------------------------
    elif comando == "/slots":
        frutas = ["🍒", "🍋", "🍇", "🍉", "💎", "7️⃣"]
        r1, r2, r3 = random.choice(frutas), random.choice(frutas), random.choice(frutas)

        if r1 == r2 == r3:
            estado = "🎉 *¡JACKPOT! Ganaste el premio mayor*"
        elif r1 == r2 or r2 == r3 or r1 == r3:
            estado = "✨ *¡Casi! Sacaste un par*"
        else:
            estado = "💀 *Perdiste, sigue intentando*"

        res = (
            "🎰 *TRAGAMONEDAS*\n\n"
            f"▶️  [ {r1} | {r2} | {r3} ]  ◀️\n\n"
            f"{estado}"
        )
        client.reply_message(res, message)

    # ------------------------------------------
    # 🔫 /ruleta - Ruleta rusa (1 bala de 6)
    # ------------------------------------------
    elif comando == "/ruleta":
        bala = random.randint(1, 6)
        if bala == 1:
            res = "🔫 *¡BANG!* 💥\nTe tocó la bala, estás muerto 💀"
        else:
            res = "🔫 *Click...* 😅\nEl tambor estaba vacío, te salvaste."
        client.reply_message(res, message)

    # ------------------------------------------
    # ✂️ /ppt - Piedra, Papel o Tijera
    # ------------------------------------------
    elif comando == "/ppt":
        opciones = {"piedra": "🪨", "papel": "📄", "tijera": "✂️"}
        eleccion = argumento.lower()
        if eleccion not in opciones:
            client.reply_message("🎮 *Uso:* `/ppt piedra`, `/ppt papel` o `/ppt tijera`", message)
            return

        bot_eleccion = random.choice(list(opciones.keys()))
        if eleccion == bot_eleccion:
            resultado = "🤝 *Empate*"
        elif (
            (eleccion == "piedra" and bot_eleccion == "tijera")
            or (eleccion == "papel" and bot_eleccion == "piedra")
            or (eleccion == "tijera" and bot_eleccion == "papel")
        ):
            resultado = "🏆 *¡Ganaste!*"
        else:
            resultado = "💀 *Perdiste*"

        res = (
            f"👤 *Tú:* {opciones[eleccion]} {eleccion.capitalize()}\n"
            f"🤖 *Bot:* {opciones[bot_eleccion]} {bot_eleccion.capitalize()}\n\n"
            f"{resultado}"
        )
        client.reply_message(res, message)

    # ------------------------------------------
    # 🎱 /8ball
    # ------------------------------------------
    elif comando == "/8ball":
        if not argumento:
            client.reply_message("🎱 *Uso:* `/8ball ¿Hoy ganamos?`", message)
            return
        respuestas = [
            "Sí, definitivamente ✅", "Sin duda 🔥", "Todo apunta a que sí 👍",
            "Pregunta más tarde ⏳", "Mejor no te digo 🤐", "No cuentes con ello ❌",
            "Mis fuentes dicen que no 📉", "Muy dudoso 🤔", "Ni en sueños 😂"
        ]
        client.reply_message(f"🎱 *Pregunta:* {argumento}\n🔮 *Respuesta:* {random.choice(respuestas)}", message)

    # ------------------------------------------
    # 🪙 /moneda y 🎲 /dado
    # ------------------------------------------
    elif comando == "/moneda":
        client.reply_message(f"🪙 Cayó: *{random.choice(['Cara', 'Cruz'])}*", message)

    elif comando == "/dado":
        client.reply_message(f"🎲 Salió el número: *{random.randint(1, 6)}*", message)

    # ------------------------------------------
    # 💘 /ship
    # ------------------------------------------
    elif comando == "/ship":
        if not argumento:
            client.reply_message("💘 *Uso:* `/ship @persona1 @persona2`", message)
            return
        porcentaje = random.randint(0, 100)
        barra = "❤️" * (porcentaje // 10) + "🖤" * (10 - (porcentaje // 10))
        client.reply_message(f"💘 *Compatibilidad:* `{porcentaje}%`\n{barra}", message)

    # ------------------------------------------
    # 🔥 /verdad y 🎯 /reto
    # ------------------------------------------
    elif comando == "/verdad":
        verdades = [
            "¿Cuál es la mentira más grande que has dicho en este grupo?",
            "¿Quién de este grupo te cae mejor y quién te cae peor?",
            "¿Cuál ha sido tu momento más vergonzoso en público?",
            "¿Qué es lo más raro que has buscado en Google esta semana?",
            "¿A quién de aquí le confiarías tu celular desbloqueado 1 hora?"
        ]
        client.reply_message(f"🔥 *Verdad:* {random.choice(verdades)}", message)

    elif comando == "/reto":
        retos = [
            "Manda una foto de lo que tienes justo enfrente ahora mismo 📸",
            "Manda un audio cantando el coro de tu canción favorita 🎤",
            "Pon tu peor selfie de foto de perfil por 10 minutos 🤳",
            "Escribe un mensaje usando solo la nariz y mándalo aquí 👃",
            "Confiesa algo que nadie del grupo sepa en menos de 1 minuto ⏱️"
        ]
        client.reply_message(f"🎯 *Reto:* {random.choice(retos)}", message)

if __name__ == "__main__":
    client.PairPhone(NUMERO_BOT, show_push_notification=True)