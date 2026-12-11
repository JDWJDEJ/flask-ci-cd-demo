from flask import Flask, jsonify

app = Flask(__name__)

VERSION = "1.0.0"


@app.route("/")
def index():
    return jsonify({
        "service": "flask-ci-cd-demo",
        "version": VERSION,
        "message": "Hello from GitHub Actions CI/CD pipeline"
    })


@app.route("/health")
def health():
    return jsonify({"status": "healthy", "version": VERSION})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
