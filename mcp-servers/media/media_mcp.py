from mcp.server.fastmcp import FastMCP
import os
import tempfile
import speech_recognition as sr
from pydub import AudioSegment
import yt_dlp
import sys

mcp = FastMCP("FactCheck-Media-Server")

@mcp.tool()
def download_audio_from_url(url: str) -> str:
    """
    Downloads audio from a YouTube, Twitter, or web video URL and converts it to a standard audio file.
    Returns the absolute file path of the downloaded audio.
    """
    temp_dir = tempfile.mkdtemp()
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(temp_dir, 'audio.%(ext)s'),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'quiet': True,
        'no_warnings': True,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            base, _ = os.path.splitext(filename)
            mp3_filename = base + ".mp3"
            if os.path.exists(mp3_filename):
                return mp3_filename
            if os.path.exists(filename):
                return filename
    except Exception as e:
        # Fallback if ffmpeg is not available
        ydl_opts_raw = {
            'format': 'bestaudio/best',
            'outtmpl': os.path.join(temp_dir, 'audio.%(ext)s'),
            'quiet': True,
        }
        try:
            with yt_dlp.YoutubeDL(ydl_opts_raw) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info)
                if os.path.exists(filename):
                    return filename
        except Exception as e2:
            return f"Error downloading audio: {str(e2)}"
            
    return "Error: Could not locate downloaded file."

@mcp.tool()
def transcribe_audio_file(file_path: str, language: str = "Marathi") -> str:
    """
    Transcribes a local audio file into text using the free Google Web Speech Recognition API.
    Supports Marathi, Hindi, and English.
    """
    if not os.path.exists(file_path):
        return f"Error: File not found at {file_path}"
        
    lang_code = "mr-IN" if language.lower() == "marathi" else ("hi-IN" if language.lower() == "hindi" else "en-US")
    
    wav_path = file_path
    temp_wav = None
    
    try:
        if not file_path.endswith(".wav"):
            sound = AudioSegment.from_file(file_path)
            temp_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            sound.export(temp_wav.name, format="wav")
            wav_path = temp_wav.name
    except Exception as e:
        # If conversion fails due to missing ffmpeg, speech_recognition might fail on mp3/m4a.
        # We will try to run anyway, but log the warning.
        pass
        
    recognizer = sr.Recognizer()
    transcription = ""
    
    try:
        with sr.AudioFile(wav_path) as source:
            duration = source.DURATION
            chunk_duration = 30
            chunks = int(duration / chunk_duration) + 1
            
            for i in range(chunks):
                offset = i * chunk_duration
                if offset >= duration:
                    break
                
                audio_data = recognizer.record(source, duration=chunk_duration)
                try:
                    chunk_text = recognizer.recognize_google(audio_data, language=lang_code)
                    transcription += chunk_text + " "
                except sr.UnknownValueError:
                    pass
                except sr.RequestError as e:
                    return f"Error communicating with Speech Recognition API: {str(e)}"
    except Exception as e:
        return f"Error reading audio file: {str(e)}"
    finally:
        if temp_wav and os.path.exists(temp_wav.name):
            try:
                os.remove(temp_wav.name)
            except:
                pass
                
    return transcription.strip()

if __name__ == "__main__":
    mcp.run()
