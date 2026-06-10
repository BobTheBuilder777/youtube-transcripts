# YouTube Transcript Generator
## Function
This is a command-line python program takes as input a youtube video URL and generates the video transcript, and an AI summary of the video.
It also calculates stats such as word count and estimated reading time, and extracts metadata such as uploader name, video URL, and video title.
The program then generates a video transcript followed by an AI summary with Deepseek V4 Flash or Pro model. 
To generate a transcript, the program will use yt-dlp to either download the user uploaded or auto-generated transcript from youtube if available. 
If no transcript is available the program will first generate an .mp3 audio file with yt-dlp, run it through the Whisper AI model to obtain the transcript. 
Note that this works best with normal human dialog, and does not work well with songs.

## Installation
1. Install the latest version of python
2. Install ffmpeg — on Mac: `brew install ffmpeg`. On windows: see ffmpeg.org for installation instructions.
3. Clone the git repo `git clone <ssh-url> your_directory_name`
4. Create a virtual environment `python -m venv venv`
5. Activate the venv - For Mac/Linux: `source venv/bin/activate`, for windows: `venv\Scripts\activate`
6. Run `pip install -r requirements.txt` to install all dependencies
7. Create a `.env` file in the project root with the following content: `DEEPSEEK_API_KEY=your_actual_key_here`

## Usage
1. Run `python3 transcript.py`
2. Input YouTube video URL
3. Transcripts are saved to the `transcripts/` folder