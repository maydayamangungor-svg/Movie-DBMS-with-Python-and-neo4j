from neo4j import GraphDatabase
import json
import os

URI = "neo4j://127.0.0.1:7687"
USER = "neo4j"
PASSWORD = "12345678"

def get_driver():
    try:
        driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
        driver.verify_connectivity()
        return driver
    except:
        print("Neo4j veritabanına bağlanılamadı.")
        return None

def show_menu():
    print("\n1. Film Ara")
    print("2. Film Detayı Göster")
    print("3. Seçili Film için graph.json Oluştur")
    print("4. Çıkış")

def search_movie(driver):
    keyword = input("Aranacak film adı: ").strip()
    if keyword == "":
        print("Boş arama yapılamaz.")
        return []

    query = """
    MATCH (m:Movie)
    WHERE toLower(m.title) CONTAINS toLower($key)
    RETURN m.title AS title, m.released AS year
    """

    with driver.session() as session:
        result = session.run(query, key=keyword).data()

    if not result:
        print("Sonuç bulunamadı.")
        return []

    for i, m in enumerate(result, 1):
        print(f"{i}) {m['title']} ({m['year']})")

    return result

def show_movie_detail(driver, movie):
    query = """
    MATCH (m:Movie {title:$title})
    OPTIONAL MATCH (m)<-[:DIRECTED]-(d:Person)
    OPTIONAL MATCH (m)<-[:ACTED_IN]-(a:Person)
    RETURN m.title AS title, m.released AS year, m.tagline AS tagline,
           collect(DISTINCT d.name) AS directors,
           collect(DISTINCT a.name)[0..5] AS actors
    """

    with driver.session() as session:
        r = session.run(query, title=movie["title"]).single()

    print("\nFilm:", r["title"])
    print("Yıl:", r["year"])
    if r["tagline"]:
        print("Tagline:", r["tagline"])
    print("Yönetmen:", ", ".join(r["directors"]))
    print("Oyuncular:", ", ".join(r["actors"]))

def export_graph(driver, movie):
    query = """
    MATCH (m:Movie {title:$title})
    OPTIONAL MATCH (m)<-[r:ACTED_IN|DIRECTED]-(p:Person)
    RETURN m, p, type(r) AS relation
    """

    nodes = {}
    links = []

    with driver.session() as session:
        for row in session.run(query, title=movie["title"]):
            m = row["m"]
            p = row["p"]

            nodes[m.id] = {"id": m.id, "label": m["title"], "type": "Movie"}

            if p:
                nodes[p.id] = {"id": p.id, "label": p["name"], "type": "Person"}
                links.append({
                    "source": p.id,
                    "target": m.id,
                    "type": row["relation"]
                })

    os.makedirs("exports", exist_ok=True)
    with open("exports/graph.json", "w", encoding="utf-8") as f:
        json.dump({"nodes": list(nodes.values()), "links": links}, f, indent=2)

    print("graph.json oluşturuldu.")

def main():
    driver = get_driver()
    if not driver:
        return

    movies = []
    selected = None

    while True:
        show_menu()
        c = input("Seçim: ")

        if c == "1":
            movies = search_movie(driver)
        elif c == "2":
            if not movies:
                print("Önce arama yap.")
                continue
            try:
                i = int(input("Numara: "))
                selected = movies[i-1]
                show_movie_detail(driver, selected)
            except:
                print("Hatalı seçim.")
        elif c == "3":
            if not selected:
                print("Film seçilmedi.")
            else:
                export_graph(driver, selected)
        elif c == "4":
            break

if __name__ == "__main__":
    main()
