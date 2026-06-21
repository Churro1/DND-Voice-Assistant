# Development Roadmap: D&D REAL-TIME AUDIO ASSISTANT (Zrok & Fuzzy Logic Edition)

**Proposed Technology Stack:**

- **Frontend UI & Audio Capture:** Next.js (or Vite/React)
- **Audio Transcription:** Native Browser Web Speech API (No AI models needed)
- **Backend API & WebSocket Server:** FastAPI
- **Database & Caching:** SQLite (Built-in, fully local)
- **Entity Extraction:** Lightweight Fuzzy Matching Algorithm (e.g., RapidFuzz / Levenshtein distance)
- **Data Source:** Open5e API (https://open5e.com/)

---

## Phase 1: Setup & Architecture

- Initialize the frontend repository (Next.js/Vite) and configure routing.
- Initialize the backend repository (FastAPI), setting up WebSockets.
- Set up the local SQLite database to act as a cache for data pulled from the Open5e API (spells, weapons, items, monsters).
- Write a backend script to initially seed the SQLite database with basic entity names from the Open5e API to enable fast fuzzy matching.
- Establish the Git workflow and repository structure.

## Phase 2: Unit Testing Framework

- **Backend Tests:** Write tests for the fuzzy matching algorithm to ensure it correctly identifies misspelled or poorly transcribed keywords (e.g., mapping "fire ball" or "farball" to "Fireball").
- Test interactions with the Open5e API, ensuring the backend successfully fetches and caches details in SQLite before returning them.
- **Frontend Tests:** Implement unit tests for the React components, specifically the dashboard cards and WebSocket connection handlers.
- Write tests for the text-parsing utility functions that handle debounce limits.

## Phase 3: Core Program & API Integration

- Implement the browser's native `SpeechRecognition` API (Web Speech API) in the frontend to handle speech-to-text directly on the iPad/Client, eliminating the need for a backend AI model.
- Establish a WebSocket connection to stream the transcribed text strings from the frontend to the backend.
- Implement the extraction engine: the backend receives the text and uses a fast fuzzy-matching algorithm to guess the intended D&D entity against the SQLite cache.
- Fetch full entity details from the Open5e API if they aren't fully cached, save the result in SQLite, and push the extracted JSON payload back through the WebSocket to the frontend.

## Phase 4: Extensive Integration Testing

- Perform end-to-end (E2E) testing simulating a live D&D game environment.
- Test the frontend Web Speech API across different browsers (Safari on iPad, Chrome on Desktop) to account for quirks in native transcription.
- Measure and optimize round-trip latency (Speech → Native Text → Fuzzy Match → Open5e Fetch → UI update). Target < 1.5 seconds.
- Stress-test the WebSockets by simulating long game sessions (3-4 hours) to monitor memory leaks or connection drops.

## Phase 5: UI / UX Implementation

- Design a non-intrusive, dark-themed dashboard optimized for an iPad/tablet at the gaming table.
- Create "Entity Cards" that dynamically render different stats based on the type of item (e.g., damage dice for weapons, casting time and range for spells) sourced from Open5e data.
- Implement an auto-scrolling feed or stack layout so the newest items appear prominently, while older items fade into a history list.
- Implement UI debounce: If a player says "sword" three times in a sentence, the UI should only render the card once to prevent flickering.

## Phase 6: Polishing & Refinement

- Implement graceful error handling (e.g., visual microphone status indicators, handling WebSocket disconnects, or Open5e API rate limits/timeouts).
- Refine the fuzzy matching thresholds (score cutoffs) so random conversation doesn't accidentally trigger wrong spells.
- Optimize frontend performance by ensuring only the necessary components re-render when a new item is detected.
- Allow for filtering (select spells to only get results from spells list). Have a see more potential matches button to account for mistakes.
- Make sure it all works on ipad with touchscreen.
- Make the color change (or something) based on what spell was cast or creature or item etc.

## Phase 7: Local Hosting & Zrok Tunneling

- Set up a start script to easily launch both the backend server and frontend development server locally on your computer.
- Install and configure **zrok.io** on your computer.
- Use zrok to create a secure, public HTTPS tunnel to your locally running frontend (e.g., running `zrok share public localhost:3000`).
- Send the generated zrok.io URL to your friend. They can open it on their iPad from anywhere.
- **Note:** Because zrok provides an HTTPS connection out-of-the-box, the iPad Safari browser will safely grant microphone permissions for the native Web Speech API without needing to mess with local IP addresses or custom SSL certificates.
