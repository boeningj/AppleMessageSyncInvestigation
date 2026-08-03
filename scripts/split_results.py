"""
Split the search results into two files.

This utility preserves complete matches by splitting on the match number
rather than by line count or file size.
"""

from pathlib import Path


def main() -> None:

    project_root = Path(__file__).resolve().parent.parent

    input_file = project_root / "output" / "search_results_full.txt"
    part1_file = project_root / "output" / "search_results_part1.txt"
    part2_file = project_root / "output" / "search_results_part2.txt"

    split_match = 45109

    print("Reading search results...")

    current_output = None
    current_match = 0

    with (
        input_file.open("r", encoding="utf-8") as infile,
        part1_file.open("w", encoding="utf-8") as part1,
        part2_file.open("w", encoding="utf-8") as part2,
    ):

        current_output = part1

        for line in infile:

            #
            # Detect the beginning of a new match.
            #
            if line.startswith("Match #"):

                current_match = int(line.removeprefix("Match #").strip())

                if current_match > split_match:
                    current_output = part2

            current_output.write(line)

    print()
    print(f"Part 1 written to: {part1_file}")
    print(f"Part 2 written to: {part2_file}")
    print()
    print("Done.")


if __name__ == "__main__":
    main()