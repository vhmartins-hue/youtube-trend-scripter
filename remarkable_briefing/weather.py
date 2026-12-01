#!/usr/bin/env python3
"""Previsão do tempo (hoje + 2 dias) para as cidades do briefing.

Fonte 1: Open-Meteo (sem chave). Fonte 2 (fallback): MET Norway (api.met.no).
Saída: JSON em stdout. Uso: python3 weather.py
"""
import json, sys, urllib.request, datetime as dt
from collections import defaultdict

CIDADES = [
    ("Mogi das Cruzes", -23.5228, -46.1883),
    ("Campos do Jordão", -22.7394, -45.5914),
]
TZ = dt.timezone(dt.timedelta(hours=-3))  # São Paulo (sem horário de verão)
UA = "daily-weather-briefing/1.0"  # genérico: sem dados pessoais

WMO = {0: "céu limpo", 1: "predomínio de sol", 2: "parcialmente nublado", 3: "nublado",
       45: "neblina", 48: "neblina com geada", 51: "garoa fraca", 53: "garoa", 55: "garoa forte",
       61: "chuva fraca", 63: "chuva", 65: "chuva forte", 80: "pancadas fracas",
       81: "pancadas de chuva", 82: "pancadas fortes", 95: "trovoadas", 96: "trovoadas com granizo",
       99: "trovoadas fortes"}
METNO = {"clearsky": "céu limpo", "fair": "predomínio de sol", "partlycloudy": "parcialmente nublado",
         "cloudy": "nublado", "fog": "neblina", "lightrain": "chuva fraca", "rain": "chuva",
         "heavyrain": "chuva forte", "lightrainshowers": "pancadas fracas", "rainshowers": "pancadas de chuva",
         "heavyrainshowers": "pancadas fortes", "lightrainandthunder": "chuva com trovoadas",
         "rainandthunder": "chuva com trovoadas", "heavyrainandthunder": "temporal",
         "rainshowersandthunder": "pancadas com trovoadas",
         "lightrainshowersandthunder": "pancadas com trovoadas",
         "heavyrainshowersandthunder": "temporal"}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    return json.load(urllib.request.urlopen(req, timeout=30))


def open_meteo(lat, lon):
    d = get("https://api.open-meteo.com/v1/forecast?"
            f"latitude={lat}&longitude={lon}&timezone=America/Sao_Paulo&forecast_days=3"
            "&daily=weather_code,temperature_2m_max,temperature_2m_min,"
            "precipitation_probability_max,precipitation_sum")
    if d.get("error"):
        raise RuntimeError(d.get("reason"))
    x = d["daily"]
    return [{"data": x["time"][i], "min": round(x["temperature_2m_min"][i]),
             "max": round(x["temperature_2m_max"][i]),
             "chuva_prob": x["precipitation_probability_max"][i],
             "chuva_mm": round(x["precipitation_sum"][i], 1),
             "condicao": WMO.get(x["weather_code"][i], "variável")} for i in range(3)]


def met_no(lat, lon):
    d = get(f"https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={lat}&lon={lon}")
    dias = defaultdict(lambda: {"temps": [], "mm": 0.0, "simbolos": []})
    for p in d["properties"]["timeseries"]:
        t = dt.datetime.fromisoformat(p["time"].replace("Z", "+00:00")).astimezone(TZ)
        day = dias[t.date().isoformat()]
        day["temps"].append(p["data"]["instant"]["details"]["air_temperature"])
        n1 = p["data"].get("next_1_hours")
        if n1:
            day["mm"] += n1["details"].get("precipitation_amount", 0)
        nxt = n1 or p["data"].get("next_6_hours")
        if nxt and 9 <= t.hour <= 18:
            day["simbolos"].append(nxt["summary"]["symbol_code"].split("_")[0])
    out = []
    for data in sorted(dias)[:3]:
        v = dias[data]
        sim = max(set(v["simbolos"]), key=v["simbolos"].count) if v["simbolos"] else ""
        out.append({"data": data, "min": round(min(v["temps"])), "max": round(max(v["temps"])),
                    "chuva_prob": None, "chuva_mm": round(v["mm"], 1),
                    "condicao": METNO.get(sim, sim or "variável")})
    return out


def main():
    res = {"gerado_em": dt.datetime.now(TZ).isoformat(timespec="minutes"), "cidades": []}
    for nome, lat, lon in CIDADES:
        dias, fonte, erros = None, None, []
        for f, fn in (("Open-Meteo", open_meteo), ("MET Norway", met_no)):
            try:
                dias, fonte = fn(lat, lon), f
                break
            except Exception as e:  # tenta a próxima fonte
                erros.append(f"{f}: {e}")
        res["cidades"].append({"cidade": nome, "fonte": fonte, "dias": dias or [], "erros": erros})
    json.dump(res, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
