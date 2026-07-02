import React, { useEffect, useState } from "react";
import axios from "axios";
import AnalyticsChart from "./AnalyticsChart";

function Dashboard() {
  const [data, setData] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [reportData, setReportData] = useState([]); // New state for report
  const [mode, setMode] = useState("live"); // live | recorded | none
  const [videoURL, setVideoURL] = useState("");
  const [loading, setLoading] = useState(false);

  // 1. Polling for Live Data
  useEffect(() => {
    fetchAll();
    const interval = setInterval(fetchAll, 3000);
    return () => clearInterval(interval);
  }, []);

  const fetchAll = async () => {
    try {
      const [dataRes, alertRes] = await Promise.all([
        axios.get("http://127.0.0.1:5000/data"),
        axios.get("http://127.0.0.1:5000/alerts")
      ]);
      setData(dataRes.data);
      setAlerts(alertRes.data);
    } catch (err) {
      console.error("API error:", err);
    }
  };

  // 2. Control Logic
  const startLive = async () => {
    try {
      await axios.post("http://127.0.0.1:5000/start_live");
      setMode("live");
      setVideoURL(`http://127.0.0.1:5000/video_feed?t=${Date.now()}`);
      setReportData([]); // Reset report when starting new session
    } catch (err) {
      alert("Failed to start live stream");
    }
  };

  const uploadVideo = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setLoading(true);
    const formData = new FormData();
    formData.append("file", file);
    try {
      await axios.post("http://127.0.0.1:5000/upload_video", formData);
      setMode("recorded");
      setVideoURL(`http://127.0.0.1:5000/video_feed?t=${Date.now()}`);
      setReportData([]);
    } catch (err) {
      alert("Video upload failed");
    } finally {
      setLoading(false);
    }
  };

  const stopAll = async () => {
    try {
      await axios.post("http://127.0.0.1:5000/stop_video");
      setMode("none");
      setVideoURL("");
    } catch (err) {
      console.error(err);
    }
  };

  const clearHistory = async () => {
    if (window.confirm("Delete all session data?")) {
      await axios.post("http://127.0.0.1:5000/clear_data");
      setReportData([]);
      setData([]);
      setAlerts([]);
    }
  };

  // 3. REPORT GENERATION
  const generateReport = async () => {
    try {
      const res = await axios.get(`http://127.0.0.1:5000/session_report?mode=${mode}`);
      if (res.data.error) {
        alert(res.data.error);
      } else {
        setReportData(res.data);
      }
    } catch (err) {
      alert("No data available to generate report.");
    }
  };

  const total = data.length;
  const attentive = data.filter(d => d.status === "Attentive").length;
  const notAttentive = data.filter(d => d.status === "Not Attentive").length;

  return (
    <div className="min-h-screen bg-gray-900 text-white p-6 font-sans">
      <header className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold text-blue-400">🎯 Attention Monitoring</h1>
        <button onClick={clearHistory} className="text-xs bg-gray-700 hover:bg-red-900 px-3 py-1 rounded transition">
          Reset System
        </button>
      </header>

      {/* TOP: ANALYTICS & CONTROLS */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        <div className="lg:col-span-2 bg-gray-800 p-5 rounded-xl border border-gray-700">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-semibold">📊 Session Insights</h2>
            <div className="flex gap-2">
              <button onClick={() => setMode("live")} className={`px-3 py-1 rounded text-sm ${mode === 'live' ? 'bg-green-600' : 'bg-gray-700'}`}>Live</button>
              <button onClick={() => setMode("recorded")} className={`px-3 py-1 rounded text-sm ${mode === 'recorded' ? 'bg-blue-600' : 'bg-gray-700'}`}>Recorded</button>
            </div>
          </div>
          <AnalyticsChart mode={mode} />
        </div>

        <div className="bg-gray-800 p-5 rounded-xl border border-gray-700 flex flex-col justify-center space-y-4">
          <button onClick={startLive} className="w-full bg-green-600 hover:bg-green-500 py-3 rounded-lg font-bold transition">▶ Start Live</button>
          <label className="w-full bg-blue-600 hover:bg-blue-500 py-3 rounded-lg font-bold text-center cursor-pointer transition">
            📁 {loading ? "Uploading..." : "Upload Video"}
            <input type="file" hidden onChange={uploadVideo} />
          </label>
          <button onClick={stopAll} className="w-full bg-red-600 hover:bg-red-500 py-3 rounded-lg font-bold transition">⏹ Stop Session</button>
          <button onClick={generateReport} className="w-full bg-purple-600 hover:bg-purple-500 py-3 rounded-lg font-bold transition">📋 Generate Full Report</button>
        </div>
      </div>

      {/* MIDDLE: VIDEO & ALERTS */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <div className="bg-black rounded-xl overflow-hidden border-2 border-gray-700 aspect-video flex items-center justify-center">
            {videoURL ? (
              <img src={videoURL} alt="stream" className="w-full h-full object-contain" />
            ) : (
              <div className="text-gray-500 text-center">
                <p className="text-5xl mb-2">📷</p>
                <p>Feed Offline</p>
              </div>
            )}
          </div>
        </div>

        <div className="space-y-4">
          <StatCard title="Active IDs" value={total} color="bg-gray-800" />
          <div className="bg-gray-800 p-4 rounded-xl h-64 overflow-y-auto border border-gray-700">
            <h2 className="text-lg font-bold mb-3 border-b border-gray-700 pb-2 text-red-400">🚨 Distraction Alerts</h2>
            {alerts.length === 0 ? (
              <p className="text-green-500 text-sm italic">Class is focused...</p>
            ) : (
              alerts.map((a, i) => (
                <div key={i} className="bg-red-500/10 p-2 rounded mb-2 border-l-4 border-red-500 text-xs">
                  ID <strong>{a.student_id}</strong> is distracted! ({a.time})
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* BOTTOM: THE REPORT TABLE */}
      {reportData.length > 0 && (
        <div className="mt-8 bg-gray-800 p-6 rounded-xl border border-purple-500/30 shadow-2xl animate-in fade-in duration-500">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-2xl font-bold text-purple-400">🎓 Final Session Report</h2>
            <button 
              onClick={() => window.print()} 
              className="bg-gray-700 hover:bg-gray-600 px-4 py-1 rounded text-sm"
            >
              Print to PDF
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-gray-700 text-gray-400 uppercase text-xs tracking-wider">
                  <th className="p-3">Student ID</th>
                  <th className="p-3">Session Time</th>
                  <th className="p-3 text-center">Attention Score</th>
                  <th className="p-3">Performance</th>
                </tr>
              </thead>
              <tbody>
                {reportData.map((row) => (
                  <tr key={row.student_id} className="border-b border-gray-700/50 hover:bg-gray-700/30 transition">
                    <td className="p-3 font-mono font-bold text-blue-300">ID {row.student_id}</td>
                    <td className="p-3 text-sm text-gray-300">{row.start_time} - {row.end_time}</td>
                    <td className="p-3">
                      <div className="flex items-center justify-center gap-3">
                        <div className="w-full bg-gray-900 rounded-full h-2 max-w-[100px]">
                          <div 
                            className={`h-2 rounded-full ${row.score > 70 ? 'bg-green-500' : row.score > 40 ? 'bg-yellow-500' : 'bg-red-500'}`} 
                            style={{ width: `${row.score}%` }}
                          ></div>
                        </div>
                        <span className="font-mono text-sm">{row.score}%</span>
                      </div>
                    </td>
                    <td className="p-3">
                      <span className={`px-3 py-1 rounded-full text-[10px] font-bold uppercase ${
                        row.status === "Excellent" ? "bg-green-500/20 text-green-400" : 
                        row.status === "Average" ? "bg-yellow-500/20 text-yellow-400" : "bg-red-500/20 text-red-400"
                      }`}>
                        {row.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

const StatCard = ({ title, value, color }) => (
  <div className={`${color} p-4 rounded-xl border border-white/10`}>
    <h3 className="text-gray-400 text-xs uppercase font-bold mb-1">{title}</h3>
    <p className="text-3xl font-mono">{value}</p>
  </div>
);

export default Dashboard;