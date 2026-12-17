# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-17, see docs/changelog/developers/ for details
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

def read_image(path):
    with Image.open(path) as image:
        return image.convert("RGB")

def low_resolution_pixels(path, side):
    # the image averaged down to side x side pixels, its RGB values in one vector
    image = read_image(path).resize((side, side), Image.Resampling.BOX)

    return np.asarray(image, dtype = np.float64).ravel()

def mean_luminance(path):
    return [np.asarray(read_image(path).convert("L"), dtype = np.float64).mean()]

def colour_histogram(path, bins):
    # the fraction of pixels in each cell of a joint RGB histogram with bins per channel
    channels = np.asarray(read_image(path), dtype = np.int64)//(256//bins)
    cells = (channels[..., 0]*bins + channels[..., 1])*bins + channels[..., 2]

    return np.bincount(cells.ravel(), minlength = bins**3)/cells.size

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--features",
                        nargs = "+",
                        required = True)
    parser.add_argument("--outputs",
                        nargs = "+",
                        required = True,
                        help = "One file per feature, in the order of --features")
    parser.add_argument("--transcripts_dir",
                        required = True,
                        help = "The English captions, one file per concept, as the language models read them")
    parser.add_argument("--image_caption_table",
                        required = True,
                        help = "The dataset's table with the Chinese caption of every image")
    parser.add_argument("--images_dir",
                        required = True)
    parser.add_argument("--pixel_side",
                        type = int,
                        required = True)
    parser.add_argument("--histogram_bins",
                        type = int,
                        required = True)
    args = parser.parse_args()

    # the concepts and their captions
    transcripts_dir = Path(args.transcripts_dir)
    concepts = sorted(path.stem for path in transcripts_dir.glob("*.txt"))
    chinese_captions = pd.read_csv(
        args.image_caption_table,
        sep = "\t",
        index_col = "image_id",
    )["chinese_caption"]
    images_dir = Path(args.images_dir)

    # one vector per concept for each feature
    features = {
        "english_caption_characters": lambda concept: [
            len(
                (transcripts_dir/f"{concept}.txt").read_text(encoding = "utf-8").strip()
            )
        ],
        "chinese_caption_characters": lambda concept: [
            len(chinese_captions[f"{concept}.jpg"].strip())
        ],
        "image_pixels": lambda concept: low_resolution_pixels(
            images_dir/f"{concept}.jpg",
            args.pixel_side,
        ),
        "image_mean_luminance": lambda concept: mean_luminance(
            images_dir/f"{concept}.jpg"
        ),
        "image_colour_histogram": lambda concept: colour_histogram(
            images_dir/f"{concept}.jpg",
            args.histogram_bins,
        ),
    }

    # save each feature in the format of the model embeddings
    for feature, output in zip(args.features, args.outputs):
        feature_df = pd.DataFrame(
            [features[feature](concept) for concept in concepts],
            index = pd.Index(concepts, name = "stimulus"),
            dtype = np.float64,
        )
        feature_df.to_parquet(output, engine = "pyarrow", index = True)

if __name__ == "__main__":
    main()
