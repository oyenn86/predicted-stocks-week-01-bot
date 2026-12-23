"""Sandbox entrypoint: copy PREDICTED.json to /output/PREDICTED.json."""
import os
import shutil


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = "/bot/PREDICTED.json"
    if not os.path.exists(src):
        src = os.path.join(here, "PREDICTED.json")
    os.makedirs("/output", exist_ok=True)
    shutil.copyfile(src, "/output/PREDICTED.json")


if __name__ == "__main__":
    main()
