from fastapi import FastAPI

app = FastAPI(title="Smart Waste Monitoring")

@app.get("/")
def home():
    return {"message": "Waste system running"}