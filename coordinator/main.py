from fastapi import FastAPI

app = FastAPI(title="Cluster Lab Coordinator")


@app.get("/health")
def health():
    return {"status": "ok"}