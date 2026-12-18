# Interview notes

|Question|Implementation answer|
|---|---|
|Why Django and DRF?|ModelViewSet handles conventional CRUD. GenericAPIView allows the two distinct mapping lookups.|
|Why PostgreSQL?|Expression uniqueness and transactional constraints enforce invariants across workers.|
|Why a custom user?|Email is USERNAME_FIELD from migration one. The manager normalizes login lookups.|
|How are passwords stored?|create_user calls set_password for a salted Django hash. Registration validates before insertion.|
|How does JWT work?|Simple JWT issues a short access token and rotating refresh. Authentication loads the active user. Logout blacklists the current refresh.|
|How are private patients protected?|Filter before detail lookup, verify Owner and set created_by on the server.|
|How do doctor permissions work?|DirectoryAccess permits safe reads and checks creator or superuser for writes.|
|Why a separate mapping?|Each association needs its own deletion ID and assignment timestamp.|
|What stops duplicate races?|The pair constraint makes one insert win. The other transaction rolls back and receives 400.|
|Where are transactions used?|Registration and assignment isolate constraint failures. The seed command runs atomically.|
|How do you avoid N+1 queries?|Return FK IDs and query assigned doctors through a join. Query-count tests protect the page cost.|
|How does Compose start?|Database health gates migrate. Successful migration gates Gunicorn.|
|How does CI work?|A temporary PostgreSQL service supports migrations and pytest. Separate steps validate schema, packaging, lint and dependencies.|
|How would you scale?|Measure query latency, tune connection budgets, centralize throttling and add workers. Evaluate cursor pagination for deep pages.|
|What trade-offs matter?|Shared doctor deletion cascades across users. Local throttles simplify setup but cannot enforce a global quota.|
