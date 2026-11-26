"""
Minimal LiveKit Browser Client & Token Server for Egyptian Voice Agent
======================================================================
Serves a lightweight WebRTC voice client on http://127.0.0.1:8088
using LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET from .env.
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from dotenv import load_dotenv
from livekit import api

LAB_ROOT = Path(__file__).resolve().parent
load_dotenv(LAB_ROOT / ".env")
load_dotenv(LAB_ROOT.parent / ".env", override=False)

HTML_PAGE = """<!doctype html>
<html lang="en" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Egyptian Voice Agent — LiveKit Room</title>
  <script src="https://cdn.jsdelivr.net/npm/livekit-client/dist/livekit-client.umd.min.js"></script>
  <style>
    body { margin: 0; font-family: Inter, system-ui, sans-serif; background: #09090f; color: #f4f4f5; display: flex; min-height: 100vh; align-items: center; justify-content: center; }
    .card { width: 100%; max-width: 560px; background: #11121c; border: 1px solid #27273a; border-radius: 18px; padding: 28px; box-shadow: 0 20px 50px rgba(0,0,0,0.5); }
    h1 { margin: 0 0 6px; font-size: 20px; }
    p { margin: 0 0 18px; color: #a1a1aa; font-size: 13px; }
    label { display: block; font-size: 12px; color: #a1a1aa; margin-bottom: 6px; }
    input { width: 100%; box-sizing: border-box; padding: 10px 12px; border-radius: 10px; border: 1px solid #27273a; background: #09090f; color: #fff; margin-bottom: 14px; font-size: 14px; }
    .row { display: flex; gap: 10px; }
    button { flex: 1; padding: 12px; border: 0; border-radius: 10px; font-weight: 600; cursor: pointer; font-size: 14px; }
    .btn-primary { background: linear-gradient(135deg, #7c3aed, #0891b2); color: #fff; }
    .btn-danger { background: #dc2626; color: #fff; }
    .btn-muted { background: #27273a; color: #e4e4f7; }
    button:disabled { opacity: 0.45; cursor: not-allowed; }
    .badge { display: inline-block; margin-top: 16px; padding: 6px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; background: #1e1b2e; color: #c4b5fd; border: 1px solid #4c1d95; }
    .status { margin-top: 12px; padding: 12px; border-radius: 10px; background: #09090f; border: 1px solid #27273a; font-family: monospace; font-size: 12px; color: #22d3ee; min-height: 90px; max-height: 220px; overflow-y: auto; white-space: pre-wrap; }
  </style>
</head>
<body>
  <div class="card">
    <h1>Egyptian Voice Agent (LiveKit Room)</h1>
    <p>Two-way Cairene Egyptian Arabic conversation with VoiceTut Egyptian Tashkeel (RTX 4060).</p>
    <label>Room Name</label>
    <input id="roomName" value="egyptian-voice-room" />
    <label>Your Name</label>
    <input id="identity" value="egyptian-user" />
    <div class="row">
      <button id="connectBtn" class="btn-primary">Connect & Enable Mic</button>
      <button id="muteBtn" class="btn-muted" disabled>Mute Mic</button>
      <button id="disconnectBtn" class="btn-danger" disabled>Disconnect</button>
    </div>
    <div><span id="stateBadge" class="badge">Disconnected</span></div>
    <div id="status" class="status">Ready. Click "Connect & Enable Mic" to join the LiveKit Room.</div>
    <div id="audioContainer"></div>
  </div>
  <script>
    let room = null;
    let micMuted = false;
    const badgeEl = document.getElementById("stateBadge");
    const statusEl = document.getElementById("status");
    const setBadge = (t) => { badgeEl.textContent = t; };
    const appendLog = (m) => {
      const ts = new Date().toLocaleTimeString();
      statusEl.textContent += `\\n[${ts}] ${m}`;
      statusEl.scrollTop = statusEl.scrollHeight;
    };

    const syncAgentState = (p) => {
      if (!p || !p.identity.startsWith("agent")) return;
      const st = p.attributes && p.attributes["lk.agent.state"];
      if (st === "listening") setBadge("Listening");
      else if (st === "thinking") setBadge("Thinking...");
      else if (st === "speaking") setBadge("Speaking");
      else if (st === "initializing") setBadge("Agent initializing...");
      else setBadge("Agent joined");
    };

    document.getElementById("connectBtn").onclick = async () => {
      try {
        const roomName = document.getElementById("roomName").value.trim() || "egyptian-voice-room";
        const identity = document.getElementById("identity").value.trim() || "egyptian-user";
        statusEl.textContent = "";
        setBadge("Connecting...");
        appendLog("Fetching LiveKit token...");
        const res = await fetch(`/token?room=${encodeURIComponent(roomName)}&identity=${encodeURIComponent(identity)}`);
        const data = await res.json();
        if (!res.ok) { setBadge("Error"); appendLog("Token error: " + JSON.stringify(data)); return; }

        room = new LivekitClient.Room({ adaptiveStream: true, dynacast: true });

        room.on(LivekitClient.RoomEvent.ParticipantConnected, (p) => {
          appendLog(`Participant joined: ${p.identity}`);
          if (p.identity.startsWith("agent")) {
            setBadge("Agent joined");
            syncAgentState(p);
          }
        });

        room.on(LivekitClient.RoomEvent.ParticipantAttributesChanged, (changed, p) => {
          syncAgentState(p);
        });

        room.on(LivekitClient.RoomEvent.TrackSubscribed, (track, pub, participant) => {
          if (track.kind === LivekitClient.Track.Kind.Audio) {
            const el = track.attach();
            el.autoplay = true;
            document.getElementById("audioContainer").appendChild(el);
            appendLog(`Subscribed to agent audio (${participant.identity}).`);
            syncAgentState(participant);
          }
        });

        room.on(LivekitClient.RoomEvent.LocalTrackPublished, () => {
          appendLog("Microphone track published (AEC + Noise Suppression enabled).");
        });

        room.on(LivekitClient.RoomEvent.Disconnected, () => {
          setBadge("Disconnected");
          appendLog("Disconnected from LiveKit room.");
          document.getElementById("connectBtn").disabled = false;
          document.getElementById("muteBtn").disabled = true;
          document.getElementById("disconnectBtn").disabled = true;
        });

        await room.connect(data.url, data.token);
        setBadge("Connected to LiveKit");
        appendLog(`Connected to ${roomName} as ${identity}.`);

        // Check if agent is already in room
        room.remoteParticipants.forEach((p) => {
          if (p.identity.startsWith("agent")) {
            appendLog(`Agent already in room: ${p.identity}`);
            syncAgentState(p);
          }
        });

        await room.localParticipant.setMicrophoneEnabled(true, {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        });

        document.getElementById("connectBtn").disabled = true;
        document.getElementById("muteBtn").disabled = false;
        document.getElementById("disconnectBtn").disabled = false;
      } catch (err) {
        setBadge("Error");
        appendLog("Error: " + (err.message || err));
      }
    };

    document.getElementById("muteBtn").onclick = async () => {
      if (!room) return;
      micMuted = !micMuted;
      await room.localParticipant.setMicrophoneEnabled(!micMuted);
      document.getElementById("muteBtn").textContent = micMuted ? "Unmute Mic" : "Mute Mic";
      appendLog(micMuted ? "Microphone muted." : "Microphone unmuted.");
    };

    document.getElementById("disconnectBtn").onclick = async () => {
      if (room) await room.disconnect();
    };
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            try:
                self.wfile.write(body)
            except (ConnectionAbortedError, BrokenPipeError):
                pass
        elif parsed.path == "/token":
            qs = parse_qs(parsed.query)
            room = qs.get("room", ["egyptian-voice-room"])[0]
            identity = qs.get("identity", ["egyptian-user"])[0]
            url = os.getenv("LIVEKIT_URL", "")
            key = os.getenv("LIVEKIT_API_KEY", "")
            secret = os.getenv("LIVEKIT_API_SECRET", "")
            token = (
                api.AccessToken(key, secret)
                .with_identity(identity)
                .with_name(identity)
                .with_grants(api.VideoGrants(room_join=True, room=room))
                .to_jwt()
            )
            payload = json.dumps({"url": url, "token": token, "room": room, "identity": identity}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            try:
                self.wfile.write(payload)
            except (ConnectionAbortedError, BrokenPipeError):
                pass
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    print("LiveKit Browser Client running on http://127.0.0.1:8088", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8088), Handler).serve_forever()
