import os, re, asyncio, subprocess, textwrap
from PIL import Image, ImageEnhance
import edge_tts

def clean_str(val):
    return re.sub(r'[\r\n\t\x00-\x1f\x7f]', '', str(val)).strip()

TITLE = clean_str(os.environ.get("SHORTS_TITLE", "께 메 레코미엔다 (뭘 추천하시나요?) - 10초 스페인어 #Shorts #스페인어공부"))
HOOK = clean_str(os.environ.get("SHORTS_HOOK", "스페인 식당에서 메뉴 추천받을 때 쓰는 말!"))
WORD = clean_str(os.environ.get("SHORTS_WORD", "¿Qué me recomienda?"))
PHONETIC = clean_str(os.environ.get("SHORTS_PHONETIC", "ke me re-ko-myen-da | 께 메 레코미엔다"))
MEANING = clean_str(os.environ.get("SHORTS_MEANING", "뭘 추천하시나요?"))
EXAMPLE_ES = clean_str(os.environ.get("SHORTS_EXAMPLE_ES", "¿Qué me recomienda de comer?"))
EXAMPLE_PRON = clean_str(os.environ.get("SHORTS_EXAMPLE_PRON", "께 메 레코미엔다 데 꼬메르?"))
EXAMPLE_KO = clean_str(os.environ.get("SHORTS_EXAMPLE_KO", "음식 중에 뭘 추천하시나요?"))

VOICE_ES = "es-ES-AlvaroNeural"
VOICE_KO = "ko-KR-SunHiNeural"

async def generate_tts(text, voice, raw_file, final_file, rate="+0%", end_pad=0.20):
    await edge_tts.Communicate(text, voice, rate=rate, volume="+12%").save(raw_file)
    af = f"silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,areverse,apad=pad_dur={end_pad}"
    subprocess.run(["ffmpeg", "-y", "-i", raw_file, "-af", af, "-c:a", "libmp3lame", "-q:a", "2", final_file], check=True)

def get_duration(filename):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", filename]
    return float(subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout)

def wrap_2lines(text, width=18):
    clean = " ".join(clean_str(text).split())
    wrapped = textwrap.wrap(clean, width=width, break_long_words=True)
    l1, l2 = "", ""
    for i, item in enumerate(wrapped):
        if i == 0:
            l1 = item
        elif i == 1:
            l2 = item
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
    await generate_tts(HOOK, VOICE_KO, "h_raw.mp3", "h.mp3", rate="+15%", end_pad=0.22)
    await generate_tts(WORD, VOICE_ES, "w1_raw.mp3", "w1.mp3", rate="-5%", end_pad=0.22)
    await generate_tts(MEANING, VOICE_KO, "m_raw.mp3", "m.mp3", rate="+14%", end_pad=0.22)
    await generate_tts("문장 예시입니다.", VOICE_KO, "intro_raw.mp3", "intro.mp3", rate="+15%", end_pad=0.18)
    await generate_tts(EXAMPLE_ES, VOICE_ES, "e1_raw.mp3", "e1.mp3", rate="+0%", end_pad=0.20)
    await generate_tts(EXAMPLE_KO, VOICE_KO, "ek_raw.mp3", "ek.mp3", rate="+14%", end_pad=0.30)

    dh = get_duration("h.mp3")
    dw = get_duration("w1.mp3")
    dm = get_duration("m.mp3")
    dintro = get_duration("intro.mp3")
    de = get_duration("e1.mp3")

    t1 = dh
    t2 = t1 + dw
    t3 = t2 + dm + dintro
    t4 = t3 + de

    with open("concat.txt", "w") as f:
        f.write("file 'h.mp3'\nfile 'w1.mp3'\nfile 'm.mp3'\nfile 'intro.mp3'\nfile 'e1.mp3'\nfile 'ek.mp3'\n")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "concat.txt", "-c", "copy", "raw_audio.mp3"], check=True)
    subprocess.run(["ffmpeg", "-y", "-i", "raw_audio.mp3", "-filter:a", "loudnorm=I=-15:TP=-1.5:LRA=11", "full_audio.mp3"], check=True)

    total_dur = get_duration("full_audio.mp3")
    font_ko = "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"

    alpha_pron, ko_pron = PHONETIC, ""
    if "|" in PHONETIC:
        for idx_p, part in enumerate(PHONETIC.split("|", 1)):
            if idx_p == 0:
                alpha_pron = part.strip()
            elif idx_p == 1:
                ko_pron = part.strip()

    word_size = 72 if len(WORD) > 15 else 86
    mean_size = 46 if len(MEANING) > 14 else (56 if len(MEANING) > 10 else 68)

    h1, h2 = wrap_2lines(HOOK, 14)
    es1, es2 = wrap_2lines(EXAMPLE_ES, 20)
    pr1, pr2 = wrap_2lines(EXAMPLE_PRON, 17)
    ko1, ko2 = wrap_2lines(EXAMPLE_KO, 15)

    for fn, txt in [
        ("h1.txt", h1), ("h2.txt", h2),
        ("word.txt", WORD), ("apron.txt", alpha_pron), ("kpron.txt", f"[{ko_pron}]" if ko_pron else ""),
        ("mean.txt", MEANING),
        ("es1.txt", es1), ("es2.txt", es2), ("pr1.txt", pr1), ("pr2.txt", pr2), ("ko1.txt", ko1), ("ko2.txt", ko2)
    ]:
        write_line(fn, txt)

    vf = (
        f"drawtext=fontfile={font_ko}:textfile=h1.txt:fontcolor=white:fontsize=62:borderw=7:bordercolor=black:x=(w-text_w)/2:y=175,"
        f"drawtext=fontfile={font_ko}:textfile=h2.txt:fontcolor=white:fontsize=62:borderw=7:bordercolor=black:x=(w-text_w)/2:y=255,"
        f"drawtext=fontfile={font_ko}:textfile=word.txt:fontcolor=#00E5FF:fontsize={word_size}:borderw=8:bordercolor=black:x=(w-text_w)/2:y=385:enable='gte(t,{t1})',"
        f"drawtext=fontfile={font_ko}:textfile=apron.txt:fontcolor=#E0E0E0:fontsize=46:borderw=5:bordercolor=black:x=(w-text_w)/2:y=505:enable='gte(t,{t1})',"
        f"drawtext=fontfile={font_ko}:textfile=kpron.txt:fontcolor=#E0E0E0:fontsize=48:borderw=5:bordercolor=black:x=(w-text_w)/2:y=565:enable='gte(t,{t1})',"
        f"drawtext=fontfile={font_ko}:textfile=mean.txt:fontcolor=#FFD600:fontsize={mean_size}:borderw=7:bordercolor=black:x=(w-text_w)/2:y=650:enable='gte(t,{t2})',"
        f"drawtext=fontfile={font_ko}:textfile=es1.txt:fontcolor=white:fontsize=56:borderw=6:bordercolor=black:x=(w-text_w)/2:y=830:enable='gte(t,{t3})',"
        f"drawtext=fontfile={font_ko}:textfile=es2.txt:fontcolor=white:fontsize=56:borderw=6:bordercolor=black:x=(w-text_w)/2:y=900:enable='gte(t,{t3})',"
        f"drawtext=fontfile={font_ko}:textfile=pr1.txt:fontcolor=#40C4FF:fontsize=48:borderw=5:bordercolor=black:x=(w-text_w)/2:y=1005:enable='gte(t,{t3})',"
        f"drawtext=fontfile={font_ko}:textfile=pr2.txt:fontcolor=#40C4FF:fontsize=48:borderw=5:bordercolor=black:x=(w-text_w)/2:y=1065:enable='gte(t,{t3})',"
        f"drawtext=fontfile={font_ko}:textfile=ko1.txt:fontcolor=#00E676:fontsize=54:borderw=6:bordercolor=black:x=(w-text_w)/2:y=1175:enable='gte(t,{t4})',"
        f"drawtext=fontfile={font_ko}:textfile=ko2.txt:fontcolor=#00E676:fontsize=54:borderw=6:bordercolor=black:x=(w-text_w)/2:y=1245:enable='gte(t,{t4})'"
    )
    subprocess.run(["ffmpeg", "-y", "-loop", "1", "-i", "final_bg.jpg", "-i", "full_audio.mp3", "-vf", vf, "-t", f"{total_dur}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "output.mp4"], check=True)
    print(f"스페인어 쇼츠 완료 ({total_dur:.1f}초): output.mp4", flush=True)

if __name__ == "__main__":
    asyncio.run(main())
