from flask import Flask, jsonify, request

from app.agent import AgentError, answer_with_tools

CLIENT_ORIGINS = {"http://localhost:8080", "http://127.0.0.1:8080"}

app = Flask(__name__)


@app.after_request
def allow_client_origin(response):
    origin = request.headers.get("Origin")
    if origin in CLIENT_ORIGINS:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "POST, OPTIONS"
        response.vary.add("Origin")
    return response


@app.post("/query")
def query():
    body = request.get_json(silent=True)
    question = body.get("question") if isinstance(body, dict) else None

    if not isinstance(question, str) or not question.strip():
        return jsonify({
            "error": "bad_request",
            "message": "Send a non-empty question.",
        }), 400

    try:
        answer = answer_with_tools(question.strip())
    except AgentError as error:
        return jsonify({
            "error": "agent_unavailable",
            "message": str(error),
        }), 503

    return jsonify(answer)
