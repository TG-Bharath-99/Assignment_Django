# Requirement checklist

Implemented paths are listed below. Backend #5 passed on fe6ba82 with PostgreSQL 17 and Newman against the CI server.

|Requirement|Implementation|tests/test_api.py|
|---|---|---|
|Register and login (2)|Registration, SignIn, Register, Login, User|test_workflow, test_registration, test_tokens|
|Create, list, retrieve, replace, delete patients (5)|Patients, PatientData, Owner|test_workflow, test_isolation, test_two_logins, test_invalid|
|Create, list, retrieve, replace, delete doctors (5)|Doctors, DoctorData, DirectoryAccess|test_workflow, test_isolation, test_queries|
|Assign, list, patient doctors, remove (4)|Assignments, AssignmentDetail, Assignment|test_workflow, test_route_and_constraints, test_race, test_isolation|
|JWT, throttling and revocation|Refresh, SignOut, settings|test_tokens, test_jwt, test_throttle|
|PostgreSQL ORM and integrity|clinic/models.py and migrations/0001_initial.py|test_route_and_constraints, test_race|
|Probes and docs|Health, Ready, config/urls.py|test_probes_schema|
|Docker, Postman, lint, audit and coverage|Compose, postman/, CI workflow|Backend #5 passed|

- [x] Generate initial migration and run isolated model checks.
- [x] Write API handlers, tests, deployment files and reviewer documentation.
- [x] Resolve dependencies and pass Ruff lint, formatting and pip-audit.
- [x] Apply migrations and run pytest with coverage, including two independent JWT logins.
- [x] Run Newman against Django, validate OpenAPI, parse Compose configuration and build the image.
- [ ] Review the measured coverage baseline before enforcing a threshold.
- [ ] Verify full local Compose startup, deployment checks and the public Swagger interface separately.
- [x] Publish to [GitHub](https://github.com/TG-Bharath-99/Assignment_Django) and deploy on Render (5cde714).
