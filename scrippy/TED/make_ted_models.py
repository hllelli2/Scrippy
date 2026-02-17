# TODO:

# 1. Need to split the TED40 list into organisms sepecifc lists
# 1.a Do I download the TED models first or do I split the TED40 list first?
# 2. Need to download the AFDB proteomes for each organisms and only keep files which are in the TED40 list
# 3. When these steps are done, I can use the mappings to split the model into the TED domains


# Don't need this right now

import typer

app = typer.Typer()


@app.command()
def main() -> None:
    pass


def get_afdb_proteomes() -> None:
    pass


if __name__ == "__main__":
    app()
