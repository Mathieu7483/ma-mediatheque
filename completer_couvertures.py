"""Ajoute les couvertures manquantes aux livres déjà en base, à partir de leur ISBN.

    python completer_couvertures.py --dry-run   # montre ce qui serait fait
    python completer_couvertures.py             # met la base à jour

Pour chaque livre sans couverture mais avec un ISBN : Google Books d'abord, puis Open Library.
Les livres sans ISBN ne peuvent pas être traités ici : ajoute leur couverture depuis la page Livres
(bouton « Modifier la couverture »). Rien n'est supprimé ni écrasé : seules les couvertures vides sont remplies.
"""
import sys
import time

import requests

from seed_common import prepare_environment
from services.books_service import cover_from_isbn, search_book


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    prepare_environment()
    from database import Database

    db = Database()
    missing = [b for b in db.get_all_books() if not b.get("cover_url")]
    with_isbn = [b for b in missing if b.get("isbn")]
    print(f"{len(missing)} livres sans couverture, dont {len(with_isbn)} avec un ISBN.\n")

    found = 0
    for book in with_isbn:
        cover = None
        try:
            results = search_book(book["isbn"], max_results=1, fallback_on_error=False)
            cover = results[0].get("cover_url") if results else None
        except requests.RequestException:
            pass  # Google indisponible : on passe à Open Library
        cover = cover or cover_from_isbn(book["isbn"])
        if cover:
            found += 1
            print(f"  [OK] {book['title']}")
            if not dry_run:
                db.update_book_cover(book["id"], cover)
        else:
            print(f"  [--] {book['title']} (ISBN {book['isbn']}) : aucune couverture en ligne")
        time.sleep(0.5)

    print(f"\n{found} couvertures trouvées sur {len(with_isbn)}." + (" (simulation : rien écrit)" if dry_run else ""))
    print(f"{len(missing) - len(with_isbn)} livres sans ISBN : à compléter depuis la page Livres.")
    return 0


if __name__ == "__main__":
    sys.exit(main())