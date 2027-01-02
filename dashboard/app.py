"""app.py - one page: give a video, press one button, get finished shorts."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from webtools import find_output_folder, safe_name

UPLOAD_DIR = ROOT / "data" / "uploads"

st.title("ClipForge")
st.write("Give one video. Get finished shorts with subtitles, captions and cards.")

upload = st.file_uploader("Upload your video", type=["mp4", "mov", "mkv", "webm"])
link = st.text_input("...or paste a video link")
handle = st.text_input("Your name on the cards", "")
minutes = st.slider("Minutes to use from a link", 1, 10, 3)
allowed = st.checkbox("This is my video, or I have the right to use it")

if st.button("Make my shorts", type="primary"):
    st.session_state.pop("folder", None)
    if not allowed:
        st.warning("Please tick the rights box first.")
        st.stop()
    if upload:
        data = upload.getvalue()
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        saved = UPLOAD_DIR / safe_name(upload.name, data)
        saved.write_bytes(data)
        source = str(saved)
    elif link.strip().startswith(("http://", "https://")):
        source = link.strip()
    else:
        st.warning("Upload a video or paste a link.")
        st.stop()

    command = [sys.executable, "-u", str(ROOT / "src" / "run_pipeline.py"), source]
    command.append(f"--minutes={minutes}")
    if handle.strip():
        command.append(f"--handle={handle.strip()}")

    with st.status("Working. This takes a few minutes...", expanded=True) as status:
        process = subprocess.Popen(
            command, cwd=ROOT, text=True, encoding="utf-8", errors="replace",
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        process.stdin.write("yes\n")  # answers the license question: you ticked the box
        process.stdin.close()
        box, lines = st.empty(), []
        for line in process.stdout:
            lines.append(line.rstrip())
            box.code("\n".join(lines[-12:]))
            folder = find_output_folder(line)
            if folder:
                st.session_state["folder"] = str(folder)
        ok = process.wait() == 0 and "folder" in st.session_state
        status.update(label="Done" if ok else "Something failed, read the lines above",
                      state="complete" if ok else "error")

if "folder" in st.session_state:
    folder = Path(st.session_state["folder"])
    for video in sorted(folder.glob("short_*.mp4")):
        st.subheader(video.stem.replace("_", " ").title())
        left, right = st.columns(2)
        left.video(str(video))
        card, text = video.with_suffix(".png"), video.with_suffix(".txt")
        if card.exists():
            right.image(str(card))
        if text.exists():
            st.code(text.read_text(encoding="utf-8"), language=None)
    archive = shutil.make_archive(str(folder), "zip", folder)
    st.download_button("Download everything (.zip)", Path(archive).read_bytes(),
                       file_name=f"{folder.name}.zip")