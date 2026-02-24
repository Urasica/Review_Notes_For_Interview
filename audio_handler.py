import os
import threading
import datetime
import pyaudio
import wave
import audioop
from tkinter import messagebox
from config import APP_NAME, NOISE_THRESHOLD

class AudioHandler:
    def __init__(self):
        # AppData 경로 설정
        self.app_data_path = os.path.join(os.getenv('APPDATA'), APP_NAME, "Recordings")
        if not os.path.exists(self.app_data_path):
            try:
                os.makedirs(self.app_data_path)
            except OSError:
                self.app_data_path = os.path.join(os.getcwd(), "Recordings")
                if not os.path.exists(self.app_data_path):
                    os.makedirs(self.app_data_path)
            
        self.chunk = 1024
        self.format = pyaudio.paInt16
        self.channels = 1
        self.rate = 44100
        self.frames = []
        self.is_recording = False
        self.p = pyaudio.PyAudio()
        self.stream = None

    def get_file_path(self, filename):
        return os.path.join(self.app_data_path, filename)

    def start_recording(self):
        self.is_recording = True
        self.frames = []
        try:
            self.stream = self.p.open(format=self.format,
                                      channels=self.channels,
                                      rate=self.rate,
                                      input=True,
                                      frames_per_buffer=self.chunk)
            threading.Thread(target=self._record_loop, daemon=True).start()
        except Exception as e:
            messagebox.showerror("오디오 오류", f"마이크를 열 수 없습니다.\n{e}")
            self.is_recording = False

    def _record_loop(self):
        while self.is_recording:
            try:
                data = self.stream.read(self.chunk)
                
                # 1. 현재 청크의 소리 크기(RMS) 측정
                rms = audioop.rms(data, 2)
                
                # 2. 노이즈 게이트 로직 적용
                if rms < NOISE_THRESHOLD:
                    # 임계값보다 작으면(잡음) -> 증폭하지 않고 오히려 줄이거나 원본 유지
                    # 잡음을 아예 없애려면 factor를 0으로 설정 (여기서는 자연스럽게 0.5배로 축소)
                    processed_data = audioop.mul(data, 2, 0.5) 
                else:
                    # 임계값보다 크면(목소리) -> 3배 증폭
                    processed_data = audioop.mul(data, 2, 3.0)
                
                self.frames.append(processed_data)
            except Exception as e:
                # 스트림이 닫혔거나 에러 발생 시 루프 종료
                break

    def stop_recording(self, question_id):
        self.is_recording = False
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{question_id}_{timestamp}.wav"
        filepath = self.get_file_path(filename)
        
        wf = wave.open(filepath, 'wb')
        wf.setnchannels(self.channels)
        wf.setsampwidth(self.p.get_sample_size(self.format))
        wf.setframerate(self.rate)
        wf.writeframes(b''.join(self.frames))
        wf.close()
        
        return filename, timestamp

    def play_audio(self, filename):
        filepath = self.get_file_path(filename)
        if not os.path.exists(filepath):
            messagebox.showerror("오류", "파일을 찾을 수 없습니다.")
            return

        def _play():
            try:
                wf = wave.open(filepath, 'rb')
                stream = self.p.open(format=self.p.get_format_from_width(wf.getsampwidth()),
                                     channels=wf.getnchannels(),
                                     rate=wf.getframerate(),
                                     output=True)
                data = wf.readframes(self.chunk)
                while len(data) > 0:
                    stream.write(data)
                    data = wf.readframes(self.chunk)
                stream.stop_stream()
                stream.close()
                wf.close()
            except Exception as e:
                print(f"재생 오류: {e}")

        threading.Thread(target=_play, daemon=True).start()

    def delete_file(self, filename):
        filepath = self.get_file_path(filename)
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
                return True
            except Exception as e:
                print(e)
                return False
        return False