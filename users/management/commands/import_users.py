import csv
import os
from datetime import datetime
from django.core.management.base import BaseCommand
from django.conf import settings
from users.models import Usuario


class Command(BaseCommand):
    help = "Import users from CSV file"

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            type=str,
            help="CSV file path",
        )

    def clean_date(self, value):
        if not value:
            return None

        value = value.strip()

        formats = ["%d/%m/%Y", "%d-%m-%Y", "%d-%m-%y"]

        for fmt in formats:
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                continue

        self.stdout.write(self.style.WARNING(f"Invalid date: {value}"))
        return None

    # def clean_date(self, value):
    #     if not value:
    #         return None
    #     try:
    #         return datetime.strptime(value.strip(), "%d/%m/%Y").date()
    #     except ValueError:
    #         self.stdout.write(self.style.WARNING(f"Invalid date: {value}"))
            # return None

    def clean_text(self, value):
        return value.strip() if value else None
    # def clean_text(self, value):
    #     if value is None:
    #         return None
    #     return value.strip()

    def handle(self, *args, **options):
        file_path = options["file"]

        # Si no pasan argumento, usa default
        if not file_path:
            file_path = os.path.join(settings.BASE_DIR, "data/users.csv")

        self.stdout.write(f"Using CSV file: {file_path}")

        created = 0
        updated = 0
        errors = 0


        with open(file_path, newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file, delimiter=";")
            # limpiar columnas
            reader.fieldnames = [field.strip() for field in reader.fieldnames]
            self.stdout.write(f"Columnas detectadas 1: {reader.fieldnames}")

            for i, row in enumerate(reader, start=1):
                try:
                    row = {k.strip(): v for k, v in row.items()}

                    if not any(row.values()):
                        continue
                    if not row.get("first_name") and not row.get("last_name"):
                        continue
                    
                    email = self.clean_text(row.get("email"))

                    data = {
                        "last_name": self.clean_text(row.get("last_name")),
                        "first_name": self.clean_text(row.get("first_name")),
                        "address": self.clean_text(row.get("address")),
                        "numb": self.clean_text(row.get("numb")),
                        "cp": self.clean_text(row.get("cp")),
                        "city": self.clean_text(row.get("city")),
                        "phone": self.clean_text(row.get("phone")),
                        "mobile": self.clean_text(row.get("mobile")),
                        "registration_date": self.clean_date(
                            row.get("registration_date")
                        ),
                    }
                    

                    if email:
                        obj, is_created = Usuario.objects.update_or_create(
                            email=email,
                            defaults=data,
                        )
                    else:
                        Usuario.objects.create(**data)
                        is_created = True

                    if is_created:
                        created += 1
                    else:
                        updated += 1

                    # if email:
                    #     lookup = {"email": email}
                    # elif data["phone"]:
                    #     lookup = {"phone": data["phone"]}
                    # else:
                    #     lookup = {
                    #         "first_name": data["first_name"],
                    #         "last_name": data["last_name"],
                    #     }

                    #     obj, is_created = Usuario.objects.update_or_create(
                    #         **lookup,
                    #         defaults=data,
                    #     )

                except Exception as e:
                    errors += 1
                    self.stdout.write(
                        self.style.ERROR(f"Row {i} error: {e}")
                    )

        self.stdout.write(f"Columnas detectadas 2: {reader.fieldnames}")
        self.stdout.write(self.style.SUCCESS(f"Created: {created}"))
        self.stdout.write(self.style.SUCCESS(f"Updated: {updated}"))
        self.stdout.write(self.style.WARNING(f"Errors: {errors}"))