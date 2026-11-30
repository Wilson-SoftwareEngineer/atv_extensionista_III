"""Funções de mapa. Na etapa 5 recebe o cálculo de distância e a busca de lugares próximos."""
from urllib.parse import quote


def link_maps(lat, lng):
    """Link que abre o ponto no Google Maps (não usa API nem tem custo)."""
    return f"https://www.google.com/maps/search/?api=1&query={quote(f'{lat},{lng}')}"
