import React, { useEffect, useRef, useState, memo } from "react";

const WebRTCPlayerSimple = ({
  serverUrl,
  readerId,
  overlays = [],
  intrusionPoints = [],
  intrusionPolygons = [],
  referPoint,
  frameWidth = 1920,
  frameHeight = 1080,
  intrusionFrameWidth,
  intrusionFrameHeight,
}) => {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const pcRef = useRef(null);
  const wsRef = useRef(null);

  const [connected, setConnected] = useState(false);

  /* =========================
     WEBRTC (OME compatible)
     ========================= */
  useEffect(() => {
    let isClosed = false;
    let answerSent = false;

    async function start() {
      if (!serverUrl) return;

      const pc = new RTCPeerConnection({
        iceServers: [{ urls: "stun:stun.l.google.com:19302" }],
      });

      pcRef.current = pc;

      pc.addTransceiver("video", { direction: "recvonly" });

      pc.ontrack = (event) => {
        if (isClosed || !videoRef.current || !event.streams[0]) return;

        videoRef.current.srcObject = event.streams[0];
        videoRef.current.play().catch(() => {});
        setConnected(true);
      };

      pc.onicecandidate = (event) => {
        if (event.candidate && wsRef.current?.readyState === WebSocket.OPEN) {
          wsRef.current.send(
            JSON.stringify({
              command: "candidate",
              candidate: event.candidate.candidate,
              sdpMid: event.candidate.sdpMid,
              sdpMLineIndex: event.candidate.sdpMLineIndex,
            })
          );
        }
      };

      const ws = new WebSocket(serverUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        if (isClosed) {
          ws.close();
          return;
        }

        ws.send(JSON.stringify({ command: "request_offer" }));
      };

      ws.onmessage = async (evt) => {
        if (isClosed) return;

        const message = JSON.parse(evt.data);

        if (
          (message.command === "offer" || message.type === "offer") &&
          message.sdp &&
          !answerSent
        ) {
          answerSent = true;

          await pc.setRemoteDescription({
            type: "offer",
            sdp: message.sdp.sdp || message.sdp,
          });

          const answer = await pc.createAnswer();
          await pc.setLocalDescription(answer);

          ws.send(
            JSON.stringify({
              command: "answer",
              id: message.id,
              peer_id: message.peer_id,
              sdp: { type: "answer", sdp: answer.sdp },
            })
          );
        }

        if (Array.isArray(message.candidates)) {
          for (const c of message.candidates) {
            try {
              await pc.addIceCandidate(new RTCIceCandidate(c));
            } catch {}
          }
        }
      };

      ws.onclose = () => {
        if (!isClosed) setConnected(false);
      };
    }

    start();

    return () => {
      isClosed = true;
      setConnected(false);

      if (videoRef.current) videoRef.current.srcObject = null;

      wsRef.current?.close();
      pcRef.current?.close();
    };
  }, [serverUrl]);

  return (
    <div style={{ position: "relative", width: "100%", height: "100%", background: "#000" }}>
      <video
        ref={videoRef}
        autoPlay
        muted
        playsInline
        style={{ width: "100%", height: "100%", objectFit: "cover" }}
      />

      <canvas
        ref={canvasRef}
        style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
      />

      {!connected && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            color: "#fff",
          }}
        >
          Connecting…
        </div>
      )}
    </div>
  );
};

export default memo(WebRTCPlayerSimple);