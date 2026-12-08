"""Démarre MinIO et crée le bucket du lac."""

from stockage import ACCESS_KEY, BUCKET, CONSOLE, SECRET_KEY, assurer_bucket


def main() -> None:
    assurer_bucket()
    print(f"Bucket {BUCKET} prêt.")
    print(f"API S3 : http://127.0.0.1:9000")
    print(f"Console : {CONSOLE}")
    print(f"Utilisateur : {ACCESS_KEY}")
    print(f"Mot de passe : {SECRET_KEY}")


if __name__ == "__main__":
    main()
