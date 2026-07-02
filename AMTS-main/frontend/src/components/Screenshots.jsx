import React, { useEffect, useState } from "react";
import axios from "axios";

function Screenshots() {
  const [images, setImages] = useState([]);

  useEffect(() => {
    axios.get("http://127.0.0.1:5000/screenshots")
      .then(res => setImages(res.data));
  }, []);

  return (
    <div>
      <h2>📸 Screenshots</h2>
      <div className="grid grid-cols-5 gap-3">
        {images.map((img, i) => (
          <img
            key={i}
            src={`http://127.0.0.1:5000/screenshots/${img}`}
            alt=""
            className="rounded"
          />
        ))}
      </div>
    </div>
  );
}

export default Screenshots;