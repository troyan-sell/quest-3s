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
            print(f"[{ver}] HTTP {r.status_code}, length={len(r.text)}")
            if r.status_code != 200:
                print(f"[{ver}] body: {r.text[:200]}")
                continue
            data = r.json()
            products = data.get("data", {}).get("products", [])
            print(f"[{ver}] products={len(products)}")
            if not products:
                continue
            for p in products[:5]:
                print("RAW:", p.get("id"), p.get("name"))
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
            print(f"[{ver}] error: {e}")
    return []
