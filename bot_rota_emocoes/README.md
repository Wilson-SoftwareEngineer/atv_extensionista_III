# Guia Rota das Emoções — Bot do Telegram

Bot em Python (pyTelegramBotAPI) que funciona como guia turístico de Parnaíba-PI e da Rota das Emoções.
Os pontos turísticos e o comércio local vêm do **Google Places**, ordenados pelos mais bem avaliados.

## Rodar localmente

```bash
python3 -m venv venv
venv/bin/pip install -r requirements.txt
cp .env.example .env        # preencha TELEGRAM_TOKEN e GOOGLE_MAPS_API_KEY
venv/bin/python bot.py
```

Abra o bot no Telegram e envie `/start`.

> Pare o bot local antes de subir na VPS: duas instâncias com o mesmo token geram o erro
> `Conflict: terminated by other getUpdates`.

### Chave do Google
No Google Cloud Console, ative a **Places API (New)** e crie uma chave. Restrinja a chave a essa API e, na VPS, ao IP do servidor. Defina também uma cota diária.

## Testes

```bash
venv/bin/pip install pytest
venv/bin/python -m pytest -q tests
```

## Ajustes sem mexer na lógica

Tudo fica no topo de `lugares.py`:

| Constante | Para que serve |
|---|---|
| `CIDADES` | Cidades que aparecem no menu |
| `CATEGORIAS` | Rótulo no menu e termo pesquisado no Google |
| `MIN_NOTA` | Nota mínima (padrão 4,0) |
| `MIN_AVALIACOES` | Mínimo de avaliações para entrar na lista (padrão 20) |
| `MAX_RESULTADOS` | Quantos lugares mostrar (padrão 8) |

## Status

| Função | Status |
|---|---|
| RF01 Pontos turísticos (Google, mais bem avaliados) | ✅ |
| RF03 Comércio local (Google, mais bem avaliados) | ✅ |
| RF02 Perguntas livres com IA | 🚧 etapa 4 |
| RF04 Roteiros e "Perto de mim" | 🚧 etapa 5 |
