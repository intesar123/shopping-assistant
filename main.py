from fastapi import FastAPI

from presentation.api.v1.api import api_router as api_v1_router

#from presentation.api.v1.products import app as products_app

app = FastAPI()
app.include_router(api_v1_router)


#app.mount("/api/v1", products_app)

@app.get("/")       
def read_root():
    return {"message": "Hello World"}