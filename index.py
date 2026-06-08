"""
=============================================================
  Ads-free Media Downloader — Streamlit App
=============================================================

Суулгах шаардлагатай сангууд (pip install):
    pip install streamlit yt-dlp

Ажиллуулах команд:
    streamlit run media_downloader.py

Дэмжигддэг платформ:
    - YouTube
    - TikTok  (watermark-гүй)
    - Facebook
    - Instagram
=============================================================
"""

import streamlit as st
import yt_dlp
import os
import re
import tempfile
import time
from pathlib import Path

# ─── Хуудасны тохиргоо ───────────────────────────────────────────────────────
st.set_page_config(
    page_title="Media Downloader",
    page_icon="⬇️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ─── CSS загвар (минималист, цэвэр дизайн) ──────────────────────────────────
st.markdown("""
<style>
/* Google Font */
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=DM+Mono:wght@400;500&display=swap');

/* Ерөнхий */
html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    background-color: #0e0e10;
    color: #e8e8ea;
}

/* Гол хуудасны өргөн хязгаар */
.block-container {
    max-width: 680px;
    padding-top: 3rem;
    padding-bottom: 3rem;
}

/* Гарчиг */
.app-title {
    font-size: 2rem;
    font-weight: 600;
    letter-spacing: -0.03em;
    color: #f0f0f2;
    margin-bottom: 0.2rem;
}
.app-sub {
    font-size: 0.9rem;
    color: #6b6b75;
    margin-bottom: 2rem;
    font-weight: 300;
}

/* URL оруулах хэсэг */
div[data-testid="stTextInput"] input {
    background: #1a1a1e !important;
    border: 1px solid #2a2a30 !important;
    border-radius: 10px !important;
    color: #e8e8ea !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.88rem !important;
    padding: 0.75rem 1rem !important;
    transition: border-color 0.2s;
}
div[data-testid="stTextInput"] input:focus {
    border-color: #4a9eff !important;
    box-shadow: 0 0 0 3px rgba(74,158,255,0.12) !important;
}
div[data-testid="stTextInput"] label {
    color: #8888a0 !important;
    font-size: 0.8rem !important;
    font-weight: 500 !important;
    letter-spacing: 0.05em !important;
    text-transform: uppercase !important;
}

/* Товч */
div[data-testid="stButton"] > button {
    background: #1a1a1e !important;
    color: #e8e8ea !important;
    border: 1px solid #2a2a30 !important;
    border-radius: 8px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 500 !important;
    font-size: 0.9rem !important;
    padding: 0.6rem 1.4rem !important;
    transition: all 0.15s ease !important;
    width: 100% !important;
}
div[data-testid="stButton"] > button:hover {
    background: #222228 !important;
    border-color: #4a9eff !important;
    color: #4a9eff !important;
}

/* Татах товч (download_button) */
div[data-testid="stDownloadButton"] > button {
    background: #1a3a5c !important;
    color: #4a9eff !important;
    border: 1px solid #4a9eff !important;
    border-radius: 8px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 600 !important;
    width: 100% !important;
    padding: 0.7rem 1.4rem !important;
    transition: all 0.15s ease !important;
}
div[data-testid="stDownloadButton"] > button:hover {
    background: #4a9eff !important;
    color: #0e0e10 !important;
}

/* Алдааны блок */
div[data-testid="stAlert"] {
    border-radius: 10px !important;
    border: none !important;
    font-size: 0.88rem !important;
}

/* Хуваагч шугам */
hr {
    border-color: #1e1e24 !important;
    margin: 1.5rem 0 !important;
}

/* Хөл */
.footer {
    font-size: 0.75rem;
    color: #3a3a45;
    text-align: center;
    margin-top: 3rem;
}

/* Платформ Badge */
.badges {
    display: flex;
    gap: 0.5rem;
    flex-wrap: wrap;
    margin-bottom: 1.5rem;
}
.badge {
    background: #1a1a1e;
    border: 1px solid #2a2a30;
    border-radius: 20px;
    padding: 0.25rem 0.75rem;
    font-size: 0.75rem;
    color: #6b6b75;
    font-weight: 500;
}

/* Progress мессеж */
.progress-text {
    font-size: 0.82rem;
    color: #6b6b75;
    font-family: 'DM Mono', monospace;
    margin-top: 0.3rem;
}
</style>
""", unsafe_allow_html=True)


# ─── Тусламжийн функцүүд ──────────────────────────────────────────────────────

def validate_url(url: str) -> tuple[bool, str]:
    """
    URL-г шалгах функц.
    Буцаах утга: (хүчинтэй эсэх, алдааны мессеж)
    """
    url = url.strip()
    if not url:
        return False, "URL хоосон байна. Линк оруулна уу."

    # URL форматыг шалгах
    url_pattern = re.compile(
        r'^https?://'
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'
        r'localhost|\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'
        r'(?::\d+)?'
        r'(?:/?|[/?]\S+)$', re.IGNORECASE
    )
    if not url_pattern.match(url):
        return False, "URL буруу форматтай байна. 'https://' эсвэл 'http://' -ээр эхлэх ёстой."

    # Дэмжигддэг платформуудыг шалгах
    supported = ['youtube.com', 'youtu.be', 'tiktok.com', 'facebook.com',
                 'fb.watch', 'instagram.com', 'instagr.am', 'fb.com']
    if not any(domain in url.lower() for domain in supported):
        return False, (
            "Тухайн платформ дэмжигдэхгүй байна. "
            "YouTube, TikTok, Facebook, Instagram-ийн линк оруулна уу."
        )

    return True, ""


def is_tiktok(url: str) -> bool:
    """TikTok URL эсэхийг шалгах"""
    return 'tiktok.com' in url.lower()


def build_ydl_options(fmt: str, output_path: str, url: str) -> dict:
    """
    yt-dlp тохиргоог бүрдүүлэх функц.
    fmt: 'mp4' эсвэл 'mp3'
    """
    # Нийтлэг тохиргоо
    opts = {
        'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
        'quiet': True,
        'no_warnings': True,
        'noplaylist': True,           # Зөвхөн нэг видео татах
        'socket_timeout': 30,
    }

    if fmt == 'mp4':
        # Видео: хамгийн өндөр чанарын mp4
        opts.update({
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'merge_output_format': 'mp4',
        })
        # TikTok-ийн watermark-г арилгах тохиргоо
        if is_tiktok(url):
            opts['format'] = 'download_addr-0'  # watermark-гүй эх сурвалж
            # Fallback: yt-dlp-ийн автомат watermark-гүй горим
            opts.update({
                'extractor_args': {'tiktok': {'webpage_download': ['1']}},
                'format': 'bestvideo[ext=mp4]+bestaudio/best[ext=mp4]/best',
            })
    elif fmt == 'mp3':
        # Аудио: mp3 хөрвүүлэх
        opts.update({
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        })

    return opts


def get_video_info(url: str) -> dict | None:
    """
    Видеогийн мэдээлэл авах (гарчиг, урт хугацаа г.м.)
    Алдаа гарвал None буцаана.
    """
    try:
        with yt_dlp.YoutubeDL({'quiet': True, 'no_warnings': True}) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                'title': info.get('title', 'Тодорхойгүй'),
                'duration': info.get('duration', 0),
                'uploader': info.get('uploader', ''),
                'thumbnail': info.get('thumbnail', ''),
            }
    except Exception:
        return None


def download_media(url: str, fmt: str, progress_bar, status_text) -> tuple[bytes | None, str, str]:
    """
    Медиа татах үндсэн функц.
    Буцаах утга: (файлын байтууд, файлын нэр, алдааны мессеж)
    """
    # Түр зуурын хавтас үүсгэх
    with tempfile.TemporaryDirectory() as tmp_dir:
        downloaded_file = [None]  # closure-д ашиглах

        # yt-dlp-ийн явцын callback функц
        def progress_hook(d):
            if d['status'] == 'downloading':
                total = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
                downloaded = d.get('downloaded_bytes', 0)
                if total > 0:
                    pct = downloaded / total
                    progress_bar.progress(min(pct, 0.95))
                    speed = d.get('speed', 0) or 0
                    speed_str = f"{speed/1024/1024:.1f} MB/s" if speed > 0 else "..."
                    eta = d.get('eta', 0) or 0
                    status_text.markdown(
                        f'<p class="progress-text">⬇ {pct*100:.1f}% · {speed_str} · ETA {eta}с</p>',
                        unsafe_allow_html=True
                    )
            elif d['status'] == 'finished':
                downloaded_file[0] = d['filename']
                progress_bar.progress(0.98)
                status_text.markdown(
                    '<p class="progress-text">⚙ Боловсруулж байна...</p>',
                    unsafe_allow_html=True
                )

        opts = build_ydl_options(fmt, tmp_dir, url)
        opts['progress_hooks'] = [progress_hook]

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])

            # Татагдсан файлыг олох
            files = list(Path(tmp_dir).iterdir())
            # mp3 хөрвүүлэлт хийгдсэн файл олох
            target_ext = 'mp3' if fmt == 'mp3' else 'mp4'
            target_files = [f for f in files if f.suffix.lower() == f'.{target_ext}']
            if not target_files:
                target_files = files  # Fallback

            if not target_files:
                return None, '', "Татагдсан файл олдсонгүй."

            final_file = target_files[0]
            file_data = final_file.read_bytes()
            file_name = final_file.name

            progress_bar.progress(1.0)
            return file_data, file_name, ''

        except yt_dlp.utils.DownloadError as e:
            err = str(e)
            # Хэрэглэгчид ойлгомжтой алдааны мессеж
            if 'Private video' in err:
                msg = "Хувийн (private) видео татах боломжгүй."
            elif 'not available' in err.lower():
                msg = "Видео боломжгүй эсвэл устгагдсан байна."
            elif 'Sign in' in err or 'login' in err.lower():
                msg = "Энэ видео нэвтрэлт шаардана. Нийтэд нээлттэй линк ашиглана уу."
            elif 'age' in err.lower():
                msg = "Насны хязгаарлалттай видео татах боломжгүй."
            elif 'copyright' in err.lower():
                msg = "Зохиогчийн эрхийн хязгаарлалтаас болж татах боломжгүй."
            else:
                msg = f"Татахад алдаа гарлаа: {err[:200]}"
            return None, '', msg

        except Exception as e:
            return None, '', f"Гэнэтийн алдаа: {str(e)[:200]}"


# ─── UI рендер ────────────────────────────────────────────────────────────────

# Гарчиг
st.markdown('<p class="app-title">⬇ Media Downloader</p>', unsafe_allow_html=True)
st.markdown('<p class="app-sub">Зар сурталчилгаагүй · Чөлөөт · Хурдан</p>', unsafe_allow_html=True)

# Дэмжигддэг платформуудын badge
st.markdown("""
<div class="badges">
  <span class="badge">▶ YouTube</span>
  <span class="badge">♪ TikTok</span>
  <span class="badge">f Facebook</span>
  <span class="badge">◎ Instagram</span>
</div>
""", unsafe_allow_html=True)

# ─── URL оруулах хэсэг ────────────────────────────────────────────────────────
url_input = st.text_input(
    "Линк (URL)",
    placeholder="https://www.youtube.com/watch?v=...",
    label_visibility="visible",
)

# ─── Товчлуурууд ─────────────────────────────────────────────────────────────
col1, col2 = st.columns(2)
with col1:
    btn_mp4 = st.button("🎬  MP4 татах", use_container_width=True)
with col2:
    btn_mp3 = st.button("🎵  MP3 татах", use_container_width=True)

# ─── Татах логик ─────────────────────────────────────────────────────────────
fmt_choice = None
if btn_mp4:
    fmt_choice = 'mp4'
elif btn_mp3:
    fmt_choice = 'mp3'

if fmt_choice:
    # 1. URL шалгах
    is_valid, err_msg = validate_url(url_input)
    if not is_valid:
        st.error(f"⚠ {err_msg}")
    else:
        st.divider()

        # 2. Видеогийн мэдээлэл авах
        with st.spinner("Мэдээлэл авч байна..."):
            info = get_video_info(url_input)

        if info:
            dur = info['duration']
            mins, secs = divmod(int(dur), 60)
            dur_str = f"{mins}:{secs:02d}" if dur else "—"
            st.markdown(
                f"**{info['title']}**  \n"
                f"<span style='color:#6b6b75;font-size:0.82rem'>"
                f"{info['uploader']}  ·  {dur_str}</span>",
                unsafe_allow_html=True
            )
            st.write("")

        # 3. Явцын үзүүлэлт
        progress_bar = st.progress(0)
        status_text = st.empty()
        status_text.markdown(
            '<p class="progress-text">⬇ Татаж байна...</p>',
            unsafe_allow_html=True
        )

        # 4. Татаж авах
        file_data, file_name, dl_error = download_media(
            url_input, fmt_choice, progress_bar, status_text
        )

        if dl_error:
            progress_bar.empty()
            status_text.empty()
            st.error(f"✗ {dl_error}")
        elif file_data:
            status_text.empty()
            st.success("✓ Амжилттай татлаа!")

            # 5. Файл татах товч
            mime = "video/mp4" if fmt_choice == "mp4" else "audio/mpeg"
            st.download_button(
                label=f"💾  {file_name} — татаж авах",
                data=file_data,
                file_name=file_name,
                mime=mime,
                use_container_width=True,
            )

# ─── Хөл ─────────────────────────────────────────────────────────────────────
st.divider()
st.markdown(
    '<p class="footer">Зөвхөн хувийн хэрэглээнд · Зохиогчийн эрхийг хүндэтгэнэ үү</p>',
    unsafe_allow_html=True
)
