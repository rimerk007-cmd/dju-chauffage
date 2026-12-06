#!/usr/bin/env python3
"""
dju.py - Degrés-jours unifiés (DJU) de chauffage pour n'importe quelle ville,
à partir des températures historiques Open-Meteo (gratuit, sans clé).

Bibliothèque standard uniquement.

Exemples :
    python dju.py --ville paris --debut 2025-10-01 --fin 2026-04-30
    python dju.py --lat 48.8566 --lon 2.3522 --debut 2025-01-01 --fin 2025-12-31 --mensuel
    python dju.py --ville paris --debut 2025-10-01 --fin 2026-04-30 \
                  --ref-debut 2024-10-01 --ref-fin 2025-04-30 --ref-conso 9800
"""

import argparse
import datetime as dt
import json
import sys
import urllib.parse
import urllib.request
from collections import OrderedDict

API = "https://archive-api.open-meteo.com/v1/archive"
BASE = 18.0  # température de référence usuelle en France (°C)

VILLES = {
    "paris": (48.8566, 2.3522),
    "boulogne-billancourt": (48.8397, 2.2399),
    "versailles": (48.8049, 2.1204),
    "saint-denis": (48.9362, 2.3574),
    "creteil": (48.7904, 2.4556),
    "lyon": (45.7640, 4.8357),
    "marseille": (43.2965, 5.3698),
    "lille": (50.6292, 3.0573),
    "strasbourg": (48.5734, 7.7521),
    "bordeaux": (44.8378, -0.5792),
}


def fetch_temperatures(lat: float, lon: float, start: dt.date, end: dt.date) -> list[tuple[dt.date, float, float]]:
    """Retourne [(date, tmin, tmax)] depuis l'API d'archives Open-Meteo."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "daily": "temperature_2m_max,temperature_2m_min",
        "timezone": "Europe/Paris",
    }
    url = f"{API}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = json.load(resp)
    days = data["daily"]
    out = []
    for d, tmax, tmin in zip(days["time"], days["temperature_2m_max"], days["temperature_2m_min"]):
        if tmax is None or tmin is None:
            continue  # jour manquant dans l'archive
        out.append((dt.date.fromisoformat(d), float(tmin), float(tmax)))
    return out


def dju_jour(tmin: float, tmax: float, base: float = BASE) -> float:
    """DJU d'une journée, méthode « moyenne » : max(0, base - (Tmin + Tmax) / 2)."""
    return max(0.0, base - (tmin + tmax) / 2)


def total_dju(days: list[tuple[dt.date, float, float]], base: float = BASE) -> float:
    return sum(dju_jour(tmin, tmax, base) for _, tmin, tmax in days)


def par_mois(days: list[tuple[dt.date, float, float]], base: float = BASE) -> "OrderedDict[str, float]":
    mois: "OrderedDict[str, float]" = OrderedDict()
    for d, tmin, tmax in days:
        key = d.strftime("%Y-%m")
        mois[key] = mois.get(key, 0.0) + dju_jour(tmin, tmax, base)
    return mois


def estimer_conso(conso_ref: float, dju_ref: float, dju_periode: float) -> float:
    """Consommation de chauffage attendue si elle est proportionnelle aux DJU."""
    if dju_ref <= 0:
        raise ValueError("Les DJU de référence doivent être positifs.")
    return conso_ref * dju_periode / dju_ref


def fr(x: float) -> str:
    """Nombre arrondi avec espace comme séparateur de milliers (12 345)."""
    return f"{x:,.0f}".replace(",", " ")


def main() -> None:
    p = argparse.ArgumentParser(description="Degrés-jours unifiés (DJU) de chauffage.")
    loc = p.add_mutually_exclusive_group(required=True)
    loc.add_argument("--ville", choices=sorted(VILLES), help="ville prédéfinie")
    loc.add_argument("--lat", type=float, help="latitude (avec --lon)")
    p.add_argument("--lon", type=float, help="longitude (avec --lat)")
    p.add_argument("--debut", type=dt.date.fromisoformat, required=True, help="AAAA-MM-JJ")
    p.add_argument("--fin", type=dt.date.fromisoformat, required=True, help="AAAA-MM-JJ")
    p.add_argument("--base", type=float, default=BASE, help="température de référence (défaut 18 °C)")
    p.add_argument("--mensuel", action="store_true", help="afficher le détail par mois")
    p.add_argument("--ref-debut", type=dt.date.fromisoformat, help="début de la période de référence")
    p.add_argument("--ref-fin", type=dt.date.fromisoformat, help="fin de la période de référence")
    p.add_argument("--ref-conso", type=float, help="consommation de chauffage sur la période de référence (kWh)")
    a = p.parse_args()

    if a.lat is not None and a.lon is None:
        p.error("--lat demande aussi --lon")
    lat, lon = VILLES[a.ville] if a.ville else (a.lat, a.lon)
    if a.fin < a.debut:
        p.error("--fin doit être après --debut")

    try:
        days = fetch_temperatures(lat, lon, a.debut, a.fin)
    except OSError as e:
        sys.exit(f"Impossible de joindre Open-Meteo : {e}")

    dju = total_dju(days, a.base)
    print(f"Lieu : {a.ville or f'{lat}, {lon}'}   Base : {a.base:g} °C")
    print(f"Période : {a.debut} → {a.fin} ({len(days)} jours)")
    print(f"DJU : {fr(dju)}")

    if a.mensuel:
        print("\nPar mois :")
        for mois, v in par_mois(days, a.base).items():
            print(f"  {mois}  {v:6.0f}")

    if a.ref_debut and a.ref_fin and a.ref_conso:
        try:
            ref_days = fetch_temperatures(lat, lon, a.ref_debut, a.ref_fin)
        except OSError as e:
            sys.exit(f"Impossible de joindre Open-Meteo : {e}")
        dju_ref = total_dju(ref_days, a.base)
        attendu = estimer_conso(a.ref_conso, dju_ref, dju)
        print(f"\nRéférence : {a.ref_debut} → {a.ref_fin}, DJU {fr(dju_ref)}")
        print(f"Écart de rigueur climatique : {100 * (dju / dju_ref - 1):+.1f} %")
        print(f"Consommation attendue à usage identique : {fr(attendu)} kWh")


if __name__ == "__main__":
    main()
