# Guestly — Platforma PMS/ERP klasy Multi-tenant SaaS (MVP v2)

Autorzy: **Michał Okoń, Kacper Rydz**  
Przedmiot: Inżynieria Oprogramowania (Politechnika Krakowska, WIEiK)

## Architektura MVP
Projekt realizuje architekturę **mikroserwisową** połączoną z **architekturą sterowaną zdarzeniami (EDA)** oraz wzorcem **Database per Service**:
- `api-gateway` (NGINX, port `8000`) — pojedynczy punkt wejścia do API.
- `booking-service` (Python / FastAPI, port `8001`, baza `booking_db`) — zarządzanie obiektami sieci, pokojami, gośćmi i rezerwacjami; publikacja zdarzeń `reservation.created` i `reservation.cancelled` do RabbitMQ z mechanizmem ponawiania (*Exponential Backoff*).
- `resource-forecast-service` (Python / FastAPI + Pandas + Scikit-learn, port `8002`, baza `forecast_db`) — asynchroniczny konsument zdarzeń RabbitMQ (*Idempotent Consumer* + *Dead Letter Queue*), przeliczanie stanów artykułów sanitarno-higienicznych, alerty magazynowe oraz prognozowanie obłożenia.
- `rabbitmq` (port `5672`, panel webowy `http://localhost:15672`, login/hasło: `guestly` / `guestly_password`).
- `postgres` (PostgreSQL 16, port `5432`, osobne bazy `booking_db` i `forecast_db`).

## Poprawki w wersji v2 (Rozdział 10 raportu)
- **BUG-01:** Dodano walidację sumarycznej pojemności rezerwowanych pokoi względem `guests_count` (HTTP `400 Bad Request`).
- **BUG-02:** Dodano weryfikację przynależności `guest_id` do `tenant_id` (izolacja Multi-tenancy, HTTP `404 Not Found`).
- **BUG-03:** Wdrożono mechanizm ponawiania połączenia z RabbitMQ (*Exponential Backoff*: 3 próby — 0.5 s, 1.0 s, 2.0 s).
- **BUG-04:** Wprowadzono jawną mapę obsługiwanych typów zdarzeń (`EVENT_DIRECTION`) w `ResourceService`, bezpiecznie ignorując nieznane zdarzenia.

## Uruchomienie projektu (Docker Compose)
```bash
docker compose up --build
```

## Uruchomienie testów automatycznych (Pytest) wewnątrz kontenerów
```bash
docker compose exec booking-service pytest -v
docker compose exec resource-forecast-service pytest -v
```
