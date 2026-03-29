import yt_dlp
import os
import threading

BASE = os.path.dirname(os.path.abspath(__file__))
FFMPEG = os.path.join(BASE, "ffmpeg.exe")

def download_yt_audio(url, target_dir, callback):
    def run():
        try:
            os.makedirs(target_dir, exist_ok=True)
            opts = {
                "format": "bestaudio",
                "ffmpeg_location": FFMPEG,
                "noplaylist": True,
                "postprocessors": [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192"
                }],
                "outtmpl": os.path.join(target_dir, "%(title)s"),
                "quiet": True
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            callback(True, "下载完成")
        except Exception as e:
            callback(False, str(e))
    threading.Thread(target=run, daemon=True).start()


def on_finish(success, msg):
    print("成功:" if success else "失败:", msg)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="下载YouTube音频（MP3）")
    parser.add_argument("-n", "--url", dest="url", required=False, help="YouTube 视频 URL")
    parser.add_argument("--out", "-o", default="songs/YouTube下载", help="保存路径，默认 songs/YouTube下载")
    parser.add_argument("--name", "-f", default=None, help="输出文件名，不含扩展名，默认使用视频标题")
    parser.add_argument("--quiet", action="store_true", help="静默模式（不显示 yt-dlp 日志")
    parser.add_argument("pos_url", nargs="?", help="YouTube 视频 URL（位置参数，兼容旧用法）")
    args = parser.parse_args()

    if args.url is None:
        if args.pos_url:
            args.url = args.pos_url
        else:
            parser.error("需要指定 URL，请使用 -n/--url 或位置参数 url")

    # 红函数内的 quiet 用于 ydl_opts
    def cb(success, msg):
        print("成功:" if success else "失败:", msg)

    def run_with_args():
        os.makedirs(args.out, exist_ok=True)
        out_template = os.path.join(args.out, "%(title)s.%(ext)s") if not args.name else os.path.join(args.out, f"{args.name}.%(ext)s")
        opts = {
            "format": "bestaudio",
            "ffmpeg_location": FFMPEG,
            "noplaylist": True,
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192"
            }],
            "outtmpl": out_template,
            "quiet": args.quiet,
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([args.url])
        cb(True, "下载完成")

    # 如果你仍想保留异步线程行为：
    t = threading.Thread(target=run_with_args, daemon=True)
    t.start()
    t.join()
