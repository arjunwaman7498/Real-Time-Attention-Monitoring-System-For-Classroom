import React from "react";
import { Bar } from "react-chartjs-2";
import {
  Chart as ChartJS,
  BarElement,
  CategoryScale,
  LinearScale,
  Tooltip,
  Legend
} from "chart.js";

ChartJS.register(
  BarElement,
  CategoryScale,
  LinearScale,
  Tooltip,
  Legend
);

function Charts({ data }) {
  const studentMap = {};

  data.forEach(d => {
    if (!studentMap[d.student_id]) studentMap[d.student_id] = [];
    studentMap[d.student_id].push(d.attention);
  });

  const labels = Object.keys(studentMap);
  const values = labels.map(id => {
    const arr = studentMap[id];
    return arr.reduce((a,b)=>a+b,0)/arr.length;
  });

  const chartData = {
    labels: labels,
    datasets: [
      {
        label: "Attention",
        data: values,
        backgroundColor: "rgba(75,192,192,0.6)"
      }
    ]
  };

  return (
    <div>
      <h2>📊 Performance</h2>
      <Bar data={chartData} />
    </div>
  );
}

export default Charts;