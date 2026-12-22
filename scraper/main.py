import os
import json
import re
import requests
from google.oauth2 import service_account
from google.cloud import firestore

TARGET_PRICE = 28000

BAD_WORDS = [
    "чехол", "ремень", "аккумулятор", "кабель", "линз", "накладк",
    "контроллер", "зарядк", "сумк", "кейс", "защитн", "стекл",
    "адаптер", "док-станц", "докстанц", "батаре", "восстановлен",
    "б/у", "бу ", "refurbished", "used",
]

def is_quest_3s_128(name: str) -> bool:
    n = name.lower().replace("ё", "е")
    if "quest 3s" not in n and "quest3s" not in n:
        return False
    if not re.search(r"128\s*(gb|гб|гб\.)", n):
        return False
    if re.search(r"256\s*(gb|гб)", n):
        return False
    if any(b in n for b in BAD_WORDS):
        return False
    return True

def search_wb(query: str):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "*/*",
        "Accept-Language": "ru-RU,ru;q=0.9",
    }
    params = {
        "appType": 1, "curr": "rub", "dest": -1257786,
        "query": query, "resultset": "catalog", "sort": "popular", "spp": 0,
    }
    for ver in ("v18", "v9", "v13", "v4"):
        url = f"https://search.wb.ru/exactmatch/ru/common/{ver}/search"
        try:
            r = requests.get(url, params=params, headers=headers, timeout=20)
            print(f"[{ver}] HTTP {r.status_code}, length={len(r.text)}", flush=True)
            if r.status_code != 200:
                print(f"[{ver}] body: {r.text[:300]}", flush=True)
                continue
            data = r.json()
            products = data.get("data", {}).get("products", [])
            print(f"[{ver}] products={len(products)}", flush=True)
            if not products:
                continue
            for p in products[:5]:
                print("RAW:", p.get("id"), p.get("name"), flush=True)
            out = []
            for p in products:
                price_kop = p.get("salePriceU") or p.get("priceU")
                if not price_kop:
                    try:
                        price_kop = p["sizes"][0]["price"]["product"]
                    except Exception:
                        continue
                out.append({
                    "nm": p.get("id"),
                    "name": p.get("name", ""),
                    "price": price_kop // 100,
                    "url": f"https://www.wildberries.ru/catalog/{p.get('id')}/detail.aspx",
                })
            if out:
                return out
        except Exception as e:
            print(f"[{ver}] error: {e}", flush=True)
    return []

def main():
    print("=== Start scraper ===", flush=True)
    candidates = search_wb("Meta Quest 3S 128GB")
    print(f"Всего сырых кандидатов: {len(candidates)}", flush=True)

    relevant = [c for c in candidates if is_quest_3s_128(c["name"])]
    seen, uniq = set(), []
    for c in relevant:
        if c["nm"] not in seen:
            seen.add(c["nm"])
            uniq.append(c)

    under = sorted([c for c in uniq if c["price"] <= TARGET_PRICE],
                   key=lambda x: x["price"])

    print(f"Найдено карточек: {len(uniq)}; попало в список (<= {TARGET_PRICE}): {len(under)}", flush=True)

    creds_dict = json.loads(os.environ["FIREBASE_SERVICE_ACCOUNT"])
    creds = service_account.Credentials.from_service_account_info(creds_dict)
    db = firestore.Client(credentials=creds, project=creds.project_id)

    db.collection("products").document("quest_3s_128gb").set({
        "name": "Meta Quest 3S 128GB",
        "ram_gb": 8,
        "storage_gb": 128,
        "target_price": TARGET_PRICE,
        "offers": under,
        "updated_at": firestore.SERVER_TIMESTAMP,
    }, merge=True)
    print("Firestore обновлён", flush=True)

if __name__ == "__main__":
    main()
