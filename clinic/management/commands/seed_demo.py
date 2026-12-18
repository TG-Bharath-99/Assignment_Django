import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from clinic.models import Doctor, Patient, PatientDoctorMapping, User


class Command(BaseCommand):
    help = "Create synthetic records in an isolated development database."

    @transaction.atomic
    def handle(self, **options):
        password = os.getenv("DEMO_PASSWORD")
        if not settings.DEV or not password or len(password) < 12:
            raise CommandError("Requires development and DEMO_PASSWORD of at least 12 characters.")
        for i, specialty in enumerate(("Cardiology", "Neurology")):
            email = f"demo{i}@example.test"
            user, created = User.objects.get_or_create(email=email, defaults={"name": f"Demo {i}"})
            if created:
                user.set_password(password)
                user.save()
            elif not user.check_password(password):
                raise CommandError("Existing account has different credentials.")
            patient, _ = Patient.objects.get_or_create(
                created_by=user,
                name=f"Sample {i}",
                defaults={
                    "gender": "other",
                    "date_of_birth": "1990-01-01",
                    "address": "Test Street",
                    "phone_number": "5550100",
                },
            )
            doctor, _ = Doctor.objects.get_or_create(
                created_by=user,
                email=f"doctor{i}@example.test",
                defaults={
                    "name": f"Doctor {i}",
                    "specialization": specialty,
                    "hospital_name": "Test Clinic",
                    "phone_number": "5550123",
                },
            )
            PatientDoctorMapping.objects.get_or_create(patient=patient, doctor=doctor)
