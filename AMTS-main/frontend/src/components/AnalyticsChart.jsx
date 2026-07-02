import React, { useEffect, useState } from "react";
import axios from "axios";
import { Pie } from "react-chartjs-2";
import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend
} from "chart.js";

// Register chart components
ChartJS.register(ArcElement, Tooltip, Legend);

function AnalyticsChart({ mode }) {
  const [data, setData] = useState(null);

  // Fetch data when mode changes
  useEffect(() => {
    fetchData();

    const interval = setInterval(() => {
      fetchData();
    }, 3000); // auto refresh every 3 sec

    return () => clearInterval(interval);
  }, [mode]);

  const fetchData = async () => {
    try {
      const res = await axios.get(
        `http://127.0.0.1:5000/analytics?mode=${mode}`
      );

      setData(res.data);
    } catch (err) {
      console.error("Analytics error:", err);
    }
  };

  if (!data || data.error) {
    return <p className="text-gray-400">No analytics data yet</p>;
  }

  const chartData = {
    labels: ["Attentive", "Not Attentive"],
    datasets: [
      {
        data: [data.attentive, data.not_attentive],
        backgroundColor: ["#22c55e", "#ef4444"],
        borderWidth: 1
      }
    ]
  };

  return (
    <div>
      <h2 className="text-xl mb-3">📊 Attention Analytics ({mode})</h2>

      {/* 🔥 PERCENTAGE */}
      <p className="mb-2">
        ✅ Attentive: <span className="text-green-400">{data.att_percent}%</span>
      </p>

      <p className="mb-4">
        ❌ Not Attentive:{" "}
        <span className="text-red-400">{data.not_percent}%</span>
      </p>

      {/* 🔥 CHART */}
      <div className="max-w-sm">
        <Pie data={chartData} />
      </div>

      {/* 🔥 EXTRA INFO */}
      <div className="mt-4 text-sm text-gray-300">
        <p>Total Records: {data.total}</p>
        <p>Attentive Count: {data.attentive}</p>
        <p>Not Attentive Count: {data.not_attentive}</p>
      </div>
    </div>
  );
}

export default AnalyticsChart;