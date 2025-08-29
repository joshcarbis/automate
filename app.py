# app.py - Complete Flask Application for Bambu P1S Dashboard
from flask import Flask, render_template, request, jsonify, redirect, url_for, send_from_directory
import json
import os
from datetime import datetime
import subprocess
import time
import platform

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-change-this'

# Configuration - UPDATE THESE PATHS FOR YOUR SETUP
BAMBU_STUDIO_PATH = r"C:\Program Files\BambuStudio\bambu-studio.exe"  # Update this path
FUSION360_SCRIPT_PATH = r"C:\Users\joshc\AppData\Roaming\Autodesk\Autodesk Fusion 360\API\Scripts"  # Update this path

# Product templates database - UPDATE THESE PATHS TO YOUR ACTUAL FUSION 360 FILES
PRODUCTS = {
    "classic_paddle": {
        "name": "Classic Paddle",
        "description": "Traditional wooden-style paddle with custom text",
        "model_file": r"C:\automate\models\headband.f3d",  # UPDATE THIS PATH
        "fusion_script": "modify_existing_model.py",
        "estimated_time": "2h 30m",
        "material": "PLA",
        "image": "paddle.jpg",
        "text_fields": [
            {"name": "main_text", "label": "Main Text", "max_length": 20},
            {"name": "subtitle", "label": "Subtitle (optional)", "max_length": 15, "required": False}
        ]
    },
    "heart_paddle": {
        "name": "Heart-Shaped Paddle",
        "description": "Romantic heart design with personalization",
        "model_file": r"C:\path\to\your\models\heart_paddle.f3d",  # UPDATE THIS PATH
        "fusion_script": "modify_existing_model.py", 
        "estimated_time": "3h 15m",
        "material": "PETG",
        "image": "heart_paddle.jpg",
        "text_fields": [
            {"name": "names", "label": "Names", "max_length": 25},
            {"name": "date", "label": "Date", "max_length": 12, "required": False}
        ]
    },
    "custom_keychain": {
        "name": "Custom Keychain",
        "description": "Personalized keychain with text and symbols",
        "model_file": r"C:\path\to\your\models\keychain.f3d",  # UPDATE THIS PATH
        "fusion_script": "modify_existing_model.py",
        "estimated_time": "45m",
        "material": "PLA",
        "image": "keychain.jpg", 
        "text_fields": [
            {"name": "text", "label": "Text", "max_length": 12}
        ]
    }
}

# Print queue storage (in production, use a database)
PRINT_QUEUE = []

class BambuStudioLauncher:
    """Handler for launching Bambu Studio with generated models"""
    
    def __init__(self, bambu_studio_path):
        self.bambu_studio_path = bambu_studio_path
        self.is_windows = platform.system() == "Windows"
        self.is_mac = platform.system() == "Darwin"
        self.is_linux = platform.system() == "Linux"
    
    def check_bambu_studio_installed(self):
        """Check if Bambu Studio is installed and accessible"""
        if not os.path.exists(self.bambu_studio_path):
            # Try common installation paths
            common_paths = [
                r"C:\Program Files\BambuStudio\bambu-studio.exe",
                r"C:\Program Files (x86)\BambuStudio\bambu-studio.exe",
                r"C:\Users\{}\AppData\Local\BambuStudio\bambu-studio.exe".format(os.getlogin()),
                "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio",  # Mac
                "/usr/bin/bambu-studio",  # Linux
                "/opt/BambuStudio/bambu-studio"  # Linux alternative
            ]
            
            for path in common_paths:
                if os.path.exists(path):
                    self.bambu_studio_path = path
                    return True
            return False
        return True
    
    def open_in_bambu_studio(self, model_path):
        """Open the generated model in Bambu Studio"""
        try:
            if not self.check_bambu_studio_installed():
                return False, "Bambu Studio not found. Please install Bambu Studio or update the path in app.py"
            
            if not os.path.exists(model_path):
                return False, f"Model file not found: {model_path}"
            
            # Launch Bambu Studio with the model file
            if self.is_windows:
                cmd = [self.bambu_studio_path, model_path]
            elif self.is_mac:
                cmd = ["open", "-a", self.bambu_studio_path, model_path]
            else:  # Linux
                cmd = [self.bambu_studio_path, model_path]
            
            # Use subprocess to open Bambu Studio
            process = subprocess.Popen(cmd, 
                                     stdout=subprocess.PIPE, 
                                     stderr=subprocess.PIPE,
                                     creationflags=subprocess.CREATE_NEW_CONSOLE if self.is_windows else 0)
            
            print(f"Opened {model_path} in Bambu Studio")
            return True, "Successfully opened in Bambu Studio"
            
        except Exception as e:
            print(f"Error opening Bambu Studio: {e}")
            return False, f"Failed to open Bambu Studio: {str(e)}"
    
    def get_status(self):
        """Get Bambu Studio installation status"""
        if self.check_bambu_studio_installed():
            return {"status": "ready", "path": self.bambu_studio_path}
        else:
            return {"status": "not_found", "path": "Not installed"}

class Fusion360Manager:
    """Handler for Fusion 360 automation"""
    
    def __init__(self, script_path):
        self.script_path = script_path
    
    def generate_model(self, product_key, customization_data):
        """Prepare parameters for Fusion 360 manual script execution"""
        try:
            product_info = PRODUCTS[product_key]
            model_file = product_info.get("model_file", "")
            
            timestamp = int(time.time())
            output_filename = f"{product_key}_{timestamp}.3mf"
            output_path = os.path.abspath(f"C:\\automate\\output\\{output_filename}")
            
            # Ensure output directory exists
            output_dir = os.path.dirname(output_path)
            os.makedirs(output_dir, exist_ok=True)
            
            # Create parameters for Fusion 360
            params = {
                "output_path": output_path,
                "model_file": model_file,
                "customization": customization_data,
                "product_info": product_info
            }
            
            # Write to fixed location for Fusion 360
            fusion_params_file = r"C:\automate\temp\fusion_params.json"
            os.makedirs(os.path.dirname(fusion_params_file), exist_ok=True)
            
            with open(fusion_params_file, 'w') as f:
                json.dump(params, f, indent=2)
            
            print(f"✅ Parameters ready for Fusion 360: {fusion_params_file}")
            print(f"📁 Expected output: {output_path}")
            print(f"🔧 Model file: {model_file}")
            print(f"📝 Text to insert: {customization_data.get('main_text', '')}")
            
            # Check if model file exists
            if not os.path.exists(model_file):
                print(f"⚠️  Warning: Model file not found at {model_file}")
                # Create mock file for testing
                with open(output_path, 'w') as f:
                    f.write("# Mock 3MF file - Model file not found\n")
                    f.write(f"# Missing model: {model_file}\n")
                    f.write(f"# Customization: {customization_data}\n")
                return output_path
            
            # Check if Fusion script exists
            script_file = os.path.join(self.script_path, "modify_existing_model.py")
            if not os.path.exists(script_file):
                print(f"⚠️  Warning: Fusion script not found at {script_file}")
                
            # For now, create a placeholder that explains the next steps
            with open(output_path, 'w') as f:
                f.write("# Fusion 360 Processing Required\n")
                f.write(f"# Parameters file: {fusion_params_file}\n")
                f.write(f"# Model file: {model_file}\n")
                f.write(f"# Text to insert: '{customization_data.get('main_text', '')}'\n")
                f.write(f"# Subtitle: '{customization_data.get('subtitle', '')}'\n")
                f.write("#\n")
                f.write("# Next steps:\n")
                f.write("# 1. Open Fusion 360\n")
                f.write("# 2. Press Shift+S to open Scripts and Add-ins\n")
                f.write("# 3. Run modify_existing_model.py\n")
                f.write("# 4. The script will read the parameters file and generate the real 3MF\n")
                f.write("#\n")
                f.write(f"# Generated at: {datetime.now().isoformat()}\n")
            
            print("✅ Placeholder file created - ready for Fusion 360 processing")
            return output_path
            
        except Exception as e:
            print(f"❌ Error preparing Fusion 360 parameters: {e}")
            import traceback
            traceback.print_exc()
            return None

# Initialize components
bambu_launcher = BambuStudioLauncher(BAMBU_STUDIO_PATH)
fusion_manager = Fusion360Manager(FUSION360_SCRIPT_PATH)

# Routes
@app.route('/')
def dashboard():
    """Main dashboard page"""
    bambu_status = bambu_launcher.get_status()
    return render_template('dashboard.html', 
                         products=PRODUCTS, 
                         queue=PRINT_QUEUE,
                         bambu_status=bambu_status)

@app.route('/customize/<product_key>')
def customize_product(product_key):
    """Product customization page"""
    if product_key not in PRODUCTS:
        return redirect(url_for('dashboard'))
    
    product = PRODUCTS[product_key]
    return render_template('customize.html', product=product, product_key=product_key)

# API Routes
@app.route('/api/test')
def test_api():
    """Simple test endpoint to verify API is working"""
    return jsonify({
        "status": "API is working!",
        "timestamp": datetime.now().isoformat(),
        "products_count": len(PRODUCTS)
    })

@app.route('/test-static')
def test_static():
    """Test if static files are being served"""
    return """
    <html>
    <head><title>Static File Test</title></head>
    <body>
        <h1>Static File Test</h1>
        <p>Testing if static files are served correctly:</p>
        <ul>
            <li><a href="/static/style.css" target="_blank">CSS File</a></li>
            <li><a href="/static/app.js" target="_blank">JavaScript File</a></li>
        </ul>
        <script>
            console.log('Test page script running');
        </script>
        <script src="/static/app.js"></script>
    </body>
    </html>
    """

@app.route('/static/<path:filename>')
def static_files(filename):
    """Serve static files explicitly"""
    return send_from_directory('static', filename)

@app.route('/api/customize', methods=['POST'])
def handle_customization():
    """Handle product customization and start generation"""
    print("=== CUSTOMIZE REQUEST RECEIVED ===")  # Debug log
    
    try:
        # Get JSON data
        data = request.get_json()
        print(f"Request data: {data}")  # Debug log
        
        if not data:
            print("ERROR: No JSON data received")
            return jsonify({"error": "No data provided"}), 400
        
        product_key = data.get('product_key')
        customization = data.get('customization', {})
        
        print(f"Product key: {product_key}")  # Debug log
        print(f"Customization: {customization}")  # Debug log
        
        if product_key not in PRODUCTS:
            print(f"ERROR: Invalid product key: {product_key}")
            return jsonify({"error": "Invalid product"}), 400
        
        # Add to queue
        job = {
            "id": f"job_{int(time.time())}",
            "product": PRODUCTS[product_key]["name"],
            "customization": customization,
            "status": "generating",
            "created": datetime.now().isoformat(),
            "progress": 0
        }
        
        print(f"Created job: {job['id']}")  # Debug log
        PRINT_QUEUE.append(job)
        
        # Start generation process
        try:
            job["status"] = "generating_model"
            job["progress"] = 30
            
            print(f"Starting model generation for {product_key}")  # Debug log
            model_path = fusion_manager.generate_model(product_key, customization)
            print(f"Model generation result: {model_path}")  # Debug log
            
            if model_path and os.path.exists(model_path):
                job["status"] = "ready_to_open"
                job["progress"] = 100
                job["model_path"] = model_path
                job["file_size"] = os.path.getsize(model_path)
                
                print(f"SUCCESS: Model ready at {model_path}")  # Debug log
                
                return jsonify({
                    "success": True, 
                    "job_id": job["id"],
                    "model_path": model_path,
                    "message": "Parameters prepared for Fusion 360 processing"
                })
            else:
                print(f"ERROR: Model generation failed, no file created")  # Debug log
                job["status"] = "failed"
                job["error"] = "Model generation failed - no output file"
                return jsonify({"error": "Model generation failed - no output file created"}), 500
                
        except Exception as generation_error:
            print(f"ERROR in generation: {str(generation_error)}")  # Debug log
            import traceback
            traceback.print_exc()
            
            job["status"] = "failed"
            job["error"] = str(generation_error)
            return jsonify({"error": f"Model generation error: {str(generation_error)}"}), 500
    
    except Exception as main_error:
        print(f"ERROR in main handler: {str(main_error)}")  # Debug log
        import traceback
        traceback.print_exc()
        
        return jsonify({"error": f"Server error: {str(main_error)}"}), 500

@app.route('/api/bambu/status')
def bambu_studio_status():
    """API endpoint for Bambu Studio status"""
    status = bambu_launcher.get_status()
    return jsonify(status)

@app.route('/api/open-in-bambu/<job_id>')
def open_in_bambu_studio(job_id):
    """Open the generated model in Bambu Studio"""
    job = next((j for j in PRINT_QUEUE if j["id"] == job_id), None)
    
    if not job:
        return jsonify({"error": "Job not found"}), 404
    
    if job["status"] != "ready_to_open":
        return jsonify({"error": "Job not ready"}), 400
    
    if "model_path" not in job:
        return jsonify({"error": "Model file not found"}), 400
    
    # Open in Bambu Studio
    success, message = bambu_launcher.open_in_bambu_studio(job["model_path"])
    
    if success:
        job["status"] = "opened_in_bambu"
        job["opened_at"] = datetime.now().isoformat()
        return jsonify({"success": True, "message": message})
    else:
        return jsonify({"error": message}), 500

@app.route('/api/queue')
def get_queue():
    """Get current print queue"""
    return jsonify(PRINT_QUEUE)

@app.route('/api/queue/<job_id>/cancel', methods=['DELETE'])
def cancel_job(job_id):
    """Cancel a queued job"""
    global PRINT_QUEUE
    job = next((j for j in PRINT_QUEUE if j["id"] == job_id), None)
    
    if job and "model_path" in job:
        # Clean up generated file
        try:
            if os.path.exists(job["model_path"]):
                os.remove(job["model_path"])
                print(f"Cleaned up file: {job['model_path']}")
        except Exception as e:
            print(f"Error cleaning up file: {e}")
    
    PRINT_QUEUE = [j for j in PRINT_QUEUE if j["id"] != job_id]
    return jsonify({"success": True})

@app.route('/api/open-output-folder')
def open_output_folder():
    """Open the output folder in file explorer"""
    try:
        output_path = os.path.abspath("C:\\automate\\output")
        
        # Create folder if it doesn't exist
        os.makedirs(output_path, exist_ok=True)
        
        if platform.system() == "Windows":
            os.startfile(output_path)
        elif platform.system() == "Darwin":  # macOS
            subprocess.run(["open", output_path])
        else:  # Linux
            subprocess.run(["xdg-open", output_path])
            
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/settings')
def get_settings():
    """Get current application settings"""
    return jsonify({
        "bambu_studio_path": BAMBU_STUDIO_PATH,
        "fusion360_script_path": FUSION360_SCRIPT_PATH,
        "bambu_studio_found": bambu_launcher.check_bambu_studio_installed(),
        "output_folder": "C:\\automate\\output"
    })

if __name__ == '__main__':
    # Create necessary directories
    os.makedirs("C:\\automate\\output", exist_ok=True)
    os.makedirs("C:\\automate\\temp", exist_ok=True)
    os.makedirs("./static", exist_ok=True)
    os.makedirs("./templates", exist_ok=True)
    
    print("🖨️ Bambu P1S Dashboard starting...")
    print(f"🎯 Bambu Studio Path: {BAMBU_STUDIO_PATH}")
    print(f"🔧 Fusion 360 Scripts: {FUSION360_SCRIPT_PATH}")
    
    # Check Bambu Studio installation
    if bambu_launcher.check_bambu_studio_installed():
        print(f"✅ Bambu Studio found at: {bambu_launcher.bambu_studio_path}")
    else:
        print("❌ Bambu Studio not found - please update BAMBU_STUDIO_PATH in app.py")
        print("   Common locations:")
        print("   Windows: C:\\Program Files\\BambuStudio\\bambu-studio.exe")
        print("   Mac: /Applications/BambuStudio.app/Contents/MacOS/BambuStudio")
        print("   Linux: /usr/bin/bambu-studio")
    
    # Check model files
    print("\n📁 Checking existing model files:")
    missing_models = []
    for key, product in PRODUCTS.items():
        model_file = product.get('model_file', '')
        if model_file and os.path.exists(model_file):
            print(f"✅ {product['name']}: {model_file}")
        else:
            print(f"❌ {product['name']}: {model_file} (NOT FOUND)")
            missing_models.append(key)
    
    if missing_models:
        print(f"\n⚠️  Missing model files - update paths in app.py for: {', '.join(missing_models)}")
        print("   Make sure your Fusion 360 models have a sketch named 'SKETCH_TEXT'")
        print("   Placeholder files will be created for testing until you update the paths")
    
    print("\n📋 Workflow:")
    print("1. Use web dashboard to customize products")
    print("2. Parameters are saved to C:\\automate\\temp\\fusion_params.json")
    print("3. Manually run Fusion 360 script to generate real 3MF files")
    print("4. Files automatically open in Bambu Studio")
    
    print("\n🌐 Dashboard will be available at http://localhost:5000")
    
    app.run(debug=True, host='localhost', port=5000)