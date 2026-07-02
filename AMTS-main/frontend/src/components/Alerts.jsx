import React, { useEffect, useState } from "react";
import axios from "axios";

function Alerts() {
  const [alerts, setAlerts] = useState([]);

  useEffect(() => {
    fetchAlerts();
    const interval = setInterval(fetchAlerts, 3000);
    return () => clearInterval(interval);
  }, []);

  const fetchAlerts = async () => {
    const res = await axios.get("http://127.0.0.1:5000/alerts");
    setAlerts(res.data);
  };

  return (
    <div>
      <h2>🚨 Alerts</h2>
      {alerts.map((a, i) => (
        <p key={i} className="text-red-400">
          Student {a.student_id} is NOT attentive
        </p>
      ))}
    </div>
  );
}

export default Alerts;