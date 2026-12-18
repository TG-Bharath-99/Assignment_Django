# Synthetic workflow

Use the README registration and login steps. These illustrative JSON bodies assume patient 7, doctor 3 and mapping 11. Substitute returned IDs. Send Content-Type application/json and a bearer access token.

POST /api/patients/

```json
{"name":"Sample One","date_of_birth":"2000-01-01","gender":"other","phone_number":"5550123","address":"Test Road"}
```

POST /api/doctors/

```json
{"name":"Dr Example","specialization":"Neurology","hospital_name":"Demo","phone_number":"5550124","email":"doc@example.test"}
```

Both return 201 with submitted fields, id, created_by, timestamps and optional fields. PUT the full body with a changed name to /api/patients/7/ or /api/doctors/3/.

POST /api/mappings/ with `{"patient":7,"doctor":3}` returns 201, for example

```json
{"id":11,"patient":7,"doctor":3,"assigned_at":"2026-12-18T09:00:00Z"}
```

GET /api/mappings/7/ lists the assigned doctors. DELETE /api/mappings/11/ returns 204. Delete the patient and doctor separately.

A future birth date yields 400 with `{"date_of_birth":["Birth date cannot be in the future."]}`. Expect 401 for invalid credentials, 403 for forbidden doctor edits, 404 for hidden private details, 405 for unsupported methods and 429 when throttled.

POST /api/auth/token/refresh/ with `{"refresh":"<current refresh>"}`. Replace both tokens from the response. POST /api/auth/logout/ with the new refresh in the same shape and the current bearer header.
