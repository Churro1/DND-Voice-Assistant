"use client";

import { useState, useEffect, useRef } from "react";

export default function Home() {
  const [isListening, setIsListening] = useState(false);
  const [lastTranscript, setLastTranscript] = useState("");
  const [matchedEntities, setMatchedEntities] = useState<any[]>([]);
  
  const ws = useRef<WebSocket | null>(null);
  const recognitionRef = useRef<any>(null);
  const isListeningRef = useRef(isListening);

  useEffect(() => {
    isListeningRef.current = isListening;
  }, [isListening]);

  useEffect(() => {
    ws.current = new WebSocket("ws://localhost:8000/ws");
    
    ws.current.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.status === "success") {
        setMatchedEntities((prev) => [data, ...prev].slice(0, 10));
      }
    };

    return () => {
      ws.current?.close();
    };
  }, []);

  useEffect(() => {
    if (typeof window === "undefined") return;

    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;    
    if (!SpeechRecognition) {
      console.error("Speech Recognition API is not supported in this browser.");
      return;
    }

    const recognition = new SpeechRecognition();
    recognitionRef.current = recognition;
    recognition.continuous = true;
    recognition.interimResults = false;

    recognition.onresult = (event: any) => {
      const current = event.resultIndex;
      const transcript = event.results[current][0].transcript;
      
      setLastTranscript(transcript);
      
      if (ws.current && ws.current.readyState === WebSocket.OPEN) {
        ws.current.send(transcript);
      }
    };

    recognition.onend = () => {
      if (isListeningRef.current) {
        try {
          recognition.start();
        } catch (e) {
          console.error("Failed to restart recording", e);
        }
      }
    };

    return () => {
      recognition.stop();
      recognition.onresult = null;
      recognition.onend = null;
    };
  }, []);

  const toggleListening = () => {
    if (isListening) {
      recognitionRef.current?.stop();
      setIsListening(false);
    } else {
      try {
        recognitionRef.current?.start();
      } catch (e) {
        // Fail silently if the browser engine is already running
      }
      setIsListening(true);
    }
  };

  return (
    <main className="min-h-screen bg-gray-950 text-gray-100 p-8 font-sans">
      <div className="max-w-4xl mx-auto space-y-8">
        
        <div className="flex flex-col items-center justify-center space-y-4 bg-gray-900 p-6 rounded-2xl border border-gray-800">
          <h1 className="text-3xl font-bold tracking-tight">D&D Audio Assistant</h1>
          
          <button
            onClick={toggleListening}
            className={`px-8 py-4 rounded-full text-lg font-semibold transition-all duration-300 ${
              isListening 
                ? "bg-red-500/20 text-red-500 border-2 border-red-500 animate-pulse" 
                : "bg-emerald-600 hover:bg-emerald-500 text-white border-2 border-transparent"
            }`}
          >
            {isListening ? "🔴 Listening (Tap to Stop)" : "🎙️ Start Listening"}
          </button>
          
          {lastTranscript && (
            <p className="text-gray-400 italic text-sm text-center">
              Heard: "{lastTranscript}"
            </p>
          )}
        </div>

        <div className="space-y-4">
          <h2 className="text-xl font-semibold text-gray-400 border-b border-gray-800 pb-2">Recent Matches</h2>
          
          {matchedEntities.length === 0 && (
            <div className="text-center text-gray-600 py-12">
              Waiting for voice commands... Try saying "Fireball" or "Longsword".
            </div>
          )}

          <div className="grid gap-4">
            {matchedEntities.map((entity, idx) => (
              <div 
                key={idx} 
                className="bg-gray-900 border border-gray-800 rounded-xl p-5 shadow-lg flex flex-col space-y-2 animate-in slide-in-from-top-2 fade-in duration-300"
              >
                <div className="flex justify-between items-start">
                  <div>
                    <h3 className="text-2xl font-bold text-emerald-400">{entity.matched_name}</h3>
                    <span className="inline-block px-2 py-1 mt-1 bg-gray-800 text-gray-300 text-xs rounded uppercase tracking-wider">
                      {entity.category}
                    </span>
                  </div>
                  <div className="text-right">
                    <div className="text-xs text-gray-500">Match Confidence</div>
                    <div className="text-sm font-mono text-emerald-500">{entity.confidence}%</div>
                    <div className="text-xs text-gray-600 mt-1">Type: {entity.match_type}</div>
                  </div>
                </div>
                
                {entity.alternatives && entity.alternatives.length > 0 && (
                  <div className="pt-3 mt-3 border-t border-gray-800">
                    <span className="text-xs text-gray-500 mr-2">Did you mean:</span>
                    <div className="flex gap-2 flex-wrap mt-1">
                      {entity.alternatives.map((alt: any, i: number) => (
                         <span key={i} className="text-xs bg-gray-800 px-2 py-1 rounded text-gray-400">
                            {alt.name}
                         </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

      </div>
    </main>
  );
}