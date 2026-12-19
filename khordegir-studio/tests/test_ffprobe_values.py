import subprocess, shutil
import pytest
from khordegir import music


def test_first_value_strips_trailing_separator():
    assert music._first_value("h264,\n") == "h264"
    assert music._first_value("h264\n") == "h264"
    assert music._first_value("\n vp8 ,,\n") == "vp8"
    assert music._first_value("") == ""


@pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="needs ffmpeg")
def test_h264_mp4_gets_music_mix_target_mp4(tmp_path):
    src = tmp_path / "take-crisp-final.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=320x180:d=1", "-f", "lavfi", "-i",
                    "sine=d=1", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(src)], check=True)
    codec = music._video_codec(src)
    assert codec == "h264"
    assert codec in music.MP4_VIDEO_CODECS
    assert music.default_out(src, codec).suffix == ".mp4"
