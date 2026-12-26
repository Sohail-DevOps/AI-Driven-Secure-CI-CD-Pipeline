from flask import Flask, render_template, request, jsonify
from app.ai_analyzer import analyze_logs
# from .ai_analyzer import analyze_logs

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "application": "AI DevOps Incident Analyzer",
        "version": "1.0.0"
    }), 200


@app.route("/analyze", methods=["POST"])
def analyze():

    data = request.get_json(silent=True) or {}
    logs = data.get("logs", "")

    if not isinstance(logs, str) or not logs.strip():
        return jsonify({"error": "Please provide application logs"}), 400

    if len(logs) > 10000:
        return jsonify({"error": "Log input exceeds the 10000-character limit"}), 413

    try:
        result = analyze_logs(logs)

        return jsonify({
            "status": "success",
            "analysis": result
        }), 200

    except Exception:
        app.logger.exception("AI log analysis failed")
        return jsonify({
            "error": "Unable to analyze logs. Check application configuration."
        }), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
