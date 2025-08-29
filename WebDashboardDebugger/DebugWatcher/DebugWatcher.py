# Debug version of the automatic watcher
# This will help us see exactly what's happening

import adsk.core, adsk.fusion, traceback, os, json, threading, time
import shutil

# Configuration  
PARAMS_DIR = r"C:\automate\temp"
LOG_FILE = r"C:\automate\debug_watcher.log"
POLL_SECS = 2  # Check more frequently for debugging

_app = adsk.core.Application.get()
_ui = _app.userInterface if _app else None
_EVENT_ID = "DebugWatcherEvent"
_custom_event = None
_stop_flag = False
_pending = set()
_handlers = []

def _log(msg):
    """Enhanced logging for debugging"""
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
    log_msg = f"[{timestamp}] {msg}"
    
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_msg + "\n")
    except Exception as e:
        print(f"Log error: {e}")
    
    # Also show in UI for immediate feedback
    if _ui:
        try:
            _ui.messageBox(f"DEBUG: {msg}")
        except:
            pass
    
    print(log_msg)  # Console output

def _check_environment():
    """Check if everything is set up correctly"""
    _log("=== ENVIRONMENT CHECK ===")
    
    # Check if params directory exists
    if os.path.exists(PARAMS_DIR):
        _log(f"✅ Params directory exists: {PARAMS_DIR}")
        
        # List contents
        try:
            files = os.listdir(PARAMS_DIR)
            _log(f"Directory contents: {files}")
        except Exception as e:
            _log(f"❌ Cannot list directory: {e}")
    else:
        _log(f"❌ Params directory missing: {PARAMS_DIR}")
    
    # Check if log file can be written
    try:
        with open(LOG_FILE, "a") as f:
            f.write(f"Log test at {time.strftime('%H:%M:%S')}\n")
        _log(f"✅ Log file writable: {LOG_FILE}")
    except Exception as e:
        _log(f"❌ Log file error: {e}")
    
    # Check Fusion 360 app
    app = adsk.core.Application.get()
    if app:
        _log("✅ Fusion 360 app accessible")
        if app.activeProduct:
            _log(f"✅ Active product: {app.activeProduct}")
        else:
            _log("⚠️  No active product")
    else:
        _log("❌ Cannot access Fusion 360 app")

def _watcher_thread():
    """Debug version of watcher thread"""
    app = adsk.core.Application.get()
    _log("🚀 WATCHER THREAD STARTED")
    
    while not _stop_flag:
        try:
            _log(f"👀 Checking for files in: {PARAMS_DIR}")
            
            if not os.path.exists(PARAMS_DIR):
                _log(f"❌ Directory doesn't exist: {PARAMS_DIR}")
                time.sleep(POLL_SECS)
                continue
            
            params_file = os.path.join(PARAMS_DIR, "fusion_params.json")
            
            if os.path.exists(params_file):
                _log(f"📄 Found parameter file: {params_file}")
                
                # Check file size and modification time
                try:
                    stat = os.stat(params_file)
                    _log(f"📊 File size: {stat.st_size} bytes, modified: {time.ctime(stat.st_mtime)}")
                except Exception as e:
                    _log(f"❌ Cannot stat file: {e}")
                
                if params_file not in _pending:
                    _log(f"🆕 NEW FILE - Adding to pending: {params_file}")
                    _pending.add(params_file)
                    
                    # Try to trigger custom event
                    try:
                        app.fireCustomEvent(_EVENT_ID, params_file)
                        _log("✅ Custom event fired successfully")
                    except Exception as e:
                        _log(f"❌ Custom event failed: {e}")
                else:
                    _log(f"⏳ File already in pending queue")
            else:
                _log("📭 No parameter file found")
            
        except Exception as e:
            _log(f"❌ WATCHER ERROR: {e}")
            _log(f"❌ Traceback: {traceback.format_exc()}")
        
        _log(f"😴 Sleeping for {POLL_SECS} seconds...")
        time.sleep(POLL_SECS)
    
    _log("🛑 WATCHER THREAD STOPPED")

def _simple_test_processing(params_file):
    """Simple test to see if we can read the parameters"""
    _log(f"🔬 TESTING PARAMETER FILE: {params_file}")
    
    try:
        with open(params_file, "r", encoding="utf-8") as f:
            params = json.load(f)
        
        _log(f"✅ Parameter file read successfully")
        _log(f"📝 Model file: {params.get('model_file', 'NOT FOUND')}")
        _log(f"📝 Output path: {params.get('output_path', 'NOT FOUND')}")
        _log(f"📝 Main text: {params.get('customization', {}).get('main_text', 'NOT FOUND')}")
        
        # Check if model file exists
        model_file = params.get('model_file', '')
        if model_file and os.path.exists(model_file):
            _log(f"✅ Model file exists: {model_file}")
        else:
            _log(f"❌ Model file missing: {model_file}")
        
        # Create a test output to show we processed it
        output_path = params.get('output_path', '')
        if output_path:
            test_path = output_path.replace('.3mf', '_DEBUG_PROCESSED.txt')
            with open(test_path, 'w') as f:
                f.write(f"DEBUG: File processed at {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Parameters: {json.dumps(params, indent=2)}\n")
            _log(f"✅ Created debug file: {test_path}")
        
    except Exception as e:
        _log(f"❌ PARAMETER PROCESSING ERROR: {e}")
        _log(f"❌ Traceback: {traceback.format_exc()}")
    
    finally:
        _pending.discard(params_file)

class DebugEventHandler(adsk.core.CustomEventHandler):
    def __init__(self): 
        super().__init__()
    
    def notify(self, args):
        _log(f"🎯 EVENT HANDLER TRIGGERED: {args.additionalInfo}")
        try: 
            _simple_test_processing(args.additionalInfo)
        except Exception as e:
            _log(f"❌ HANDLER ERROR: {e}")
            _log(f"❌ Traceback: {traceback.format_exc()}")

def run(context):
    """Start the debug watcher"""
    try:
        _log("🚀 STARTING DEBUG WATCHER")
        
        app = adsk.core.Application.get()
        ui = app.userInterface
        
        # Environment check first
        _check_environment()
        
        # Set up custom event
        global _custom_event
        _custom_event = app.registerCustomEvent(_EVENT_ID)
        handler = DebugEventHandler()
        _custom_event.add(handler)
        _handlers.append(handler)
        
        _log("✅ Custom event registered")
        
        # Start watcher thread
        global _stop_flag
        _stop_flag = False
        
        threading.Thread(target=_watcher_thread, daemon=True).start()
        _log("✅ Watcher thread started")
        
        # Show success message
        ui.messageBox(f"🐛 DEBUG WATCHER STARTED!\n\nCheck log file: {LOG_FILE}\n\nThe watcher will show detailed logs of everything it's doing.\n\nNow try using your web dashboard!")
        
    except Exception as e:
        _log(f"❌ STARTUP FAILED: {e}")
        _log(f"❌ Traceback: {traceback.format_exc()}")
        if _ui: 
            _ui.messageBox(f"Debug watcher startup failed:\n{e}")

def stop(context):
    """Stop the debug watcher"""
    try:
        _log("🛑 STOPPING DEBUG WATCHER")
        
        global _stop_flag, _custom_event
        _stop_flag = True
        
        app = adsk.core.Application.get()
        if _custom_event:
            for h in _handlers:
                try: 
                    _custom_event.remove(h)
                except: 
                    pass
            try: 
                app.unregisterCustomEvent(_EVENT_ID)
            except: 
                pass
            _custom_event = None
        
        _log("✅ DEBUG WATCHER STOPPED")
        
    except Exception as e:
        _log(f"❌ STOP FAILED: {e}")


# Manual test function you can run separately
def run_manual_test(context):
    """Manual test to check if parameter file exists"""
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        
        params_file = os.path.join(PARAMS_DIR, "fusion_params.json")
        
        if os.path.exists(params_file):
            with open(params_file, "r") as f:
                params = json.load(f)
            
            ui.messageBox(f"✅ Found parameter file!\n\nModel: {os.path.basename(params.get('model_file', ''))}\nText: {params.get('customization', {}).get('main_text', '')}")
        else:
            ui.messageBox(f"❌ No parameter file found at:\n{params_file}\n\nUse web dashboard first!")
            
    except Exception as e:
        ui.messageBox(f"Manual test error: {e}")


# Instructions:
"""
DEBUG STEPS:

1. Set up as add-in and run this debug version
2. Use your web dashboard to create a job
3. Check the log file: C:\automate\debug_watcher.log
4. Look for a _DEBUG_PROCESSED.txt file in output folder

The debug version will show:
- ✅ If it finds the parameter files
- ✅ If the watcher thread is running  
- ✅ If custom events are firing
- ✅ What's in the parameter file
- ❌ Any errors that occur

This will tell us exactly where the automation is breaking!
"""