from fastapi import FastAPI

from presentation.api.v1.products import app as products_app

app = FastAPI()



app.mount("/api/v1", products_app)

@app.get("/")       
def read_root():
    return {"message": "Hello World"}