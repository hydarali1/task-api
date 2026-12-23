# Task API

A small to-do list API. You can add, view, update and delete tasks.

By Ali Garba Aliyu and Abdallah Bello Aliyu (ESOF401)

## Tools

- Docker: packs the app and starts everything with one command
- GitHub Actions: installs, tests and builds the app after every push to main
- Prometheus: collects numbers from the app every 5 seconds
- Grafana: shows those numbers as charts

## How to run

You need Git and Docker Desktop, with Docker running.

    git clone https://github.com/hydarali1/task-api.git
    cd task-api
    docker compose up --build

Then open:

- App: http://localhost:8000/docs
- Health check: http://localhost:8000/health
- Prometheus: http://localhost:9090/targets
- Grafana: http://localhost:3000/dashboards (first login: admin / admin)

The charts are empty until you use the app.

To stop, press Ctrl + C, then run:

    docker compose down

## Run the tests

You need Python 3.11 or newer.

    python -m pip install -r requirements-dev.txt
    python -m pytest -v

## AI assistance

ChatGPT helped us write the prompt for this project. We wrote the application code, with some help from Claude on the code
and the project plan. Claude guided us through the setup and the configuration files, helped fix errors.
