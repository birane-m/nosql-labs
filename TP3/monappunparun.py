import argparse
import random
from time import perf_counter

from pymongo import MongoClient


def main():
    parser = argparse.ArgumentParser(description="Insère des films un par un dans MongoDB.")
    parser.add_argument("--uri", default="mongodb://localhost:27017/")
    parser.add_argument("--nombre", type=int, default=1_000_000)
    args = parser.parse_args()
    if args.nombre < 1:
        parser.error("--nombre doit être supérieur à zéro")

    titres = [
        "La Nuit Rouge", "Les Portes du Vent", "Le Dernier Voyage",
        "L'Ombre du Temps", "Rêves Perdus", "L'Homme Silencieux",
    ]
    genres = ["Action", "Comédie", "Drame", "Horreur", "Science-Fiction", "Aventure"]
    realisateurs = ["Samir Y.", "Claude G.", "Francois C.", "Pascal U.", "Thomas K.", "Nadia Z."]

    print(f"Insertion de {args.nombre:,} films, un par un.")
    debut = perf_counter()
    with MongoClient(args.uri) as client:
        collection = client["mabasefilms"]["films"]
        for _ in range(args.nombre):
            collection.insert_one({
                "titre": random.choice(titres),
                "genre": random.choice(genres),
                "année": random.randint(1980, 2025),
                "réalisateur": random.choice(realisateurs),
                "durée_minutes": random.randint(80, 180),
            })
    print(f"Insertion terminée en {perf_counter() - debut:.2f} secondes.")


if __name__ == "__main__":
    main()
