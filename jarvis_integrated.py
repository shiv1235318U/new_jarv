# jarvis_fixed.py - EVERYTHING IN ONE FILE WITH PROPER SPEECH!
import tkinter as tk
from tkinter import scrolledtext, messagebox, simpledialog
import threading
import queue
import os
import sys
import time
import json
import datetime
import webbrowser
import subprocess
import requests
import pyttsx3
import speech_recognition as sr
import psutil
import platform
import random
import tempfile
import urllib.parse
import re
import serial
import serial.tools.list_ports
from PIL import Image, ImageTk, ImageDraw
import math

# ====== CONFIGURATION ======
CONFIG_FILE = "jarvis_config.json"

DEFAULT_CONFIG = {
    "version": "2.0",
    "assistant": {
        "call_name": "jarvis",
        "speak_mode": True,
        "listen_mode": False,
        "voice_rate": 180,
        "voice_volume": 0.8
    },
    "user": {
        "name": "User"
    },
    "ai": {
        "model": "deepseek/deepseek-chat",
        "temperature": 0.7,
        "max_tokens": 2000
    },
    "arduino": {
        "enabled": False,
        "port": "COM3",
        "baud_rate": 9600
    },
    "api": {
        "key": ""
    }
}

class ConfigManager:
    def __init__(self, config_file=CONFIG_FILE):
        self.config_file = config_file
        self.config = None
        self.load_config()
    
    def load_config(self):
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self.config = json.load(f)
                return True
            else:
                self.create_default_config()
                return True
        except Exception as e:
            print(f"Config error: {e}")
            self.create_default_config()
            return False
    
    def create_default_config(self):
        self.config = DEFAULT_CONFIG.copy()
        self.save_config()
    
    def save_config(self):
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Save config error: {e}")
            return False
    
    def get(self, key_path, default=None):
        try:
            keys = key_path.split('.')
            value = self.config
            for key in keys:
                value = value[key]
            return value
        except:
            return default
    
    def set(self, key_path, value):
        try:
            keys = key_path.split('.')
            config_ptr = self.config
            for key in keys[:-1]:
                if key not in config_ptr:
                    config_ptr[key] = {}
                config_ptr = config_ptr[key]
            config_ptr[keys[-1]] = value
            return True
        except Exception as e:
            print(f"Set config error: {e}")
            return False

class ArduinoController:
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.serial_connection = None
        self.is_connected = False
        self.setup_arduino()
    
    def setup_arduino(self):
        try:
            if not self.config_manager.get('arduino.enabled', False):
                return
            
            port = self.config_manager.get('arduino.port', 'COM3')
            baud_rate = self.config_manager.get('arduino.baud_rate', 9600)
            
            self.serial_connection = serial.Serial(port, baud_rate, timeout=2)
            time.sleep(2)
            self.is_connected = True
        except Exception as e:
            print(f"Arduino error: {e}")
            self.is_connected = False
    
    def send_command(self, command):
        if not self.is_connected or not self.serial_connection:
            return False, "Arduino not connected"
        
        try:
            if not command.endswith('\n'):
                command += '\n'
            self.serial_connection.write(command.encode())
            time.sleep(0.5)
            
            response = ""
            while self.serial_connection.in_waiting > 0:
                response += self.serial_connection.readline().decode().strip()
            
            return True, response if response else "Command sent"
        except Exception as e:
            return False, f"Error: {str(e)}"
    
    def light_on(self):
        return self.send_command("LIGHT_ON")
    
    def light_off(self):
        return self.send_command("LIGHT_OFF")
    
    def close(self):
        if self.serial_connection and self.serial_connection.is_open:
            self.serial_connection.close()
            self.is_connected = False

class JARVISComplete:
    def __init__(self, root):
        self.root = root
        self.root.title("JARVIS AI Assistant")
        self.root.geometry("1100x800")
        self.root.configure(bg="#0a0a2a")
        
        # API Key
        self.api_key = None
        self.api_key_verified = False
        
        # Config
        self.config_manager = ConfigManager()
        
        # Speech
        self.speech_engine = None
        self.speak_mode = self.config_manager.get('assistant.speak_mode', True)
        self.speaking = False
        
        # Cortana Animation
        self.logo_frames = []
        self.current_frame = 0
        self.logo_label = None
        
        # Voice bars
        self.voice_bars = []
        
        # Chat
        self.conversation_history = []
        
        # Commands
        self.command_history = []
        self.call_name = self.config_manager.get('assistant.call_name', 'jarvis')
        self.user_name = self.config_manager.get('user.name', 'User')
        self.model = self.config_manager.get('ai.model', 'deepseek/deepseek-chat')
        
        # Arduino
        self.arduino = ArduinoController(self.config_manager)
        
        # Speech recognition
        self.recognizer = sr.Recognizer()
        self.microphone = None
        self.listen_mode = False
        
        # Create UI
        self.create_ui()
        
        # Create Cortana animation
        self.create_cortana_animation()
        self.animate_logo()
        
        # Initialize
        self.initialize_systems()
        
        # Focus input
        self.root.after(1000, lambda: self.input_entry.focus())
        
        # Start clock
        self.update_clock()
    
    def create_ui(self):
        # Main container
        main_frame = tk.Frame(self.root, bg="#0a0a2a")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Header
        header_frame = tk.Frame(main_frame, bg="#0a0a2a")
        header_frame.pack(fill=tk.X, pady=(0, 20))
        
        title_label = tk.Label(
            header_frame,
            text="🤖 JARVIS AI ASSISTANT",
            font=("Segoe UI", 24, "bold"),
            fg="#00ffff",
            bg="#0a0a2a"
        )
        title_label.pack(side=tk.LEFT)
        
        self.status_label = tk.Label(
            header_frame,
            text="● INITIALIZING",
            font=("Segoe UI", 11, "bold"),
            fg="#ffaa00",
            bg="#0a0a2a"
        )
        self.status_label.pack(side=tk.RIGHT)
        
        # Content area
        content_frame = tk.Frame(main_frame, bg="#0a0a2a")
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # Left panel - Cortana
        left_panel = tk.Frame(content_frame, bg="#1a1a3a", width=350)
        left_panel.pack_propagate(False)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 15))
        
        # Cortana logo
        logo_container = tk.Frame(left_panel, bg="#1a1a3a")
        logo_container.pack(fill=tk.BOTH, expand=True, pady=20)
        
        self.logo_label = tk.Label(logo_container, bg="#1a1a3a")
        self.logo_label.pack(expand=True)
        
        # Voice activity
        voice_frame = tk.Frame(left_panel, bg="#1a1a3a")
        voice_frame.pack(fill=tk.X, pady=10, padx=20)
        
        tk.Label(
            voice_frame,
            text="VOICE ACTIVITY",
            font=("Segoe UI", 12, "bold"),
            fg="#ffffff",
            bg="#1a1a3a"
        ).pack()
        
        bars_frame = tk.Frame(voice_frame, bg="#1a1a3a")
        bars_frame.pack(pady=10)
        
        for i in range(10):
            bar = tk.Label(bars_frame, bg="#2a2a5a", width=2, height=1)
            bar.pack(side=tk.LEFT, padx=2)
            self.voice_bars.append(bar)
        
        # System info
        info_frame = tk.Frame(left_panel, bg="#1a1a3a")
        info_frame.pack(fill=tk.X, pady=10, padx=20)
        
        self.time_label = tk.Label(
            info_frame,
            text="00:00:00",
            font=("Consolas", 14),
            fg="#4ecdc4",
            bg="#1a1a3a"
        )
        self.time_label.pack()
        
        self.api_label = tk.Label(
            info_frame,
            text="API: ❌ NOT CONNECTED",
            font=("Segoe UI", 10),
            fg="#ff6b6b",
            bg="#1a1a3a"
        )
        self.api_label.pack(pady=5)
        
        # Speech status
        self.speech_status = tk.Label(
            info_frame,
            text="🔊 SPEECH: ON",
            font=("Segoe UI", 10, "bold"),
            fg="#51cf66",
            bg="#1a1a3a"
        )
        self.speech_status.pack()
        
        # Right panel - Chat
        right_panel = tk.Frame(content_frame, bg="#1a1a3a")
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Chat display
        self.chat_text = scrolledtext.ScrolledText(
            right_panel,
            bg="#0f0f2a",
            fg="#ffffff",
            font=("Consolas", 11),
            wrap=tk.WORD,
            padx=15,
            pady=15,
            relief=tk.FLAT
        )
        self.chat_text.pack(fill=tk.BOTH, expand=True)
        
        # Configure tags
        self.chat_text.tag_config("USER", foreground="#4ecdc4", font=("Consolas", 11, "bold"))
        self.chat_text.tag_config("JARVIS", foreground="#00ffff", font=("Consolas", 11, "bold"))
        self.chat_text.tag_config("SYSTEM", foreground="#ffaa00", font=("Consolas", 10))
        self.chat_text.tag_config("ERROR", foreground="#ff6b6b", font=("Consolas", 10, "bold"))
        self.chat_text.tag_config("SUCCESS", foreground="#51cf66", font=("Consolas", 10))
        self.chat_text.tag_config("THINKING", foreground="#ff9a76", font=("Consolas", 10, "italic"))
        
        # Input area
        input_frame = tk.Frame(right_panel, bg="#1a1a3a", height=50)
        input_frame.pack_propagate(False)
        input_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.input_entry = tk.Entry(
            input_frame,
            bg="#2a2a5a",
            fg="#ffffff",
            font=("Segoe UI", 12),
            insertbackground="#ffffff",
            relief=tk.FLAT
        )
        self.input_entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        self.input_entry.bind("<Return>", self.process_user_input)
        
        # Buttons
        voice_btn = tk.Button(
            input_frame,
            text="🎤 Voice",
            bg="#4ecdc4",
            fg="#ffffff",
            font=("Segoe UI", 11),
            command=self.start_voice_input,
            relief=tk.FLAT,
            width=8
        )
        voice_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        send_btn = tk.Button(
            input_frame,
            text="➤ Send",
            bg="#00b4d8",
            fg="#ffffff",
            font=("Segoe UI", 11, "bold"),
            command=self.process_user_input,
            relief=tk.FLAT,
            width=8
        )
        send_btn.pack(side=tk.RIGHT)
        
        # Control panel
        control_frame = tk.Frame(main_frame, bg="#0a0a2a", height=40)
        control_frame.pack_propagate(False)
        control_frame.pack(fill=tk.X, pady=(15, 0))
        
        # Control buttons
        controls = [
            ("🔊 Speech", self.toggle_speech),
            ("🗑️ Clear", self.clear_chat),
            ("⚙️ Config", self.open_config),
            ("❓ Help", self.show_help),
            ("🚪 Exit", self.exit_app)
        ]
        
        for text, command in controls:
            btn = tk.Button(
                control_frame,
                text=text,
                bg="#2a2a5a",
                fg="#ffffff",
                font=("Segoe UI", 10),
                command=command,
                relief=tk.FLAT,
                padx=15
            )
            btn.pack(side=tk.LEFT, padx=5)
    
    def create_cortana_animation(self):
        """Create animated Cortana logo"""
        self.logo_frames = []
        size = 280
        
        for i in range(20):
            img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            
            # Animated parameters
            pulse = 0.7 + 0.3 * math.sin(i * math.pi / 10)
            
            # Draw concentric circles
            circles = [
                (size//2 - 100, (0, 180, 216, 80)),    # Outer
                (size//2 - 70, (0, 150, 200, 120)),    # Middle
                (size//2 - 40, (0, 120, 180, 160)),    # Inner
                (size//2 - 15, (100, 210, 255, 200))   # Center
            ]
            
            for radius, color in circles:
                animated_radius = radius * pulse
                draw.ellipse(
                    [size//2 - animated_radius, size//2 - animated_radius,
                     size//2 + animated_radius, size//2 + animated_radius],
                    outline=color, width=3
                )
            
            # Convert to PhotoImage
            photo = ImageTk.PhotoImage(img)
            self.logo_frames.append(photo)
    
    def animate_logo(self):
        """Animate the Cortana logo"""
        if self.logo_frames and self.logo_label:
            self.current_frame = (self.current_frame + 1) % len(self.logo_frames)
            self.logo_label.config(image=self.logo_frames[self.current_frame])
            
            # Animate voice bars if speaking
            if self.speaking:
                self.animate_voice_bars()
            
            self.root.after(80, self.animate_logo)
    
    def animate_voice_bars(self):
        """Animate voice bars when speaking"""
        for i, bar in enumerate(self.voice_bars):
            height = int(2 + 8 * abs(math.sin(time.time() * 8 + i * 0.5)))
            
            if height > 7:
                color = "#ff6b6b"
            elif height > 5:
                color = "#ffaa00"
            else:
                color = "#4ecdc4"
            
            bar.config(bg=color, height=height)
    
    def update_clock(self):
        """Update clock display"""
        current_time = datetime.datetime.now().strftime("%H:%M:%S")
        self.time_label.config(text=current_time)
        self.root.after(1000, self.update_clock)
    
    def initialize_systems(self):
        """Initialize all systems"""
        self.add_to_chat("SYSTEM", "🚀 Initializing JARVIS AI Assistant...")
        
        # Load API key
        self.load_api_key()
        
        # Initialize speech
        self.initialize_speech()
        
        # Check Arduino
        if self.arduino.is_connected:
            self.add_to_chat("SYSTEM", "✅ Arduino connected")
        else:
            self.add_to_chat("SYSTEM", "ℹ️ Arduino not connected")
        
        self.status_label.config(text="● READY", fg="#51cf66")
        self.add_to_chat("SYSTEM", "✅ JARVIS is ready! Type 'help' for commands.")
    
    def load_api_key(self):
        """Load API key"""
        self.api_key = self.config_manager.get('api.key')
        if self.api_key and self.api_key.startswith("sk-or-v1-"):
            self.api_key_verified = True
            self.api_label.config(text="API: ✅ CONNECTED", fg="#51cf66")
            self.add_to_chat("SYSTEM", "✅ OpenRouter API loaded")
        else:
            self.api_key = None
            self.api_label.config(text="API: ❌ NOT CONNECTED", fg="#ff6b6b")
            self.add_to_chat("SYSTEM", "⚠️ OpenRouter API key not found")
            self.prompt_api_key()
    
    def prompt_api_key(self):
        """Prompt for API key"""
        def ask_key():
            key = simpledialog.askstring("API Key", 
                "Enter OpenRouter API key (sk-or-v1-...):\n\nGet from: https://openrouter.ai/keys",
                parent=self.root)
            if key and key.startswith("sk-or-v1-"):
                self.api_key = key
                self.config_manager.set('api.key', key)
                self.config_manager.save_config()
                self.api_key_verified = True
                self.api_label.config(text="API: ✅ CONNECTED", fg="#51cf66")
                self.add_to_chat("SYSTEM", "✅ API key saved and verified")
        
        self.root.after(1000, ask_key)
    
    def initialize_speech(self):
        """Initialize speech engine"""
        try:
            self.speech_engine = pyttsx3.init()
            self.speech_engine.setProperty('rate', self.config_manager.get('assistant.voice_rate', 180))
            self.speech_engine.setProperty('volume', self.config_manager.get('assistant.voice_volume', 0.8))
            self.add_to_chat("SYSTEM", "✅ Speech engine initialized")
        except Exception as e:
            self.add_to_chat("ERROR", f"Speech error: {e}")
            self.speak_mode = False
            self.speech_status.config(text="🔇 SPEECH: ERROR", fg="#ff6b6b")
    
    def add_to_chat(self, sender, message):
        """Add message to chat"""
        timestamp = datetime.datetime.now().strftime("%H:%M")
        
        if sender == "USER":
            prefix = f"[{timestamp}] 👤 YOU:"
            tag = "USER"
        elif sender == "JARVIS":
            prefix = f"[{timestamp}] 🤖 JARVIS:"
            tag = "JARVIS"
        elif sender == "ERROR":
            prefix = f"[{timestamp}] ❌ ERROR:"
            tag = "ERROR"
        elif sender == "SUCCESS":
            prefix = f"[{timestamp}] ✅ SUCCESS:"
            tag = "SUCCESS"
        elif sender == "THINKING":
            prefix = f"[{timestamp}] 🤔 THINKING:"
            tag = "THINKING"
        else:
            prefix = f"[{timestamp}] ⚙️ SYSTEM:"
            tag = "SYSTEM"
        
        self.chat_text.insert(tk.END, f"{prefix} {message}\n\n", tag)
        self.chat_text.see(tk.END)
        
        # Add to history
        self.conversation_history.append({
            "sender": sender,
            "message": message,
            "timestamp": timestamp
        })
        
        # SPEAK EVERY JARVIS RESPONSE IF SPEECH MODE IS ON
        if sender == "JARVIS" and self.speak_mode and self.speech_engine:
            self.speak_response(message)
    
    def filter_speech_text(self, text):
        """Remove ALL emojis and symbols for clean speech"""
        if not text:
            return ""
        
        # Remove ALL Unicode emojis
        emoji_pattern = re.compile("["
            u"\U0001F600-\U0001F64F"  # emoticons
            u"\U0001F300-\U0001F5FF"  # symbols & pictographs
            u"\U0001F680-\U0001F6FF"  # transport & map symbols
            u"\U0001F1E0-\U0001F1FF"  # flags
            u"\U00002702-\U000027B0"
            u"\U000024C2-\U0001F251"
            "]+", flags=re.UNICODE)
        
        # Remove common emoji characters
        text = emoji_pattern.sub('', text)
        
        # Remove specific symbols and icons
        symbols_to_remove = [
            '🔊', '🔇', '🎤', '⌨️', '🤖', '👤', '💡', '🚀', '💻', '🌐', 
            '📱', '🔧', '⚡', '🧠', '💾', '📝', '🔍', '🐛', '📚', '✅', 
            '❌', '⚠️', '🤔', '⏰', '🌙', '🔌', '📁', '🎯', '🖥️', '🔑',
            '🚪', '🗑️', '⚙️', '❓', '➤', '●', '📅', '🕒', '📱', '🎥',
            '🌐', '🔍', '📝', '🚀'
        ]
        
        for symbol in symbols_to_remove:
            text = text.replace(symbol, '')
        
        # Remove markdown formatting
        text = text.replace('**', '').replace('__', '').replace('`', '')
        
        # Remove URLs
        text = re.sub(r'https?://\S+', '', text)
        
        # Remove multiple spaces and clean up
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    def speak_response(self, text):
        """Speak EVERY JARVIS response (cleaned)"""
        if not text or not self.speak_mode or not self.speech_engine:
            return
        
        # Clean text for speech
        clean_text = self.filter_speech_text(text)
        if not clean_text:
            return
        
        # Start animation
        self.speaking = True
        
        # Speak in separate thread
        def speak_thread():
            try:
                self.speech_engine.say(clean_text)
                self.speech_engine.runAndWait()
            except Exception as e:
                print(f"Speech error: {e}")
            finally:
                self.speaking = False
        
        threading.Thread(target=speak_thread, daemon=True).start()
    
    def process_user_input(self, event=None):
        """Process user input"""
        user_input = self.input_entry.get().strip()
        if not user_input:
            return
        
        # Clear input
        self.input_entry.delete(0, tk.END)
        
        # Show user message
        self.add_to_chat("USER", user_input)
        
        # Process in background
        threading.Thread(target=self.execute_command_thread, args=(user_input,), daemon=True).start()
    
    def execute_command_thread(self, command):
        """Execute command in thread"""
        result = self.execute_command(command)
        
        # Show result in GUI (will automatically speak if it's JARVIS response)
        self.root.after(0, lambda: self.add_to_chat("JARVIS", result))
    
    def execute_command(self, command):
        """EXACTLY YOUR ORIGINAL COMMAND LOGIC"""
        cmd = command.strip().lower()
        self.command_history.append(cmd)
        if len(self.command_history) > 50:
            self.command_history.pop(0)
        
        if not cmd:
            return ""
        
        # ====== ALL YOUR ORIGINAL COMMANDS ======
        
        # Exit command
        if cmd in ["exit", "quit", "bye", "goodbye"]:
            self.root.after(0, self.exit_app)
            return "Goodbye! Shutting down..."
        
        # Arduino commands
        if any(phrase in cmd for phrase in ["light on", "lights on", "turn on light", "switch on light"]):
            if self.arduino.is_connected:
                success, message = self.arduino.light_on()
                return f"💡 Light turned ON! {message}" if success else f"❌ Failed: {message}"
            else:
                return "❌ Arduino not connected. Check connection and enable in config."
        
        elif any(phrase in cmd for phrase in ["light off", "lights off", "turn off light", "switch off light"]):
            if self.arduino.is_connected:
                success, message = self.arduino.light_off()
                return f"💡 Light turned OFF! {message}" if success else f"❌ Failed: {message}"
            else:
                return "❌ Arduino not connected. Check connection and enable in config."
        
        elif "arduino status" in cmd:
            if self.arduino.is_connected:
                return "✅ Arduino is connected and ready!"
            else:
                return "❌ Arduino is not connected."
        
        # Code generation
        elif cmd.startswith("code "):
            code_request = cmd[5:].strip()
            if code_request:
                # Show thinking
                self.root.after(0, lambda: self.add_to_chat("THINKING", "Generating code..."))
                response = self.ask_openrouter(f"Generate code for: {code_request}", 2000)
                return f"🖥️ Generated code for: {code_request}\n{response}"
            return "Please specify what code you want me to generate."
        
        elif cmd.startswith("project "):
            parts = cmd[8:].strip().split(' ', 1)
            if len(parts) >= 2:
                project_type, project_name = parts[0], parts[1]
                # Show thinking
                self.root.after(0, lambda: self.add_to_chat("THINKING", f"Creating {project_type} project..."))
                prompt = f"Create a complete {project_type} project structure for: {project_name}"
                response = self.ask_openrouter(prompt, 3000)
                return f"🚀 Created {project_type} project: {project_name}\n{response}"
            return "Usage: project [type] [name] (e.g., 'project web my_website')"
        
        # Search commands
        elif cmd.startswith("go in chrome and search "):
            search_query = cmd[23:].strip()
            if search_query:
                encoded_query = urllib.parse.quote_plus(search_query)
                webbrowser.open(f"https://www.google.com/search?q={encoded_query}")
                return f"🔍 Searching in Chrome for: {search_query}"
            return "Please specify what you want to search in Chrome."
        
        elif cmd.startswith("search chrome "):
            search_query = cmd[14:].strip()
            if search_query:
                encoded_query = urllib.parse.quote_plus(search_query)
                webbrowser.open(f"https://www.google.com/search?q={encoded_query}")
                return f"🔍 Searching Chrome for: {search_query}"
            return "Please specify what you want to search in Chrome."
        
        elif cmd.startswith("search youtube "):
            search_query = cmd[15:].strip()
            if search_query:
                encoded_query = urllib.parse.quote_plus(search_query)
                webbrowser.open(f"https://www.youtube.com/results?search_query={encoded_query}")
                return f"🎥 Searching YouTube for: {search_query}"
            return "Please specify what you want to search on YouTube."
        
        elif cmd.startswith("search google "):
            search_query = cmd[14:].strip()
            if search_query:
                encoded_query = urllib.parse.quote_plus(search_query)
                webbrowser.open(f"https://www.google.com/search?q={encoded_query}")
                return f"🌐 Searching Google for: {search_query}"
            return "Please specify what you want to search on Google."
        
        # App management
        elif cmd == "list apps":
            running_apps = self.get_running_apps()
            if running_apps:
                app_list = "📱 Currently Running Applications:\n"
                for app in running_apps[:10]:
                    app_list += f"  • {app['name']} (Memory: {app['memory_mb']}MB)\n"
                return app_list
            return "No user applications currently running."
        
        elif cmd.startswith("close "):
            app_to_close = cmd[6:].strip()
            if app_to_close:
                if app_to_close == "all apps":
                    return self.close_all_apps()
                else:
                    return self.close_application(app_to_close)
            return "Please specify which app to close."
        
        # Speech control
        elif any(phrase in cmd for phrase in ["speak on", "start speaking", "speak up"]):
            self.speak_mode = True
            self.config_manager.set('assistant.speak_mode', True)
            self.config_manager.save_config()
            self.speech_status.config(text="🔊 SPEECH: ON", fg="#51cf66")
            return "🔊 Speech enabled! I will now speak responses."
        
        elif any(phrase in cmd for phrase in ["speak off", "stop speaking", "be quiet", "shut up"]):
            self.speak_mode = False
            self.config_manager.set('assistant.speak_mode', False)
            self.config_manager.save_config()
            self.speech_status.config(text="🔇 SPEECH: OFF", fg="#ff6b6b")
            return "🔇 Speech disabled. I will only show text responses."
        
        elif "test voice" in cmd:
            return "Testing voice system... Speaking test message."
        
        # Mode control
        elif any(phrase in cmd for phrase in ["switch to speech mode", "voice mode", "speech mode"]):
            self.listen_mode = True
            self.config_manager.set('assistant.listen_mode', True)
            self.config_manager.save_config()
            return "🎤 Speech mode activated! I'm listening..."
        
        elif any(phrase in cmd for phrase in ["switch to text mode", "text mode"]):
            self.listen_mode = False
            self.config_manager.set('assistant.listen_mode', False)
            self.config_manager.save_config()
            return "⌨️ Text mode activated! You can type now."
        
        # Document commands
        elif cmd.startswith("write "):
            document_request = cmd[6:].strip()
            # Show thinking
            self.root.after(0, lambda: self.add_to_chat("THINKING", f"Writing {document_request}..."))
            response = self.ask_openrouter(f"Write a {document_request}. Make it professional and ready to use.")
            return f"📝 Created document: {document_request}\n{response}"
        
        # Launch apps
        elif cmd.startswith("launch "):
            app_part = cmd[7:].strip()
            if " and " in app_part:
                app_name = app_part.split(" and ")[0].strip()
            else:
                app_name = app_part
            
            app_path = self.find_application(app_name)
            if app_path:
                try:
                    subprocess.Popen(app_path)
                    if " and " in app_part:
                        additional_request = app_part.split(" and ")[1].strip()
                        return f"🚀 Launching {app_name}\nNow handling: {additional_request}"
                    return f"🚀 Launching {app_name}"
                except Exception as e:
                    return f"❌ Failed to launch {app_name}: {e}"
            return f"❌ Could not find {app_name}. Try 'list apps' to see available applications."
        
        # Basic commands
        elif any(word in cmd for word in ["hello", "hi", "hey"]):
            greetings = [
                "Hello! I'm ready to assist you.",
                "Hi there! How can I help you today?",
                "Greetings! I'm here and listening.",
                "Hello! What can I do for you?",
                "Hi! Ready to help with your tasks."
            ]
            return random.choice(greetings)
        
        elif "time" in cmd and "youtube" not in cmd:
            current_time = datetime.datetime.now().strftime("%I:%M %p")
            return f"The current time is {current_time}"
        
        elif "date" in cmd:
            current_date = datetime.datetime.now().strftime("%A, %B %d, %Y")
            return f"Today is {current_date}"
        
        elif "system info" in cmd or "system information" in cmd:
            return self.get_system_info()
        
        elif "who are you" in cmd:
            return f"I am {self.call_name}, your AI assistant using {self.model}! I can help you with tasks, information, and controlling your computer."
        
        elif "status" in cmd:
            running_apps = self.get_running_apps()
            status_info = f"""
🔍 JARVIS STATUS:
🤖 Name: {self.call_name}
👤 User: {self.user_name}
🔊 Voice: {'ENABLED' if self.speak_mode else 'DISABLED'}
🎤 Input: {'SPEECH' if self.listen_mode else 'TEXT'}
🧠 Model: {self.model}
💾 Commands History: {len(self.command_history)}
📱 Running Apps: {len(running_apps)}
"""
            return status_info
        
        # Web browsing
        elif "open youtube" in cmd:
            if "open youtube and search" in cmd:
                search_query = cmd.split("search")[1].strip()
                if search_query:
                    encoded_query = urllib.parse.quote_plus(search_query)
                    webbrowser.open(f"https://www.youtube.com/results?search_query={encoded_query}")
                    return f"🎥 Searching YouTube for: {search_query}"
            webbrowser.open("https://www.youtube.com")
            return "Opening YouTube homepage"
        
        elif "open google" in cmd:
            if "open google and search" in cmd:
                search_query = cmd.split("search")[1].strip()
                if search_query:
                    encoded_query = urllib.parse.quote_plus(search_query)
                    webbrowser.open(f"https://www.google.com/search?q={encoded_query}")
                    return f"🌐 Searching Google for: {search_query}"
            webbrowser.open("https://www.google.com")
            return "Opening Google homepage"
        
        elif "open instagram" in cmd:
            webbrowser.open("https://www.instagram.com")
            return "Opening Instagram"
        
        elif cmd.startswith("open "):
            site = cmd[5:].strip()
            if "." in site:
                url = f"https://{site}" if not site.startswith(("http://", "https://")) else site
                webbrowser.open(url)
                return f"Opening {site}"
            return "Please specify a valid website (e.g., 'open github.com')"
        
        elif "help" in cmd:
            return self.get_help_text()
        
        # Default: AI chat
        else:
            # Show thinking
            self.root.after(0, lambda: self.add_to_chat("THINKING", "Thinking..."))
            response = self.ask_openrouter(cmd)
            return response
    
    def ask_openrouter(self, prompt, max_tokens=1000):
        """Ask OpenRouter AI"""
        if not self.api_key_verified:
            return "❌ OpenRouter API key not configured. Please enter your OpenRouter API key in the configuration."
        
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/jarvis-ai",
            "X-Title": "JARVIS AI Assistant"
        }
        
        system_message = f"""You are JARVIS, an advanced AI assistant. 
Current User: {self.user_name}
Current Time: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Assistant Name: {self.call_name}
Be helpful, concise, and slightly witty when appropriate."""
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": max_tokens,
            "temperature": self.config_manager.get('ai.temperature', 0.7)
        }
        
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            if "choices" in data and len(data["choices"]) > 0:
                return data["choices"][0]["message"]["content"].strip()
            else:
                return "I couldn't generate a response. Please try again."
                
        except requests.exceptions.Timeout:
            return "Request timeout. Please try again."
        except requests.exceptions.RequestException as e:
            return f"Connection error: {str(e)}"
        except Exception as e:
            return f"Unexpected error: {str(e)}"
    
    # ====== YOUR ORIGINAL HELPER METHODS ======
    
    def get_running_apps(self):
        try:
            running_apps = []
            for proc in psutil.process_iter(['pid', 'name', 'memory_info']):
                try:
                    app_name = proc.info['name'].lower()
                    if any(keyword in app_name for keyword in [
                        'chrome', 'firefox', 'notepad', 'calculator', 'paint', 
                        'word', 'excel', 'powerpoint', 'code', 'spotify'
                    ]):
                        memory_mb = proc.info['memory_info'].rss / 1024 / 1024
                        running_apps.append({
                            'pid': proc.info['pid'],
                            'name': proc.info['name'],
                            'memory_mb': round(memory_mb, 1)
                        })
                except:
                    continue
            return running_apps
        except Exception as e:
            return []
    
    def close_application(self, app_name):
        try:
            app_name = app_name.lower()
            closed_count = 0
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    if app_name in proc.info['name'].lower():
                        proc.terminate()
                        closed_count += 1
                        time.sleep(0.5)
                except:
                    continue
            if closed_count > 0:
                return f"✅ Closed {closed_count} instance(s) of {app_name}"
            else:
                return f"❌ No running instances of {app_name} found"
        except Exception as e:
            return f"❌ Error: {str(e)}"
    
    def close_all_apps(self):
        try:
            apps_to_close = ['notepad', 'calculator', 'paint', 'chrome', 'firefox']
            closed_apps = []
            for app in apps_to_close:
                result = self.close_application(app)
                if "✅" in result:
                    closed_apps.append(app)
            if closed_apps:
                return f"✅ Closed applications: {', '.join(closed_apps)}"
            return "❌ No applications to close"
        except Exception as e:
            return f"❌ Error: {str(e)}"
    
    def get_system_info(self):
        try:
            system = platform.system()
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            boot_time = datetime.datetime.fromtimestamp(psutil.boot_time())
            info = [
                f"💻 System: {system} {platform.release()}",
                f"🧠 Memory: {memory.percent}% used ({memory.used//(1024**3)}GB/{memory.total//(1024**3)}GB)",
                f"💾 Disk: {disk.percent}% used ({disk.used//(1024**3)}GB/{disk.total//(1024**3)}GB)",
                f"🔧 CPU Usage: {psutil.cpu_percent()}%",
                f"⏰ System Uptime: {datetime.datetime.now() - boot_time}",
                f"👤 User: {self.user_name}",
                f"🤖 Assistant: {self.call_name}",
                f"🧠 AI Model: {self.model}"
            ]
            return "\n".join(info)
        except Exception as e:
            return f"Could not retrieve system info: {e}"
    
    def find_application(self, app_name):
        app_mappings = {
            "notepad": "notepad.exe",
            "calculator": "calc.exe",
            "paint": "mspaint.exe",
            "chrome": "chrome.exe",
            "word": "winword.exe",
            "excel": "excel.exe"
        }
        return app_mappings.get(app_name.lower(), "")
    
    
    def get_help_text(self):
        return f"""🤖 JARVIS AI ASSISTANT - COMMAND HELP

👋 BASIC COMMANDS:
  hello, hi, hey - Greet JARVIS
  time - Current time
  date - Current date
  system info - System information
  who are you - About JARVIS
  status - Show current status

💡 ARDUINO LIGHT CONTROL:
  light on - Turn light ON via Arduino
  light off - Turn light OFF via Arduino
  lights on - Turn light ON via Arduino
  lights off - Turn light OFF via Arduino
  turn on light - Turn light ON via Arduino
  turn off light - Turn light OFF via Arduino
  arduino status - Check Arduino connection

💻 ADVANCED CODE GENERATION:
  code [description] - Generate any code
  project [type] [name] - Create complete project
  
🌐 SEARCH COMMANDS:
  go in chrome and search [query] - Search directly in Chrome
  search chrome [query] - Search in Chrome
  search youtube [query] - Search YouTube
  search google [query] - Search Google
  open [website] - Open any website

🔄 APP MANAGEMENT:
  list apps - Show running applications
  close [app name] - Close specific application
  close all apps - Close all non-essential apps

📝 DOCUMENT COMMANDS:
  launch [app] - Launch applications
  write [document] - Create and write documents

⚙️ VOICE COMMANDS:
  speak on - Enable text-to-speech
  speak off - Disable text-to-speech
  test voice - Test speech system
  switch to speech mode - Use voice input
  switch to text mode - Use typing input

🔧 SYSTEM:
  exit, quit, bye - Close JARVIS

💬 AI CHAT:
  Ask anything else!"""
    
    def start_voice_input(self):
        """Start voice input"""
        def listen_thread():
            try:
                self.root.after(0, lambda: self.add_to_chat("SYSTEM", "🎤 Listening... Speak now"))
                recognizer = sr.Recognizer()
                with sr.Microphone() as source:
                    audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)
                text = recognizer.recognize_google(audio)
                self.root.after(0, lambda: self.input_entry.insert(0, text))
                self.root.after(0, lambda: self.add_to_chat("SYSTEM", f"✅ Heard: {text}"))
            except sr.WaitTimeoutError:
                self.root.after(0, lambda: self.add_to_chat("SYSTEM", "⏰ No speech detected"))
            except sr.UnknownValueError:
                self.root.after(0, lambda: self.add_to_chat("SYSTEM", "❌ Could not understand audio"))
            except Exception as e:
                self.root.after(0, lambda: self.add_to_chat("ERROR", f"Voice error: {e}"))
        
        threading.Thread(target=listen_thread, daemon=True).start()
    
    def toggle_speech(self):
        """Toggle speech on/off"""
        self.speak_mode = not self.speak_mode
        self.config_manager.set('assistant.speak_mode', self.speak_mode)
        self.config_manager.save_config()
        
        if self.speak_mode:
            self.speech_status.config(text="🔊 SPEECH: ON", fg="#51cf66")
            self.add_to_chat("SYSTEM", "🔊 Speech enabled! I will speak all responses.")
        else:
            self.speech_status.config(text="🔇 SPEECH: OFF", fg="#ff6b6b")
            self.add_to_chat("SYSTEM", "🔇 Speech disabled. I will only show text.")
    
    def clear_chat(self):
        """Clear chat history"""
        self.chat_text.delete(1.0, tk.END)
        self.conversation_history = []
        self.add_to_chat("SYSTEM", "Chat cleared")
    
    def open_config(self):
        """Open configuration"""
        if os.path.exists(CONFIG_FILE):
            try:
                if sys.platform == "win32":
                    os.startfile(CONFIG_FILE)
                elif sys.platform == "darwin":
                    subprocess.call(["open", CONFIG_FILE])
                else:
                    subprocess.call(["xdg-open", CONFIG_FILE])
                self.add_to_chat("SYSTEM", "Opened configuration file")
            except:
                self.add_to_chat("ERROR", "Could not open config file")
        else:
            self.add_to_chat("SYSTEM", "Config file not found. Will be created when you save API key.")
    
    def show_help(self):
        """Show help"""
        self.add_to_chat("SYSTEM", self.get_help_text())
    
    def exit_app(self):
        """Exit JARVIS"""
        self.add_to_chat("SYSTEM", "👋 Shutting down JARVIS...")
        self.status_label.config(text="● SHUTTING DOWN", fg="#ff6b6b")
        
        if self.arduino:
            self.arduino.close()
        
        self.config_manager.save_config()
        self.root.after(1000, self.root.destroy)

def main():
    """Main function"""
    # Check for Pillow
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("Installing Pillow...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pillow"])
        from PIL import Image, ImageDraw
    
    # Create and run window
    root = tk.Tk()
    app = JARVISComplete(root)
    
    # Handle window close
    def on_closing():
        if messagebox.askokcancel("Quit", "Do you want to quit JARVIS?"):
            app.exit_app()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()
