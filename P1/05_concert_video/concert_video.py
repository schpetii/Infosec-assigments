#!/usr/bin/env python3
from __future__ import annotations

import os
import os.path
import click
from pathlib import Path
from hashlib import sha256

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from PIL import Image, ImageSequence, PngImagePlugin
import numpy as np

def readAPNGAndConvert(fname: Path) -> tuple[list[np.ndarray], PngImagePlugin.PngImageFile]:
    im  = Image.open(fname)
    if not isinstance(im, PngImagePlugin.PngImageFile):
        raise ValueError("File is not a valid PNG")

    frame_list: list[np.ndarray] = []
    for frame in ImageSequence.Iterator(im):
        np_frame = np.array(frame)
        frame_list.append(np_frame)
    return frame_list, im

def saveAPNG(fname:Path, frame_list: list[np.ndarray], animated_png: PngImagePlugin.PngImageFile):
    images = []
    assert(len(frame_list) == animated_png.n_frames)
    images = [Image.fromarray(np_frame) for np_frame in frame_list]
    images[0].save(fname, format=animated_png.format,save_all = True, append_images = images[1:],**animated_png.info, mode=animated_png.mode)

def encAPNG(fname: Path, key: bytes):
    frame_list, animated_png = readAPNGAndConvert(fname)
    ct_frame_list: list[np.ndarray] = []

    for np_frame in frame_list:
        frame = np_frame.flatten().tobytes()

        assert len(frame) % 16 == 0
        assert (np_frame.shape[0] * np_frame.shape[1]) % 4 == 0
        assert np_frame.shape[2] == 4

        cipher = Cipher(algorithms.AES(key), modes.ECB(), default_backend())
        encryptor = cipher.encryptor()

        ct_bytes = encryptor.update(frame) + encryptor.finalize()
        assert len(ct_bytes) == len(frame)

        ct_np_frame = np.array(bytearray(ct_bytes)).reshape(np_frame.shape)
        ct_frame_list.append(ct_np_frame)

    saveAPNG(fname.with_stem(fname.stem + "_enc"),ct_frame_list, animated_png)


def decAPNG(fname: Path, key: bytes):
    ct_frame_list, animated_png = readAPNGAndConvert(fname)
    pt_frame_list: list[np.ndarray] = []

    for np_frame in ct_frame_list:
        frame = bytearray(np_frame.flatten())
        assert len(frame) % 16 == 0
        assert (np_frame.shape[0] * np_frame.shape[1]) % 4 == 0
        assert np_frame.shape[2] == 4

        cipher = Cipher(algorithms.AES(key), modes.ECB(), default_backend())
        decryptor = cipher.decryptor()

        pt_bytes = decryptor.update(frame) + decryptor.finalize()
        assert len(pt_bytes) == len(frame)

        pt_np_frame = np.frombuffer(pt_bytes, dtype=np.uint8).reshape(np_frame.shape)
        pt_frame_list.append(pt_np_frame)

    saveAPNG(fname.with_stem(fname.stem + "_dec"), pt_frame_list, animated_png)

def hashAPNG(fname: Path):
    frame_list, _ = readAPNGAndConvert(fname)
    hasher = sha256()

    hasher.update(len(frame_list).to_bytes(4, byteorder='big'))
    for np_frame in frame_list:
        hasher.update(np_frame.shape[0].to_bytes(4, byteorder='big'))
        hasher.update(np_frame.shape[1].to_bytes(4, byteorder='big'))
        hasher.update(np_frame.tobytes())

    with open(fname.with_stem(fname.stem + "_hash").with_suffix(".txt"), 'w', newline='\n') as f:
        f.write(hasher.hexdigest() + '\n')

@click.group(invoke_without_command=True)
@click.pass_context
def main(ctx):
    print("Welcome to Directgram. Share your moments with us.\n")
    if ctx.invoked_subcommand is None:
        print("How may I assist you today:")
        click.echo(ctx.get_help())


@main.command()
@click.argument('files', nargs=-1, type=click.Path(path_type=Path))
def upload_moment(files: list[Path]):
    if not os.path.isfile('secrets/key'):
        print('Error: No account found. Please create an account first.')
        return -1

    with open('secrets/key', 'rb') as f:
        key = f.read()
    files = [t for t in files if (t.is_file and 'key' not in t.name and 'secrets' not in t.parts)]

    # we don't encrypt already encrypted files
    files = [t for t in files if (not t.stem.endswith('_enc')) and t.suffix == '.png']
    if len(files) == 0:
        print("Error: Looks like you haven't picked any valid memories to upload.")
        return

    for f in files:
        encAPNG(f, key)
    print("Your moment has been uploaded.")
    return

@main.command()
@click.argument('files', nargs=-1, type=click.Path(path_type=Path))
def download_moment(files: list[Path]):
    if not os.path.isfile('secrets/key'):
        print('Error: No account found. Please create and account first.')
        return -1

    with open('secrets/key', 'rb') as f:
        key = f.read()
    files = [t for t in files if (t.is_file and 'key' not in t.name and 'secrets' not in t.parts)]

    # we only want encrypted files
    files = [t for t in files if t.stem.endswith('_enc') and t.suffix == '.png']
    if len(files) == 0:
        print("Error: Looks like you haven't picked any valid memories to download.")
        return

    for f in files:
        decAPNG(f, key)
    print("Your moment has been downloaded.")

@main.command()
@click.argument('file', nargs=-1, required=True, type=click.Path(path_type=Path))
def claim_moment(file: Path):
    for f in file:
        if f.suffix != '.png':
            print('Error: You can only claim .png files.')
            return -1
        else:
            hashAPNG(f)
            print("Your moment has been claimed. Ownership recorded.")

@main.command()
def create_account():
    key = os.urandom(16)
    old_umask = os.umask(0o077)
    try:
        os.makedirs('secrets', exist_ok=True)
        with open('secrets/key', 'wb') as f:
            f.write(key)
    finally:
        os.umask(old_umask)
    print("Your account has been created.")
    return

if __name__ == "__main__":
    main()

