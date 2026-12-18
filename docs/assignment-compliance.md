# Requirement checklist

Implemented paths are listed below. Tests are written and pending execution against PostgreSQL.

|Requirement|Implementation|tests/test_api.py|
|---|---|---|
|Register and login (2)|Registration, SignIn, Register, Login, User|test_workflow, test_registration, test_tokens|
|Create, list, retrieve, replace, delete patients (5)|Patients, PatientData, Owner|test_workflow, test_isolation, test_invalid|
|Create, list, retrieve, replace, delete doctors (5)|Doctors, DoctorData, DirectoryAccess|test_workflow, test_isolation, test_queries|
|Assign, list, patient doctors, remove (4)|Assignments, AssignmentDetail, Assignment|test_workflow, test_route_and_constraints, test_race, test_isolation|
|JWT, throttling and revocation|Refresh, SignOut, settings|test_tokens, test_jwt, test_throttle|
|PostgreSQL ORM and integrity|clinic/models.py and migrations/0001_initial.py|test_route_and_constraints, test_race|
|Probes and docs|Health, Ready, config/urls.py|test_probes_schema|
|Docker, Postman, lint, audit and coverage|Compose, postman/, CI workflow|External checks pending|

- [x] Generate initial migration and run isolated model checks.
- [x] Write API handlers, tests, deployment files and reviewer documentation.
- [ ] Resolve dependencies and run Ruff, deployment checks and security audit.
- [ ] Apply migrations, run PostgreSQL tests and two-user smoke test, measure coverage and choose threshold.
- [ ] Start Compose, inspect Swagger, execute collection and validate CI on GitHub.
- [x] Publish to [GitHub](https://github.com/TG-Bharath-99/Assignment_Django) and deploy on Render (5cde714).
