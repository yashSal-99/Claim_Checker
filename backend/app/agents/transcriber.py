import os
import tempfile
import shutil
import speech_recognition as sr
from pydub import AudioSegment
import yt_dlp
import google.generativeai as genai
from app.agents.state import VerificationState
from app.config import GEMINI_API_KEY
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configure PATH to include Gyan.FFmpeg bin directory if not in PATH
if not shutil.which("ffmpeg"):
    import glob
    winget_packages_dir = r"C:\Users\Yash\AppData\Local\Microsoft\WinGet\Packages"
    # Find any Gyan.FFmpeg bin directories recursively
    search_pattern = os.path.join(winget_packages_dir, "Gyan.FFmpeg_*", "**", "bin")
    found_paths = glob.glob(search_pattern, recursive=True)
    if found_paths:
        ffmpeg_dir = found_paths[0]
        logger.info(f"Dynamically resolved Gyan.FFmpeg bin directory: {ffmpeg_dir}")
        os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ["PATH"]
    else:
        logger.warning("ffmpeg is not in system PATH and Gyan.FFmpeg directory could not be resolved in the WinGet folder.")

class TranscriberAgent:
    def __init__(self):
        # Configure Gemini API if key is available
        if GEMINI_API_KEY:
            genai.configure(api_key=GEMINI_API_KEY)
            
    def _get_youtube_video_id(self, url: str) -> str:
        import re
        patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/shorts\/)([a-zA-Z0-9_-]{11})'
        ]
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None

    def run(self, state: VerificationState) -> VerificationState:
        logger.info(f"Running TranscriberAgent for session {state.session_id}")
        
        # If input is already text, no need to transcribe
        if state.input_text and not state.input_url and not state.audio_path:
            state.transcription = state.input_text
            state.status = "extracting"
            return state
            
        if not state.input_url and not state.audio_path:
            state.error_message = "No input URL, audio file, or text provided."
            state.status = "failed"
            return state
            
        state.status = "transcribing"
        audio_path = None
        temp_dir = None
        
        if state.audio_path:
            logger.info(f"Direct audio file provided: {state.audio_path}")
            audio_path = state.audio_path
        else:
            # Check if it is a YouTube URL and try to fetch subtitles directly first
            video_id = self._get_youtube_video_id(state.input_url)
            if video_id:
                logger.info(f"Detected YouTube URL. Attempting direct subtitle retrieval for video {video_id}...")
                try:
                    from youtube_transcript_api import YouTubeTranscriptApi
                    lang_code = "mr" if state.language.lower() == "marathi" else ("hi" if state.language.lower() == "hindi" else "en")
                    languages_to_try = [lang_code, "mr", "hi", "en"]
                    
                    transcript_list = YouTubeTranscriptApi.get_transcript(video_id, languages=languages_to_try)
                    transcription = " ".join([segment['text'] for segment in transcript_list])
                    
                    if transcription.strip():
                        logger.info("Direct YouTube subtitle retrieval succeeded!")
                        state.transcription = transcription.strip()
                        state.status = "extracting"
                        return state
                except Exception as yt_err:
                    logger.warning(f"Direct YouTube subtitle retrieval failed: {yt_err}. Falling back to audio download & transcription...")

            # Download audio from URL
            temp_dir = tempfile.mkdtemp()
            audio_path = self._download_audio(state.input_url, temp_dir)
            
            if not audio_path or not os.path.exists(audio_path):
                state.error_message = f"Failed to download audio from URL: {state.input_url}"
                state.status = "failed"
                return state
            
        try:
            # Check if we should use Gemini API (preferred for accuracy and Marathi/Hindi audio understanding)
            if GEMINI_API_KEY:
                logger.info("Using Gemini API for transcription...")
                transcription = self._transcribe_gemini(audio_path, state.language)
            else:
                logger.info("GEMINI_API_KEY not found. Using local Google Web Speech Recognition fallback...")
                transcription = self._transcribe_local_fallback(audio_path, state.language)
                
            if transcription:
                state.transcription = transcription
                state.status = "extracting"
            else:
                state.error_message = "Transcription produced empty text."
                state.status = "failed"
        except Exception as e:
            logger.exception("Error during transcription")
            state.error_message = f"Transcription error: {str(e)}"
            state.status = "failed"
        finally:
            # Cleanup files
            try:
                if temp_dir and os.path.exists(temp_dir):
                    if audio_path and os.path.exists(audio_path):
                        os.remove(audio_path)
                    os.rmdir(temp_dir)
                elif state.audio_path and os.path.exists(state.audio_path):
                    os.remove(state.audio_path)
            except Exception as e:
                logger.warning(f"Failed to cleanup temp files: {e}")
                
        return state

    def _download_audio(self, url: str, download_dir: str) -> str:
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': os.path.join(download_dir, 'audio.%(ext)s'),
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'quiet': True,
            'no_warnings': True,
        }
        
        # Try to download. Note: ffmpeg might not be in path, so if postprocessing fails, we fallback to raw downloaded file.
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                # Find downloaded file
                filename = ydl.prepare_filename(info)
                # If converted to mp3
                base, _ = os.path.splitext(filename)
                mp3_filename = base + ".mp3"
                if os.path.exists(mp3_filename):
                    return mp3_filename
                if os.path.exists(filename):
                    return filename
        except Exception as e:
            logger.warning(f"yt-dlp download/convert failed (probably missing ffmpeg): {e}. Retrying without extraction...")
            # Retry downloading without ffmpeg conversions
            ydl_opts_raw = {
                'format': 'bestaudio/best',
                'outtmpl': os.path.join(download_dir, 'audio.%(ext)s'),
                'quiet': True,
            }
            try:
                with yt_dlp.YoutubeDL(ydl_opts_raw) as ydl:
                    info = ydl.extract_info(url, download=True)
                    filename = ydl.prepare_filename(info)
                    if os.path.exists(filename):
                        return filename
            except Exception as e2:
                logger.error(f"Fallback download also failed: {e2}")
        return ""

    def _transcribe_gemini(self, audio_path: str, language: str) -> str:
        # Upload the audio file to the Gemini File API
        logger.info(f"Uploading file {audio_path} to Gemini File API...")
        audio_file = genai.upload_file(path=audio_path)
        logger.info(f"Uploaded successfully. File name: {audio_file.name}")
        
        try:
            # Initialize model
            model = genai.GenerativeModel("gemini-1.5-flash")
            
            if not language or language.lower() == "auto":
                lang_desc = "Marathi, Hindi, or English"
                script_desc = "Devanagari script for Marathi/Hindi, Latin script for English"
            else:
                lang_desc = language
                script_desc = f"native script of {language} (Devanagari for Marathi/Hindi, Latin script for English)"
                
            prompt = (
                f"You are a professional audio transcriber. Listen to the attached audio. "
                f"It is in {lang_desc}. Provide an extremely accurate transcription of the audio. "
                f"Transcribe the spoken content word-for-word in the {script_desc}. "
                f"Do not translate it; just transcribe it accurately. "
                f"If there are multiple speakers, label them if possible."
            )
            
            response = model.generate_content([audio_file, prompt])
            
            # Clean up file in cloud
            genai.delete_file(audio_file.name)
            
            return response.text.strip()
        except Exception as e:
            # Ensure file is deleted even if error occurs
            try:
                genai.delete_file(audio_file.name)
            except:
                pass
            raise e
 
    def _transcribe_local_fallback(self, audio_path: str, language: str) -> str:
        # Set language code for SpeechRecognition
        if not language or language.lower() == "auto":
            lang_code = "mr-IN"
        else:
            lang_code = "mr-IN" if language.lower() == "marathi" else ("hi-IN" if language.lower() == "hindi" else "en-US")
        
        # AudioSegment works if ffmpeg is installed, otherwise it throws.
        # We try to convert the audio file to WAV for SpeechRecognition
        wav_path = audio_path
        temp_wav = None
        
        try:
            # Test if SpeechRecognition can read it directly
            with sr.AudioFile(audio_path) as source:
                pass
            logger.info("Audio file is directly readable by SpeechRecognition.")
        except Exception:
            # If not directly readable, try to convert it using pydub/ffmpeg
            logger.info("Audio file is not directly readable. Attempting to convert using pydub/ffmpeg...")
            try:
                sound = AudioSegment.from_file(audio_path)
                temp_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
                sound.export(temp_wav.name, format="wav")
                wav_path = temp_wav.name
                logger.info(f"Successfully converted audio to WAV format: {wav_path}")
            except Exception as e:
                logger.error(f"Could not convert audio to WAV using pydub/ffmpeg: {e}.")
                raise ValueError(
                    f"Audio file could not be read. Browser audio recordings require ffmpeg to be installed on your system. "
                    f"Please install ffmpeg (or configure GEMINI_API_KEY in backend/.env to use Gemini API for transcription)."
                )
        
        recognizer = sr.Recognizer()
        transcription = ""
        
        try:
            with sr.AudioFile(wav_path) as source:
                logger.info("Reading audio file for SpeechRecognition...")
                # We may need to chunk if the file is very long.
                # Let's read the whole file if it's small, or split it.
                duration = source.DURATION
                logger.info(f"Audio duration is {duration} seconds.")
                
                # SpeechRecognition Google Web Speech API has a size limit of ~10-15MB or ~1 minute per request.
                # So we split it into 30 second chunks
                chunk_duration = 30
                chunks = int(duration / chunk_duration) + 1
                
                for i in range(chunks):
                    offset = i * chunk_duration
                    if offset >= duration:
                        break
                    
                    audio_data = recognizer.record(source, duration=chunk_duration)
                    try:
                        logger.info(f"Transcribing chunk {i+1}/{chunks} (offset: {offset}s)...")
                        chunk_text = recognizer.recognize_google(audio_data, language=lang_code)
                        transcription += chunk_text + " "
                    except sr.UnknownValueError:
                        logger.warning(f"Google Speech Recognition could not understand audio at offset {offset}s.")
                    except sr.RequestError as e:
                        logger.error(f"Could not request results from Google Speech Recognition service; {e}")
                        raise e
        finally:
            if temp_wav and os.path.exists(temp_wav.name):
                try:
                    os.remove(temp_wav.name)
                except:
                    pass
                    
        return transcription.strip()
