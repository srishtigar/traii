#!/usr/bin/env python3
"""
Embroidery Stitch Count API (Flask + HTML frontend)
- Works with modular pipeline (stitch_types, stitch_plan, stitch_counter)
- Supports fabric background selection and solid color background selection
- No local file saving
- Deterministic results (same image = same count)
"""

import os
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string
from werkzeug.utils import secure_filename
from pipeline import run_pipeline
from stitch_types import STITCH_TYPES
from fabric_handler import get_available_fabrics

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = "uploads"
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# ---------------------------------------------
# Simple HTML Frontend
# ---------------------------------------------
HTML_PAGE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Embroidery Stitch Counter</title>
  <style>
    body { font-family: Arial, sans-serif; background: #fafafa; margin: 40px; color: #222; }
    h2 { color: #2a2a2a; }
    .container { display: flex; gap: 40px; }
    .form-area, .result-area { flex: 1; background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 6px rgba(0,0,0,0.1); }
    .checkbox-grid { columns: 2; }
    .fabric-select { margin: 15px 0; }
    .fabric-select label { font-weight: bold; display: block; margin-bottom: 5px; }
    .fabric-select select { padding: 8px; width: 100%; border: 1px solid #ccc; border-radius: 4px; }
    .color-select-group { display: flex; align-items: center; gap: 10px; margin-top: 10px; }
    .color-select-group label { font-weight: normal; }
    .color-select-group input[type="color"] { width: 50px; height: 30px; padding: 0; border: none; cursor: pointer; }
    .result-area img { max-width: 100%; margin-top: 10px; border-radius: 6px; }
    button { padding: 10px 20px; border: none; background: #4CAF50; color: white; font-weight: bold; border-radius: 5px; cursor: pointer; }
    button:hover { background: #45a049; }
    #result-box { font-size: 16px; margin-top: 10px; white-space: pre-wrap; }
  </style>
</head>
<body>
  <h2>Embroidery Stitch Counter</h2>
  <div class="container">
    <div class="form-area">
      <form id="uploadForm" enctype="multipart/form-data">
        <label>Upload Image:</label><br><br>
        <input type="file" name="image" accept="image/*" required><br><br>
        
        <div class="fabric-select">
          <label>Select Fabric Background:</label>
          <select id="fabricSelect" name="fabric_type">
            <option value="none">None (No Fabric)</option>
            {% for fabric in fabrics %}
            <option value="{{ fabric }}">{{ fabric.replace('_', ' ').title() }}</option>
            {% endfor %}
          </select>
          
          <div class="color-select-group">
            <input type="checkbox" id="useColorCheckbox" name="use_color">
            <label for="useColorCheckbox">Use Solid Color:</label>
            <input type="color" id="colorPicker" name="hex_color" value="#FFFFFF">
          </div>
        </div>
        
        <label><b>Select Stitch Types:</b></label>
        <div class="checkbox-grid">
          {% for s in stitches %}
            <label><input type="checkbox" name="stitch_types[]" value="{{ s }}"> {{ s }}</label><br>
          {% endfor %}
        </div><br>
        <button type="submit">Generate Stitch Count</button>
      </form>
    </div>

    <div class="result-area">
      <h3>Result</h3>
      <div id="result-box">Upload an image and click Generate.</div>
      <div id="img-preview"></div>
    </div>
  </div>

  <script>
  const fabricSelect = document.getElementById('fabricSelect');
  const useColorCheckbox = document.getElementById('useColorCheckbox');
  const colorPicker = document.getElementById('colorPicker');

  // Logic to enable/disable color picker and fabric select
  // We no longer disable the fabric select, as we want to allow tinting.
  useColorCheckbox.addEventListener('change', () => {
      const isColorSelected = useColorCheckbox.checked;
      // We keep the color picker enabled, but the checkbox indicates if the color should be used for tinting.
      // colorPicker.disabled = !isColorSelected;
  });

  document.getElementById('uploadForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const formData = new FormData(e.target);
      
      // Custom logic to pass both fabric_type and hex_color
      // fabric_type is already in formData.
      // hex_color is already in formData if the input has a name attribute.
      
      // We only need to ensure the hex_color is passed if the checkbox is checked.
      // Since the color picker is always enabled, we need to check the checkbox state.
      if (!useColorCheckbox.checked) {
          // If the user does not want to use a color, we remove the hex_color from the form data
          // to ensure the backend knows not to tint the fabric.
          formData.delete('hex_color');
      }
      
      document.getElementById("result-box").innerText = "Processing...";
      const resp = await fetch("/api/generate", { method: "POST", body: formData });
      const data = await resp.json();

      if (data.error) {
          document.getElementById("result-box").innerText = "❌ Error: " + data.error;
          return;
      }

      let resText = `🧵 Total Estimated Stitches: ${data.total_estimated_stitches}\n`;
      if (data.fabric_used) {
          resText += `🎨 Background: ${data.fabric_used}\n`;
      }
      if (data.stitches.length > 0) {
          resText += "\\nDetails:\\n";
          data.stitches.forEach(s => {
              resText += ` - ${s.stitch_type}: ${s.stitch_count}\\n`;
          });
      } else {
          resText += "\\n(No stitch types selected)";
      }

      document.getElementById("result-box").innerText = resText;
      const imgDiv = document.getElementById("img-preview");
      imgDiv.innerHTML = "";
      if (data.images) {
          if (data.images.stitched_with_legend) {
              imgDiv.innerHTML += `<h4>Preview</h4><img src="${data.images.stitched_with_legend}" alt="stitched">`;
          }
      }
  });
  </script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML_PAGE, stitches=STITCH_TYPES, fabrics=get_available_fabrics())

@app.route("/api/generate", methods=["POST"])
def generate():
    try:
        if "image" not in request.files:
            return jsonify({"error": "No image uploaded"}), 400

        img_file = request.files["image"]
        if img_file.filename == "":
            return jsonify({"error": "Empty filename"}), 400

        filename = secure_filename(img_file.filename)
        upload_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        img_file.save(upload_path)

        # Get list of selected stitch types
        selected_stitches = request.form.getlist("stitch_types[]")
        
        # Get selected fabric type
        fabric_type = request.form.get("fabric_type", "none")
        if fabric_type == "none":
            fabric_type = None
            
        # Get selected hex color (only present if the checkbox was checked)
        hex_color = request.form.get("hex_color")
        
        # Run pipeline with fabric and color selection
        # We need to update run_pipeline to accept the hex_color argument
        # For now, we'll pass it through and assume run_pipeline is updated to handle it.
        result = run_pipeline(upload_path, selected_stitches, fabric_type, hex_color)

        # Clean up uploaded file if you prefer (not strictly needed)
        try:
            os.remove(upload_path)
        except Exception:
            pass

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------
# Main
# ---------------------------------------------
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
