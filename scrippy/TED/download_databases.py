import asyncio
from pathlib import Path

import aiohttp
import typer
from rich import print

from scrippy.httpUtils.http import _download_and_save_file

app = typer.Typer()

DATABASES = [
    # "afdb.tar.gz", Possible options for later
    "afdb50.tar.gz",
    # "afdb50clusearch.tar.gz",
    "afdb_proteome.tar.gz",
    "afdb_swissprot.tar.gz",
    # "alphafold_swissprot.tar.gz",
    # "alphafolddb.tar.gz",
    "bfmd.tar.gz",
    "cath50.tar.gz",
    "pdb100.tar.gz",
    # "prostt5-f16-gguf.tar.gz",
    # "prostt5-f16-safetensors.tar.gz",
    # "prostt5-q4_0-gguf.tar.gz",
    # "prostt5-safetensors.tar.gz",
    # "prostt5_ct2_fp16.tar.gz",
    "teddb.tar.gz",
    # "teddb_afdb50.tar.gz",
]


@app.command()
def main(
    download_dir: str = typer.Option(..., "-d", "--download_dir", help="Directory to download databases."),
) -> None:
    """
    Main function to download specified databases.
    """
    download_dir_path: Path = Path(download_dir)

    if not download_dir_path.exists():
        print(f"[yellow]Warning:[/yellow] The directory {download_dir} does not exist. Creating it.")
        download_dir_path.mkdir(parents=True, exist_ok=True)

    print(f"[green]Databases will be downloaded to: {download_dir_path}[/green]")

    base_url = "https://foldseek.steineggerlab.workers.dev/"

    urls = [f"{base_url}{db}" for db in DATABASES]

    asyncio.run(download_databases(urls, download_dir_path))


async def download_databases(urls: list[str], download_dir: Path) -> None:
    async with aiohttp.ClientSession() as session:
        tasks = []
        for url in urls:
            print(f"[blue]Processing URL:[/blue] {url}")
            filename = url.split("/")[-1]
            if (download_dir / filename).exists():
                print(f"[yellow]Skipping download, file already exists:[/yellow] {filename}")
                continue
            save_path = download_dir
            print(f"[blue]Saving to:[/blue] {save_path}")
            tasks.append(_download_and_save_file(session, url, save_path))
        await asyncio.gather(*tasks)


if __name__ == "__main__":
    app()
