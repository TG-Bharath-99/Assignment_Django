from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.core.cache import cache
from django.db import IntegrityError, connections, transaction
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.tokens import AccessToken

from clinic.models import Doctor, Patient, PatientDoctorMapping, User

pytestmark = pytest.mark.django_db
AUTH = "/api/auth/"
P = "/api/patients/"
D = "/api/doctors/"
M = "/api/mappings/"
ACCOUNT = {"name": "Example", "email": "Case@example.test", "password": "sample!Example2837"}
PATIENT = {
    "name": "Synthetic",
    "gender": "other",
    "address": "Test Road",
    "date_of_birth": "2000-01-01",
    "phone_number": "+15550100",
}
DOCTOR = {
    "name": "Dr Sample",
    "specialization": "Radiology",
    "hospital_name": "Test",
    "phone_number": "5550123",
    "email": "doc@example.test",
}


@pytest.fixture(autouse=True)
def clear():
    cache.clear()


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def owner(client):
    user = User.objects.create_user(**ACCOUNT)
    client.force_authenticate(user)
    return user


@pytest.fixture
def pair(owner):
    patient = Patient.objects.create(created_by=owner, **PATIENT)
    doctor = Doctor.objects.create(created_by=owner, **DOCTOR)
    return {"patient": patient.pk, "doctor": doctor.pk}


def test_workflow(client):
    register = client.post(AUTH + "register/", dict(ACCOUNT, is_staff=True, is_superuser=True))
    assert register.status_code == 201 and "password" not in register.data
    user = User.objects.get()
    assert not user.is_staff and not user.is_superuser
    assert user.check_password(ACCOUNT["password"]) and user.password != ACCOUNT["password"]
    for email in ("case@example.test", "CASE@example.test"):
        assert client.post(AUTH + "register/", dict(ACCOUNT, email=email)).status_code == 400
    login = client.post(AUTH + "login/", ACCOUNT)
    assert login.status_code == 200 and "refresh" in login.data
    client.credentials(HTTP_AUTHORIZATION="Bearer " + login.data["access"])
    ids = []
    for path, body in [(P, PATIENT), (D, DOCTOR)]:
        response = client.post(path, dict(body, created_by=999))
        assert response.status_code == 201 and response.data["created_by"] == user.pk
        ids.append(response.data["id"])
        assert client.get(path).data["results"][0] == response.data
        detail = f"{path}{ids[-1]}/"
        assert client.get(detail).data == response.data
        assert client.put(detail, {"name": "Only"}).status_code == 400
        update = client.put(detail, dict(body, name="Changed", created_by=999))
        assert update.status_code == 200 and update.data["created_by"] == user.pk
        assert update.data["name"] == "Changed"
    assignment = client.post(M, {"patient": ids[0], "doctor": ids[1]})
    assert assignment.status_code == 201
    assert client.get(M).data["results"] == [assignment.data]
    assert client.get(f"{M}{ids[0]}/").data["results"][0]["id"] == ids[1]
    for url in [f"{M}{assignment.data['id']}/", f"{P}{ids[0]}/", f"{D}{ids[1]}/"]:
        result = client.delete(url)
        assert result.status_code == 204 and not result.content
        assert client.delete(url).status_code == 404


@pytest.mark.parametrize("body", [{}, dict(ACCOUNT, email="x"), dict(ACCOUNT, password="123")])
def test_registration(client, body):
    assert client.post(AUTH + "register/", body).status_code == 400
    assert not User.objects.exists()


def test_tokens(client):
    user = User.objects.create_user(**ACCOUNT)
    assert client.post(AUTH + "login/", dict(ACCOUNT, password="wrong")).status_code == 401
    tokens = client.post(AUTH + "login/", ACCOUNT).data
    url = AUTH + "token/refresh/"
    old = {"refresh": tokens["refresh"]}
    rotated = client.post(url, old)
    assert rotated.status_code == 200 and client.post(url, old).status_code == 401
    client.credentials(HTTP_AUTHORIZATION="Bearer " + rotated.data["access"])
    new = {"refresh": rotated.data["refresh"]}
    assert client.post(AUTH + "logout/", new).status_code == 204
    assert client.post(url, new).status_code == 401
    assert client.get(P).status_code == 200
    user.is_active = False
    user.save()
    assert client.get(P).status_code == 401
    assert client.post(AUTH + "login/", ACCOUNT).status_code == 401


@pytest.mark.parametrize("path", [P, D, M, P + "1/", D + "1/", M + "1/"])
def test_jwt(client, path):
    expired = AccessToken()
    expired.set_exp(lifetime=timedelta(minutes=-1))
    for header in ("", "Bearer bad", f"Bearer {expired}"):
        assert client.get(path, HTTP_AUTHORIZATION=header).status_code == 401


def test_isolation(client, pair):
    mapping = PatientDoctorMapping.objects.create(patient_id=pair["patient"], doctor_id=pair["doctor"])
    other = User.objects.create_user("other@example.test")
    client.force_authenticate(other)
    for path in (P, M):
        assert client.get(path).data["count"] == 0
        assert client.get(f"{path}{mapping.patient_id}/").status_code == 404
    assert client.post(M, pair).status_code == 400
    assert client.delete(f"{M}{mapping.pk}/").status_code == 404
    doctor = f"{D}{mapping.doctor_id}/"
    assert client.get(doctor).status_code == 200
    for url, body, code in [(f"{P}{mapping.patient_id}/", PATIENT, 404), (doctor, DOCTOR, 403)]:
        assert client.put(url, body).status_code == code
        assert client.patch(url, {"created_by": other.pk}).status_code == code
        assert client.delete(url).status_code == code
    other.is_superuser = True
    other.save()
    assert client.put(doctor, DOCTOR).status_code == 200
    assert client.delete(doctor).status_code == 204
    assert not PatientDoctorMapping.objects.exists()


def test_route_and_constraints(client, pair):
    link = PatientDoctorMapping.objects.create(pk=100000, patient_id=pair["patient"], doctor_id=pair["doctor"])
    assert link.pk != link.patient_id
    assert client.get(f"{M}{link.pk}/").status_code == 404
    assert client.delete(f"{M}{link.patient_id}/").status_code == 404
    assert client.get(f"{M}{link.patient_id}/").data["count"] == 1
    assert client.post(M, pair).status_code == 400
    with pytest.raises(IntegrityError), transaction.atomic():
        PatientDoctorMapping.objects.create(patient_id=link.patient_id, doctor_id=link.doctor_id)
    assert client.delete(f"{M}{link.pk}/").status_code == 204
    assert client.post(M, pair).status_code == 201
    assert client.delete(f"{P}{link.patient_id}/").status_code == 204
    assert not PatientDoctorMapping.objects.exists() and Doctor.objects.exists()


@pytest.mark.parametrize(
    "url,body",
    [
        (P, {}),
        (D, {}),
        (M, {}),
        (M, {"patient": 0, "doctor": 0}),
        (P, dict(PATIENT, date_of_birth="2999-01-01")),
        (P, dict(PATIENT, gender="invalid")),
        (P, dict(PATIENT, phone_number="abc")),
        (D, dict(DOCTOR, email="bad")),
        (D, dict(DOCTOR, years_of_experience=-1)),
    ],
)
def test_invalid(owner, client, url, body):
    assert client.post(url, body).status_code == 400


def test_queries(client, owner, pair, django_assert_num_queries):
    for i in range(5):
        doctor = Doctor.objects.create(created_by=owner, **dict(DOCTOR, name=f"Extra{i}"))
        PatientDoctorMapping.objects.create(patient_id=pair["patient"], doctor=doctor)
    with django_assert_num_queries(2):
        assert client.get(M).data["count"] == 5
    with django_assert_num_queries(3):
        assert client.get(f"{M}{pair['patient']}/").data["count"] == 5
    assert client.get(D + "?search=sample").data["count"] == 1
    page = client.get(D + "?search=radio&page_size=2").data
    assert page["count"] == 6 and page["next"] and len(page["results"]) == 2


@pytest.mark.django_db(transaction=True)
def test_race(owner, pair):
    barrier = Barrier(2)

    def assign(_):
        try:
            api = APIClient()
            api.force_authenticate(owner)
            barrier.wait(timeout=10)
            return api.post(M, pair).status_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(assign, range(2))) == [201, 400]
    assert PatientDoctorMapping.objects.count() == 1


def test_throttle(client, monkeypatch):
    monkeypatch.setitem(ScopedRateThrottle.THROTTLE_RATES, "auth", "1/min")
    assert client.post(AUTH + "login/", {}).status_code == 400
    assert client.post(AUTH + "login/", {}).status_code == 429


def test_probes_schema(client, monkeypatch):
    assert client.get("/health/").status_code == 200
    assert client.get("/ready/").status_code == 200
    assert "/api/patients/" in client.get("/api/schema/").data["paths"]
    monkeypatch.setattr(connections["default"], "is_usable", lambda: False)
    assert client.get("/ready/").status_code == 503


def test_two_logins(client):
    second = dict(ACCOUNT, email="second@example.test")
    for body in (ACCOUNT, second):
        assert client.post(AUTH + "register/", body).status_code == 201
    first = client.post(AUTH + "login/", ACCOUNT).data
    client.credentials(HTTP_AUTHORIZATION="Bearer " + first["access"])
    patient = client.post(P, PATIENT).data
    doctor = client.post(D, DOCTOR).data
    data = {"patient": patient["id"], "doctor": doctor["id"]}
    link = client.post(M, data).data
    token = client.post(AUTH + "login/", second).data
    client.credentials(HTTP_AUTHORIZATION="Bearer " + token["access"])
    assert client.get(P).data["count"] == 0
    assert client.get(f"{P}{patient['id']}/").status_code == 404
    assert client.delete(f"{M}{link['id']}/").status_code == 404
    assert client.post(M, data).status_code == 400
    assert client.get(D).data["count"] == 1
    assert client.post(AUTH + "logout/", {"refresh": first["refresh"]}).status_code == 400
