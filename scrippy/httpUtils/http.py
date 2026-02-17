import asyncio
from pathlib import Path

import aiohttp

# from aiohttp import ClientResponseError
from rich import print

CHUNK = 256 * 1024
MAX_CONCURRENT = 2

timeout = aiohttp.ClientTimeout(
    total=None,
    sock_connect=60,
    sock_read=120,
)

semaphore = asyncio.Semaphore(MAX_CONCURRENT)


async def download_databases(urls: list[str], download_dir: Path) -> None:
    async with aiohttp.ClientSession(timeout=timeout) as session:
        for url in urls:
            await _download_with_limit(session, url, download_dir)


async def _download_with_limit(session: aiohttp.ClientSession, url: str, download_dir: Path) -> None:
    async with semaphore:
        await _download_and_save_file(session, url, download_dir)


async def _download_and_save_file(session: aiohttp.ClientSession, url: str, download_dir: Path) -> None:
    filename = url.split("/")[-1]
    path = download_dir / filename

    headers = {}
    mode = "wb"

    if path.exists():
        existing = path.stat().st_size
        headers["Range"] = f"bytes={existing}-"
        mode = "ab"
        print(f"[yellow]Resuming {filename} at {existing / 1e9:.2f} GB[/yellow]")

    async with session.get(url, headers=headers) as resp:
        if resp.status not in (200, 206):
            print(f"[red]Failed {filename}: HTTP {resp.status}[/red]")
            return

        with path.open(mode) as f:
            async for chunk in resp.content.iter_chunked(CHUNK):
                f.write(chunk)

    print(f"[green]Completed:[/green] {filename}")
