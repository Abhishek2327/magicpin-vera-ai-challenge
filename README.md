# Vera Merchant AI Assistant

A production-ready FastAPI project boilerplate representing the core backend structure for magicpin's merchant AI assistant, **Vera**.

## Project Structure

```text
app/
    __init__.py
    main.py             # FastAPI entrypoint & router configuration

    api/                # API Routers for Vera's core endpoint interfaces
        __init__.py
        context.py      # /v1/context endpoints (Context ingestion/storage updates)
        tick.py         # /v1/tick endpoints (Outbound conversation generation trigger)
        reply.py        # /v1/reply endpoints (Inbound message / user reply conversation router)
        metadata.py     # /v1/metadata endpoints (Metadata/submission info)
        health.py       # /v1/healthz endpoints (Health and status checks)

    engine/             # Business intelligence & processing engines
        __init__.py
        composer.py        # Text generation & LLM prompting
        decision_engine.py # Core decision tree
        trigger_engine.py  # Outbound event router
        suppression.py     # Frequency & safety controls
        ranking.py         # Multi-action ranker

    models/             # Pydantic validation & database data models
        __init__.py
        context_models.py
        response_models.py

    storage/            # Repository pattern/stores for states & contexts
        __init__.py
        context_store.py
        conversation_store.py

    utils/              # Helpers and utilities
        __init__.py
        helpers.py

tests/                  # Testing codebase
```

## Setup and Running

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run uvicorn server**:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
   ```

## Endpoints Summary

- `GET /v1/healthz`: App health check
- `GET /v1/metadata`: Submission details
- `POST /v1/context`: Push new contextual data (e.g. merchant profile changes)
- `POST /v1/tick`: Poll/tick to generate outbound activities based on triggers
- `POST /v1/reply`: Process merchant/customer replies to ongoing conversations
