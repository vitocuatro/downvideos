#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["mcp[cli]", "yt-dlp"]
# ///
"""
Descargador de vídeos de YouTube (usa yt-dlp; la API oficial de YouTube
Data v3 no permite descargar contenido, solo metadatos).

Uso como script de línea de comandos:
    uv run youtube_downloader.py <URL>

Uso como servidor MCP con transporte Streamable HTTP:
    uv run youtube_downloader.py --serve
    uv run youtube_downloader.py --serve --host 0.0.0.0 --port 8000
"""
import argparse
from pathlib import Path

import yt_dlp
from mcp.server.fastmcp import FastMCP

VIDEOS_DIR = Path(__file__).parent / "videos"
VIDEOS_DIR.mkdir(exist_ok=True)

mcp = FastMCP(
    "youtube-downloader",
    host="0.0.0.0",
    streamable_http_path="/mcp",
)

# ... tus tools ...

app = mcp.streamable_http_app()


def _download(url: str) -> str:
    """Descarga un vídeo con yt-dlp y devuelve la ruta final del fichero."""
    ydl_opts = {
        "outtmpl": str(VIDEOS_DIR / "%(title)s.%(ext)s"),
        "format": "bestvideo+bestaudio/best",
        "merge_output_format": "mp4",
        "noplaylist": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        # Si yt-dlp fusiona audio+vídeo, la extensión final suele ser .mp4
        merged = Path(filename).with_suffix(".mp4")
        return str(merged if merged.exists() else filename)


@mcp.tool()
def download_video(url: str) -> str:
    """Descarga un vídeo de YouTube a partir de su URL y lo guarda en la carpeta 'videos'."""
    try:
        path = _download(url)
        return f"Vídeo descargado correctamente en: {path}"
    except Exception as e:
        return f"Error al descargar el vídeo: {e}"


@mcp.resource("videos://list")
def list_videos() -> str:
    """Devuelve la lista de vídeos ya descargados en la carpeta 'videos'."""
    files = sorted(p.name for p in VIDEOS_DIR.glob("*") if p.is_file())
    if not files:
        return "Todavía no se ha descargado ningún vídeo."
    return "\n".join(files)


def main():
    parser = argparse.ArgumentParser(
        description="Descarga vídeos de YouTube / sirve como servidor MCP Streamable HTTP"
    )
    parser.add_argument("url", nargs="?", help="URL del vídeo a descargar (modo CLI directo)")
    parser.add_argument(
        "--serve", action="store_true",
        help="Arranca como servidor MCP con transporte Streamable HTTP"
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host de escucha (por defecto 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Puerto de escucha (por defecto 8000)")
    args = parser.parse_args()

    if args.url and not args.serve:
        print(f"Descargando: {args.url}")
        print(_download(args.url))
        return

    mcp.settings.host = args.host
    mcp.settings.port = args.port
    mcp.settings.streamable_http_path = "/mcp"
    print(f"Sirviendo MCP (Streamable HTTP) en http://{args.host}:{args.port}/mcp")
    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()
