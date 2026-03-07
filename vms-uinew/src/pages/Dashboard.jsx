import React, { useState } from "react";
import "./Dashboard.css";
import WebRTCPlayerSimple from "../components/WebRTCPlayerSimple";
function Dashboard() {

  // Cameras coming from MediaMTX paths
  const cameras = [
  { id: 1, name: "Camera 1", path: "cam1" },
  { id: 2, name: "Camera 2", path: "cam2" },
  { id: 3, name: "Camera 3", path: "cam3" },
  { id: 4, name: "Camera 4", path: "cam4" },
  { id: 5, name: "Camera 5", path: "cam5" }


];

  const [selectedCamera, setSelectedCamera] = useState(null);

  return (
    <div className="dashboard">

      {/* Top bar */}
      <div className="topbar">
        <div className="tabs">
          <div className="tab active">Views</div>
          <div className="tab">Configuration</div>
          <div className="tab">+</div>
        </div>
      </div>

      {/* Main content */}
      <div className="content">

        {/* Sidebar */}
        <div className="sidebar">
          <input
            className="filter-input"
            placeholder="Type to filter"
          />

          <div className="folder-title">Cameras</div>

          {cameras.map((cam) => (
            <div
              key={cam.id}
              className={`camera-item ${
                selectedCamera?.id === cam.id ? "active" : ""
              }`}
              onClick={() => setSelectedCamera(cam)}
            >
              🎥 {cam.name}
            </div>
          ))}
        </div>

        {/* Video area */}
        <div className="video-area">

          {!selectedCamera && (
            <div className="no-camera">
              Select a camera to start streaming
            </div>
          )}

          {selectedCamera && (
            <div className="video-player">
            <WebRTCPlayerSimple
              serverUrl={`ws://localhost:3333/app/${selectedCamera.path}`}
              readerId={selectedCamera.id}
            />
            </div>
          )}

        </div>

      </div>

    </div>
  );
}

export default Dashboard;