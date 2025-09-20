import sys
import threading
import queue
import speech_recognition as sr
import pyaudio
from PyQt5.QtWidgets import (QApplication, QMainWindow, QPushButton, 
                             QTextEdit, QVBoxLayout, QHBoxLayout, QWidget, 
                             QLabel, QMessageBox)
from PyQt5.QtCore import Qt, QTimer

class SpeechToTextApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.audio_queue = queue.Queue()
        self.is_listening = False
        self.stop_listening = None
        
        # Adjust the recognizer sensitivity
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source)
        
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("Real-Time Speech to Text Converter")
        self.setGeometry(100, 100, 800, 600)
        
        # Central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # Title
        title = QLabel("Speech to Text Converter")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 20px; font-weight: bold; margin: 10px;")
        layout.addWidget(title)
        
        # Instructions
        instructions = QLabel(
            "Click 'Start Listening' to begin. Speak into your microphone. "
            "Click 'Stop Listening' when finished. Text will appear below."
        )
        instructions.setWordWrap(True)
        instructions.setAlignment(Qt.AlignCenter)
        instructions.setStyleSheet("margin: 10px;")
        layout.addWidget(instructions)
        
        # Button layout
        button_layout = QHBoxLayout()
        self.start_button = QPushButton("Start Listening")
        self.start_button.clicked.connect(self.start_listening)
        self.start_button.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; font-weight: bold; padding: 10px; }")
        
        self.stop_button = QPushButton("Stop Listening")
        self.stop_button.clicked.connect(self.stop_listening_process)
        self.stop_button.setEnabled(False)
        self.stop_button.setStyleSheet("QPushButton { background-color: #f44336; color: white; font-weight: bold; padding: 10px; }")
        
        button_layout.addWidget(self.start_button)
        button_layout.addWidget(self.stop_button)
        layout.addLayout(button_layout)
        
        # Text display
        self.text_display = QTextEdit()
        self.text_display.setPlaceholderText("Your transcribed text will appear here...")
        layout.addWidget(self.text_display)
        
        # Status bar
        self.statusBar().showMessage("Ready to listen")
        
        # Timer to process the audio queue
        self.timer = QTimer()
        self.timer.timeout.connect(self.process_audio)
        self.timer.start(1000)  # Check every second
        
    def start_listening(self):
        self.is_listening = True
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.statusBar().showMessage("Listening... Speak now!")
        
        # Start listening in a separate thread to avoid blocking the UI
        self.listen_thread = threading.Thread(target=self.background_listen)
        self.listen_thread.daemon = True
        self.listen_thread.start()
        
    def background_listen(self):
        self.stop_listening = self.recognizer.listen_in_background(
            self.microphone, 
            self.audio_callback, 
            phrase_time_limit=5  # Process in 5-second chunks
        )
        
    def audio_callback(self, recognizer, audio):
        try:
            # This will run in a separate thread
            self.audio_queue.put(audio)
        except Exception as e:
            self.add_to_display(f"Error in audio callback: {str(e)}")
        
    def process_audio(self):
        if not self.audio_queue.empty():
            audio = self.audio_queue.get()
            
            # Try to process the audio in a separate thread to avoid UI freezing
            threading.Thread(target=self.recognize_audio, args=(audio,)).start()
            
    def recognize_audio(self, audio):
        try:
            # Recognize speech using Google Web Speech API
            text = self.recognizer.recognize_google(audio)
            self.add_to_display(text + " ")
        except sr.UnknownValueError:
            # Speech was unintelligible
            pass
        except sr.RequestError as e:
            self.add_to_display(f"Could not request results from Google Speech Recognition service; {e}")
        except Exception as e:
            self.add_to_display(f"Error: {str(e)}")
            
    def add_to_display(self, text):
        # This method ensures thread-safe updates to the text display
        self.text_display.append(text)
        
    def stop_listening_process(self):
        if self.stop_listening:
            self.stop_listening(wait_for_stop=False)
            
        self.is_listening = False
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.statusBar().showMessage("Stopped listening")
        
    def closeEvent(self, event):
        # Clean up when closing the application
        if self.is_listening:
            self.stop_listening_process()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Check for required libraries
    try:
        import speech_recognition as sr
        import pyaudio
    except ImportError as e:
        QMessageBox.critical(None, "Missing Dependencies", 
                            f"Please install required libraries:\n\n"
                            f"pip install SpeechRecognition pyaudio PyAudio\n\n"
                            f"Error: {str(e)}")
        sys.exit(1)
    
    # Check microphone availability
    try:
        mic = sr.Microphone()
    except Exception as e:
        QMessageBox.critical(None, "Microphone Error", 
                            f"Could not access microphone:\n\n{str(e)}")
        sys.exit(1)
    
    window = SpeechToTextApp()
    window.show()
    sys.exit(app.exec_())