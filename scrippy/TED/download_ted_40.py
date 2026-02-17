import asyncio
from collections.abc import Iterator
from itertools import islice
from pathlib import Path

import aiohttp
import typer
from rich import print

from scrippy.httpUtils.http import _download_and_save_file

app = typer.Typer()


@app.command()
def main(
    input_file: str = typer.Option(..., "-i", "--input_file", help="Path to the TED40 list."),
    download_dir: str = typer.Option(..., "-d", "--download_dir", help="Directory to download TED40 data."),
    TESTING: bool = typer.Option(False, "--test", help="Enable testing mode."),
    n: int = typer.Option(1, "--n", help="Number of millions to download, Default is 1 million (1)."),
) -> None:
    """
    Main function to download TED 40 data.
    """
    print(f"Downloading TED 40 data from: {input_file}")

    input_path: Path = Path(input_file)
    download_dir_path: Path = Path(download_dir)

    if not input_path.exists():
        print(f"[red]Error:[/red] The file {input_file} does not exist.")
        raise typer.Exit(code=1)

    if not download_dir_path.exists():
        print(f"[yellow]Warning:[/yellow] The directory {download_dir} does not exist. Creating it.")
        download_dir_path.mkdir(parents=True, exist_ok=True)

    print(f"Data will be downloaded to: {download_dir_path}")

    for file in download_dir_path.iterdir():
        if file.is_file() and file.suffix == ".pdb":
            sub_dir = uniprot_shard_path(download_dir_path, file.stem).parent
            sub_dir.mkdir(parents=True, exist_ok=True)
            new_path = sub_dir.joinpath(file.name)

            print(f"[yellow]Moving file:[/yellow] {file} to {new_path}")

            file.rename(new_path)

    urls = generate_urls_to_download(input_path, download_dir_path, n=n)
    if TESTING:
        i: int = 10
        urls = islice(urls, i)
        print(f"[yellow]Testing mode enabled: only downloading first {i} files.[/yellow]")

    asyncio.run(download_ted40_data(urls, download_dir_path, TESTING=TESTING))


async def download_ted40_data(urls: Iterator[str], download_dir: Path, TESTING: bool = False) -> None:
    queue: asyncio.Queue = asyncio.Queue(maxsize=1000)
    timeout: aiohttp.ClientTimeout = aiohttp.ClientTimeout(
        total=300,
        connect=60,
        sock_read=60,
        sock_connect=60,
    )
    connector: aiohttp.TCPConnector = aiohttp.TCPConnector(limit=20)

    async with aiohttp.ClientSession(timeout=timeout, connector=connector) as session:

        async def worker() -> None:
            while True:
                url = await queue.get()
                print(f"[green]Downloading:[/green] {url}") if TESTING else None
                try:
                    outfile = uniprot_shard_path(download_dir, url.split("/")[-1].replace(".pdb", "")).with_suffix(
                        ".pdb"
                    )
                    outfile.parent.mkdir(parents=True, exist_ok=True)
                    await _download_and_save_file(session, url, outfile)
                except Exception as e:
                    print(f"[red]Error downloading {url}:[/red] {e}")

                finally:
                    queue.task_done()

        workers = [asyncio.create_task(worker()) for _ in range(10)]

        for url in urls:
            await queue.put(url)

        await queue.join()

        for w in workers:
            w.cancel()


def generate_urls_to_download(
    ted_list: Path,
    download_dir: Path,
    n: int = 1,
) -> Iterator[str]:
    """Yield URLs to download one-by-one."""

    with ted_list.open("r") as f:
        counter = 0
        for line in f:
            if counter >= n * 1_000_000:
                break

            model = line.strip()
            model = model.upper().replace(".PDB", "").replace("V4", "v4").replace("MODEL", "model")
            if not model:
                continue

            outfile = uniprot_shard_path(download_dir, model).with_suffix(".pdb")
            if outfile.exists():
                print(f"[yellow]Skipping existing file:[/yellow] {model}.pdb")
                continue

            yield _ted_domain_url_string(model)
            counter += 1


def uniprot_shard_path(
    base_dir: Path,
    accession: str,
    levels: int = 2,
    chars_per_level: int = 2,
) -> Path:
    """
    Compute a sharded directory path for a UniProt accession.

    Example:
        accession = 'Q9Y2X3'
        -> base/Q9/Y2/Q9Y2X3/
    """
    accession = accession.upper()

    # replace AF- prefix if present
    if accession.startswith("AF-"):
        accession = accession[3:]

    shards = [accession[i : i + chars_per_level] for i in range(0, levels * chars_per_level, chars_per_level)]

    return base_dir.joinpath(*shards, accession)


def _ted_domain_url_string(model: str, domain: str = "https://ted.cathdb.info/api/v1/files/{}.pdb") -> str:
    """Construct the URL for a given TED domain model."""
    return domain.format(model)


if __name__ == "__main__":
    app()
