"""
Download historical NFL, NBA, and MLB data into a local folder.

What it does:
- Clones or updates:
    - NFL:  https://github.com/nflverse/nflfastR-data
    - NBA:  https://github.com/shufinskiy/nba_data
    - MLB:  https://github.com/cbwinslow/baseballdatabank
- Builds a combined NFL play-by-play file for the last 10 seasons
  using nflfastR CSVs.
"""

import subprocess
from pathlib import Path
import sys
import datetime

import pandas as pd


REPOS = {
    "nfl": "https://github.com/nflverse/nflfastR-data.git",
    "nba": "https://github.com/shufinskiy/nba_data.git",
    "mlb": "https://github.com/cbwinslow/baseballdatabank.git",
}


def run(cmd, cwd=None):
    print(f"\n$ {' '.join(cmd)} (cwd={cwd or Path.cwd()})")
    subprocess.run(cmd, cwd=cwd, check=True)


def clone_or_update_repos(base_dir: Path):
    base_dir.mkdir(parents=True, exist_ok=True)

    for name, url in REPOS.items():
        repo_dir = base_dir / name
        if repo_dir.exists():
            print(f"\n=== Updating existing {name} repo ===")
            # Fetch latest changes
            run(["git", "pull"], cwd=repo_dir)
        else:
            print(f"\n=== Cloning {name} repo ===")
            run(["git", "clone", url, str(repo_dir)])


def build_nfl_last_10_seasons(base_dir: Path, last_season: int | None = None):
    """
    Combine nflfastR play-by-play CSVs for the last 10 seasons into one file.

    nflfastR-data stores files as:
      data/play_by_play_{season}.csv.gz
    in the cloned repo.
    """
    nfl_repo = base_dir / "nfl"
    data_dir = nfl_repo / "data"
    if not data_dir.exists():
        print("NFL data directory not found at", data_dir)
        print("Did the clone succeed and does the repo structure match nflfastR-data?")
        return

    if last_season is None:
        # Roughly align "season year" with calendar year
        current_year = datetime.datetime.now().year
        last_season = current_year - 1  # last completed season

    first_season = last_season - 9
    seasons = list(range(first_season, last_season + 1))
    print(f"\n=== Building NFL play-by-play for seasons {first_season}-{last_season} ===")

    frames = []
    for season in seasons:
        csv_path = data_dir / f"play_by_play_{season}.csv.gz"
        if not csv_path.exists():
            print(f"  ! Missing file {csv_path}, skipping this season")
            continue
        print(f"  - Loading {csv_path}")
        df_season = pd.read_csv(csv_path, low_memory=False, compression="gzip")
        df_season["season"] = season
        frames.append(df_season)

    if not frames:
        print("No NFL seasons loaded; nothing to write.")
        return

    combined = pd.concat(frames, ignore_index=True)
    processed_dir = base_dir / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)
    out_path = processed_dir / f"nfl_pbp_{first_season}_{last_season}.csv.gz"

    print(f"\nWriting combined NFL file to {out_path}")
    combined.to_csv(out_path, index=False, compression="gzip")
    print("Done.")


def main():
    base_dir = Path("data")  # everything will live under ./data
    print("Base data directory:", base_dir.resolve())

    try:
        clone_or_update_repos(base_dir)
    except subprocess.CalledProcessError as e:
        print("\nGit command failed. Make sure git is installed and available on PATH.")
        print("Error:", e)
        sys.exit(1)

    # Build NFL last-10-seasons play-by-play file
    build_nfl_last_10_seasons(base_dir)

    print(
        "\nFinished.\n"
        "- Raw repos are under ./data/{nfl,nba,mlb}\n"
        "- Combined NFL last-10-seasons play-by-play is under ./data/processed/\n"
        "You can now load these files with pandas for modeling."
    )


if __name__ == "__main__":
    main()