"""Bot do Telegram: Guia Turístico da Rota das Emoções (Parnaíba-PI)."""
import functools
import logging
import os
from html import escape

import requests
import telebot
from dotenv import load_dotenv
from telebot.types import (CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup,
                           KeyboardButton, ReplyKeyboardMarkup)

import lugares
from mapas import link_maps

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("bot")

bot = telebot.TeleBot(os.environ["TELEGRAM_TOKEN"], parse_mode="HTML")

BTN_PONTOS = "🏖️ Pontos Turísticos"
BTN_COMERCIO = "🤝 Comércio Local"
BTN_ROTEIROS = "🗺️ Roteiros"
BTN_PERTO = "📍 Perto de mim"
BTN_AJUDA = "❓ Ajuda"

LIMITE_LEGENDA = 1024    # limite do Telegram para legenda de foto
LIMITE_CALLBACK = 64     # limite do Telegram para callback_data (bytes)


def menu_principal():
    teclado = ReplyKeyboardMarkup(resize_keyboard=True)
    teclado.row(BTN_PONTOS, BTN_COMERCIO)
    teclado.row(BTN_ROTEIROS, KeyboardButton(BTN_PERTO, request_location=True))
    teclado.row(BTN_AJUDA)
    return teclado


def protegido(handler):
    """Evita que um erro em uma mensagem derrube o bot e avisa o usuário."""
    @functools.wraps(handler)
    def envoltorio(evento):
        chat_id = evento.message.chat.id if isinstance(evento, CallbackQuery) else evento.chat.id
        try:
            handler(evento)
        except requests.RequestException:
            log.exception("Falha ao consultar o Google em %s", handler.__name__)
            bot.send_message(chat_id, "Não consegui consultar o Google Maps agora. Tente de novo em instantes.")
        except Exception:
            log.exception("Erro em %s", handler.__name__)
            bot.send_message(chat_id, "Ops, algo deu errado. Tente de novo ou use /menu.")
    return envoltorio


def formatar_numero(numero):
    return f"{numero:,}".replace(",", ".")


def teclado_cidades(categoria):
    teclado = InlineKeyboardMarkup()
    for indice, cidade in enumerate(lugares.CIDADES):
        teclado.add(InlineKeyboardButton(cidade, callback_data=f"cid:{categoria}:{indice}"))
    return teclado


# ---------- Comandos ----------

@bot.message_handler(commands=["start", "menu"])
@protegido
def cmd_start(mensagem):
    nome = escape(mensagem.from_user.first_name or "viajante")
    bot.send_message(
        mensagem.chat.id,
        f"Olá, {nome}! 👋\n\nSou o <b>Guia da Rota das Emoções</b>, seu guia turístico de "
        "Parnaíba-PI e região, do Delta do Parnaíba aos Lençóis Maranhenses e Jericoacoara.\n\n"
        "Mostro os lugares mais bem avaliados no Google. Escolha uma opção no menu abaixo.",
        reply_markup=menu_principal(),
    )


@bot.message_handler(commands=["ajuda"])
@bot.message_handler(func=lambda m: m.text == BTN_AJUDA)
@protegido
def cmd_ajuda(mensagem):
    bot.send_message(
        mensagem.chat.id,
        "<b>Como usar</b>\n\n"
        f"{BTN_PONTOS}: os pontos turísticos mais bem avaliados de cada cidade\n"
        f"{BTN_COMERCIO}: restaurantes, pousadas, passeios e artesanato mais bem avaliados\n"
        f"{BTN_ROTEIROS}: sugestões de roteiro\n"
        f"{BTN_PERTO}: compartilhe sua localização e veja o que há por perto\n\n"
        "/menu mostra o menu de novo.",
        reply_markup=menu_principal(),
    )


# ---------- RF01 e RF03: menus ----------

@bot.message_handler(func=lambda m: m.text == BTN_PONTOS)
@protegido
def menu_pontos(mensagem):
    bot.send_message(mensagem.chat.id, "Escolha a cidade:", reply_markup=teclado_cidades("pontos"))


@bot.message_handler(func=lambda m: m.text == BTN_COMERCIO)
@protegido
def menu_comercio(mensagem):
    teclado = InlineKeyboardMarkup()
    for chave, (rotulo, _) in lugares.CATEGORIAS.items():
        if chave != "pontos":
            teclado.add(InlineKeyboardButton(rotulo, callback_data=f"cat:{chave}"))
    bot.send_message(
        mensagem.chat.id,
        "Conheça e apoie os pequenos empreendedores da região. Escolha uma categoria:",
        reply_markup=teclado,
    )


@bot.callback_query_handler(func=lambda c: c.data.startswith("cat:"))
@protegido
def escolher_cidade(chamada):
    bot.answer_callback_query(chamada.id)
    categoria = chamada.data.split(":", 1)[1]
    bot.send_message(chamada.message.chat.id, "Escolha a cidade:", reply_markup=teclado_cidades(categoria))


# ---------- RF01 e RF03: lista dos mais bem avaliados ----------

@bot.callback_query_handler(func=lambda c: c.data.startswith("cid:"))
@protegido
def listar_lugares(chamada):
    bot.answer_callback_query(chamada.id)
    _, categoria, indice = chamada.data.split(":")
    cidade = lugares.CIDADES[int(indice)]
    rotulo = lugares.CATEGORIAS[categoria][0]
    chat_id = chamada.message.chat.id

    bot.send_chat_action(chat_id, "typing")
    resultado = lugares.melhores_avaliados(categoria, cidade)
    if not resultado:
        bot.send_message(chat_id, f"Não encontrei {rotulo.lower()} bem avaliados em {cidade}.")
        return

    teclado = InlineKeyboardMarkup()
    for lugar in resultado:
        callback = f"lug:{lugar['id']}"
        if len(callback.encode()) <= LIMITE_CALLBACK:
            teclado.add(InlineKeyboardButton(f"⭐ {lugar['nota']:.1f} · {lugar['nome']}", callback_data=callback))
    bot.send_message(
        chat_id,
        f"<b>{rotulo} mais bem avaliados em {escape(cidade)}</b>\n<i>Fonte: Google Maps</i>",
        reply_markup=teclado,
    )


@bot.callback_query_handler(func=lambda c: c.data.startswith("lug:"))
@protegido
def mostrar_lugar(chamada):
    bot.answer_callback_query(chamada.id)
    chat_id = chamada.message.chat.id
    lugar = lugares.obter(chamada.data.split(":", 1)[1])
    if not lugar:
        bot.send_message(chat_id, "Essa lista expirou. Faça a busca de novo pelo menu.", reply_markup=menu_principal())
        return

    texto = (
        f"<b>{escape(lugar['nome'])}</b>\n"
        f"⭐ {lugar['nota']:.1f} ({formatar_numero(lugar['avaliacoes'])} avaliações no Google)\n"
        f"📍 {escape(lugar['endereco'])}"
    )
    if lugar["telefone"]:
        texto += f"\n📞 {escape(lugar['telefone'])}"
    if lugar["site"]:
        texto += f"\n🌐 <a href=\"{escape(lugar['site'])}\">Site</a>"

    bot.send_chat_action(chat_id, "upload_photo")
    foto, credito = lugares.url_foto(lugar)
    if credito:
        texto += f"\n\n<i>{escape(credito)}</i>"

    enviado = False
    if foto:
        try:
            if len(texto) <= LIMITE_LEGENDA:
                bot.send_photo(chat_id, foto, caption=texto)
            else:
                bot.send_photo(chat_id, foto)
                bot.send_message(chat_id, texto)
            enviado = True
        except telebot.apihelper.ApiTelegramException as erro:
            log.warning("Foto falhou para %s: %s", lugar["nome"], erro)
    if not enviado:
        bot.send_message(chat_id, texto)

    botao_mapa = InlineKeyboardMarkup()
    url_mapa = lugar["maps_url"] or link_maps(lugar["lat"], lugar["lng"])
    botao_mapa.add(InlineKeyboardButton("🗺️ Abrir no Google Maps", url=url_mapa))
    bot.send_location(chat_id, lugar["lat"], lugar["lng"], reply_markup=botao_mapa)


# ---------- Em construção (etapas 4 e 5) ----------

@bot.message_handler(func=lambda m: m.text == BTN_ROTEIROS)
@bot.message_handler(content_types=["location"])
@protegido
def em_construcao(mensagem):
    bot.send_message(mensagem.chat.id, "🚧 Esta função está em construção. Em breve!")


@bot.message_handler(content_types=["text"])
@protegido
def texto_livre(mensagem):
    # Etapa 4: aqui entra a resposta da IA (DeepSeek via OpenRouter).
    bot.send_message(
        mensagem.chat.id,
        "Em breve vou responder perguntas livres com inteligência artificial. "
        "Por enquanto, use o menu abaixo. 👇",
        reply_markup=menu_principal(),
    )


if __name__ == "__main__":
    if not os.getenv("GOOGLE_MAPS_API_KEY"):
        raise SystemExit("Defina GOOGLE_MAPS_API_KEY no .env: os lugares vêm do Google Places.")
    log.info("Bot iniciado.")
    bot.infinity_polling(timeout=20, long_polling_timeout=20)
