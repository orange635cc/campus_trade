from backend import create_app
from backend.tasks.timeout_scanner import start_scheduler

app = create_app()

if __name__ == "__main__":
    start_scheduler(app)
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)