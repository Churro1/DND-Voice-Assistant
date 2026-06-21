from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
from rapidfuzz import process, fuzz
import sqlite3
import json

DB_NAME = "dnd_cache.db"

# In-memory dictionaries
entity_names = []
entity_cache = {}
exact_match_dict = {} # New: Used for instant O(1) lookups for exact matches

@asynccontextmanager
async def lifespan(app: FastAPI):
    global entity_names, entity_cache, exact_match_dict
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT name, category, full_data FROM entities")
    rows = cursor.fetchall()
    
    for name, category, full_data in rows:
        entity_names.append(name)
        entity_cache[name] = {
            "category": category,
            "data": json.loads(full_data)
        }
        # Store a lowercase version pointing to the properly cased name
        exact_match_dict[name.lower()] = name
    
    conn.close()
    print(f"Loaded {len(entity_names)} entities into memory.")
    yield

app = FastAPI(lifespan=lifespan)

# --- 1. THE WEBSOCKET ROUTE ---
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("Client connected via WebSocket.")
    try:
        while True:
            transcribed_text = await websocket.receive_text()
            clean_text = transcribed_text.strip()
            lower_text = clean_text.lower()
            
            print(f"Received: '{clean_text}'")
            
            # 1. EXACT MATCH FAST-PATH
            # If the user perfectly spells it, bypass fuzzy math entirely.
            if lower_text in exact_match_dict:
                best_match = exact_match_dict[lower_text]
                matched_data = entity_cache[best_match]
                
                print(f"Exact match found! '{best_match}'")
                
                # Fetch alternatives just in case they meant something else that shares the exact word
                # (e.g. they typed "Sword" but meant "Shortsword")
                fuzz_results = process.extract(clean_text, entity_names, limit=6, scorer=fuzz.token_set_ratio)
                alternatives = [
                    {"name": alt_name, "score": round(score, 1), "category": entity_cache[alt_name]["category"]}
                    for alt_name, score, _ in fuzz_results if alt_name != best_match
                ][:3]
                
                await websocket.send_json({
                    "status": "success",
                    "match_type": "exact",
                    "matched_name": best_match,
                    "confidence": 100.0,
                    "category": matched_data["category"],
                    "stats": matched_data["data"],
                    "alternatives": alternatives
                })
                continue # Skip the fuzzy logic block below

            # 2. FUZZY MATCHING
            # Pull the top 4 closest matches
            results = process.extract(clean_text, entity_names, limit=6, scorer=fuzz.token_set_ratio)
            
            if results:
                best_match, top_score, _ = results[0]
                
                # Build the alternatives list from the remaining 5 items
                alternatives = [
                    {"name": alt_name, "score": round(score, 1), "category": entity_cache[alt_name]["category"]}
                    for alt_name, score, _ in results[1:]
                ]
                
                if top_score >= 80:
                    matched_data = entity_cache[best_match]
                    print(f"Fuzzy match found! '{best_match}' (Score: {top_score})")
                    
                    await websocket.send_json({
                        "status": "success",
                        "match_type": "fuzzy",
                        "matched_name": best_match,
                        "confidence": round(top_score, 1),
                        "category": matched_data["category"],
                        "stats": matched_data["data"],
                        "alternatives": alternatives
                    })
                else:
                    await websocket.send_json({
                        "status": "ignored",
                        "message": f"Top match '{best_match}' only scored {round(top_score, 1)}. Ignored.",
                        "alternatives": alternatives
                    })
    
    except WebSocketDisconnect:
        print("Client disconnected.")

# --- 2. THE TEST CLIENT ROUTE ---
@app.get("/")
async def get():
    html_content = """
    <!DOCTYPE html>
    <html>
        <head>
            <title>D&D Backend Test</title>
            <style>
                body { font-family: sans-serif; padding: 2rem; background: #121212; color: white; }
                .alt-badge { background: #333; padding: 4px 8px; border-radius: 4px; margin-right: 8px; font-size: 0.85em; }
                .score { color: #88ff88; }
            </style>
        </head>
        <body>
            <h2>Fuzzy Match Testing Client</h2>
            <p>Type a misspelled D&D item (e.g., "lite ning bolt") or an exact match.</p>
            <form action="" onsubmit="sendMessage(event)">
                <input type="text" id="messageText" autocomplete="off" style="padding: 10px; width: 300px;"/>
                <button style="padding: 10px;">Send via WebSocket</button>
            </form>
            <pre id="messages" style="background: #1e1e1e; padding: 1rem; margin-top: 1rem; border-radius: 8px; overflow-x: auto; white-space: pre-wrap;"></pre>
            <script>
                var ws = new WebSocket("ws://localhost:8000/ws");
                var messages = document.getElementById('messages');
                
                ws.onmessage = function(event) {
                    var data = JSON.parse(event.data);
                    var logContainer = document.createElement('div');
                    
                    // Format the header based on success/fail
                    var header = `<h3>${data.status === 'success' ? '✅ Match: ' + data.matched_name + ' (' + data.match_type + ')' : '❌ Ignored'}</h3>`;
                    
                    // Format alternatives
                    var altsHtml = '<p><strong>Alternatives:</strong><br/>';
                    if (data.alternatives && data.alternatives.length > 0) {
                        data.alternatives.forEach(alt => {
                            altsHtml += `<span class="alt-badge">${alt.name} <span class="score">[${alt.score}]</span></span>`;
                        });
                    } else {
                        altsHtml += "None";
                    }
                    altsHtml += '</p>';
                    
                    logContainer.innerHTML = header + altsHtml + `<details><summary>View Raw JSON</summary><pre style="font-size: 0.8em; color: #aaa;">${JSON.stringify(data, null, 2)}</pre></details>`;
                    
                    messages.prepend(logContainer);
                    messages.prepend(document.createElement('hr'));
                };
                
                function sendMessage(event) {
                    var input = document.getElementById("messageText");
                    ws.send(input.value);
                    input.value = '';
                    event.preventDefault();
                }
            </script>
        </body>
    </html>
    """
    return HTMLResponse(html_content)