from fastapi import FastAPI

app = FastAPI(title="Chrysalis API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Report that the API is ready to accept requests."""
    return {"status": "ok"}
