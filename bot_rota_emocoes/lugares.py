"""Busca no Google Places (API New) os pontos turísticos e comércios mais bem avaliados.

Nenhum dado de lugar é cadastrado no projeto: tudo vem do Google no momento da consulta.
"""
import os

import requests

URL_BUSCA = "https://places.googleapis.com/v1/places:searchText"
URL_FOTO = "https://places.googleapis.com/v1/{nome_foto}/media"
TIMEOUT = 5

# Cidades oferecidas no menu. Edite à vontade (o texto vai direto na busca do Google).
CIDADES = [
    "Parnaíba - PI",
    "Luís Correia - PI",
    "Ilha Grande - PI",
    "Cajueiro da Praia - PI",
    "Barreirinhas - MA",
    "Jijoca de Jericoacoara - CE",
]

# chave: (rótulo no menu, termo usado na busca do Google)
CATEGORIAS = {
    "pontos": ("🏖️ Pontos turísticos", "pontos turísticos"),
    "restaurantes": ("🍽️ Restaurantes", "restaurantes"),
    "pousadas": ("🛏️ Pousadas e hotéis", "pousadas e hotéis"),
    "passeios": ("🚤 Passeios e agências", "agências de passeios turísticos"),
    "artesanato": ("🧺 Artesanato", "lojas de artesanato"),
}

MIN_NOTA = 4.0         # filtro feito pelo próprio Google
MIN_AVALIACOES = 20    # evita lugares com nota 5,0 e só duas avaliações
MAX_RESULTADOS = 8

CAMPOS = ",".join(f"places.{campo}" for campo in [
    "id", "displayName", "formattedAddress", "location", "rating", "userRatingCount",
    "googleMapsUri", "businessStatus", "photos", "nationalPhoneNumber", "websiteUri",
])

# id do Google -> lugar já convertido, para mostrar o detalhe quando o usuário clica na lista
_lugares = {}


def melhores_avaliados(categoria, cidade):
    """Lista os lugares mais bem avaliados de uma categoria na cidade. Lança requests.RequestException em caso de falha."""
    termo = CATEGORIAS[categoria][1]
    resposta = requests.post(
        URL_BUSCA,
        headers={"X-Goog-Api-Key": os.environ["GOOGLE_MAPS_API_KEY"], "X-Goog-FieldMask": CAMPOS},
        json={
            "textQuery": f"{termo} em {cidade}",
            "languageCode": "pt-BR",
            "regionCode": "BR",
            "minRating": MIN_NOTA,
        },
        timeout=TIMEOUT,
    )
    resposta.raise_for_status()
    lugares = selecionar(resposta.json().get("places", []))
    for lugar in lugares:
        _lugares[lugar["id"]] = lugar
    return lugares


def selecionar(places):
    """Converte a resposta do Google, descarta lugares fechados ou com poucas avaliações e ordena por nota."""
    lugares = []
    for place in places:
        if place.get("businessStatus", "OPERATIONAL") != "OPERATIONAL":
            continue
        if place.get("userRatingCount", 0) < MIN_AVALIACOES:
            continue
        lugares.append({
            "id": place["id"],
            "nome": place["displayName"]["text"],
            "endereco": place.get("formattedAddress", ""),
            "nota": place.get("rating", 0),
            "avaliacoes": place.get("userRatingCount", 0),
            "lat": place["location"]["latitude"],
            "lng": place["location"]["longitude"],
            "maps_url": place.get("googleMapsUri"),
            "telefone": place.get("nationalPhoneNumber"),
            "site": place.get("websiteUri"),
            "foto": place["photos"][0] if place.get("photos") else None,
        })
    lugares.sort(key=lambda l: (l["nota"], l["avaliacoes"]), reverse=True)
    return lugares[:MAX_RESULTADOS]


def obter(lugar_id):
    """Lugar de uma lista já exibida, ou None se o bot foi reiniciado desde então."""
    return _lugares.get(lugar_id)


def url_foto(lugar):
    """Retorna (photoUri, crédito do autor) ou (None, None). O photoUri não contém a chave da API."""
    foto = lugar.get("foto")
    if not foto:
        return None, None
    try:
        resposta = requests.get(
            URL_FOTO.format(nome_foto=foto["name"]),
            params={"maxWidthPx": 1024, "skipHttpRedirect": "true", "key": os.environ["GOOGLE_MAPS_API_KEY"]},
            timeout=TIMEOUT,
        )
        resposta.raise_for_status()
        autores = foto.get("authorAttributions", [])
        credito = f"Foto: {autores[0]['displayName']} / Google Maps" if autores else "Foto: Google Maps"
        return resposta.json()["photoUri"], credito
    except (requests.RequestException, KeyError, ValueError):
        return None, None
