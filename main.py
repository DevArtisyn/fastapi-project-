import uvicorn

if __name__ =="__main__":
    # for app.app:app we want are running the api in app which is in app.py file
    # host specifies any available domain i.e localhost 

    uvicorn.run("app.app:app",host="0.0.0.0",port=8000,reload=True)

