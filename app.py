from flask import Flask, render_template, request, jsonify
from main import get_comments_from_post, get_latest_post_comments

app = Flask(__name__)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.json
    mode = data.get("mode")
    query = data.get("query")

    if not query:
        return jsonify({"error": "Missing input"}), 400

    try:
        if mode == "username":
            comments = get_latest_post_comments(query)
        elif mode == "url":
            comments = get_comments_from_post(query)
        else:
            return jsonify({"error": "Invalid mode"}), 400

        return jsonify(comments)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True)
