import os
import random
import csv
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_from_directory

app = Flask(__name__)

# Directories
BOT_DIR = "Mp3s - bot - cleaned"
HUMAN_DIR = "mp3s - human - cleaned"
DATA_DIR = os.environ.get("DATA_DIR", ".")
RESULTS_FILE = os.path.join(DATA_DIR, "results.csv")

# Initialize results file if it doesn't exist
if not os.path.exists(RESULTS_FILE):
    with open(RESULTS_FILE, mode='w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "session_id", "filename", "bot_audio", "human_audio", "user_choice", "bot_is_higher_quality", "human_is_higher_quality", "no_difference"])

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/pairs")
def get_pairs():
    bot_files = set(os.listdir(BOT_DIR))
    human_files = set(os.listdir(HUMAN_DIR))
    
    # We only care about matching mp3 files
    common_files = [f for f in bot_files.intersection(human_files) if f.endswith(".mp3")]
    
    pairs = []
    for f in common_files:
        pairs.append({
            "filename": f,
            "bot_url": f"/audio/bot/{f}",
            "human_url": f"/audio/human/{f}"
        })
    
    # Randomize the presentation order
    random.shuffle(pairs)
    
    return jsonify({"pairs": pairs})

@app.route("/api/submit", methods=["POST"])
def submit_results():
    data = request.json
    session_id = data.get("session_id")
    results = data.get("results", [])
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    with open(RESULTS_FILE, mode='a', newline='') as f:
        writer = csv.writer(f)
        for r in results:
            bot_hq = 1 if r["choice"] == "bot" else 0
            human_hq = 1 if r["choice"] == "human" else 0
            no_diff = 1 if r["choice"] == "none" else 0
            
            writer.writerow([
                timestamp,
                session_id,
                r["filename"],
                r["bot_url"],
                r["human_url"],
                r["choice"], # 'bot', 'human', or 'none'
                bot_hq,
                human_hq,
                no_diff
            ])
            
    return jsonify({"status": "success"})

@app.route("/audio/bot/<path:filename>")
def serve_bot_audio(filename):
    return send_from_directory(BOT_DIR, filename)

@app.route("/audio/human/<path:filename>")
def serve_human_audio(filename):
    return send_from_directory(HUMAN_DIR, filename)

if __name__ == "__main__":
    app.run(debug=True, port=5000)
