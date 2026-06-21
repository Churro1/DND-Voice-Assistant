import sqlite3
import requests
import json

DB_NAME = "dnd_cache.db"

# Updated to use 'creatures' instead of 'monsters'.
# Removed 'races' and 'conditions' due to 2024 SRD terminology changes and API availability.
ENDPOINTS = {
    "spells": "https://api.open5e.com/v2/spells/?document__key=srd-2024",
    "creatures": "https://api.open5e.com/v2/creatures/?document__key=srd-2024",
    "backgrounds": "https://api.open5e.com/v2/backgrounds/?document__key=srd-2024",
    "feats": "https://api.open5e.com/v2/feats/?document__key=srd-2024",
    "classes": "https://api.open5e.com/v2/classes/?document__key=srd-2024",
    "magicitems": "https://api.open5e.com/v2/magicitems/?document__key=srd-2024",
    "weapons": "https://api.open5e.com/v2/weapons/?document__key=srd-2024",
    "armor": "https://api.open5e.com/v2/armor/?document__key=srd-2024"
}

def seed_data():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    for category, base_url in ENDPOINTS.items():
        print(f"Fetching {category}...")
        
        current_url = f"{base_url}&limit=100"
        inserted_count = 0
        
        while current_url:
            response = requests.get(current_url)
            
            if response.status_code != 200:
                print(f"Failed to fetch {category} at {current_url}. Status: {response.status_code}")
                break
                
            data = response.json()
            results = data.get("results", [])
            
            for item in results:
                # Safely fallback to 'title' if 'name' doesn't exist
                name = item.get("name") or item.get("title")
                
                if not name:
                    continue 
                    
                full_data = json.dumps(item) 
                
                try:
                    cursor.execute(
                        "INSERT INTO entities (name, category, full_data) VALUES (?, ?, ?)",
                        (name, category, full_data)
                    )
                    inserted_count += 1
                except sqlite3.IntegrityError:
                    pass 
            
            # Grab the next page URL provided by the API, or None if we are at the end
            current_url = data.get("next")
            
        print(f"Inserted {inserted_count} unique {category}.")

    conn.commit()
    conn.close()
    print("Seeding complete!")

if __name__ == "__main__":
    seed_data()