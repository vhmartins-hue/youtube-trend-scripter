#!/usr/bin/env python3
"""
search_trending.py - Busca vídeos em alta no nicho tributário na última semana.

Uso:
    python3 search_trending.py "reforma tributária"
    python3 search_trending.py "IRPF 2025" --days 7
    python3 search_trending.py "simples nacional" --min-views 5000

Métodos:
    1. YouTube Data API v3 (requer YOUTUBE_API_KEY no ambiente)
    2. Fallback: Web scraping do YouTube (sem API key)
"""

import sys
import os
import json
import urllib.request
import urllib.parse
import re
from datetime import datetime, timedelta, timezone

# Canais de referência no nicho tributário brasileiro
CANAIS_REFERENCIA = [
    "UCxxxxxx",  # Placeholder - o agente pode adicionar canais específicos
]

# Termos obrigatórios do nicho para filtrar resultados irrelevantes
TERMOS_NICHO = [
    "imposto", "tribut", "fiscal", "irpf", "irpj", "simples nacional",
    "mei", "reforma", "contribuinte", "receita federal", "declaração",
    "nota fiscal", "icms", "ibs", "cbs", "iva", "planejamento tributário",
    "sonegação", "multa", "darf", "das", "lucro presumido", "lucro real",
    "pis", "cofins", "csll", "inss", "fgts", "e-social", "sped",
    "contabilidade", "contador", "empresa", "cnpj", "faturamento",
    "alíquota", "isenção", "dedução", "restituição", "malha fina",
    "empreendedor", "negócio", "carga tributária", "governo", "taxa"
]


def is_relevant(title, description=""):
    """Verifica se o vídeo é relevante para o nicho tributário."""
    text = (title + " " + description).lower()
    return any(termo in text for termo in TERMOS_NICHO)


def search_youtube_api(query, days_ago=14, min_views=1000, max_results=10):
    """Busca via YouTube Data API v3."""
    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        return None  # Sinaliza para usar fallback

    published_after = (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")

    params = urllib.parse.urlencode({
        "part": "snippet",
        "q": query,
        "type": "video",
        "order": "viewCount",
        "publishedAfter": published_after,
        "regionCode": "BR",
        "relevanceLanguage": "pt",
        "maxResults": max_results * 2,  # Busca mais para filtrar depois
        "key": api_key
    })

    url = f"https://www.googleapis.com/youtube/v3/search?{params}"

    try:
        req = urllib.request.Request(url)
        response = urllib.request.urlopen(req)
        data = json.loads(response.read().decode("utf-8"))

        video_ids = [item["id"]["videoId"] for item in data.get("items", [])]

        if not video_ids:
            return {"success": True, "query": query, "videos": [], "method": "youtube_api"}

        # Buscar estatísticas dos vídeos
        stats_params = urllib.parse.urlencode({
            "part": "statistics,contentDetails,snippet",
            "id": ",".join(video_ids),
            "key": api_key
        })
        stats_url = f"https://www.googleapis.com/youtube/v3/videos?{stats_params}"
        stats_req = urllib.request.Request(stats_url)
        stats_response = urllib.request.urlopen(stats_req)
        stats_data = json.loads(stats_response.read().decode("utf-8"))

        videos = []
        for item in stats_data.get("items", []):
            title = item["snippet"]["title"]
            description = item["snippet"].get("description", "")
            views = int(item["statistics"].get("viewCount", 0))
            duration = item["contentDetails"]["duration"]

            # Filtrar: relevância, views mínimas, e não ser Short (>1min)
            if not is_relevant(title, description):
                continue
            if views < min_views:
                continue
            # Filtrar Shorts (duração < 60s)
            duration_match = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", duration)
            if duration_match:
                hours = int(duration_match.group(1) or 0)
                minutes = int(duration_match.group(2) or 0)
                seconds = int(duration_match.group(3) or 0)
                total_seconds = hours * 3600 + minutes * 60 + seconds
                if total_seconds < 120:  # Menos de 2 min = provavelmente Short
                    continue
                duration_str = f"{minutes}:{seconds:02d}" if hours == 0 else f"{hours}:{minutes:02d}:{seconds:02d}"
            else:
                duration_str = "Desconhecido"
                total_seconds = 0

            videos.append({
                "id": item["id"],
                "title": title,
                "views": views,
                "views_text": f"{views:,} visualizações",
                "published_at": item["snippet"]["publishedAt"][:10],
                "channel": item["snippet"]["channelTitle"],
                "duration": duration_str,
                "url": f"https://www.youtube.com/watch?v={item['id']}",
                "likes": int(item["statistics"].get("likeCount", 0)),
                "comments": int(item["statistics"].get("commentCount", 0))
            })

        # Ordenar por views
        videos.sort(key=lambda x: x["views"], reverse=True)

        return {
            "success": True,
            "query": query,
            "method": "youtube_api",
            "period": f"Últimos {days_ago} dias",
            "videos": videos[:5]
        }

    except Exception as e:
        return {"success": False, "error": f"API Error: {str(e)}", "method": "youtube_api"}


def search_youtube_scraper(query, days_ago=14, min_views=500):
    """Fallback: busca via web scraping quando não há API Key."""
    try:
        search_query = urllib.parse.quote(f"{query}")
        # sp=CAMSAhAB filtra por contagem de visualizações e vídeos apenas
        url = f"https://www.youtube.com/results?search_query={search_query}&sp=CAMSAhAB"

        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8'
        })
        html = urllib.request.urlopen(req, timeout=15).read().decode('utf-8')

        # Extrair ytInitialData
        data_match = re.search(r'var ytInitialData = ({.*?});</script>', html)
        if not data_match:
            data_match = re.search(r'ytInitialData = ({.*?});</script>', html)
        if not data_match:
            return {"success": False, "error": "Could not parse YouTube page", "method": "scraper"}

        data = json.loads(data_match.group(1))

        videos = []
        try:
            contents = data['contents']['twoColumnSearchResultsRenderer']['primaryContents']['sectionListRenderer']['contents']

            for section in contents:
                items = section.get('itemSectionRenderer', {}).get('contents', [])
                for item in items:
                    if 'videoRenderer' not in item:
                        continue

                    video = item['videoRenderer']
                    title = video.get('title', {}).get('runs', [{}])[0].get('text', '')

                    # Verificar relevância
                    if not is_relevant(title):
                        continue

                    # Extrair visualizações
                    view_count_text = video.get('viewCountText', {}).get('simpleText', '0')
                    views_digits = re.sub(r'[^\d]', '', view_count_text)
                    views = int(views_digits) if views_digits else 0

                    # Pular vídeos com poucas views
                    if views < min_views:
                        continue

                    # Pular Shorts (sem lengthText geralmente)
                    length_text = video.get('lengthText', {}).get('simpleText', '')
                    if not length_text:
                        continue

                    channel = video.get('ownerText', {}).get('runs', [{}])[0].get('text', 'Desconhecido')
                    published = video.get('publishedTimeText', {}).get('simpleText', 'Desconhecido')

                    videos.append({
                        "id": video['videoId'],
                        "title": title,
                        "views": views,
                        "views_text": view_count_text,
                        "published_time": published,
                        "channel": channel,
                        "duration": length_text,
                        "url": f"https://www.youtube.com/watch?v={video['videoId']}"
                    })

                    if len(videos) >= 15:
                        break

        except (KeyError, IndexError) as e:
            if not videos:
                return {"success": False, "error": f"Parse error: {str(e)}", "method": "scraper"}

        # Ordenar por views
        videos.sort(key=lambda x: x["views"], reverse=True)

        return {
            "success": True,
            "query": query,
            "method": "scraper (sem API key)",
            "period": f"Ordenado por visualizações",
            "videos": videos[:5]
        }

    except Exception as e:
        return {"success": False, "error": str(e), "method": "scraper"}


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Busca vídeos em alta no nicho tributário")
    parser.add_argument("query", help="Termo de busca (ex: 'reforma tributária 2025')")
    parser.add_argument("--days", type=int, default=14, help="Período em dias (padrão: 14)")
    parser.add_argument("--min-views", type=int, default=1000, help="Mínimo de visualizações (padrão: 1000)")

    args = parser.parse_args()

    # Tenta API primeiro, fallback para scraper
    result = search_youtube_api(args.query, args.days, args.min_views)

    if result is None:
        # Sem API key, usar scraper
        result = search_youtube_scraper(args.query, args.days, args.min_views)

    if not result.get("success") or not result.get("videos"):
        # Tentar com termos alternativos
        alt_queries = [
            f"{args.query} imposto brasil",
            f"{args.query} tributação",
            f"{args.query} empreendedor"
        ]
        for alt_query in alt_queries:
            alt_result = search_youtube_scraper(alt_query, args.days, max(args.min_views // 2, 500))
            if alt_result.get("success") and alt_result.get("videos"):
                result = alt_result
                break

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
