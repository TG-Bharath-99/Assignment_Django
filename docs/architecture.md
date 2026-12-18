# Architecture

One deployment and one PostgreSQL schema serve four closely related resources. config.urls dispatches collection and detail routes. Security and common middleware run before DRF authenticates the bearer token, checks permissions and throttles requests. Serializers validate field types and allowed values. Views apply ownership and choose response status. The ORM handles relationships and parameterized SQL.

User authenticates by normalized email. An exact unique field supports Django's identifier checks and a Lower expression constraint protects against mixed-case inserts. Record is abstract, so patients and doctors each store an indexed creator FK and timestamps. Django cascades user deletion through both record types. Removing either endpoint removes its assignments, including assignments made by other users to a deleted shared doctor. Removing an assignment preserves both entities.

The assignment insert uses a short atomic block. PostgreSQL arbitrates competing writes via unique_assignment. Catching IntegrityError outside the block allows rollback before DRF responds with 400. The shared detail URL has separate handlers because a patient ID and a mapping ID can identify unrelated rows.

Assignment responses use primary keys directly. The doctor list for a patient checks ownership and joins through the mapping table. This avoids materializing related objects per row. Query tests expect count plus page retrieval and one extra lookup for patient ownership with forced authentication. Consider select_related or prefetch_related if nested output is added. Doctor search uses case-insensitive substring matching. Profile searches before adding specialized indexes.

Compose keeps PostgreSQL on an internal network with a persistent volume. The migration container waits for database health and exits before the API starts. Two Gunicorn workers share the database. Rate counters remain process-local.
