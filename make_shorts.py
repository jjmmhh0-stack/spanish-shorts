import os, re, asyncio, subprocess, textwrap
from PIL import Image, ImageEnhance
import edge_tts

def clean_str(val):
    return re.sub(r'[\r\n\t\x00-\x1f\x7f]', '', str(val)).strip()

TITLE = clean_str(os.environ.get("SHORTS_TITLE", "하루 10초 스페인어 #Shorts"))
WORD = clean_str(os.environ.get("SHORTS_WORD", "Vale"))
PHONETIC = clean_str(os.environ.get("SHORTS_PHONETIC", "[발레]"))
MEANING = clean_str(os.environ.get("SHORTS_MEANING", "알겠어, 좋아"))
EXAMPLE_ES = clean_str(os.environ.get("SHORTS_EXAMPLE_ES", "Vale, nos vemos mañana a las diez."))
EXAMPLE_KO = clean_str(os.environ.get("SHORTS_EXAMPLE_KO", "알겠어, 내일 10시에 보자."))

VOICE_ES = "es-ES-ElviraNeural"
VOICE_KO = "ko-KR-SunHiNeural"

async def generate_tts(text, voice, raw_file, final_file, rate="+5%", end_pad=0.20):
    await edge_tts.Communicate(text, voice, rate=rate, volume="+12%").save(raw_file)
    af = f"silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,areverse,apad=pad_dur={end_pad}"
    subprocess.run(["ffmpeg", "-y", "-i", raw_file, "-af", af, "-c:a", "libmp3lame", "-q:a", "2", final_file], check=True)

def get_duration(filename):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", filename]
    return float(subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout)

def wrap_2lines(text, width=18):
    clean = " ".join(clean_str(text).split())
    wrapped = textwrap.wrap(clean, width=width, break_long_words=True)
    l1 = wrapped[0] if len(wrapped) > 0 else ""
    l2 = wrapped[1] if len(wrapped) > 1 else ""
    return l1, l2

def write_line(filename, text):
    with open(filename, "w", encoding="utf-8") as f:
        f.write(clean_str(text))

def prepare_bg(out_path="final_bg.jpg"):
    for fname in ["bg.jpg", "bg.png", "bg.jpeg"]:
        if os.path.exists(fname):
            img = Image.open(fname).convert("RGB").resize((1080, 1920), Image.LANCZOS)
            ImageEnhance.Brightness(img).enhance(0.45).save(out_path, quality=92)
            return
    Image.new("RGB", (1080, 1920), color=(20, 24, 38)).save(out_path)

async def main():
    prepare_bg("final_bg.jpg")
    await generate_tts(WORD, VOICE_ES, "w1_raw.mp3", "w1.mp3", rate="-5%", end_pad=0.25)
    await generate_tts(WORD, VOICE_ES, "w2_raw.mp3", "w2.mp3", rate="+0%", end_pad=0.20)
    await generate_tts(MEANING, VOICE_KO, "m_raw.mp3", "m.mp3", rate="+12%", end_pad=0.25)
    await generate_tts(EXAMPLE_ES, VOICE_ES, "e1_raw.mp3", "e1.mp3", rate="+0%", end_pad=0.20)
    await generate_tts(EXAMPLE_KO, VOICE_KO, "ek_raw.mp3", "ek.mp3", rate="+12%", end_pad=0.20)
    await generate_tts(EXAMPLE_ES, VOICE_ES, "e2_raw.mp3", "e2.mp3", rate="+5%", end_pad=0.35)

    with open("concat.txt", "w") as f:
        f.write("file 'w1.mp3'\nfile 'w2.mp3'\nfile 'm.mp3'\nfile 'e1.mp3'\nfile 'ek.mp3'\nfile 'e2.mp3'\n")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "concat.txt", "-c", "copy", "raw_audio.mp3"], check=True)
    subprocess.run(["ffmpeg", "-y", "-i", "raw_audio.mp3", "-filter:a", "loudnorm=I=-15:TP=-1.5:LRA=11", "full_audio.mp3"], check=True)

    total_dur = get_duration("full_audio.mp3")
    font_ko = "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"

    es1, es2 = wrap_2lines(EXAMPLE_ES, 22)
    ko1, ko2 = wrap_2lines(EXAMPLE_KO, 16)

    for fn, txt in [("word.txt", WORD), ("phon.txt", PHONETIC), ("mean.txt", MEANING), ("es1.txt", es1), ("es2.txt", es2), ("ko1.txt", ko1), ("ko2.txt", ko2)]:
        write_line(fn, txt)

    vf = (
        f"drawtext=fontfile={font_ko}:textfile=word.txt:fontcolor=#FFD600:fontsize=88:borderw=8:bordercolor=black:x=(w-text_w)/2:y=380,"
        f"drawtext=fontfile={font_ko}:textfile=phon.txt:fontcolor=#B0BEC5:fontsize=50:borderw=5:bordercolor=black:x=(w-text_w)/2:y=500,"
        f"drawtext=fontfile={font_ko}:textfile=mean.txt:fontcolor=white:fontsize=64:borderw=7:bordercolor=black:x=(w-text_w)/2:y=630,"
        f"drawtext=fontfile={font_ko}:textfile=es1.txt:fontcolor=#80D8FF:fontsize=54:borderw=6:bordercolor=black:x=(w-text_w)/2:y=860,"
        f"drawtext=fontfile={font_ko}:textfile=es2.txt:fontcolor=#80D8FF:fontsize=54:borderw=6:bordercolor=black:x=(w-text_w)/2:y=935,"
        f"drawtext=fontfile={font_ko}:textfile=ko1.txt:fontcolor=#00E676:fontsize=52:borderw=6:bordercolor=black:x=(w-text_w)/2:y=1060,"
        f"drawtext=fontfile={font_ko}:textfile=ko2.txt:fontcolor=#00E676:fontsize=52:borderw=6:bordercolor=black:x=(w-text_w)/2:y=1135"
    )
    subprocess.run(["ffmpeg", "-y", "-loop", "1", "-i", "final_bg.jpg", "-i", "full_audio.mp3", "-vf", vf, "-t", f"{total_dur}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "output.mp4"], check=True)
    print(f"스페인어 쇼츠 완료 ({total_dur:.1f}초): output.mp4", flush=True)

if __name__ == "__main__":
    asyncio.run(main())
