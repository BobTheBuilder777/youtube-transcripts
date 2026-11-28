from datetime import date
import os
from youtube_transcript_api._errors import RequestBlocked
from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound, VideoUnavailable, TranscriptsDisabled
from dotenv import load_dotenv
from openai import OpenAI
import yt_dlp
import whisper
import re
import textwrap

load_dotenv()

# defining a function that takes video id and returns cleaned transcript
def fetch_transcript(api, video_id):
    transcript = api.fetch(video_id) #use the fetch method from the api class to get the transcript based on video id
    
    lines = []
    for snippet in transcript:
        lines.append(snippet.text.replace("\n", " "))
            
    clean_transcript = " ".join(lines)
    clean_transcript = textwrap.fill(clean_transcript, width=120)
    return clean_transcript

def calculate_stats(clean_transcript):
    word_count = len(clean_transcript.split())
    adult_reading_time = 200 #words per minute
    reading_time = round(word_count/adult_reading_time)
    
    return word_count, reading_time

def build_finished_transcript(clean_transcript, url, uploader, title):       
    today = date.today()
    word_count, reading_time = calculate_stats(clean_transcript)
    header = f"Date fetched: {today}\nVideo URL: {url}\nTitle: {title}\nUploader: {uploader}\nWord count: {word_count}\nEstimated Reading Time: {reading_time} minutes\n"
    finished_transcript = header + clean_transcript

    return finished_transcript, word_count, reading_time

def clean_filename(title):
    return re.sub(r'[^\w]', '_', title)

def save_transcript(finished_transcript, filename):
    with open(filename, "w") as f:
        f.write(finished_transcript)
    print(f"Saved to {filename}")


def transcribe_with_whisper(video_id):
    url = f"https://www.youtube.com/watch?v={video_id}"
    audio_filename =f"{video_id}"
    audio_path = f"{audio_filename}.mp3"
    ydl_opts = {
        "format": "bestaudio/best",             # download the best quality audio available
        "outtmpl": audio_filename,              # save with out chosen filename
        "postprocessors": [{                    # convert to mp3 after download
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
        }],
        "quiet": True,                          # suppress yt-dlp's own output
        "cookiesfrombrowser": ("firefox",)
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    model = whisper.load_model("base")          # Loads whisper AI model into memory
    result = model.transcribe(audio_path)       # Runs the audio file through the model
    clean_transcript = result["text"]           # Extracts just the text from the result dictionary

    os.remove(audio_path)
    return clean_transcript

def fetch_metadata(video_id):           # Function to fetch video title from metadata
    url = f"https://www.youtube.com/watch?v={video_id}"
    ydl_opts = {
        "skip_download" : True,         # Don't download anything
        "quiet": True,                   # Suppress output
        "cookiesfrombrowser": ("firefox",)
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl: # Instantiate the YoutubeDL class from the yt_dlp package
        info = ydl.extract_info(url)        # call on the extract_info() method from the class

    return info["title"],info["uploader"]

def summarize_transcript(clean_transcript, model="deepseek-v4-flash"):
    client = OpenAI (
        api_key=os.getenv("DEEPSEEK_API_KEY"),
        base_url="https://api.deepseek.com"
    )
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role":"system", "content": """You are a helpful assistant that summarises video transcripts. 
            Regardless of the language of the transcript, respond in English (US).
            If the content is educational or informational, produce a structured summary with these sections:
            - Overview: a 2-3 sentence summary of the video
            - Key Concepts: important terms and definitions as bullet points
            - Main Points: the core ideas and arguments as bullet points
            - Takeaways: actionable insights or things to remember as bullet points
            - Critique: If claims were made, assess them critically on whether their facts hold up against your knowledge base and if they are engaging in any logical fallacies.
            Take care to not go overboard and find fault in every statement. If claims were well made, acknowledge it and move on. 

            If the content is music, poetry, or non-informational, provide a brief 1-2 sentence description of what it is instead."""},

            {"role":"user", "content": f"Please summarize this transcript:\n\n{clean_transcript}"}
        ]
    )
    return response.choices[0].message.content, model

def main(output_format="md"):
    # setup
    url = input("Input video URL: ")

    # validation
    if "v=" not in url:
        print("Invalid YouTube URL")
        exit()

    parts = url.split("=", 1)

    video_id = parts[1]
    video_id = video_id.split("&")[0]

    title, uploader = fetch_metadata(video_id)         # Fetch video title using fetch_metadata()
    clean_title = clean_filename(title)                # make filename safe by removing dangerous characters using clean_filename()

    os.makedirs("transcripts", exist_ok=True)           # make a directory called 'transcripts', only if it does not already exist
    filename = os.path.join("transcripts", f"{clean_title}_{video_id}.{output_format}") # Build the file path

    if os.path.exists(filename):
        print(f"Transcript already exists at {filename}")
        return

    api = YouTubeTranscriptApi() # instantiate an instance of the YoutubeTranscriptApi class

    try:
        clean_transcript = fetch_transcript(api, video_id) # call the fetch_trancript() function

    except (RequestBlocked, NoTranscriptFound, TranscriptsDisabled):
        print("No captions available — transcribing with Whisper instead.")
        clean_transcript = transcribe_with_whisper(video_id) 

    except VideoUnavailable:
        print(f"This video is unavailable or does not exist")
        return

    finished_transcript, word_count, reading_time = build_finished_transcript(clean_transcript, url, uploader, title) # call the build_finished_transcript() function
    save_transcript(finished_transcript, filename)

    # Generate AI summary through deepseek API
    try:
        summary, model = summarize_transcript(clean_transcript)
        paragraphs = summary.split("\n\n")
        wrapped_paragraphs = [textwrap.fill(p, width=100) for p in paragraphs]
        summary = "\n\n".join(wrapped_paragraphs)
        with open(filename, "a") as f:
            f.write(f"\n\nModel: {model}\n--- AI SUMMARY ---\n\n {summary}")

    except Exception as e:
        print(f"Summary could not be generated: {e}")

    print(f"Transcript fetched!\nVideo URL:{url}\nWord count:{word_count}\nReading Time:{reading_time}\nSaved to {filename}")

if __name__ == "__main__":
    main()